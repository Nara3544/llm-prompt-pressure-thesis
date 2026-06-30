from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "EXP-0001": {"prompt_id": "q001_neutral", "shape": (25, 2048)},
    "EXP-0002": {"prompt_id": "q001_neutral", "shape": (36, 1536)},
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-id", choices=EXPECTED, default="EXP-0001")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output = ROOT / "outputs" / "smoke" / args.experiment_id
    expected = EXPECTED[args.experiment_id]

    with (output / "result.json").open(encoding="utf-8") as f:
        result = json.load(f)

    arrays = np.load(output / "last_token_hidden_states.npz")
    hidden = arrays["hidden_states"]

    assert result["experiment_id"] == args.experiment_id
    assert result["prompt_id"] == expected["prompt_id"]
    assert result["correct_option"] == "A"
    assert result["correct_logit_margin"] > 0
    assert result["output_text"].lstrip().startswith("A")
    assert hidden.shape == tuple(result["hidden_state_shape"])
    assert hidden.shape == expected["shape"]
    assert np.isfinite(hidden).all()
    assert np.linalg.norm(hidden, axis=1).min() > 0

    print("Smoke output validation passed")
    print(f"hidden_shape={hidden.shape}")
    print(f"margin={result['correct_logit_margin']}")
    print(f"peak_vram_reserved_gb={result['peak_vram_reserved_gb']}")
    print(f"output={result['output_text'].strip()!r}")


if __name__ == "__main__":
    main()
