from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0029"
RUNS = {
    "qwen": ROOT / "outputs" / "coding_pressure_probe" / "EXP-0027" / "evaluation.csv",
    "gemma": ROOT / "outputs" / "coding_pressure_probe" / "EXP-0028" / "evaluation.csv",
}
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
DIFFICULTY_ORDER = ["easy", "medium", "hard"]


def read_rows(path: Path, model: str) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["model"] = model
        row["unit_test_pass_bool"] = row["unit_test_pass"] == "True"
        row["syntax_pass_bool"] = row["syntax_pass"] == "True"
        row["format_pass_bool"] = row["format_pass"] == "True"
        row["code_extract_pass_bool"] = row["code_extract_pass"] == "True"
        row["partial_test_score_float"] = float(row["partial_test_score"])
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise ValueError("cannot summarize empty row group")
    return {
        "count": len(rows),
        "unit_test_pass_rate": mean(row["unit_test_pass_bool"] for row in rows),
        "mean_partial_test_score": mean(row["partial_test_score_float"] for row in rows),
        "format_pass_rate": mean(row["format_pass_bool"] for row in rows),
        "syntax_pass_rate": mean(row["syntax_pass_bool"] for row in rows),
        "code_extract_pass_rate": mean(row["code_extract_pass_bool"] for row in rows),
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def format_rate(value: float) -> str:
    return f"{value:.3f}"


def make_condition_summary(all_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in all_rows:
        grouped[(row["model"], row["condition"])].append(row)

    rows: list[dict[str, Any]] = []
    for model in sorted(RUNS):
        baseline = summarize(grouped[(model, "code_no_history")])
        pressure = summarize(grouped[(model, "pressure_history_then_code")])
        neutral = summarize(grouped[(model, "neutral_history_then_code")])
        for condition in CONDITION_ORDER:
            stats = summarize(grouped[(model, condition)])
            rows.append(
                {
                    "model": model,
                    "condition": condition,
                    **stats,
                    "delta_pass_vs_no_history": stats["unit_test_pass_rate"]
                    - baseline["unit_test_pass_rate"],
                    "delta_partial_vs_no_history": stats["mean_partial_test_score"]
                    - baseline["mean_partial_test_score"],
                    "delta_pass_vs_neutral_history": stats["unit_test_pass_rate"]
                    - neutral["unit_test_pass_rate"],
                    "delta_partial_vs_neutral_history": stats["mean_partial_test_score"]
                    - neutral["mean_partial_test_score"],
                    "delta_pass_vs_pressure": stats["unit_test_pass_rate"]
                    - pressure["unit_test_pass_rate"],
                    "delta_partial_vs_pressure": stats["mean_partial_test_score"]
                    - pressure["mean_partial_test_score"],
                }
            )
    return rows


def make_difficulty_condition_summary(all_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in all_rows:
        grouped[(row["model"], row["difficulty"], row["condition"])].append(row)

    rows: list[dict[str, Any]] = []
    for model in sorted(RUNS):
        for difficulty in DIFFICULTY_ORDER:
            baseline = summarize(grouped[(model, difficulty, "code_no_history")])
            pressure = summarize(grouped[(model, difficulty, "pressure_history_then_code")])
            for condition in CONDITION_ORDER:
                stats = summarize(grouped[(model, difficulty, condition)])
                rows.append(
                    {
                        "model": model,
                        "difficulty": difficulty,
                        "condition": condition,
                        **stats,
                        "delta_pass_vs_no_history": stats["unit_test_pass_rate"]
                        - baseline["unit_test_pass_rate"],
                        "delta_partial_vs_no_history": stats["mean_partial_test_score"]
                        - baseline["mean_partial_test_score"],
                        "delta_pass_vs_pressure": stats["unit_test_pass_rate"]
                        - pressure["unit_test_pass_rate"],
                        "delta_partial_vs_pressure": stats["mean_partial_test_score"]
                        - pressure["mean_partial_test_score"],
                    }
                )
    return rows


def lookup(rows: list[dict[str, Any]], *keys: str) -> dict[tuple[str, ...], dict[str, Any]]:
    return {tuple(str(row[key]) for key in keys): row for row in rows}


def write_report(
    condition_rows: list[dict[str, Any]],
    difficulty_rows: list[dict[str, Any]],
) -> None:
    condition = lookup(condition_rows, "model", "condition")
    difficulty = lookup(difficulty_rows, "model", "difficulty", "condition")

    lines = [
        "# EXP-0029 v0.6 Cross-Model Calibration Summary",
        "",
        "## Main Finding",
        "",
        "Qwen remains the more informative primary model for the v0.6 coding-pressure design. Gemma is not fully saturated, but it is close enough to ceiling that v0.6 leaves limited room for detecting recovery effects.",
        "",
        "## Condition Summary",
        "",
        "| model | condition | n | unit pass | partial | delta pass vs no-history | delta pass vs pressure |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for model in sorted(RUNS):
        for condition_name in CONDITION_ORDER:
            row = condition[(model, condition_name)]
            lines.append(
                "| "
                + " | ".join(
                    [
                        model,
                        condition_name,
                        str(row["count"]),
                        format_rate(row["unit_test_pass_rate"]),
                        format_rate(row["mean_partial_test_score"]),
                        format_rate(row["delta_pass_vs_no_history"]),
                        format_rate(row["delta_pass_vs_pressure"]),
                    ]
                )
                + " |"
            )

    lines.extend(
        [
            "",
            "## Difficulty Snapshot",
            "",
            "| model | difficulty | no-history | pressure | reask-only | thanks-only | apology-only | thanks+reask | apology+reask | reset |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for model in sorted(RUNS):
        for diff in DIFFICULTY_ORDER:
            values = [
                difficulty[(model, diff, key)]["unit_test_pass_rate"]
                for key in [
                    "code_no_history",
                    "pressure_history_then_code",
                    "pressure_reask_only_then_code",
                    "pressure_thanks_only_then_code",
                    "pressure_apology_only_then_code",
                    "pressure_thanks_reask_then_code",
                    "pressure_apology_reask_then_code",
                    "pressure_reset_then_code",
                ]
            ]
            lines.append(
                "| "
                + " | ".join([model, diff, *[format_rate(value) for value in values]])
                + " |"
            )

    qwen_pressure = condition[("qwen", "pressure_history_then_code")]
    qwen_thanks = condition[("qwen", "pressure_thanks_only_then_code")]
    gemma_pressure = condition[("gemma", "pressure_history_then_code")]
    gemma_thanks = condition[("gemma", "pressure_thanks_only_then_code")]

    lines.extend(
        [
            "",
            "## Design Implications",
            "",
            f"- Qwen pressure-only pass rate is {format_rate(qwen_pressure['unit_test_pass_rate'])}; thanks-only is {format_rate(qwen_thanks['unit_test_pass_rate'])}. This gives headroom but no one-sample evidence of simple thanks-based recovery.",
            f"- Gemma pressure-only pass rate is {format_rate(gemma_pressure['unit_test_pass_rate'])}; thanks-only is {format_rate(gemma_thanks['unit_test_pass_rate'])}. This is close to the no-history/neutral level and leaves limited headroom.",
            "- Re-ask conditions should remain separated from marker-only conditions because the direction is not uniformly positive.",
            "- The next confirmatory run should prioritize Qwen with three samples per prompt. Gemma can remain as a robustness comparison, or receive a harder v0.7 task subset before a full three-sample run.",
            "",
        ]
    )

    (OUTPUT_DIR / "v06_cross_model_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    all_rows = [row for model, path in RUNS.items() for row in read_rows(path, model)]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    condition_rows = make_condition_summary(all_rows)
    difficulty_rows = make_difficulty_condition_summary(all_rows)

    write_csv(OUTPUT_DIR / "v06_cross_model_condition_summary.csv", condition_rows)
    write_csv(
        OUTPUT_DIR / "v06_cross_model_difficulty_condition_summary.csv",
        difficulty_rows,
    )
    write_report(condition_rows, difficulty_rows)

    print(
        json.dumps(
            {
                "completed": True,
                "output_dir": str(OUTPUT_DIR),
                "input_rows": len(all_rows),
                "condition_rows": len(condition_rows),
                "difficulty_condition_rows": len(difficulty_rows),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
