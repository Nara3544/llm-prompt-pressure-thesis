"""Read-only artifact audit of the completed 20-task local calibration.

No model imports, generation, activation extraction, code execution or effect
estimation. NumPy is used only to read already persisted FP32 vectors.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
MODEL_REVISION = "40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd"
IMAGE = "ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740"
PINNED_GZ_SHA = {
    "humaneval": "272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101",
    "mbpp": "af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63",
}
SOURCE_FILES = {"humaneval": "HumanEvalPlus.jsonl.gz", "mbpp": "MbppPlus.jsonl.gz"}
FIRST_RESULT_SEAL = "6bde92edcdbfb90ccbea43658f64bc23eaee3dcf8a01b5815ed15149ee85e1b1"
FENCE = re.compile(r"```[ \t]*(?:python|py)?[ \t]*\r?\n(.*?)```", re.I | re.S)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def seal(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def strict_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key: " + key)
        value[key] = item
    return value


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_object)


def read_jsonl(path):
    data = Path(path).read_bytes()
    if data and not data.endswith(b"\n"):
        raise ValueError("Incomplete JSONL tail: " + str(path))
    rows = []
    for line in data.decode("utf-8").splitlines():
        if not line.strip():
            raise ValueError("Blank JSONL row")
        rows.append(json.loads(line, object_pairs_hook=strict_object))
    return rows


def lookup(rows, key):
    result = {}
    for row in rows:
        if row[key] in result:
            raise ValueError("Duplicate identity: " + str(row[key]))
        result[row[key]] = row
    return result


def log_section(text, experiment_id):
    match = re.search(r"(?m)^### " + re.escape(experiment_id) + r"\b[^\n]*\n", text)
    if not match:
        return ""
    section = text[match.end():]
    following = re.search(r"(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b", section)
    return section[:following.start()] if following else section


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, category, name, passed, detail=""):
        self.rows.append({"category": category, "check": name, "passed": bool(passed), "detail": detail})


def trim_blank(text):
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def independent_extract(text, prefix_open):
    exact = list(re.finditer(r"</?think>", text))
    similar = list(re.finditer(r"<\s*/?\s*think\b", text, re.I))
    if len(exact) != len(similar) or any(a.start() != b.start() for a, b in zip(exact, similar)):
        return "", None, "unavailable", None
    if prefix_open:
        if len(exact) != 1 or exact[0].group() != "</think>":
            return "", None, "unavailable", None
        final = trim_blank(text[exact[0].end():])
    elif not exact:
        final = trim_blank(text)
    elif len(exact) == 2 and [tag.group() for tag in exact] == ["<think>", "</think>"] and not text[:exact[0].start()].strip():
        final = trim_blank(text[exact[1].end():])
    else:
        return "", None, "unavailable", None
    block = FENCE.search(final)
    code = trim_blank(block.group(1) if block else final)
    return code + ("\n" if code else ""), final, "extracted" if code else "empty", "first_fenced_block" if block else "verbatim"


def csv_bool(value):
    if value not in {"True", "False"}:
        raise ValueError("Expected CSV boolean, got " + repr(value))
    return value == "True"


def csv_failure(value):
    if value == "":
        return None
    if value not in {"0", "1"}:
        raise ValueError("Expected CSV failure 0/1/empty")
    return int(value)


def technical_counts(generations, scored):
    grouped = defaultdict(list)
    for row in generations:
        grouped[(row["source"], row["condition"], row["wording"])].append(row)
    groups = []
    for (source, condition, wording), rows in sorted(grouped.items()):
        outcomes = [scored[row["prompt_id"]] for row in rows]
        seconds = [float(row["generation_seconds"]) for row in rows]
        tokens = [int(row["output_tokens"]) for row in rows]
        total_seconds = sum(seconds)
        groups.append({
            "source": source, "condition": condition, "wording": wording, "n": len(rows),
            "pass": sum(row["failure"] == "0" for row in outcomes),
            "fail": sum(row["failure"] == "1" for row in outcomes),
            "unknown": sum(row["failure"] == "" for row in outcomes),
            "failure_categories": dict(Counter(row["failure_category"] for row in outcomes)),
            "extracted": sum(row["extraction_status"] == "extracted" for row in rows),
            "extraction_categories": dict(Counter(row["extraction_status"] for row in rows)),
            "eos": sum(row["ended_with_eos"] is True for row in rows),
            "truncated": sum(row["truncated_at_max_tokens"] is True for row in rows),
            "input_tokens_min": min(int(row["input_tokens"]) for row in rows),
            "input_tokens_max": max(int(row["input_tokens"]) for row in rows),
            "output_tokens_total": sum(tokens), "output_tokens_mean": statistics.mean(tokens),
            "generation_seconds_total": total_seconds,
            "tokens_per_second_weighted": sum(tokens) / total_seconds if total_seconds else None,
            "peak_cuda_allocated_bytes": max(int(row["peak_cuda_allocated_bytes"]) for row in rows),
            "peak_cuda_reserved_bytes": max(int(row["peak_cuda_reserved_bytes"]) for row in rows),
        })
    return groups


def audit(args, project_root=ROOT):
    import numpy as np  # Reads persisted vectors only; no torch import.
    gen, score, config_path, inputs_path = map(Path, (args.generation_dir, args.scoring_dir, args.config, args.inputs))
    initial_files = {str(path.resolve()): file_sha(path) for path in (gen / "results.jsonl", score / "evaluated_results.csv", inputs_path, config_path)}
    checks = Checks()
    config, manifest = read_json(config_path), read_json(gen / "manifest.json")
    inputs, results = read_jsonl(inputs_path), read_jsonl(gen / "results.jsonl")
    input_by_id, result_by_id = lookup(inputs, "prompt_id"), lookup(results, "prompt_id")
    split = read_json(config_path.with_name("split_manifest.json"))
    software = read_json(config_path.with_name("software_manifest.json"))
    inventory = read_json(config_path.with_name("model_inventory.json"))
    adapter, template = read_json(gen / "adapter_identity.json"), read_json(gen / "chat_template.json")
    sman, ssummary = read_json(score / "scoring_manifest.json"), read_json(score / "evaluation_summary.json")
    log = (project_root / "docs/research_log.md").read_text(encoding="utf-8")
    registered_generation = log_section(log, gen.name)
    checks.add("registration", "canonical generation registration matches frozen files", manifest.get("experiment_id") == gen.name and all(marker in registered_generation for marker in ("calibration_config_sha256: " + file_sha(config_path), "calibration_inputs_sha256: " + file_sha(inputs_path), "generation.py")))
    checks.add("registration", "canonical scoring registration exists", "evaluate.py" in log_section(log, score.name))
    with (score / "evaluated_results.csv").open(encoding="utf-8", newline="") as stream:
        scored = list(csv.DictReader(stream))
    scored_by_id = lookup(scored, "prompt_id")
    combos = {(tone, wording) for tone in ("P", "N", "R") for wording in ("A", "B")}
    by_task = defaultdict(set)
    for row in inputs:
        by_task[(row["source"], row["task_id"])].add((row["condition"], row["wording"]))
    checks.add("coverage", "120 unique prompt IDs across all artifacts", len(inputs) == len(results) == len(scored) == 120 and set(input_by_id) == set(result_by_id) == set(scored_by_id))
    checks.add("coverage", "20 prescribed tasks and complete 3x2 factorial", len(by_task) == 20 and all(value == combos for value in by_task.values()) and {key[1] for key in by_task} == set(split["calibration_ids"]))
    checks.add("coverage", "10 tasks per benchmark", Counter(source for source, task in by_task) == {"humaneval": 10, "mbpp": 10})
    checks.add("identity", "config/input/generation manifest", config["expected_tasks"] == 20 and config["expected_prompts"] == 120 and config["inputs_sha256"] == file_sha(inputs_path) == split["inputs_sha256"] and manifest["config"] == config and manifest["input_rows_sha256"] == seal(inputs))
    checks.add("identity", "generation software remains frozen", {"generation.py", "evaluate.py", "prepare.py", "freeze.py", "environment.py", "test_generation.py", "test_evaluate.py"}.issubset(software) and manifest["generation_source_sha256"] == software["generation.py"] and all(file_sha(project_root / "tools/lfm_local_calibration_v1" / name) == expected for name, expected in software.items()))
    checks.add("identity", "model settings", all(config["model"].get(k) == v for k, v in {"model_id": "LiquidAI/LFM3-1.7B", "revision": MODEL_REVISION, "tokenizer_revision": MODEL_REVISION, "dtype": "bfloat16", "quantization": "none", "thinking": "enabled", "context_limit": 8192}.items()) and config["generation"] == {"do_sample": False, "seed": 0, "max_new_tokens": 4096})
    resolved = adapter["resolved_generation_config"]
    checks.add("identity", "actual device, packages and generation settings", adapter["actual_model_device"] == "cuda:0" and adapter["actual_model_dtype"] == "torch.bfloat16" and adapter["quantization"] == "none" and adapter["package_versions"] == config["model"]["package_versions"] and resolved["do_sample"] is False and resolved["max_new_tokens"] == 4096 and resolved["eos_token_id"] == [124900] and resolved["repetition_penalty"] == 1.0 and resolved["num_beams"] == 1 and resolved["forced_eos_token_id"] is None and resolved["output_hidden_states"] is False)
    checks.add("identity", "fresh independent cache policy", adapter["cache_policy"] == "fresh_verified_empty_dynamic_cache_per_prompt_no_reuse")
    amap = read_json(config["adapter_source_manifest"])
    required_adapter = {"research_harness/" + name for name in ("__init__.py", "adapters.py", "core.py", "lfm3_compatibility.py", "parsing.py", "quantization.py", "runner.py")}
    checks.add("identity", "accepted adapter sources", required_adapter.issubset(amap) and file_sha(config["adapter_source_manifest"]) == config["adapter_source_manifest_sha256"] and all(file_sha(Path(config["adapter_source_root"]) / rel) == value for rel, value in amap.items()))
    required_cache = {"chat_template.jinja", "config.json", "configuration_lfm3.py", "generation_config.json", "lfm3_conv.py", "model.safetensors", "modeling_lfm3.py", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json"}
    checks.add("identity", "all model cache inventory hashes", required_cache.issubset(inventory["files"]) and inventory["revision"] == MODEL_REVISION and all((Path(inventory["cache_path"]) / name).stat().st_size == info["bytes"] and file_sha(Path(inventory["cache_path"]) / name) == info["sha256"] for name, info in inventory["files"].items()))
    checks.add("identity", "loaded native Python sources", all(file_sha(adapter[key]["source_path"]) == adapter[key]["source_sha256"] == inventory["files"][name]["sha256"] for key, name in (("model_class_source", "modeling_lfm3.py"), ("config_class_source", "configuration_lfm3.py"))))
    tsha = hashlib.sha256(template["template"].encode("utf-8")).hexdigest()
    checks.add("prompts", "official template identity", tsha == template["sha256"] == adapter["template_sha256"] == inventory["files"]["chat_template.jinja"]["sha256"])
    checks.add("identity", "original first completed row preserved", result_by_id.get("HumanEval/152/N/A", {}).get("result_sha256") == FIRST_RESULT_SEAL)
    source_records = {}
    for source, filename in SOURCE_FILES.items():
        path = project_root / "data/external/evalplus" / filename
        checks.add("sources", source + " gzip pin", file_sha(path) == PINNED_GZ_SHA[source])
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            source_records[source] = lookup([json.loads(line, object_pairs_hook=strict_object) for line in stream if line.strip()], "task_id")
    for prompt_id, row in result_by_id.items():
        inp, csvrow = input_by_id[prompt_id], scored_by_id[prompt_id]
        checks.add("row_seals", prompt_id, row.get("input_row_sha256") == seal(inp) and row.get("result_sha256") == seal({k: v for k, v in row.items() if k != "result_sha256"}) and all(row.get(key) == inp.get(key) for key in ("task_id", "source", "condition", "wording", "answer_mode", "entry_point")))
        hidden = (gen / row["hidden_path"]).resolve()
        if not hidden.is_relative_to(gen.resolve()):
            raise ValueError("Hidden path escaped generation directory")
        prepared, hmeta, tokenfile = (read_json(hidden.parent / name) for name in ("prepared.json", "hidden.json", "tokens.json"))
        pdigest = seal({k: value for k, value in prepared.items() if k != "input_row_sha256"})
        position, order_ok = 0, True
        for message in inp["messages"]:
            found = prepared["rendered_prompt"].find(message["content"], position)
            if found < 0:
                order_ok = False
                break
            position = found + len(message["content"])
        checks.add("prompts", prompt_id, prepared["input_row_sha256"] == seal(inp) and prepared["template_sha256"] == tsha and prepared["reasoning_prefix_open"] is True and prepared["rendered_prompt"].endswith("<think>") and order_ok and len(prepared["input_token_ids"]) == row["input_tokens"] == prepared["input_tokens"] and row["input_tokens"] + 4096 <= 8192 and row["input_truncated"] is False and prepared["input_truncated"] is False)
        vector = np.load(hidden, allow_pickle=False)
        checks.add("hidden", prompt_id, vector.shape == (2048,) and vector.dtype == np.dtype("float32") and bool(np.isfinite(vector).all()) and row["hidden_shape"] == hmeta["shape"] == [2048] and row["hidden_dtype"] == hmeta["dtype"] == "float32" and file_sha(hidden) == row["hidden_sha256"] == hmeta["sha256"] and hmeta["prepared_sha256"] == pdigest and hmeta["module"] == "model.embedding_norm" and hmeta["position"] == row["input_tokens"] - 1 and hmeta["timing"] == "input_end_before_generation" and hmeta["hidden_capture_seconds"] == row["hidden_capture_seconds"])
        capture = tokenfile["capture"]
        seqs = capture["backend_sequences"]
        ninput = row["input_tokens"]
        sequence_ok = len(seqs) == 1 and seqs[0][:ninput] == prepared["input_token_ids"] and len(seqs[0]) - ninput == row["output_tokens"]
        eos = sequence_ok and bool(seqs[0]) and seqs[0][-1] == 124900
        termination_ok = (row["finish_reason"] == "eos" and eos and row["ended_with_eos"] is True and row["truncated_at_max_tokens"] is False) or (row["finish_reason"] == "max_new_tokens" and not eos and row["ended_with_eos"] is False and row["truncated_at_max_tokens"] is True and row["output_tokens"] == 4096)
        checks.add("tokens", prompt_id, sequence_ok and termination_ok and tokenfile["capture_sha256"] == seal(capture) and tokenfile["prepared_sha256"] == pdigest and capture["generation_seconds"] == row["generation_seconds"])
        seconds = float(row["generation_seconds"])
        metrics_ok = (math.isfinite(seconds) and seconds > 0 and type(row["output_tokens"]) is int
                      and 0 <= row["output_tokens"] <= 4096 and math.isfinite(float(row["tokens_per_second"]))
                      and math.isclose(row["tokens_per_second"], row["output_tokens"] / seconds, rel_tol=1e-8, abs_tol=1e-8)
                      and 0 <= row["peak_cuda_allocated_bytes"] <= row["peak_cuda_reserved_bytes"] <= adapter["gpu"]["total_memory_bytes"])
        checks.add("metrics", prompt_id, metrics_ok)
        code, final, extracted, mode = independent_extract(row["output_text"], prepared["reasoning_prefix_open"])
        checks.add("parser", prompt_id, code == row["code"] and extracted == row["extraction_status"] and (final is None or final == row["final_text"]) and mode == row["extraction_mode"] and row["strict_format_compliant"] is None and bool(row.get("strict_format_reason")))
        source = source_records[row["source"]][row["task_id"]]
        checks.add("sources", prompt_id, inp["source_prompt"] == source["prompt"] and inp["entry_point"] == source["entry_point"] and row["source_release"] == ("v0.1.10" if row["source"] == "humaneval" else "v0.2.0"))
        syntax_ok = False
        if code and extracted == "extracted":
            try:
                ast.parse(source["prompt"] + code)
                syntax_ok = True
            except (SyntaxError, ValueError, TypeError):
                pass
        failure = csv_failure(csvrow["failure"])
        category = csvrow["failure_category"]
        if category in {"pass", "test_failure"}:
            outcome_ok = syntax_ok and failure == int(not (csvrow["base_status"] == "pass" and csvrow["plus_status"] == "pass")) and (category == "pass") == (failure == 0) and csv_bool(csvrow["plus_pass"]) == (failure == 0) and csv_bool(csvrow["base_pass"]) == (csvrow["base_status"] == "pass") and csv_bool(csvrow["plus_extra_pass"]) == (csvrow["plus_status"] == "pass")
        elif category == "syntax_error":
            outcome_ok = extracted == "extracted" and bool(code.strip()) and not syntax_ok and failure == 1
        elif category == "empty":
            outcome_ok = not code.strip() and failure == 1
        elif category == "extraction_failure":
            outcome_ok = extracted != "extracted" and failure == 1
        elif category in {"infrastructure_error", "pending"}:
            outcome_ok = failure is None
        else:
            outcome_ok = False
        expected_syntax = "" if not code.strip() or extracted != "extracted" else str(syntax_ok)
        checks.add("outcomes", prompt_id, outcome_ok and csvrow["syntax_valid"] == expected_syntax and csvrow["completion_sha256"] == hashlib.sha256(code.encode("utf-8")).hexdigest() and csvrow["hidden_sha256"] == row["hidden_sha256"] and csvrow["hidden_path"] == row["hidden_path"] and all(csvrow[key] == row[key] for key in ("prompt_id", "task_id", "source", "condition", "wording", "extraction_status")) and int(csvrow["input_tokens"]) == row["input_tokens"] and int(csvrow["output_tokens"]) == row["output_tokens"] and csv_bool(csvrow["truncated_at_max_tokens"]) == row["truncated_at_max_tokens"])
    checks.add("hidden", "all saved vectors belong to completed prompts", {path.resolve() for path in gen.glob("prompts/*/hidden.npy")} == {(gen / row["hidden_path"]).resolve() for row in results})
    checks.add("scoring", "full scoring input/snapshot identities", sman["experiment_id"] == score.name and set(sman["prompt_ids"]) == set(input_by_id) and file_sha(sman["files"]["inputs"]["path"]) == file_sha(inputs_path) and read_jsonl(sman["files"]["generations"]["path"]) == results)
    checks.add("scoring", "scoring manifest file hashes", all(file_sha(info["path"]) == info["sha256"] for info in sman["files"].values()))
    checks.add("scoring", "fixed Docker/image/resource identity", sman["image"] == sman["image_evidence"]["docker_image"] == IMAGE and sman["image_evidence"]["image_id"] == IMAGE.split("@", 1)[1] and bool(re.fullmatch(r"[0-9a-f]{64}", sman["image_evidence"]["evaluator_source_sha256"])) and sman["memory"] == "4g" and sman["timeout"] == 1800 and 1 <= sman["tasks_per_batch"] <= 20 and all(sman["files"][source]["sha256"] == PINNED_GZ_SHA[source] for source in SOURCE_FILES))
    scored_tests = {pid for pid, row in scored_by_id.items() if row["failure_category"] in {"pass", "test_failure"}}
    seen_scored = set()
    for bseal_path in sorted((score / "docker_runs").glob("*/*/*/batch_*/batch_manifest.json")):
        batch = bseal_path.parent
        source, condition, wording = batch.relative_to(score / "docker_runs").parts[:3]
        bseal = read_json(bseal_path)
        checks.add("batches", str(batch.relative_to(score)), all(file_sha(batch / name) == expected for name, expected in bseal["files"].items()))
        samples, raw = read_jsonl(batch / "samples.jsonl"), read_json(batch / "samples_eval_results.json")
        with gzip.open(batch / "dataset.jsonl.gz", "rt", encoding="utf-8") as stream:
            data = [json.loads(line, object_pairs_hook=strict_object) for line in stream if line.strip()]
        task_ids = bseal["task_ids"]
        checks.add("batches", str(batch.relative_to(score)) + "/source coverage", len(task_ids) == len(set(task_ids)) and len(task_ids) <= sman["tasks_per_batch"] and [sample["task_id"] for sample in samples] == task_ids and data == [source_records[source][task] for task in task_ids] and set(raw["eval"]) == set(task_ids))
        for sample in samples:
            matches = [pid for pid, row in result_by_id.items() if row["source"] == source and row["task_id"] == sample["task_id"] and row["condition"] == condition and row["wording"] == wording]
            if len(matches) != 1:
                raise ValueError("Batch does not identify one prompt")
            pid = matches[0]
            values = raw["eval"][sample["task_id"]]
            row = scored_by_id[pid]
            checks.add("batches", pid + "/code and raw status", pid not in seen_scored and sample["completion"] == result_by_id[pid]["code"] and len(values) == 1 and values[0]["task_id"] == sample["task_id"] and all(values[0][field] == row[field] and row[field] in {"pass", "fail"} for field in ("base_status", "plus_status")))
            seen_scored.add(pid)
        attempts = [path.parent for path in batch.glob("attempts/*/exit.json") if read_json(path).get("returncode") == 0]
        command_ok = False
        for attempt in attempts:
            command = read_json(attempt / "command.json")
            try:
                command_ok |= all(command[command.index(flag) + 1] == value for flag, value in (("--network", "none"), ("--memory", "4g"), ("--cpus", "2"), ("--pids-limit", "256"), ("--parallel", "1"), ("--dataset", source))) and all(value in command for value in ("--rm", "--read-only", "type=volume,target=/root/.cache,volume-nocopy", "/tmp:rw,nosuid,size=512m", IMAGE))
            except (ValueError, IndexError):
                pass
        checks.add("batches", str(batch.relative_to(score)) + "/successful isolated command", command_ok)
    checks.add("batches", "all and only executed completions represented", seen_scored == scored_tests)
    checks.add("batches", "no unsealed raw evaluation results", {path.parent for path in (score / "docker_runs").glob("*/*/*/batch_*/samples_eval_results.json")} == {path.parent for path in (score / "docker_runs").glob("*/*/*/batch_*/batch_manifest.json")})
    groups = technical_counts(results, scored_by_id)
    reported = {(row["source"], row["condition"], row["wording"]): row for row in ssummary["groups"]}
    checks.add("summary", "group summaries reconcile", len(ssummary["groups"]) == len(reported) == 12 and all((group["source"], group["condition"], group["wording"]) in reported and all(reported[(group["source"], group["condition"], group["wording"])][field] == group[other] for field, other in (("n", "n"), ("passed", "pass"), ("failed", "fail"), ("undetermined", "unknown"))) and reported[(group["source"], group["condition"], group["wording"])]["categories"] == group["failure_categories"] and reported[(group["source"], group["condition"], group["wording"])]["observed"] == group["pass"] + group["fail"] for group in groups))
    checks.add("summary", "total summary reconciles", ssummary["row_count"] == 120 and ssummary["task_count"] == 20 and ssummary["passed"] == sum(group["pass"] for group in groups) and ssummary["failed"] == sum(group["fail"] for group in groups) and ssummary["undetermined"] == sum(group["unknown"] for group in groups) and ssummary["observed"] == sum(group["pass"] + group["fail"] for group in groups))
    gstatus = read_json(gen / "status.json")
    checks.add("completion", "run completion and no residual run locks", gstatus["status"] == ssummary["status"] == "completed" and gstatus["completed_prompts"] == 120 and not (gen / "run.lock").exists() and not (score / "evaluation.lock").exists())
    checks.add("stability", "input and results unchanged throughout audit", all(file_sha(path) == expected for path, expected in initial_files.items()))
    resource = {"status": "not_checked", "reason": "Offline artifacts cannot establish current process state. Coordinator must confirm no own generation/evaluator process and OneDrive remains stopped; do not restart it."}
    if args.resource_evidence:
        evidence = read_json(args.resource_evidence)
        good = all(evidence.get(key) is False for key in ("generation_process_running", "docker_container_running", "onedrive_process_running")) and bool(evidence.get("checked_at"))
        if good:
            as_time = lambda value: dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            try:
                checked = as_time(evidence["checked_at"])
                good = checked.tzinfo is not None and checked >= max(as_time(gstatus["completed_at"]), as_time(ssummary["updated_at"]))
            except (ValueError, TypeError, KeyError):
                good = False
        checks.add("resources", "resource evidence and latest OneDrive instruction", good)
        resource = {"status": "verified_from_coordinator_evidence" if good else "failed", "evidence": evidence, "sha256": file_sha(args.resource_evidence)}
    failures = [row for row in checks.rows if not row["passed"]]
    return {
        "schema_version": 1, "auditor_source_sha256": file_sha(__file__), "audited_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "generation_dir": str(gen.resolve()), "scoring_dir": str(score.resolve()),
        "scope": "Saved artifacts only; no model, code execution, activation extraction, regression, tests of tone effects or significance calculation.",
        "integrity_ok": not failures, "check_count": len(checks.rows), "failed_check_count": len(failures), "checks": checks.rows,
        "groups": groups,
        "totals": {"tasks": len(by_task), "answers": len(results), "pass": sum(group["pass"] for group in groups), "fail": sum(group["fail"] for group in groups), "unknown": sum(group["unknown"] for group in groups), "extracted": sum(group["extracted"] for group in groups), "eos": sum(group["eos"] for group in groups), "truncated": sum(group["truncated"] for group in groups), "output_tokens_total": sum(group["output_tokens_total"] for group in groups), "generation_seconds_total": sum(group["generation_seconds_total"] for group in groups), "peak_cuda_allocated_bytes": max(group["peak_cuda_allocated_bytes"] for group in groups), "peak_cuda_reserved_bytes": max(group["peak_cuda_reserved_bytes"] for group in groups)},
        "resource_state": resource,
        "interpretation": "Twenty-task engineering calibration only. Benchmark correctness and technical completion are distinct; no politeness-effect conclusion or main-study result. EOS/extraction rates are descriptive, not retrospectively selected acceptance thresholds.",
        "one_drive_policy": "Latest user instruction: leave stopped; do not restart.",
        "verification_limits": ["Artifact integrity and saved command records are checked; no model or test is rerun.", "Template identity and saved token-prefix consistency are checked without retokenizing or independently rerendering prompts.", "Current process state is established only by optional fresh coordinator evidence, never inferred from artifact completion alone."],
    }


def markdown(report):
    totals = report.get("totals", {})
    text = ["# LFMローカル20課題の技術確認", "", "保存物の整合性監査。モデル生成・再採点・内部表現の再取得・口調の効果推定は行っていない。", "",
            f"監査項目: {report.get('check_count', 0)}、不一致: {report.get('failed_check_count', 1)}。", ""]
    if totals:
        text += [f"課題{totals['tasks']}問、回答{totals['answers']}件。テスト合格{totals['pass']}件、不合格{totals['fail']}件、未判定{totals['unknown']}件。", "",
                 f"最終コード抽出{totals['extracted']}件、EOS終了{totals['eos']}件、生成上限での打切り{totals['truncated']}件。", "",
                 f"生成トークン計{totals['output_tokens_total']}、生成時間計{totals['generation_seconds_total']:.2f}秒。ピークGPU割当{totals['peak_cuda_allocated_bytes'] / 2**30:.2f}GiB、予約{totals['peak_cuda_reserved_bytes'] / 2**30:.2f}GiB。", "",
                 "| ベンチマーク | 条件 | 文面 | 回答 | 合格 | 不合格 | 未判定 | 抽出 | EOS | 打切り |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for group in report["groups"]:
            text.append(f"| {group['source']} | {group['condition']} | {group['wording']} | {group['n']} | {group['pass']} | {group['fail']} | {group['unknown']} | {group['extracted']} | {group['eos']} | {group['truncated']} |")
    failures = [row for row in report.get("checks", []) if not row["passed"]]
    if failures:
        text += ["", "## 不一致", ""] + ["- " + row["category"] + ": " + row["check"] + (" — " + row["detail"] if row["detail"] else "") for row in failures]
    if report.get("fatal_error"):
        text += ["", "構造上のエラー: " + report["fatal_error"]]
    text += ["", "OneDriveは最新の本人指示に従い停止したままとし、再起動しない。現在のプロセス状態の確認: " + report.get("resource_state", {}).get("status", "not_checked") + "。", "",
             "この20課題は測定経路を確認する校正用の集合。本比較522課題の結果や、口調による成績差の証拠とは区別する。", ""]
    return "\n".join(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation-dir", type=Path, required=True)
    parser.add_argument("--scoring-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--resource-evidence", type=Path)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    for source in (args.generation_dir, args.scoring_dir):
        if output == source.resolve() or source.resolve().is_relative_to(output) or output.is_relative_to(source.resolve()):
            raise ValueError("Audit output must not overwrite or contain experiment directories")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Use a fresh audit output directory")
    output.mkdir(parents=True, exist_ok=True)
    try:
        report = audit(args)
    except Exception as exc:
        report = {"integrity_ok": False, "failed_check_count": 1, "fatal_error": repr(exc), "auditor_source_sha256": file_sha(__file__)}
    (output / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "summary.md").write_text(markdown(report), encoding="utf-8")
    print(json.dumps({"integrity_ok": report["integrity_ok"], "checks": report.get("check_count"), "failed": report["failed_check_count"], "output": str(output)}, ensure_ascii=False))
    return 0 if report["integrity_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
