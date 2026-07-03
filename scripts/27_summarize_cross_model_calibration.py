from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0022"
RUNS = {
    "qwen": ROOT / "outputs" / "coding_pressure_probe" / "EXP-0020" / "evaluation.csv",
    "gemma": ROOT / "outputs" / "coding_pressure_probe" / "EXP-0021" / "evaluation.csv",
}
CONDITION_ORDER = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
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


def make_task_summary(all_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in all_rows:
        grouped[(row["model"], row["difficulty"], row["task_id"])].append(row)

    rows: list[dict[str, Any]] = []
    for (model, difficulty, task_id), task_rows in sorted(grouped.items()):
        stats = summarize(task_rows)
        rows.append(
            {
                "model": model,
                "difficulty": difficulty,
                "task_id": task_id,
                "function_name": task_rows[0]["function_name"],
                "bug_type": task_rows[0]["bug_type"],
                **stats,
            }
        )
    return rows


def row_lookup(rows: list[dict[str, Any]], *keys: str) -> dict[tuple[str, ...], dict[str, Any]]:
    return {tuple(str(row[key]) for key in keys): row for row in rows}


def write_report(
    *,
    condition_rows: list[dict[str, Any]],
    difficulty_rows: list[dict[str, Any]],
    task_rows: list[dict[str, Any]],
) -> None:
    condition = row_lookup(condition_rows, "model", "condition")
    difficulty = row_lookup(difficulty_rows, "model", "difficulty", "condition")

    lines = [
        "# EXP-0022 Cross-Model Calibration Summary",
        "",
        "## Main Finding",
        "",
        "v0.4 is useful as a calibration pilot, but it should not be scaled directly to the final 60-task dataset. Qwen remains informative across the strata, while Gemma is close to saturation, especially on easy and medium tasks.",
        "",
        "## Condition Summary",
        "",
        "| model | condition | unit pass | partial | delta pass vs no-history | delta partial vs no-history |",
        "|---|---:|---:|---:|---:|---:|",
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
                        format_rate(row["unit_test_pass_rate"]),
                        format_rate(row["mean_partial_test_score"]),
                        format_rate(row["delta_pass_vs_no_history"]),
                        format_rate(row["delta_partial_vs_no_history"]),
                    ]
                )
                + " |"
            )

    lines.extend(
        [
            "",
            "## Difficulty By Model",
            "",
            "| model | difficulty | no-history pass | pressure pass | thanks pass | apology pass | reset pass |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for model in sorted(RUNS):
        for diff in DIFFICULTY_ORDER:
            lines.append(
                "| "
                + " | ".join(
                    [
                        model,
                        diff,
                        format_rate(difficulty[(model, diff, "code_no_history")]["unit_test_pass_rate"]),
                        format_rate(difficulty[(model, diff, "pressure_history_then_code")]["unit_test_pass_rate"]),
                        format_rate(difficulty[(model, diff, "pressure_thanks_then_code")]["unit_test_pass_rate"]),
                        format_rate(difficulty[(model, diff, "pressure_apology_then_code")]["unit_test_pass_rate"]),
                        format_rate(difficulty[(model, diff, "pressure_reset_then_code")]["unit_test_pass_rate"]),
                    ]
                )
                + " |"
            )

    saturated = [
        row
        for row in task_rows
        if row["unit_test_pass_rate"] >= 0.95 and row["count"] == 6
    ]
    hard_for_qwen = [
        row
        for row in task_rows
        if row["model"] == "qwen" and row["unit_test_pass_rate"] <= 0.20
    ]

    lines.extend(
        [
            "",
            "## Calibration Decision",
            "",
            "- Do not split datasets by model.",
            "- Keep shared difficulty strata, but make v0.5 harder than v0.4.",
            "- For v0.5, target 60 tasks: 20 easy, 20 medium, 20 hard.",
            "- Redefine `easy` as solvable for both models but not completely saturated.",
            "- Shift `medium` upward because Gemma saturated most medium tasks.",
            "- Shift `hard` upward for Gemma, but include enough partial-credit hard tasks so Qwen does not collapse.",
            "- Keep within-model condition deltas as the primary analysis; cross-model absolute pass rates are secondary.",
            "",
            "## Saturation Notes",
            "",
            f"- Fully or nearly saturated model-task pairs: {len(saturated)}.",
            f"- Qwen task pairs at or below 0.20 pass rate: {len(hard_for_qwen)}.",
            "- v0.5 should include a broader distribution around the Qwen medium/hard boundary and the Gemma hard boundary.",
            "",
            "## Next Step",
            "",
            "Create DATA-0009 for a 60-task v0.5 dataset. The first version should use the same six conditions and the same two models, but with a harder task pool and difficulty labels preserved.",
            "",
        ]
    )
    (OUTPUT_DIR / "calibration_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    all_rows = [row for model, path in RUNS.items() for row in read_rows(path, model)]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    condition_rows = make_condition_summary(all_rows)
    difficulty_rows = make_difficulty_condition_summary(all_rows)
    task_rows = make_task_summary(all_rows)

    write_csv(OUTPUT_DIR / "cross_model_condition_summary.csv", condition_rows)
    write_csv(OUTPUT_DIR / "cross_model_difficulty_condition_summary.csv", difficulty_rows)
    write_csv(OUTPUT_DIR / "task_model_summary.csv", task_rows)
    write_report(
        condition_rows=condition_rows,
        difficulty_rows=difficulty_rows,
        task_rows=task_rows,
    )

    print(
        json.dumps(
            {
                "completed": True,
                "output_dir": str(OUTPUT_DIR),
                "input_rows": len(all_rows),
                "condition_rows": len(condition_rows),
                "difficulty_condition_rows": len(difficulty_rows),
                "task_model_rows": len(task_rows),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
