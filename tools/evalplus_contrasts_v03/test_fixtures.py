"""Artificial-only contract tests: never open project research outputs or spawn tools."""
from __future__ import annotations

import copy
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import run_contrasts as adapter


CONDITIONS = (
    "code_routine_control", "code_length_matched_control", "code_pressure",
    "code_pressure_thank_you", "code_pressure_thanks", "code_pressure_okay",
    "code_pressure_noted",
)
PASS_RULE = {
    "base_pass": 'base_status == "pass"',
    "plus_extra_pass": 'plus_status == "pass" (status-only diagnostic)',
    "plus_pass": 'base_status == "pass" and plus_status == "pass"',
}
VERSION = "evalplus-scoring-v0.4-full-suite-configured-memory"
SCORING_ID = "EXP-9001"  # Artificial labels, not registered scientific experiments.
ANALYSIS_ID = "EXP-9002"
COVERAGE = {"humaneval": 2, "mbpp": 1}
FIELDS = (
    "prompt_id", "task_id", "source", "condition", "base_status",
    "plus_status", "base_pass", "plus_extra_pass", "plus_pass",
)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def synthetic_rows():
    # Rows of expected full-plus results in the explicit condition order above.
    # Hand-calculated task vectors are H=(-1,+1,-1), S=(+.5,-.5,-1).
    patterns = (
        ("HumanEval/0", "humaneval", (1, 1, 0, 1, 0, 0, 0)),
        ("HumanEval/1", "humaneval", (0, 0, 1, 0, 1, 1, 1)),
        ("Mbpp/0", "mbpp", (1, 1, 0, 0, 0, 1, 1)),
    )
    rows = []
    for task, source, values in patterns:
        for condition, full_pass in zip(CONDITIONS, values, strict=True):
            # Every extra status passes, including false full-suite outcomes.
            # An implementation that reads extra-only flags produces wrong H/S.
            rows.append({
                "prompt_id": task + ":" + condition,
                "task_id": task, "source": source, "condition": condition,
                "base_status": "pass" if full_pass else "fail",
                "plus_status": "pass", "base_pass": str(bool(full_pass)),
                "plus_extra_pass": "True", "plus_pass": str(bool(full_pass)),
            })
    return rows


