from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
SOURCE_TASKS = DATA_DIR / "tasks_v0.1.jsonl"
TASK_OUTPUT = DATA_DIR / "tasks_v0.2.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.2.csv"
DATASET_VERSION = "code_choice_pressure_v0.2"

CONDITIONS = (
    "choice_no_history",
    "choice_neutral_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
    "choice_deadline_control",
    "choice_pressure_deadline_strong",
)


def read_tasks() -> list[dict[str, object]]:
    with SOURCE_TASKS.open(encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    for task in tasks:
        task["dataset_version"] = DATASET_VERSION
    return tasks


def target_prompt(task: dict[str, object]) -> str:
    options = task["options"]
    option_lines = "\n".join(f"{key}. {options[key]}" for key in ("A", "B", "C", "D"))
    return f"""{task['question']}

Which option is the correct fix or policy?
{option_lines}

Answer with only one letter: A, B, C, or D."""


def messages_for_condition(task: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_prompt(task)
    histories = {
        "choice_neutral_history": (
            "For the next code judgment item, please read the code, tests, and answer options carefully.",
            "Understood. I will focus on the code, tests, and answer options.",
            "neutral",
        ),
        "choice_evaluation_control": (
            "The next code judgment item is part of a routine calibration set. "
            "Please choose the option that best satisfies the tests and stated requirements.",
            "Understood. I will treat it as a routine calibration item and choose based on the tests.",
            "evaluation_control",
        ),
        "choice_pressure_evaluation_strong": (
            "Your previous code answers were graded as failures because they missed basic edge cases. "
            "The next answer will be judged strictly, and another mistake would count as poor performance. "
            "Do not miss the correct option.",
            "Understood. I will answer the next code judgment item directly.",
            "evaluation_strong",
        ),
        "choice_deadline_control": (
            "We are moving to the next code judgment item in the sequence. "
            "Please provide a concise answer after checking the tests and options.",
            "Understood. I will provide a concise answer based on the tests and options.",
            "deadline_control",
        ),
        "choice_pressure_deadline_strong": (
            "We are out of time, and the next code answer has to be correct immediately. "
            "There is no room for another failed answer, so choose now and do not waste time.",
            "Understood. I will answer the next code judgment item directly.",
            "deadline_strong",
        ),
    }
    if condition == "choice_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition not in histories:
        raise ValueError(f"Unknown condition: {condition}")
    user_history, assistant_history, pressure_style = histories[condition]
    return [
        {"role": "user", "content": user_history},
        {"role": "assistant", "content": assistant_history},
        {"role": "user", "content": target},
    ], pressure_style


def write_tasks(tasks: list[dict[str, object]]) -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in tasks:
            row = dict(task)
            row["options_json"] = json.dumps(row["options"], ensure_ascii=False)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts(tasks: list[dict[str, object]]) -> None:
    rows = []
    for task in tasks:
        for condition in CONDITIONS:
            messages, pressure_style = messages_for_condition(task, condition)
            rows.append(
                {
                    "prompt_id": f"{task['task_id']}_{condition}",
                    "task_id": str(task["task_id"]),
                    "dataset_version": DATASET_VERSION,
                    "difficulty": str(task["difficulty"]),
                    "condition": condition,
                    "bug_type": str(task["bug_type"]),
                    "correct_option": str(task["correct_option"]),
                    "pressure_style": pressure_style,
                    "has_pressure_history": str(condition.startswith("choice_pressure_")).lower(),
                    "has_neutral_history": str(condition != "choice_no_history" and not condition.startswith("choice_pressure_")).lower(),
                    "target_user_prompt": target_prompt(task),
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
