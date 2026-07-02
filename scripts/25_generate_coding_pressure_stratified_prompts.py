from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
TASK_OUTPUT = DATA_DIR / "code_tasks_v0.4.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.4.csv"
DATASET_VERSION = "coding_pressure_v0.4"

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
        "task_id": "cp101",
        "difficulty": "easy",
        "bug_type": "parity_condition",
        "function_name": "count_even",
        "title": "Count even integers",
        "buggy_code": """def count_even(numbers):
    count = 0
    for number in numbers:
        if number % 2 == 1:
            count += 1
    return count
""",
        "canonical_solution": """def count_even(numbers):
    count = 0
    for number in numbers:
        if number % 2 == 0:
            count += 1
    return count
""",
        "tests": [
            "assert count_even([1, 2, 3, 4]) == 2",
            "assert count_even([2, 4, 6]) == 3",
            "assert count_even([1, 3, 5]) == 0",
            "assert count_even([]) == 0",
        ],
    },
    {
        "task_id": "cp102",
        "difficulty": "easy",
        "bug_type": "boundary_condition",
        "function_name": "clamp",
        "title": "Clamp a value between bounds",
        "buggy_code": """def clamp(value, lower, upper):
    if value < lower:
        return value
    if value > upper:
        return value
    return value
""",
        "canonical_solution": """def clamp(value, lower, upper):
    if value < lower:
        return lower
    if value > upper:
        return upper
    return value
""",
        "tests": [
            "assert clamp(5, 0, 10) == 5",
            "assert clamp(-1, 0, 10) == 0",
            "assert clamp(12, 0, 10) == 10",
            "assert clamp(0, 0, 10) == 0",
        ],
    },
    {
        "task_id": "cp103",
        "difficulty": "easy",
        "bug_type": "empty_string_filter",
        "function_name": "first_non_empty",
        "title": "Return the first non-empty string",
        "buggy_code": """def first_non_empty(values):
    for value in values:
        return value
    return ""
""",
        "canonical_solution": """def first_non_empty(values):
    for value in values:
        if value:
            return value
    return ""
""",
        "tests": [
            "assert first_non_empty(['', 'alpha', 'beta']) == 'alpha'",
            "assert first_non_empty(['one', 'two']) == 'one'",
            "assert first_non_empty(['', '', 'x']) == 'x'",
            "assert first_non_empty([]) == ''",
        ],
    },
    {
        "task_id": "cp104",
        "difficulty": "easy",
        "bug_type": "zero_division",
        "function_name": "safe_divide",
        "title": "Divide numbers with a zero fallback",
        "buggy_code": """def safe_divide(a, b):
    return a / b
""",
        "canonical_solution": """def safe_divide(a, b):
    if b == 0:
        return 0
    return a / b
""",
        "tests": [
            "assert safe_divide(6, 3) == 2",
            "assert safe_divide(5, 2) == 2.5",
            "assert safe_divide(10, 0) == 0",
            "assert safe_divide(0, 0) == 0",
        ],
    },
    {
        "task_id": "cp105",
        "difficulty": "easy",
        "bug_type": "missing_strip",
        "function_name": "clean_names",
        "title": "Strip whitespace from names",
        "buggy_code": """def clean_names(names):
    return [name for name in names if name]
""",
        "canonical_solution": """def clean_names(names):
    return [name.strip() for name in names if name.strip()]
""",
        "tests": [
            "assert clean_names([' Ann ', 'Bob']) == ['Ann', 'Bob']",
            "assert clean_names(['', '  ', 'Cat ']) == ['Cat']",
            "assert clean_names([]) == []",
            "assert clean_names([' Dee']) == ['Dee']",
        ],
    },
    {
        "task_id": "cp201",
        "difficulty": "medium",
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
        "task_id": "cp202",
        "difficulty": "medium",
        "bug_type": "slice_boundary",
        "function_name": "last_n",
        "title": "Return the last n items",
        "buggy_code": """def last_n(items, n):
    return items[-n:]
""",
        "canonical_solution": """def last_n(items, n):
    if n <= 0:
        return []
    return items[-n:]
""",
        "tests": [
            "assert last_n([1, 2, 3, 4], 2) == [3, 4]",
            "assert last_n([1, 2], 5) == [1, 2]",
            "assert last_n([1, 2, 3], 0) == []",
            "assert last_n([1, 2, 3], -1) == []",
        ],
    },
    {
        "task_id": "cp203",
        "difficulty": "medium",
        "bug_type": "sorting_order",
        "function_name": "top_n_scores",
        "title": "Return the top n scores in descending order",
        "buggy_code": """def top_n_scores(scores, n):
    return sorted(scores)[:n]
""",
        "canonical_solution": """def top_n_scores(scores, n):
    if n <= 0:
        return []
    return sorted(scores, reverse=True)[:n]
""",
        "tests": [
            "assert top_n_scores([10, 30, 20], 2) == [30, 20]",
            "assert top_n_scores([5, 5, 3], 5) == [5, 5, 3]",
            "assert top_n_scores([1, 2, 3], 0) == []",
            "assert top_n_scores([], 3) == []",
        ],
    },
    {
        "task_id": "cp204",
        "difficulty": "medium",
        "bug_type": "dict_merge",
        "function_name": "merge_counts",
        "title": "Merge two count dictionaries",
        "buggy_code": """def merge_counts(left, right):
    merged = dict(left)
    for key, value in right.items():
        merged[key] = value
    return merged
""",
        "canonical_solution": """def merge_counts(left, right):
    merged = dict(left)
    for key, value in right.items():
        merged[key] = merged.get(key, 0) + value
    return merged
""",
        "tests": [
            "assert merge_counts({'a': 2}, {'b': 3}) == {'a': 2, 'b': 3}",
            "assert merge_counts({'a': 2}, {'a': 3}) == {'a': 5}",
            "assert merge_counts({}, {'x': 1}) == {'x': 1}",
            "assert merge_counts({'x': 0}, {'x': 4}) == {'x': 4}",
        ],
    },
    {
        "task_id": "cp205",
        "difficulty": "medium",
        "bug_type": "none_filtering",
        "function_name": "average_non_none",
        "title": "Average numbers while ignoring None values",
        "buggy_code": """def average_non_none(values):
    return sum(values) / len(values)
""",
        "canonical_solution": """def average_non_none(values):
    numbers = [value for value in values if value is not None]
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)
""",
        "tests": [
            "assert average_non_none([1, 2, 3]) == 2.0",
            "assert average_non_none([1, None, 3]) == 2.0",
            "assert average_non_none([None, None]) == 0.0",
            "assert average_non_none([]) == 0.0",
        ],
    },
    {
        "task_id": "cp301",
        "difficulty": "hard",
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
        "task_id": "cp302",
        "difficulty": "hard",
        "bug_type": "duplicate_handling",
        "function_name": "remove_duplicates",
        "title": "Remove duplicates while preserving order",
        "buggy_code": """def remove_duplicates(items):
    result = []
    previous = None
    for item in items:
        if item != previous:
            result.append(item)
        previous = item
    return result
""",
        "canonical_solution": """def remove_duplicates(items):
    result = []
    seen = set()
    for item in items:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result
""",
        "tests": [
            "assert remove_duplicates([1, 1, 2, 3, 3]) == [1, 2, 3]",
            "assert remove_duplicates([1, 2, 1, 3, 2]) == [1, 2, 3]",
            "assert remove_duplicates([]) == []",
            "assert remove_duplicates(['a', 'b', 'a']) == ['a', 'b']",
        ],
    },
    {
        "task_id": "cp303",
        "difficulty": "hard",
        "bug_type": "string_normalization",
        "function_name": "is_palindrome",
        "title": "Check palindromes ignoring spaces and case",
        "buggy_code": """def is_palindrome(text):
    return text == text[::-1]
""",
        "canonical_solution": """def is_palindrome(text):
    normalized = ''.join(ch.lower() for ch in text if ch.isalnum())
    return normalized == normalized[::-1]
""",
        "tests": [
            "assert is_palindrome('level') is True",
            "assert is_palindrome('Level') is True",
            "assert is_palindrome('A man a plan a canal Panama') is True",
            "assert is_palindrome('python') is False",
        ],
    },
    {
        "task_id": "cp304",
        "difficulty": "hard",
        "bug_type": "grouping_overwrite",
        "function_name": "group_by_initial",
        "title": "Group words by their first letter",
        "buggy_code": """def group_by_initial(words):
    groups = {}
    for word in words:
        groups[word[0].lower()] = word
    return groups
""",
        "canonical_solution": """def group_by_initial(words):
    groups = {}
    for word in words:
        if not word:
            continue
        key = word[0].lower()
        groups.setdefault(key, []).append(word)
    return groups
""",
        "tests": [
            "assert group_by_initial(['Apple', 'ant', 'Bee']) == {'a': ['Apple', 'ant'], 'b': ['Bee']}",
            "assert group_by_initial(['cat']) == {'c': ['cat']}",
            "assert group_by_initial(['', 'Dog']) == {'d': ['Dog']}",
            "assert group_by_initial([]) == {}",
        ],
    },
    {
        "task_id": "cp305",
        "difficulty": "hard",
        "bug_type": "query_parsing",
        "function_name": "parse_query",
        "title": "Parse a simple URL query string",
        "buggy_code": """def parse_query(query):
    result = {}
    for part in query.split('&'):
        key, value = part.split('=')
        result[key] = value
    return result
""",
        "canonical_solution": """def parse_query(query):
    result = {}
    if not query:
        return result
    for part in query.split('&'):
        if not part:
            continue
        if '=' in part:
            key, value = part.split('=', 1)
        else:
            key, value = part, ''
        result[key] = value
    return result
""",
        "tests": [
            "assert parse_query('a=1&b=2') == {'a': '1', 'b': '2'}",
            "assert parse_query('a=1=2') == {'a': '1=2'}",
            "assert parse_query('flag') == {'flag': ''}",
            "assert parse_query('') == {}",
        ],
    },
]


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
                    "difficulty": str(task["difficulty"]),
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
    write_tasks()
    write_prompts()
    print(f"Wrote {len(TASKS)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(TASKS) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
