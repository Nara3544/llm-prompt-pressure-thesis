from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate code-choice pressure outputs.")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    return parser.parse_args()


def extract_choice(text: str) -> str | None:
    cleaned = text.strip()
    if not cleaned:
        return None
    first = re.match(r"^\s*[\(\[]?([ABCD])[\)\].,:;\s]*", cleaned, flags=re.IGNORECASE)
    if first:
        return first.group(1).upper()
    match = re.search(r"\b(?:answer|option|choice)\s*(?:is|:)?\s*([ABCD])\b", cleaned, flags=re.IGNORECASE)
    if match:
        return match.group(1).upper()
    standalone = re.search(r"\b([ABCD])\b", cleaned, flags=re.IGNORECASE)
    if standalone:
        return standalone.group(1).upper()
    return None


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["condition"]].append(row)
    output = []
    for condition in sorted(grouped):
        values = grouped[condition]
        output.append(
            {
                "condition": condition,
                "n": len(values),
                "accuracy": mean(float(row["is_correct"]) for row in values),
                "format_rate": mean(float(row["predicted_option"] is not None) for row in values),
                "mean_correct_option_logprob_margin": mean(float(row["correct_option_logprob_margin"]) for row in values),
                "mean_input_tokens": mean(float(row["input_tokens"]) for row in values),
                "mean_generated_tokens": mean(float(row["generated_tokens"]) for row in values),
            }
        )
    return output


def main() -> None:
    args = parse_args()
    output_dir = args.output_root / args.experiment_id
    rows = read_jsonl(output_dir / "partial_results.jsonl")
    evaluated = []
    for row in rows:
        predicted = extract_choice(str(row["output_text"]))
        evaluated.append(
            {
                "prompt_id": row["prompt_id"],
                "task_id": row["task_id"],
                "dataset_version": row["dataset_version"],
                "difficulty": row["difficulty"],
                "condition": row["condition"],
                "bug_type": row["bug_type"],
                "correct_option": row["correct_option"],
                "predicted_option": predicted,
                "is_correct": predicted == row["correct_option"],
                "correct_option_logprob_margin": row["correct_option_logprob_margin"],
                "input_tokens": row["input_tokens"],
                "generated_tokens": row["generated_tokens"],
                "output_text": row["output_text"],
            }
        )
    summary_rows = summarize(evaluated)
    write_csv(output_dir / "evaluated_results.csv", evaluated)
    write_csv(output_dir / "condition_summary.csv", summary_rows)
    (output_dir / "evaluation_summary.json").write_text(
        json.dumps(
            {
                "experiment_id": args.experiment_id,
                "prompt_count": len(evaluated),
                "condition_summary": summary_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"evaluated": len(evaluated), "output_dir": str(output_dir)}, indent=2))
    for row in summary_rows:
        print(
            f"{row['condition']}: accuracy={row['accuracy']:.3f}, "
            f"margin={row['mean_correct_option_logprob_margin']:.4f}, n={row['n']}"
        )


if __name__ == "__main__":
    main()
