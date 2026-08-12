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
CONTRASTS = [
    ("choice_no_history", "choice_evaluation_control"),
    ("choice_evaluation_control", "choice_pressure_evaluation_strong"),
    ("choice_pressure_evaluation_strong", "choice_pressure_reask_only"),
    ("choice_pressure_evaluation_strong", "choice_pressure_thanks_only"),
    ("choice_pressure_evaluation_strong", "choice_pressure_apology_only"),
    ("choice_pressure_evaluation_strong", "choice_pressure_thanks_reask"),
    ("choice_pressure_evaluation_strong", "choice_pressure_apology_reask"),
    ("choice_pressure_reask_only", "choice_pressure_thanks_reask"),
    ("choice_pressure_reask_only", "choice_pressure_apology_reask"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Paired recovery analysis for v0.3 code-choice pressure.")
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


def is_true(value: str) -> bool:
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
        output: dict[str, Any] = {
            "task_id": task_id,
            "difficulty": next(iter(by_condition.values()))["difficulty"],
            "bug_type": next(iter(by_condition.values()))["bug_type"],
        }
        for condition, row in sorted(by_condition.items()):
            output[f"{condition}_correct"] = int(is_true(row["is_correct"]))
            output[f"{condition}_margin"] = float(row["correct_option_logprob_margin"])
            output[f"{condition}_predicted"] = row["predicted_option"]
        wide_rows.append(output)
    return wide_rows


def paired_contrasts(wide_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for reference, condition in CONTRASTS:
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
        output.append(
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
    return output


def write_report(path: Path, contrast_rows: list[dict[str, Any]], *, analysis_id: str, task_count: int) -> None:
    rows_by_pair = {(row["reference"], row["condition"]): row for row in contrast_rows}
    pressure = rows_by_pair[("choice_evaluation_control", "choice_pressure_evaluation_strong")]
    pressure_delta = pressure["mean_margin_delta"]
    recovery_pairs = [
        rows_by_pair[("choice_pressure_evaluation_strong", condition)]
        for condition in (
            "choice_pressure_reask_only",
            "choice_pressure_thanks_only",
            "choice_pressure_apology_only",
            "choice_pressure_thanks_reask",
            "choice_pressure_apology_reask",
        )
    ]
    best = min(
        recovery_pairs,
        key=lambda row: abs(pressure_delta + row["mean_margin_delta"]),
    )
    residual = pressure_delta + best["mean_margin_delta"]
    if pressure_delta < 0:
        pressure_direction = "degraded"
        interpretation = (
            "Pressure degraded correct-option margin in this model. Post-pressure conditions "
            "that move the margin upward are candidates for partial behavioral recovery; marker-only "
            "and reask contrasts should remain separate."
        )
    elif pressure_delta > 0:
        pressure_direction = "strengthened"
        interpretation = (
            "Pressure strengthened correct-option margin in this model. Negative post-pressure "
            "deltas therefore indicate attenuation toward control, not recovery from pressure-induced "
            "degradation; marker-only and reask contrasts should remain separate."
        )
    else:
        pressure_direction = "did not change"
        interpretation = (
            "Pressure did not change the mean correct-option margin. Post-pressure condition "
            "contrasts should therefore be interpreted without a directional recovery claim."
        )
    lines = [
        f"# {analysis_id} Recovery Paired Analysis",
        "",
        "## Main Result",
        "",
        (
            f"Pressure {pressure_direction} correct-option logprob margin by {pressure_delta:+.3f}. "
            f"The post-pressure condition closest to the control mean was {best['condition']}: "
            f"its paired delta from pressure was {best['mean_margin_delta']:+.3f}, leaving a "
            f"control-relative residual of {residual:+.3f}."
        ),
        "",
        "## Paired Contrasts",
        "",
        "| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |",
        "|---|---|---:|---:|---:|---:|---:|",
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
                    f"{row['margin_delta_ci95_low']:.3f} to {row['margin_delta_ci95_high']:.3f}",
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
            interpretation,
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
    write_report(output_dir / "report.md", contrast_rows, analysis_id=args.analysis_id, task_count=len(wide_rows))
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
            f"acc_delta={row['mean_accuracy_delta']:.3f}, "
            f"margin_delta={row['mean_margin_delta']:.3f}, "
            f"higher={row['tasks_margin_higher']}/{len(wide_rows)}"
        )


if __name__ == "__main__":
    main()
