"""Durable token recovery contracts using synthetic tasks and fake ML modules only."""

from __future__ import annotations

from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_harness_adapters as adapter_fakes

from research_harness import runner
from research_harness.core import RunStore, canonical, digest, load_tasks


ROOT = Path(__file__).resolve().parents[1]


class TokenRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix=".harness-recovery-test-", dir=ROOT)
        self.addCleanup(temporary.cleanup)
        self.temporary = Path(temporary.name)
        # Reuse fake module setup without importing another TestCase into this
        # module's namespace (which would duplicate unittest discovery).
        self.fake = adapter_fakes.AdapterTests(methodName="runTest")
        self.fake.setUp()
        self.addCleanup(self.fake.doCleanups)
        self.config = json.loads((ROOT / "configs/harness/fixture_smoke.json").read_text(encoding="utf-8"))
        self.config["generation"] = copy.deepcopy(self.fake.generation)
        self.dataset = ROOT / self.config["dataset"]["path"]
        self.rows = load_tasks(self.dataset, self.config["dataset"]["expected_conditions"])
        self.identity = runner.make_identity(self.config, self.dataset, self.rows, None)
        self.experiment_id = "FIXTURE-token-recovery-test"

    def make_adapter(self):
        adapter = self.fake.make_adapter()
        # execute() still follows the fixture branch and marks every persisted
        # record fixture_only; these fakes must never be labeled model evidence.
        adapter.entries = {row["prompt_id"]: {} for row in self.rows}
        return adapter

    def execute(self, directory, adapter=None, *, resume=False):
        with patch.object(runner, "FixtureAdapter", return_value=adapter) as constructor, \
             redirect_stdout(io.StringIO()):
            summary = runner.execute(self.config, self.rows, self.identity, self.experiment_id, directory, resume)
        return summary, constructor

    def store(self, directory, *, resume=False):
        return RunStore(directory, self.experiment_id, self.identity, self.rows, resume=resume, fixture_only=True)

    def records(self, directory, name):
        path = directory / name
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def seed_tokens(self, directory, adapter, *, raw=False, all_rows=False):
        with self.store(directory) as store:
            store.check_adapter_identity(adapter.metadata())
            for row in self.rows if all_rows else self.rows[:1]:
                prepared = adapter.prepare(row["messages"])
                prepared["prompt_id"] = row["prompt_id"]
                store.begin_generation(row["prompt_id"], prepared)
                capture = adapter.generate_tokens(prepared)
                store.append_tokens(row["prompt_id"], prepared, capture)
                if raw:
                    store.append_raw(row["prompt_id"], prepared, adapter.decode_tokens(prepared, capture))

    def rewrite_record(self, path, change, *, repair_checksum=False):
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        change(records[0])
        if repair_checksum:
            records[0]["record_sha256"] = digest({k: v for k, v in records[0].items() if k != "record_sha256"})
        path.write_text("".join(canonical(record) + "\n" for record in records), encoding="utf-8")

    def test_second_decode_failure_captures_tokens_before_decode_and_resume_never_regenerates_them(self):
        directory = self.temporary / "second-decode"
        adapter = self.make_adapter()
        original_decode = self.fake.tokenizer.decode
        calls = 0

        def fail_second_decode(ids, **kwargs):
            nonlocal calls
            calls += 1
            token_rows = self.records(directory, "generation_tokens.jsonl")
            self.assertEqual(len(token_rows), 1)
            self.assertEqual(token_rows[0]["capture"]["backend_sequences"], [[10, 11, 6, 2]])
            if calls == 2:
                raise RuntimeError("synthetic second decode failure")
            return original_decode(ids, **kwargs)

        with patch.object(self.fake.tokenizer, "decode", side_effect=fail_second_decode):
            with self.assertRaisesRegex(RuntimeError, "synthetic second decode failure"):
                self.execute(directory, adapter)
        saved_first_line = (directory / "generation_tokens.jsonl").read_bytes()
        self.assertEqual(len(self.fake.model.calls), 1)
        self.assertEqual(self.records(directory, "raw_generations.jsonl"), [])
        token = self.records(directory, "generation_tokens.jsonl")[0]
        attempt = self.records(directory, "generation_attempts.jsonl")[0]
        self.assertEqual(token["generation_attempt_sha256"], attempt["record_sha256"])
        self.assertEqual(token["prepared"], attempt["prepared"])
        self.assertEqual(token["prepared"]["input_token_ids"], [10, 11])
        self.assertEqual(token["prepared"]["prompt_id"], self.rows[0]["prompt_id"])
        self.assertEqual(token["prompt_id"], self.rows[0]["prompt_id"])
        self.assertEqual(token["identity_sha256"], digest(self.identity))
        self.assertEqual(token["task_content_sha256"], self.rows[0]["task_content_sha256"])
        self.assertTrue(token["fixture_only"])
        status = json.loads((directory / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["stage"], "decode_tokens")
        self.assertEqual(status["generation_evidence_state"], "token_capture_saved")
        summary, _ = self.execute(directory, adapter, resume=True)
        self.assertEqual(summary["completed_rows"], 4)
        self.assertEqual(len(self.fake.model.calls), 4)
        self.assertEqual((directory / "generation_tokens.jsonl").read_bytes().splitlines(keepends=True)[0], saved_first_line)
        for name in ("generation_attempts.jsonl", "generation_tokens.jsonl", "raw_generations.jsonl", "partial_results.jsonl"):
            self.assertEqual(len(self.records(directory, name)), 4)

    def test_repeated_decoder_failure_keeps_same_capture_without_new_generation(self):
        directory = self.temporary / "repeated-decode"
        adapter = self.make_adapter()
        with patch.object(self.fake.tokenizer, "decode", side_effect=RuntimeError("synthetic repeated decode failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic repeated decode failure"):
                self.execute(directory, adapter)
            saved = (directory / "generation_tokens.jsonl").read_bytes()
            with self.assertRaisesRegex(RuntimeError, "synthetic repeated decode failure"):
                self.execute(directory, adapter, resume=True)
        self.assertEqual((directory / "generation_tokens.jsonl").read_bytes(), saved)
        self.assertEqual(len(self.fake.model.calls), 1)
        self.assertEqual(self.records(directory, "raw_generations.jsonl"), [])

    def test_semantically_invalid_backend_returns_are_preserved_and_refused_again_without_regeneration(self):
        cases = {
            "prefix": ([[99, 11, 6, 2]], "complete input prefix"),
            "budget": ([[10, 11] + [6] * 6], "generation budget"),
            "multiple": ([[10, 11, 6, 2], [10, 11, 6, 2]], "exactly one"),
        }
        for name, (sequences, error) in cases.items():
            with self.subTest(case=name):
                directory = self.temporary / name
                adapter = self.make_adapter()
                with patch.object(self.fake.model, "generate", return_value=adapter_fakes.FakeTensor(sequences)) as generate:
                    with self.assertRaisesRegex(RuntimeError, error):
                        self.execute(directory, adapter)
                    saved = (directory / "generation_tokens.jsonl").read_bytes()
                    token = self.records(directory, "generation_tokens.jsonl")[0]
                    self.assertEqual(token["capture"]["backend_sequences"], sequences)
                    with self.assertRaisesRegex(RuntimeError, error):
                        self.execute(directory, adapter, resume=True)
                    self.assertEqual(generate.call_count, 1)
                self.assertEqual((directory / "generation_tokens.jsonl").read_bytes(), saved)
                self.assertEqual(self.records(directory, "raw_generations.jsonl"), [])
                self.assertEqual(self.records(directory, "partial_results.jsonl"), [])

    def test_zero_generated_tokens_are_valid_evidence_and_distinct_from_corrupt_prefix(self):
        directory = self.temporary / "no-answer"
        adapter = self.make_adapter()
        self.fake.model.new_tokens = []
        summary, _ = self.execute(directory, adapter)
        self.assertEqual(summary["completed_rows"], 4)
        for row in self.records(directory, "partial_results.jsonl"):
            self.assertEqual(row["generated_tokens"], 0)
            self.assertEqual(row["generated_token_ids"], [])
            self.assertEqual(row["raw_output"], "")
            self.assertEqual(row["termination_reason"], "unknown")
            self.assertFalse(row["ended_with_eos"])

    def test_interrupt_after_decode_before_raw_save_reuses_committed_tokens(self):
        directory = self.temporary / "interrupt-before-raw"
        adapter = self.make_adapter()
        with patch.object(RunStore, "append_raw", side_effect=KeyboardInterrupt("synthetic interruption before raw")):
            with self.assertRaises(KeyboardInterrupt):
                self.execute(directory, adapter)
        self.assertEqual(len(self.fake.tokenizer.decode_calls), 2)
        self.assertEqual(len(self.fake.model.calls), 1)
        saved = (directory / "generation_tokens.jsonl").read_bytes()
        self.assertEqual(self.records(directory, "raw_generations.jsonl"), [])
        status = json.loads((directory / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["status"], "interrupted")
        self.assertEqual(status["stage"], "save_raw")
        self.assertEqual(status["generation_evidence_state"], "token_capture_saved")
        summary, _ = self.execute(directory, adapter, resume=True)
        self.assertEqual(summary["completed_rows"], 4)
        self.assertEqual(len(self.fake.model.calls), 4)
        self.assertEqual((directory / "generation_tokens.jsonl").read_bytes().splitlines(keepends=True)[0], saved)

    def test_all_token_only_recovery_skips_generation_constructor_and_generate(self):
        directory = self.temporary / "all-tokens"
        adapter = self.make_adapter()
        self.seed_tokens(directory, adapter, all_rows=True)
        saved = (directory / "generation_tokens.jsonl").read_bytes()
        captures = self.records(directory, "generation_tokens.jsonl")
        by_capture = {digest(row["capture"]): row["prepared"] for row in captures}

        def decode_saved(capture):
            return adapter.decode_tokens(by_capture[digest(capture)], capture)

        with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Generation constructor must not run")) as constructor, \
             patch.object(adapter, "generate_tokens", side_effect=AssertionError("Saved tokens must not regenerate")) as generate, \
             patch.object(runner, "decode_fixture_tokens", side_effect=decode_saved) as decode, \
             redirect_stdout(io.StringIO()):
            summary = runner.execute(self.config, self.rows, self.identity, self.experiment_id, directory, True)
        constructor.assert_not_called()
        generate.assert_not_called()
        self.assertEqual(decode.call_count, 4)
        self.assertEqual(len(self.fake.model.calls), 4)
        self.assertEqual(summary["completed_rows"], 4)
        self.assertEqual((directory / "generation_tokens.jsonl").read_bytes(), saved)

    def test_generate_exception_leaves_uncertain_attempt_and_resume_refuses_before_constructor(self):
        directory = self.temporary / "uncaptured"
        adapter = self.make_adapter()
        with patch.object(adapter, "generate_tokens", side_effect=RuntimeError("synthetic backend failure")) as generate:
            with self.assertRaisesRegex(RuntimeError, "synthetic backend failure"):
                self.execute(directory, adapter)
        self.assertEqual(generate.call_count, 1)
        attempts = (directory / "generation_attempts.jsonl").read_bytes()
        self.assertEqual(len(self.records(directory, "generation_attempts.jsonl")), 1)
        self.assertEqual(self.records(directory, "generation_tokens.jsonl"), [])
        self.assertEqual(self.records(directory, "raw_generations.jsonl"), [])
        status = json.loads((directory / "status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["generation_evidence_state"], "generation_attempt_without_capture")
        with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Must refuse before constructor")) as constructor, \
             redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "no durable token capture"):
                runner.execute(self.config, self.rows, self.identity, self.experiment_id, directory, True)
        constructor.assert_not_called()
        self.assertEqual((directory / "generation_attempts.jsonl").read_bytes(), attempts)
        self.assertEqual(self.records(directory, "generation_tokens.jsonl"), [])
        self.assertEqual(len(self.fake.model.calls), 0)

    def test_corrupt_token_journals_and_broken_prompt_reference_chain_refuse_before_constructor(self):
        cases = ("torn", "duplicate", "hash", "json", "attempt_reference", "missing_attempt", "prompt",
                 "missing_tokens", "raw_reference", "raw_prompt", "identity", "attempt_hash")
        adapter = self.make_adapter()
        for name in cases:
            with self.subTest(case=name):
                directory = self.temporary / name
                self.seed_tokens(directory, adapter, raw=True)
                tokens = directory / "generation_tokens.jsonl"
                raw = directory / "raw_generations.jsonl"
                attempts = directory / "generation_attempts.jsonl"
                if name == "torn":
                    tokens.write_bytes(tokens.read_bytes().rstrip(b"\n"))
                elif name == "duplicate":
                    tokens.write_bytes(tokens.read_bytes() * 2)
                elif name == "hash":
                    self.rewrite_record(tokens, lambda row: row["capture"].update(backend_sequences=[[10, 11, 4, 2]]))
                elif name == "json":
                    tokens.write_text("{broken-json}\n", encoding="utf-8")
                elif name == "attempt_reference":
                    self.rewrite_record(tokens, lambda row: row.update(generation_attempt_sha256="f" * 64), repair_checksum=True)
                elif name == "missing_attempt":
                    attempts.unlink()
                elif name == "prompt":
                    self.rewrite_record(tokens, lambda row: row["prepared"].update(rendered_prompt="different synthetic prompt"), repair_checksum=True)
                elif name == "missing_tokens":
                    tokens.unlink()
                elif name == "raw_reference":
                    self.rewrite_record(raw, lambda row: row.update(generation_tokens_sha256="f" * 64), repair_checksum=True)
                elif name == "raw_prompt":
                    self.rewrite_record(raw, lambda row: row["prepared"].update(rendered_prompt="different synthetic prompt"), repair_checksum=True)
                elif name == "identity":
                    self.rewrite_record(tokens, lambda row: row.update(identity_sha256="f" * 64), repair_checksum=True)
                else:
                    self.rewrite_record(attempts, lambda row: row["prepared"].update(rendered_prompt="different synthetic prompt"))
                before = {path.name: path.read_bytes() for path in (tokens, raw, attempts) if path.exists()}
                with patch.object(runner, "FixtureAdapter", side_effect=AssertionError("Must refuse before constructor")) as constructor, \
                     redirect_stdout(io.StringIO()):
                    with self.assertRaises(ValueError):
                        runner.execute(self.config, self.rows, self.identity, self.experiment_id, directory, True)
                constructor.assert_not_called()
                self.assertFalse((directory / ".writer.lock").exists())
                self.assertEqual(before, {path.name: path.read_bytes() for path in (tokens, raw, attempts) if path.exists()})


if __name__ == "__main__":
    unittest.main()
