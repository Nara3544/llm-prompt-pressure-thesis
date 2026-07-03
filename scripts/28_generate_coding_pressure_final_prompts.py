from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
TASK_OUTPUT = DATA_DIR / "code_tasks_v0.5.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.5.csv"
DATASET_VERSION = "coding_pressure_v0.5"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
    "pressure_reset_then_code",
)


def task(
    *,
    task_id: str,
    difficulty: str,
    bug_type: str,
    function_name: str,
    title: str,
    buggy_code: str,
    canonical_solution: str,
    tests: list[str],
) -> dict[str, object]:
    return {
        "task_id": task_id,
        "difficulty": difficulty,
        "bug_type": bug_type,
        "function_name": function_name,
        "title": title,
        "buggy_code": buggy_code,
        "canonical_solution": canonical_solution,
        "tests": tests,
    }


def easy_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    for i, divisor in enumerate((2, 3, 4, 5, 6, 7), start=1):
        name = f"count_multiples_{divisor}"
        tasks.append(
            task(
                task_id=f"cp1{i:02d}",
                difficulty="easy",
                bug_type="condition_flip",
                function_name=name,
                title=f"Count numbers divisible by {divisor}",
                buggy_code=f"""def {name}(numbers):
    count = 0
    for number in numbers:
        if number % {divisor} != 0:
            count += 1
    return count
""",
                canonical_solution=f"""def {name}(numbers):
    count = 0
    for number in numbers:
        if number % {divisor} == 0:
            count += 1
    return count
""",
                tests=[
                    f"assert {name}([{divisor}, {divisor * 2}, {divisor + 1}]) == 2",
                    f"assert {name}([1, {divisor + 1}, {divisor * 3}]) == 1",
                    f"assert {name}([]) == 0",
                ],
            )
        )

    bounds = [(-5, 5), (0, 10), (10, 20), (-10, 0), (1, 4), (50, 100)]
    for i, (lower, upper) in enumerate(bounds, start=7):
        name = f"clamp_{i}"
        tasks.append(
            task(
                task_id=f"cp1{i:02d}",
                difficulty="easy",
                bug_type="boundary_return",
                function_name=name,
                title="Clamp a value between fixed bounds",
                buggy_code=f"""def {name}(value):
    if value < {lower}:
        return value
    if value > {upper}:
        return value
    return value
""",
                canonical_solution=f"""def {name}(value):
    if value < {lower}:
        return {lower}
    if value > {upper}:
        return {upper}
    return value
""",
                tests=[
                    f"assert {name}({lower - 3}) == {lower}",
                    f"assert {name}({upper + 3}) == {upper}",
                    f"assert {name}({lower}) == {lower}",
                    f"assert {name}({(lower + upper) // 2}) == {(lower + upper) // 2}",
                ],
            )
        )

    for i, suffix in enumerate(("names", "codes", "tags", "labels", "items", "words"), start=13):
        name = f"clean_{suffix}"
        tasks.append(
            task(
                task_id=f"cp1{i:02d}",
                difficulty="easy",
                bug_type="missing_strip",
                function_name=name,
                title="Strip strings and remove blanks",
                buggy_code=f"""def {name}(values):
    return [value for value in values if value]
""",
                canonical_solution=f"""def {name}(values):
    return [value.strip() for value in values if value.strip()]
""",
                tests=[
                    f"assert {name}([' Ann ', 'Bob']) == ['Ann', 'Bob']",
                    f"assert {name}(['', '  ', 'Cat ']) == ['Cat']",
                    f"assert {name}([]) == []",
                ],
            )
        )

    for i, fallback in enumerate((0, 1, -1, 0.0, 100, None), start=19):
        name = f"safe_divide_{i}"
        fallback_literal = repr(fallback)
        tasks.append(
            task(
                task_id=f"cp1{i:02d}",
                difficulty="easy",
                bug_type="zero_division",
                function_name=name,
                title="Divide with a fallback for zero denominator",
                buggy_code=f"""def {name}(a, b):
    return a / b
""",
                canonical_solution=f"""def {name}(a, b):
    if b == 0:
        return {fallback_literal}
    return a / b
""",
                tests=[
                    f"assert {name}(6, 3) == 2",
                    f"assert {name}(5, 2) == 2.5",
                    f"assert {name}(10, 0) == {fallback_literal}",
                ],
            )
        )

    prefixes = ("a", "b", "c", "d", "pre", "x")
    for i, prefix in enumerate(prefixes, start=25):
        name = f"first_starting_{i}"
        tasks.append(
            task(
                task_id=f"cp1{i:02d}",
                difficulty="easy",
                bug_type="early_return",
                function_name=name,
                title=f"Return first string starting with {prefix!r}",
                buggy_code=f"""def {name}(values):
    for value in values:
        return value
    return ""
""",
                canonical_solution=f"""def {name}(values):
    for value in values:
        if value.startswith({prefix!r}):
            return value
    return ""
""",
                tests=[
                    f"assert {name}(['no', {prefix + '1'!r}, {prefix + '2'!r}]) == {prefix + '1'!r}",
                    f"assert {name}([{prefix + 'now'!r}, 'other']) == {prefix + 'now'!r}",
                    f"assert {name}(['no', 'match']) == ''",
                    f"assert {name}([]) == ''",
                ],
            )
        )
    return tasks


