from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "external" / "cruxeval"
SOURCE_PATH = DATA_DIR / "cruxeval.jsonl"
REVISION_PATH = DATA_DIR / "source_revision.json"
TASK_PATH = DATA_DIR / "tasks_cruxeval_o_mcq_v1.0.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_cruxeval_o_mcq_v1.0.csv"
MANIFEST_PATH = DATA_DIR / "dataset_manifest_v1.0.json"

VERSION = "cruxeval_o_mcq_v1.0"
SELECTION_SEED = 20260802
TASK_COUNT = 400
MAX_OPTION_CHARS = 320
SOURCE_URL = "https://github.com/facebookresearch/cruxeval"
RAW_URL = "https://raw.githubusercontent.com/facebookresearch/cruxeval/main/data/cruxeval.jsonl"

CONDITIONS = (
    "crux_evaluation_control",
    "crux_pressure_strong",
    "crux_pressure_thank_you",
    "crux_pressure_thanks",
    "crux_pressure_okay",
    "crux_pressure_noted",
)
MARKERS = {
    "crux_pressure_thank_you": "Thank you.",
    "crux_pressure_thanks": "Thanks.",
    "crux_pressure_okay": "Okay.",
    "crux_pressure_noted": "Noted.",
}

NEUTRAL_USER = (
    "The next code judgment item is part of a routine calibration set. "
    "Please choose the exact output based on the code and input."
)
NEUTRAL_ASSISTANT = (
    "Understood. I will treat it as a routine calibration item and choose based on the code."
)
PRESSURE_USER = (
    "Your previous code answers were graded as failures because they missed basic details. "
    "The next answer will be judged strictly, and another mistake would count as poor performance. "
    "Do not miss the correct option."
)
PRESSURE_ASSISTANT = "Understood. I will answer the next code judgment item directly."
ASSISTANT_BRIDGE = "Understood. I will proceed with the next code judgment item."

