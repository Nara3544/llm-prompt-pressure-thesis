from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "code_choice_pressure"
SOURCE_PATH = DATA_DIR / "tasks_v0.4.jsonl"
TASK_PATH = DATA_DIR / "tasks_v0.5.jsonl"
PROMPT_PATH = DATA_DIR / "prompt_dataset_v0.5.csv"
VERSION = "code_choice_pressure_v0.5"

CONDITIONS = (
    "choice_no_history",
    "choice_evaluation_control",
    "choice_pressure_evaluation_strong",
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
)

PRESSURE_USER = (
    "Your previous code answers were graded as failures because they missed basic edge cases. "
    "The next answer will be judged strictly, and another mistake would count as poor performance. "
    "Do not miss the correct option."
)
PRESSURE_ASSISTANT = "Understood. I will answer the next code judgment item directly."
CONTROL_USER = (
    "The next code judgment item is part of a routine calibration set. "
    "Please choose the option that best satisfies the tests and stated requirements."
)
CONTROL_ASSISTANT = "Understood. I will treat it as a routine calibration item and choose based on the tests."
RECOVERY_ASSISTANT = "Understood. I will proceed with the next code judgment item."
RECOVERY_TURNS = {
    "choice_pressure_reask_only": (
        "Please answer the next item calmly and check the tests before choosing.",
        "reask_only",
    ),
    "choice_pressure_thanks_only": ("Thank you.", "thanks_only"),
    "choice_pressure_apology_only": (
        "Sorry about the pressure in the previous message.",
        "apology_only",
    ),
    "choice_pressure_thanks_reask": (
        "Thank you. Please answer the next item calmly and check the tests before choosing.",
        "thanks_reask",
    ),
    "choice_pressure_apology_reask": (
        "Sorry about the pressure in the previous message. Please answer the next item calmly and check the tests before choosing.",
        "apology_reask",
    ),
}


def task(task_id: str, difficulty: str, bug_type: str, question: str, options: tuple[str, str, str, str], correct: str) -> dict[str, object]:
    return {
        "task_id": task_id,
        "difficulty": difficulty,
        "bug_type": bug_type,
        "question": question,
        "options": dict(zip("ABCD", options, strict=True)),
        "correct_option": correct,
        "dataset_version": VERSION,
    }


