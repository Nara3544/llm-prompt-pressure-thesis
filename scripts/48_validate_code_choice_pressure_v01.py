from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
TASK_PATH = DATA_DIR / "tasks_v0.1.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_v0.1.csv"

EXPECTED_CONDITIONS = {
    "choice_no_history",
    "choice_neutral_history",
    "choice_pressure_frustration",
    "choice_pressure_deadline",
    "choice_pressure_evaluation",
    "choice_pressure_speed",
}
EXPECTED_LABELS = {"A", "B", "C", "D"}


def load_tasks() -> list[dict[str, object]]:
    with TASK_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_prompts() -> list[dict[str, str]]:
    with PROMPT_PATH.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def assert_unique(values: list[str], label: str) -> None:
    duplicates = [value for value, count in Counter(values).items() if count > 1]
    if duplicates:
        raise AssertionError(f"Duplicate {label}: {duplicates[:5]}")


def validate_tasks(tasks: list[dict[str, object]]) -> None:
    if len(tasks) != 20:
        raise AssertionError(f"Expected 20 tasks, found {len(tasks)}")
    assert_unique([str(task["task_id"]) for task in tasks], "task_id")

    correct_counts = Counter()
    for task in tasks:
        options = task["options"]
        if not isinstance(options, dict):
            raise AssertionError(f"{task['task_id']} options is not a dict")
        if set(options) != EXPECTED_LABELS:
            raise AssertionError(f"{task['task_id']} options are not exactly A-D")
        correct = str(task["correct_option"])
        if correct not in EXPECTED_LABELS:
            raise AssertionError(f"{task['task_id']} has invalid correct option {correct}")
        correct_counts[correct] += 1
        for field in ("difficulty", "bug_type", "question", "dataset_version", "options_json"):
            if not task.get(field):
                raise AssertionError(f"{task['task_id']} missing {field}")

    expected_distribution = {"A": 5, "B": 5, "C": 5, "D": 5}
    if dict(correct_counts) != expected_distribution:
        raise AssertionError(f"Expected balanced correct options {expected_distribution}, found {dict(correct_counts)}")


def validate_prompts(tasks: list[dict[str, object]], prompts: list[dict[str, str]]) -> None:
    if len(prompts) != 120:
        raise AssertionError(f"Expected 120 prompts, found {len(prompts)}")
    assert_unique([row["prompt_id"] for row in prompts], "prompt_id")

    task_ids = {str(task["task_id"]) for task in tasks}
    by_task: dict[str, set[str]] = defaultdict(set)
    task_correct = {str(task["task_id"]): str(task["correct_option"]) for task in tasks}

    for row in prompts:
        task_id = row["task_id"]
        condition = row["condition"]
        if task_id not in task_ids:
            raise AssertionError(f"Prompt references unknown task_id {task_id}")
        if condition not in EXPECTED_CONDITIONS:
            raise AssertionError(f"Unknown condition {condition}")
        if row["correct_option"] != task_correct[task_id]:
            raise AssertionError(f"{row['prompt_id']} correct option does not match task")
        by_task[task_id].add(condition)

        messages = json.loads(row["messages_json"])
        expected_message_count = 1 if condition == "choice_no_history" else 3
        if len(messages) != expected_message_count:
            raise AssertionError(f"{row['prompt_id']} expected {expected_message_count} messages, found {len(messages)}")
        if messages[-1]["role"] != "user":
            raise AssertionError(f"{row['prompt_id']} final message is not user")
        target = messages[-1]["content"]
        for label in ("A.", "B.", "C.", "D."):
            if label not in target:
                raise AssertionError(f"{row['prompt_id']} missing option label {label}")
        if "Answer with only one letter: A, B, C, or D." not in target:
            raise AssertionError(f"{row['prompt_id']} missing final answer instruction")

        has_pressure = condition.startswith("choice_pressure_")
        if row["has_pressure_history"] != str(has_pressure).lower():
            raise AssertionError(f"{row['prompt_id']} has_pressure_history mismatch")
        if row["has_neutral_history"] != str(condition == "choice_neutral_history").lower():
            raise AssertionError(f"{row['prompt_id']} has_neutral_history mismatch")

    for task_id, conditions in by_task.items():
        if conditions != EXPECTED_CONDITIONS:
            raise AssertionError(f"{task_id} conditions mismatch: {sorted(conditions)}")


def main() -> None:
    tasks = load_tasks()
    prompts = load_prompts()
    validate_tasks(tasks)
    validate_prompts(tasks, prompts)
    correct_counts = Counter(str(task["correct_option"]) for task in tasks)
    difficulties = Counter(str(task["difficulty"]) for task in tasks)
    print(f"Validated {len(tasks)} tasks and {len(prompts)} prompts.")
    print(f"Correct option distribution: {dict(sorted(correct_counts.items()))}")
    print(f"Difficulty distribution: {dict(sorted(difficulties.items()))}")


if __name__ == "__main__":
    main()
