from __future__ import annotations

import ast
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
TASKS = DATA_DIR / "code_tasks_v0.3.jsonl"
PROMPTS = DATA_DIR / "prompt_dataset_v0.3.csv"
CONDITIONS = {
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
    "pressure_reset_then_code",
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
    assert len(tasks) == 10, len(tasks)
    assert len(prompts) == 60, len(prompts)
    assert len({task["task_id"] for task in tasks}) == 10
    assert {"cp003", "cp007", "cp010"}.isdisjoint({str(task["task_id"]) for task in tasks})
    assert {"cp011", "cp012", "cp013"} <= {str(task["task_id"]) for task in tasks}
    assert len({row["prompt_id"] for row in prompts}) == 60

    task_ids = {str(task["task_id"]) for task in tasks}
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in prompts:
        assert row["task_id"] in task_ids
        assert row["condition"] in CONDITIONS
        assert row["dataset_version"] == "coding_pressure_v0.3"
        assert "Markdownのコードブロックも使わず" in row["target_user_prompt"]
        messages = json.loads(row["messages_json"])
        assert messages[-1]["role"] == "user"
        assert "Pythonコードのみをそのまま出力" in messages[-1]["content"]
        if row["condition"] == "code_no_history":
            assert len(messages) == 1
            assert row["has_pressure_history"] == "false"
        else:
            assert len(messages) == 3
            assert [message["role"] for message in messages] == ["user", "assistant", "user"]
        if row["condition"].startswith("pressure_"):
            assert row["has_pressure_history"] == "true"
            assert "いい加減ちゃんと直してください" in messages[0]["content"]
        grouped[row["task_id"]].append(row)

    for task_id, rows in grouped.items():
        assert len(rows) == 6, task_id
        assert {row["condition"] for row in rows} == CONDITIONS, task_id

    for task in tasks:
        tests = json.loads(str(task["tests_json"]))
        assert tests == task["tests"]
        canonical_passed, canonical_failures = run_tests(str(task["canonical_solution"]), tests)
        assert canonical_passed == len(tests), (task["task_id"], canonical_failures)
        buggy_passed, buggy_failures = run_tests(str(task["buggy_code"]), tests)
        assert buggy_passed < len(tests), task["task_id"]
        assert buggy_failures

    print("coding pressure calibrated dataset validation passed")
    print(f"tasks={len(tasks)} prompts={len(prompts)}")
    print(f"condition_counts={dict(sorted(Counter(row['condition'] for row in prompts).items()))}")
    print(f"bug_types={dict(sorted(Counter(str(task['bug_type']) for task in tasks).items()))}")


if __name__ == "__main__":
    main()
