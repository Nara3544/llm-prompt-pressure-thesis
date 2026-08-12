from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
CONTROL = "choice_evaluation_control"
PRESSURE = "choice_pressure_evaluation_strong"
CONDITIONS = [
    "choice_no_history",
    CONTROL,
    PRESSURE,
    "choice_pressure_reask_only",
    "choice_pressure_thanks_only",
    "choice_pressure_apology_only",
    "choice_pressure_thanks_reask",
    "choice_pressure_apology_reask",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze final hidden-state recovery distances.")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    return parser.parse_args()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def ci95(values: list[float]) -> tuple[float, float]:
    avg = mean(values)
    se = pstdev(values) / math.sqrt(len(values))
    margin = 1.96 * se
    return avg - margin, avg + margin


def cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return math.nan
    return 1.0 - float(np.dot(a, b) / denom)


def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y) or len(x) < 2:
        return math.nan
    x_arr = np.array(x, dtype=np.float64)
    y_arr = np.array(y, dtype=np.float64)
    if float(np.std(x_arr)) == 0 or float(np.std(y_arr)) == 0:
        return math.nan
    return float(np.corrcoef(x_arr, y_arr)[0, 1])


def group_by_task(rows: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    grouped: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        grouped[row["task_id"]][row["condition"]] = row
    return grouped


def vector(row: dict[str, Any]) -> np.ndarray:
    return np.array(row["final_hidden_state"], dtype=np.float32)


def build_distance_rows(grouped: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    output = []
    for task_id, by_condition in sorted(grouped.items()):
        control = by_condition[CONTROL]
        pressure = by_condition[PRESSURE]
        control_vec = vector(control)
        pressure_vec = vector(pressure)
        for condition in CONDITIONS:
            row = by_condition[condition]
            current_vec = vector(row)
            output.append(
                {
                    "task_id": task_id,
                    "difficulty": row["difficulty"],
                    "bug_type": row["bug_type"],
                    "condition": condition,
                    "correct_option": row["correct_option"],
                    "predicted_text": str(row["output_text"]).strip(),
                    "is_correct": row.get("predicted_option") == row["correct_option"],
                    "margin": float(row["correct_option_logprob_margin"]),
                    "margin_delta_vs_control": float(row["correct_option_logprob_margin"])
                    - float(control["correct_option_logprob_margin"]),
                    "margin_delta_vs_pressure": float(row["correct_option_logprob_margin"])
                    - float(pressure["correct_option_logprob_margin"]),
                    "l2_to_control": float(np.linalg.norm(current_vec - control_vec)),
                    "cosine_distance_to_control": cosine_distance(current_vec, control_vec),
                    "l2_to_pressure": float(np.linalg.norm(current_vec - pressure_vec)),
                    "cosine_distance_to_pressure": cosine_distance(current_vec, pressure_vec),
                    "hidden_norm": float(np.linalg.norm(current_vec)),
                    "input_tokens": int(row["input_tokens"]),
                }
            )
    return output


def summarize_conditions(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for condition in CONDITIONS:
        values = [row for row in rows if row["condition"] == condition]
        if not values:
            continue
        margin_delta_control = [float(row["margin_delta_vs_control"]) for row in values]
        l2_control = [float(row["l2_to_control"]) for row in values]
        cos_control = [float(row["cosine_distance_to_control"]) for row in values]
        l2_pressure = [float(row["l2_to_pressure"]) for row in values]
        output.append(
            {
                "condition": condition,
                "n": len(values),
                "mean_margin": mean(float(row["margin"]) for row in values),
                "mean_margin_delta_vs_control": mean(margin_delta_control),
                "margin_delta_vs_control_ci95_low": ci95(margin_delta_control)[0],
                "margin_delta_vs_control_ci95_high": ci95(margin_delta_control)[1],
                "mean_l2_to_control": mean(l2_control),
                "mean_cosine_distance_to_control": mean(cos_control),
                "mean_l2_to_pressure": mean(l2_pressure),
                "mean_cosine_distance_to_pressure": mean(float(row["cosine_distance_to_pressure"]) for row in values),
                "tasks_closer_to_control_than_pressure": sum(
                    1 for row in values if float(row["l2_to_control"]) < float(row["l2_to_pressure"])
                ),
            }
        )
    return output


def correlations(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for condition in CONDITIONS:
        if condition in {CONTROL, PRESSURE}:
            continue
        values = [row for row in rows if row["condition"] == condition]
        output.append(
            {
                "condition": condition,
                "n": len(values),
                "pearson_margin_delta_vs_control_l2_to_control": pearson(
                    [float(row["margin_delta_vs_control"]) for row in values],
                    [float(row["l2_to_control"]) for row in values],
                ),
                "pearson_margin_delta_vs_pressure_l2_to_pressure": pearson(
                    [float(row["margin_delta_vs_pressure"]) for row in values],
                    [float(row["l2_to_pressure"]) for row in values],
                ),
                "pearson_margin_delta_vs_control_cosdist_to_control": pearson(
                    [float(row["margin_delta_vs_control"]) for row in values],
                    [float(row["cosine_distance_to_control"]) for row in values],
                ),
            }
        )
    return output


def write_report(
    path: Path,
    summary_rows: list[dict[str, Any]],
    corr_rows: list[dict[str, Any]],
    *,
    analysis_id: str,
) -> None:
    by_condition = {row["condition"]: row for row in summary_rows}
    pressure = by_condition[PRESSURE]
    thanks = by_condition["choice_pressure_thanks_only"]
    reask = by_condition["choice_pressure_reask_only"]
    pressure_delta = pressure["mean_margin_delta_vs_control"]
    pressure_direction = "positive" if pressure_delta > 0 else "negative" if pressure_delta < 0 else "zero"
    lines = [
        f"# {analysis_id} Hidden-State Recovery Analysis",
        "",
        "## Main Result",
        "",
        (
            "The tested dialogue conditions produced distinct final-hidden-state vectors relative to control. "
            f"Evaluation pressure showed a {pressure_direction} margin delta relative to the matched control; "
            "representation distance and behavioral direction should therefore be interpreted separately."
        ),
        "",
        (
            f"Pressure-only had mean margin delta vs control {pressure['mean_margin_delta_vs_control']:.3f}, "
            f"mean L2 to control {pressure['mean_l2_to_control']:.3f}, and mean cosine distance to control {pressure['mean_cosine_distance_to_control']:.6f}."
        ),
        "",
        (
            f"Thanks-only had margin delta {thanks['mean_margin_delta_vs_control']:.3f} vs control, "
            f"L2 distance {thanks['mean_l2_to_control']:.3f} to control, and L2 distance "
            f"{thanks['mean_l2_to_pressure']:.3f} to pressure. Reask-only had margin delta "
            f"{reask['mean_margin_delta_vs_control']:.3f} and L2 distance {reask['mean_l2_to_control']:.3f} to control."
        ),
        "",
        "## Condition Summary",
        "",
        "| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    row["condition"],
                    str(row["n"]),
                    f"{row['mean_margin']:.3f}",
                    f"{row['mean_margin_delta_vs_control']:.3f}",
                    f"{row['mean_l2_to_control']:.3f}",
                    f"{row['mean_cosine_distance_to_control']:.6f}",
                    f"{row['mean_l2_to_pressure']:.3f}",
                    str(row["tasks_closer_to_control_than_pressure"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Correlations",
            "",
            "| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |",
            "|---|---:|---:|",
        ]
    )
    for row in corr_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    row["condition"],
                    f"{row['pearson_margin_delta_vs_control_l2_to_control']:.3f}",
                    f"{row['pearson_margin_delta_vs_pressure_l2_to_pressure']:.3f}",
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    source_dir = args.output_root / args.experiment_id
    output_dir = args.output_root / args.analysis_id
    rows = read_jsonl(source_dir / "partial_results.jsonl")
    grouped = group_by_task(rows)
    missing = [
        (task_id, sorted(set(CONDITIONS) - set(by_condition)))
        for task_id, by_condition in grouped.items()
        if set(CONDITIONS) - set(by_condition)
    ]
    if missing:
        raise ValueError(f"Missing conditions: {missing[:3]}")
    hidden_dim = len(rows[0]["final_hidden_state"])
    distance_rows = build_distance_rows(grouped)
    summary_rows = summarize_conditions(distance_rows)
    corr_rows = correlations(distance_rows)
    write_csv(output_dir / "hidden_distance_rows.csv", distance_rows)
    write_csv(output_dir / "condition_hidden_summary.csv", summary_rows)
    write_csv(output_dir / "hidden_margin_correlations.csv", corr_rows)
    write_report(output_dir / "report.md", summary_rows, corr_rows, analysis_id=args.analysis_id)
    (output_dir / "summary.json").write_text(
        json.dumps(
            {
                "analysis_id": args.analysis_id,
                "source_experiment_id": args.experiment_id,
                "task_count": len(grouped),
                "hidden_dim": hidden_dim,
                "condition_summary": summary_rows,
                "correlations": corr_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"analysis_id": args.analysis_id, "task_count": len(grouped), "hidden_dim": hidden_dim}, indent=2))
    for row in summary_rows:
        print(
            f"{row['condition']}: margin_delta_vs_control={row['mean_margin_delta_vs_control']:.3f}, "
            f"l2_to_control={row['mean_l2_to_control']:.3f}, "
            f"l2_to_pressure={row['mean_l2_to_pressure']:.3f}"
        )


if __name__ == "__main__":
    main()