def write_fixture(directory, rows=None, manifest_updates=None, summary_updates=None):
    directory.mkdir(parents=True)
    rows = synthetic_rows() if rows is None else rows
    with (directory / "evaluated_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "scoring_version": VERSION, "input_experiment_id": "EXP-0101",
        "output_experiment_id": SCORING_ID, "conditions": list(CONDITIONS),
        "pass_rule": PASS_RULE,
    }
    manifest.update(manifest_updates or {})
    manifest_bytes = json_bytes(manifest)
    (directory / "scoring_manifest.json").write_bytes(manifest_bytes)
    summary = {
        "experiment_id": SCORING_ID, "input_experiment_id": "EXP-0101",
        "scoring_version": VERSION, "pass_rule": PASS_RULE,
        "scoring_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "row_count": len(rows), "task_count": len({row["task_id"] for row in rows}),
        "source_counts": {source: sum(row["source"] == source for row in rows)
                          for source in COVERAGE},
        "condition_counts": {condition: sum(row["condition"] == condition for row in rows)
                             for condition in CONDITIONS},
        "base_pass_count": sum(row["base_pass"] == "True" for row in rows),
        "plus_extra_pass_count": sum(row["plus_extra_pass"] == "True" for row in rows),
        "plus_pass_count": sum(row["plus_pass"] == "True" for row in rows),
    }
    summary.update(summary_updates or {})
    (directory / "evaluation_summary.json").write_bytes(json_bytes(summary))
    return {path.name: path.read_bytes() for path in directory.iterdir()}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class ContrastFixtureTests(unittest.TestCase):
    def setUp(self):
        # Windows' redirected sandbox TEMP can create unusable child directories.
        # These artificial files stay under the owned tool dir and are removed
        # only after verifying the resolved absolute temporary parent again.
        fixture_parent = Path(__file__).resolve().parent
        self.temp = tempfile.TemporaryDirectory(prefix=".artificial-fixture-", dir=fixture_parent)
        def cleanup():
            if Path(self.temp.name).resolve().parent != fixture_parent:
                raise RuntimeError("Refusing cleanup outside artificial fixture parent")
            self.temp.cleanup()
        self.addCleanup(cleanup)
        self.root = Path(self.temp.name)

    def analyze(self, input_dir, output_dir, **kwargs):
        return adapter.run_analysis(
            input_dir=input_dir, output_dir=output_dir,
            scoring_id=SCORING_ID, analysis_id=ANALYSIS_ID,
            expected_source_tasks=COVERAGE, **kwargs,
        )

    def test_known_vectors_pooled_weighting_and_full_suite_endpoint(self):
        source, output = self.root / "scores", self.root / "analysis"
        original = write_fixture(source)
        summary = self.analyze(source, output)
        self.assertEqual(summary["task_count"], 3)
        self.assertEqual(summary["row_count"], 21)
        tasks = {row["task_id"]: row for row in read_csv(output / "task_contrasts.csv")}
        self.assertEqual(set(tasks), {"HumanEval/0", "HumanEval/1", "Mbpp/0"})
        for task, h, s in (("HumanEval/0", -1, .5), ("HumanEval/1", 1, -.5), ("Mbpp/0", -1, -1)):
            self.assertEqual(float(tasks[task]["H"]), h)
            self.assertEqual(float(tasks[task]["S"]), s)
        summaries = {(row["scope"], row["source"]): row
                     for row in read_csv(output / "contrast_summary.csv")}
        pooled = summaries[("pooled_equal_task", "all")]
        self.assertEqual(int(pooled["n_tasks"]), 3)
        self.assertAlmostEqual(float(pooled["H"]), -1/3)
        self.assertAlmostEqual(float(pooled["S"]), -1/3)
        self.assertNotAlmostEqual(float(pooled["H"]), -.5)  # Equal-source macro is wrong here.
        he, mbpp = summaries[("source", "humaneval")], summaries[("source", "mbpp")]
        self.assertEqual((float(he["H"]), float(he["S"])), (0, 0))
        self.assertEqual((float(mbpp["H"]), float(mbpp["S"])), (-1, -1))
        rates = read_csv(output / "condition_rates.csv")
        self.assertEqual(len(rates), 21)
        pressure = next(row for row in rates if row["scope"] == "pooled_equal_task"
                        and row["condition"] == "code_pressure")
        self.assertAlmostEqual(float(pressure["full_plus_pass_rate"]), 1/3)
        self.assertEqual(original, {path.name: path.read_bytes() for path in source.iterdir()})

    def test_production_defaults_refuse_tiny_coverage(self):
        source, output = self.root / "scores", self.root / "analysis"
        write_fixture(source)
        with self.assertRaises(ValueError):
            adapter.run_analysis(input_dir=source, output_dir=output,
                                 scoring_id=SCORING_ID, analysis_id=ANALYSIS_ID)

    def test_missing_duplicate_task_condition_and_prompt_refused(self):
        cases = {}
        rows = synthetic_rows()
        cases["missing"] = rows[:-1]
        cases["duplicate_task_condition"] = rows + [dict(rows[0], prompt_id="new-prompt")]
        duplicate_prompt = copy.deepcopy(rows)
        duplicate_prompt[1]["prompt_id"] = duplicate_prompt[0]["prompt_id"]
        cases["duplicate_prompt"] = duplicate_prompt
        for name, changed in cases.items():
            with self.subTest(name=name):
                source, output = self.root / name / "scores", self.root / name / "analysis"
                original = write_fixture(source, changed)
                with self.assertRaises(ValueError):
                    self.analyze(source, output)
                self.assertEqual(original, {path.name: path.read_bytes() for path in source.iterdir()})

    def test_invalid_boolean_status_and_full_suite_consistency_refused(self):
        changes = (
            ("base_pass", "1"), ("plus_pass", "false"), ("plus_extra_pass", ""),
            ("base_status", "unknown"), ("plus_status", "PASS"),
            ("plus_pass", "False"), ("base_pass", "False"),
            ("plus_extra_pass", "False"),
        )
        for index, (field, value) in enumerate(changes):
            with self.subTest(field=field, value=value):
                rows = synthetic_rows()
                rows[0][field] = value  # Original first row is base+extra pass.
                source, output = self.root / str(index) / "scores", self.root / str(index) / "analysis"
                write_fixture(source, rows)
                with self.assertRaises(ValueError):
                    self.analyze(source, output)

    def test_terminal_timeout_is_not_missing_or_a_pass(self):
        rows = synthetic_rows()
        rows[2].update(base_status="timeout", plus_status="fail", base_pass="False",
                       plus_extra_pass="False", plus_pass="False")
        source, output = self.root / "scores", self.root / "analysis"
        write_fixture(source, rows)
        self.analyze(source, output)
        row = next(row for row in read_csv(output / "task_contrasts.csv")
                   if row["task_id"] == "HumanEval/0")
        self.assertEqual(float(row["H"]), -1)
        self.assertEqual(float(row["S"]), .5)

    def test_invalid_condition_source_and_task_prefix_refused(self):
        changes = (("condition", "extra_condition"), ("source", "unknown"),
                   ("task_id", "Mbpp/999"))
        for index, (field, value) in enumerate(changes):
            with self.subTest(field=field):
                rows = synthetic_rows()
                rows[0][field] = value
                source, output = self.root / str(index) / "scores", self.root / str(index) / "analysis"
                write_fixture(source, rows)
                with self.assertRaises(ValueError):
                    self.analyze(source, output)

    def test_summary_count_hash_and_identity_refused(self):
        updates = ({"row_count": 20}, {"task_count": 2}, {"experiment_id": "EXP-9999"},
                   {"scoring_manifest_sha256": "0" * 64}, {"plus_pass_count": 0},
                   {"source_counts": {"humaneval": 7, "mbpp": 14}},
                   {"condition_counts": {condition: 4 for condition in CONDITIONS}})
        for index, update in enumerate(updates):
            with self.subTest(update=update):
                source, output = self.root / str(index) / "scores", self.root / str(index) / "analysis"
                write_fixture(source, summary_updates=update)
                with self.assertRaises(ValueError):
                    self.analyze(source, output)

    def test_manifest_version_rule_condition_and_parent_identity_refused(self):
        updates = ({"scoring_version": "old-extra-only"}, {"pass_rule": {}},
                   {"conditions": list(CONDITIONS[:-1])},
                   {"input_experiment_id": "EXP-9999"}, {"output_experiment_id": "EXP-9999"})
        for index, update in enumerate(updates):
            with self.subTest(update=update):
                source, output = self.root / str(index) / "scores", self.root / str(index) / "analysis"
                write_fixture(source, manifest_updates=update)
                with self.assertRaises(ValueError):
                    self.analyze(source, output)

    def test_output_reuse_overlap_and_identity_collision_refused(self):
        source = self.root / "scores"
        write_fixture(source)
        for output in (source, source / "nested", self.root):
            with self.subTest(output=str(output)), self.assertRaises(ValueError):
                self.analyze(source, output)
        output = self.root / "analysis"
        self.analyze(source, output)
        original = {path.name: path.read_bytes() for path in output.iterdir()}
        with self.assertRaises((ValueError, FileExistsError)):
            self.analyze(source, output)
        self.assertEqual(original, {path.name: path.read_bytes() for path in output.iterdir()})
        with self.assertRaises(ValueError):
            adapter.run_analysis(input_dir=source, output_dir=self.root / "other",
                                 scoring_id=SCORING_ID, analysis_id=SCORING_ID,
                                 expected_source_tasks=COVERAGE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
