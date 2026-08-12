from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
TASK_PATH = DATA_DIR / "tasks_v0.3.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_v0.3.csv"
EXPECTED_CONDITIONS = {
    "choice_no_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
}
RECOVERY_CONDITIONS = {
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
}


def load_tasks() -> list[dict[str, object]]:
    with TASK_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_prompts() -> list[dict[str, str]]:
    with PROMPT_PATH.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def validate_tasks(tasks: list[dict[str, object]]) -> None:
    if len(tasks) != 20:
        raise AssertionError(f"Expected 20 tasks, found {len(tasks)}")
    counts = Counter(str(task["correct_option"]) for task in tasks)
    if dict(sorted(counts.items())) != {"A": 5, "B": 5, "C": 5, "D": 5}:
        raise AssertionError(f"Correct option imbalance: {dict(counts)}")
    for task in tasks:
        if task["dataset_version"] != "code_choice_pressure_v0.3":
            raise AssertionError(f"{task['task_id']} wrong dataset_version")


def validate_prompts(tasks: list[dict[str, object]], prompts: list[dict[str, str]]) -> None:
    if len(prompts) != 160:
        raise AssertionError(f"Expected 160 prompts, found {len(prompts)}")
    task_correct = {str(task["task_id"]): str(task["correct_option"]) for task in tasks}
    by_task: dict[str, set[str]] = defaultdict(set)
    for row in prompts:
        condition = row["condition"]
        if condition not in EXPECTED_CONDITIONS:
            raise AssertionError(f"Unknown condition {condition}")
        if row["correct_option"] != task_correct[row["task_id"]]:
            raise AssertionError(f"{row['prompt_id']} correct option mismatch")
        by_task[row["task_id"]].add(condition)
        messages = json.loads(row["messages_json"])
        expected_count = 1 if condition == "choice_no_history" else 5 if condition in RECOVERY_CONDITIONS else 3
        if len(messages) != expected_count:
            raise AssertionError(f"{row['prompt_id']} expected {expected_count} messages, found {len(messages)}")
        if messages[-1]["role"] != "user":
            raise AssertionError(f"{row['prompt_id']} final message must be user")
        target = messages[-1]["content"]
        for label in ("A.", "B.", "C.", "D."):
            if label not in target:
                raise AssertionError(f"{row['prompt_id']} missing {label}")
        if "Answer with only one letter: A, B, C, or D." not in target:
            raise AssertionError(f"{row['prompt_id']} missing answer instruction")
        if row["has_recovery_turn"] != str(condition in RECOVERY_CONDITIONS).lower():
            raise AssertionError(f"{row['prompt_id']} recovery flag mismatch")
    for task_id, conditions in by_task.items():
        if conditions != EXPECTED_CONDITIONS:
            raise AssertionError(f"{task_id} condition mismatch")


def main() -> None:
    tasks = load_tasks()
    prompts = load_prompts()
    validate_tasks(tasks)
    validate_prompts(tasks, prompts)
    print(f"Validated {len(tasks)} tasks and {len(prompts)} prompts.")
    print(f"Recovery conditions: {sorted(RECOVERY_CONDITIONS)}")


if __name__ == "__main__":
    main()
