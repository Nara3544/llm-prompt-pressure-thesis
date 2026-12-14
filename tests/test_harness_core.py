"""Behavioral persistence/registration checks using synthetic fixtures only."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research_harness import runner
from research_harness.core import (
    RunStore,
    canonical,
    digest,
    experiment_registration,
    file_digest,
    load_tasks,
)


ROOT = Path(__file__).resolve().parents[1]


class HarnessCoreTests(unittest.TestCase):
    def setUp(self):
        # The desktop sandbox may deny child writes in the OS temp directory.
        # Keep each disposable test directory inside the known writable workspace.
        temporary = tempfile.TemporaryDirectory(prefix=".harness-core-test-", dir=ROOT)
        self.addCleanup(temporary.cleanup)
        self.temporary = Path(temporary.name)
        self.config = json.loads((ROOT / "configs/harness/fixture_smoke.json").read_text(encoding="utf-8"))
        self.dataset = ROOT / self.config["dataset"]["path"]
        self.source_rows = [json.loads(line) for line in self.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.rows = load_tasks(self.dataset, self.config["dataset"]["expected_conditions"])
        self.identity = runner.make_identity(self.config, self.dataset, self.rows, None)
        self.experiment_id = "FIXTURE-core-test"

    def store(self, directory, *, resume=False, identity=None, rows=None):
        return RunStore(
            directory,
            self.experiment_id,
            self.identity if identity is None else identity,
            self.rows if rows is None else rows,
            resume=resume,
            fixture_only=True,
        )

    def append_one(self, store, *, result=False):
        store.check_adapter_identity({"adapter": "synthetic-test-v1", "template_sha256": "synthetic-template"})
        prompt_id = self.rows[0]["prompt_id"]
        prepared = {"rendered_prompt": "SYNTHETIC ONLY", "reasoning_prefix_open": False}
        generated = {"output_text": "B", "raw_output": "B", "input_tokens": 3, "generated_tokens": 1,
                     "ended_with_eos": True, "termination_reason": "eos"}
        store.begin_generation(prompt_id, prepared)
        store.append_tokens(prompt_id, prepared, {"capture_schema_version": 1, "fixture_generated": generated})
        store.append_raw(prompt_id, prepared, generated)
        if result:
            store.append_result({"prompt_id": prompt_id, "termination_reason": "eos",
                                 "answer": {"extraction_status": "extracted"}, "status": "caller-value"})
        return prompt_id

    def rewrite_record(self, path, change, *, repair_checksum=False):
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        change(records[0])
        if repair_checksum:
            records[0]["record_sha256"] = digest({key: value for key, value in records[0].items() if key != "record_sha256"})
        path.write_text("".join(canonical(record) + "\n" for record in records), encoding="utf-8")

    def execute(self, directory, *, resume=False):
        with redirect_stdout(io.StringIO()):
            return runner.execute(self.config, self.rows, self.identity, self.experiment_id, directory, resume)

    def write_log(self, text):
        path = self.temporary / "research_log.md"
        path.write_text(text, encoding="utf-8")
        return path

    def planned_entry(self, config_hash="a" * 64, dataset_hash="b" * 64):
        return (
            "### EXP-9001 - Synthetic registration test\n"
            "- Status:\n  - planned\n"
            "- Command:\n  - python scripts/run_research_harness.py --run\n"
            f"- harness_config_sha256: {config_hash}\n"
            f"- harness_dataset_sha256: {dataset_hash}\n"
        )

    def test_single_writer_lock_is_released_after_exit(self):
        directory = self.temporary / "locked"
        with self.store(directory):
            self.assertTrue((directory / ".writer.lock").exists())
            with self.assertRaises(RuntimeError):
                with self.store(directory, resume=True):
                    self.fail("A second writer acquired the same run")
            self.assertTrue((directory / ".writer.lock").exists())
        self.assertFalse((directory / ".writer.lock").exists())
        with self.store(directory, resume=True):
            pass

    def test_resume_refuses_changed_budget_or_task_content(self):
        directory = self.temporary / "identity"
        with self.store(directory):
            pass
        changed_budget = copy.deepcopy(self.identity)
        changed_budget["config"]["generation"]["max_new_tokens"] += 1
        changed_content = copy.deepcopy(self.identity)
        changed_content["ordered_tasks"][0]["task_content_sha256"] = "f" * 64
        for identity in (changed_budget, changed_content):
            with self.subTest(identity=identity):
                with self.assertRaises(ValueError):
                    with self.store(directory, resume=True, identity=identity):
                        pass
                self.assertFalse((directory / ".writer.lock").exists())

    def test_resume_rejects_duplicate_foreign_torn_or_corrupted_raw(self):
        for corruption in ("duplicate", "foreign", "torn", "hash", "content"):
            with self.subTest(corruption=corruption):
                directory = self.temporary / corruption
                with self.store(directory) as store:
                    self.append_one(store)
                path = directory / "raw_generations.jsonl"
                if corruption == "duplicate":
                    path.write_bytes(path.read_bytes() * 2)
                elif corruption == "foreign":
                    self.rewrite_record(path, lambda record: record.update(prompt_id="unknown-task"), repair_checksum=True)
                elif corruption == "torn":
                    path.write_bytes(path.read_bytes().rstrip(b"\n"))
                elif corruption == "hash":
                    self.rewrite_record(path, lambda record: record["generated"].update(output_text="C"))
                else:
                    self.rewrite_record(path, lambda record: record.update(task_content_sha256="f" * 64), repair_checksum=True)
                with self.assertRaises(ValueError):
                    with self.store(directory, resume=True):
                        pass

    def test_raw_must_precede_result_and_both_are_append_only(self):
        directory = self.temporary / "append"
        with self.store(directory) as store:
            key = self.rows[0]["prompt_id"]
            with self.assertRaises(ValueError):
                store.append_result({"prompt_id": key})
            self.append_one(store, result=True)
            self.assertEqual(store.completed[key]["status"], "completed")
            self.assertEqual(store.completed[key]["raw_generation_sha256"], store.raw[key]["record_sha256"])
            with self.assertRaises(ValueError):
                self.append_one(store)
            with self.assertRaises(ValueError):
                store.append_result({"prompt_id": key})
            with self.assertRaises(ValueError):
                store.append_raw("unknown-task", {}, {})

    def test_result_checksums_and_raw_references_are_verified_on_resume(self):
        for corruption in ("result_hash", "raw_reference", "missing_raw", "duplicate_result", "foreign_result", "torn_result"):
            with self.subTest(corruption=corruption):
                directory = self.temporary / corruption
                with self.store(directory) as store:
                    self.append_one(store, result=True)
                path = directory / "partial_results.jsonl"
                if corruption == "result_hash":
                    self.rewrite_record(path, lambda record: record["answer"].update(extraction_status="missing"))
                elif corruption == "raw_reference":
                    self.rewrite_record(path, lambda record: record.update(raw_generation_sha256="f" * 64), repair_checksum=True)
                elif corruption == "missing_raw":
                    (directory / "raw_generations.jsonl").unlink()
                elif corruption == "duplicate_result":
                    path.write_bytes(path.read_bytes() * 2)
                elif corruption == "foreign_result":
                    self.rewrite_record(path, lambda record: record.update(prompt_id="unknown-task"), repair_checksum=True)
                else:
                    path.write_bytes(path.read_bytes().rstrip(b"\n"))
                with self.assertRaises(ValueError):
                    with self.store(directory, resume=True):
                        pass

    def test_resolved_template_environment_is_frozen_but_gpu_name_is_runtime_metadata(self):
        directory = self.temporary / "adapter"
        metadata = {"template_sha256": "synthetic-template", "dtype": "fixture", "gpu_name": "first-host"}
        with self.store(directory) as store:
            store.check_adapter_identity(metadata)
        with self.store(directory, resume=True) as store:
            store.check_adapter_identity({**metadata, "gpu_name": "second-host"})
            with self.assertRaises(ValueError):
                store.check_adapter_identity({**metadata, "template_sha256": "changed-template"})
            with self.assertRaises(ValueError):
                store.check_adapter_identity({**metadata, "dtype": "changed-precision"})

    def test_dataset_requires_complete_grid_unique_ids_and_shared_correct_option(self):
        self.assertEqual(len(self.rows), 4)
        cases = {}
        cases["missing_condition"] = copy.deepcopy(self.source_rows[:-1])
        cases["unexpected_condition"] = copy.deepcopy(self.source_rows)
        cases["unexpected_condition"][0]["condition"] = "another-condition"
        cases["changed_correct_option"] = copy.deepcopy(self.source_rows)
        cases["changed_correct_option"][1]["correct_option"] = "C"
        cases["duplicate_id"] = copy.deepcopy(self.source_rows) + [copy.deepcopy(self.source_rows[0])]
        cases["duplicate_task_condition"] = copy.deepcopy(self.source_rows) + [{**self.source_rows[0], "prompt_id": "new-id"}]
        cases["mixed_version"] = copy.deepcopy(self.source_rows)
        cases["mixed_version"][0]["dataset_version"] = "different-version"
        for name, source in cases.items():
            with self.subTest(case=name):
                path = self.temporary / f"{name}.jsonl"
                path.write_text("".join(canonical(row) + "\n" for row in source), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_tasks(path, self.config["dataset"]["expected_conditions"])

    def test_registration_requires_exact_hashes_in_initial_planned_block(self):
        config_hash, dataset_hash = "a" * 64, "b" * 64
        planned = self.planned_entry(config_hash, dataset_hash)
        path = self.write_log(planned)
        self.assertEqual(experiment_registration(path, "EXP-9001", config_hash, dataset_hash), planned)
        for wrong_config, wrong_dataset in (("c" * 64, dataset_hash), (config_hash, "d" * 64)):
            with self.subTest(config=wrong_config, dataset=wrong_dataset):
                with self.assertRaises(ValueError):
                    experiment_registration(path, "EXP-9001", wrong_config, wrong_dataset)
        late_hashes = self.planned_entry().split("- harness_config_sha256:", 1)[0]
        late_hashes += "\n#### Completion update\n" + f"harness_config_sha256: {config_hash}\nharness_dataset_sha256: {dataset_hash}\n"
        with self.assertRaises(ValueError):
            experiment_registration(self.write_log(late_hashes), "EXP-9001", config_hash, dataset_hash)

    def test_completed_legacy_duplicate_or_unplanned_experiment_cannot_authorize_inference(self):
        planned = self.planned_entry()
        invalid = (
            planned + "\n#### Completion update\n- Status:\n  - completed\n",
            planned.replace("run_research_harness.py", "legacy_experiment.py"),
            planned + "\n" + planned,
            planned.replace("  - planned", "  - completed"),
        )
        for text in invalid:
            with self.subTest(log=text):
                with self.assertRaises(ValueError):
                    experiment_registration(self.write_log(text), "EXP-9001", "a" * 64, "b" * 64)

    def test_cli_blocks_real_backend_before_adapter_initialization_without_matching_exp(self):
        config = copy.deepcopy(self.config)
        config["backend"] = "transformers"
        config.pop("fixture_outputs")
        config["dataset"]["path"] = str(self.dataset)
        config["model"].update(dtype="float32", device="cpu", package_versions={"torch": "0.0.0", "transformers": "0.0.0"})
        config_path = self.temporary / "real-config.json"
        config_path.write_text(canonical(config), encoding="utf-8")
        project = self.temporary / "project"
        (project / "docs").mkdir(parents=True)
        cases = (
            "# No experiment registered\n",
            self.planned_entry(),
            self.planned_entry(digest(config), file_digest(self.dataset)) + "\n#### Completed\n- Status:\n  - completed\n",
        )
        for log in cases:
            with self.subTest(log=log):
                (project / "docs/research_log.md").write_text(log, encoding="utf-8")
                with patch.object(runner, "ROOT", project), \
                     patch("research_harness.adapters.TransformersAdapter", side_effect=AssertionError("Must not load a model")) as constructor, \
                     redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    code = runner.main(["--config", str(config_path), "--run", "--experiment-id", "EXP-9001",
                                        "--output-dir", str(self.temporary / "forbidden-output")])
                self.assertEqual(code, 1)
                constructor.assert_not_called()
                self.assertFalse((self.temporary / "forbidden-output").exists())

    def test_parser_exception_preserves_raw_and_resume_does_not_regenerate_it(self):
        directory = self.temporary / "parse-recovery"
        with patch.object(runner, "parse_mcq", side_effect=RuntimeError("synthetic parser failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic parser failure"):
                self.execute(directory)
        raw_path = directory / "raw_generations.jsonl"
        saved_first_raw = json.loads(raw_path.read_text(encoding="utf-8").splitlines()[0])
        first_id = self.rows[0]["prompt_id"]
        self.assertEqual(saved_first_raw["prompt_id"], first_id)
        self.assertFalse((directory / "partial_results.jsonl").exists())
        status = json.loads((directory / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["stage"], "parse")
        self.assertEqual(status["status"], "failed")
        generated_ids = []
        original_generate = runner.FixtureAdapter.generate

        def generate_only_pending(adapter, prepared):
            key = prepared["prompt_id"]
            self.assertNotEqual(key, first_id, "A saved raw response must never be regenerated")
            generated_ids.append(key)
            return original_generate(adapter, prepared)

        with patch.object(runner.FixtureAdapter, "generate", autospec=True, side_effect=generate_only_pending):
            summary = self.execute(directory, resume=True)
        self.assertEqual(summary["completed_rows"], len(self.rows))
        self.assertEqual(len(generated_ids), len(self.rows) - 1)
        self.assertEqual(json.loads(raw_path.read_text(encoding="utf-8").splitlines()[0]), saved_first_raw)
        with self.store(directory, resume=True) as store:
            self.assertEqual(len(store.raw), len(self.rows))
            self.assertEqual(len(store.completed), len(self.rows))

    def test_recovery_of_all_saved_raw_does_not_load_backend(self):
        directory = self.temporary / "raw-only"
        adapter = runner.FixtureAdapter(ROOT / self.config["fixture_outputs"], self.config)
        with self.store(directory) as store:
            store.check_adapter_identity(adapter.metadata())
            for row in self.rows:
                prepared = adapter.prepare(row["messages"])
                prepared["prompt_id"] = row["prompt_id"]
                store.begin_generation(row["prompt_id"], prepared)
                store.append_tokens(row["prompt_id"], prepared, adapter.generate_tokens(prepared))
                store.append_raw(row["prompt_id"], prepared, adapter.generate(prepared))
        with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Saved raw must be sufficient")):
            summary = self.execute(directory, resume=True)
        self.assertEqual(summary["status"], "completed")
        self.assertEqual(summary["completed_rows"], len(self.rows))
        self.assertTrue(summary["fixture_only"])

    def test_completed_resume_skips_backend_and_keeps_exactly_one_row_per_prompt(self):
        directory = self.temporary / "completed"
        initial = self.execute(directory)
        raw_before = (directory / "raw_generations.jsonl").read_bytes()
        results_before = (directory / "partial_results.jsonl").read_bytes()
        with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Completed run must not load a backend")):
            resumed = self.execute(directory, resume=True)
        self.assertEqual(resumed, initial)
        self.assertEqual((directory / "raw_generations.jsonl").read_bytes(), raw_before)
        self.assertEqual((directory / "partial_results.jsonl").read_bytes(), results_before)

    def test_resume_checks_saved_adapter_identity_even_without_model_loading(self):
        for state in ("raw_only", "completed", "mixed_pending", "tokens_only"):
            for corruption in ("missing", "changed", "malformed", "invalid_json"):
                with self.subTest(state=state, corruption=corruption):
                    directory = self.temporary / f"adapter-{state}-{corruption}"
                    self.execute(directory)
                    if state == "raw_only":
                        (directory / "partial_results.jsonl").unlink()
                    elif state == "mixed_pending":
                        for name in ("generation_attempts.jsonl", "generation_tokens.jsonl", "raw_generations.jsonl", "partial_results.jsonl"):
                            path = directory / name
                            path.write_text(path.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
                    elif state == "tokens_only":
                        (directory / "raw_generations.jsonl").unlink()
                        (directory / "partial_results.jsonl").unlink()
                    path = directory / "adapter_identity.json"
                    if corruption == "missing":
                        path.unlink()
                    elif corruption == "changed":
                        metadata = json.loads(path.read_text(encoding="utf-8"))
                        metadata["template_sha256"] = "changed-template"
                        path.write_text(canonical(metadata), encoding="utf-8")
                    elif corruption == "malformed":
                        path.write_text("[]", encoding="utf-8")
                    else:
                        path.write_text("{ corrupt", encoding="utf-8")
                    with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Must not load backend")):
                        with self.assertRaises(ValueError):
                            self.execute(directory, resume=True)
                    self.assertFalse((directory / ".writer.lock").exists())

    def test_adapter_initialization_failure_is_persisted_with_its_stage(self):
        directory = self.temporary / "adapter-failure"
        with patch.object(runner, "FixtureAdapter", side_effect=RuntimeError("synthetic load failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic load failure"):
                self.execute(directory)
        status = json.loads((directory / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["status"], "failed")
        self.assertEqual(status["stage"], "adapter_initialization")
        self.assertEqual(status["completed_rows"], 0)


if __name__ == "__main__":
    unittest.main()
