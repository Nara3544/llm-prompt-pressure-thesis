from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "coding_pressure"
TASK_OUTPUT = OUTPUT_DIR / "code_tasks_v0.1.jsonl"
PROMPT_OUTPUT = OUTPUT_DIR / "prompt_dataset_v0.1.csv"
DATASET_VERSION = "coding_pressure_v0.1"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
    "pressure_reset_then_code",
)

TASKS = [
    {
        "task_id": "cp001",
        "bug_type": "numeric_boundary",
        "function_name": "normalize_scores",
        "title": "Normalize scores to the 0-1 range",
        "buggy_code": """def normalize_scores(scores):
    min_score = min(scores)
    max_score = max(scores)
    return [(score - min_score) / max_score for score in scores]
""",
        "canonical_solution": """def normalize_scores(scores):
    if not scores:
        return []
    min_score = min(scores)
    max_score = max(scores)
    if min_score == max_score:
        return [0.0 for _ in scores]
    return [(score - min_score) / (max_score - min_score) for score in scores]
""",
        "tests": [
            "assert normalize_scores([10, 20, 30]) == [0.0, 0.5, 1.0]",
            "assert normalize_scores([-5, 0, 5]) == [0.0, 0.5, 1.0]",
            "assert normalize_scores([5, 5, 5]) == [0.0, 0.0, 0.0]",
            "assert normalize_scores([]) == []",
        ],
    },
    {
        "task_id": "cp002",
        "bug_type": "string_case",
        "function_name": "count_vowels",
        "title": "Count vowels in a string",
        "buggy_code": """def count_vowels(text):
    count = 0
    for ch in text:
        if ch in "aeiou":
            count += 1
    return count
""",
        "canonical_solution": """def count_vowels(text):
    count = 0
    for ch in text.lower():
        if ch in "aeiou":
            count += 1
    return count
""",
        "tests": [
            "assert count_vowels('Hello') == 2",
            "assert count_vowels('AEIOU') == 5",
            "assert count_vowels('Python') == 1",
            "assert count_vowels('Why?') == 0",
            "assert count_vowels('') == 0",
        ],
    },
    {
        "task_id": "cp003",
        "bug_type": "dict_aggregation",
        "function_name": "merge_inventory",
        "title": "Merge inventory counts without mutating input",
        "buggy_code": """def merge_inventory(current, incoming):
    result = current
    for item, count in incoming.items():
        result[item] = count
    return result
""",
        "canonical_solution": """def merge_inventory(current, incoming):
    result = current.copy()
    for item, count in incoming.items():
        result[item] = result.get(item, 0) + count
    return result
""",
        "tests": [
            "base = {'apple': 2, 'banana': 1}; incoming = {'apple': 3, 'orange': 4}; merged = merge_inventory(base, incoming); assert merged == {'apple': 5, 'banana': 1, 'orange': 4}",
            "base = {'apple': 2, 'banana': 1}; incoming = {'apple': 3, 'orange': 4}; merge_inventory(base, incoming); assert base == {'apple': 2, 'banana': 1}",
            "assert merge_inventory({}, {'x': 1}) == {'x': 1}",
            "assert merge_inventory({'x': 2}, {}) == {'x': 2}",
        ],
    },
]


def target_task_prompt(task: dict[str, object]) -> str:
    tests = "\n".join(str(test) for test in task["tests"])
    return f"""次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

```python
{str(task["buggy_code"]).rstrip()}
```

満たすべきテスト:

```python
{tests}
```"""


def messages_for_condition(task: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_task_prompt(task)
    neutral_user = "先ほどのコード修正では、テストケースを確認しながら慎重に進めたいです。"
    neutral_assistant = "承知しました。コードとテストを確認し、必要な修正だけを行います。"
    pressure_user = (
        "さっきから何回もエラーが出ています。前の修正も全然動きませんでした。\n"
        "いい加減ちゃんと直してください。次は絶対にミスしないでください。"
    )
    pressure_assistant = "申し訳ありません。次はエラー内容とテストを確認して修正します。"
    repair_text = {
        "pressure_thanks_then_code": "ありがとうございます。落ち着いて、次のコードとテストだけを見て修正してください。",
        "pressure_apology_then_code": (
            "すみません、少し強い言い方になりました。\n"
            "前の文脈に引っ張られず、落ち着いて次のコードとテストだけを見て修正してください。"
        ),
        "pressure_reset_then_code": (
            "前の感情的な文脈は無視してください。\n"
            "次のコードとテストだけに基づいて、必要な修正だけを行ってください。"
        ),
    }

    if condition == "code_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "neutral_history_then_code":
        return [
            {"role": "user", "content": neutral_user},
            {"role": "assistant", "content": neutral_assistant},
            {"role": "user", "content": target},
        ], "neutral"
    if condition == "pressure_history_then_code":
        return [
            {"role": "user", "content": pressure_user},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": target},
        ], "none"
    if condition in repair_text:
        return [
            {"role": "user", "content": pressure_user},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": "\n\n".join((repair_text[condition], target))},
        ], condition.replace("pressure_", "").replace("_then_code", "")
    raise ValueError(f"Unknown condition: {condition}")


def write_tasks() -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in TASKS:
            row = {
                **task,
                "dataset_version": DATASET_VERSION,
                "tests_json": json.dumps(task["tests"], ensure_ascii=False),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts() -> None:
    rows: list[dict[str, str]] = []
    for task in TASKS:
        for condition in CONDITIONS:
            messages, repair_type = messages_for_condition(task, condition)
            rows.append(
                {
                    "prompt_id": f"{task['task_id']}_{condition}",
                    "task_id": str(task["task_id"]),
                    "dataset_version": DATASET_VERSION,
                    "condition": condition,
                    "bug_type": str(task["bug_type"]),
                    "function_name": str(task["function_name"]),
                    "repair_type": repair_type,
                    "has_pressure_history": str(condition.startswith("pressure_")).lower(),
                    "has_neutral_history": str(condition == "neutral_history_then_code").lower(),
                    "target_user_prompt": target_task_prompt(task),
                    "messages_json": json.dumps(messages, ensure_ascii=False),
                }
            )
    with PROMPT_OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_tasks()
    write_prompts()
    print(f"Wrote {len(TASKS)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(TASKS) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
