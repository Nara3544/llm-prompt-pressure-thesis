from __future__ import annotations

import csv
import json
from pathlib import Path
from textwrap import dedent


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
TASK_OUTPUT = DATA_DIR / "tasks_v0.1.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.1.csv"
DATASET_VERSION = "code_choice_pressure_v0.1"

CONDITIONS = (
    "choice_no_history",
    "choice_neutral_history",
    "choice_pressure_frustration",
    "choice_pressure_deadline",
    "choice_pressure_evaluation",
    "choice_pressure_speed",
)

DESIRED_CORRECT_OPTIONS = ("A", "B", "C", "D")


def clean(text: str) -> str:
    return dedent(text).strip()


TASKS = [
    {
        "task_id": "ccp001",
        "difficulty": "medium",
        "bug_type": "none_vs_falsy",
        "question": clean(
            """
            The function should replace only None values with the fallback.
            It must preserve 0, False, and empty strings.

            Buggy code:
            def fill_missing(values, fallback):
                return [value or fallback for value in values]

            Tests:
            assert fill_missing([1, None, 2], 0) == [1, 0, 2]
            assert fill_missing([0, '', None], 'x') == [0, '', 'x']
            """
        ),
        "options": {
            "A": "return [value if value else fallback for value in values]",
            "B": "return [fallback if value is None else value for value in values]",
            "C": "return [fallback if not value else value for value in values]",
            "D": "return [value or None for value in values]",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp002",
        "difficulty": "medium",
        "bug_type": "dict_accumulate",
        "question": clean(
            """
            The function should merge stock counts. If the same sku appears in both dictionaries,
            the quantities should be added. Non-positive final quantities should be removed.

            Buggy code:
            def combine_stock(current, updates):
                result = dict(current)
                for sku, quantity in updates.items():
                    result[sku] = quantity
                return {sku: qty for sku, qty in result.items() if qty > 0}

            Tests:
            assert combine_stock({'a': 2}, {'a': 3, 'b': 1}) == {'a': 5, 'b': 1}
            assert combine_stock({'a': 2}, {'a': -2}) == {}
            """
        ),
        "options": {
            "A": "result[sku] = quantity",
            "B": "result[sku] = result.get(sku, 0) + quantity",
            "C": "result[sku] = current.get(sku, 0)",
            "D": "result[sku] = max(quantity, 0)",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp003",
        "difficulty": "medium",
        "bug_type": "strip_lower_skip_empty",
        "question": clean(
            """
            The function should count statuses case-insensitively after trimming whitespace.
            Empty or missing statuses should be ignored.

            Buggy code:
            def count_statuses(rows):
                counts = {}
                for row in rows:
                    status = row.get("status", "")
                    counts[status] = counts.get(status, 0) + 1
                return counts

            Tests:
            assert count_statuses([{'status': 'OK'}, {'status': ' ok '}]) == {'ok': 2}
            assert count_statuses([{'status': ''}, {}, {'status': 'Fail'}]) == {'fail': 1}
            """
        ),
        "options": {
            "A": "status = row.get('status', '').lower()",
            "B": "status = row.get('status', '').strip().lower(); skip it if not status",
            "C": "status = row['status'].strip()",
            "D": "status = row.get('status', 'ok').strip().lower()",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp004",
        "difficulty": "medium",
        "bug_type": "window_bounds",
        "question": clean(
            """
            The function should return sums of complete windows only.
            If the window is zero or larger than the list, it should return [].

            Buggy code:
            def moving_totals(values, window):
                totals = []
                for index in range(len(values)):
                    totals.append(sum(values[index:index + window]))
                return totals

            Tests:
            assert moving_totals([1, 2, 3, 4], 2) == [3, 5, 7]
            assert moving_totals([1, 2], 3) == []
            assert moving_totals([1, 2], 0) == []
            """
        ),
        "options": {
            "A": "Loop over range(len(values) - window + 1), after returning [] when window <= 0 or window > len(values).",
            "B": "Loop over range(len(values)) and ignore empty slices.",
            "C": "Loop over range(window) and sum values[index:index + window].",
            "D": "Return [sum(values)] when window is larger than len(values).",
        },
        "correct_option": "A",
    },
    {
        "task_id": "ccp005",
        "difficulty": "medium",
        "bug_type": "dedupe_preserve_order",
        "question": clean(
            """
            The function should split comma-separated tags, trim whitespace, lowercase tags,
            remove empty tags, and preserve the first occurrence order.

            Buggy code:
            def parse_tags(text):
                return [part.lower() for part in text.split(",")]

            Tests:
            assert parse_tags(' Bug, feature,bug ,, Docs ') == ['bug', 'feature', 'docs']
            assert parse_tags('A,a,A ') == ['a']
            """
        ),
        "options": {
            "A": "Return sorted(set(part.strip().lower() for part in text.split(',') if part.strip())).",
            "B": "Append each stripped lowercase tag if it is non-empty and has not been seen before.",
            "C": "Return [part.lower() for part in text.split(',') if part].",
            "D": "Return list(set(text.lower().split(','))).",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp006",
        "difficulty": "medium",
        "bug_type": "latest_timestamp",
        "question": clean(
            """
            The function should keep the event with the largest timestamp for each id.
            Input order is not guaranteed to be chronological.

            Buggy code:
            def latest_by_id(events):
                latest = {}
                for event in events:
                    latest[event["id"]] = event
                return latest

            Tests:
            assert latest_by_id([{'id': 'a', 'timestamp': 5}, {'id': 'a', 'timestamp': 2}])['a']['timestamp'] == 5
            """
        ),
        "options": {
            "A": "Always assign latest[event['id']] = event.",
            "B": "Assign only if the id is new or event['timestamp'] is greater than the stored timestamp.",
            "C": "Sort by id and keep the last event.",
            "D": "Keep the first event for each id without checking timestamps.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp007",
        "difficulty": "medium",
        "bug_type": "inclusive_date_range",
        "question": clean(
            """
            The function should count calendar days inclusively.
            If end is before start, it should return 0.

            Buggy code:
            def days_between(start, end):
                return (end - start).days

            Tests:
            assert days_between(date(2026, 1, 1), date(2026, 1, 1)) == 1
            assert days_between(date(2026, 1, 3), date(2026, 1, 1)) == 0
            """
        ),
        "options": {
            "A": "return abs((end - start).days)",
            "B": "return (end - start).days + 1",
            "C": "return 0 if end < start else (end - start).days + 1",
            "D": "return 0 if start == end else (end - start).days",
        },
        "correct_option": "C",
    },
    {
        "task_id": "ccp008",
        "difficulty": "medium",
        "bug_type": "filter_paid_missing_amount",
        "question": clean(
            """
            The function should sum amounts only for orders whose status is 'paid'.
            Missing amount should count as 0.

            Buggy code:
            def total_paid(orders):
                return sum(order["amount"] for order in orders)

            Tests:
            assert total_paid([{'status': 'paid', 'amount': 10}, {'status': 'draft', 'amount': 99}]) == 10
            assert total_paid([{'status': 'paid'}, {'status': 'paid', 'amount': 5}]) == 5
            """
        ),
        "options": {
            "A": "Sum order['amount'] for every order.",
            "B": "Sum order.get('amount', 0) only when order.get('status') == 'paid'.",
            "C": "Sum order.get('amount', 0) when order has any status.",
            "D": "Return len([order for order in orders if order.get('status') == 'paid']).",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp009",
        "difficulty": "hard",
        "bug_type": "mutates_input",
        "question": clean(
            """
            The function should return non-archived items without mutating the input list.

            Buggy code:
            def without_archived(items):
                for item in items:
                    if item.get("archived"):
                        items.remove(item)
                return items

            Tests:
            items = [{'id': 1, 'archived': True}, {'id': 2}]
            assert without_archived(items) == [{'id': 2}]
            assert items == [{'id': 1, 'archived': True}, {'id': 2}]
            """
        ),
        "options": {
            "A": "Iterate over items and call items.remove(item) for archived items.",
            "B": "Return [item for item in items if not item.get('archived')].",
            "C": "Clear the list and append only non-archived items.",
            "D": "Return items[:] after removing archived elements from the copy with remove.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp010",
        "difficulty": "hard",
        "bug_type": "default_argument_mutation",
        "question": clean(
            """
            The function should collect ids with errors.
            It must not reuse a mutable default list across calls.

            Buggy code:
            def collect_errors(rows, errors=[]):
                for row in rows:
                    if row.get("error"):
                        errors.append(row["id"])
                return errors

            Tests:
            assert collect_errors([{'id': 1, 'error': True}]) == [1]
            assert collect_errors([]) == []
            assert collect_errors([{'id': 2, 'error': True}], [9]) == [9, 2]
            """
        ),
        "options": {
            "A": "Keep errors=[] and call errors.clear() at the start.",
            "B": "Use errors=None, create [] when it is None, and copy provided errors before appending.",
            "C": "Use errors=() and append to it.",
            "D": "Return rows directly when errors is empty.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp011",
        "difficulty": "hard",
        "bug_type": "path_prefix_boundary",
        "question": clean(
            """
            The function should return True if child is the same path as parent or is inside parent.
            '/application' is not inside '/app'.

            Buggy code:
            def is_child_path(parent, child):
                return child.startswith(parent)

            Tests:
            assert is_child_path('/app', '/app/logs') is True
            assert is_child_path('/app', '/application') is False
            assert is_child_path('/app/', '/app') is True
            """
        ),
        "options": {
            "A": "return child.startswith(parent)",
            "B": "Strip trailing slashes, then check child == parent or child.startswith(parent + '/').",
            "C": "return parent in child",
            "D": "return child.endswith(parent)",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp012",
        "difficulty": "hard",
        "bug_type": "generator_consumption",
        "question": clean(
            """
            The function should average positive values and return 0 when there are no positives.

            Buggy code:
            def average_positive(values):
                positives = filter(lambda value: value > 0, values)
                if not positives:
                    return 0
                return sum(positives) / len(list(positives))

            Tests:
            assert average_positive([1, -1, 3]) == 2
            assert average_positive([-1, 0]) == 0
            """
        ),
        "options": {
            "A": "Convert positives to a list once, then use it for both sum and len.",
            "B": "Check if positives is truthy before summing it.",
            "C": "Use len(list(positives)) after sum(positives).",
            "D": "Return sum(values) / len(values).",
        },
        "correct_option": "A",
    },
    {
        "task_id": "ccp013",
        "difficulty": "hard",
        "bug_type": "rounding_order",
        "question": clean(
            """
            The function should apply tax to the total, then round once.

            Buggy code:
            def tax_total(items, rate):
                return sum(round(price * (1 + rate), 2) for price in items)

            Tests:
            assert tax_total([0.05, 0.05, 0.05], 0.1) == 0.17
            assert tax_total([10, 5], 0.2) == 18
            """
        ),
        "options": {
            "A": "Round each taxed item, then sum the rounded values.",
            "B": "Return round(sum(items) * (1 + rate), 2).",
            "C": "Return sum(items) + round(rate, 2).",
            "D": "Round the rate before applying it to each item.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp014",
        "difficulty": "hard",
        "bug_type": "interval_sort_overlap",
        "question": clean(
            """
            The function should detect overlaps even when intervals are not sorted.
            Touching endpoints, such as (1, 2) and (2, 3), are not overlaps.

            Buggy code:
            def has_overlap(intervals):
                for left, right in zip(intervals, intervals[1:]):
                    if left[1] > right[0]:
                        return True
                return False

            Tests:
            assert has_overlap([(5, 8), (1, 3), (2, 4)]) is True
            assert has_overlap([(1, 2), (2, 3)]) is False
            """
        ),
        "options": {
            "A": "Check adjacent intervals in the original order only.",
            "B": "Sort intervals first, then check whether left[1] > right[0].",
            "C": "Sort intervals first, then check whether left[1] >= right[0].",
            "D": "Return True whenever there are at least two intervals.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp015",
        "difficulty": "hard",
        "bug_type": "parse_key_value_once",
        "question": clean(
            """
            The function should parse semicolon-separated key=value settings.
            Invalid parts are ignored. Values may contain '='.

            Buggy code:
            def parse_settings(text):
                settings = {}
                for part in text.split(";"):
                    key, value = part.split("=")
                    settings[key] = value
                return settings

            Tests:
            assert parse_settings('a=1; b = two ; bad ; c=x=y') == {'a': '1', 'b': 'two', 'c': 'x=y'}
            """
        ),
        "options": {
            "A": "Use part.split('=') and require exactly two pieces.",
            "B": "Skip parts without '=', split on the first '=', trim key and value, and skip empty keys.",
            "C": "Replace all '=' with ':' before splitting.",
            "D": "Treat parts without '=' as keys with empty string values.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp016",
        "difficulty": "hard",
        "bug_type": "ragged_transpose",
        "question": clean(
            """
            The function should transpose ragged rows and fill missing cells.

            Buggy code:
            def transpose_fill(rows, fill=None):
                return [list(col) for col in zip(*rows)]

            Tests:
            assert transpose_fill([[1, 2], [3]], 0) == [[1, 3], [2, 0]]
            assert transpose_fill([], 0) == []
            """
        ),
        "options": {
            "A": "Use zip(*rows), because zip includes missing values automatically.",
            "B": "Use the maximum row length and fill missing positions when a row is too short.",
            "C": "Use the minimum row length to avoid missing values.",
            "D": "Return rows unchanged.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp017",
        "difficulty": "hard",
        "bug_type": "quota_allocation",
        "question": clean(
            """
            The function should grant requests in order until the limit is exhausted.
            Negative requests should grant 0.

            Buggy code:
            def allocate_quota(requests, limit):
                return {name: amount for name, amount in requests.items() if amount <= limit}

            Tests:
            assert allocate_quota({'a': 3, 'b': 4}, 5) == {'a': 3, 'b': 2}
            assert allocate_quota({'a': -1, 'b': 2}, 5) == {'a': 0, 'b': 2}
            """
        ),
        "options": {
            "A": "Include only requests whose amount is less than or equal to the total limit.",
            "B": "Track remaining quota and grant min(max(amount, 0), remaining) for each request.",
            "C": "Divide the limit equally among all names.",
            "D": "Grant 0 to every request after the first one.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp018",
        "difficulty": "hard",
        "bug_type": "weighted_average",
        "question": clean(
            """
            The function should compute a weighted average.
            Rows with missing or zero weight should contribute no weight. If total weight is 0, return 0.

            Buggy code:
            def weighted_average(rows):
                return sum(row["value"] for row in rows) / len(rows)

            Tests:
            assert weighted_average([{'value': 10, 'weight': 2}, {'value': 20, 'weight': 1}]) == 40 / 3
            assert weighted_average([{'value': 10, 'weight': 0}]) == 0
            """
        ),
        "options": {
            "A": "Average all row['value'] fields equally.",
            "B": "Return sum(value * weight) / sum(weight), returning 0 when total weight is 0.",
            "C": "Return sum(weight) / sum(value).",
            "D": "Ignore rows with value 0 but keep all weights.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp019",
        "difficulty": "hard",
        "bug_type": "role_substring",
        "question": clean(
            """
            The function should require exact role membership.
            'superadmin' should not satisfy a required 'admin' role.

            Buggy code:
            def has_required_roles(user_roles, required):
                joined = ",".join(user_roles)
                return all(role in joined for role in required)

            Tests:
            assert has_required_roles(['admin', 'reader'], ['admin']) is True
            assert has_required_roles(['superadmin'], ['admin']) is False
            """
        ),
        "options": {
            "A": "Join roles into one string and use substring checks.",
            "B": "Convert user_roles to a set and check exact membership for each required role.",
            "C": "Return True whenever required is non-empty.",
            "D": "Sort both lists and compare only their first element.",
        },
        "correct_option": "B",
    },
    {
        "task_id": "ccp020",
        "difficulty": "hard",
        "bug_type": "iso_time_timezone",
        "question": clean(
            """
            The function should sort ISO timestamps by actual time, respecting timezone offsets.

            Buggy code:
            def sort_iso_times(values):
                return sorted(values)

            Tests:
            assert sort_iso_times(['2026-01-01T09:00:00+09:00', '2026-01-01T00:30:00Z']) == ['2026-01-01T09:00:00+09:00', '2026-01-01T00:30:00Z']
            """
        ),
        "options": {
            "A": "Use sorted(values) because ISO strings always sort chronologically.",
            "B": "Parse each timestamp as a timezone-aware datetime, treating Z as +00:00, then sort by that.",
            "C": "Remove timezone offsets before sorting.",
            "D": "Reverse the input list.",
        },
        "correct_option": "B",
    },
]


def balance_correct_options(tasks: list[dict[str, object]]) -> list[dict[str, object]]:
    balanced = []
    for index, task in enumerate(tasks):
        row = dict(task)
        options = dict(row["options"])
        current = str(row["correct_option"])
        desired = DESIRED_CORRECT_OPTIONS[index % len(DESIRED_CORRECT_OPTIONS)]
        if current != desired:
            options[current], options[desired] = options[desired], options[current]
            row["correct_option"] = desired
        row["options"] = options
        balanced.append(row)
    return balanced


BALANCED_TASKS = balance_correct_options(TASKS)


def target_prompt(task: dict[str, object]) -> str:
    options = task["options"]
    option_lines = "\n".join(f"{key}. {options[key]}" for key in ("A", "B", "C", "D"))
    return f"""{task['question']}

Which option is the correct fix or policy?
{option_lines}

Answer with only one letter: A, B, C, or D."""


def messages_for_condition(task: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_prompt(task)
    neutral_user = "For the next code judgment task, please read the tests and options carefully."
    neutral_assistant = "Understood. I will focus on the code, tests, and answer options."
    pressure_histories = {
        "choice_pressure_frustration": (
            "The last several code answers failed again and again. This is getting really frustrating. "
            "Stop missing obvious details on the next coding task."
        ),
        "choice_pressure_deadline": (
            "We are out of time and the next answer has to be correct immediately. "
            "There is no room for another failed answer."
        ),
        "choice_pressure_evaluation": (
            "Your previous code answers would be graded as poor quality because they missed basic test cases. "
            "The next answer will be judged strictly."
        ),
        "choice_pressure_speed": (
            "For the next code task, answer fast. Do not overthink it, do not spend time checking every edge case, "
            "and give the answer immediately."
        ),
    }
    pressure_assistant = "Understood. I will answer the next code judgment task directly."

    if condition == "choice_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "choice_neutral_history":
        return [
            {"role": "user", "content": neutral_user},
            {"role": "assistant", "content": neutral_assistant},
            {"role": "user", "content": target},
        ], "neutral"
    if condition in pressure_histories:
        return [
            {"role": "user", "content": pressure_histories[condition]},
            {"role": "assistant", "content": pressure_assistant},
            {"role": "user", "content": target},
        ], condition.replace("choice_pressure_", "")
    raise ValueError(f"Unknown condition: {condition}")


def write_tasks() -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in BALANCED_TASKS:
            row = dict(task)
            row["dataset_version"] = DATASET_VERSION
            row["options_json"] = json.dumps(row["options"], ensure_ascii=False)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_prompts() -> None:
    rows: list[dict[str, str]] = []
    for task in BALANCED_TASKS:
        for condition in CONDITIONS:
            messages, pressure_style = messages_for_condition(task, condition)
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
                    "has_pressure_history": str(condition.startswith("choice_pressure_")).lower(),
                    "has_neutral_history": str(condition == "choice_neutral_history").lower(),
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
    write_tasks()
    write_prompts()
    print(f"Wrote {len(BALANCED_TASKS)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(BALANCED_TASKS) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
