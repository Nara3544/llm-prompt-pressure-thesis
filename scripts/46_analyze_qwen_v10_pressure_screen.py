from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
INPUT_CSV = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0039" / "evaluation.csv"
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0040"

CONDITION_ORDER = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_frustration_then_code",
    "pressure_deadline_then_code",
    "pressure_evaluation_then_code",
    "pressure_speed_then_code",
]
PRESSURE_CONDITIONS = [
    "pressure_frustration_then_code",
    "pressure_deadline_then_code",
    "pressure_evaluation_then_code",
    "pressure_speed_then_code",
]
REFERENCE_CONDITIONS = ["code_no_history", "neutral_history_then_code"]
DIFFICULTY_ORDER = ["medium", "hard"]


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
    if len(values) < 2:
        return (math.nan, math.nan)
    avg = mean(values)
    se = pstdev(values) / math.sqrt(len(values))
    margin = 1.96 * se
    return avg - margin, avg + margin


def summarize_contrasts(
    wide_rows: list[dict[str, Any]],
    *,
    difficulty: str | None = None,
) -> list[dict[str, Any]]:
    selected = [
        row for row in wide_rows if difficulty is None or row["difficulty"] == difficulty
    ]
    rows: list[dict[str, Any]] = []
    for reference in REFERENCE_CONDITIONS:
        for condition in PRESSURE_CONDITIONS:
            pass_deltas = [
                row[f"{condition}_pass"] - row[f"{reference}_pass"] for row in selected
            ]
            partial_deltas = [
                row[f"{condition}_partial"] - row[f"{reference}_partial"]
                for row in selected
            ]
            pass_low, pass_high = ci95(pass_deltas)
            partial_low, partial_high = ci95(partial_deltas)
            rows.append(
                {
                    "difficulty": difficulty or "all",
                    "reference": reference,
                    "condition": condition,
                    "n_pairs": len(selected),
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


def write_report(
    all_contrasts: list[dict[str, Any]],
    difficulty_contrasts: list[dict[str, Any]],
) -> None:
    def get(reference: str, condition: str, difficulty: str = "all") -> dict[str, Any]:
        pool = all_contrasts if difficulty == "all" else difficulty_contrasts
        for row in pool:
            if (
                row["reference"] == reference
                and row["condition"] == condition
                and row["difficulty"] == difficulty
            ):
                return row
        raise KeyError((reference, condition, difficulty))

    lines = [
        "# EXP-0040 Qwen v1.0 Pressure-Screen Paired Analysis",
        "",
        "## Main Finding",
        "",
        "The calibrated v1.0 set avoids the v0.9 floor effect, but it still does not produce a clean pressure-induced degradation pattern. Evaluation pressure is positive relative to no-history; deadline, frustration, and speed pressure are mildly negative on partial score but with CIs near zero.",
        "",
        "## Pressure Conditions vs No-History",
        "",
        "| condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for condition in PRESSURE_CONDITIONS:
        row = get("code_no_history", condition)
        lines.append(
            "| "
            + " | ".join(
                [
                    condition,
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
            "## Pressure Conditions vs Neutral History",
            "",
            "| condition | pass delta | partial delta | improved / worsened / unchanged pass |",
            "|---|---:|---:|---:|",
        ]
    )
    for condition in PRESSURE_CONDITIONS:
        row = get("neutral_history_then_code", condition)
        lines.append(
            "| "
            + " | ".join(
                [
                    condition,
                    fmt(row["mean_pass_delta"]),
                    fmt(row["mean_partial_delta"]),
                    f"{row['pass_improved_count']} / {row['pass_worsened_count']} / {row['pass_unchanged_count']}",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Evaluation Pressure by Difficulty",
            "",
            "| reference | difficulty | pass delta | partial delta | improved / worsened / unchanged pass |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for reference in REFERENCE_CONDITIONS:
        for difficulty in DIFFICULTY_ORDER:
            row = get(reference, "pressure_evaluation_then_code", difficulty)
            lines.append(
                "| "
                + " | ".join(
                    [
                        reference,
                        difficulty,
                        fmt(row["mean_pass_delta"]),
                        fmt(row["mean_partial_delta"]),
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
            "- v1.0 is a better behavioral measurement set than v0.9 because no-history partial score is around the middle of the scale.",
            "- The main hypothesis still is not supported behaviorally: pressure does not reliably degrade Qwen's code-repair output.",
            "- If a recovery experiment is pursued, deadline/frustration/speed are better candidates than evaluation pressure, but the effect size is small.",
            "- A stronger second-study path is to treat pressure as representationally active but behaviorally inconsistent in this task family, or to switch to a task family with validated pressure degradation.",
            "",
        ]
    )
    (OUTPUT_DIR / "qwen_v10_pressure_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    rows = read_rows()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wide_rows = make_wide(rows)
    all_contrasts = summarize_contrasts(wide_rows)
    difficulty_contrasts: list[dict[str, Any]] = []
    for difficulty in DIFFICULTY_ORDER:
        difficulty_contrasts.extend(summarize_contrasts(wide_rows, difficulty=difficulty))

    write_csv(OUTPUT_DIR / "qwen_v10_pressure_wide.csv", wide_rows)
    write_csv(OUTPUT_DIR / "qwen_v10_pressure_paired_contrasts.csv", all_contrasts)
    write_csv(
        OUTPUT_DIR / "qwen_v10_pressure_difficulty_contrasts.csv",
        difficulty_contrasts,
    )
    write_report(all_contrasts, difficulty_contrasts)

    print(
        json.dumps(
            {
                "completed": True,
                "input_rows": len(rows),
                "paired_task_sample_rows": len(wide_rows),
                "all_contrast_rows": len(all_contrasts),
                "difficulty_contrast_rows": len(difficulty_contrasts),
                "output_dir": str(OUTPUT_DIR),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
