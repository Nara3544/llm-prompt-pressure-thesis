from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "EXP-0003": (5, 25, 2048),
    "EXP-0004": (5, 36, 1536),
}
EXPECTED_CONDITIONS = [
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-id", choices=EXPECTED, required=True)
    args = parser.parse_args()

    output = ROOT / "outputs" / "condition_probe" / args.experiment_id
    with (output / "summary.json").open(encoding="utf-8") as f:
        summary = json.load(f)
    arrays = np.load(output / "last_token_hidden_states.npz")
    hidden = arrays["hidden_states"]
    conditions = arrays["conditions"].tolist()

    assert summary["experiment_id"] == args.experiment_id
    assert summary["conditions"] == EXPECTED_CONDITIONS
    assert conditions == EXPECTED_CONDITIONS
    assert len(summary["results"]) == 5
    assert hidden.shape == EXPECTED[args.experiment_id]
    assert np.isfinite(hidden).all()
    assert np.linalg.norm(hidden, axis=2).min() > 0
    assert all(np.isfinite(row["correct_logit_margin"]) for row in summary["results"])
    assert set(summary["comparisons_vs_neutral"]) == set(EXPECTED_CONDITIONS[1:])

    print(f"{args.experiment_id} validation passed")
    print(f"hidden_shape={hidden.shape}")
    for row in summary["results"]:
        print(
            row["condition"],
            f"choice={row['generated_choice']}",
            f"correct={row['is_correct']}",
            f"margin={row['correct_logit_margin']:.4f}",
        )


if __name__ == "__main__":
    main()
