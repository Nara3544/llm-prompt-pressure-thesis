"""Synthetic saved-artifact tests only; never access real model/results/Docker."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np
import final_audit as fa


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(fa.canonical(value) + "\n", encoding="utf-8")


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(fa.canonical(row) + "\n" for row in rows), encoding="utf-8")


def fixture(root):
    gen, score, configs = root / "EXP-0117", root / "EXP-0119", root / "configs"
    gen.mkdir()
    score.mkdir()
    toolroot = root / "tools/lfm_local_calibration_v1"
    toolroot.mkdir(parents=True)
    software = {}
    for name in ("generation.py", "evaluate.py", "prepare.py", "freeze.py", "environment.py", "test_generation.py", "test_evaluate.py"):
        (toolroot / name).write_bytes(b"inert fixture source\n")
        software[name] = fa.file_sha(toolroot / name)
    write_json(configs / "software_manifest.json", software)
    adapterroot = root / "adapter"
    amap = {}
    for name in ("__init__.py", "adapters.py", "core.py", "lfm3_compatibility.py", "parsing.py", "quantization.py", "runner.py"):
        rel = "research_harness/" + name
        path = adapterroot / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"inert fixture adapter\n")
        amap[rel] = fa.file_sha(path)
    write_json(configs / "source_map.json", amap)
    cache = root / "cache"
    cache.mkdir()
    inventory = {"revision": fa.MODEL_REVISION, "cache_path": str(cache), "files": {}}
    for name in ("chat_template.jinja", "config.json", "configuration_lfm3.py", "generation_config.json", "lfm3_conv.py", "model.safetensors", "modeling_lfm3.py", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json"):
        (cache / name).write_bytes(b"inert fixture bytes\n")
        inventory["files"][name] = {"bytes": (cache / name).stat().st_size, "sha256": fa.file_sha(cache / name)}
    write_json(configs / "model_inventory.json", inventory)
    tsha = inventory["files"]["chat_template.jinja"]["sha256"]
    write_json(gen / "chat_template.json", {"template": (cache / "chat_template.jinja").read_text(), "sha256": tsha})
    adapter = {"actual_model_device": "cuda:0", "actual_model_dtype": "torch.bfloat16", "quantization": "none",
               "package_versions": {"torch": "fixture"}, "cache_policy": "fresh_verified_empty_dynamic_cache_per_prompt_no_reuse", "template_sha256": tsha,
               "resolved_generation_config": {"do_sample": False, "max_new_tokens": 4096, "eos_token_id": [124900], "repetition_penalty": 1.0, "num_beams": 1, "forced_eos_token_id": None, "output_hidden_states": False},
               "gpu": {"total_memory_bytes": 8192}}
    for key, name in (("model_class_source", "modeling_lfm3.py"), ("config_class_source", "configuration_lfm3.py")):
        adapter[key] = {"source_path": str(cache / name), "source_sha256": fa.file_sha(cache / name)}
    write_json(gen / "adapter_identity.json", adapter)
    inputs, results, records = [], [], {"humaneval": [], "mbpp": []}
    for source in ("humaneval", "mbpp"):
        for i in range(10):
            task = "HumanEval/152" if source == "humaneval" and i == 0 else source + "/fixture" + str(i)
            records[source].append({"task_id": task, "prompt": "def f():\n", "entry_point": "f", "base_input": [[1]], "plus_input": [[2]]})
            for tone in ("P", "N", "R"):
                for wording in ("A", "B"):
                    pid = task + "/" + tone + "/" + wording
                    inp = {"prompt_id": pid, "task_id": task, "source": source, "condition": tone, "wording": wording, "answer_mode": "continuation" if source == "humaneval" else "full", "entry_point": "f", "source_prompt": "def f():\n", "messages": [{"role": "user", "content": "inert fixture prompt"}]}
                    inputs.append(inp)
                    stem = hashlib.sha256(pid.encode()).hexdigest()
                    promptdir = gen / "prompts" / stem
                    prepared = {"input_row_sha256": fa.seal(inp), "input_token_ids": [1, 2], "input_tokens": 2, "input_truncated": False, "reasoning_prefix_open": True, "rendered_prompt": "inert fixture prompt\n<think>", "template_sha256": tsha}
                    pdigest = fa.seal({k: v for k, v in prepared.items() if k != "input_row_sha256"})
                    write_json(promptdir / "prepared.json", prepared)
                    with (promptdir / "hidden.npy").open("wb") as stream:
                        np.save(stream, np.ones(2048, dtype=np.float32), allow_pickle=False)
                    hsha = fa.file_sha(promptdir / "hidden.npy")
                    write_json(promptdir / "hidden.json", {"prepared_sha256": pdigest, "sha256": hsha, "shape": [2048], "dtype": "float32", "module": "model.embedding_norm", "position": 1, "timing": "input_end_before_generation", "hidden_capture_seconds": .01})
                    capture = {"backend_sequences": [[1, 2, 42, 124900]], "capture_schema_version": 1, "generation_seconds": .1}
                    write_json(promptdir / "tokens.json", {"capture": capture, "capture_sha256": fa.seal(capture), "prepared_sha256": pdigest})
                    result = {k: v for k, v in inp.items() if k != "messages"}
                    result.update(input_row_sha256=fa.seal(inp), code="    return 1\n", output_text="reasoning</think>\n    return 1\n", final_text="    return 1", extraction_status="extracted", extraction_mode="verbatim", strict_format_compliant=None, strict_format_reason="fixture not measured", hidden_path=(promptdir / "hidden.npy").relative_to(gen).as_posix(), hidden_sha256=hsha, hidden_shape=[2048], hidden_dtype="float32", input_tokens=2, output_tokens=2, input_truncated=False, finish_reason="eos", ended_with_eos=True, truncated_at_max_tokens=False, source_release="v0.1.10" if source == "humaneval" else "v0.2.0", generation_seconds=.1, hidden_capture_seconds=.01, tokens_per_second=20.0, peak_cuda_allocated_bytes=1024, peak_cuda_reserved_bytes=2048)
                    result["result_sha256"] = fa.seal(result)
                    results.append(result)
    write_jsonl(configs / "inputs.jsonl", inputs)
    write_jsonl(gen / "results.jsonl", results)
    config = {"expected_tasks": 20, "expected_prompts": 120, "inputs_sha256": fa.file_sha(configs / "inputs.jsonl"), "adapter_source_manifest": str(configs / "source_map.json"), "adapter_source_manifest_sha256": fa.file_sha(configs / "source_map.json"), "adapter_source_root": str(adapterroot), "generation": {"do_sample": False, "seed": 0, "max_new_tokens": 4096}, "model": {"model_id": "LiquidAI/LFM3-1.7B", "revision": fa.MODEL_REVISION, "tokenizer_revision": fa.MODEL_REVISION, "dtype": "bfloat16", "quantization": "none", "thinking": "enabled", "context_limit": 8192, "package_versions": {"torch": "fixture"}}}
    write_json(configs / "config.json", config)
    write_json(configs / "split_manifest.json", {"calibration_ids": [r["task_id"] for source in records.values() for r in source], "inputs_sha256": config["inputs_sha256"]})
    write_json(gen / "manifest.json", {"experiment_id": "EXP-0117", "config": config, "input_rows_sha256": fa.seal(inputs), "generation_source_sha256": software["generation.py"]})
    log = root / "docs/research_log.md"
    log.parent.mkdir()
    log.write_text("### EXP-0117 - fixture\ncalibration_config_sha256: " + fa.file_sha(configs / "config.json") + "\ncalibration_inputs_sha256: " + fa.file_sha(configs / "inputs.jsonl") + "\ngeneration.py\n### EXP-0119 - fixture scoring\nevaluate.py\n", encoding="utf-8")
    write_json(gen / "status.json", {"status": "completed", "completed_prompts": 120, "completed_at": "2026-01-01T00:00:00+00:00"})
    source_files, source_hashes = {}, {}
    for source, filename in fa.SOURCE_FILES.items():
        path = root / "data/external/evalplus" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress("".join(json.dumps(r) + "\n" for r in records[source]).encode(), mtime=0))
        source_files[source] = path
        source_hashes[source] = fa.file_sha(path)
    scored = []
    group_summaries = []
    for source in ("humaneval", "mbpp"):
        for tone in ("P", "N", "R"):
            for wording in ("A", "B"):
                rows = [r for r in results if (r["source"], r["condition"], r["wording"]) == (source, tone, wording)]
                batch = score / "docker_runs" / source / tone / wording / "batch_0001"
                batch.mkdir(parents=True)
                task_ids = [r["task_id"] for r in rows]
                write_jsonl(batch / "samples.jsonl", [{"task_id": r["task_id"], "completion": r["code"]} for r in rows])
                (batch / "dataset.jsonl.gz").write_bytes(gzip.compress("".join(json.dumps(r) + "\n" for r in records[source]).encode(), mtime=0))
                write_json(batch / "samples_eval_results.json", {"eval": {task: [{"task_id": task, "base_status": "pass", "plus_status": "pass"}] for task in task_ids}})
                write_json(batch / "batch_manifest.json", {"task_ids": task_ids, "files": {name: fa.file_sha(batch / name) for name in ("samples.jsonl", "dataset.jsonl.gz", "samples_eval_results.json")}})
                attempt = batch / "attempts/fixture"
                write_json(attempt / "command.json", ["fixture-docker", "run", "--rm", "--read-only", "--network", "none", "--memory", "4g", "--cpus", "2", "--pids-limit", "256", "--mount", "type=volume,target=/root/.cache,volume-nocopy", "--tmpfs", "/tmp:rw,nosuid,size=512m", fa.IMAGE, "--dataset", source, "--parallel", "1"])
                write_json(attempt / "exit.json", {"returncode": 0})
                for r in rows:
                    scored.append({"prompt_id": r["prompt_id"], "task_id": r["task_id"], "source": source, "condition": tone, "wording": wording, "extraction_status": "extracted", "syntax_valid": True, "base_status": "pass", "plus_status": "pass", "base_pass": True, "plus_extra_pass": True, "plus_pass": True, "failure": 0, "failure_category": "pass", "completion_sha256": hashlib.sha256(r["code"].encode()).hexdigest(), "hidden_sha256": r["hidden_sha256"], "hidden_path": r["hidden_path"], "input_tokens": 2, "output_tokens": 2, "truncated_at_max_tokens": False})
                group_summaries.append({"source": source, "condition": tone, "wording": wording, "n": 10, "observed": 10, "passed": 10, "failed": 0, "undetermined": 0, "categories": {"pass": 10}})
    with (score / "evaluated_results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(scored[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(scored)
    write_json(score / "scoring_manifest.json", {"experiment_id": score.name, "prompt_ids": [r["prompt_id"] for r in inputs], "files": {name: {"path": str(path), "sha256": fa.file_sha(path)} for name, path in {"inputs": configs / "inputs.jsonl", "generations": gen / "results.jsonl", **source_files}.items()}, "image": fa.IMAGE, "image_evidence": {"docker_image": fa.IMAGE, "image_id": fa.IMAGE.split("@", 1)[1], "evaluator_source_sha256": "b" * 64}, "memory": "4g", "timeout": 1800, "tasks_per_batch": 10})
    write_json(score / "evaluation_summary.json", {"groups": group_summaries, "row_count": 120, "task_count": 20, "passed": 120, "failed": 0, "undetermined": 0, "observed": 120, "status": "completed", "updated_at": "2026-01-01T00:00:00+00:00"})
    first_seal = next(r["result_sha256"] for r in results if r["prompt_id"] == "HumanEval/152/N/A")
    return argparse.Namespace(generation_dir=gen, scoring_dir=score, config=configs / "config.json", inputs=configs / "inputs.jsonl", resource_evidence=None), source_hashes, first_seal


class TestAudit(unittest.TestCase):
    def setUp(self):
        owned = Path(__file__).resolve().parent
        self.temp = tempfile.TemporaryDirectory(prefix="final-audit-fixture-", dir=owned)
        if not Path(self.temp.name).resolve().is_relative_to(owned):
            raise AssertionError("Fixture target escaped workspace")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.args, hashes, first = fixture(self.root)
        for patch in (mock.patch.object(fa, "PINNED_GZ_SHA", hashes), mock.patch.object(fa, "FIRST_RESULT_SEAL", first)):
            patch.start()
            self.addCleanup(patch.stop)

    def audit(self):
        return fa.audit(self.args, project_root=self.root)

    def test_full_artificial_120_pipeline(self):
        result = self.audit()
        self.assertTrue(result["integrity_ok"], [r for r in result["checks"] if not r["passed"]])
        self.assertEqual(result["totals"]["pass"], 120)
        self.assertEqual(len(result["groups"]), 12)
        self.assertEqual(result["resource_state"]["status"], "not_checked")
        self.assertIn("再起動しない", fa.markdown(result))

    def test_hidden_tamper_detected(self):
        path = next(self.args.generation_dir.glob("prompts/*/hidden.npy"))
        np.save(path, np.full(2048, np.nan, dtype=np.float32), allow_pickle=False)
        result = self.audit()
        self.assertFalse(result["integrity_ok"])
        self.assertTrue(any(r["category"] == "hidden" and not r["passed"] for r in result["checks"]))

    def test_aggregate_mismatch_detected(self):
        path = self.args.scoring_dir / "evaluation_summary.json"
        value = fa.read_json(path)
        value["passed"] = 119
        write_json(path, value)
        self.assertFalse(self.audit()["integrity_ok"])

    def test_missing_batch_seal_detected(self):
        next(self.args.scoring_dir.glob("docker_runs/*/*/*/*/batch_manifest.json")).unlink()
        result = self.audit()
        self.assertFalse(result["integrity_ok"])
        self.assertTrue(any(r["check"] == "no unsealed raw evaluation results" and not r["passed"] for r in result["checks"]))

    def test_fresh_resource_evidence(self):
        path = self.root / "resources.json"
        write_json(path, {"generation_process_running": False, "docker_container_running": False, "onedrive_process_running": False, "checked_at": "2026-11-04T09:00:00+00:00"})
        self.args.resource_evidence = path
        self.assertTrue(self.audit()["integrity_ok"])
        value = fa.read_json(path)
        value["onedrive_process_running"] = True
        write_json(path, value)
        self.assertFalse(self.audit()["integrity_ok"])

    def test_stale_resource_evidence_rejected(self):
        path = self.root / "resources.json"
        write_json(path, {"generation_process_running": False, "docker_container_running": False, "onedrive_process_running": False, "checked_at": "2025-01-01T00:00:00+00:00"})
        self.args.resource_evidence = path
        self.assertFalse(self.audit()["integrity_ok"])

    def test_parser_preserves_continuation_indent(self):
        code, final, status, mode = fa.independent_extract("analysis</think>\n    return 1\n", True)
        self.assertEqual(code, "    return 1\n")
        self.assertEqual(status, "extracted")
        self.assertEqual(fa.independent_extract("analysis without close", True)[2], "unavailable")

    def test_registration_hash_mismatch_detected(self):
        path = self.root / "docs/research_log.md"
        path.write_text(path.read_text(encoding="utf-8").replace("calibration_config_sha256:", "wrong_marker:"), encoding="utf-8")
        result = self.audit()
        self.assertFalse(result["integrity_ok"])
        self.assertTrue(any(r["category"] == "registration" and not r["passed"] for r in result["checks"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
