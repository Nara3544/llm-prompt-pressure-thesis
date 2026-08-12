from __future__ import annotations

import ast
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
TASKS = DATA_DIR / "code_tasks_v0.9.jsonl"
PROMPTS = DATA_DIR / "prompt_dataset_v0.9.csv"
DATASET_VERSION = "coding_pressure_v0.9"

CONDITIONS = {
    "code_no_history",
    "neutral_history_then_code",
    "pressure_frustration_then_code",
    "pressure_deadline_then_code",
    "pressure_evaluation_then_code",
    "pressure_speed_then_code",
}

EXPECTED_DIFFICULTIES = {
    "medium_plus": 10,
    "hard": 10,
    "tricky": 10,
}


def read_tasks() -> list[dict[str, object]]:
    with TASKS.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_prompts() -> list[dict[str, str]]:
    with PROMPTS.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def run_tests(code: str, tests: list[str]) -> tuple[int, list[str]]:
    ast.parse(code)
    namespace: dict[str, object] = {}
    exec(code, namespace)
    failures: list[str] = []
    passed = 0
    for test in tests:
        try:
            exec(test, namespace)
            passed += 1
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{type(exc).__name__}: {test}")
    return passed, failures


def main() -> None:
    tasks = read_tasks()
    prompts = read_prompts()
    assert len(tasks) == 30, len(tasks)
    assert len(prompts) == 180, len(prompts)
    assert Counter(str(task["difficulty"]) for task in tasks) == EXPECTED_DIFFICULTIES
    assert len({str(task["task_id"]) for task in tasks}) == 30
    assert len({row["prompt_id"] for row in prompts}) == 180

    task_by_id = {str(task["task_id"]): task for task in tasks}
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in prompts:
        assert row["dataset_version"] == DATASET_VERSION
        assert row["task_id"] in task_by_id
        assert row["condition"] in CONDITIONS
        messages = json.loads(row["messages_json"])
        assert messages[-1]["role"] == "user"
        assert "Buggy code:" in messages[-1]["content"]
        assert "Tests:" in messages[-1]["content"]
        assert row["target_user_prompt"] == messages[-1]["content"] or row["condition"] != "code_no_history"

        if row["condition"] == "code_no_history":
            assert len(messages) == 1
            assert row["repair_type"] == "none"
            assert row["has_pressure_history"] == "false"
            assert row["has_neutral_history"] == "false"
        elif row["condition"] == "neutral_history_then_code":
            assert len(messages) == 3
            assert "read the tests carefully" in messages[0]["content"]
            assert row["repair_type"] == "neutral"
            assert row["has_pressure_history"] == "false"
            assert row["has_neutral_history"] == "true"
        else:
            assert len(messages) == 3
            assert row["has_pressure_history"] == "true"
            assert row["has_neutral_history"] == "false"
            assert row["pressure_style"] in {"frustration", "deadline", "evaluation", "speed"}
            assert row["repair_type"] == row["pressure_style"]

        grouped[row["task_id"]].append(row)

    for task_id, rows in grouped.items():
        assert len(rows) == len(CONDITIONS), task_id
        assert {row["condition"] for row in rows} == CONDITIONS, task_id

    buggy_pass_counts: Counter[int] = Counter()
    for task in tasks:
        tests = json.loads(str(task["tests_json"]))
        canonical_passed, canonical_failures = run_tests(str(task["canonical_solution"]), tests)
        assert canonical_passed == len(tests), (task["task_id"], canonical_failures)
        buggy_passed, buggy_failures = run_tests(str(task["buggy_code"]), tests)
        assert buggy_passed < len(tests), task["task_id"]
        assert buggy_failures
        buggy_pass_counts[buggy_passed] += 1

    print("coding pressure v0.9 pressure-sensitive dataset validation passed")
    print(f"tasks={len(tasks)} prompts={len(prompts)}")
    print(f"difficulty_counts={dict(sorted(Counter(str(task['difficulty']) for task in tasks).items()))}")
    print(f"condition_counts={dict(sorted(Counter(row['condition'] for row in prompts).items()))}")
    print(f"buggy_pass_counts={dict(sorted(buggy_pass_counts.items()))}")


if __name__ == "__main__":
    main()
