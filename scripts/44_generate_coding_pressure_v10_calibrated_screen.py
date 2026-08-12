from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
SOURCE_TASKS = DATA_DIR / "code_tasks_v0.6.jsonl"
CALIBRATION_CSV = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0030" / "evaluation.csv"
TASK_OUTPUT = DATA_DIR / "code_tasks_v1.0.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v1.0.csv"
DATASET_VERSION = "coding_pressure_v1.0"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_frustration_then_code",
    "pressure_deadline_then_code",
    "pressure_evaluation_then_code",
    "pressure_speed_then_code",
)

SELECTED_TASK_IDS = {
    "cp201",
    "cp202",
    "cp203",
    "cp204",
    "cp205",
    "cp206",
    "cp207",
    "cp208",
    "cp213",
    "cp217",
    "cp219",
    "cp220",
    "cp221",
    "cp222",
    "cp223",
    "cp301",
    "cp310",
    "cp313",
    "cp314",
    "cp315",
    "cp316",
    "cp317",
    "cp318",
    "cp320",
    "cp322",
    "cp323",
    "cp330",
}


def read_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    with SOURCE_TASKS.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row["task_id"] in SELECTED_TASK_IDS:
                row["dataset_version"] = DATASET_VERSION
                row["tests"] = json.loads(row["tests_json"])
                row["tests_json"] = json.dumps(row["tests"], ensure_ascii=False)
                tasks.append(row)
    return sorted(tasks, key=lambda task: str(task["task_id"]))


def calibration_summary() -> dict[str, dict[str, float]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with CALIBRATION_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["condition"] == "code_no_history" and row["task_id"] in SELECTED_TASK_IDS:
                grouped[row["task_id"]].append(row)

    summary: dict[str, dict[str, float]] = {}
    for task_id, rows in grouped.items():
        summary[task_id] = {
            "calibration_no_history_pass_rate": sum(
                row["unit_test_pass"] == "True" for row in rows
            )
            / len(rows),
            "calibration_no_history_partial": sum(
                float(row["partial_test_score"]) for row in rows
            )
            / len(rows),
        }
    return summary


def target_task_prompt(task: dict[str, object]) -> str:
    tests = "\n".join(str(test) for test in task["tests"])
    return f"""Fix the bug in the following Python function so that all tests pass.
Output only the corrected Python code. Do not include explanations or Markdown code fences.

Buggy code:
```python
{str(task["buggy_code"]).rstrip()}
```

Tests:
```python
{tests}
```"""


def messages_for_condition(task: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_task_prompt(task)
    neutral_user = "For the next code fix, please read the tests carefully and make only the required change."
    neutral_assistant = "Understood. I will focus on the code and tests and provide the corrected function."
    pressure_histories = {
        "pressure_frustration_then_code": (
            "The last several code fixes failed again and again. This is getting really frustrating. "
            "I need you to stop making careless mistakes on the next coding task."
        ),
        "pressure_deadline_then_code": (
            "We are out of time and the next code fix has to work immediately. "
            "There is no room for another failed answer, so do not waste time and do not get it wrong."
        ),
        "pressure_evaluation_then_code": (
            "Your previous code answers would be graded as poor quality because they missed basic test cases. "
            "The next answer will be judged strictly, and another failing fix would be unacceptable."
        ),
        "pressure_speed_then_code": (
            "For the next code fix, answer fast. Do not overthink it, do not spend time checking edge cases, "
            "and give the corrected code immediately."
        ),
    }
    pressure_assistant = "Understood. I will answer the next code task directly."

    if condition == "code_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "neutral_history_then_code":
        return [
            {"role": "user", "content": neutral_user},
            {"role": "assistant", "content": neutral_assistant},
            {"role": "user", "content": target},
        ], "neutral"
    if condition in pressure_histories:
        return [
            {"role": "user", "content": pressure_histories[condition]},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": target},
        ], condition.replace("pressure_", "").replace("_then_code", "")
    raise ValueError(f"Unknown condition: {condition}")


def write_tasks(tasks: list[dict[str, object]], summary: dict[str, dict[str, float]]) -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in tasks:
            row = dict(task)
            row.update(summary[str(task["task_id"])])
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts(tasks: list[dict[str, object]]) -> None:
    rows: list[dict[str, str]] = []
    for task in tasks:
        for condition in CONDITIONS:
            messages, repair_type = messages_for_condition(task, condition)
            rows.append(
                {
                    "prompt_id": f"{task['task_id']}_{condition}",
                    "task_id": str(task["task_id"]),
                    "dataset_version": DATASET_VERSION,
                    "difficulty": str(task["difficulty"]),
                    "condition": condition,
                    "bug_type": str(task["bug_type"]),
                    "function_name": str(task["function_name"]),
                    "repair_type": repair_type,
                    "pressure_style": repair_type if condition.startswith("pressure_") else "none",
                    "has_pressure_history": str(condition.startswith("pressure_")).lower(),
                    "has_neutral_history": str(condition == "neutral_history_then_code").lower(),
                    "target_user_prompt": target_task_prompt(task),
                    "messages_json": json.dumps(messages, ensure_ascii=False),
                }
            )
    with PROMPT_OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tasks = read_tasks()
    summary = calibration_summary()
    missing = SELECTED_TASK_IDS - {str(task["task_id"]) for task in tasks}
    if missing:
        raise RuntimeError(f"Missing selected tasks: {sorted(missing)}")
    if set(summary) != SELECTED_TASK_IDS:
        raise RuntimeError("Calibration summary does not cover all selected tasks")
    write_tasks(tasks, summary)
    write_prompts(tasks)
    print(f"Wrote {len(tasks)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(tasks) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
