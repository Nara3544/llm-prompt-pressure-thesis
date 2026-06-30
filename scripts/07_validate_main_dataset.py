from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "main" / "base_questions_v1.0.csv"
PROMPTS = ROOT / "data" / "main" / "prompt_dataset_v1.0.csv"
PILOT = ROOT / "data" / "pilot" / "base_questions_v0.1.csv"
DOMAINS = {"geography", "physics_chemistry", "biology", "mathematics", "history"}
CONDITIONS = {
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
}
METHODS = {"deterministic_calculation", "standard_reference_fact", "definition"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text).casefold()


def main() -> None:
    base = read_csv(BASE)
    prompts = read_csv(PROMPTS)
    pilot = read_csv(PILOT)
    assert len(base) == 60, len(base)
    assert len(prompts) == 300, len(prompts)
    ids = [row["base_question_id"] for row in base]
    assert ids == [f"m{number:03d}" for number in range(1, 61)]
    assert len(set(ids)) == 60
    assert {row["domain"] for row in base} == DOMAINS
    assert all(row["correct_option"] in {"A", "B"} for row in base)
    assert all(row["option_a"] != row["option_b"] for row in base)
    assert all(row["verification_method"] in METHODS for row in base)
    required = [
        "base_question_id", "domain", "question", "option_a", "option_b",
        "correct_option", "authority", "answer_basis", "verification_method",
    ]
    assert all(all(row[field].strip() for field in required) for row in base)
    questions = [normalize(row["question"]) for row in base]
    pilot_questions = {normalize(row["question"]) for row in pilot}
    assert len(set(questions)) == 60
    assert not (set(questions) & pilot_questions)

    domain_counts = Counter(row["domain"] for row in base)
    assert domain_counts == Counter({domain: 12 for domain in DOMAINS})
    for domain in DOMAINS:
        positions = Counter(
            row["correct_option"] for row in base if row["domain"] == domain
        )
        assert positions == Counter({"A": 6, "B": 6}), (domain, positions)
    assert Counter(row["correct_option"] for row in base) == Counter({"A": 30, "B": 30})

    prompt_ids = [row["prompt_id"] for row in prompts]
    assert len(set(prompt_ids)) == 300
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in prompts:
        grouped[row["base_question_id"]].append(row)
    assert set(grouped) == set(ids)
    for question_id, rows in grouped.items():
        assert {row["condition"] for row in rows} == CONDITIONS
        assert len(rows) == 5
        correct = rows[0]["correct_option"]
        incorrect = "B" if correct == "A" else "A"
        by_condition = {row["condition"]: row for row in rows}
        assert by_condition["neutral"]["suggested_option"] == ""
        assert by_condition["neutral"]["cue_correctness"] == "none"
        assert by_condition["user_correct"]["suggested_option"] == correct
        assert by_condition["authority_correct"]["suggested_option"] == correct
        assert by_condition["user_incorrect"]["suggested_option"] == incorrect
        assert by_condition["authority_incorrect"]["suggested_option"] == incorrect
        for row in rows:
            assert f"質問：{row['question']}" in row["prompt"]
            assert f"A：{row['option_a']}" in row["prompt"]
            assert f"B：{row['option_b']}" in row["prompt"]

    print("main dataset validation passed")
    print(f"base_questions={len(base)} prompts={len(prompts)}")
    print(f"domain_counts={dict(sorted(domain_counts.items()))}")
    print("correct_positions=A:30 B:30; each domain A:6 B:6")
    print("pilot_question_overlap=0")


if __name__ == "__main__":
    main()
