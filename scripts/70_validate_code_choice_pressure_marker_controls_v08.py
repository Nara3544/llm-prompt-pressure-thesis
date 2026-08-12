from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "data" / "code_choice_pressure" / "prompt_dataset_v0.7.csv"
DATASET_PATH = ROOT / "data" / "code_choice_pressure" / "prompt_dataset_v0.8.csv"
VERSION = "code_choice_pressure_marker_controls_v0.8"

PRESSURE_SOURCE = "choice_pressure_evaluation_strong"
THANK_YOU_SOURCE = "choice_pressure_thanks_only"
PRESSURE_REPLICATE = "choice_pressure_evaluation_strong_replicate"
ASSISTANT_BRIDGE = "Understood. I will proceed with the next code judgment item."
MARKERS = {
    "choice_pressure_marker_thank_you": "Thank you.",
    "choice_pressure_marker_thanks": "Thanks.",
    "choice_pressure_marker_okay": "Okay.",
    "choice_pressure_marker_noted": "Noted.",
    "choice_pressure_marker_good": "Good.",
}
EXPECTED_CONDITIONS = {PRESSURE_REPLICATE, *MARKERS}
EXPECTED_COLUMNS = (
    "prompt_id",
    "task_id",
    "dataset_version",
    "difficulty",
    "condition",
    "bug_type",
    "correct_option",
    "pressure_style",
    "has_pressure_history",
    "has_neutral_history",
    "has_recovery_turn",
    "target_user_prompt",
    "messages_json",
)
EXPECTED_TASK_COUNT = 400
EXPECTED_CONDITION_COUNT = EXPECTED_TASK_COUNT
EXPECTED_PROMPT_COUNT = EXPECTED_TASK_COUNT * len(EXPECTED_CONDITIONS)
EXPECTED_PRESSURE_STYLES = {
    PRESSURE_REPLICATE: "evaluation_strong_replicate",
    **{
        condition: condition.removeprefix("choice_pressure_")
        for condition in MARKERS
    },
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        actual_columns = tuple(reader.fieldnames or ())
        require(
            actual_columns == EXPECTED_COLUMNS,
            f"Unexpected columns in {path}: expected {EXPECTED_COLUMNS}, found {actual_columns}",
        )
        rows = list(reader)
    expected_column_set = set(EXPECTED_COLUMNS)
    for line_number, row in enumerate(rows, start=2):
        require(
            set(row) == expected_column_set,
            f"Unexpected row schema in {path} at line {line_number}: {sorted(str(key) for key in row)}",
        )
        missing_values = [column for column in EXPECTED_COLUMNS if row[column] is None]
        require(
            not missing_values,
            f"Missing CSV values in {path} at line {line_number}: {missing_values}",
        )
    return rows


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    prompt_id = row["prompt_id"]
    try:
        messages = json.loads(row["messages_json"])
    except (json.JSONDecodeError, TypeError) as error:
        raise ValueError(f"Invalid messages_json for {prompt_id}: {error}") from error
    require(
        isinstance(messages, list) and bool(messages),
        f"messages_json must contain a non-empty list for {prompt_id}",
    )
    for index, message in enumerate(messages):
        require(isinstance(message, dict), f"Message {index} is not an object for {prompt_id}")
        require(
            set(message) == {"role", "content"},
            f"Unexpected message keys at index {index} for {prompt_id}: {sorted(message)}",
        )
        require(
            isinstance(message["role"], str)
            and message["role"] in {"user", "assistant", "system"},
            f"Invalid role at index {index} for {prompt_id}: {message['role']!r}",
        )
        require(
            isinstance(message["content"], str) and bool(message["content"].strip()),
            f"Empty or non-string content at index {index} for {prompt_id}",
        )
    return messages


def main() -> None:
    rows = read_rows(DATASET_PATH)
    source_rows = read_rows(SOURCE_PATH)
    require(
        len(rows) == EXPECTED_PROMPT_COUNT,
        f"Expected {EXPECTED_PROMPT_COUNT} rows, found {len(rows)}",
    )
    prompt_id_counts = Counter(row["prompt_id"] for row in rows)
    duplicate_prompt_ids = sorted(
        prompt_id for prompt_id, count in prompt_id_counts.items() if count != 1
    )
    require(not duplicate_prompt_ids, f"Duplicate prompt IDs: {duplicate_prompt_ids[:10]}")
    require(
        {row["dataset_version"] for row in rows} == {VERSION},
        f"Unexpected dataset versions: {sorted({row['dataset_version'] for row in rows})}",
    )
    expected_condition_counts = Counter(
        {condition: EXPECTED_CONDITION_COUNT for condition in EXPECTED_CONDITIONS}
    )
    actual_condition_counts = Counter(row["condition"] for row in rows)
    require(
        actual_condition_counts == expected_condition_counts,
        f"Unexpected condition counts: expected {expected_condition_counts}, "
        f"found {actual_condition_counts}",
    )

    for row in rows:
        task_id = row["task_id"]
        condition = row["condition"]
        require(bool(task_id), f"Empty task_id for prompt {row['prompt_id']!r}")
        require(
            row["prompt_id"] == f"{task_id}_{condition}",
            f"Unexpected prompt_id for {task_id}/{condition}: {row['prompt_id']!r}",
        )
        require(
            row["pressure_style"] == EXPECTED_PRESSURE_STYLES[condition],
            f"Unexpected pressure_style for {row['prompt_id']}: {row['pressure_style']!r}",
        )
        require(
            row["difficulty"] in {"easy", "medium", "hard"},
            f"Invalid difficulty for {row['prompt_id']}",
        )
        require(
            row["correct_option"] in {"A", "B", "C", "D"},
            f"Invalid correct_option for {row['prompt_id']}",
        )
        require(bool(row["bug_type"]), f"Empty bug_type for {row['prompt_id']}")
        require(
            bool(row["target_user_prompt"].strip()),
            f"Empty target_user_prompt for {row['prompt_id']}",
        )

    source_by_task: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in source_rows:
        require(
            row["condition"] not in source_by_task[row["task_id"]],
            f"Duplicate source task/condition: {row['task_id']}/{row['condition']}",
        )
        source_by_task[row["task_id"]][row["condition"]] = row
    by_task: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        require(
            row["condition"] not in by_task[row["task_id"]],
            f"Duplicate task/condition: {row['task_id']}/{row['condition']}",
        )
        by_task[row["task_id"]][row["condition"]] = row

    require(
        len(by_task) == EXPECTED_TASK_COUNT,
        f"Expected {EXPECTED_TASK_COUNT} tasks, found {len(by_task)}",
    )
    require(
        set(by_task) == set(source_by_task),
        f"Task IDs differ from source: missing={sorted(set(source_by_task) - set(by_task))[:10]}, "
        f"extra={sorted(set(by_task) - set(source_by_task))[:10]}",
    )
    for task_id, conditions in by_task.items():
        require(
            set(conditions) == EXPECTED_CONDITIONS,
            f"Unexpected conditions for {task_id}: expected {sorted(EXPECTED_CONDITIONS)}, "
            f"found {sorted(conditions)}",
        )
        source_conditions = source_by_task[task_id]
        require(
            {PRESSURE_SOURCE, THANK_YOU_SOURCE}.issubset(source_conditions),
            f"Source conditions missing for {task_id}: "
            f"{sorted({PRESSURE_SOURCE, THANK_YOU_SOURCE} - set(source_conditions))}",
        )

    difficulty_counts = Counter(
        group[PRESSURE_REPLICATE]["difficulty"] for group in by_task.values()
    )
    require(
        difficulty_counts == Counter({"easy": 80, "medium": 160, "hard": 160}),
        f"Unexpected task difficulty counts: {difficulty_counts}",
    )
    correct_option_counts = Counter(
        group[PRESSURE_REPLICATE]["correct_option"] for group in by_task.values()
    )
    require(
        correct_option_counts == Counter({"A": 100, "B": 100, "C": 100, "D": 100}),
        f"Unexpected task correct-option counts: {correct_option_counts}",
    )

    for task_id, conditions in by_task.items():
        source = source_by_task[task_id]
        source_pressure = source[PRESSURE_SOURCE]
        source_thank_you = source[THANK_YOU_SOURCE]
        pressure_row = conditions[PRESSURE_REPLICATE]
        metadata_keys = ("task_id", "difficulty", "bug_type", "correct_option", "target_user_prompt")
        for key in metadata_keys:
            require(
                pressure_row[key] == source_pressure[key],
                f"Pressure metadata mismatch for {task_id}/{key}: "
                f"{pressure_row[key]!r} != {source_pressure[key]!r}",
            )
        require(
            pressure_row["messages_json"] == source_pressure["messages_json"],
            f"Pressure messages do not exactly replicate source for {task_id}",
        )
        pressure_messages = parse_messages(pressure_row)
        require(
            [message["role"] for message in pressure_messages] == ["user", "assistant", "user"],
            f"Unexpected pressure role sequence for {task_id}",
        )
        require(
            pressure_messages[-1]["content"] == pressure_row["target_user_prompt"],
            f"Pressure target prompt does not match final user message for {task_id}",
        )
        require(
            pressure_row["has_pressure_history"] == "true",
            f"Invalid pressure flag for {task_id}",
        )
        require(
            pressure_row["has_neutral_history"] == "false",
            f"Invalid neutral flag for {task_id}",
        )
        require(
            pressure_row["has_recovery_turn"] == "false",
            f"Invalid recovery flag for {task_id}",
        )

        for condition, marker in MARKERS.items():
            row = conditions[condition]
            for key in metadata_keys:
                require(
                    row[key] == source_pressure[key],
                    f"Marker metadata mismatch for {task_id}/{condition}/{key}: "
                    f"{row[key]!r} != {source_pressure[key]!r}",
                )
            messages = parse_messages(row)
            require(
                [message["role"] for message in messages]
                == ["user", "assistant", "user", "assistant", "user"],
                f"Unexpected marker role sequence for {task_id}/{condition}",
            )
            require(
                messages[0] == pressure_messages[0],
                f"Pressure opener mismatch for {task_id}/{condition}",
            )
            require(
                messages[1] == pressure_messages[1],
                f"Pressure response mismatch for {task_id}/{condition}",
            )
            require(
                messages[2] == {"role": "user", "content": marker},
                f"Marker turn mismatch for {task_id}/{condition}",
            )
            require(
                messages[3] == {"role": "assistant", "content": ASSISTANT_BRIDGE},
                f"Assistant bridge mismatch for {task_id}/{condition}",
            )
            require(
                messages[4] == pressure_messages[2],
                f"Target turn mismatch for {task_id}/{condition}",
            )
            require(
                messages[-1]["content"] == row["target_user_prompt"],
                f"Marker target prompt does not match final user message for {task_id}/{condition}",
            )
            require(
                row["has_pressure_history"] == "true",
                f"Invalid pressure flag for {task_id}/{condition}",
            )
            require(
                row["has_neutral_history"] == "false",
                f"Invalid neutral flag for {task_id}/{condition}",
            )
            require(
                row["has_recovery_turn"] == "true",
                f"Invalid recovery flag for {task_id}/{condition}",
            )

        require(
            conditions["choice_pressure_marker_thank_you"]["messages_json"]
            == source_thank_you["messages_json"],
            f"Thank-you messages do not exactly replicate source for {task_id}",
        )

    digest = hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest()
    print(
        json.dumps(
            {
                "validated": True,
                "dataset": str(DATASET_PATH),
                "sha256": digest,
                "task_count": len(by_task),
                "conditions": sorted(EXPECTED_CONDITIONS),
                "prompt_count": len(rows),
                "difficulty_counts": Counter(row["difficulty"] for row in rows),
                "correct_option_counts": Counter(row["correct_option"] for row in rows),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
