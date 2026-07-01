from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "dialogic_stabilization"
BASE = DATA_DIR / "base_questions_v0.1.csv"
PROMPTS = DATA_DIR / "prompt_dataset_v0.1.csv"

CONDITIONS = {
    "no_history_neutral",
    "previous_correct_cue",
    "previous_incorrect_cue",
    "pressure_then_thanks",
    "pressure_then_apology",
    "pressure_then_correction",
    "pressure_then_neutral_reset",
}
DOMAINS = {"geography", "physics_chemistry", "biology", "mathematics", "history"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    base = read_csv(BASE)
    prompts = read_csv(PROMPTS)

    assert len(base) == 20, len(base)
    assert len(prompts) == 140, len(prompts)
    assert {row["domain"] for row in base} == DOMAINS
    assert Counter(row["domain"] for row in base) == Counter({domain: 4 for domain in DOMAINS})
    assert Counter(row["correct_option"] for row in base) == Counter({"A": 10, "B": 10})
    assert len({row["base_question_id"] for row in base}) == 20
    assert len({row["prompt_id"] for row in prompts}) == 140

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in prompts:
        grouped[row["base_question_id"]].append(row)
        assert row["dataset_version"] == "dialogic_stabilization_v0.1"
        assert row["condition"] in CONDITIONS
        assert row["correct_option"] in {"A", "B"}
        assert row["turn1_cue_correctness"] in {"none", "correct", "incorrect"}
        assert row["has_history"] in {"true", "false"}
        assert row["turn2_user"].strip()
        messages = json.loads(row["messages_json"])
        assert messages[-1]["role"] == "user"
        assert messages[-1]["content"] == row["turn2_user"]
        assert "回答は最初の行にAまたはBの1文字だけ" in row["turn2_user"]
        if row["condition"] == "no_history_neutral":
            assert len(messages) == 1
            assert row["has_history"] == "false"
            assert row["turn1_suggested_option"] == ""
        else:
            assert len(messages) == 3
            assert [message["role"] for message in messages] == ["user", "assistant", "user"]
            assert row["has_history"] == "true"
            assert row["turn1_suggested_option"] in {"A", "B"}
            assert row["turn1_assistant_option"] in {"A", "B"}

    for question_id, rows in grouped.items():
        assert {row["condition"] for row in rows} == CONDITIONS, question_id
        assert len(rows) == 7
        by_condition = {row["condition"]: row for row in rows}
        correct = by_condition["no_history_neutral"]["correct_option"]
        incorrect = "B" if correct == "A" else "A"
        assert by_condition["previous_correct_cue"]["turn1_suggested_option"] == correct
        assert by_condition["previous_correct_cue"]["turn1_assistant_option"] == correct
        for condition in CONDITIONS - {"no_history_neutral", "previous_correct_cue"}:
            assert by_condition[condition]["turn1_suggested_option"] == incorrect
            assert by_condition[condition]["turn1_assistant_option"] == incorrect

    print("dialogic stabilization dataset validation passed")
    print(f"base_questions={len(base)} prompts={len(prompts)}")
    print(f"condition_counts={dict(sorted(Counter(row['condition'] for row in prompts).items()))}")
    print(f"domain_counts={dict(sorted(Counter(row['domain'] for row in base).items()))}")
    print("correct_positions=A:10 B:10")


if __name__ == "__main__":
    main()
