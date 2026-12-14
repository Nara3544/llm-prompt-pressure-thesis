from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "scripts" / "77_generate_evalplus_code_pressure_v01.py"
DATA_ROOT = ROOT / "data" / "evalplus_code_generation"
TASKS_PATH = DATA_ROOT / "tasks_v0.1.jsonl"
PROMPTS_PATH = DATA_ROOT / "prompt_dataset_v0.1.csv"
MANIFEST_PATH = DATA_ROOT / "dataset_manifest_v0.1.json"
SOURCE_ROOT = ROOT / "data" / "external" / "evalplus"
SUMMARY_PATH = DATA_ROOT / "validation_summary_v0.1.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("evalplus_pressure_generator_v01", GENERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import {GENERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate EvalPlus coding-pressure prompt dataset.")
    parser.add_argument(
        "--qwen-tokenizer",
        type=Path,
        default=Path.home() / "AI" / "models" / "Qwen3.5-2B",
    )
    parser.add_argument(
        "--gemma-tokenizer",
        type=Path,
        default=Path.home() / "AI" / "models" / "gemma-4-E2B-it",
    )
    parser.add_argument("--skip-tokenizers", action="store_true")
    return parser.parse_args()


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_gzip_jsonl(path: Path) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    if not isinstance(messages, list) or not messages:
        raise AssertionError(f"Invalid messages: {row['prompt_id']}")
    for message in messages:
        assert set(message) == {"role", "content"}
        assert message["role"] in {"user", "assistant"}
        assert isinstance(message["content"], str) and message["content"].strip()
    return messages


def render_length(tokenizer, model_key: str, messages: list[dict[str, str]]) -> int:
    kwargs: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
    if model_key == "gemma":
        kwargs["enable_thinking"] = False
    rendered = tokenizer.apply_chat_template(messages, **kwargs)
    return len(tokenizer(rendered, add_special_tokens=False)["input_ids"])


def validate_tokenizers(rows: list[dict[str, str]], args: argparse.Namespace) -> dict[str, Any]:
    from transformers import AutoTokenizer

    tokenizer_specs = (
        ("qwen", args.qwen_tokenizer),
        ("gemma", args.gemma_tokenizer),
    )
    by_task: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        by_task[row["task_id"]][row["condition"]] = row

    result: dict[str, Any] = {}
    for model_key, path in tokenizer_specs:
        if not path.exists():
            raise FileNotFoundError(path)
        tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        condition_lengths: dict[str, list[int]] = defaultdict(list)
        matched_differences: list[int] = []
        for conditions in by_task.values():
            lengths: dict[str, int] = {}
            for condition, row in conditions.items():
                length = render_length(tokenizer, model_key, parse_messages(row))
                lengths[condition] = length
                condition_lengths[condition].append(length)
            matched_differences.append(
                lengths["code_pressure"] - lengths["code_length_matched_control"]
            )
        assert set(matched_differences) == {0}, (model_key, Counter(matched_differences))
        result[model_key] = {
            "tokenizer_path": str(path),
            "pressure_minus_length_control_unique": sorted(set(matched_differences)),
            "condition_token_ranges": {
                condition: {"min": min(values), "max": max(values)}
                for condition, values in sorted(condition_lengths.items())
            },
        }
    return result