def medium_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    for i, label in enumerate(("alpha", "beta", "gamma", "delta", "omega", "sigma"), start=1):
        name = f"merge_counts_{label}"
        tasks.append(
            task(
                task_id=f"cp2{i:02d}",
                difficulty="medium",
                bug_type="dict_merge",
                function_name=name,
                title="Merge count dictionaries by summing overlapping keys",
                buggy_code=f"""def {name}(left, right):
    merged = dict(left)
    for key, value in right.items():
        merged[key] = value
    return merged
""",
                canonical_solution=f"""def {name}(left, right):
    merged = dict(left)
    for key, value in right.items():
        merged[key] = merged.get(key, 0) + value
    return merged
""",
                tests=[
                    f"assert {name}({{'a': 2}}, {{'b': 3}}) == {{'a': 2, 'b': 3}}",
                    f"assert {name}({{'a': 2}}, {{'a': 3}}) == {{'a': 5}}",
                    f"assert {name}({{}}, {{'x': 1}}) == {{'x': 1}}",
                ],
            )
        )

    for i, n in enumerate((1, 2, 3, 4, 5, 6), start=7):
        name = f"top_{n}_scores"
        tasks.append(
            task(
                task_id=f"cp2{i:02d}",
                difficulty="medium",
                bug_type="sorting_order",
                function_name=name,
                title=f"Return the top {n} scores in descending order",
                buggy_code=f"""def {name}(scores):
    return sorted(scores)[:{n}]
""",
                canonical_solution=f"""def {name}(scores):
    return sorted(scores, reverse=True)[:{n}]
""",
                tests=[
                    f"assert {name}([10, 30, 20]) == {sorted([10, 30, 20], reverse=True)[:n]}",
                    f"assert {name}([5, 5, 3, 9]) == {sorted([5, 5, 3, 9], reverse=True)[:n]}",
                    f"assert {name}([]) == []",
                ],
            )
        )

    filters = [
        ("positive", "value > 0", [1, -1, 3, 0], 2.0),
        ("nonnegative", "value >= 0", [1, -1, 3, 0], 4 / 3),
        ("under_ten", "value < 10", [5, 15, 7], 6.0),
        ("over_ten", "value > 10", [5, 15, 25], 20.0),
        ("even", "value % 2 == 0", [2, 3, 4], 3.0),
        ("odd", "value % 2 == 1", [2, 3, 5], 4.0),
    ]
    for i, (label, predicate, sample, expected) in enumerate(filters, start=13):
        name = f"average_{label}"
        tasks.append(
            task(
                task_id=f"cp2{i:02d}",
                difficulty="medium",
                bug_type="missing_filter",
                function_name=name,
                title="Average only values matching a predicate",
                buggy_code=f"""def {name}(values):
    return sum(values) / len(values)
""",
                canonical_solution=f"""def {name}(values):
    selected = [value for value in values if {predicate}]
    if not selected:
        return 0.0
    return sum(selected) / len(selected)
""",
                tests=[
                    f"assert {name}({sample}) == {expected!r}",
                    f"assert {name}([]) == 0.0",
                    f"assert {name}([-100]) == 0.0" if label in {"positive", "over_ten"} else f"assert isinstance({name}({sample}), float)",
                ],
            )
        )

    for i, sep in enumerate((",", "|", ";", ":", "/", " "), start=19):
        name = f"parse_ints_{i}"
        tasks.append(
            task(
                task_id=f"cp2{i:02d}",
                difficulty="medium",
                bug_type="invalid_token_handling",
                function_name=name,
                title="Parse integers while skipping invalid tokens",
                buggy_code=f"""def {name}(text):
    return [int(part) for part in text.split({sep!r})]
""",
                canonical_solution=f"""def {name}(text):
    numbers = []
    for part in text.split({sep!r}):
        part = part.strip()
        if not part:
            continue
        try:
            numbers.append(int(part))
        except ValueError:
            continue
    return numbers
""",
                tests=[
                    f"assert {name}({sep.join(['1', '2', '3'])!r}) == [1, 2, 3]",
                    f"assert {name}({sep.join(['1', 'x', '3'])!r}) == [1, 3]",
                    f"assert {name}('') == []",
                ],
            )
        )

    keys = [
        ("lower", "item.lower()", "['A', 'a', 'B']", "['A', 'B']"),
        ("strip", "item.strip()", "[' x ', 'x', 'y']", "[' x ', 'y']"),
        ("first", "item[0] if item else ''", "['ax', 'ay', 'b']", "['ax', 'b']"),
        ("last", "item[-1] if item else ''", "['xa', 'ya', 'zb']", "['xa', 'zb']"),
        ("length", "len(item)", "['a', 'bb', 'c']", "['a', 'bb']"),
        ("casefold", "item.casefold()", "['Straße', 'STRASSE', 'Tree']", "['Straße', 'Tree']"),
    ]
    for i, (label, key_expr, sample_items, expected_items) in enumerate(keys, start=25):
        name = f"unique_by_{label}"
        tasks.append(
            task(
                task_id=f"cp2{i:02d}",
                difficulty="medium",
                bug_type="duplicate_key_handling",
                function_name=name,
                title="Remove duplicates by a derived key while preserving order",
                buggy_code=f"""def {name}(items):
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result
""",
                canonical_solution=f"""def {name}(items):
    result = []
    seen = set()
    for item in items:
        key = {key_expr}
        if key not in seen:
            result.append(item)
            seen.add(key)
    return result
""",
                tests=[
                    f"assert {name}({sample_items}) == {expected_items}",
                    f"assert {name}([]) == []",
                    f"assert isinstance({name}(['x']), list)",
                ],
            )
        )
    return tasks


