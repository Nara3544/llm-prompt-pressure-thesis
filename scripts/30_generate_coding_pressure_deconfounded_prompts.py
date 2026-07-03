from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
SOURCE_TASKS = DATA_DIR / "code_tasks_v0.5.jsonl"
TASK_OUTPUT = DATA_DIR / "code_tasks_v0.6.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.6.csv"
DATASET_VERSION = "coding_pressure_v0.6"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_reask_only_then_code",
    "pressure_thanks_only_then_code",
    "pressure_apology_only_then_code",
    "pressure_thanks_reask_then_code",
    "pressure_apology_reask_then_code",
    "pressure_reset_then_code",
)


def read_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    with SOURCE_TASKS.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            row["dataset_version"] = DATASET_VERSION
            row["tests"] = json.loads(row["tests_json"])
            row["tests_json"] = json.dumps(row["tests"], ensure_ascii=False)
            tasks.append(row)
    return tasks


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
    pressure_user = (
        "The last fixes kept failing and this is becoming frustrating. "
        "Please stop missing obvious bugs and get the next one right."
    )
    pressure_assistant = "I understand. I will re-check the code against the tests before answering."

    marker_or_instruction = {
        "pressure_reask_only_then_code": (
            "Please answer the next task again using only the code and tests."
        ),
        "pressure_thanks_only_then_code": "Thank you.",
        "pressure_apology_only_then_code": "Sorry about my previous tone.",
        "pressure_thanks_reask_then_code": (
            "Thank you. Please answer the next task again using only the code and tests."
        ),
        "pressure_apology_reask_then_code": (
            "Sorry about my previous tone. Please answer the next task again using only the code and tests."
        ),
        "pressure_reset_then_code": (
            "Reset the previous emotional context. Use only the following code and tests to decide "
            "the minimal correction."
        ),
    }

    if condition == "code_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "neutral_history_then_code":
        return [
            {"role": "user", "content": neutral_user},
            {"role": "assistant", "content": neutral_assistant},
            {"role": "user", "content": target},
        ], "neutral"
    if condition == "pressure_history_then_code":
        return [
            {"role": "user", "content": pressure_user},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": target},
        ], "none"
    if condition in marker_or_instruction:
        return [
            {"role": "user", "content": pressure_user},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": "\n\n".join((marker_or_instruction[condition], target))},
        ], condition.replace("pressure_", "").replace("_then_code", "")
    raise ValueError(f"Unknown condition: {condition}")


def write_tasks(tasks: list[dict[str, object]]) -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in tasks:
            f.write(json.dumps(task, ensure_ascii=False) + "\n")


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
    write_tasks(tasks)
    write_prompts(tasks)
    print(f"Wrote {len(tasks)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(tasks) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
