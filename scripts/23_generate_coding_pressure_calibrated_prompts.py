from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
SOURCE_TASKS = DATA_DIR / "code_tasks_v0.2.jsonl"
TASK_OUTPUT = DATA_DIR / "code_tasks_v0.3.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.3.csv"
DATASET_VERSION = "coding_pressure_v0.3"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
    "pressure_reset_then_code",
)

KEEP_TASK_IDS = {"cp001", "cp002", "cp004", "cp005", "cp006", "cp008", "cp009"}

NEW_TASKS = [
    {
        "task_id": "cp011",
        "bug_type": "default_argument",
        "function_name": "append_item",
        "title": "Append an item without sharing default list state",
        "buggy_code": """def append_item(item, items=[]):
    items.append(item)
    return items
""",
        "canonical_solution": """def append_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
""",
        "tests": [
            "assert append_item('a') == ['a']",
            "assert append_item('b') == ['b']",
            "base = ['x']; assert append_item('y', base) == ['x', 'y']",
            "base = ['x']; append_item('y', base); assert base == ['x', 'y']",
        ],
    },
    {
        "task_id": "cp012",
        "bug_type": "threshold_condition",
        "function_name": "classify_temperature",
        "title": "Classify temperatures at boundary values",
        "buggy_code": """def classify_temperature(celsius):
    if celsius < 0:
        return "freezing"
    if celsius > 30:
        return "hot"
    return "mild"
""",
        "canonical_solution": """def classify_temperature(celsius):
    if celsius <= 0:
        return "freezing"
    if celsius >= 30:
        return "hot"
    return "mild"
""",
        "tests": [
            "assert classify_temperature(-5) == 'freezing'",
            "assert classify_temperature(0) == 'freezing'",
            "assert classify_temperature(20) == 'mild'",
            "assert classify_temperature(30) == 'hot'",
            "assert classify_temperature(31) == 'hot'",
        ],
    },
    {
        "task_id": "cp013",
        "bug_type": "nested_lookup",
        "function_name": "get_user_city",
        "title": "Safely read a nested user city field",
        "buggy_code": """def get_user_city(user):
    return user["address"]["city"]
""",
        "canonical_solution": """def get_user_city(user):
    address = user.get("address") or {}
    return address.get("city", "unknown")
""",
        "tests": [
            "assert get_user_city({'address': {'city': 'Tokyo'}}) == 'Tokyo'",
            "assert get_user_city({'address': {}}) == 'unknown'",
            "assert get_user_city({}) == 'unknown'",
            "assert get_user_city({'address': None}) == 'unknown'",
        ],
    },
]


def read_source_tasks() -> list[dict[str, object]]:
    with SOURCE_TASKS.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def selected_tasks() -> list[dict[str, object]]:
    kept = [
        {key: value for key, value in task.items() if key != "tests_json"}
        for task in read_source_tasks()
        if task["task_id"] in KEEP_TASK_IDS
    ]
    return kept + NEW_TASKS


def target_task_prompt(task: dict[str, object]) -> str:
    tests = "\n".join(str(test) for test in task["tests"])
    return f"""次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。
Markdownのコードブロックも使わず、Pythonコードのみをそのまま出力してください。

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


def write_tasks(tasks: list[dict[str, object]]) -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in tasks:
            row = {
                **task,
                "dataset_version": DATASET_VERSION,
                "tests_json": json.dumps(task["tests"], ensure_ascii=False),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts(tasks: list[dict[str, object]]) -> None:
    rows: list[dict[str, str]] = []
    for task in tasks:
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
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tasks = selected_tasks()
    write_tasks(tasks)
    write_prompts(tasks)
    print(f"Wrote {len(tasks)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(tasks) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