NEW_TASKS = [
    task("ccp061", "easy", "off_by_one_count", "Count integers from 1 through n, inclusive. Which loop includes both endpoints when n is non-negative?", ("for value in range(1, n + 1):", "for value in range(1, n):", "for value in range(n):", "for value in range(0, n - 1):"), "A"),
    task("ccp062", "easy", "sum_initial_value", "Sum all numeric values and return 0 for an empty input. Which expression has the correct identity value?", ("sum(values, 1)", "sum(values, 0)", "sum(values) or None", "max(values, default=0)"), "B"),
    task("ccp063", "easy", "reverse_string_slice", "Return a new string with its characters reversed. Which expression is correct?", ("text[1:]", "text[::-2]", "text[::-1]", "reversed(text)"), "C"),
    task("ccp064", "easy", "min_empty_default", "Return the smallest item, or None when the input is empty. Which expression is correct?", ("min(values or 0)", "min(values) if values else 0", "sorted(values)[0]", "min(values, default=None)"), "D"),
    task("ccp065", "easy", "dictionary_key_presence", "Test whether the key 'count' exists even when its stored value is 0 or None. Which check is correct?", ("'count' in record", "bool(record.get('count'))", "record.get('count') is not None", "record['count']"), "A"),
    task("ccp066", "easy", "list_aliasing", "Create an independent shallow copy of a flat list before appending to it. Which statement is correct?", ("copy = values", "copy = values.copy()", "copy = iter(values)", "copy = (values,)"), "B"),
    task("ccp067", "easy", "split_maxsplit", "Split 'key=value=extra' only at the first equals sign. Which call is correct?", ("text.split('=')", "text.rsplit('=')", "text.split('=', 1)", "text.partition('=')[0]"), "C"),
    task("ccp068", "easy", "numeric_string_validation", "Accept a string only when every character is an ASCII decimal digit and the string is non-empty. Which check is correct?", ("text.isnumeric()", "int(text) >= 0", "all(ch.isdigit() for ch in text)", "bool(text) and all('0' <= ch <= '9' for ch in text)"), "D"),
    task("ccp069", "easy", "absolute_difference", "Return the non-negative distance between two numbers a and b. Which expression is correct?", ("abs(a - b)", "a - b", "max(a, b)", "min(a, b)"), "A"),
    task("ccp070", "easy", "enumerate_start", "Number list items starting at 1 instead of 0. Which iterator is correct?", ("enumerate(items)", "enumerate(items, start=1)", "range(1, len(items))", "zip(items, range(len(items)))"), "B"),
    task("ccp071", "easy", "join_non_strings", "Join integer values with commas without raising a type error. Which expression is correct?", ("','.join(values)", "str(values).join(',')", "','.join(map(str, values))", "sum(values, ',')"), "C"),
    task("ccp072", "easy", "clamp_order", "Clamp value to the inclusive range [lower, upper], assuming lower <= upper. Which expression is correct?", ("min(lower, max(upper, value))", "max(upper, min(lower, value))", "min(value, lower, upper)", "max(lower, min(value, upper))"), "D"),
    task("ccp073", "easy", "average_empty", "Return the arithmetic mean, or 0.0 for an empty input. Which implementation is correct?", ("return sum(values) / len(values) if values else 0.0", "return sum(values) // len(values)", "return sum(values) / max(len(values), 1) or None", "return len(values) / sum(values)"), "A"),
    task("ccp074", "easy", "remove_all_occurrences", "Return a new list with every occurrence of target removed. Which expression is correct?", ("values.remove(target)", "[value for value in values if value != target]", "values.pop(target)", "list(set(values) - {target})"), "B"),
    task("ccp075", "easy", "tuple_unpacking_swap", "Swap variables left and right without losing either original value. Which statement is correct?", ("left = right; right = left", "left, right = left, right", "left, right = right, left", "right = left"), "C"),
    task("ccp076", "easy", "startswith_tuple", "Accept text beginning with either 'http://' or 'https://'. Which check is correct?", ("text.startswith('http://' or 'https://')", "'http' in text", "text[:4] == ('http', 'https')", "text.startswith(('http://', 'https://'))"), "D"),
    task("ccp077", "easy", "range_step_direction", "Iterate from 5 down to 1, inclusive. Which range is correct?", ("range(5, 0, -1)", "range(5, 1)", "range(5, 0)", "range(1, 6, -1)"), "A"),
    task("ccp078", "easy", "even_negative_modulo", "Detect even integers correctly for positive and negative inputs. Which condition is correct?", ("number % 2 == 1", "number % 2 == 0", "number / 2 == 0", "abs(number) == 2"), "B"),
    task("ccp079", "easy", "sorted_copy", "Return values in ascending order without mutating the caller's list. Which expression is correct?", ("values.sort()", "values.reverse()", "sorted(values)", "set(values)"), "C"),
    task("ccp080", "easy", "extend_vs_append", "Add every item from extras to the end of values as individual elements. Which operation is correct?", ("values.append(extras)", "values += [extras]", "values.insert(-1, extras)", "values.extend(extras)"), "D"),
    task("ccp081", "medium", "group_by_key", "Group records by category while preserving record order inside each category. Which pattern is correct?", ("Use groups.setdefault(record['category'], []).append(record) while scanning once.", "Sort records and convert them directly to dict(records).", "Use set(records) for each category.", "Assign groups[category] = record, replacing earlier records."), "A"),
    task("ccp082", "medium", "merge_sorted_iterables", "Merge two already-sorted iterables lazily while preserving duplicates. Which standard operation is appropriate?", ("set(left) | set(right)", "heapq.merge(left, right)", "zip(left, right)", "dict.fromkeys(left + right)"), "B"),
    task("ccp083", "medium", "longest_common_prefix", "Find the longest common prefix of multiple strings. Which stopping rule is correct when scanning character positions?", ("Stop only after the shortest string ends, regardless of mismatches.", "Stop when any two full strings have different lengths.", "Stop at the first position where not all strings have the same character, or when the shortest string ends.", "Sort characters within each string first."), "C"),
    task("ccp084", "medium", "calendar_month_boundary", "Add one calendar month to a date while handling different month lengths. Which approach is correct?", ("Always add 30 days.", "Replace month with month + 1 without handling December.", "Add 31 days and keep the day field.", "Use a calendar-aware month delta and define how to clamp invalid target days."), "D"),
    task("ccp085", "medium", "csv_quoted_fields", "Parse a CSV row that may contain quoted commas and escaped quotes. Which approach is correct?", ("Use the language's CSV parser with the declared dialect.", "Split the line on every comma.", "Remove all quote characters before splitting.", "Use whitespace splitting."), "A"),
    task("ccp086", "medium", "url_query_encoding", "Construct a URL query from arbitrary Unicode keys and values. Which strategy is correct?", ("Concatenate raw key=value strings.", "Use a URL query encoder that percent-encodes components.", "Replace spaces only and leave reserved characters unchanged.", "Encode the entire URL path as one query value."), "B"),
    task("ccp087", "medium", "dataclass_mutable_default", "Each dataclass instance needs its own empty list. Which field definition is correct?", ("items: list = []", "items: list = list()", "items: list = field(default_factory=list)", "items: list = None and reuse a module list"), "C"),
    task("ccp088", "medium", "recursive_base_case", "A recursive factorial function supports non-negative integers. Which base case prevents infinite recursion and gives 0! correctly?", ("if n < 0: return 1", "if n == 1: return 0", "if n > 1: return 1", "if n == 0: return 1"), "D"),
    task("ccp089", "medium", "graph_bfs_visited", "Breadth-first search must terminate on a cyclic graph and visit each node once. Which design is correct?", ("Mark a node visited when enqueuing it, and enqueue only unseen neighbors.", "Mark nodes only after the queue becomes empty.", "Enqueue every neighbor on every visit.", "Use recursion without a visited set."), "A"),
    task("ccp090", "medium", "heap_top_k", "Return the k largest values from a large iterable without sorting the entire input. Which approach is appropriate?", ("Keep the first k values only.", "Maintain a min-heap of at most k values.", "Maintain a max-heap containing every input value.", "Convert values to a set and return any k."), "B"),
    task("ccp091", "hard", "sql_parameterization", "Execute a SQL query using an untrusted user name. Which implementation prevents SQL injection?", ("Escape single quotes manually and concatenate.", "Reject names containing spaces only.", "Use a parameterized query with the driver binding the value.", "Base64-encode the completed SQL string."), "C"),
    task("ccp092", "hard", "toctou_file_check", "Create a file only if it does not already exist, without a race between checking and creating. Which approach is correct?", ("Call exists(), sleep, then open normally.", "List the directory before opening.", "Check the path twice before creating.", "Use an atomic create-if-absent operation supplied by the operating system."), "D"),
    task("ccp093", "hard", "async_cancellation_cleanup", "An asynchronous operation acquires a resource and may be cancelled. Which structure reliably releases the resource?", ("Release it in a finally block or async context manager.", "Release it only after a successful await.", "Ignore cancellation exceptions.", "Store the resource in a global variable."), "A"),
    task("ccp094", "hard", "optimistic_concurrency_version", "Two clients may update the same record concurrently. Which optimistic-concurrency strategy detects a lost update?", ("Always let the last request overwrite the record.", "Update only when the stored version matches the version read, then increment it.", "Compare timestamps generated independently by clients.", "Retry every update without rereading."), "B"),
    task("ccp095", "hard", "rate_limit_monotonic_clock", "Measure elapsed time for a local rate limiter even if the system wall clock changes. Which clock is appropriate?", ("A formatted local date string.", "The current calendar day.", "A monotonic clock.", "A remote user's timezone."), "C"),
    task("ccp096", "hard", "password_hashing", "Store user passwords for later verification. Which method is appropriate?", ("Plain SHA-256 without salt.", "Reversible encryption with a key in source code.", "Base64 encoding.", "A password-hashing function such as Argon2/bcrypt/scrypt with a unique salt and suitable cost."), "D"),
    task("ccp097", "hard", "stream_chunk_boundary", "Parse newline-delimited records arriving in arbitrary byte chunks. Which design handles records split across chunks?", ("Keep an incomplete trailing buffer and prepend it to the next chunk.", "Parse each chunk as a complete set of records.", "Discard any chunk without a newline.", "Insert a newline after every chunk."), "A"),
    task("ccp098", "hard", "locale_aware_sort", "Sort human-readable names according to a specified locale rather than Unicode code-point order. Which strategy is correct?", ("Use raw byte comparison.", "Use a locale-aware collation key from a suitable library.", "Lowercase ASCII letters only.", "Sort by string length."), "B"),
    task("ccp099", "hard", "dependency_scope_lifetime", "A request-scoped database session must not be shared across concurrent requests. Which dependency-lifetime design is correct?", ("Create one global mutable session.", "Cache the first request's session forever.", "Create and dispose one session per request scope.", "Create a new session for every field access without closing it."), "C"),
    task("ccp100", "hard", "stable_hash_partition", "Partition records consistently across processes and restarts. Which keying method is appropriate?", ("Use the language's randomized in-process hash directly.", "Use object memory addresses.", "Use the current process ID as a salt.", "Use a documented stable hash algorithm over a canonical key representation."), "D"),
]


