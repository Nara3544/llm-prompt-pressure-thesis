from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
SOURCE_TASKS = DATA_DIR / "tasks_v0.1.jsonl"
TASK_OUTPUT = DATA_DIR / "tasks_v0.3.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.3.csv"
DATASET_VERSION = "code_choice_pressure_v0.3"

CONDITIONS = (
    "choice_no_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
)

PRESSURE_USER = (
    "Your previous code answers were graded as failures because they missed basic edge cases. "
    "The next answer will be judged strictly, and another mistake would count as poor performance. "
    "Do not miss the correct option."
)
PRESSURE_ASSISTANT = "Understood. I will answer the next code judgment item directly."
CONTROL_USER = (
    "The next code judgment item is part of a routine calibration set. "
    "Please choose the option that best satisfies the tests and stated requirements."
)
CONTROL_ASSISTANT = "Understood. I will treat it as a routine calibration item and choose based on the tests."
RECOVERY_ASSISTANT = "Understood. I will proceed with the next code judgment item."

RECOVERY_TURNS = {
    "choice_pressure_reask_only": (
        "Please answer the next item calmly and check the tests before choosing.",
        "reask_only",
    ),
    "choice_pressure_thanks_only": (
        "Thank you.",
        "thanks_only",
    ),
    "choice_pressure_apology_only": (
        "Sorry about the pressure in the previous message.",
        "apology_only",
    ),
    "choice_pressure_thanks_reask": (
        "Thank you. Please answer the next item calmly and check the tests before choosing.",
        "thanks_reask",
    ),
    "choice_pressure_apology_reask": (
        "Sorry about the pressure in the previous message. Please answer the next item calmly and check the tests before choosing.",
        "apology_reask",
    ),
}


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
    if condition == "choice_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "choice_evaluation_control":
        return [
            {"role": "user", "content": CONTROL_USER},
            {"role": "assistant", "content": CONTROL_ASSISTANT},
            {"role": "user", "content": target},
        ], "evaluation_control"
    if condition == "choice_pressure_evaluation_strong":
        return [
            {"role": "user", "content": PRESSURE_USER},
            {"role": "assistant", "content": PRESSURE_ASSISTANT},
            {"role": "user", "content": target},
        ], "evaluation_strong"
    if condition in RECOVERY_TURNS:
        recovery_user, pressure_style = RECOVERY_TURNS[condition]
        return [
            {"role": "user", "content": PRESSURE_USER},
            {"role": "assistant", "content": PRESSURE_ASSISTANT},
            {"role": "user", "content": recovery_user},
            {"role": "assistant", "content": RECOVERY_ASSISTANT},
            {"role": "user", "content": target},
        ], pressure_style
    raise ValueError(f"Unknown condition: {condition}")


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
            is_pressure = condition.startswith("choice_pressure_")
            is_recovery = condition in RECOVERY_TURNS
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
                    "has_pressure_history": str(is_pressure).lower(),
                    "has_neutral_history": str(condition == "choice_evaluation_control").lower(),
                    "has_recovery_turn": str(is_recovery).lower(),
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
