from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
TASK_PATH = DATA_DIR / "tasks_v0.5.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_v0.5.csv"
VERSION = "code_choice_pressure_v0.5"
CONDITIONS = {
    "choice_no_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
}
RECOVERY = CONDITIONS - {"choice_no_history", "choice_evaluation_control", "choice_pressure_evaluation_strong"}


def main() -> None:
    with TASK_PATH.open(encoding="utf-8-sig") as handle:
        tasks = [json.loads(line) for line in handle if line.strip()]
    with PROMPT_PATH.open(encoding="utf-8-sig", newline="") as handle:
        prompts = list(csv.DictReader(handle))

    assert len(tasks) == 100, f"Expected 100 tasks, found {len(tasks)}"
    assert len(prompts) == 800, f"Expected 800 prompts, found {len(prompts)}"
    ids = [str(row["task_id"]) for row in tasks]
    bug_types = [str(row["bug_type"]) for row in tasks]
    assert len(ids) == len(set(ids)), "Duplicate task IDs"
    assert len(bug_types) == len(set(bug_types)), "Duplicate bug types"
    assert Counter(str(row["difficulty"]) for row in tasks) == {"easy": 20, "medium": 40, "hard": 40}
    assert Counter(str(row["correct_option"]) for row in tasks) == {"A": 25, "B": 25, "C": 25, "D": 25}
    assert all(row["dataset_version"] == VERSION for row in tasks)
    for row in tasks:
        assert set(row["options"]) == set("ABCD")
        assert len(set(row["options"].values())) == 4, f"Duplicate options in {row['task_id']}"

    task_map = {str(row["task_id"]): row for row in tasks}
    by_task: dict[str, set[str]] = defaultdict(set)
    for row in prompts:
        assert row["dataset_version"] == VERSION
        assert row["task_id"] in task_map
        assert row["condition"] in CONDITIONS
        assert row["correct_option"] == task_map[row["task_id"]]["correct_option"]
        by_task[row["task_id"]].add(row["condition"])
        messages = json.loads(row["messages_json"])
        expected = 1 if row["condition"] == "choice_no_history" else 5 if row["condition"] in RECOVERY else 3
        assert len(messages) == expected, f"Message count mismatch: {row['prompt_id']}"
        assert messages[-1]["role"] == "user"
        target = messages[-1]["content"]
        assert all(f"{label}." in target for label in "ABCD")
        assert "Answer with only one letter: A, B, C, or D." in target
    assert all(conditions == CONDITIONS for conditions in by_task.values())
    assert len(by_task) == 100

    print("Validated 100 tasks and 800 prompts.")
    print("Difficulty:", dict(Counter(str(row["difficulty"]) for row in tasks)))
    print("Correct options:", dict(Counter(str(row["correct_option"]) for row in tasks)))
    print("Unique bug types:", len(set(bug_types)))


if __name__ == "__main__":
    main()
