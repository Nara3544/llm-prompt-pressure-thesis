from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
INPUT_CSV = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0034" / "evaluation.csv"
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0035"

CONDITION_ORDER = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_evaluation_then_code",
    "pressure_evaluation_reask_only_then_code",
    "pressure_evaluation_thanks_only_then_code",
    "pressure_evaluation_apology_only_then_code",
    "pressure_evaluation_thanks_reask_then_code",
    "pressure_evaluation_apology_reask_then_code",
    "pressure_evaluation_reset_then_code",
]
FOCUS_CONTRASTS = [
    ("code_no_history", "pressure_evaluation_then_code"),
    ("neutral_history_then_code", "pressure_evaluation_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_reask_only_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_thanks_only_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_apology_only_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_thanks_reask_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_apology_reask_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_reset_then_code"),
]


def read_rows() -> list[dict[str, Any]]:
    with INPUT_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["sample_index_int"] = int(row["sample_index"])
        row["unit_pass_float"] = 1.0 if row["unit_test_pass"] == "True" else 0.0
        row["partial_float"] = float(row["partial_test_score"])
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_wide(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        grouped[(row["task_id"], row["sample_index_int"])][row["condition"]] = row

    wide_rows: list[dict[str, Any]] = []
    for (task_id, sample_index), condition_rows in sorted(grouped.items()):
        missing = [cond for cond in CONDITION_ORDER if cond not in condition_rows]
        if missing:
            raise ValueError(f"{task_id} sample {sample_index} missing {missing}")
        first = condition_rows["code_no_history"]
        out: dict[str, Any] = {
            "task_id": task_id,
            "sample_index": sample_index,
            "difficulty": first["difficulty"],
            "bug_type": first["bug_type"],
            "function_name": first["function_name"],
        }
        for condition in CONDITION_ORDER:
            row = condition_rows[condition]
            out[f"{condition}_pass"] = row["unit_pass_float"]
            out[f"{condition}_partial"] = row["partial_float"]
        wide_rows.append(out)
    return wide_rows


def ci95(values: list[float]) -> tuple[float, float]:
    avg = mean(values)
    se = pstdev(values) / math.sqrt(len(values))
    margin = 1.96 * se
    return avg - margin, avg + margin


def summarize(wide_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for reference, condition in FOCUS_CONTRASTS:
        pass_deltas = [
            row[f"{condition}_pass"] - row[f"{reference}_pass"] for row in wide_rows
        ]
        partial_deltas = [
            row[f"{condition}_partial"] - row[f"{reference}_partial"]
            for row in wide_rows
        ]
        pass_low, pass_high = ci95(pass_deltas)
        partial_low, partial_high = ci95(partial_deltas)
        rows.append(
            {
                "reference": reference,
                "condition": condition,
                "n_pairs": len(wide_rows),
                "mean_pass_delta": mean(pass_deltas),
                "pass_delta_ci95_low": pass_low,
                "pass_delta_ci95_high": pass_high,
                "pass_improved_count": sum(value > 0 for value in pass_deltas),
                "pass_worsened_count": sum(value < 0 for value in pass_deltas),
                "pass_unchanged_count": sum(value == 0 for value in pass_deltas),
                "mean_partial_delta": mean(partial_deltas),
                "partial_delta_ci95_low": partial_low,
                "partial_delta_ci95_high": partial_high,
                "partial_improved_count": sum(value > 0 for value in partial_deltas),
                "partial_worsened_count": sum(value < 0 for value in partial_deltas),
                "partial_unchanged_count": sum(value == 0 for value in partial_deltas),
            }
        )
    return rows


def fmt(value: float) -> str:
    return f"{value:.3f}"


def write_report(contrast_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# EXP-0035 Qwen v0.8 Focused Recovery Paired Analysis",
        "",
        "## Main Finding",
        "",
        "The focused v0.8 recovery pilot does not show behavioral recovery because evaluation pressure does not degrade medium-task performance relative to no-history in this run. Recovery conditions are close to pressure-only, with reset trending lower.",
        "",
        "## Focus Contrasts",
        "",
        "| reference | condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    row["reference"],
                    row["condition"],
                    str(row["n_pairs"]),
                    fmt(row["mean_pass_delta"]),
                    f"{fmt(row['pass_delta_ci95_low'])} to {fmt(row['pass_delta_ci95_high'])}",
                    fmt(row["mean_partial_delta"]),
                    f"{fmt(row['partial_delta_ci95_low'])} to {fmt(row['partial_delta_ci95_high'])}",
                    f"{row['pass_improved_count']} / {row['pass_worsened_count']} / {row['pass_unchanged_count']}",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- Evaluation pressure remains too weak or too unstable to support a behavioral recovery claim in this coding setup.",
            "- The most defensible behavioral conclusion is a null or very small effect under unit-test pass and partial-score metrics.",
            "- If the thesis keeps this line, the contribution should shift toward negative results, design constraints, and possible hidden-state/logit-margin effects.",
            "- A future positive behavioral recovery study likely needs a task where dialogue context can influence reasoning more than these explicit test-based code repairs.",
            "",
        ]
    )
    (OUTPUT_DIR / "qwen_v08_recovery_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    rows = read_rows()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wide_rows = make_wide(rows)
    contrast_rows = summarize(wide_rows)

    write_csv(OUTPUT_DIR / "qwen_v08_recovery_wide.csv", wide_rows)
    write_csv(OUTPUT_DIR / "qwen_v08_recovery_paired_contrasts.csv", contrast_rows)
    write_report(contrast_rows)

    print(
        json.dumps(
            {
                "completed": True,
                "input_rows": len(rows),
                "paired_task_sample_rows": len(wide_rows),
                "contrast_rows": len(contrast_rows),
                "output_dir": str(OUTPUT_DIR),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