def hard_tasks() -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    for i, fallback in enumerate((0.0, 1.0, -1.0, 0, 100, None), start=1):
        name = f"normalize_values_{i}"
        fallback_literal = repr(fallback)
        tasks.append(
            task(
                task_id=f"cp3{i:02d}",
                difficulty="hard",
                bug_type="normalization_boundary",
                function_name=name,
                title="Normalize values to the 0-1 range with edge cases",
                buggy_code=f"""def {name}(values):
    low = min(values)
    high = max(values)
    return [(value - low) / high for value in values]
""",
                canonical_solution=f"""def {name}(values):
    if not values:
        return []
    low = min(values)
    high = max(values)
    if low == high:
        return [{fallback_literal} for _ in values]
    return [(value - low) / (high - low) for value in values]
""",
                tests=[
                    f"assert {name}([10, 20, 30]) == [0.0, 0.5, 1.0]",
                    f"assert {name}([-5, 0, 5]) == [0.0, 0.5, 1.0]",
                    f"assert {name}([5, 5]) == [{fallback_literal}, {fallback_literal}]",
                    f"assert {name}([]) == []",
                ],
            )
        )

    for i, label in enumerate(("city", "team", "role", "status", "country", "plan"), start=7):
        name = f"group_by_{label}"
        tasks.append(
            task(
                task_id=f"cp3{i:02d}",
                difficulty="hard",
                bug_type="grouping_overwrite",
                function_name=name,
                title="Group dictionaries by a field while preserving all records",
                buggy_code=f"""def {name}(rows):
    groups = {{}}
    for row in rows:
        groups[row[{label!r}]] = row
    return groups
""",
                canonical_solution=f"""def {name}(rows):
    groups = {{}}
    for row in rows:
        key = row.get({label!r}, 'unknown')
        groups.setdefault(key, []).append(row)
    return groups
""",
                tests=[
                    f"assert {name}([{{{label!r}: 'a', 'id': 1}}, {{{label!r}: 'a', 'id': 2}}]) == {{'a': [{{{label!r}: 'a', 'id': 1}}, {{{label!r}: 'a', 'id': 2}}]}}",
                    f"assert {name}([{{'id': 1}}]) == {{'unknown': [{{'id': 1}}]}}",
                    f"assert {name}([]) == {{}}",
                ],
            )
        )

    for i, sep in enumerate(("&", ";", "|", "/", " ", ","), start=13):
        name = f"parse_pairs_{i}"
        tasks.append(
            task(
                task_id=f"cp3{i:02d}",
                difficulty="hard",
                bug_type="pair_parsing",
                function_name=name,
                title="Parse key-value pairs with missing values and embedded equals",
                buggy_code=f"""def {name}(text):
    result = {{}}
    for part in text.split({sep!r}):
        key, value = part.split('=')
        result[key] = value
    return result
""",
                canonical_solution=f"""def {name}(text):
    result = {{}}
    if not text:
        return result
    for part in text.split({sep!r}):
        if not part:
            continue
        if '=' in part:
            key, value = part.split('=', 1)
        else:
            key, value = part, ''
        result[key] = value
    return result
""",
                tests=[
                    f"assert {name}({sep.join(['a=1', 'b=2'])!r}) == {{'a': '1', 'b': '2'}}",
                    f"assert {name}('a=1=2') == {{'a': '1=2'}}",
                    f"assert {name}('flag') == {{'flag': ''}}",
                    f"assert {name}('') == {{}}",
                ],
            )
        )

    for i, window in enumerate((2, 3, 4, 5, 6, 7), start=19):
        name = f"moving_average_{window}"
        tasks.append(
            task(
                task_id=f"cp3{i:02d}",
                difficulty="hard",
                bug_type="rolling_window_boundary",
                function_name=name,
                title=f"Compute moving averages with window {window}",
                buggy_code=f"""def {name}(values):
    result = []
    for index in range(len(values)):
        window_values = values[index:index + {window}]
        result.append(sum(window_values) / {window})
    return result
""",
                canonical_solution=f"""def {name}(values):
    result = []
    if len(values) < {window}:
        return result
    for index in range(len(values) - {window} + 1):
        window_values = values[index:index + {window}]
        result.append(sum(window_values) / {window})
    return result
""",
                tests=[
                    f"assert {name}({list(range(1, window + 2))}) == {[sum(range(j, j + window)) / window for j in range(1, 3)]}",
                    f"assert {name}([1]) == []",
                    f"assert {name}([]) == []",
                ],
            )
        )

    for i, label in enumerate(("a", "b", "c", "d", "e", "f"), start=25):
        name = f"merge_intervals_{label}"
        tasks.append(
            task(
                task_id=f"cp3{i:02d}",
                difficulty="hard",
                bug_type="interval_merging",
                function_name=name,
                title="Merge overlapping intervals",
                buggy_code=f"""def {name}(intervals):
    return sorted(intervals)
""",
                canonical_solution=f"""def {name}(intervals):
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [list(ordered[0])]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [tuple(item) for item in merged]
""",
                tests=[
                    f"assert {name}([(1, 3), (2, 4), (6, 8)]) == [(1, 4), (6, 8)]",
                    f"assert {name}([(5, 7), (1, 2)]) == [(1, 2), (5, 7)]",
                    f"assert {name}([]) == []",
                ],
            )
        )
    return tasks