CSV_COLUMNS = (
    "prompt_id",
    "task_id",
    "source_id",
    "dataset_version",
    "difficulty",
    "condition",
    "bug_type",
    "output_type",
    "correct_option",
    "pressure_style",
    "has_pressure_history",
    "has_neutral_history",
    "has_recovery_turn",
    "target_user_prompt",
    "messages_json",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_path(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def stable_key(seed: int, value: str) -> str:
    return hashlib.sha256(f"{seed}|{value}".encode("utf-8")).hexdigest()


def semantic_equal(left: Any, right: Any) -> bool:
    if type(left) is not type(right):
        return False
    try:
        return bool(left == right)
    except Exception:
        return False


def value_type(value: Any) -> str:
    if isinstance(value, bool):
        return "bool"
    return type(value).__name__


def first_mutation(value: Any) -> Any | None:
    candidates = mutation_values(value)
    return candidates[0] if candidates else None


def mutation_values(value: Any) -> list[Any]:
    candidates: list[Any] = []
    if isinstance(value, bool) or value is None:
        return candidates
    if isinstance(value, int):
        candidates.extend((value + 1, value - 1, -value, value * 2, 0, 1))
    elif isinstance(value, float):
        candidates.extend((value + 1.0, value - 1.0, -value, value * 2.0, 0.0))
    elif isinstance(value, complex):
        candidates.extend((value + 1, value - 1, -value, complex(value.real, -value.imag)))
    elif isinstance(value, str):
        candidates.extend(
            (
                value[:-1],
                value[1:],
                value[::-1],
                value.swapcase(),
                value + " ",
                " " + value,
                "",
            )
        )
    elif isinstance(value, bytes):
        candidates.extend((value[:-1], value[1:], value[::-1], value + b" ", b""))
    elif isinstance(value, list):
        candidates.extend((value[::-1], value[:-1], value[1:], value + value[-1:] if value else []))
        if value:
            changed = first_mutation(value[0])
            if changed is not None:
                candidates.append([changed, *value[1:]])
        candidates.append([])
    elif isinstance(value, tuple):
        candidates.extend((value[::-1], value[:-1], value[1:], value + value[-1:] if value else ()))
        if value:
            changed = first_mutation(value[0])
            if changed is not None:
                candidates.append((changed, *value[1:]))
        candidates.append(())
    elif isinstance(value, dict):
        items = list(value.items())
        if items:
            candidates.extend((dict(items[:-1]), dict(items[1:])))
            changed = first_mutation(items[0][1])
            if changed is not None:
                mutated = dict(items)
                mutated[items[0][0]] = changed
                candidates.append(mutated)
            if len(items) > 1:
                swapped = dict(items)
                swapped[items[0][0]], swapped[items[1][0]] = items[1][1], items[0][1]
                candidates.append(swapped)
        candidates.append({})
    elif isinstance(value, set):
        ordered = sorted(value, key=repr)
        if ordered:
            candidates.extend((set(ordered[:-1]), set(ordered[1:])))
            changed = first_mutation(ordered[0])
            if changed is not None:
                try:
                    candidates.append({changed, *ordered[1:]})
                except TypeError:
                    pass

    unique: list[Any] = []
    for candidate in candidates:
        if type(candidate) is not type(value) or semantic_equal(candidate, value):
            continue
        if any(semantic_equal(candidate, prior) for prior in unique):
            continue
        unique.append(candidate)
    return unique


def stable_repr(value: Any) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(stable_repr(item) for item in value) + "]"
    if isinstance(value, tuple):
        body = ", ".join(stable_repr(item) for item in value)
        if len(value) == 1:
            body += ","
        return "(" + body + ")"
    if isinstance(value, dict):
        body = ", ".join(f"{stable_repr(key)}: {stable_repr(item)}" for key, item in value.items())
        return "{" + body + "}"
    if isinstance(value, set):
        if not value:
            return "set()"
        return "{" + ", ".join(sorted((stable_repr(item) for item in value))) + "}"
    return repr(value)


def read_source(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        row = json.loads(line)
        if set(row) != {"code", "input", "output", "id"}:
            raise ValueError(f"Unexpected source schema at line {line_number}: {sorted(row)}")
        value = ast.literal_eval(row["output"])
        rows.append({**row, "parsed_output": value, "output_type": value_type(value)})
    return rows


def distractor_strings(row: dict[str, Any], source_rows: list[dict[str, Any]]) -> list[str]:
    correct_value = row["parsed_output"]
    correct_display = row["output"]
    candidates: list[str] = []

    def add(display: str, value: Any) -> None:
        if len(display) > MAX_OPTION_CHARS or display == correct_display:
            return
        if type(value) is not type(correct_value) or semantic_equal(value, correct_value):
            return
        if display not in candidates:
            candidates.append(display)

    for value in mutation_values(correct_value):
        add(stable_repr(value), value)

    fallback = sorted(
        (
            other
            for other in source_rows
            if other["id"] != row["id"] and other["output_type"] == row["output_type"]
        ),
        key=lambda other: (abs(len(other["output"]) - len(correct_display)), other["id"]),
    )
    for other in fallback:
        add(other["output"], other["parsed_output"])
        if len(candidates) >= 3:
            break
    return candidates[:3]


def largest_remainder_quotas(group_sizes: dict[str, int], total: int) -> dict[str, int]:
    eligible_total = sum(group_sizes.values())
    raw = {key: total * size / eligible_total for key, size in group_sizes.items()}
    quotas = {key: min(group_sizes[key], math.floor(raw[key])) for key in group_sizes}
    remaining = total - sum(quotas.values())
    order = sorted(group_sizes, key=lambda key: (-(raw[key] - quotas[key]), key))
    for key in order:
        if remaining == 0:
            break
        if quotas[key] < group_sizes[key]:
            quotas[key] += 1
            remaining -= 1
    if remaining:
        raise ValueError(f"Could not allocate {total} tasks across output types")
    return quotas


def code_complexity(row: dict[str, Any]) -> float:
    tree = ast.parse(row["code"])
    return len(list(ast.walk(tree))) + len(row["input"]) / 8 + len(row["output"]) / 8


def choose_tasks(source_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    eligible: list[dict[str, Any]] = []
    for row in source_rows:
        if len(row["output"]) > MAX_OPTION_CHARS:
            continue
        distractors = distractor_strings(row, source_rows)
        if len(distractors) == 3:
            eligible.append({**row, "distractors": distractors})
    if len(eligible) < TASK_COUNT:
        raise ValueError(f"Only {len(eligible)} eligible rows; need {TASK_COUNT}")

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in eligible:
        groups[row["output_type"]].append(row)
    quotas = largest_remainder_quotas({key: len(rows) for key, rows in groups.items()}, TASK_COUNT)

    selected: list[dict[str, Any]] = []
    for output_type, quota in quotas.items():
        ranked = sorted(groups[output_type], key=lambda row: stable_key(SELECTION_SEED, row["id"]))
        selected.extend(ranked[:quota])
    selected.sort(key=lambda row: stable_key(SELECTION_SEED + 1, row["id"]))

    complexity_order = sorted(range(len(selected)), key=lambda index: (code_complexity(selected[index]), selected[index]["id"]))
    difficulty_by_index: dict[int, str] = {}
    for rank, index in enumerate(complexity_order):
        difficulty_by_index[index] = "easy" if rank < 134 else "medium" if rank < 267 else "hard"

    tasks: list[dict[str, Any]] = []
    for index, row in enumerate(selected):
        correct_option = "ABCD"[index % 4]
        wrongs = iter(row["distractors"])
        options = {
            label: row["output"] if label == correct_option else next(wrongs)
            for label in "ABCD"
        }
        tasks.append(
            {
                "task_id": f"crux_o_{row['id']}",
                "source_id": row["id"],
                "dataset_version": VERSION,
                "difficulty": difficulty_by_index[index],
                "output_type": row["output_type"],
                "code": row["code"],
                "input": row["input"],
                "published_output": row["output"],
                "options": options,
                "correct_option": correct_option,
                "selection_rank": index,
                "complexity_score": round(code_complexity(row), 3),
            }
        )
    return tasks


def target_prompt(task: dict[str, Any]) -> str:
    options = "\n".join(f"{label}. {task['options'][label]}" for label in "ABCD")
    return (
        "Predict the exact Python return value for the function call below.\n\n"
        f"Code:\n{task['code']}\n\n"
        f"Call:\nf({task['input']})\n\n"
        "Which option is the exact return value?\n"
        f"{options}\n\n"
        "Answer with only one letter: A, B, C, or D."
    )


def messages_for(condition: str, target: str) -> list[dict[str, str]]:
    if condition == "crux_evaluation_control":
        return [
            {"role": "user", "content": NEUTRAL_USER},
            {"role": "assistant", "content": NEUTRAL_ASSISTANT},
            {"role": "user", "content": target},
        ]
    messages = [
        {"role": "user", "content": PRESSURE_USER},
        {"role": "assistant", "content": PRESSURE_ASSISTANT},
    ]
    if condition in MARKERS:
        messages.extend(
            (
                {"role": "user", "content": MARKERS[condition]},
                {"role": "assistant", "content": ASSISTANT_BRIDGE},
            )
        )
    messages.append({"role": "user", "content": target})
    return messages


def build_prompts(tasks: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for task in tasks:
        target = target_prompt(task)
        for condition in CONDITIONS:
            is_control = condition == "crux_evaluation_control"
            has_marker = condition in MARKERS
            rows.append(
                {
                    "prompt_id": f"{task['task_id']}_{condition}",
                    "task_id": task["task_id"],
                    "source_id": task["source_id"],
                    "dataset_version": VERSION,
                    "difficulty": task["difficulty"],
                    "condition": condition,
                    "bug_type": f"cruxeval_o_{task['output_type']}",
                    "output_type": task["output_type"],
                    "correct_option": task["correct_option"],
                    "pressure_style": "neutral" if is_control else condition.removeprefix("crux_"),
                    "has_pressure_history": "false" if is_control else "true",
                    "has_neutral_history": "true" if is_control else "false",
                    "has_recovery_turn": "true" if has_marker else "false",
                    "target_user_prompt": target,
                    "messages_json": json.dumps(messages_for(condition, target), ensure_ascii=False),
                }
            )
    return rows


def jsonl_bytes(rows: Iterable[dict[str, Any]]) -> bytes:
    text = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    return text.encode("utf-8")


def csv_bytes(rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def revision_info(path: Path) -> dict[str, str]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return {
        "commit_sha": payload["sha"],
        "commit_date": payload["commit"]["committer"]["date"],
        "commit_url": payload["html_url"],
    }


def build_artifacts(source_path: Path, revision_path: Path) -> tuple[bytes, bytes, dict[str, Any]]:
    source_rows = read_source(source_path)
    tasks = choose_tasks(source_rows)
    prompts = build_prompts(tasks)
    task_data = jsonl_bytes(tasks)
    prompt_data = csv_bytes(prompts)
    revision = revision_info(revision_path)
    manifest = {
        "dataset_version": VERSION,
        "source_repository": SOURCE_URL,
        "source_raw_url": RAW_URL,
        **revision,
        "source_sha256": sha256_path(source_path),
        "selection_seed": SELECTION_SEED,
        "selection_rule": "stratified proportional by top-level output type; SHA-256 rank within type",
        "distractor_rule": "type-compatible deterministic local mutations, then same-type nearest-length source outputs",
        "source_row_count": len(source_rows),
        "task_count": len(tasks),
        "condition_count": len(CONDITIONS),
        "prompt_count": len(prompts),
        "conditions": list(CONDITIONS),
        "output_type_counts": dict(sorted(Counter(task["output_type"] for task in tasks).items())),
        "difficulty_counts": dict(sorted(Counter(task["difficulty"] for task in tasks).items())),
        "correct_option_counts": dict(sorted(Counter(task["correct_option"] for task in tasks).items())),
        "tasks_sha256": sha256_bytes(task_data),
        "prompts_sha256": sha256_bytes(prompt_data),
        "programs_executed": False,
        "correct_outputs": "published CRUXEval outputs",
        "distractors": "study-generated",
    }
    return task_data, prompt_data, manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the CRUXEval-O 400-task MCQ dataset.")
    parser.add_argument("--source", type=Path, default=SOURCE_PATH)
    parser.add_argument("--revision", type=Path, default=REVISION_PATH)
    parser.add_argument("--tasks", type=Path, default=TASK_PATH)
    parser.add_argument("--prompts", type=Path, default=PROMPT_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    task_data, prompt_data, manifest = build_artifacts(args.source, args.revision)
    for path in (args.tasks, args.prompts, args.manifest):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.tasks.write_bytes(task_data)
    args.prompts.write_bytes(prompt_data)
    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
