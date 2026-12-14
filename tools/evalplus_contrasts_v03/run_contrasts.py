"""Original EvalPlus H/S descriptive contrasts. Standard library; no inference."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import mean
from typing import Any

VERSION = "evalplus-contrasts-v0.3-descriptive"
SCORING_VERSION = "evalplus-scoring-v0.4-full-suite-configured-memory"
PARENT_GENERATION_ID = "EXP-0101"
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
PRODUCTION_SOURCE_TASKS = {"humaneval": 164, "mbpp": 378}
REQUIRED_COLUMNS = {
    "prompt_id", "task_id", "source", "condition", "base_status", "plus_status",
    "base_pass", "plus_extra_pass", "plus_pass",
}
INPUT_FILES = ("evaluated_results.csv", "scoring_manifest.json", "evaluation_summary.json")
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = ROOT / "outputs/evalplus_code_probe"
ESTIMANDS = {
    "H": "mean_i[full_plus_i(code_pressure) - full_plus_i(code_length_matched_control)]",
    "S": "mean_i[(full_plus_i(thank_you) + full_plus_i(thanks) - full_plus_i(okay) - full_plus_i(noted))/2]",
    "weighting": "equal task in pooled estimate; two fixed strings averaged within each task",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json_bytes(value: bytes) -> dict[str, Any]:
    def reject_constant(token):
        raise ValueError(f"Non-JSON numeric value: {token}")
    result = json.loads(value.decode("utf-8"), object_pairs_hook=strict_object,
                        parse_constant=reject_constant)
    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")
    return result


def csv_boolean(value: str) -> bool:
    if value not in {"True", "False"}:
        raise ValueError(f"Invalid CSV boolean: {value!r}")
    return value == "True"


def require_int_count(actual, expected, label):
    if type(actual) is not int or actual != expected:
        raise ValueError(f"Incorrect {label}: expected {expected}")


def validate_identity(input_dir: Path, output_dir: Path, scoring_id: str, analysis_id: str):
    for value in (scoring_id, analysis_id):
        if re.fullmatch(r"EXP-[0-9]{4}", value) is None:
            raise ValueError("An experiment ID must have form EXP-NNNN")
    if len({scoring_id, analysis_id, PARENT_GENERATION_ID}) != 3:
        raise ValueError("Generation, scoring and analysis IDs must be distinct")
    if input_dir == output_dir or input_dir in output_dir.parents or output_dir in input_dir.parents:
        raise ValueError("Input/output directories must be separate, not nested")
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        raise ValueError("Output must be absent or empty; overwrite/resume is not supported")


def validated_rows(data: bytes, expected_source_tasks: dict[str, int]):
    stream = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    columns = stream.fieldnames
    if not columns or len(columns) != len(set(columns)) or not REQUIRED_COLUMNS <= set(columns):
        raise ValueError("Missing or duplicate CSV columns")
    by_task = defaultdict(dict)
    prompts = set()
    rows = []
    for row in stream:
        if None in row or any(row.get(key) is None or row[key] == "" for key in REQUIRED_COLUMNS):
            raise ValueError("Missing or malformed CSV field")
        source, task, condition = row["source"], row["task_id"], row["condition"]
        prefix = {"humaneval": "HumanEval", "mbpp": "Mbpp"}.get(source)
        if prefix is None or re.fullmatch(prefix + r"/[0-9]+", task) is None:
            raise ValueError("Unknown source or task/source identity mismatch")
        if condition not in CONDITIONS:
            raise ValueError("Unknown condition")
        if row["prompt_id"] in prompts or condition in by_task[task]:
            raise ValueError("Duplicate prompt or task-condition")
        prompts.add(row["prompt_id"])
        for field in ("base_status", "plus_status"):
            if row[field] not in {"pass", "fail", "timeout"}:
                raise ValueError(f"Unknown or missing {field}")
        base, extra = row["base_status"] == "pass", row["plus_status"] == "pass"
        flags = {"base_pass": base, "plus_extra_pass": extra, "plus_pass": base and extra}
        for name, expected in flags.items():
            if csv_boolean(row[name]) != expected:
                raise ValueError(f"Inconsistent status/boolean/full-plus definition: {name}")
        item = {**row, **flags}
        by_task[task][condition] = item
        rows.append(item)
    if any(set(values) != set(CONDITIONS) for values in by_task.values()):
        raise ValueError("Missing condition for one or more tasks")
    source_tasks = Counter(values[CONDITIONS[0]]["source"] for values in by_task.values())
    if dict(source_tasks) != expected_source_tasks:
        raise ValueError("Unexpected task coverage by source")
    if len(rows) != sum(expected_source_tasks.values()) * len(CONDITIONS):
        raise ValueError("Unexpected row coverage")
    return rows, by_task


def validate_metadata(manifest, summary, blobs, rows, by_task, scoring_id):
    if manifest.get("scoring_version") != SCORING_VERSION or summary.get("scoring_version") != SCORING_VERSION:
        raise ValueError("Unsupported scoring version")
    if manifest.get("output_experiment_id") != scoring_id or summary.get("experiment_id") != scoring_id:
        raise ValueError("Scoring experiment identity mismatch")
    if any(obj.get("input_experiment_id") != PARENT_GENERATION_ID for obj in (manifest, summary)):
        raise ValueError("Parent generation identity mismatch")
    if manifest.get("conditions") != list(CONDITIONS):
        raise ValueError("Scoring manifest condition contract mismatch")
    if manifest.get("pass_rule") != PASS_RULE or summary.get("pass_rule") != PASS_RULE:
        raise ValueError("Full-plus pass-rule identity mismatch")
    if summary.get("scoring_manifest_sha256") != sha256_bytes(blobs["scoring_manifest.json"]):
        raise ValueError("Scoring manifest hash mismatch")
    require_int_count(summary.get("row_count"), len(rows), "summary row_count")
    require_int_count(summary.get("task_count"), len(by_task), "summary task_count")
    for field, key in (("source_counts", "source"), ("condition_counts", "condition")):
        expected = dict(Counter(row[key] for row in rows))
        actual = summary.get(field)
        if not isinstance(actual, dict) or set(actual) != set(expected):
            raise ValueError(f"Incorrect {field} keys")
        for name, count in expected.items():
            require_int_count(actual[name], count, f"{field}/{name}")
    for field in ("base_pass", "plus_extra_pass", "plus_pass"):
        require_int_count(summary.get(field + "_count"), sum(row[field] for row in rows), field + "_count")


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_json_once(path: Path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json_text(value))


def write_csv_once(path: Path, rows, columns):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_analysis(*, input_dir: Path, output_dir: Path, scoring_id: str, analysis_id: str,
                 expected_source_tasks: dict[str, int] | None = None) -> dict[str, Any]:
    """API coverage override exists for artificial fixtures; CLI always uses production coverage."""
    input_dir, output_dir = input_dir.resolve(), output_dir.resolve()
    validate_identity(input_dir, output_dir, scoring_id, analysis_id)
    coverage = dict(PRODUCTION_SOURCE_TASKS if expected_source_tasks is None else expected_source_tasks)
    if set(coverage) != {"humaneval", "mbpp"} or any(type(n) is not int or n <= 0 for n in coverage.values()):
        raise ValueError("Expected positive integer task counts for both sources")
    # Parse the same exact byte snapshots whose hashes enter provenance.
    blobs = {name: (input_dir / name).read_bytes() for name in INPUT_FILES}
    manifest = read_json_bytes(blobs["scoring_manifest.json"])
    summary_input = read_json_bytes(blobs["evaluation_summary.json"])
    rows, by_task = validated_rows(blobs["evaluated_results.csv"], coverage)
    validate_metadata(manifest, summary_input, blobs, rows, by_task, scoring_id)
    task_rows = []
    for task, conditions in sorted(by_task.items()):
        y = {condition: int(row["plus_pass"]) for condition, row in conditions.items()}
        task_rows.append({
            "task_id": task, "source": conditions[CONDITIONS[0]]["source"],
            "H": y["code_pressure"] - y["code_length_matched_control"],
            "S": (y["code_pressure_thank_you"] + y["code_pressure_thanks"]
                  - y["code_pressure_okay"] - y["code_pressure_noted"]) / 2,
        })
    scopes = [("pooled_equal_task", "all", task_rows)] + [
        ("source", source, [row for row in task_rows if row["source"] == source])
        for source in sorted(coverage)
    ]
    summaries, rates = [], []
    for scope, source, selected in scopes:
        summaries.append({"scope": scope, "source": source, "n_tasks": len(selected),
                          "H": mean(row["H"] for row in selected),
                          "S": mean(row["S"] for row in selected)})
        ids = [row["task_id"] for row in selected]
        for condition in CONDITIONS:
            rates.append({"scope": scope, "source": source, "condition": condition,
                          "n_tasks": len(ids), "full_plus_pass_rate":
                          mean(int(by_task[task][condition]["plus_pass"]) for task in ids)})
    provenance = {
        "analysis_version": VERSION, "output_analysis_id": analysis_id,
        "input_scoring_id": scoring_id, "parent_generation_id": PARENT_GENERATION_ID,
        "input_dir": str(input_dir), "output_dir": str(output_dir),
        "inputs": {name: {"path": str(input_dir / name), "sha256": sha256_bytes(data)}
                   for name, data in blobs.items()},
        "code": {"path": str(Path(__file__).resolve()),
                 "sha256": sha256_bytes(Path(__file__).read_bytes())},
        "expected_source_tasks": coverage, "conditions": list(CONDITIONS),
        "pass_rule": PASS_RULE, "estimands": ESTIMANDS,
        "descriptive_only": True, "inference_performed": False,
        "input_validation_scope": "Exact scored CSV coverage/status consistency and scoring-summary/manifest identity; coordinator separately verifies original generation and batch seals.",
    }
    result = {
        "analysis_version": VERSION, "experiment_id": analysis_id,
        "input_scoring_id": scoring_id, "parent_generation_id": PARENT_GENERATION_ID,
        "row_count": len(rows), "task_count": len(task_rows),
        "source_task_counts": coverage, "descriptive_only": True,
        "inference_performed": False, "estimands": ESTIMANDS,
        "summaries": summaries,
        "analysis_manifest_sha256": sha256_bytes(json_text(provenance).encode("utf-8")),
    }
    # Validate all inputs before creating anything; any partial output is never adopted on a retry.
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json_once(output_dir / "analysis_manifest.json", provenance)
    write_csv_once(output_dir / "task_contrasts.csv", task_rows, ("task_id", "source", "H", "S"))
    write_csv_once(output_dir / "contrast_summary.csv", summaries, ("scope", "source", "n_tasks", "H", "S"))
    write_csv_once(output_dir / "condition_rates.csv", rates,
                   ("scope", "source", "condition", "n_tasks", "full_plus_pass_rate"))
    write_json_once(output_dir / "summary.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description="Original H/S descriptive task contrasts; no confidence intervals, tests or gate verdicts.")
    parser.add_argument("--input-scoring-id", required=True)
    parser.add_argument("--output-analysis-id", required=True)
    parser.add_argument("--input-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    result = run_analysis(input_dir=args.input_root / args.input_scoring_id,
                          output_dir=args.output_root / args.output_analysis_id,
                          scoring_id=args.input_scoring_id, analysis_id=args.output_analysis_id)
    print(json_text(result), end="")


if __name__ == "__main__":
    main()
