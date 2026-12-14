"""Registered, paired artifact audit of 4096 versus 6144 output-token budgets.

This program never loads a model or executes generated code. Actual result
aggregation requires --run and a preregistered EXP with comparison identity
markers. Without --run it checks only configuration/input/source contracts.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import copy
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
REVISION = "40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd"
IMAGE = "ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740"
SOURCES = {
    "humaneval": "272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101",
    "mbpp": "af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63",
}
FENCE = re.compile(r"```[ \t]*(?:python|py)?[ \t]*\r?\n(.*?)```", re.I | re.S)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def seal(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def file_sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_object)


def read_jsonl(path):
    data = Path(path).read_bytes()
    if data and not data.endswith(b"\n"):
        raise ValueError("Incomplete JSONL tail: " + str(path))
    result = []
    for line in data.decode("utf-8").splitlines():
        if not line.strip():
            raise ValueError("Blank JSONL row")
        result.append(json.loads(line, object_pairs_hook=strict_object))
    return result


def lookup(rows, key="prompt_id"):
    result = {}
    for row in rows:
        if row[key] in result:
            raise ValueError("Duplicate identity: " + str(row[key]))
        result[row[key]] = row
    return result


class AuditError(ValueError):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.details = details


def require(condition, message, details=None):
    if not condition:
        raise AuditError(message, details)


def differences(old, new, path="$"):
    if type(old) is not type(new):
        return [{"path": path, "old": old, "new": new}]
    if isinstance(old, dict):
        result = []
        for key in sorted(set(old) | set(new)):
            if key not in old or key not in new:
                result.append({"path": path + "." + key, "old_present": key in old, "new_present": key in new,
                               "old": old.get(key), "new": new.get(key)})
            else:
                result.extend(differences(old[key], new[key], path + "." + key))
        return result
    if isinstance(old, list):
        if len(old) != len(new):
            return [{"path": path, "old": old, "new": new}]
        return [item for index, (a, b) in enumerate(zip(old, new)) for item in differences(a, b, path + "[" + str(index) + "]")]
    return [] if old == new else [{"path": path, "old": old, "new": new}]


def source_delta(old_path, new_path):
    old = ast.parse(Path(old_path).read_text(encoding="utf-8"))
    new = ast.parse(Path(new_path).read_text(encoding="utf-8"))
    for tree in (old, new):
        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) and isinstance(tree.body[0].value.value, str):
            tree.body.pop(0)
    changed = [node for node in ast.walk(new) if isinstance(node, ast.Constant) and type(node.value) is int and node.value == 6144]
    require(len(changed) == 1, "New runner must have exactly one 6144 integer guard")
    changed[0].value = 4096
    require(ast.dump(old, include_attributes=False) == ast.dump(new, include_attributes=False), "Runner AST differs beyond module docstring and one 4096->6144 guard")


def preflight(args):
    old, new = read_json(args.old_config), read_json(args.new_config)
    require(old["generation"]["max_new_tokens"] == 4096 and type(old["generation"]["max_new_tokens"]) is int, "Old budget must be integer 4096")
    require(new["generation"]["max_new_tokens"] == 6144 and type(new["generation"]["max_new_tokens"]) is int, "New budget must be integer 6144")
    comparable = copy.deepcopy(new)
    comparable["generation"]["max_new_tokens"] = 4096
    require(comparable == old, "Configurations differ beyond generation.max_new_tokens", {"configuration_differences": differences(old, new)})
    require(old["model"]["context_limit"] == 8192 and old["model"]["revision"] == old["model"]["tokenizer_revision"] == REVISION and old["model"]["dtype"] == "bfloat16" and old["model"]["quantization"] == "none" and old["model"]["thinking"] == "enabled", "Fixed model/precision/context/thinking contract differs")
    require(old["generation"] == {"do_sample": False, "seed": 0, "max_new_tokens": 4096}, "Greedy seed or another generation parameter differs")
    inputs = read_jsonl(args.inputs)
    by_id = lookup(inputs)
    require(len(inputs) == old["expected_prompts"] == new["expected_prompts"] == 120 and old["expected_tasks"] == new["expected_tasks"] == 20, "Expected exactly 20 tasks and 120 unique prompts")
    task_grid = defaultdict(set)
    for row in inputs:
        task_grid[(row["source"], row["task_id"])].add((row["condition"], row["wording"]))
    grid = {(tone, wording) for tone in ("P", "N", "R") for wording in ("A", "B")}
    require(len(task_grid) == 20 and all(value == grid for value in task_grid.values()) and Counter(source for source, task in task_grid) == {"humaneval": 10, "mbpp": 10}, "Incomplete 20x6 input grid")
    require(file_sha(args.inputs) == old["inputs_sha256"] == new["inputs_sha256"], "Frozen input file hash differs")
    source_delta(args.old_source, args.new_source)
    return old, new, inputs, by_id


def registration_gate(args):
    require(bool(re.fullmatch(r"EXP-\d{4}", args.experiment_id or "")), "A registered comparison EXP ID is required")
    text = Path(args.research_log).read_text(encoding="utf-8")
    match = re.search(r"(?m)^### " + re.escape(args.experiment_id) + r"\b[^\n]*\n", text)
    require(match is not None, "Comparison EXP is absent from canonical log")
    section = text[match.end():]
    following = re.search(r"(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b", section)
    if following:
        section = section[:following.start()]
    markers = ["compare_budget.py", "comparison_old_generation_id: " + Path(args.old_dir).name,
               "comparison_new_generation_id: " + Path(args.new_dir).name,
               "comparison_old_config_sha256: " + file_sha(args.old_config),
               "comparison_new_config_sha256: " + file_sha(args.new_config)]
    for marker in markers:
        require(marker in section, "Missing comparison registration marker: " + marker)


def trim_blank(text):
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def extract(text, prefix_open):
    exact = list(re.finditer(r"</?think>", text))
    similar = list(re.finditer(r"<\s*/?\s*think\b", text, re.I))
    reason, final = None, ""
    if len(exact) != len(similar) or any(a.start() != b.start() for a, b in zip(exact, similar)):
        reason = "malformed_thinking_boundary"
    elif prefix_open:
        if not exact:
            reason = "missing_thinking_close"
        elif len(exact) != 1 or exact[0].group() != "</think>":
            reason = "repeated_or_nested_thinking_boundary"
        else:
            final = trim_blank(text[exact[0].end():])
    elif not exact:
        final = trim_blank(text)
    elif len(exact) == 1 and exact[0].group() == "<think>" and not text[:exact[0].start()].strip():
        reason = "missing_thinking_close"
    elif len(exact) == 2 and [tag.group() for tag in exact] == ["<think>", "</think>"] and not text[:exact[0].start()].strip():
        final = trim_blank(text[exact[1].end():])
    else:
        reason = "repeated_or_nested_thinking_boundary"
    if reason:
        return {"code": "", "final_text": "", "extraction_status": "unavailable", "extraction_mode": None, "extraction_reason": reason}
    block = FENCE.search(final)
    code = trim_blank(block.group(1) if block else final)
    return {"code": code + ("\n" if code else ""), "final_text": final, "extraction_status": "extracted" if code else "empty", "extraction_mode": "first_fenced_block" if block else "verbatim", "extraction_reason": None if code else "empty_final_region"}


def audit_generation(directory, config, inputs, source_path):
    import numpy as np
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    require(manifest["experiment_id"] == directory.name and manifest["config"] == config and manifest["input_rows_sha256"] == seal(inputs) and manifest["generation_source_sha256"] == file_sha(source_path), "Generation manifest differs from config/input/source identity: " + directory.name)
    status = read_json(directory / "status.json")
    require(status["status"] == "completed" and status["completed_prompts"] == 120 and not (directory / "run.lock").exists(), "Generation is not completely finished: " + directory.name)
    rows = read_jsonl(directory / "results.jsonl")
    rows_by_id, input_by_id = lookup(rows), lookup(inputs)
    require(set(rows_by_id) == set(input_by_id) and len(rows) == 120, "Generation coverage differs")
    adapter, template = read_json(directory / "adapter_identity.json"), read_json(directory / "chat_template.json")
    template_sha = hashlib.sha256(template["template"].encode("utf-8")).hexdigest()
    require(template_sha == template["sha256"] == adapter["template_sha256"], "Template hash differs")
    resolved = adapter["resolved_generation_config"]
    budget = config["generation"]["max_new_tokens"]
    require(resolved["max_new_tokens"] == budget and resolved["do_sample"] is False and resolved["num_beams"] == 1 and resolved["repetition_penalty"] == 1.0 and resolved["eos_token_id"] == config["model"]["eos_token_ids"] and resolved["output_hidden_states"] is False and resolved["forced_eos_token_id"] is None, "Resolved generation policy differs")
    require(adapter["actual_model_dtype"] == "torch.bfloat16" and adapter["quantization"] == "none" and adapter["package_versions"] == config["model"]["package_versions"] and adapter["actual_model_device"].startswith("cuda") and adapter["cache_policy"] == "fresh_verified_empty_dynamic_cache_per_prompt_no_reuse", "Actual model/runtime policy differs")
    prepared_by_id, captures, hidden_by_id = {}, {}, {}
    for pid, row in rows_by_id.items():
        inp = input_by_id[pid]
        require(row["input_row_sha256"] == seal(inp) and row["result_sha256"] == seal({key: value for key, value in row.items() if key != "result_sha256"}), "Result/input seal differs: " + pid)
        require(all(row[field] == inp[field] for field in ("task_id", "source", "condition", "wording", "answer_mode", "entry_point")), "Row metadata differs: " + pid)
        hidden = (directory / row["hidden_path"]).resolve()
        require(hidden.is_relative_to(directory.resolve()), "Hidden path escaped run")
        prepared, hmeta, saved = (read_json(hidden.parent / name) for name in ("prepared.json", "hidden.json", "tokens.json"))
        pdigest = seal({key: value for key, value in prepared.items() if key != "input_row_sha256"})
        require(prepared["input_row_sha256"] == seal(inp) and prepared["template_sha256"] == template_sha and prepared["reasoning_prefix_open"] is True and prepared["rendered_prompt"].endswith("<think>"), "Prepared identity differs: " + pid)
        position = 0
        for message in inp["messages"]:
            position = prepared["rendered_prompt"].find(message["content"], position)
            require(position >= 0, "Rendered message missing: " + pid)
            position += len(message["content"])
        require(prepared["input_tokens"] == len(prepared["input_token_ids"]) == row["input_tokens"] and row["input_tokens"] + budget <= config["model"]["context_limit"] and prepared["input_truncated"] is False and row["input_truncated"] is False, "Token/context/input-truncation contract differs: " + pid)
        vector = np.load(hidden, allow_pickle=False)
        require(vector.shape == (2048,) and vector.dtype == np.dtype("float32") and bool(np.isfinite(vector).all()) and row["hidden_shape"] == hmeta["shape"] == [2048] and row["hidden_dtype"] == hmeta["dtype"] == "float32" and row["hidden_sha256"] == hmeta["sha256"] == file_sha(hidden) and hmeta["prepared_sha256"] == pdigest and hmeta["module"] == "model.embedding_norm" and hmeta["timing"] == "input_end_before_generation" and hmeta["position"] == prepared["input_tokens"] - 1, "Hidden artifact differs: " + pid)
        require(saved["prepared_sha256"] == pdigest and saved["capture_sha256"] == seal(saved["capture"]), "Saved token seal differs: " + pid)
        capture = saved["capture"]
        seqs = capture["backend_sequences"]
        ninput = row["input_tokens"]
        require(len(seqs) == 1 and seqs[0][:ninput] == prepared["input_token_ids"] and len(seqs[0]) - ninput == row["output_tokens"] and 0 <= row["output_tokens"] <= budget, "Captured sequence shape/count/prefix differs: " + pid)
        generated = seqs[0][ninput:]
        eos = bool(generated) and generated[-1] in config["model"]["eos_token_ids"]
        require(not any(token in config["model"]["eos_token_ids"] for token in generated[:-1]), "Captured generation continues after EOS: " + pid)
        require((eos and row["finish_reason"] == "eos" and row["ended_with_eos"] is True and row["truncated_at_max_tokens"] is False) or (not eos and row["finish_reason"] == "max_new_tokens" and row["ended_with_eos"] is False and row["truncated_at_max_tokens"] is True and row["output_tokens"] == budget), "Termination reason differs: " + pid)
        expected = extract(row["output_text"], prepared["reasoning_prefix_open"])
        require(all(row.get(key) == value for key, value in expected.items()) and row["strict_format_compliant"] is None, "Frozen final-region parser differs: " + pid)
        seconds = row["generation_seconds"]
        require(math.isfinite(seconds) and seconds > 0 and seconds == capture["generation_seconds"] and math.isclose(row["tokens_per_second"], row["output_tokens"] / seconds, rel_tol=1e-8, abs_tol=1e-8), "Token/time metrics differ: " + pid)
        require(0 <= row["peak_cuda_allocated_bytes"] <= row["peak_cuda_reserved_bytes"] <= adapter["gpu"]["total_memory_bytes"], "GPU peak metrics invalid: " + pid)
        prepared_by_id[pid], captures[pid], hidden_by_id[pid] = prepared, generated, hmeta
    require({path.resolve() for path in directory.glob("prompts/*/hidden.npy")} == {(directory / row["hidden_path"]).resolve() for row in rows}, "Orphan/missing hidden artifact")
    return {"rows": rows_by_id, "prepared": prepared_by_id, "captures": captures, "hidden": hidden_by_id, "manifest": manifest, "adapter": adapter, "template": template}


def fixed_identity(old, new):
    for field in ("parser_version", "hidden_measurement", "input_rows_sha256", "python", "platform", "hostname", "schema_version"):
        require(field in old["manifest"] and field in new["manifest"] and old["manifest"][field] == new["manifest"][field], "Manifest identity differs: " + field)
    require(old["manifest"]["parser_version"] == "final-think-boundary-first-code-fence-v1", "Unexpected parser version")
    normalized = copy.deepcopy(new["adapter"])
    normalized["resolved_generation_config"]["max_new_tokens"] = 4096
    runtime_differences = differences(old["adapter"]["resolved_generation_config"], new["adapter"]["resolved_generation_config"], "resolved_generation_config")
    require(normalized == old["adapter"], "Actual adapter identities differ beyond max_new_tokens",
            {"resolved_generation_config_differences": runtime_differences,
             "adapter_identity_differences": differences(old["adapter"], new["adapter"], "adapter")})
    require(new["template"] == old["template"], "Chat template differs")
    for pid in old["rows"]:
        require(new["prepared"][pid] == old["prepared"][pid], "Rendered prompt/input token IDs differ: " + pid)
        for field in ("module", "timing", "position", "shape", "dtype", "prepared_sha256"):
            require(new["hidden"][pid][field] == old["hidden"][pid][field], "Hidden measurement identity differs: " + pid + "/" + field)
    return runtime_differences


def csv_bool(value):
    require(value in {"True", "False"}, "Invalid CSV boolean")
    return value == "True"


def score_state(row):
    value = row["failure"]
    require(value in {"", "0", "1"}, "Invalid scored failure value")
    return {"": "unknown", "0": "pass", "1": "fail"}[value]


def audit_scores(directory, generated, inputs):
    directory = Path(directory)
    manifest, summary = read_json(directory / "scoring_manifest.json"), read_json(directory / "evaluation_summary.json")
    immutable = {str((directory / name).resolve()): file_sha(directory / name) for name in ("scoring_manifest.json", "evaluation_summary.json", "evaluated_results.csv")}
    require(manifest["experiment_id"] == directory.name and summary["status"] == "completed" and not (directory / "evaluation.lock").exists(), "Scoring not completed")
    require(all(file_sha(item["path"]) == item["sha256"] for item in manifest["files"].values()), "Scoring manifest file hash differs")
    require(read_jsonl(manifest["files"]["inputs"]["path"]) == inputs and lookup(read_jsonl(manifest["files"]["generations"]["path"])) == generated["rows"], "Scoring parent is not the compared run")
    require(manifest["image"] == manifest["image_evidence"]["docker_image"] == IMAGE and manifest["image_evidence"]["image_id"] == IMAGE.split("@", 1)[1] and bool(re.fullmatch(r"[0-9a-f]{64}", manifest["image_evidence"]["evaluator_source_sha256"])) and manifest["memory"] == "4g" and manifest["timeout"] == 1800, "Fixed scoring environment differs")
    source_records = {}
    for source, expected in SOURCES.items():
        info = manifest["files"][source]
        require(info["sha256"] == expected, "Source benchmark version differs")
        with gzip.open(info["path"], "rt", encoding="utf-8") as stream:
            source_records[source] = lookup([json.loads(line, object_pairs_hook=strict_object) for line in stream if line.strip()], "task_id")
    with (directory / "evaluated_results.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = lookup(rows)
    require(len(rows) == 120 and set(by_id) == set(generated["rows"]), "Scored one-to-one coverage differs")
    test_rows = set()
    for pid, row in by_id.items():
        generation = generated["rows"][pid]
        state = score_state(row)
        require(all(row[key] == generation[key] for key in ("task_id", "source", "condition", "wording", "extraction_status", "hidden_path", "hidden_sha256")) and row["completion_sha256"] == hashlib.sha256(generation["code"].encode()).hexdigest(), "Scored generation identity differs: " + pid)
        require(int(row["input_tokens"]) == generation["input_tokens"] and int(row["output_tokens"]) == generation["output_tokens"] and csv_bool(row["truncated_at_max_tokens"]) == generation["truncated_at_max_tokens"], "Scored token metadata differs: " + pid)
        category = row["failure_category"]
        code, extracted = generation["code"], generation["extraction_status"]
        source = source_records[row["source"]][row["task_id"]]
        require(generation["source_prompt"] == source["prompt"] and generation["entry_point"] == source["entry_point"], "Benchmark prefix/entry point differs")
        syntax_ok = False
        if extracted == "extracted" and code.strip():
            try:
                ast.parse(source["prompt"] + code)
                syntax_ok = True
            except (SyntaxError, ValueError, TypeError):
                pass
        if category in {"pass", "test_failure"}:
            require(syntax_ok and row["base_status"] in {"pass", "fail"} and row["plus_status"] in {"pass", "fail"}, "Invalid executed-code classification")
            passed = row["base_status"] == row["plus_status"] == "pass"
            require((state == "pass") == passed == csv_bool(row["plus_pass"]) and (category == "pass") == passed and csv_bool(row["base_pass"]) == (row["base_status"] == "pass") and csv_bool(row["plus_extra_pass"]) == (row["plus_status"] == "pass"), "base AND extra rule differs")
            test_rows.add(pid)
        elif category == "syntax_error":
            require(extracted == "extracted" and bool(code.strip()) and not syntax_ok and state == "fail", "Invalid syntax failure classification")
        elif category == "empty":
            require(not code.strip() and state == "fail", "Invalid empty classification")
        elif category == "extraction_failure":
            require(extracted != "extracted" and state == "fail", "Invalid extraction failure classification")
        else:
            require(category in {"infrastructure_error", "pending"} and state == "unknown", "Infrastructure error must remain unknown")
    seen, sealed_dirs = set(), set()
    for path in directory.glob("docker_runs/*/*/*/batch_*/batch_manifest.json"):
        batch = path.parent
        sealed_dirs.add(batch)
        source, condition, wording = batch.relative_to(directory / "docker_runs").parts[:3]
        batch_seal = read_json(path)
        require(all(file_sha(batch / name) == value for name, value in batch_seal["files"].items()), "Batch seal differs")
        samples, raw = read_jsonl(batch / "samples.jsonl"), read_json(batch / "samples_eval_results.json")
        with gzip.open(batch / "dataset.jsonl.gz", "rt", encoding="utf-8") as stream:
            records = [json.loads(line, object_pairs_hook=strict_object) for line in stream if line.strip()]
        tasks = batch_seal["task_ids"]
        require(len(tasks) == len(set(tasks)) and [row["task_id"] for row in samples] == tasks and records == [source_records[source][task] for task in tasks] and set(raw["eval"]) == set(tasks), "Batch source/sample coverage differs")
        immutable[str(path.resolve())] = file_sha(path)
        for filename, digest in batch_seal["files"].items():
            immutable[str((batch / filename).resolve())] = digest
        for sample in samples:
            candidates = [pid for pid, row in generated["rows"].items() if (row["source"], row["task_id"], row["condition"], row["wording"]) == (source, sample["task_id"], condition, wording)]
            require(len(candidates) == 1, "Batch does not identify one prompt")
            pid = candidates[0]
            value = raw["eval"][sample["task_id"]]
            require(pid not in seen and len(value) == 1 and value[0]["task_id"] == sample["task_id"] and sample["completion"] == generated["rows"][pid]["code"] and all(value[0][key] == by_id[pid][key] for key in ("base_status", "plus_status")), "Raw test/code/CSV mismatch")
            seen.add(pid)
        command_ok = False
        for exit_path in batch.glob("attempts/*/exit.json"):
            if read_json(exit_path).get("returncode") != 0:
                continue
            command_path = exit_path.with_name("command.json")
            command = read_json(command_path)
            try:
                command_ok |= all(command[command.index(flag) + 1] == value for flag, value in (("--network", "none"), ("--memory", "4g"), ("--cpus", "2"), ("--pids-limit", "256"), ("--parallel", "1"), ("--dataset", source))) and all(value in command for value in ("--rm", "--read-only", "type=volume,target=/root/.cache,volume-nocopy", "/tmp:rw,nosuid,size=512m", IMAGE))
            except (ValueError, IndexError):
                pass
            immutable[str(exit_path.resolve())] = file_sha(exit_path)
            immutable[str(command_path.resolve())] = file_sha(command_path)
        require(command_ok, "No successful, isolated Docker command recorded for batch")
    require(seen == test_rows and {path.parent for path in directory.glob("docker_runs/*/*/*/batch_*/samples_eval_results.json")} == sealed_dirs, "Missing/extra/unsealed scoring batch")
    groups = defaultdict(list)
    for row in rows:
        groups[(row["source"], row["condition"], row["wording"])].append(row)
    published = {(row["source"], row["condition"], row["wording"]): row for row in summary["groups"]}
    require(len(summary["groups"]) == len(published) == len(groups) == 12, "Scoring summary group coverage differs")
    for key, items in groups.items():
        counts = Counter(score_state(row) for row in items)
        pub = published[key]
        require(pub["n"] == len(items) and pub["passed"] == counts["pass"] and pub["failed"] == counts["fail"] and pub["undetermined"] == counts["unknown"] and pub["observed"] == counts["pass"] + counts["fail"] and pub["categories"] == dict(Counter(row["failure_category"] for row in items)), "Scoring group totals differ")
    counts = Counter(score_state(row) for row in rows)
    require(summary["row_count"] == 120 and summary["task_count"] == 20 and summary["passed"] == counts["pass"] and summary["failed"] == counts["fail"] and summary["undetermined"] == counts["unknown"] and summary["observed"] == counts["pass"] + counts["fail"], "Scoring summary totals differ")
    require(all(file_sha(path) == digest for path, digest in immutable.items()), "Scoring artifacts changed during comparison")
    return by_id


def fraction(count, denominator):
    return float(count) / float(denominator) if denominator else None


def transitions(pairs, field):
    n = len(pairs)
    matrix = {"false_to_false": 0, "false_to_true": 0, "true_to_false": 0, "true_to_true": 0}
    for old, new in pairs:
        before, after = bool(field(old)), bool(field(new))
        matrix[("true" if before else "false") + "_to_" + ("true" if after else "false")] += 1
    old_n = matrix["true_to_false"] + matrix["true_to_true"]
    new_n = matrix["false_to_true"] + matrix["true_to_true"]
    return {"paired_n": n, "old_n": old_n, "new_n": new_n, "old_fraction": fraction(old_n, n), "new_fraction": fraction(new_n, n), "delta_new_minus_old_n": new_n - old_n, "net_reduction_n": old_n - new_n, **matrix}


def generation_metrics(rows):
    seconds = math.fsum(row["generation_seconds"] for row in rows)
    total_tokens = sum(row["output_tokens"] for row in rows)
    return {"n": len(rows), "output_tokens_total": total_tokens, "output_tokens_mean": fraction(total_tokens, len(rows)), "generation_seconds_total": seconds, "tokens_per_second_weighted": float(total_tokens) / float(seconds) if seconds else None, "peak_cuda_allocated_bytes": max((row["peak_cuda_allocated_bytes"] for row in rows), default=None), "peak_cuda_reserved_bytes": max((row["peak_cuda_reserved_bytes"] for row in rows), default=None)}


def paired_summary(ids, old, new, old_score=None, new_score=None):
    pairs = [(old[pid], new[pid]) for pid in ids]
    result = {"paired_answers": len(pairs), "unique_tasks": len({(row["source"], row["task_id"]) for row, _ in pairs}),
              "truncation": transitions(pairs, lambda row: row["truncated_at_max_tokens"]),
              "eos": transitions(pairs, lambda row: row["ended_with_eos"]),
              "missing_thinking_close": transitions(pairs, lambda row: row["extraction_reason"] == "missing_thinking_close"),
              "extracted": transitions(pairs, lambda row: row["extraction_status"] == "extracted"),
              "old_extraction_categories": dict(Counter(row["extraction_status"] for row, _ in pairs)),
              "new_extraction_categories": dict(Counter(row["extraction_status"] for _, row in pairs)),
              "old_extraction_reasons": dict(Counter(row["extraction_reason"] or "none" for row, _ in pairs)),
              "new_extraction_reasons": dict(Counter(row["extraction_reason"] or "none" for _, row in pairs)),
              "old_metrics": generation_metrics([row for row, _ in pairs]), "new_metrics": generation_metrics([row for _, row in pairs])}
    if old_score is not None:
        matrix = {a + "_to_" + b: 0 for a in ("pass", "fail", "unknown") for b in ("pass", "fail", "unknown")}
        for pid in ids:
            matrix[score_state(old_score[pid]) + "_to_" + score_state(new_score[pid])] += 1
        result["tests"] = {"paired_n": len(ids), "transitions": matrix,
                           "old_states": dict(Counter(score_state(old_score[pid]) for pid in ids)),
                           "new_states": dict(Counter(score_state(new_score[pid]) for pid in ids)),
                           "both_observed_n": sum(matrix[a + "_to_" + b] for a in ("pass", "fail") for b in ("pass", "fail")),
                           "improved_fail_to_pass": matrix["fail_to_pass"], "worsened_pass_to_fail": matrix["pass_to_fail"]}
    return result


def compare(args):
    old_config, new_config, inputs, input_by_id = preflight(args)
    files = [Path(args.inputs), Path(args.old_config), Path(args.new_config), Path(args.old_dir) / "results.jsonl", Path(args.new_dir) / "results.jsonl"]
    initial = {str(path.resolve()): file_sha(path) for path in files}
    old = audit_generation(args.old_dir, old_config, inputs, args.old_source)
    new = audit_generation(args.new_dir, new_config, inputs, args.new_source)
    runtime_differences = fixed_identity(old, new)
    # Validate pinned adapter sources and original cache inventory once; both
    # generation configurations and actual adapter identities are shared.
    amap = read_json(old_config["adapter_source_manifest"])
    require(file_sha(old_config["adapter_source_manifest"]) == old_config["adapter_source_manifest_sha256"] and bool(amap) and all(file_sha(Path(old_config["adapter_source_root"]) / name) == digest for name, digest in amap.items()), "Pinned adapter sources differ")
    inventory_path = Path(args.model_inventory) if args.model_inventory else Path(args.old_config).with_name("model_inventory.json")
    inventory = read_json(inventory_path)
    require(inventory["revision"] == REVISION and {"model.safetensors", "tokenizer.json", "chat_template.jinja", "modeling_lfm3.py", "configuration_lfm3.py"}.issubset(inventory["files"]) and all((Path(inventory["cache_path"]) / name).stat().st_size == info["bytes"] and file_sha(Path(inventory["cache_path"]) / name) == info["sha256"] for name, info in inventory["files"].items()), "Original cache inventory differs")
    for key, filename in (("model_class_source", "modeling_lfm3.py"), ("config_class_source", "configuration_lfm3.py")):
        info = old["adapter"][key]
        require(info["source_sha256"] == file_sha(info["source_path"]) == inventory["files"][filename]["sha256"], "Loaded native source differs")
    require(old["template"]["sha256"] == inventory["files"]["chat_template.jinja"]["sha256"], "Template differs from cache inventory")
    require(bool(args.old_score) == bool(args.new_score), "Supply both scoring directories or neither")
    scores = (audit_scores(args.old_score, old, inputs), audit_scores(args.new_score, new, inputs)) if args.old_score else (None, None)
    if args.old_score:
        old_sman = read_json(Path(args.old_score) / "scoring_manifest.json")
        new_sman = read_json(Path(args.new_score) / "scoring_manifest.json")
        for field in ("version", "image", "memory", "timeout", "pass_rule"):
            require(old_sman[field] == new_sman[field], "Scoring identities differ: " + field)
        for name in ("scorer", "v05_scorer", "v05_contract"):
            require(old_sman["files"][name]["sha256"] == new_sman["files"][name]["sha256"], "Scorer source changed: " + name)
        require(old_sman["image_evidence"]["evaluator_source_sha256"] == new_sman["image_evidence"]["evaluator_source_sha256"], "Image evaluator source changed")
    ids = sorted(input_by_id)
    groups = []
    for key in sorted({(row["source"], row["condition"], row["wording"]) for row in inputs}):
        selected = [pid for pid in ids if (input_by_id[pid]["source"], input_by_id[pid]["condition"], input_by_id[pid]["wording"]) == key]
        groups.append({"source": key[0], "condition": key[1], "wording": key[2], **paired_summary(selected, old["rows"], new["rows"], *scores)})
    prefix_mismatches = [pid for pid in ids if old["captures"][pid][:min(len(old["captures"][pid]), len(new["captures"][pid]))] != new["captures"][pid][:min(len(old["captures"][pid]), len(new["captures"][pid]))]]
    hidden_different = [pid for pid in ids if old["rows"][pid]["hidden_sha256"] != new["rows"][pid]["hidden_sha256"]]
    old_eos = [pid for pid in ids if old["rows"][pid]["ended_with_eos"]]
    eos_sequence_different = [pid for pid in old_eos if old["captures"][pid] != new["captures"][pid]]
    old_cap = [pid for pid in ids if old["rows"][pid]["truncated_at_max_tokens"]]
    cap_prefix_different = [pid for pid in old_cap if new["captures"][pid][:len(old["captures"][pid])] != old["captures"][pid]]
    require(all(file_sha(path) == digest for path, digest in initial.items()), "Compared inputs/results changed during audit")
    return {"schema_version": 1, "comparison_experiment_id": args.experiment_id, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(), "comparator_source_sha256": file_sha(__file__),
            "integrity_ok": True, "old_generation_id": Path(args.old_dir).name, "new_generation_id": Path(args.new_dir).name,
            "budgets": {"old": 4096, "new": 6144, "context_limit": 8192}, "identity_files": initial,
            "overall": paired_summary(ids, old["rows"], new["rows"], *scores), "groups": groups,
            "actual_resolved_generation_config_differences": runtime_differences,
            "generated_token_common_prefix": {"paired_n": len(ids), "equal_n": len(ids) - len(prefix_mismatches), "different_n": len(prefix_mismatches), "different_prompt_ids": prefix_mismatches},
            "hidden_file_bitwise_identity": {"paired_n": len(ids), "equal_n": len(ids) - len(hidden_different), "different_n": len(hidden_different), "different_prompt_ids": hidden_different},
            "old_eos_full_sequence_diagnostic": {"paired_n": len(old_eos), "equal_n": len(old_eos) - len(eos_sequence_different), "different_n": len(eos_sequence_different), "different_prompt_ids": eos_sequence_different},
            "old_cap_prefix_diagnostic": {"paired_n": len(old_cap), "equal_n": len(old_cap) - len(cap_prefix_different), "different_n": len(cap_prefix_different), "different_prompt_ids": cap_prefix_different},
            "verified": ["exact 120-to-120 prompt pairing", "20-task 3x2 grid", "config max_new_tokens-only change", "runner AST docstring/one budget-guard-only change", "model/template/parser/hidden measurement/runtime identity", "all row/input/hidden/token seals and finite FP32 vectors", "identical rendered inputs and input token IDs", "configured context bounds and EOS/truncation accounting", "unchanged original adapter/cache hashes"],
            "scoring_verification": "both full saved scoring runs, original source/subsets/batch seals/raw base AND extra/CSV/group totals verified" if args.old_score else "not supplied; no test-pass comparison made",
            "interpretation": "Descriptive output-budget sensitivity on the same 20 tasks and 120 paired answers. No significance test, regression, main-study or politeness-effect claim. Unknown test outcomes remain a separate state.",
            "limits": ["Prompts and saved token IDs are compared without fresh tokenization or rerendering; output strings are not independently redecoded from saved token IDs.", "Generated-token prefix and hidden-file equality are descriptive reproducibility checks; identical nominal settings do not guarantee bitwise reproducibility.", "Current process/OneDrive state is not checked by this artifact-only comparison. No process is started or stopped.", "Timing reflects these recorded runs; operating-system and resource conditions may differ."]}


def markdown(report):
    if not report.get("integrity_ok"):
        return "# 生成予算比較の監査\n\n整合性の確認で停止した。\n\n" + report.get("error", "") + "\n"
    total = report["overall"]
    cut = total["truncation"]
    lines = ["# LFMの生成予算比較", "", "同じ20課題・120回答を、生成上限4096と6144で対応させた記述比較。モデル生成や再採点はこの処理では行っていない。", "",
             f"打切り: {cut['old_n']} / {cut['paired_n']} → {cut['new_n']} / {cut['paired_n']}。解消{cut['true_to_false']}件、残存{cut['true_to_true']}件、新規{cut['false_to_true']}件。", "",
             f"EOS終了: {total['eos']['old_n']} → {total['eos']['new_n']}件。Thinking終了タグの欠損: {total['missing_thinking_close']['old_n']} → {total['missing_thinking_close']['new_n']}件。最終コード抽出: {total['extracted']['old_n']} → {total['extracted']['new_n']}件。", "",
             f"生成トークン計: {total['old_metrics']['output_tokens_total']} → {total['new_metrics']['output_tokens_total']}。生成時間計: {total['old_metrics']['generation_seconds_total']:.2f} → {total['new_metrics']['generation_seconds_total']:.2f}秒。", ""]
    if "tests" in total:
        lines += [f"テスト合格への改善: {total['tests']['improved_fail_to_pass']}件、合格から不合格への変化: {total['tests']['worsened_pass_to_fail']}件。未判定は独立した状態として残す。", ""]
    else:
        lines += ["新旧の採点結果は指定されていないため、テスト合否は比較していない。", ""]
    lines += ["| ベンチマーク | 条件 | 文面 | 対応数 | 打切り 旧→新 | EOS 旧→新 | 抽出 旧→新 |", "|---|---|---|---:|---:|---:|---:|"]
    for row in report["groups"]:
        lines.append(f"| {row['source']} | {row['condition']} | {row['wording']} | {row['paired_answers']} | {row['truncation']['old_n']}→{row['truncation']['new_n']} | {row['eos']['old_n']}→{row['eos']['new_n']} | {row['extracted']['old_n']}→{row['extracted']['new_n']} |")
    lines += ["", "これは生成予算に対する感度の確認であり、522課題の本比較や口調の効果推定とは区別する。詳細な9通りの合否遷移、速度、GPUピークと整合性情報はJSONに保存した。", ""]
    return "\n".join(lines)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-dir", type=Path, required=True)
    parser.add_argument("--new-dir", type=Path, required=True)
    parser.add_argument("--old-config", type=Path, required=True)
    parser.add_argument("--new-config", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--old-source", type=Path, default=ROOT / "tools/lfm_local_calibration_v1/generation.py")
    parser.add_argument("--new-source", type=Path, default=ROOT / "tools/lfm_local_budget_v2/generation.py")
    parser.add_argument("--model-inventory", type=Path)
    parser.add_argument("--old-score", type=Path)
    parser.add_argument("--new-score", type=Path)
    parser.add_argument("--experiment-id")
    parser.add_argument("--research-log", type=Path, default=ROOT / "docs/research_log.md")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--run", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.run:
        preflight(args)
        print(json.dumps({"status": "config_input_source_validated_only", "old_budget": 4096, "new_budget": 6144, "results_read": False}))
        return 0
    registration_gate(args)
    require(args.output_dir is not None, "--output-dir is required for registered comparison")
    output = args.output_dir.resolve()
    for path in (args.old_dir, args.new_dir, args.old_score, args.new_score):
        if path:
            path = Path(path).resolve()
            require(output != path and not output.is_relative_to(path) and not path.is_relative_to(output), "Comparison output must be isolated from generation/scoring directories")
    require(not output.exists() or not any(output.iterdir()), "Use a fresh comparison output directory")
    output.mkdir(parents=True, exist_ok=True)
    try:
        report = compare(args)
    except Exception as exc:
        report = {"integrity_ok": False, "comparison_experiment_id": args.experiment_id, "error": repr(exc), "failure_details": getattr(exc, "details", None), "comparator_source_sha256": file_sha(__file__)}
    (output / "comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "summary.md").write_text(markdown(report), encoding="utf-8")
    print(json.dumps({"integrity_ok": report["integrity_ok"], "error": report.get("error"), "output": str(output)}, ensure_ascii=False))
    return 0 if report["integrity_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
