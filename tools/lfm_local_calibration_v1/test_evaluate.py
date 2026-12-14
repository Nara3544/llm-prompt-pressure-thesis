"""Artificial fixtures only; no model, real benchmark evaluation or Docker calls."""
import argparse
import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import evaluate as ev


def sealed(item, **extra):
    row = {**item, "code": "    return 1\n", "extraction_status": "extracted",
           "truncated_at_max_tokens": False, "input_row_sha256": ev.generation_digest(item), **extra}
    row["result_sha256"] = ev.generation_digest(row)
    return row


def rows():
    inputs, outputs = [], []
    for condition in ("P", "N", "R"):
        item = dict(prompt_id=f"fixture/{condition}/A", task_id="Fixture/0", source="humaneval", condition=condition, wording="A")
        inputs.append(item)
        outputs.append(sealed(item))
    return inputs, outputs


class Tests(unittest.TestCase):
    def setUp(self):
        owned = Path(__file__).resolve().parent
        self.temp = tempfile.TemporaryDirectory(prefix="lfm-eval-fixture-", dir=owned)
        if not Path(self.temp.name).resolve().is_relative_to(owned):
            raise AssertionError("Fixture cleanup target escaped owned workspace")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.no_process = mock.patch.object(ev.subprocess, "run", side_effect=AssertionError("Process prohibited in artificial fixture"))
        self.no_process.start()
        self.addCleanup(self.no_process.stop)

    def setup_run(self):
        inp, out = rows()
        (self.root / "inputs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in inp), encoding="utf-8")
        (self.root / "gen.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out), encoding="utf-8")
        source = self.root / "sources"
        source.mkdir()
        specs = {}
        for name in ("humaneval", "mbpp"):
            filename = name + ".jsonl.gz"
            record = {"task_id": "Fixture/0", "prompt": "def f():\n", "entry_point": "f", "base_input": [[1]], "plus_input": [[2]]}
            content = gzip.compress((json.dumps(record) + "\n").encode(), mtime=0)
            (source / filename).write_bytes(content)
            specs[name] = (filename, "fixture-v1", hashlib.sha256(content).hexdigest())
        evidence = self.root / "image.json"
        evidence.write_text(json.dumps({"docker_image": ev.IMAGE, "image_id": "sha256:" + "a" * 64,
                                        "evaluator_source_sha256": "b" * 64, "evalplus_version": "fixture"}), encoding="utf-8")
        docker = self.root / "fixture-docker.exe"
        docker.write_bytes(b"not executable fixture")
        (self.root / "docs").mkdir()
        (self.root / "docs/research_log.md").write_text("### EXP-9999 - artificial fixture only\n", encoding="utf-8")
        patch = mock.patch.object(ev, "SOURCE_SPECS", specs)
        patch.start()
        self.addCleanup(patch.stop)
        return argparse.Namespace(inputs=self.root / "inputs.jsonl", generations=self.root / "gen.jsonl",
                                  output_dir=self.root / "scored", experiment_id="EXP-9999", image_evidence=evidence,
                                  source_root=source, docker=docker, container_memory="4g", tasks_per_batch=5,
                                  timeout=30, run=True)

    def fake_image(self, *args, **kwargs):
        return argparse.Namespace(returncode=0, stdout="sha256:" + "a" * 64 + "\n", stderr="")

    def fake_score(self, *, run_dir, **kwargs):
        task_ids = [json.loads(line)["task_id"] for line in (run_dir / "samples.jsonl").read_text().splitlines()]
        payload = {"eval": {task: [{"task_id": task, "base_status": "pass", "plus_status": "pass"}] for task in task_ids}}
        (run_dir / "samples_eval_results.json").write_text(json.dumps(payload), encoding="utf-8")

    def test_exact_input_coverage(self):
        inp, out = rows()
        self.assertEqual(len(ev.validate_inputs(inp, out)), 3)
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp, out[:-1])

    def test_metadata_and_duplicate_rejection(self):
        inp, out = rows()
        out[0]["wording"] = "B"
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp, out)
        inp, out = rows()
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp + [inp[0]], out)

    def test_incomplete_factorial_input_rejected(self):
        inp, out = rows()
        extra = {**inp[0], "prompt_id": "different-task", "task_id": "Fixture/1"}
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp + [extra], out + [sealed(extra)])

    def test_edited_generation_or_input_seal_rejected(self):
        inp, out = rows()
        out[0]["code"] = "    return 42\n"
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp, out)
        inp, out = rows()
        inp[0]["messages"] = [{"role": "user", "content": "changed task"}]
        with self.assertRaises(ValueError):
            ev.validate_inputs(inp, out)

    def test_incomplete_jsonl_tail_rejected(self):
        path = self.root / "incomplete.jsonl"
        path.write_text('{"prompt_id":"fixture"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            ev.load_jsonl(path)

    def test_unavailable_empty_and_invalid_format_fail(self):
        for value, category in (("unavailable", "extraction_failure"), ("invalid_format", "extraction_failure"), ("empty", "empty")):
            row = {"code": "deliberately ignored", "extraction_status": value}
            result = ev.precheck(row, "def f():\n")
            self.assertEqual(result["failure"], 1)
            self.assertEqual(result["failure_category"], category)

    def test_syntax_never_executes_host_code(self):
        result = ev.precheck({"code": "raise RuntimeError('must not execute')\n", "extraction_status": "extracted"}, "")
        self.assertIsNone(result["failure"])
        invalid = ev.precheck({"code": "    return [\n", "extraction_status": "extracted"}, "def f():\n")
        self.assertEqual(invalid["failure_category"], "syntax_error")

    def test_pass_requires_base_and_extra(self):
        for base, extra in (("pass", "pass"), ("pass", "fail"), ("fail", "pass"), ("fail", "fail")):
            result = {}
            ev.apply_status(result, {"base_status": base, "plus_status": extra})
            self.assertEqual(result["failure"], int(base != "pass" or extra != "pass"))

    def test_truncation_is_not_failure_if_code_passes(self):
        result = ev.precheck({"code": "    return 1\n", "extraction_status": "extracted", "truncated_at_max_tokens": True}, "def f():\n")
        ev.apply_status(result, {"base_status": "pass", "plus_status": "pass"})
        self.assertEqual(result["failure"], 0)
        self.assertTrue(result["truncated_at_max_tokens"])

    def test_unknown_status_not_model_failure(self):
        with self.assertRaises(ValueError):
            ev.apply_status({}, {"base_status": "infrastructure error", "plus_status": "fail"})

    def test_pinned_source_hash_rejected(self):
        args = self.setup_run()
        (args.source_root / "humaneval.jsonl.gz").write_bytes(b"altered")
        with self.assertRaises(ValueError):
            ev.source_records(args.source_root)

    def test_validation_only_does_not_start_docker(self):
        args = self.setup_run()
        args.run = False
        report = ev.run(args)
        self.assertEqual(report["status"], "validated_only")
        self.assertFalse(args.output_dir.exists())

    def test_isolation_command(self):
        command = ev.docker_command(docker=self.root / "docker.exe", run_dir=self.root, source="mbpp", memory="4g", cidfile=self.root / "cid")
        for value in ("none", "--read-only", "256", "4g", "2", "type=volume,target=/root/.cache,volume-nocopy", ev.IMAGE):
            self.assertIn(value, command)
        self.assertIn("MBPP_OVERRIDE_PATH=/work/dataset.jsonl.gz", command)

    def test_artificial_complete_and_cached_resume(self):
        args = self.setup_run()
        with mock.patch.object(ev, "ROOT", self.root), mock.patch.object(ev.subprocess, "run", side_effect=self.fake_image), mock.patch.object(ev, "run_docker", side_effect=self.fake_score) as score:
            report = ev.run(args)
            self.assertEqual(report["passed"], 3)
            self.assertEqual(score.call_count, 3)
            report = ev.run(args)
            self.assertEqual(report["passed"], 3)
            self.assertEqual(score.call_count, 3)
        self.assertFalse((args.output_dir / "evaluation.lock").exists())

    def test_resume_changed_generation_rejected(self):
        args = self.setup_run()
        with mock.patch.object(ev, "ROOT", self.root), mock.patch.object(ev.subprocess, "run", side_effect=self.fake_image), mock.patch.object(ev, "run_docker", side_effect=self.fake_score):
            ev.run(args)
            args.generations.write_text(args.generations.read_text() + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                ev.run(args)

    def test_infrastructure_failure_is_undetermined_and_recoverable(self):
        args = self.setup_run()
        with mock.patch.object(ev, "ROOT", self.root), mock.patch.object(ev.subprocess, "run", side_effect=self.fake_image), mock.patch.object(ev, "run_docker", side_effect=RuntimeError("fixture backend failure")):
            with self.assertRaises(RuntimeError):
                ev.run(args)
        report = json.loads((args.output_dir / "evaluation_summary.json").read_text())
        self.assertEqual(report["undetermined"], 3)
        self.assertEqual(report["failed"], 0)
        with mock.patch.object(ev, "ROOT", self.root), mock.patch.object(ev.subprocess, "run", side_effect=self.fake_image), mock.patch.object(ev, "run_docker", side_effect=self.fake_score):
            self.assertEqual(ev.run(args)["passed"], 3)

    def test_unsealed_result_rejected(self):
        args = self.setup_run()
        with mock.patch.object(ev, "ROOT", self.root), mock.patch.object(ev.subprocess, "run", side_effect=self.fake_image), mock.patch.object(ev, "run_docker", side_effect=self.fake_score):
            ev.run(args)
            next(args.output_dir.glob("docker_runs/*/*/*/*/batch_manifest.json")).unlink()
            with self.assertRaises(ValueError):
                ev.run(args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
