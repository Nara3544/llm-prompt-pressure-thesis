from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import mean
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0036"
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0037"
RESULTS_CSV = SOURCE_DIR / "logprob_hidden_results.csv"
HIDDEN_NPZ = SOURCE_DIR / "last_token_hidden_states.npz"

CONTRASTS = [
    ("code_no_history", "pressure_evaluation_then_code"),
    ("neutral_history_then_code", "pressure_evaluation_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_apology_only_then_code"),
    ("pressure_evaluation_then_code", "pressure_evaluation_reset_then_code"),
]


def read_results() -> list[dict[str, Any]]:
    with RESULTS_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["mean_logprob_margin_float"] = float(row["mean_logprob_margin"])
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pearson(x: list[float], y: list[float]) -> float:
    if len(x) != len(y) or len(x) < 2:
        return math.nan
    x_arr = np.array(x, dtype=np.float64)
    y_arr = np.array(y, dtype=np.float64)
    x_centered = x_arr - x_arr.mean()
    y_centered = y_arr - y_arr.mean()
    denom = np.linalg.norm(x_centered) * np.linalg.norm(y_centered)
    if denom == 0:
        return math.nan
    return float(np.dot(x_centered, y_centered) / denom)


def cosine_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    numerator = np.sum(a * b, axis=1)
    denom = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)
    cosine = np.divide(numerator, denom, out=np.full_like(numerator, np.nan), where=denom != 0)
    return 1.0 - cosine


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = read_results()
    arrays = np.load(HIDDEN_NPZ)
    hidden = arrays["hidden_states"]
    prompt_ids = [str(value) for value in arrays["prompt_ids"]]
    index_by_prompt = {prompt_id: index for index, prompt_id in enumerate(prompt_ids)}

    by_task_condition = {
        (row["task_id"], row["condition"]): row for row in rows
    }
    task_ids = sorted({row["task_id"] for row in rows})
    layer_count = int(hidden.shape[1])

    task_metric_rows: list[dict[str, Any]] = []
    layer_rows: list[dict[str, Any]] = []
    for reference, condition in CONTRASTS:
        margin_deltas: list[float] = []
        l2_by_task_layer: list[list[float]] = [[] for _ in range(layer_count)]
        cos_by_task_layer: list[list[float]] = [[] for _ in range(layer_count)]

        for task_id in task_ids:
            ref_row = by_task_condition[(task_id, reference)]
            cur_row = by_task_condition[(task_id, condition)]
            ref_hidden = hidden[index_by_prompt[ref_row["prompt_id"]]]
            cur_hidden = hidden[index_by_prompt[cur_row["prompt_id"]]]
            diff = cur_hidden - ref_hidden
            layer_l2 = np.linalg.norm(diff, axis=1)
            layer_cosdist = cosine_distance(cur_hidden, ref_hidden)
            margin_delta = (
                float(cur_row["mean_logprob_margin_float"])
                - float(ref_row["mean_logprob_margin_float"])
            )
            margin_deltas.append(margin_delta)

            task_metric_rows.append(
                {
                    "reference": reference,
                    "condition": condition,
                    "task_id": task_id,
                    "margin_delta": margin_delta,
                    "final_layer_l2": float(layer_l2[-1]),
                    "final_layer_cosine_distance": float(layer_cosdist[-1]),
                    "max_layer_l2": float(np.max(layer_l2)),
                    "max_layer_l2_index": int(np.argmax(layer_l2)),
                    "max_layer_cosine_distance": float(np.nanmax(layer_cosdist)),
                    "max_layer_cosine_distance_index": int(np.nanargmax(layer_cosdist)),
                }
            )
            for layer in range(layer_count):
                l2_by_task_layer[layer].append(float(layer_l2[layer]))
                cos_by_task_layer[layer].append(float(layer_cosdist[layer]))

        for layer in range(layer_count):
            layer_rows.append(
                {
                    "reference": reference,
                    "condition": condition,
                    "layer": layer,
                    "n_tasks": len(task_ids),
                    "mean_l2": mean(l2_by_task_layer[layer]),
                    "mean_cosine_distance": mean(cos_by_task_layer[layer]),
                    "pearson_l2_vs_margin_delta": pearson(
                        l2_by_task_layer[layer], margin_deltas
                    ),
                    "pearson_cosine_distance_vs_margin_delta": pearson(
                        cos_by_task_layer[layer], margin_deltas
                    ),
                    "mean_margin_delta": mean(margin_deltas),
                }
            )

    write_csv(OUTPUT_DIR / "task_level_contrast_metrics.csv", task_metric_rows)
    write_csv(OUTPUT_DIR / "layerwise_contrast_summary.csv", layer_rows)

    lines = [
        "# EXP-0037 Qwen v0.8 Layerwise Hidden-State Analysis",
        "",
        "## Main Finding",
        "",
        "Evaluation pressure produces much larger pre-answer hidden-state shifts than apology-only or reset relative to pressure-only. In this coding setup, the largest representational shift does not correspond to behavioral degradation; pressure increases the canonical-vs-buggy log-likelihood margin.",
        "",
        "## Peak Layers",
        "",
        "| reference | condition | peak L2 layer | peak L2 | peak cosine layer | peak cosine distance | strongest L2-margin r layer | r |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for reference, condition in CONTRASTS:
        subset = [
            row for row in layer_rows
            if row["reference"] == reference and row["condition"] == condition
        ]
        peak_l2 = max(subset, key=lambda row: float(row["mean_l2"]))
        peak_cos = max(subset, key=lambda row: float(row["mean_cosine_distance"]))
        valid_corr = [
            row for row in subset
            if not math.isnan(float(row["pearson_l2_vs_margin_delta"]))
        ]
        best_corr = max(
            valid_corr,
            key=lambda row: abs(float(row["pearson_l2_vs_margin_delta"])),
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    reference,
                    condition,
                    str(peak_l2["layer"]),
                    f"{float(peak_l2['mean_l2']):.4f}",
                    str(peak_cos["layer"]),
                    f"{float(peak_cos['mean_cosine_distance']):.6f}",
                    str(best_corr["layer"]),
                    f"{float(best_corr['pearson_l2_vs_margin_delta']):.3f}",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The pressure-vs-baseline hidden shift is large, especially compared with apology/reset changes after pressure.",
            "- Reset lowers canonical-vs-buggy margin relative to pressure-only while producing a measurable but smaller hidden-state shift.",
            "- This supports a reframing: dialogue pressure changes internal representations and sequence preference, but not in the originally hypothesized behavioral-degradation direction.",
            "- For the thesis, this can be written as a boundary-condition result and a warning that behavioral recovery claims require validated degradation first.",
            "",
        ]
    )
    (OUTPUT_DIR / "layerwise_report.md").write_text("\n".join(lines), encoding="utf-8")

    print(
        json.dumps(
            {
                "completed": True,
                "hidden_shape": list(hidden.shape),
                "task_metric_rows": len(task_metric_rows),
                "layer_rows": len(layer_rows),
                "output_dir": str(OUTPUT_DIR),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
