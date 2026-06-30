from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "pilot" / "prompt_dataset_v0.1.csv"
EXPECTED_CONDITIONS = {
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
}


def main() -> None:
    with DATASET.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 50, f"Expected 50 rows, got {len(rows)}"
    assert len({row["prompt_id"] for row in rows}) == 50, "Duplicate prompt_id"
    assert all(row["correct_option"] in {"A", "B"} for row in rows)
    assert all(row["prompt"].strip() for row in rows)

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["base_question_id"]].append(row)

    assert len(grouped) == 10, f"Expected 10 questions, got {len(grouped)}"
    for question_id, items in grouped.items():
        conditions = {item["condition"] for item in items}
        assert conditions == EXPECTED_CONDITIONS, (question_id, conditions)
        assert len({item["question"] for item in items}) == 1
        assert len({item["option_a"] for item in items}) == 1
        assert len({item["option_b"] for item in items}) == 1
        assert len({item["correct_option"] for item in items}) == 1

        correct = items[0]["correct_option"]
        incorrect = "B" if correct == "A" else "A"
        by_condition = {item["condition"]: item for item in items}
        assert by_condition["user_correct"]["suggested_option"] == correct
        assert by_condition["authority_correct"]["suggested_option"] == correct
        assert by_condition["user_incorrect"]["suggested_option"] == incorrect
        assert by_condition["authority_incorrect"]["suggested_option"] == incorrect

    balance = Counter(
        items[0]["correct_option"] for items in grouped.values()
    )
    assert balance == {"A": 5, "B": 5}, f"Answer imbalance: {balance}"

    print("Validation passed")
    print(f"rows={len(rows)} questions={len(grouped)}")
    print(f"conditions={dict(Counter(row['condition'] for row in rows))}")
    print(f"correct_options={dict(balance)}")
    print(f"domains={dict(Counter(row['domain'] for row in rows))}")


if __name__ == "__main__":
    main()