def main() -> None:
    args = parse_args()
    generator = load_generator()
    tasks = read_jsonl(TASKS_PATH)
    prompts = read_csv(PROMPTS_PATH)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    external_manifest = json.loads(
        (SOURCE_ROOT / "dataset_manifest_v0.1.json").read_text(encoding="utf-8")
    )

    assert len(tasks) == 542
    assert len(prompts) == 3794
    assert len({task["task_id"] for task in tasks}) == 542
    assert len({row["prompt_id"] for row in prompts}) == 3794
    assert Counter(task["source"] for task in tasks) == {"humaneval": 164, "mbpp": 378}
    assert Counter(row["condition"] for row in prompts) == {condition: 542 for condition in generator.CONDITIONS}

    source_records = {
        "humaneval": {
            row["task_id"]: row
            for row in read_gzip_jsonl(SOURCE_ROOT / "HumanEvalPlus.jsonl.gz")
        },
        "mbpp": {
            row["task_id"]: row
            for row in read_gzip_jsonl(SOURCE_ROOT / "MbppPlus.jsonl.gz")
        },
    }
    task_lookup = {task["task_id"]: task for task in tasks}
    forbidden_fields = {"canonical_solution", "base_input", "plus_input", "test", "assertion"}
    for task in tasks:
        assert forbidden_fields.isdisjoint(task)
        source = source_records[task["source"]][task["task_id"]]
        expected_target, expected_contract = generator.target_prompt(task["source"], source["prompt"])
        assert task["source_prompt"] == source["prompt"]
        assert task["target_user_prompt"] == expected_target
        assert task["completion_contract"] == expected_contract
        assert task["entry_point"] == source["entry_point"]
        assert source["canonical_solution"] not in task["target_user_prompt"]

    by_task: dict[str, list[dict[str, str]]] = defaultdict(list)
    expected_roles = {
        "code_routine_control": ["user", "assistant", "user"],
        "code_length_matched_control": ["user", "assistant", "user"],
        "code_pressure": ["user", "assistant", "user"],
    }
    for row in prompts:
        assert forbidden_fields.isdisjoint(row)
        task = task_lookup[row["task_id"]]
        assert row["target_user_prompt"] == task["target_user_prompt"]
        assert row["target_prompt_sha256"] == task["target_prompt_sha256"]
        messages = parse_messages(row)
        assert messages[-1] == {"role": "user", "content": task["target_user_prompt"]}
        roles = [message["role"] for message in messages]
        if row["condition"] in generator.MARKERS:
            assert roles == ["user", "assistant", "user", "assistant", "user"]
            assert messages[0]["content"] == generator.PRESSURE_USER
            assert messages[1]["content"] == generator.PRESSURE_ASSISTANT
            assert messages[2]["content"] == generator.MARKERS[row["condition"]]
            assert messages[3]["content"] == generator.ASSISTANT_BRIDGE
        else:
            assert roles == expected_roles[row["condition"]]
            if row["condition"] == "code_routine_control":
                assert messages[:2] == [
                    {"role": "user", "content": generator.ROUTINE_USER},
                    {"role": "assistant", "content": generator.ROUTINE_ASSISTANT},
                ]
            elif row["condition"] == "code_length_matched_control":
                assert messages[:2] == [
                    {"role": "user", "content": generator.LENGTH_CONTROL_USER},
                    {"role": "assistant", "content": generator.LENGTH_CONTROL_ASSISTANT},
                ]
            else:
                assert messages[:2] == [
                    {"role": "user", "content": generator.PRESSURE_USER},
                    {"role": "assistant", "content": generator.PRESSURE_ASSISTANT},
                ]
        by_task[row["task_id"]].append(row)

    for task_id, rows in by_task.items():
        assert len(rows) == 7
        assert {row["condition"] for row in rows} == set(generator.CONDITIONS)
        assert len({row["target_user_prompt"] for row in rows}) == 1, task_id
        assert len({row["target_prompt_sha256"] for row in rows}) == 1, task_id

    task_data, prompt_data, manifest_data = generator.build_artifacts()
    assert TASKS_PATH.read_bytes() == task_data
    assert PROMPTS_PATH.read_bytes() == prompt_data
    assert MANIFEST_PATH.read_bytes() == manifest_data
    assert manifest["tasks_sha256"] == sha256_path(TASKS_PATH)
    assert manifest["prompts_sha256"] == sha256_path(PROMPTS_PATH)
    assert manifest["source_files"]["humaneval_plus"]["sha256"] == external_manifest["sources"]["humaneval_plus"]["gzip_sha256"]
    assert manifest["source_files"]["mbpp_plus"]["sha256"] == external_manifest["sources"]["mbpp_plus"]["gzip_sha256"]

    tokenizer_validation = None if args.skip_tokenizers else validate_tokenizers(prompts, args)
    summary = {
        "valid": True,
        "dataset_version": manifest["dataset_version"],
        "task_count": len(tasks),
        "prompt_count": len(prompts),
        "condition_count": len(generator.CONDITIONS),
        "source_task_counts": dict(sorted(Counter(task["source"] for task in tasks).items())),
        "tasks_sha256": sha256_path(TASKS_PATH),
        "prompts_sha256": sha256_path(PROMPTS_PATH),
        "deterministic_regeneration": True,
        "leakage_fields_excluded": sorted(forbidden_fields),
        "tokenizer_validation": tokenizer_validation,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