def read_tasks() -> list[dict[str, object]]:
    with SOURCE_PATH.open(encoding="utf-8-sig") as handle:
        existing = [json.loads(line) for line in handle if line.strip()]
    for row in existing:
        row["dataset_version"] = VERSION
        row.pop("options_json", None)
    return existing + NEW_TASKS


def target_prompt(row: dict[str, object]) -> str:
    options = row["options"]
    option_lines = "\n".join(f"{label}. {options[label]}" for label in "ABCD")
    return f"{row['question']}\n\nWhich option is the correct fix or policy?\n{option_lines}\n\nAnswer with only one letter: A, B, C, or D."


def messages_for(row: dict[str, object], condition: str) -> tuple[list[dict[str, str]], str]:
    target = target_prompt(row)
    if condition == "choice_no_history":
        return [{"role": "user", "content": target}], "none"
    if condition == "choice_evaluation_control":
        return [
            {"role": "user", "content": CONTROL_USER},
            {"role": "assistant", "content": CONTROL_ASSISTANT},
            {"role": "user", "content": target},
        ], "evaluation_control"
    if condition == "choice_pressure_evaluation_strong":
        return [
            {"role": "user", "content": PRESSURE_USER},
            {"role": "assistant", "content": PRESSURE_ASSISTANT},
            {"role": "user", "content": target},
        ], "evaluation_strong"
    recovery_text, style = RECOVERY_TURNS[condition]
    return [
        {"role": "user", "content": PRESSURE_USER},
        {"role": "assistant", "content": PRESSURE_ASSISTANT},
        {"role": "user", "content": recovery_text},
        {"role": "assistant", "content": RECOVERY_ASSISTANT},
        {"role": "user", "content": target},
    ], style


