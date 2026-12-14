"""Artificial artifact fixtures only; no real-result aggregation or ML calls."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import compare_budget as cb

# Reuse the synthetic 20x6 artifact constructor, not the old scientific audit.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lfm_local_calibration_v1"))
spec = importlib.util.spec_from_file_location("budget_synthetic_artifacts", HERE.parent / "lfm_local_calibration_v1/test_final_audit.py")
synthetic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(synthetic)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(cb.canonical(value) + "\n", encoding="utf-8")


def write_jsonl(path, value):
    path.write_text("".join(cb.canonical(row) + "\n" for row in value), encoding="utf-8")


def fixtures(root):
    old_args, hashes, first = synthetic.fixture(root)
    old_source = root / "old_generation.py"
    new_source = root / "new_generation.py"
    old_source.write_text('"""old fixture"""\ndef guard(c):\n    return c["max_new_tokens"] == 4096\n', encoding="utf-8")
    new_source.write_text('"""new fixture"""\ndef guard(c):\n    return c["max_new_tokens"] == 6144\n', encoding="utf-8")
    config = cb.read_json(old_args.config)
    config["model"]["eos_token_ids"] = [124900]
    write_json(old_args.config, config)
    rows = cb.read_jsonl(old_args.generation_dir / "results.jsonl")
    for row in rows:
        row["extraction_reason"] = None
        row["result_sha256"] = cb.seal({key: value for key, value in row.items() if key != "result_sha256"})
    write_jsonl(old_args.generation_dir / "results.jsonl", rows)
    manifest = cb.read_json(old_args.generation_dir / "manifest.json")
    manifest.update(config=config, generation_source_sha256=cb.file_sha(old_source), schema_version=1,
                    parser_version="final-think-boundary-first-code-fence-v1", hidden_measurement="model.embedding_norm: input final token, post-norm, before generated thinking, FP32",
                    python="fixture", platform="fixture", hostname="fixture")
    write_json(old_args.generation_dir / "manifest.json", manifest)
    newdir = root / "EXP-0120"
    shutil.copytree(old_args.generation_dir, newdir)
    newconfig = root / "newconfigs/config.json"
    updated = copy.deepcopy(config)
    updated["generation"]["max_new_tokens"] = 6144
    write_json(newconfig, updated)
    manifest.update(config=updated, experiment_id="EXP-0120", generation_source_sha256=cb.file_sha(new_source))
    write_json(newdir / "manifest.json", manifest)
    adapter = cb.read_json(newdir / "adapter_identity.json")
    adapter["resolved_generation_config"]["max_new_tokens"] = 6144
    write_json(newdir / "adapter_identity.json", adapter)
    newscore = root / "EXP-0121"
    shutil.copytree(old_args.scoring_dir, newscore)
    for score, generation in ((old_args.scoring_dir, old_args.generation_dir), (newscore, newdir)):
        sman = cb.read_json(score / "scoring_manifest.json")
        sman.update(version="fixture", experiment_id=score.name,
                    pass_rule={"plus_pass": 'base_status == "pass" and plus_status == "pass"'})
        sman["files"]["generations"] = {"path": str(generation / "results.jsonl"), "sha256": cb.file_sha(generation / "results.jsonl")}
        for name in ("scorer", "v05_scorer", "v05_contract"):
            path = root / (name + ".py")
            path.write_text("# inert fixture source\n", encoding="utf-8")
            sman["files"][name] = {"path": str(path), "sha256": cb.file_sha(path)}
        write_json(score / "scoring_manifest.json", sman)
    args = argparse.Namespace(old_dir=old_args.generation_dir, new_dir=newdir,
                              old_config=old_args.config, new_config=newconfig, inputs=old_args.inputs,
                              old_source=old_source, new_source=new_source, old_score=old_args.scoring_dir,
                              new_score=newscore, experiment_id="EXP-0121", research_log=root / "log.md",
                              model_inventory=old_args.config.with_name("model_inventory.json"))
    args.research_log.write_text("### EXP-0121 - synthetic comparison\ncompare_budget.py\ncomparison_old_generation_id: EXP-0117\ncomparison_new_generation_id: EXP-0120\ncomparison_old_config_sha256: " + cb.file_sha(args.old_config) + "\ncomparison_new_config_sha256: " + cb.file_sha(args.new_config) + "\n", encoding="utf-8")
    return args, hashes


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="budget-compare-fixture-", dir=HERE)
        if not Path(self.temp.name).resolve().is_relative_to(HERE):
            raise AssertionError("Fixture cleanup target escaped owned workspace")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.args, hashes = fixtures(self.root)
        patch = mock.patch.object(cb, "SOURCES", hashes)
        patch.start()
        self.addCleanup(patch.stop)

    def test_full_120_pairs_and_saved_scoring(self):
        cb.registration_gate(self.args)
        report = cb.compare(self.args)
        self.assertTrue(report["integrity_ok"])
        self.assertEqual(report["overall"]["paired_answers"], 120)
        self.assertEqual(report["overall"]["unique_tasks"], 20)
        self.assertEqual(len(report["groups"]), 12)
        self.assertEqual(report["overall"]["tests"]["transitions"]["pass_to_pass"], 120)
        self.assertAlmostEqual(report["overall"]["old_metrics"]["tokens_per_second_weighted"], 20.0)
        self.assertEqual(report["actual_resolved_generation_config_differences"], [{"path": "resolved_generation_config.max_new_tokens", "old": 4096, "new": 6144}])
        self.assertEqual(report["old_eos_full_sequence_diagnostic"]["equal_n"], 120)
        self.assertIn("120回答", cb.markdown(report))

    def test_non_budget_configuration_change_rejected(self):
        value = cb.read_json(self.args.new_config)
        value["model"]["dtype"] = "float16"
        write_json(self.args.new_config, value)
        with self.assertRaises(cb.AuditError) as caught:
            cb.preflight(self.args)
        self.assertTrue(any(item["path"] == "$.model.dtype" for item in caught.exception.details["configuration_differences"]))

    def test_result_seal_tamper_rejected(self):
        rows = cb.read_jsonl(self.args.new_dir / "results.jsonl")
        rows[0]["code"] = "    return 42\n"
        write_jsonl(self.args.new_dir / "results.jsonl", rows)
        with self.assertRaises(cb.AuditError):
            cb.compare(self.args)

    def test_duplicate_and_missing_pairs_rejected(self):
        rows = cb.read_jsonl(self.args.new_dir / "results.jsonl")
        write_jsonl(self.args.new_dir / "results.jsonl", rows[:-1] + [rows[0]])
        with self.assertRaises(ValueError):
            cb.compare(self.args)

    def test_common_prefix_difference_keeps_all_pairs(self):
        self.args.old_score = self.args.new_score = None
        rows = cb.read_jsonl(self.args.new_dir / "results.jsonl")
        promptdir = (self.args.new_dir / rows[0]["hidden_path"]).parent
        saved = cb.read_json(promptdir / "tokens.json")
        saved["capture"]["backend_sequences"][0][-2] = 43
        saved["capture_sha256"] = cb.seal(saved["capture"])
        write_json(promptdir / "tokens.json", saved)
        report = cb.compare(self.args)
        self.assertTrue(report["integrity_ok"])
        self.assertEqual(report["overall"]["paired_answers"], 120)
        self.assertEqual(report["old_eos_full_sequence_diagnostic"]["different_n"], 1)

    def test_runtime_difference_is_listed(self):
        value = cb.read_json(self.args.new_dir / "adapter_identity.json")
        value["resolved_generation_config"]["temperature"] = .6
        write_json(self.args.new_dir / "adapter_identity.json", value)
        with self.assertRaises(cb.AuditError) as caught:
            cb.compare(self.args)
        details = caught.exception.details["resolved_generation_config_differences"]
        self.assertTrue(any(item["path"] == "resolved_generation_config.temperature" for item in details))

    def test_float_fractions_and_four_transition_cells(self):
        pairs = [({"flag": True}, {"flag": False}), ({"flag": True}, {"flag": True}), ({"flag": False}, {"flag": True})]
        result = cb.transitions(pairs, lambda row: row["flag"])
        self.assertEqual(result["old_fraction"], 2.0 / 3.0)
        self.assertEqual(result["new_fraction"], 2.0 / 3.0)
        self.assertEqual(result["true_to_false"], 1)
        self.assertEqual(result["true_to_true"], 1)
        self.assertEqual(result["false_to_true"], 1)
        self.assertIsNone(cb.fraction(0, 0))

    def test_registration_markers_required(self):
        self.args.research_log.write_text("### EXP-0121 - fixture\ncompare_budget.py\n", encoding="utf-8")
        with self.assertRaises(cb.AuditError):
            cb.registration_gate(self.args)

    def test_non_budget_runner_code_change_rejected(self):
        self.args.new_source.write_text('"""fixture"""\ndef guard(c):\n    return c["max_new_tokens"] == 6144 and False\n', encoding="utf-8")
        with self.assertRaises(cb.AuditError):
            cb.source_delta(self.args.old_source, self.args.new_source)

    def test_new_context_reserve_overflow_rejected(self):
        rows = cb.read_jsonl(self.args.new_dir / "results.jsonl")
        row = rows[0]
        promptdir = (self.args.new_dir / row["hidden_path"]).parent
        prepared = cb.read_json(promptdir / "prepared.json")
        prepared["input_tokens"] = row["input_tokens"] = 2500
        prepared["input_token_ids"] = [1] * 2500
        write_json(promptdir / "prepared.json", prepared)
        row["result_sha256"] = cb.seal({key: value for key, value in row.items() if key != "result_sha256"})
        write_jsonl(self.args.new_dir / "results.jsonl", rows)
        with self.assertRaisesRegex(cb.AuditError, "Token/context"):
            cb.compare(self.args)


class LightTests(unittest.TestCase):
    def make_row(self):
        return {"source": "fixture", "task_id": "fixture", "truncated_at_max_tokens": False,
                "ended_with_eos": True, "extraction_reason": None, "extraction_status": "extracted",
                "generation_seconds": .1, "output_tokens": 2,
                "peak_cuda_allocated_bytes": 1024, "peak_cuda_reserved_bytes": 2048}

    def test_unknown_outcomes_remain_in_paired_denominator(self):
        ids = ["a", "b", "c"]
        old = {pid: self.make_row() for pid in ids}
        new = copy.deepcopy(old)
        old_scores = {"a": {"failure": "0"}, "b": {"failure": "1"}, "c": {"failure": ""}}
        new_scores = {"a": {"failure": "1"}, "b": {"failure": "0"}, "c": {"failure": "0"}}
        result = cb.paired_summary(ids, old, new, old_scores, new_scores)
        self.assertEqual(result["tests"]["paired_n"], 3)
        self.assertEqual(result["tests"]["both_observed_n"], 2)
        self.assertEqual(result["tests"]["transitions"]["unknown_to_pass"], 1)
        self.assertEqual(sum(result["tests"]["transitions"].values()), 3)

    def test_weighted_speed_uses_total_tokens_and_time(self):
        rows = [self.make_row(), self.make_row()]
        rows[1].update(generation_seconds=.3, output_tokens=9)
        metric = cb.generation_metrics(rows)
        self.assertEqual(metric["generation_seconds_total"], .4)
        self.assertEqual(metric["tokens_per_second_weighted"], 11.0 / .4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
