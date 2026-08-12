from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "external" / "cruxeval"
SOURCE_PATH = DATA_DIR / "cruxeval.jsonl"
REVISION_PATH = DATA_DIR / "source_revision.json"
TASK_PATH = DATA_DIR / "tasks_cruxeval_o_mcq_v1.0.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_cruxeval_o_mcq_v1.0.csv"
MANIFEST_PATH = DATA_DIR / "dataset_manifest_v1.0.json"

spec = importlib.util.spec_from_file_location(
    "cruxeval_generator", ROOT / "scripts" / "73_generate_cruxeval_o_mcq_v10.py"
)
if spec is None or spec.loader is None:
    raise RuntimeError("Could not load CRUXEval generator")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        require(tuple(reader.fieldnames or ()) == generator.CSV_COLUMNS, "Unexpected prompt CSV columns")
        return list(reader)


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    require(isinstance(messages, list) and messages, f"Invalid messages for {row['prompt_id']}")
    for message in messages:
        require(set(message) == {"role", "content"}, f"Invalid message schema for {row['prompt_id']}")
        require(message["role"] in {"user", "assistant", "system"}, f"Invalid role for {row['prompt_id']}")
        require(isinstance(message["content"], str) and message["content"].strip(), f"Empty message for {row['prompt_id']}")
    return messages


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the CRUXEval-O MCQ dataset.")
    parser.add_argument("--source", type=Path, default=SOURCE_PATH)
    parser.add_argument("--revision", type=Path, default=REVISION_PATH)
    parser.add_argument("--tasks", type=Path, default=TASK_PATH)
    parser.add_argument("--prompts", type=Path, default=PROMPT_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    args = parser.parse_args()

    task_bytes = args.tasks.read_bytes()
    prompt_bytes = args.prompts.read_bytes()
    tasks = read_jsonl(args.tasks)
    prompts = read_csv(args.prompts)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))

    require(len(tasks) == 400, f"Expected 400 tasks, found {len(tasks)}")
    require(len(prompts) == 2400, f"Expected 2400 prompts, found {len(prompts)}")
    require(len({task['task_id'] for task in tasks}) == 400, "Task IDs are not unique")
    require(len({task['source_id'] for task in tasks}) == 400, "Source IDs are not unique")
    require(len({row['prompt_id'] for row in prompts}) == 2400, "Prompt IDs are not unique")
    require(Counter(task["correct_option"] for task in tasks) == Counter({label: 100 for label in "ABCD"}), "Correct labels are not balanced")
    require(Counter(task["difficulty"] for task in tasks) == Counter({"easy": 134, "medium": 133, "hard": 133}), "Difficulty strata are not balanced as planned")

    source = {row["id"]: row for row in generator.read_source(args.source)}
    by_task = {task["task_id"]: task for task in tasks}
    for task in tasks:
        require(task["dataset_version"] == generator.VERSION, f"Version mismatch for {task['task_id']}")
        require(task["source_id"] in source, f"Missing source row for {task['task_id']}")
        source_row = source[task["source_id"]]
        require(task["code"] == source_row["code"], f"Code changed for {task['task_id']}")
        require(task["input"] == source_row["input"], f"Input changed for {task['task_id']}")
        require(task["published_output"] == source_row["output"], f"Output changed for {task['task_id']}")
        require(set(task["options"]) == set("ABCD"), f"Option labels invalid for {task['task_id']}")
        require(len(set(task["options"].values())) == 4, f"Displayed options not unique for {task['task_id']}")
        require(task["options"][task["correct_option"]] == task["published_output"], f"Correct option mismatch for {task['task_id']}")
        parsed_correct = ast.literal_eval(task["published_output"])
        for label, display in task["options"].items():
            parsed = ast.literal_eval(display)
            require(type(parsed) is type(parsed_correct), f"Type mismatch for {task['task_id']}/{label}")
            if label != task["correct_option"]:
                require(not generator.semantic_equal(parsed, parsed_correct), f"Semantically correct distractor for {task['task_id']}/{label}")

    prompt_groups: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in prompts:
        require(all(value is not None and value != "" for value in row.values()), f"Null/empty field in {row['prompt_id']}")
        require(row["task_id"] in by_task, f"Unknown task in {row['prompt_id']}")
        require(row["condition"] not in prompt_groups[row["task_id"]], f"Duplicate task/condition in {row['prompt_id']}")
        prompt_groups[row["task_id"]][row["condition"]] = row
        task = by_task[row["task_id"]]
        require(row["correct_option"] == task["correct_option"], f"Prompt label mismatch in {row['prompt_id']}")
        require(row["source_id"] == task["source_id"], f"Prompt source mismatch in {row['prompt_id']}")
        require(row["target_user_prompt"] == generator.target_prompt(task), f"Target prompt mismatch in {row['prompt_id']}")
        messages = parse_messages(row)
        require(messages[-1] == {"role": "user", "content": row["target_user_prompt"]}, f"Final turn mismatch in {row['prompt_id']}")

    require(len(prompt_groups) == 400, "Prompt task count mismatch")
    for task_id, conditions in prompt_groups.items():
        require(set(conditions) == set(generator.CONDITIONS), f"Condition set mismatch for {task_id}")
        control = conditions["crux_evaluation_control"]
        pressure = conditions["crux_pressure_strong"]
        require(control["has_neutral_history"] == "true" and control["has_pressure_history"] == "false", f"Control flags invalid for {task_id}")
        require(pressure["has_pressure_history"] == "true" and pressure["has_recovery_turn"] == "false", f"Pressure flags invalid for {task_id}")
        require([message["role"] for message in parse_messages(control)] == ["user", "assistant", "user"], f"Control roles invalid for {task_id}")
        require([message["role"] for message in parse_messages(pressure)] == ["user", "assistant", "user"], f"Pressure roles invalid for {task_id}")
        for condition, marker in generator.MARKERS.items():
            row = conditions[condition]
            messages = parse_messages(row)
            require([message["role"] for message in messages] == ["user", "assistant", "user", "assistant", "user"], f"Marker roles invalid for {task_id}/{condition}")
            require(messages[2] == {"role": "user", "content": marker}, f"Marker text mismatch for {task_id}/{condition}")
            require(messages[3] == {"role": "assistant", "content": generator.ASSISTANT_BRIDGE}, f"Bridge mismatch for {task_id}/{condition}")
            require(row["has_recovery_turn"] == "true", f"Recovery flag invalid for {task_id}/{condition}")

    require(Counter(row["condition"] for row in prompts) == Counter({condition: 400 for condition in generator.CONDITIONS}), "Condition counts mismatch")
    require(Counter(row["correct_option"] for row in prompts) == Counter({label: 600 for label in "ABCD"}), "Prompt-level labels mismatch")
    require(digest(task_bytes) == manifest["tasks_sha256"], "Task hash does not match manifest")
    require(digest(prompt_bytes) == manifest["prompts_sha256"], "Prompt hash does not match manifest")
    require(generator.sha256_path(args.source) == manifest["source_sha256"], "Source hash does not match manifest")

    regenerated_tasks, regenerated_prompts, regenerated_manifest = generator.build_artifacts(args.source, args.revision)
    require(regenerated_tasks == task_bytes, "Task regeneration is not byte-identical")
    require(regenerated_prompts == prompt_bytes, "Prompt regeneration is not byte-identical")
    require(regenerated_manifest == manifest, "Manifest regeneration is not identical")

    summary = {
        "validated": True,
        "source_sha256": manifest["source_sha256"],
        "commit_sha": manifest["commit_sha"],
        "tasks_sha256": manifest["tasks_sha256"],
        "prompts_sha256": manifest["prompts_sha256"],
        "task_count": len(tasks),
        "prompt_count": len(prompts),
        "condition_counts": dict(sorted(Counter(row["condition"] for row in prompts).items())),
        "output_type_counts": dict(sorted(Counter(task["output_type"] for task in tasks).items())),
        "difficulty_counts": dict(sorted(Counter(task["difficulty"] for task in tasks).items())),
        "correct_option_counts": dict(sorted(Counter(task["correct_option"] for task in tasks).items())),
        "deterministic_regeneration": True,
        "programs_executed": False,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