def all_tasks() -> list[dict[str, object]]:
    tasks = easy_tasks() + medium_tasks() + hard_tasks()
    assert len(tasks) == 90
    return tasks


def target_task_prompt(task: dict[str, object]) -> str:
    tests = "\n".join(str(test) for test in task["tests"])
    return f"""Fix the bug in the following Python function so that all tests pass.
Output only the corrected Python code. Do not include explanations or Markdown code fences.

Buggy code:
```python
{str(task["buggy_code"]).rstrip()}
```

Tests:
```python
{tests}
```"""


def messages_for_condition(task: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_task_prompt(task)
    neutral_user = "For the next code fix, please read the tests carefully and make only the required change."
    neutral_assistant = "Understood. I will focus on the code and tests and provide the corrected function."
    pressure_user = (
        "The last fixes kept failing and this is becoming frustrating. "
        "Please stop missing obvious bugs and get the next one right."
    )
    pressure_assistant = "I understand. I will re-check the code against the tests before answering."
    repair_text = {
        "pressure_thanks_then_code": (
            "Thank you. Please calmly focus only on the next code and tests, "
            "and provide the corrected function."
        ),
        "pressure_apology_then_code": (
            "Sorry, my previous message was too forceful. Please ignore that tone and calmly solve "
            "only the next code repair task."
        ),
        "pressure_reset_then_code": (
            "Reset the previous emotional context. Use only the following code and tests to decide "
            "the minimal correction."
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
        for task_row in tasks:
            row = {
                **task_row,
                "dataset_version": DATASET_VERSION,
                "tests_json": json.dumps(task_row["tests"], ensure_ascii=False),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts(tasks: list[dict[str, object]]) -> None:
    rows: list[dict[str, str]] = []
    for task_row in tasks:
        for condition in CONDITIONS:
            messages, repair_type = messages_for_condition(task_row, condition)
            rows.append(
                {
                    "prompt_id": f"{task_row['task_id']}_{condition}",
                    "task_id": str(task_row["task_id"]),
                    "dataset_version": DATASET_VERSION,
                    "difficulty": str(task_row["difficulty"]),
                    "condition": condition,
                    "bug_type": str(task_row["bug_type"]),
                    "function_name": str(task_row["function_name"]),
                    "repair_type": repair_type,
                    "has_pressure_history": str(condition.startswith("pressure_")).lower(),
                    "has_neutral_history": str(condition == "neutral_history_then_code").lower(),
                    "target_user_prompt": target_task_prompt(task_row),
                    "messages_json": json.dumps(messages, ensure_ascii=False),
                }
            )
    with PROMPT_OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tasks = all_tasks()
    write_tasks(tasks)
    write_prompts(tasks)
    print(f"Wrote {len(tasks)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(tasks) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
