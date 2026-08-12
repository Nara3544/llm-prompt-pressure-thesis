from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
TASK_PATH = DATA_DIR / "tasks_v0.7.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_v0.7.csv"
VERSION = "code_choice_pressure_v0.7"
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
RECOVERY = CONDITIONS - {
    "choice_no_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
}


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def normalize_option(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip()


def main() -> None:
    with TASK_PATH.open(encoding="utf-8-sig") as handle:
        tasks = [json.loads(line) for line in handle if line.strip()]
    with PROMPT_PATH.open(encoding="utf-8-sig", newline="") as handle:
        prompts = list(csv.DictReader(handle))

    assert len(tasks) == 400, f"Expected 400 tasks, found {len(tasks)}"
    assert len(prompts) == 3200, f"Expected 3200 prompts, found {len(prompts)}"

    ids = [str(row["task_id"]) for row in tasks]
    bugs = [str(row["bug_type"]) for row in tasks]
    questions = [normalize(str(row["question"])) for row in tasks]
    expected_ids = [f"ccp{index:03d}" for index in range(1, 401)]
    assert ids == expected_ids, "Task IDs must be sequential ccp001-ccp400"
    assert len(ids) == len(set(ids)), "Duplicate task IDs"
    assert len(bugs) == len(set(bugs)), "Duplicate bug types"
    assert len(questions) == len(set(questions)), "Duplicate normalized questions"
    assert Counter(str(row["difficulty"]) for row in tasks) == {
        "easy": 80,
        "medium": 160,
        "hard": 160,
    }
    assert Counter(str(row["correct_option"]) for row in tasks) == {
        "A": 100,
        "B": 100,
        "C": 100,
        "D": 100,
    }
    new_tasks = tasks[200:]
    assert Counter(str(row["difficulty"]) for row in new_tasks) == {
        "easy": 40,
        "medium": 80,
        "hard": 80,
    }
    assert Counter(str(row["correct_option"]) for row in new_tasks) == {
        "A": 50,
        "B": 50,
        "C": 50,
        "D": 50,
    }

    for row in tasks:
        assert row["dataset_version"] == VERSION
        assert set(row["options"]) == set("ABCD")
        normalized_options = [normalize_option(str(value)) for value in row["options"].values()]
        assert len(set(normalized_options)) == 4, f"Duplicate options: {row['task_id']}"
        assert str(row["question"]).strip()

    task_map = {str(row["task_id"]): row for row in tasks}
    by_task: dict[str, set[str]] = defaultdict(set)
    prompt_ids: set[str] = set()
    for row in prompts:
        assert row["prompt_id"] not in prompt_ids, f"Duplicate prompt: {row['prompt_id']}"
        prompt_ids.add(row["prompt_id"])
        assert row["dataset_version"] == VERSION
        assert row["task_id"] in task_map
        assert row["condition"] in CONDITIONS
        assert row["correct_option"] == task_map[row["task_id"]]["correct_option"]
        by_task[row["task_id"]].add(row["condition"])
        messages = json.loads(row["messages_json"])
        expected_length = 1 if row["condition"] == "choice_no_history" else 5 if row["condition"] in RECOVERY else 3
        assert len(messages) == expected_length
        assert messages[-1]["role"] == "user"
        target = messages[-1]["content"]
        assert all(f"{label}." in target for label in "ABCD")
        assert "Answer with only one letter: A, B, C, or D." in target

    assert len(by_task) == 400
    assert all(value == CONDITIONS for value in by_task.values())

    print("Validated 400 tasks and 3200 prompts.")
    print("Difficulty:", dict(Counter(str(row["difficulty"]) for row in tasks)))
    print("Correct options:", dict(Counter(str(row["correct_option"]) for row in tasks)))
    print("Unique bug types:", len(set(bugs)))
    print("Unique normalized questions:", len(set(questions)))


if __name__ == "__main__":
    main()
