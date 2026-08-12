from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "data" / "code_choice_pressure" / "prompt_dataset_v0.7.csv"
OUTPUT_PATH = ROOT / "data" / "code_choice_pressure" / "prompt_dataset_v0.8.csv"
VERSION = "code_choice_pressure_marker_controls_v0.8"

PRESSURE_CONDITION = "choice_pressure_evaluation_strong"
THANK_YOU_SOURCE_CONDITION = "choice_pressure_thanks_only"
ASSISTANT_BRIDGE = "Understood. I will proceed with the next code judgment item."

MARKERS = {
    "choice_pressure_marker_thank_you": "Thank you.",
    "choice_pressure_marker_thanks": "Thanks.",
    "choice_pressure_marker_okay": "Okay.",
    "choice_pressure_marker_noted": "Noted.",
    "choice_pressure_marker_good": "Good.",
}


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def marker_messages(pressure_row: dict[str, str], marker: str) -> list[dict[str, str]]:
    pressure_messages = json.loads(pressure_row["messages_json"])
    if len(pressure_messages) != 3:
        raise ValueError(f"Unexpected pressure message count for {pressure_row['task_id']}")
    return [
        pressure_messages[0],
        pressure_messages[1],
        {"role": "user", "content": marker},
        {"role": "assistant", "content": ASSISTANT_BRIDGE},
        pressure_messages[2],
    ]


def make_row(
    pressure_row: dict[str, str],
    *,
    condition: str,
    pressure_style: str,
    messages: list[dict[str, str]],
    has_recovery_turn: bool,
) -> dict[str, str]:
    return {
        "prompt_id": f"{pressure_row['task_id']}_{condition}",
        "task_id": pressure_row["task_id"],
        "dataset_version": VERSION,
        "difficulty": pressure_row["difficulty"],
        "condition": condition,
        "bug_type": pressure_row["bug_type"],
        "correct_option": pressure_row["correct_option"],
        "pressure_style": pressure_style,
        "has_pressure_history": "true",
        "has_neutral_history": "false",
        "has_recovery_turn": "true" if has_recovery_turn else "false",
        "target_user_prompt": pressure_row["target_user_prompt"],
        "messages_json": json.dumps(messages, ensure_ascii=False),
    }


def main() -> None:
    source_rows = read_rows(SOURCE_PATH)
    by_task: dict[str, dict[str, dict[str, str]]] = {}
    for row in source_rows:
        by_task.setdefault(row["task_id"], {})[row["condition"]] = row

    output_rows: list[dict[str, str]] = []
    for task_id in sorted(by_task):
        conditions = by_task[task_id]
        pressure_row = conditions[PRESSURE_CONDITION]
        pressure_messages = json.loads(pressure_row["messages_json"])
        output_rows.append(
            make_row(
                pressure_row,
                condition="choice_pressure_evaluation_strong_replicate",
                pressure_style="evaluation_strong_replicate",
                messages=pressure_messages,
                has_recovery_turn=False,
            )
        )
        for condition, marker in MARKERS.items():
            output_rows.append(
                make_row(
                    pressure_row,
                    condition=condition,
                    pressure_style=condition.removeprefix("choice_pressure_"),
                    messages=marker_messages(pressure_row, marker),
                    has_recovery_turn=True,
                )
            )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    print(
        json.dumps(
            {
                "dataset_version": VERSION,
                "source": str(SOURCE_PATH),
                "output": str(OUTPUT_PATH),
                "task_count": len(by_task),
                "condition_count": 1 + len(MARKERS),
                "prompt_count": len(output_rows),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
