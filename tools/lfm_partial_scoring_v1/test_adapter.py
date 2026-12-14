"""Artificial fixture checks only. Never read model answers or start Docker."""
from __future__ import annotations

import copy
import gzip
import json
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest.mock import patch

import adapter as a

OWNED = a.ROOT / "outputs/harness_review/LFM_PARTIAL_SCORING_V1"


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(a.canonical(obj))
    return a.pin(path)


def write_lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Deliberately preserve unusual spacing and CRLF; subsets must copy bytes.
    path.write_bytes(b"".join((json.dumps(r, ensure_ascii=False, separators=(", ", ": ")) + "\r\n").encode() for r in rows))
    return a.pin(path)


class Fixture:
    def __init__(self, root, ev):
        self.root, self.ev = root, ev
        root.mkdir(parents=True, exist_ok=True)
        self.inputs = []
        order = list(a.CELLS) + ["mbpp_P_B", "humaneval_R_A", "humaneval_R_B", "mbpp_R_A", "mbpp_R_B"]
        # Put the incomplete HumanEval/P/B tenth item after the prefix of 69.
        cells = []
        for name in order:
            for index in range(10):
                source, condition, wording = name.split("_")
                row = {"prompt_id": f"{name}_{index:02d}", "task_id": f"{source}/{index}",
                       "source": source, "condition": condition, "wording": wording,
                       "source_prompt": "def f():\n", "entry_point": "f", "messages": []}
                if name == "humaneval_P_B" and index == 9:
                    deferred = row
                else:
                    cells.append(row)
        self.inputs = cells[:69] + [deferred] + cells[69:]
        assert len(self.inputs) == 120
        self.rows = []
        for index, inp in enumerate(self.inputs[:69]):
            row = {k: v for k, v in inp.items() if k != "messages"}
            row.update(code="    return 1\n", extraction_status="extracted", input_tokens=12,
                       output_tokens=20, truncated_at_max_tokens=(index == 2), finish_reason="eos",
                       hidden_path=f"prompts/{index}/hidden.npy", hidden_sha256="0" * 64,
                       input_row_sha256=a.row_sha(inp))
            if index in {0, 10, 20, 30}:
                row.update(code="", extraction_status=["empty", "unavailable", "invalid_format", "extracted"][index // 10])
            if index == 40:
                row["code"] = " ???"
            row["result_sha256"] = a.row_sha(row)
            self.rows.append(row)
        files = {}
        parent = root / "parent"
        files["inputs"] = write_lines(parent / "inputs.jsonl", self.inputs)
        files["results"] = write_lines(parent / "results.jsonl", self.rows)
        config = {"model_id": "ARTIFICIAL_ONLY", "max_new_tokens": 6144}
        files["config"] = write_json(parent / "config.json", config)
        files["manifest"] = write_json(parent / "manifest.json", {
            "experiment_id": "EXP-0120", "config": config, "input_rows_sha256": a.row_sha(self.inputs)})
        real_sources = {"scorer": a.ROOT / "tools/lfm_local_calibration_v1/evaluate.py",
                        "v05_contract": a.ROOT / "tools/evalplus_scoring_v05/scoring_contract.py",
                        "v05_scorer": a.ROOT / "tools/evalplus_scoring_v05/run_scorer.py"}
        files.update({k: a.pin(p) for k, p in real_sources.items()})
        evidence = {"docker_image": ev.IMAGE, "image_id": ev.IMAGE.split("@", 1)[1],
                    "evaluator_source_sha256": "a" * 64, "evalplus_version": "ARTIFICIAL"}
        files["image_evidence"] = write_json(root / "image.json", evidence)
        self.records = {}
        self.source_specs = {}
        for source, (filename, release, _) in ev.SOURCE_SPECS.items():
            records = [{"task_id": f"{source}/{i}", "prompt": "def f():\n", "entry_point": "f",
                        "fixture_only": True} for i in range(10)]
            self.records[source] = {r["task_id"]: r for r in records}
            path = root / "datasets" / filename
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(gzip.compress(b"".join(a.canonical(r).replace(b"\n", b" ") + b"\n" for r in records), mtime=0))
            files[source] = a.pin(path)
            self.source_specs[source] = (filename, release, files[source]["sha256"])
        self.old_rows = []
        for inp in self.inputs:
            g = {**inp, "code": "    return 0\n", "extraction_status": "extracted", "hidden_path": "old.npy",
                 "hidden_sha256": "b" * 64, "input_tokens": 12, "output_tokens": 10,
                 "finish_reason": "eos", "truncated_at_max_tokens": False}
            row = ev.precheck(g, "def f():\n")
            ev.apply_status(row, {"base_status": "pass", "plus_status": "pass"})
            self.old_rows.append(row)
        (root / "old").mkdir()
        ev.snapshot(root / "old", self.old_rows, status="completed")
        files["old_csv"] = a.pin(root / "old/evaluated_results.csv")
        files["old_summary"] = a.pin(root / "old/evaluation_summary.json")
        files["old_manifest"] = write_json(root / "old/scoring_manifest.json", {"experiment_id": "EXP-0119"})
        python = str(Path(sys.executable).resolve())
        files["runtime"] = write_json(root / "runtime.json", {
            "host_python_executable": python, "host_python_version": sys.version,
            "host_platform": platform.platform()})
        self.spec = {"version": a.VERSION, "score_experiment_id": "EXP-9999", "generation_root": str(parent),
                     "files": files, "expected_ids": [r["prompt_id"] for r in self.rows], "planned_count": 120,
                     "score_root": str(root / "scores"), "python": python, "docker": str(root / "not-a-docker.exe")}
        self.spec_path = root / "spec.json"
        write_json(self.spec_path, self.spec)
        self.pins = {name: info["sha256"] for name, info in files.items() if name not in ev.SOURCE_SPECS}

    def scoring(self, partition):
        value = a.read_json(partition)
        by_id = a.lookup(self.rows)
        for job in value["jobs"]:
            manifest = job["expected_scoring_manifest"]
            output = Path(manifest["output_dir"])
            write_json(output / "scoring_manifest.json", manifest)
            prepared = {pid: self.ev.precheck(by_id[pid], "def f():\n") for pid in job["prompt_ids"]}
            candidates = sorted((by_id[pid] for pid in job["prompt_ids"] if prepared[pid]["failure"] is None), key=lambda r: r["task_id"])
            for index, start in enumerate(range(0, len(candidates), 5), 1):
                rows = candidates[start:start + 5]
                source, condition, wording = job["cell_id"].split("_")
                batch = output / "docker_runs" / source / condition / wording / f"batch_{index:04d}"
                batch.mkdir(parents=True)
                dataset = "".join(json.dumps(self.records[source][r["task_id"]], ensure_ascii=False) + "\n" for r in rows)
                (batch / "dataset.jsonl.gz").write_bytes(gzip.compress(dataset.encode(), mtime=0))
                write_lines(batch / "samples.jsonl", [{"task_id": r["task_id"], "completion": r["code"]} for r in rows])
                raw = {"eval": {r["task_id"]: [{"task_id": r["task_id"], "base_status": "pass",
                                                 "plus_status": "fail" if r["task_id"].endswith("/1") else "pass"}] for r in rows}}
                write_json(batch / "samples_eval_results.json", raw)
                self.ev.contract.seal_batch(batch, [r["task_id"] for r in rows])
                attempt = batch / "attempts/artificial"
                write_json(attempt / "exit.json", {"returncode": 0})
                write_json(attempt / "command.json", self.ev.docker_command(
                    docker=Path(manifest["docker"]), run_dir=batch, source=source, memory="4g", cidfile=attempt / "container.cid"))
                for r in rows:
                    self.ev.apply_status(prepared[r["prompt_id"]], {k: raw["eval"][r["task_id"]][0][k] for k in ("base_status", "plus_status")})
            self.ev.snapshot(output, [prepared[pid] for pid in job["prompt_ids"]], status="completed")
        return value


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = a.evaluator()

    def setUp(self):
        OWNED.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="artificial-", dir=OWNED)
        self.root = Path(self.temp.name).resolve()
        self.fixture = Fixture(self.root, self.ev)
        self.p1 = patch.object(a, "PINS", self.fixture.pins)
        self.p2 = patch.object(self.ev, "SOURCE_SPECS", self.fixture.source_specs)
        self.p3 = patch("subprocess.run", side_effect=AssertionError("Process execution forbidden in fixtures"))
        self.p1.start(); self.p2.start(); self.p3.start()

    def tearDown(self):
        self.p3.stop(); self.p2.stop(); self.p1.stop()
        self.temp.cleanup()

    def freeze(self):
        result = a.freeze(self.fixture.spec_path, self.root / "frozen", self.ev)
        self.partition = Path(result["path"])
        self.hash = result["sha256"]
        return a.verify(self.partition, self.hash, self.ev)[0]

    def merged(self):
        return a.merge(self.partition, self.hash, self.root / "merged", self.ev)

    def test_bytes_union_and_full_artificial_merge(self):
        value = self.freeze()
        self.assertEqual(sorted(len(j["prompt_ids"]) for j in value["jobs"]), [9, 10, 10, 10, 10, 10, 10])
        self.fixture.scoring(self.partition)
        before = a.tree_inventory(self.fixture.spec["score_root"])
        result = self.merged()
        self.assertEqual(sum(result["new_counts"].values()), 69)
        self.assertEqual(result["new_counts"]["unknown"], 0)
        self.assertEqual(result["not_generated_count"], 51)
        self.assertEqual(a.tree_inventory(self.fixture.spec["score_root"]), before)

    def test_not_started_cells_unknown_even_empty(self):
        self.freeze()
        self.assertEqual(self.merged()["new_counts"], {"pass": 0, "fail": 0, "unknown": 69})

    def test_duplicate_expected_ids(self):
        self.fixture.spec["expected_ids"][1] = self.fixture.spec["expected_ids"][0]
        write_json(self.fixture.spec_path, self.fixture.spec)
        with self.assertRaises(ValueError): self.freeze()

    def test_duplicate_or_missing_generation(self):
        for rows in (self.fixture.rows[:-1], self.fixture.rows + self.fixture.rows[:1]):
            self.fixture.spec["files"]["results"] = write_lines(self.root / "parent/results.jsonl", rows)
            self.fixture.pins["results"] = self.fixture.spec["files"]["results"]["sha256"]
            write_json(self.fixture.spec_path, self.fixture.spec)
            with self.assertRaises(ValueError): self.freeze()

    def test_bad_result_and_input_seals(self):
        for field in ("input_row_sha256", "result_sha256"):
            rows = copy.deepcopy(self.fixture.rows)
            rows[1][field] = "f" * 64
            if field == "input_row_sha256":
                rows[1]["result_sha256"] = a.row_sha({k: v for k, v in rows[1].items() if k != "result_sha256"})
            self.fixture.spec["files"]["results"] = write_lines(self.root / "parent/results.jsonl", rows)
            self.fixture.pins["results"] = self.fixture.spec["files"]["results"]["sha256"]
            write_json(self.fixture.spec_path, self.fixture.spec)
            with self.assertRaisesRegex(ValueError, "row seal"): self.freeze()

    def test_stale_parent_hash_and_identity(self):
        (self.root / "parent/config.json").write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "Pinned file changed"): self.freeze()

    def test_rehashed_different_parent_identity(self):
        config = {"model_id": "DIFFERENT_ARTIFICIAL_IDENTITY", "max_new_tokens": 6144}
        info = write_json(self.root / "parent/config.json", config)
        self.fixture.spec["files"]["config"] = info
        self.fixture.pins["config"] = info["sha256"]
        write_json(self.fixture.spec_path, self.fixture.spec)
        with self.assertRaisesRegex(ValueError, "Parent immutable identity"): self.freeze()

    def test_subset_tamper_and_manifest_hash(self):
        value = self.freeze()
        with self.assertRaisesRegex(ValueError, "manifest hash"):
            a.verify(self.partition, "0" * 64, self.ev)
        path = self.partition.parent / next(iter(value["files"]))
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "file hash"):
            a.verify(self.partition, self.hash, self.ev)

    def test_no_overwrite_or_resume(self):
        self.freeze()
        with self.assertRaisesRegex(ValueError, "existing output"): self.freeze()
        self.merged()
        with self.assertRaisesRegex(ValueError, "existing output"): self.merged()

    def test_changed_argv_even_rehashed_refused(self):
        value = self.freeze()
        value["jobs"][0]["argv"][-2] = "99"
        write_json(self.partition, value)
        with self.assertRaisesRegex(ValueError, "argv differs"):
            a.verify(self.partition, a.file_sha(self.partition), self.ev)

    def test_different_score_identity_and_lock_refused(self):
        self.freeze()
        value = self.fixture.scoring(self.partition)
        directory = Path(value["jobs"][0]["expected_scoring_manifest"]["output_dir"])
        manifest = a.read_json(directory / "scoring_manifest.json")
        manifest["timeout"] += 1
        write_json(directory / "scoring_manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "immutable identity"): self.merged()
        write_json(directory / "scoring_manifest.json", value["jobs"][0]["expected_scoring_manifest"])
        (directory / "evaluation.lock").write_text("stale artificial lock")
        with self.assertRaisesRegex(ValueError, "lock"): self.merged()

    def corrupt_batch(self, mode):
        self.freeze()
        self.fixture.scoring(self.partition)
        batch = next(Path(self.fixture.spec["score_root"]).glob("*/docker_runs/*/*/*/batch_*"))
        raw_path = batch / "samples_eval_results.json"
        if mode == "bad_hash": raw_path.write_bytes(raw_path.read_bytes() + b" ")
        elif mode == "missing_raw": raw_path.unlink()
        elif mode == "unsealed": (batch / "batch_manifest.json").unlink()
        elif mode == "unknown":
            raw = a.read_json(raw_path)
            next(iter(raw["eval"].values()))[0]["base_status"] = "OOM"
            write_json(raw_path, raw)
            seal = a.read_json(batch / "batch_manifest.json")
            seal["files"]["samples_eval_results.json"] = a.file_sha(raw_path)
            write_json(batch / "batch_manifest.json", seal)
        elif mode == "docker_failure": write_json(batch / "attempts/artificial/exit.json", {"returncode": 137})
        elif mode == "isolation":
            command_path = batch / "attempts/artificial/command.json"
            command = a.read_json(command_path)
            command[command.index("--network") + 1] = "host"
            write_json(command_path, command)
        elif mode == "corrupt_dataset":
            dataset = batch / "dataset.jsonl.gz"
            dataset.write_bytes(b"not-a-gzip")
            seal_path = batch / "batch_manifest.json"
            seal = a.read_json(seal_path)
            seal["files"]["dataset.jsonl.gz"] = a.file_sha(dataset)
            write_json(seal_path, seal)
        return self.merged()

    def test_bad_batch_hash_unknown(self): self.assertEqual(self.corrupt_batch("bad_hash")["new_counts"]["unknown"], 5)
    def test_missing_raw_unknown(self): self.assertEqual(self.corrupt_batch("missing_raw")["new_counts"]["unknown"], 5)
    def test_unsealed_raw_unknown(self): self.assertEqual(self.corrupt_batch("unsealed")["new_counts"]["unknown"], 5)
    def test_unknown_raw_status_unknown(self): self.assertEqual(self.corrupt_batch("unknown")["new_counts"]["unknown"], 5)
    def test_docker_oom_unknown(self): self.assertEqual(self.corrupt_batch("docker_failure")["new_counts"]["unknown"], 5)
    def test_changed_isolation_unknown(self): self.assertEqual(self.corrupt_batch("isolation")["new_counts"]["unknown"], 5)
    def test_corrupt_dataset_unknown(self): self.assertEqual(self.corrupt_batch("corrupt_dataset")["new_counts"]["unknown"], 5)

    def test_csv_missing_duplicate_and_wrong_code_refused(self):
        self.freeze()
        value = self.fixture.scoring(self.partition)
        directory = Path(value["jobs"][0]["expected_scoring_manifest"]["output_dir"])
        path = directory / "evaluated_results.csv"
        original = path.read_bytes()
        data = original.splitlines(keepends=True)
        for invalid in (b"".join(data[:-1]), original + data[-1], original.replace(b"extracted", b"invalid_format", 1)):
            path.write_bytes(invalid)
            with self.assertRaises(ValueError): self.merged()
        path.write_bytes(original)

    def test_summary_mismatch_and_extra_batch_refused(self):
        self.freeze()
        value = self.fixture.scoring(self.partition)
        directory = Path(value["jobs"][0]["expected_scoring_manifest"]["output_dir"])
        path = directory / "evaluation_summary.json"
        original = path.read_bytes()
        report = a.read_json(path); report["passed"] += 1
        write_json(path, report)
        with self.assertRaisesRegex(ValueError, "Summary/CSV"): self.merged()
        path.write_bytes(original)
        (directory / "docker_runs/humaneval/N/A/batch_9999").mkdir()
        with self.assertRaisesRegex(ValueError, "Unexpected scoring batch"): self.merged()

    def test_old_exact_join_metadata_refused(self):
        path = self.root / "old/evaluated_results.csv"
        # Use another already-present task so summary counts still agree; the
        # exact-ID metadata join itself must reject this mispairing.
        path.write_bytes(path.read_bytes().replace(b"humaneval/0", b"humaneval/1", 1))
        self.fixture.spec["files"]["old_csv"] = a.pin(path)
        self.fixture.pins["old_csv"] = a.file_sha(path)
        write_json(self.fixture.spec_path, self.fixture.spec)
        self.freeze()
        with self.assertRaisesRegex(ValueError, "Old exact-ID metadata"): self.merged()

    def test_partial_cell_missing_snapshot_unknown(self):
        value = self.freeze()
        job = value["jobs"][0]
        directory = Path(job["expected_scoring_manifest"]["output_dir"])
        write_json(directory / "scoring_manifest.json", job["expected_scoring_manifest"])
        report = self.merged()
        self.assertEqual(report["new_counts"]["unknown"], 69)
        self.assertIn("missing_snapshot", report["cell_audit_issues"][job["cell_id"]])

    def test_interruption_after_seal_keeps_snapshot_unknown(self):
        self.freeze()
        value = self.fixture.scoring(self.partition)
        job = value["jobs"][0]
        by_id = a.lookup(self.fixture.rows)
        pending = [self.ev.precheck(by_id[pid], "def f():\n") for pid in job["prompt_ids"]]
        self.ev.snapshot(Path(job["expected_scoring_manifest"]["output_dir"]), pending,
                         status="interrupted", error="ARTIFICIAL crash after seal before snapshot")
        report = self.merged()
        self.assertEqual(report["new_counts"]["unknown"], 9)
        self.assertTrue(all("sealed_raw_not_reflected" in issue for issue in report["cell_audit_issues"][job["cell_id"]]))
        self.assertEqual(report["cell_execution_states"][job["cell_id"]]["status"], "interrupted")

    def test_wrong_scoring_host_refused(self):
        self.freeze()
        with patch.object(a.sys, "version", "DIFFERENT_ARTIFICIAL_PYTHON"):
            with self.assertRaisesRegex(ValueError, "precheck host differs"): self.merged()

    def test_unknown_csv_encoding_not_truthiness(self):
        for value in ("False", "True", "2"):
            with self.assertRaises(ValueError): a.state({"failure": value})
        self.assertEqual(a.state({"failure": "", "failure_category": "pending"}), "unknown")
        self.assertEqual(a.state({"failure": "1", "failure_category": "empty"}), "fail")

    def test_strict_json_and_trailing_row(self):
        for data in (b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.assertRaises(ValueError): a.decode(data)
        with self.assertRaises(ValueError): a.lines(b'{"prompt_id":"x"}')


if __name__ == "__main__":
    unittest.main(verbosity=2)