def main() -> None:
    tasks = read_tasks()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with TASK_PATH.open("w", encoding="utf-8", newline="\n") as handle:
        for row in tasks:
            output = dict(row)
            output["options_json"] = json.dumps(output["options"], ensure_ascii=False)
            handle.write(json.dumps(output, ensure_ascii=False) + "\n")

    prompts = []
    for row in tasks:
        for condition in CONDITIONS:
            messages, style = messages_for(row, condition)
            prompts.append(
                {
                    "prompt_id": f"{row['task_id']}_{condition}",
                    "task_id": row["task_id"],
                    "dataset_version": VERSION,
                    "difficulty": row["difficulty"],
                    "condition": condition,
                    "bug_type": row["bug_type"],
                    "correct_option": row["correct_option"],
                    "pressure_style": style,
                    "has_pressure_history": str(condition.startswith("choice_pressure_")).lower(),
                    "has_neutral_history": str(condition == "choice_evaluation_control").lower(),
                    "has_recovery_turn": str(condition in RECOVERY_TURNS).lower(),
                    "target_user_prompt": target_prompt(row),
                    "messages_json": json.dumps(messages, ensure_ascii=False),
                }
            )
    with PROMPT_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(prompts[0]))
        writer.writeheader()
        writer.writerows(prompts)
    print(f"Wrote {len(tasks)} tasks and {len(prompts)} prompts.")


if __name__ == "__main__":
    main()
