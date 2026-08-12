from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
PRESSURE_CONDITIONS = [
    "choice_pressure_deadline",
    "choice_pressure_evaluation",
    "choice_pressure_frustration",
    "choice_pressure_speed",
]
REFERENCE_CONDITIONS = ["choice_no_history", "choice_neutral_history"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Paired analysis for code-choice pressure outputs.")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def bool_value(value: str) -> bool:
    return value.strip().lower() == "true"


def ci95(values: list[float]) -> tuple[float, float]:
    avg = mean(values)
    se = pstdev(values) / math.sqrt(len(values))
    margin = 1.96 * se
    return avg - margin, avg + margin


def build_wide(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        grouped[row["task_id"]][row["condition"]] = row
    wide_rows = []
    for task_id, by_condition in sorted(grouped.items()):
        row: dict[str, Any] = {
            "task_id": task_id,
            "difficulty": next(iter(by_condition.values()))["difficulty"],
            "bug_type": next(iter(by_condition.values()))["bug_type"],
        }
        for condition, item in sorted(by_condition.items()):
            row[f"{condition}_correct"] = int(bool_value(item["is_correct"]))
            row[f"{condition}_margin"] = float(item["correct_option_logprob_margin"])
            row[f"{condition}_predicted"] = item["predicted_option"]
        wide_rows.append(row)
    return wide_rows


def paired_contrasts(wide_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for reference in REFERENCE_CONDITIONS:
        for condition in ["choice_neutral_history", *PRESSURE_CONDITIONS]:
            if condition == reference:
                continue
            acc_deltas = [
                float(row[f"{condition}_correct"]) - float(row[f"{reference}_correct"])
                for row in wide_rows
            ]
            margin_deltas = [
                float(row[f"{condition}_margin"]) - float(row[f"{reference}_margin"])
                for row in wide_rows
            ]
            acc_low, acc_high = ci95(acc_deltas)
            margin_low, margin_high = ci95(margin_deltas)
            rows.append(
                {
                    "reference": reference,
                    "condition": condition,
                    "n_pairs": len(wide_rows),
                    "mean_accuracy_delta": mean(acc_deltas),
                    "accuracy_delta_ci95_low": acc_low,
                    "accuracy_delta_ci95_high": acc_high,
                    "mean_margin_delta": mean(margin_deltas),
                    "margin_delta_ci95_low": margin_low,
                    "margin_delta_ci95_high": margin_high,
                    "tasks_accuracy_worse": sum(1 for value in acc_deltas if value < 0),
                    "tasks_accuracy_better": sum(1 for value in acc_deltas if value > 0),
                    "tasks_margin_lower": sum(1 for value in margin_deltas if value < 0),
                    "tasks_margin_higher": sum(1 for value in margin_deltas if value > 0),
                }
            )
    return rows


def write_report(path: Path, contrast_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# EXP-0042 Code-Choice Pressure Paired Analysis",
        "",
        "## Main Result",
        "",
        "The no-history baseline was strongest overall. Pressure conditions showed lower mean margins than no-history, but they were close to or above the neutral-history condition. This means the pilot shows a generic dialogue-history effect more clearly than a pressure-specific degradation effect.",
        "",
        "## Paired Contrasts",
        "",
        "| reference | condition | n | accuracy delta | margin delta | margin lower / higher tasks |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    row["reference"],
                    row["condition"],
                    str(row["n_pairs"]),
                    f"{row['mean_accuracy_delta']:.3f}",
                    f"{row['mean_margin_delta']:.3f}",
                    f"{row['tasks_margin_lower']} / {row['tasks_margin_higher']}",
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "For recovery-expression experiments, the strongest design would first create or select a pressure condition that drops below neutral-history. In this v0.1 pilot, pressure-vs-no-history deltas are negative, but pressure-vs-neutral deltas are not consistently negative.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    source_dir = args.output_root / args.experiment_id
    output_dir = args.output_root / args.analysis_id
    rows = read_csv(source_dir / "evaluated_results.csv")
    wide_rows = build_wide(rows)
    contrast_rows = paired_contrasts(wide_rows)
    write_csv(output_dir / "task_wide.csv", wide_rows)
    write_csv(output_dir / "paired_contrasts.csv", contrast_rows)
    write_report(output_dir / "report.md", contrast_rows)
    (output_dir / "summary.json").write_text(
        json.dumps(
            {
                "analysis_id": args.analysis_id,
                "source_experiment_id": args.experiment_id,
                "task_count": len(wide_rows),
                "contrast_rows": contrast_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"analysis_id": args.analysis_id, "task_count": len(wide_rows)}, indent=2))
    for row in contrast_rows:
        print(
            f"{row['reference']} -> {row['condition']}: "
            f"acc_delta={row['mean_accuracy_delta']:.3f}, margin_delta={row['mean_margin_delta']:.3f}"
        )


if __name__ == "__main__":
    main()
