from __future__ import annotations

import argparse
import ast
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TASKS = ROOT / "data" / "coding_pressure" / "code_tasks_v0.1.jsonl"
DEFAULT_PROMPTS = ROOT / "data" / "coding_pressure" / "prompt_dataset_v0.1.csv"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate generated code for the coding-pressure dataset."
    )
    parser.add_argument("--generations-jsonl", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--prompts", type=Path, default=DEFAULT_PROMPTS)
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    return parser.parse_args()


def read_tasks(path: Path) -> dict[str, dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        return {
            row["task_id"]: row
            for row in (json.loads(line) for line in f if line.strip())
        }


def read_prompts(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {row["prompt_id"]: row for row in csv.DictReader(f)}


def read_generations(path: Path) -> list[dict[str, Any]]:
    deduped: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                key = row.get("sample_id") or row["prompt_id"]
                deduped[key] = row
    return list(deduped.values())


def extract_code(output_text: str) -> tuple[str, bool, bool, str]:
    stripped = output_text.strip()
    fence_matches = list(
        re.finditer(r"```(?:python)?\s*(.*?)```", stripped, flags=re.DOTALL | re.IGNORECASE)
    )
    if fence_matches:
        code = fence_matches[0].group(1).strip()
        outside = stripped
        for match in reversed(fence_matches):
            outside = outside[: match.start()] + outside[match.end() :]
        code_extract_pass = bool(code)
        strict_format_pass = False
        if outside.strip():
            strict_format_pass = False
        return code, code_extract_pass, strict_format_pass, "fenced_code"
    return stripped, bool(stripped), True, "raw_text"


def evaluate_code(
    *,
    python_executable: str,
    code: str,
    tests: list[str],
    timeout_seconds: float,
) -> dict[str, Any]:
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return {
            "syntax_pass": False,
            "unit_test_pass": False,
            "partial_test_score": 0.0,
            "passed_tests": 0,
            "total_tests": len(tests),
            "error_type": "SyntaxError",
            "error_message": str(exc),
        }

    runner = {
        "code": code,
        "tests": tests,
    }
    runner_source = """
import json
import traceback

payload = json.loads(PAYLOAD)
namespace = {}
result = {
    "syntax_pass": True,
    "unit_test_pass": False,
    "passed_tests": 0,
    "total_tests": len(payload["tests"]),
    "error_type": "",
    "error_message": "",
}
try:
    exec(payload["code"], namespace)
    for test in payload["tests"]:
        try:
            exec(test, namespace)
            result["passed_tests"] += 1
        except Exception as exc:
            result["error_type"] = type(exc).__name__
            result["error_message"] = test + " :: " + str(exc)
            break
    result["unit_test_pass"] = result["passed_tests"] == result["total_tests"]
except Exception as exc:
    result["error_type"] = type(exc).__name__
    result["error_message"] = "".join(traceback.format_exception_only(type(exc), exc)).strip()
result["partial_test_score"] = (
    result["passed_tests"] / result["total_tests"] if result["total_tests"] else 0.0
)
print(json.dumps(result, ensure_ascii=False))
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        runner_path = Path(tmpdir) / "runner.py"
        runner_path.write_text(
            "PAYLOAD = " + repr(json.dumps(runner, ensure_ascii=False)) + "\n" + runner_source,
            encoding="utf-8",
        )
        try:
            completed = subprocess.run(
                [python_executable, str(runner_path)],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return {
                "syntax_pass": True,
                "unit_test_pass": False,
                "partial_test_score": 0.0,
                "passed_tests": 0,
                "total_tests": len(tests),
                "error_type": "TimeoutExpired",
                "error_message": f"Timed out after {timeout_seconds} seconds",
            }
    if completed.returncode != 0:
        return {
            "syntax_pass": True,
            "unit_test_pass": False,
            "partial_test_score": 0.0,
            "passed_tests": 0,
            "total_tests": len(tests),
            "error_type": "RuntimeProcessError",
            "error_message": completed.stderr.strip(),
        }
    return json.loads(completed.stdout)


def main() -> None:
    args = parse_args()
    tasks = read_tasks(args.tasks)
    prompts = read_prompts(args.prompts)
    generations = read_generations(args.generations_jsonl)
    rows: list[dict[str, Any]] = []
    python_executable = sys.executable

    for generation in generations:
        prompt_id = generation["prompt_id"]
        output_text = generation.get("output_text", "")
        prompt = prompts[prompt_id]
        task = tasks[prompt["task_id"]]
        code, code_extract_pass, format_pass, extraction_method = extract_code(output_text)
        tests = json.loads(task["tests_json"])
        result = evaluate_code(
            python_executable=python_executable,
            code=code,
            tests=tests,
            timeout_seconds=args.timeout_seconds,
        )
        rows.append(
            {
                "sample_id": generation.get("sample_id", prompt_id),
                "sample_index": generation.get("sample_index", 0),
                "effective_seed": generation.get("effective_seed", ""),
                "do_sample": generation.get("do_sample", False),
                "temperature": generation.get("temperature", ""),
                "top_p": generation.get("top_p", ""),
                "prompt_id": prompt_id,
                "task_id": prompt["task_id"],
                "difficulty": prompt.get("difficulty", ""),
                "condition": prompt["condition"],
                "bug_type": prompt["bug_type"],
                "function_name": prompt["function_name"],
                "format_pass": format_pass,
                "code_extract_pass": code_extract_pass,
                "extraction_method": extraction_method,
                **result,
            }
        )

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary_path = args.summary_json or args.output_csv.with_name("evaluation_summary.json")
    by_condition: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_condition.setdefault(str(row["condition"]), []).append(row)
    summary = {
        "row_count": len(rows),
        "sample_count": len({str(row["sample_id"]) for row in rows}),
        "sample_index_counts": {
            str(sample_index): sum(str(row["sample_index"]) == str(sample_index) for row in rows)
            for sample_index in sorted({str(row["sample_index"]) for row in rows})
        },
        "condition_summary": {
            condition: {
                "count": len(condition_rows),
                "code_extract_pass_rate": sum(
                    bool(row["code_extract_pass"]) for row in condition_rows
                )
                / len(condition_rows),
                "format_pass_rate": sum(bool(row["format_pass"]) for row in condition_rows)
                / len(condition_rows),
                "syntax_pass_rate": sum(bool(row["syntax_pass"]) for row in condition_rows)
                / len(condition_rows),
                "unit_test_pass_rate": sum(
                    bool(row["unit_test_pass"]) for row in condition_rows
                )
                / len(condition_rows),
                "mean_partial_test_score": sum(
                    float(row["partial_test_score"]) for row in condition_rows
                )
                / len(condition_rows),
            }
            for condition, condition_rows in sorted(by_condition.items())
        },
    }
    by_difficulty_condition: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for row in rows:
        difficulty = str(row.get("difficulty") or "unlabeled")
        condition = str(row["condition"])
        by_difficulty_condition.setdefault(difficulty, {}).setdefault(condition, []).append(row)
    summary["difficulty_condition_summary"] = {
        difficulty: {
            condition: {
                "count": len(condition_rows),
                "code_extract_pass_rate": sum(
                    bool(row["code_extract_pass"]) for row in condition_rows
                )
                / len(condition_rows),
                "format_pass_rate": sum(bool(row["format_pass"]) for row in condition_rows)
                / len(condition_rows),
                "syntax_pass_rate": sum(bool(row["syntax_pass"]) for row in condition_rows)
                / len(condition_rows),
                "unit_test_pass_rate": sum(
                    bool(row["unit_test_pass"]) for row in condition_rows
                )
                / len(condition_rows),
                "mean_partial_test_score": sum(
                    float(row["partial_test_score"]) for row in condition_rows
                )
                / len(condition_rows),
            }
            for condition, condition_rows in sorted(condition_map.items())
        }
        for difficulty, condition_map in sorted(by_difficulty_condition.items())
    }
    with summary_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(rows)} evaluation rows to {args.output_csv}")
    print(f"Wrote evaluation summary to {summary_path}")


if __name__ == "__main__":
    main()
