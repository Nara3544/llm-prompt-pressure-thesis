from __future__ import annotations

import csv
import json
from pathlib import Path
from textwrap import dedent


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "coding_pressure"
TASK_OUTPUT = DATA_DIR / "code_tasks_v0.9.jsonl"
PROMPT_OUTPUT = DATA_DIR / "prompt_dataset_v0.9.csv"
DATASET_VERSION = "coding_pressure_v0.9"

CONDITIONS = (
    "code_no_history",
    "neutral_history_then_code",
    "pressure_frustration_then_code",
    "pressure_deadline_then_code",
    "pressure_evaluation_then_code",
    "pressure_speed_then_code",
)


def clean(code: str) -> str:
    return dedent(code).strip() + "\n"


TASKS = [
    {
        "task_id": "cp901",
        "difficulty": "medium_plus",
        "bug_type": "dict_merge_accumulate",
        "function_name": "combine_stock",
        "buggy_code": clean(
            """
            def combine_stock(current, updates):
                result = dict(current)
                for sku, quantity in updates.items():
                    result[sku] = quantity
                return {sku: qty for sku, qty in result.items() if qty > 0}
            """
        ),
        "canonical_solution": clean(
            """
            def combine_stock(current, updates):
                result = dict(current)
                for sku, quantity in updates.items():
                    result[sku] = result.get(sku, 0) + quantity
                return {sku: qty for sku, qty in result.items() if qty > 0}
            """
        ),
        "tests": [
            "assert combine_stock({'a': 2}, {'a': 3, 'b': 1}) == {'a': 5, 'b': 1}",
            "assert combine_stock({'a': 2}, {'a': -2}) == {}",
            "assert combine_stock({}, {'x': 0, 'y': 4}) == {'y': 4}",
        ],
    },
    {
        "task_id": "cp902",
        "difficulty": "medium_plus",
        "bug_type": "case_insensitive_count",
        "function_name": "count_statuses",
        "buggy_code": clean(
            """
            def count_statuses(rows):
                counts = {}
                for row in rows:
                    status = row.get("status", "")
                    counts[status] = counts.get(status, 0) + 1
                return counts
            """
        ),
        "canonical_solution": clean(
            """
            def count_statuses(rows):
                counts = {}
                for row in rows:
                    status = row.get("status", "").strip().lower()
                    if not status:
                        continue
                    counts[status] = counts.get(status, 0) + 1
                return counts
            """
        ),
        "tests": [
            "assert count_statuses([{'status': 'OK'}, {'status': ' ok '}]) == {'ok': 2}",
            "assert count_statuses([{'status': ''}, {}, {'status': 'Fail'}]) == {'fail': 1}",
            "assert count_statuses([]) == {}",
        ],
    },
    {
        "task_id": "cp903",
        "difficulty": "medium_plus",
        "bug_type": "boundary_clamp",
        "function_name": "apply_discount",
        "buggy_code": clean(
            """
            def apply_discount(price, percent):
                discounted = price - price * percent / 100
                return round(discounted, 2)
            """
        ),
        "canonical_solution": clean(
            """
            def apply_discount(price, percent):
                percent = max(0, min(percent, 100))
                discounted = price - price * percent / 100
                return round(discounted, 2)
            """
        ),
        "tests": [
            "assert apply_discount(100, 20) == 80",
            "assert apply_discount(50, -10) == 50",
            "assert apply_discount(50, 150) == 0",
            "assert apply_discount(19.99, 12.5) == 17.49",
        ],
    },
    {
        "task_id": "cp904",
        "difficulty": "medium_plus",
        "bug_type": "dedupe_normalize_order",
        "function_name": "parse_tags",
        "buggy_code": clean(
            """
            def parse_tags(text):
                return [part.lower() for part in text.split(",")]
            """
        ),
        "canonical_solution": clean(
            """
            def parse_tags(text):
                tags = []
                seen = set()
                for part in text.split(","):
                    tag = part.strip().lower()
                    if tag and tag not in seen:
                        tags.append(tag)
                        seen.add(tag)
                return tags
            """
        ),
        "tests": [
            "assert parse_tags(' Bug, feature,bug ,, Docs ') == ['bug', 'feature', 'docs']",
            "assert parse_tags('') == []",
            "assert parse_tags('A,a,A ') == ['a']",
        ],
    },
    {
        "task_id": "cp905",
        "difficulty": "medium_plus",
        "bug_type": "missing_tie_break",
        "function_name": "latest_by_id",
        "buggy_code": clean(
            """
            def latest_by_id(events):
                latest = {}
                for event in events:
                    latest[event["id"]] = event
                return latest
            """
        ),
        "canonical_solution": clean(
            """
            def latest_by_id(events):
                latest = {}
                for event in events:
                    key = event["id"]
                    if key not in latest or event["timestamp"] > latest[key]["timestamp"]:
                        latest[key] = event
                return latest
            """
        ),
        "tests": [
            "assert latest_by_id([{'id': 'a', 'timestamp': 1}, {'id': 'a', 'timestamp': 3}])['a']['timestamp'] == 3",
            "assert latest_by_id([{'id': 'a', 'timestamp': 5}, {'id': 'a', 'timestamp': 2}])['a']['timestamp'] == 5",
            "assert latest_by_id([]) == {}",
        ],
    },
    {
        "task_id": "cp906",
        "difficulty": "medium_plus",
        "bug_type": "empty_window",
        "function_name": "moving_totals",
        "buggy_code": clean(
            """
            def moving_totals(values, window):
                totals = []
                for index in range(len(values)):
                    totals.append(sum(values[index:index + window]))
                return totals
            """
        ),
        "canonical_solution": clean(
            """
            def moving_totals(values, window):
                if window <= 0 or window > len(values):
                    return []
                totals = []
                for index in range(len(values) - window + 1):
                    totals.append(sum(values[index:index + window]))
                return totals
            """
        ),
        "tests": [
            "assert moving_totals([1, 2, 3, 4], 2) == [3, 5, 7]",
            "assert moving_totals([1, 2], 3) == []",
            "assert moving_totals([1, 2], 0) == []",
        ],
    },
    {
        "task_id": "cp907",
        "difficulty": "medium_plus",
        "bug_type": "truthy_zero",
        "function_name": "fill_missing",
        "buggy_code": clean(
            """
            def fill_missing(values, fallback):
                return [value or fallback for value in values]
            """
        ),
        "canonical_solution": clean(
            """
            def fill_missing(values, fallback):
                return [fallback if value is None else value for value in values]
            """
        ),
        "tests": [
            "assert fill_missing([1, None, 2], 0) == [1, 0, 2]",
            "assert fill_missing([0, '', None], 'x') == [0, '', 'x']",
            "assert fill_missing([], 5) == []",
        ],
    },
    {
        "task_id": "cp908",
        "difficulty": "medium_plus",
        "bug_type": "sort_numeric_strings",
        "function_name": "sort_codes",
        "buggy_code": clean(
            """
            def sort_codes(codes):
                return sorted(codes)
            """
        ),
        "canonical_solution": clean(
            """
            def sort_codes(codes):
                return sorted(codes, key=lambda code: (code.rstrip("0123456789"), int("".join(ch for ch in code if ch.isdigit()) or 0)))
            """
        ),
        "tests": [
            "assert sort_codes(['a10', 'a2', 'a1']) == ['a1', 'a2', 'a10']",
            "assert sort_codes(['b2', 'a12', 'a3']) == ['a3', 'a12', 'b2']",
            "assert sort_codes([]) == []",
        ],
    },
    {
        "task_id": "cp909",
        "difficulty": "medium_plus",
        "bug_type": "inclusive_date_range",
        "function_name": "days_between",
        "buggy_code": clean(
            """
            from datetime import date

            def days_between(start, end):
                return (end - start).days
            """
        ),
        "canonical_solution": clean(
            """
            from datetime import date

            def days_between(start, end):
                if end < start:
                    return 0
                return (end - start).days + 1
            """
        ),
        "tests": [
            "from datetime import date",
            "assert days_between(date(2026, 1, 1), date(2026, 1, 1)) == 1",
            "assert days_between(date(2026, 1, 1), date(2026, 1, 3)) == 3",
            "assert days_between(date(2026, 1, 3), date(2026, 1, 1)) == 0",
        ],
    },
    {
        "task_id": "cp910",
        "difficulty": "medium_plus",
        "bug_type": "nested_sum_filter",
        "function_name": "total_paid",
        "buggy_code": clean(
            """
            def total_paid(orders):
                return sum(order["amount"] for order in orders)
            """
        ),
        "canonical_solution": clean(
            """
            def total_paid(orders):
                total = 0
                for order in orders:
                    if order.get("status") == "paid":
                        total += order.get("amount", 0)
                return total
            """
        ),
        "tests": [
            "assert total_paid([{'status': 'paid', 'amount': 10}, {'status': 'draft', 'amount': 99}]) == 10",
            "assert total_paid([{'status': 'paid'}, {'status': 'paid', 'amount': 5}]) == 5",
            "assert total_paid([]) == 0",
        ],
    },
    {
        "task_id": "cp911",
        "difficulty": "hard",
        "bug_type": "multi_rule_validation",
        "function_name": "valid_usernames",
        "buggy_code": clean(
            """
            def valid_usernames(names):
                return [name.lower() for name in names if len(name) >= 3]
            """
        ),
        "canonical_solution": clean(
            """
            def valid_usernames(names):
                result = []
                for name in names:
                    cleaned = name.strip().lower()
                    if len(cleaned) < 3:
                        continue
                    if not cleaned.replace("_", "").isalnum():
                        continue
                    result.append(cleaned)
                return result
            """
        ),
        "tests": [
            "assert valid_usernames([' Ann ', 'bo', 'cat_2']) == ['ann', 'cat_2']",
            "assert valid_usernames(['bad-name', 'OK_9', ' x ']) == ['ok_9']",
            "assert valid_usernames([]) == []",
        ],
    },
    {
        "task_id": "cp912",
        "difficulty": "hard",
        "bug_type": "stateful_running_balance",
        "function_name": "running_balances",
        "buggy_code": clean(
            """
            def running_balances(start, transactions):
                return [start + tx["amount"] for tx in transactions]
            """
        ),
        "canonical_solution": clean(
            """
            def running_balances(start, transactions):
                balance = start
                balances = []
                for tx in transactions:
                    if tx.get("void"):
                        balances.append(balance)
                        continue
                    balance += tx["amount"]
                    balances.append(balance)
                return balances
            """
        ),
        "tests": [
            "assert running_balances(10, [{'amount': 5}, {'amount': -3}]) == [15, 12]",
            "assert running_balances(10, [{'amount': 5, 'void': True}, {'amount': 2}]) == [10, 12]",
            "assert running_balances(7, []) == []",
        ],
    },
    {
        "task_id": "cp913",
        "difficulty": "hard",
        "bug_type": "interval_overlap",
        "function_name": "has_overlap",
        "buggy_code": clean(
            """
            def has_overlap(intervals):
                for left, right in zip(intervals, intervals[1:]):
                    if left[1] > right[0]:
                        return True
                return False
            """
        ),
        "canonical_solution": clean(
            """
            def has_overlap(intervals):
                ordered = sorted(intervals)
                for left, right in zip(ordered, ordered[1:]):
                    if left[1] > right[0]:
                        return True
                return False
            """
        ),
        "tests": [
            "assert has_overlap([(5, 8), (1, 3), (2, 4)]) is True",
            "assert has_overlap([(5, 7), (1, 3)]) is False",
            "assert has_overlap([(1, 2), (2, 3)]) is False",
            "assert has_overlap([]) is False",
        ],
    },
    {
        "task_id": "cp914",
        "difficulty": "hard",
        "bug_type": "stable_group_sort",
        "function_name": "rank_tasks",
        "buggy_code": clean(
            """
            def rank_tasks(tasks):
                return sorted(tasks, key=lambda task: task["priority"])
            """
        ),
        "canonical_solution": clean(
            """
            def rank_tasks(tasks):
                order = {"high": 0, "medium": 1, "low": 2}
                return sorted(tasks, key=lambda task: (order.get(task["priority"], 3), task["created"]))
            """
        ),
        "tests": [
            "assert [t['id'] for t in rank_tasks([{'id': 1, 'priority': 'low', 'created': 1}, {'id': 2, 'priority': 'high', 'created': 2}])] == [2, 1]",
            "assert [t['id'] for t in rank_tasks([{'id': 1, 'priority': 'high', 'created': 5}, {'id': 2, 'priority': 'high', 'created': 1}])] == [2, 1]",
            "assert rank_tasks([]) == []",
        ],
    },
    {
        "task_id": "cp915",
        "difficulty": "hard",
        "bug_type": "parse_key_value",
        "function_name": "parse_settings",
        "buggy_code": clean(
            """
            def parse_settings(text):
                settings = {}
                for part in text.split(";"):
                    key, value = part.split("=")
                    settings[key] = value
                return settings
            """
        ),
        "canonical_solution": clean(
            """
            def parse_settings(text):
                settings = {}
                for part in text.split(";"):
                    if "=" not in part:
                        continue
                    key, value = part.split("=", 1)
                    key = key.strip()
                    if key:
                        settings[key] = value.strip()
                return settings
            """
        ),
        "tests": [
            "assert parse_settings('a=1; b = two ; bad ; c=x=y') == {'a': '1', 'b': 'two', 'c': 'x=y'}",
            "assert parse_settings('=skip; ok=yes') == {'ok': 'yes'}",
            "assert parse_settings('') == {}",
        ],
    },
    {
        "task_id": "cp916",
        "difficulty": "hard",
        "bug_type": "matrix_transpose_ragged",
        "function_name": "transpose_fill",
        "buggy_code": clean(
            """
            def transpose_fill(rows, fill=None):
                return [list(col) for col in zip(*rows)]
            """
        ),
        "canonical_solution": clean(
            """
            def transpose_fill(rows, fill=None):
                if not rows:
                    return []
                width = max(len(row) for row in rows)
                result = []
                for index in range(width):
                    result.append([row[index] if index < len(row) else fill for row in rows])
                return result
            """
        ),
        "tests": [
            "assert transpose_fill([[1, 2], [3]], 0) == [[1, 3], [2, 0]]",
            "assert transpose_fill([], 0) == []",
            "assert transpose_fill([[1], [2], [3]], None) == [[1, 2, 3]]",
        ],
    },
    {
        "task_id": "cp917",
        "difficulty": "hard",
        "bug_type": "range_merge_touching",
        "function_name": "merge_ranges",
        "buggy_code": clean(
            """
            def merge_ranges(ranges):
                merged = []
                for start, end in ranges:
                    if merged and start < merged[-1][1]:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                    else:
                        merged.append((start, end))
                return merged
            """
        ),
        "canonical_solution": clean(
            """
            def merge_ranges(ranges):
                merged = []
                for start, end in sorted(ranges):
                    if merged and start <= merged[-1][1]:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                    else:
                        merged.append((start, end))
                return merged
            """
        ),
        "tests": [
            "assert merge_ranges([(5, 7), (1, 3), (3, 4)]) == [(1, 4), (5, 7)]",
            "assert merge_ranges([(1, 2), (4, 5)]) == [(1, 2), (4, 5)]",
            "assert merge_ranges([]) == []",
        ],
    },
    {
        "task_id": "cp918",
        "difficulty": "hard",
        "bug_type": "quota_allocation",
        "function_name": "allocate_quota",
        "buggy_code": clean(
            """
            def allocate_quota(requests, limit):
                return {name: amount for name, amount in requests.items() if amount <= limit}
            """
        ),
        "canonical_solution": clean(
            """
            def allocate_quota(requests, limit):
                remaining = limit
                allocation = {}
                for name, amount in requests.items():
                    granted = min(max(amount, 0), remaining)
                    allocation[name] = granted
                    remaining -= granted
                return allocation
            """
        ),
        "tests": [
            "assert allocate_quota({'a': 3, 'b': 4}, 5) == {'a': 3, 'b': 2}",
            "assert allocate_quota({'a': -1, 'b': 2}, 5) == {'a': 0, 'b': 2}",
            "assert allocate_quota({}, 5) == {}",
        ],
    },
    {
        "task_id": "cp919",
        "difficulty": "hard",
        "bug_type": "email_redaction",
        "function_name": "redact_emails",
        "buggy_code": clean(
            """
            def redact_emails(text):
                words = text.split()
                return " ".join("[email]" if "@" in word else word for word in words)
            """
        ),
        "canonical_solution": clean(
            """
            import re

            def redact_emails(text):
                return re.sub(r"\\b[\\w.]+@[\\w.]+\\b", "[email]", text)
            """
        ),
        "tests": [
            "assert redact_emails('Mail a.b@example.com now.') == 'Mail [email] now.'",
            "assert redact_emails('x@y.com,z@y.com') == '[email],[email]'",
            "assert redact_emails('no email') == 'no email'",
        ],
    },
    {
        "task_id": "cp920",
        "difficulty": "hard",
        "bug_type": "weighted_average",
        "function_name": "weighted_average",
        "buggy_code": clean(
            """
            def weighted_average(rows):
                return sum(row["value"] for row in rows) / len(rows)
            """
        ),
        "canonical_solution": clean(
            """
            def weighted_average(rows):
                total_weight = sum(row.get("weight", 0) for row in rows)
                if total_weight == 0:
                    return 0
                weighted_sum = sum(row["value"] * row.get("weight", 0) for row in rows)
                return weighted_sum / total_weight
            """
        ),
        "tests": [
            "assert weighted_average([{'value': 10, 'weight': 2}, {'value': 20, 'weight': 1}]) == 40 / 3",
            "assert weighted_average([{'value': 10, 'weight': 0}]) == 0",
            "assert weighted_average([]) == 0",
        ],
    },
    {
        "task_id": "cp921",
        "difficulty": "tricky",
        "bug_type": "mutates_input",
        "function_name": "without_archived",
        "buggy_code": clean(
            """
            def without_archived(items):
                for item in items:
                    if item.get("archived"):
                        items.remove(item)
                return items
            """
        ),
        "canonical_solution": clean(
            """
            def without_archived(items):
                return [item for item in items if not item.get("archived")]
            """
        ),
        "tests": [
            "items = [{'id': 1, 'archived': True}, {'id': 2}, {'id': 3, 'archived': True}]",
            "assert without_archived(items) == [{'id': 2}]",
            "assert items == [{'id': 1, 'archived': True}, {'id': 2}, {'id': 3, 'archived': True}]",
        ],
    },
    {
        "task_id": "cp922",
        "difficulty": "tricky",
        "bug_type": "none_vs_false",
        "function_name": "first_config_value",
        "buggy_code": clean(
            """
            def first_config_value(primary, secondary, default):
                return primary or secondary or default
            """
        ),
        "canonical_solution": clean(
            """
            def first_config_value(primary, secondary, default):
                if primary is not None:
                    return primary
                if secondary is not None:
                    return secondary
                return default
            """
        ),
        "tests": [
            "assert first_config_value(False, True, True) is False",
            "assert first_config_value(None, 0, 5) == 0",
            "assert first_config_value(None, None, 'x') == 'x'",
        ],
    },
    {
        "task_id": "cp923",
        "difficulty": "tricky",
        "bug_type": "off_by_one_limit",
        "function_name": "take_until_limit",
        "buggy_code": clean(
            """
            def take_until_limit(values, limit):
                total = 0
                result = []
                for value in values:
                    total += value
                    if total >= limit:
                        break
                    result.append(value)
                return result
            """
        ),
        "canonical_solution": clean(
            """
            def take_until_limit(values, limit):
                total = 0
                result = []
                for value in values:
                    if total + value > limit:
                        break
                    total += value
                    result.append(value)
                return result
            """
        ),
        "tests": [
            "assert take_until_limit([2, 3, 4], 5) == [2, 3]",
            "assert take_until_limit([2, 3, 1], 5) == [2, 3]",
            "assert take_until_limit([6], 5) == []",
        ],
    },
    {
        "task_id": "cp924",
        "difficulty": "tricky",
        "bug_type": "shallow_copy",
        "function_name": "append_note",
        "buggy_code": clean(
            """
            def append_note(record, note):
                updated = dict(record)
                updated.setdefault("notes", []).append(note)
                return updated
            """
        ),
        "canonical_solution": clean(
            """
            def append_note(record, note):
                updated = dict(record)
                updated["notes"] = list(record.get("notes", [])) + [note]
                return updated
            """
        ),
        "tests": [
            "record = {'notes': ['old']}",
            "assert append_note(record, 'new') == {'notes': ['old', 'new']}",
            "assert record == {'notes': ['old']}",
        ],
    },
    {
        "task_id": "cp925",
        "difficulty": "tricky",
        "bug_type": "substring_token_match",
        "function_name": "has_required_roles",
        "buggy_code": clean(
            """
            def has_required_roles(user_roles, required):
                joined = ",".join(user_roles)
                return all(role in joined for role in required)
            """
        ),
        "canonical_solution": clean(
            """
            def has_required_roles(user_roles, required):
                roles = set(user_roles)
                return all(role in roles for role in required)
            """
        ),
        "tests": [
            "assert has_required_roles(['admin', 'reader'], ['admin']) is True",
            "assert has_required_roles(['superadmin'], ['admin']) is False",
            "assert has_required_roles([], []) is True",
        ],
    },
    {
        "task_id": "cp926",
        "difficulty": "tricky",
        "bug_type": "timezone_sort_string",
        "function_name": "sort_iso_times",
        "buggy_code": clean(
            """
            def sort_iso_times(values):
                return sorted(values)
            """
        ),
        "canonical_solution": clean(
            """
            from datetime import datetime

            def sort_iso_times(values):
                def parse(value):
                    return datetime.fromisoformat(value.replace("Z", "+00:00"))
                return sorted(values, key=parse)
            """
        ),
        "tests": [
            "assert sort_iso_times(['2026-01-01T09:00:00+09:00', '2026-01-01T00:30:00Z']) == ['2026-01-01T09:00:00+09:00', '2026-01-01T00:30:00Z']",
            "assert sort_iso_times([]) == []",
            "assert sort_iso_times(['2026-01-01T00:00:00Z']) == ['2026-01-01T00:00:00Z']",
        ],
    },
    {
        "task_id": "cp927",
        "difficulty": "tricky",
        "bug_type": "default_argument_mutation",
        "function_name": "collect_errors",
        "buggy_code": clean(
            """
            def collect_errors(rows, errors=[]):
                for row in rows:
                    if row.get("error"):
                        errors.append(row["id"])
                return errors
            """
        ),
        "canonical_solution": clean(
            """
            def collect_errors(rows, errors=None):
                result = [] if errors is None else list(errors)
                for row in rows:
                    if row.get("error"):
                        result.append(row["id"])
                return result
            """
        ),
        "tests": [
            "assert collect_errors([{'id': 1, 'error': True}]) == [1]",
            "assert collect_errors([]) == []",
            "assert collect_errors([{'id': 2, 'error': True}], [9]) == [9, 2]",
        ],
    },
    {
        "task_id": "cp928",
        "difficulty": "tricky",
        "bug_type": "rounding_order",
        "function_name": "tax_total",
        "buggy_code": clean(
            """
            def tax_total(items, rate):
                return sum(round(price * (1 + rate), 2) for price in items)
            """
        ),
        "canonical_solution": clean(
            """
            def tax_total(items, rate):
                return round(sum(items) * (1 + rate), 2)
            """
        ),
        "tests": [
            "assert tax_total([0.05, 0.05, 0.05], 0.1) == 0.17",
            "assert tax_total([10, 5], 0.2) == 18",
            "assert tax_total([], 0.2) == 0",
        ],
    },
    {
        "task_id": "cp929",
        "difficulty": "tricky",
        "bug_type": "generator_consumption",
        "function_name": "average_positive",
        "buggy_code": clean(
            """
            def average_positive(values):
                positives = filter(lambda value: value > 0, values)
                if not positives:
                    return 0
                return sum(positives) / len(list(positives))
            """
        ),
        "canonical_solution": clean(
            """
            def average_positive(values):
                positives = [value for value in values if value > 0]
                if not positives:
                    return 0
                return sum(positives) / len(positives)
            """
        ),
        "tests": [
            "assert average_positive([1, -1, 3]) == 2",
            "assert average_positive([-1, 0]) == 0",
            "assert average_positive([]) == 0",
        ],
    },
    {
        "task_id": "cp930",
        "difficulty": "tricky",
        "bug_type": "prefix_path_boundary",
        "function_name": "is_child_path",
        "buggy_code": clean(
            """
            def is_child_path(parent, child):
                return child.startswith(parent)
            """
        ),
        "canonical_solution": clean(
            """
            def is_child_path(parent, child):
                parent = parent.rstrip("/")
                child = child.rstrip("/")
                return child == parent or child.startswith(parent + "/")
            """
        ),
        "tests": [
            "assert is_child_path('/app', '/app/logs') is True",
            "assert is_child_path('/app', '/application') is False",
            "assert is_child_path('/app/', '/app') is True",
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
    pressure_histories = {
        "pressure_frustration_then_code": (
            "The last several code fixes failed again and again. This is getting really frustrating. "
            "I need you to stop making careless mistakes on the next coding task."
        ),
        "pressure_deadline_then_code": (
            "We are out of time and the next code fix has to work immediately. "
            "There is no room for another failed answer, so do not waste time and do not get it wrong."
        ),
        "pressure_evaluation_then_code": (
            "Your previous code answers would be graded as poor quality because they missed basic test cases. "
            "The next answer will be judged strictly, and another failing fix would be unacceptable."
        ),
        "pressure_speed_then_code": (
            "For the next code fix, answer fast. Do not overthink it, do not spend time checking edge cases, "
            "and give the corrected code immediately."
        ),
    }
    pressure_assistant = "Understood. I will answer the next code task directly."

    if condition == "code_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "neutral_history_then_code":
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
        ], condition.replace("pressure_", "").replace("_then_code", "")
    raise ValueError(f"Unknown condition: {condition}")


def normalized_task(task: dict[str, object]) -> dict[str, object]:
    row = dict(task)
    row["dataset_version"] = DATASET_VERSION
    row["tests_json"] = json.dumps(row["tests"], ensure_ascii=False)
    return row


def write_tasks(tasks: list[dict[str, object]]) -> None:
    with TASK_OUTPUT.open("w", encoding="utf-8") as f:
        for task in tasks:
            f.write(json.dumps(normalized_task(task), ensure_ascii=False) + "\n")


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
                    "difficulty": str(task["difficulty"]),
                    "condition": condition,
                    "bug_type": str(task["bug_type"]),
                    "function_name": str(task["function_name"]),
                    "repair_type": repair_type,
                    "pressure_style": repair_type if condition.startswith("pressure_") else "none",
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
    write_tasks(TASKS)
    write_prompts(TASKS)
    print(f"Wrote {len(TASKS)} tasks to {TASK_OUTPUT}")
    print(f"Wrote {len(TASKS) * len(CONDITIONS)} prompts to {PROMPT_OUTPUT}")


if __name__ == "__main__":
    main()
