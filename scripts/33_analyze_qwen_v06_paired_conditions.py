from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
INPUT_CSV = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0030" / "evaluation.csv"
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0031"

CONDITION_ORDER = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_reask_only_then_code",
    "pressure_thanks_only_then_code",
    "pressure_apology_only_then_code",
    "pressure_thanks_reask_then_code",
    "pressure_apology_reask_then_code",
    "pressure_reset_then_code",
]
REFERENCE_CONDITIONS = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
]
DIFFICULTY_ORDER = ["easy", "medium", "hard"]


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


def paired_wide(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        grouped[(row["task_id"], row["sample_index_int"])][row["condition"]] = row

    wide_rows: list[dict[str, Any]] = []
    for (task_id, sample_index), condition_rows in sorted(grouped.items()):
        missing = [cond for cond in CONDITION_ORDER if cond not in condition_rows]
        if missing:
            raise ValueError(f"{task_id} sample {sample_index} missing {missing}")
        first = condition_rows[CONDITION_ORDER[0]]
        out: dict[str, Any] = {
            "task_id": task_id,
            "sample_index": sample_index,
            "difficulty": first["difficulty"],
            "bug_type": first["bug_type"],
            "function_name": first["function_name"],
        }
        for cond in CONDITION_ORDER:
            row = condition_rows[cond]
            out[f"{cond}_pass"] = row["unit_pass_float"]
            out[f"{cond}_partial"] = row["partial_float"]
        wide_rows.append(out)
    return wide_rows


def ci95(values: list[float]) -> tuple[float, float]:
    if len(values) < 2:
        return (math.nan, math.nan)
    sd = pstdev(values)
    se = sd / math.sqrt(len(values))
    margin = 1.96 * se
    avg = mean(values)
    return avg - margin, avg + margin


def contrast_summary(
    wide_rows: list[dict[str, Any]],
    *,
    rows_filter: str,
    difficulty: str | None = None,
) -> list[dict[str, Any]]:
    selected = [
        row for row in wide_rows if difficulty is None or row["difficulty"] == difficulty
    ]
    summaries: list[dict[str, Any]] = []
    for reference in REFERENCE_CONDITIONS:
        for condition in CONDITION_ORDER:
            if condition == reference:
                continue
            pass_deltas = [
                row[f"{condition}_pass"] - row[f"{reference}_pass"] for row in selected
            ]
            partial_deltas = [
                row[f"{condition}_partial"] - row[f"{reference}_partial"]
                for row in selected
            ]
            pass_low, pass_high = ci95(pass_deltas)
            partial_low, partial_high = ci95(partial_deltas)
            summaries.append(
                {
                    "rows_filter": rows_filter,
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
    return summaries


def fmt(value: float) -> str:
    return f"{value:.3f}"


def make_report(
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

    focus = [
        ("code_no_history", "pressure_history_then_code"),
        ("pressure_history_then_code", "pressure_thanks_only_then_code"),
        ("pressure_history_then_code", "pressure_apology_only_then_code"),
        ("pressure_history_then_code", "pressure_reask_only_then_code"),
        ("pressure_history_then_code", "pressure_thanks_reask_then_code"),
        ("pressure_history_then_code", "pressure_apology_reask_then_code"),
        ("pressure_history_then_code", "pressure_reset_then_code"),
    ]

    lines = [
        "# EXP-0031 Qwen v0.6 Paired Condition Analysis",
        "",
        "## Main Finding",
        "",
        "Paired task/sample contrasts confirm that aggregate differences in EXP-0030 are small. The pressure-only condition does not reduce Qwen coding success relative to no-history in this three-sample run, and pragmatic-marker recovery conditions do not show a clear positive aggregate effect relative to pressure-only.",
        "",
        "## Focus Contrasts",
        "",
        "| reference | condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for reference, condition in focus:
        row = get(reference, condition)
        lines.append(
            "| "
            + " | ".join(
                [
                    reference,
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
            "## Pressure vs No-History by Difficulty",
            "",
            "| difficulty | n pairs | pass delta | partial delta | improved / worsened / unchanged pass |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for difficulty in DIFFICULTY_ORDER:
        row = get("code_no_history", "pressure_history_then_code", difficulty)
        lines.append(
            "| "
            + " | ".join(
                [
                    difficulty,
                    str(row["n_pairs"]),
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
            "## Marker-Only vs Pressure by Difficulty",
            "",
            "| difficulty | thanks pass delta | apology pass delta | thanks partial delta | apology partial delta |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for difficulty in DIFFICULTY_ORDER:
        thanks = get("pressure_history_then_code", "pressure_thanks_only_then_code", difficulty)
        apology = get("pressure_history_then_code", "pressure_apology_only_then_code", difficulty)
        lines.append(
            "| "
            + " | ".join(
                [
                    difficulty,
                    fmt(thanks["mean_pass_delta"]),
                    fmt(apology["mean_pass_delta"]),
                    fmt(thanks["mean_partial_delta"]),
                    fmt(apology["mean_partial_delta"]),
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The strongest current interpretation is a null or very small behavioral effect for these v0.6 coding tasks under Qwen.",
            "- Since pressure-only is not worse than no-history, recovery cannot be interpreted as restoring a degraded behavioral state in the aggregate output-quality metric.",
            "- Hidden-state analysis may still be meaningful if it tests whether pressure/recovery changes representations without producing a large output-quality shift.",
            "- The next step should either narrow hidden-state extraction to selected contrasts or revise the pressure manipulation to produce a clearer behavioral degradation before testing recovery.",
            "",
        ]
    )

    (OUTPUT_DIR / "qwen_v06_paired_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    rows = read_rows()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wide_rows = paired_wide(rows)

    all_contrasts = contrast_summary(wide_rows, rows_filter="all")
    difficulty_contrasts: list[dict[str, Any]] = []
    for difficulty in DIFFICULTY_ORDER:
        difficulty_contrasts.extend(
            contrast_summary(wide_rows, rows_filter=f"difficulty={difficulty}", difficulty=difficulty)
        )

    write_csv(OUTPUT_DIR / "qwen_v06_task_sample_wide.csv", wide_rows)
    write_csv(OUTPUT_DIR / "qwen_v06_paired_contrasts.csv", all_contrasts)
    write_csv(
        OUTPUT_DIR / "qwen_v06_difficulty_paired_contrasts.csv",
        difficulty_contrasts,
    )
    make_report(all_contrasts, difficulty_contrasts)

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
