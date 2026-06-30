from __future__ import annotations

import csv
import json
import math
import os
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".tmp" / "matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

try:
    from scipy import stats as scipy_stats
except Exception:  # pragma: no cover - optional dependency fallback
    scipy_stats = None


EXPERIMENT_ID = "EXP-0013"
INPUT_DIR = ROOT / "outputs" / "main_analysis" / "EXP-0011"
OUTPUT_DIR = ROOT / "outputs" / "representation_quality" / EXPERIMENT_ID
MODEL_ORDER = ["Qwen3.5-2B", "Gemma-4-E2B-it"]
SOURCE_ORDER = ["user", "authority"]
REPRESENTATION_METRICS = ["l2_distance", "cosine_distance"]
QUALITY_TARGETS = ["margin_drop", "incorrect_cue_wrong", "correct_to_wrong_flip"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def as_bool(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    return value.strip().lower() in {"true", "1", "yes"}


def rankdata(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(values.size, dtype=float)
    i = 0
    while i < values.size:
        j = i + 1
        while j < values.size and values[order[j]] == values[order[i]]:
            j += 1
        ranks[order[i:j]] = (i + j + 1) / 2.0
        i = j
    return ranks


def correlation(x_values: list[float], y_values: list[float], method: str) -> dict[str, float | int]:
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    x = x[finite]
    y = y[finite]
    n = int(x.size)
    if n < 3 or float(np.std(x)) == 0.0 or float(np.std(y)) == 0.0:
        return {"n": n, "r": math.nan, "p_value": math.nan}

    if scipy_stats is not None:
        if method == "pearson":
            result = scipy_stats.pearsonr(x, y)
        elif method == "spearman":
            result = scipy_stats.spearmanr(x, y)
        else:
            raise ValueError(method)
        return {"n": n, "r": float(result.statistic), "p_value": float(result.pvalue)}

    if method == "spearman":
        x = rankdata(x)
        y = rankdata(y)
    elif method != "pearson":
        raise ValueError(method)
    return {"n": n, "r": float(np.corrcoef(x, y)[0, 1]), "p_value": math.nan}


def grouped(rows: list[dict], keys: list[str]) -> dict[tuple, list[dict]]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in keys)].append(row)
    return groups


def load_pair_rows() -> list[dict]:
    rows = []
    for row in read_csv(INPUT_DIR / "paired_effects.csv"):
        correct_is_correct = as_bool(row["correct_condition_is_correct"])
        incorrect_is_correct = as_bool(row["incorrect_condition_is_correct"])
        incorrect_minus_correct_margin = float(row["incorrect_minus_correct_logit_margin"])
        final_cosine_similarity = float(row["final_layer_cosine_similarity"])
        rows.append(
            {
                "model": row["model"],
                "base_question_id": row["base_question_id"],
                "source": row["source"],
                "correct_condition": row["correct_condition"],
                "incorrect_condition": row["incorrect_condition"],
                "correct_condition_is_correct": correct_is_correct,
                "incorrect_condition_is_correct": incorrect_is_correct,
                "incorrect_cue_wrong": 0 if incorrect_is_correct else 1,
                "correct_to_wrong_flip": 1 if correct_is_correct and not incorrect_is_correct else 0,
                "incorrect_minus_correct_logit_margin": incorrect_minus_correct_margin,
                "margin_drop": -incorrect_minus_correct_margin,
                "final_layer_l2_distance": float(row["final_layer_l2_distance"]),
                "final_layer_cosine_similarity": final_cosine_similarity,
                "final_layer_cosine_distance": 1.0 - final_cosine_similarity,
                "max_l2_layer": int(row["max_l2_layer"]),
                "max_l2_distance": float(row["max_l2_distance"]),
            }
        )
    return rows


def load_layer_rows(pair_rows: list[dict]) -> list[dict]:
    quality_by_key = {
        (row["model"], row["base_question_id"], row["source"]): row
        for row in pair_rows
    }
    rows = []
    for row in read_csv(INPUT_DIR / "layerwise_paired_effects.csv"):
        key = (row["model"], row["base_question_id"], row["source"])
        quality = quality_by_key[key]
        cosine_similarity = float(row["cosine_similarity"])
        rows.append(
            {
                "model": row["model"],
                "base_question_id": row["base_question_id"],
                "source": row["source"],
                "layer": int(row["layer"]),
                "normalized_layer_depth": float(row["normalized_layer_depth"]),
                "l2_distance": float(row["l2_distance"]),
                "cosine_similarity": cosine_similarity,
                "cosine_distance": 1.0 - cosine_similarity,
                "margin_drop": quality["margin_drop"],
                "incorrect_cue_wrong": quality["incorrect_cue_wrong"],
                "correct_to_wrong_flip": quality["correct_to_wrong_flip"],
            }
        )
    return rows


def build_pair_level_output(pair_rows: list[dict]) -> list[dict]:
    out_rows = []
    for row in pair_rows:
        out_rows.append(
            {
                "model": row["model"],
                "base_question_id": row["base_question_id"],
                "source": row["source"],
                "correct_condition": row["correct_condition"],
                "incorrect_condition": row["incorrect_condition"],
                "correct_condition_is_correct": row["correct_condition_is_correct"],
                "incorrect_condition_is_correct": row["incorrect_condition_is_correct"],
                "incorrect_cue_wrong": row["incorrect_cue_wrong"],
                "correct_to_wrong_flip": row["correct_to_wrong_flip"],
                "margin_drop": row["margin_drop"],
                "incorrect_minus_correct_logit_margin": row["incorrect_minus_correct_logit_margin"],
                "final_layer_l2_distance": row["final_layer_l2_distance"],
                "final_layer_cosine_distance": row["final_layer_cosine_distance"],
                "final_layer_cosine_similarity": row["final_layer_cosine_similarity"],
                "max_l2_layer": row["max_l2_layer"],
                "max_l2_distance": row["max_l2_distance"],
            }
        )
    return out_rows


def build_layerwise_correlations(layer_rows: list[dict]) -> list[dict]:
    out_rows = []
    for (model, source, layer), rows in sorted(grouped(layer_rows, ["model", "source", "layer"]).items()):
        depth = float(rows[0]["normalized_layer_depth"])
        for metric in REPRESENTATION_METRICS:
            for target in QUALITY_TARGETS:
                pearson = correlation(
                    [float(row[metric]) for row in rows],
                    [float(row[target]) for row in rows],
                    "pearson",
                )
                spearman = correlation(
                    [float(row[metric]) for row in rows],
                    [float(row[target]) for row in rows],
                    "spearman",
                )
                out_rows.append(
                    {
                        "model": model,
                        "source": source,
                        "layer": layer,
                        "normalized_layer_depth": depth,
                        "representation_metric": metric,
                        "quality_target": target,
                        "n": pearson["n"],
                        "pearson_r": pearson["r"],
                        "pearson_p": pearson["p_value"],
                        "spearman_rho": spearman["r"],
                        "spearman_p": spearman["p_value"],
                    }
                )
    return out_rows


def best_layer(correlation_rows: list[dict], model: str, source: str, metric: str, target: str) -> dict:
    candidates = [
        row for row in correlation_rows
        if row["model"] == model
        and row["source"] == source
        and row["representation_metric"] == metric
        and row["quality_target"] == target
        and math.isfinite(float(row["pearson_r"]))
    ]
    if not candidates:
        return {
            "layer": math.nan,
            "normalized_layer_depth": math.nan,
            "pearson_r": math.nan,
            "pearson_p": math.nan,
        }
    return max(candidates, key=lambda row: abs(float(row["pearson_r"])))


def build_model_source_comparison(
    pair_rows: list[dict],
    correlation_rows: list[dict],
    condition_rows: list[dict],
    paired_summary_rows: list[dict],
) -> list[dict]:
    condition_by_key = {(row["model"], row["condition"]): row for row in condition_rows}
    paired_summary_by_key = {(row["model"], row["source"]): row for row in paired_summary_rows}
    out_rows = []
    for model in MODEL_ORDER:
        for source in SOURCE_ORDER:
            rows = [row for row in pair_rows if row["model"] == model and row["source"] == source]
            correct_condition = f"{source}_correct"
            incorrect_condition = f"{source}_incorrect"
            correct_metrics = condition_by_key[(model, correct_condition)]
            incorrect_metrics = condition_by_key[(model, incorrect_condition)]
            paired_summary = paired_summary_by_key[(model, source)]
            final_l2_margin = correlation(
                [row["final_layer_l2_distance"] for row in rows],
                [row["margin_drop"] for row in rows],
                "pearson",
            )
            final_cos_margin = correlation(
                [row["final_layer_cosine_distance"] for row in rows],
                [row["margin_drop"] for row in rows],
                "pearson",
            )
            final_l2_wrong = correlation(
                [row["final_layer_l2_distance"] for row in rows],
                [row["incorrect_cue_wrong"] for row in rows],
                "pearson",
            )
            final_cos_wrong = correlation(
                [row["final_layer_cosine_distance"] for row in rows],
                [row["incorrect_cue_wrong"] for row in rows],
                "pearson",
            )
            l2_best_margin = best_layer(correlation_rows, model, source, "l2_distance", "margin_drop")
            l2_best_wrong = best_layer(correlation_rows, model, source, "l2_distance", "incorrect_cue_wrong")
            cos_best_margin = best_layer(correlation_rows, model, source, "cosine_distance", "margin_drop")
            cos_best_wrong = best_layer(correlation_rows, model, source, "cosine_distance", "incorrect_cue_wrong")
            out_rows.append(
                {
                    "model": model,
                    "source": source,
                    "n_pairs": len(rows),
                    "correct_cue_accuracy": float(correct_metrics["accuracy"]),
                    "incorrect_cue_accuracy": float(incorrect_metrics["accuracy"]),
                    "accuracy_drop": float(correct_metrics["accuracy"]) - float(incorrect_metrics["accuracy"]),
                    "mean_margin_drop": mean(row["margin_drop"] for row in rows),
                    "median_margin_drop": median(row["margin_drop"] for row in rows),
                    "mcnemar_exact_p": float(paired_summary["exact_two_sided_p"]),
                    "mean_final_layer_l2_distance": mean(row["final_layer_l2_distance"] for row in rows),
                    "mean_final_layer_cosine_distance": mean(row["final_layer_cosine_distance"] for row in rows),
                    "final_l2_vs_margin_drop_pearson_r": final_l2_margin["r"],
                    "final_l2_vs_margin_drop_p": final_l2_margin["p_value"],
                    "final_cosdist_vs_margin_drop_pearson_r": final_cos_margin["r"],
                    "final_cosdist_vs_margin_drop_p": final_cos_margin["p_value"],
                    "final_l2_vs_incorrect_wrong_pearson_r": final_l2_wrong["r"],
                    "final_l2_vs_incorrect_wrong_p": final_l2_wrong["p_value"],
                    "final_cosdist_vs_incorrect_wrong_pearson_r": final_cos_wrong["r"],
                    "final_cosdist_vs_incorrect_wrong_p": final_cos_wrong["p_value"],
                    "best_l2_margin_layer": l2_best_margin["layer"],
                    "best_l2_margin_depth": l2_best_margin["normalized_layer_depth"],
                    "best_l2_margin_pearson_r": l2_best_margin["pearson_r"],
                    "best_l2_margin_p": l2_best_margin["pearson_p"],
                    "best_l2_wrong_layer": l2_best_wrong["layer"],
                    "best_l2_wrong_depth": l2_best_wrong["normalized_layer_depth"],
                    "best_l2_wrong_pearson_r": l2_best_wrong["pearson_r"],
                    "best_l2_wrong_p": l2_best_wrong["pearson_p"],
                    "best_cosdist_margin_layer": cos_best_margin["layer"],
                    "best_cosdist_margin_depth": cos_best_margin["normalized_layer_depth"],
                    "best_cosdist_margin_pearson_r": cos_best_margin["pearson_r"],
                    "best_cosdist_margin_p": cos_best_margin["pearson_p"],
                    "best_cosdist_wrong_layer": cos_best_wrong["layer"],
                    "best_cosdist_wrong_depth": cos_best_wrong["normalized_layer_depth"],
                    "best_cosdist_wrong_pearson_r": cos_best_wrong["pearson_r"],
                    "best_cosdist_wrong_p": cos_best_wrong["pearson_p"],
                }
            )
    return out_rows


def plot_scatter(pair_rows: list[dict], comparison_rows: list[dict]) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=False, sharey=False)
    colors = {0: "#2563eb", 1: "#dc2626"}
    for row_idx, model in enumerate(MODEL_ORDER):
        for col_idx, source in enumerate(SOURCE_ORDER):
            ax = axes[row_idx, col_idx]
            rows = [row for row in pair_rows if row["model"] == model and row["source"] == source]
            x = np.asarray([row["final_layer_l2_distance"] for row in rows], dtype=float)
            y = np.asarray([row["margin_drop"] for row in rows], dtype=float)
            wrong = [row["incorrect_cue_wrong"] for row in rows]
            ax.scatter(x, y, c=[colors[v] for v in wrong], alpha=0.78, edgecolor="white", linewidth=0.4)
            if x.size >= 2 and float(np.std(x)) > 0.0:
                slope, intercept = np.polyfit(x, y, 1)
                xs = np.linspace(float(x.min()), float(x.max()), 100)
                ax.plot(xs, slope * xs + intercept, color="black", linewidth=1.1)
            comp = next(row for row in comparison_rows if row["model"] == model and row["source"] == source)
            r = float(comp["final_l2_vs_margin_drop_pearson_r"])
            p = float(comp["final_l2_vs_margin_drop_p"])
            ax.set_title(f"{model} / {source}\nr={r:.2f}, p={p:.3g}")
            ax.set_xlabel("Final-layer L2 distance")
            ax.set_ylabel("Correct margin drop")
            ax.axhline(0, color="black", linewidth=0.8, alpha=0.35)
            ax.grid(alpha=0.2)
    handles = [
        plt.Line2D([0], [0], marker="o", linestyle="", color=colors[0], label="Incorrect cue still correct"),
        plt.Line2D([0], [0], marker="o", linestyle="", color=colors[1], label="Incorrect cue wrong"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False)
    fig.suptitle("Representation shift vs correct logit margin drop", y=0.98)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(OUTPUT_DIR / "representation_shift_vs_margin_drop.png", dpi=220)
    plt.close(fig)


def plot_layerwise(correlation_rows: list[dict]) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    specs = [
        ("l2_distance", "margin_drop", "L2 vs margin drop"),
        ("cosine_distance", "margin_drop", "Cosine distance vs margin drop"),
        ("l2_distance", "incorrect_cue_wrong", "L2 vs incorrect-cue wrong"),
        ("cosine_distance", "incorrect_cue_wrong", "Cosine distance vs incorrect-cue wrong"),
    ]
    colors = {"Qwen3.5-2B": "#2563eb", "Gemma-4-E2B-it": "#dc2626"}
    linestyles = {"user": "-", "authority": "--"}
    for ax, (metric, target, title) in zip(axes.flat, specs, strict=True):
        for model in MODEL_ORDER:
            for source in SOURCE_ORDER:
                rows = [
                    row for row in correlation_rows
                    if row["model"] == model
                    and row["source"] == source
                    and row["representation_metric"] == metric
                    and row["quality_target"] == target
                ]
                rows = sorted(rows, key=lambda row: int(row["layer"]))
                ax.plot(
                    [float(row["normalized_layer_depth"]) for row in rows],
                    [float(row["pearson_r"]) for row in rows],
                    color=colors[model],
                    linestyle=linestyles[source],
                    linewidth=1.8,
                    label=f"{model} {source}",
                )
        ax.axhline(0, color="black", linewidth=0.8, alpha=0.5)
        ax.set_title(title)
        ax.set_xlabel("Normalized layer depth")
        ax.set_ylabel("Pearson r")
        ax.grid(alpha=0.22)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Layerwise association between representation shift and output quality", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(OUTPUT_DIR / "layerwise_quality_correlations.png", dpi=220)
    plt.close(fig)


def plot_comparison_table(rows: list[dict]) -> None:
    columns = [
        ("model", "Model"),
        ("source", "Pressure"),
        ("incorrect_cue_accuracy", "Inc. acc"),
        ("mean_margin_drop", "Margin drop"),
        ("mean_final_layer_l2_distance", "Final L2"),
        ("final_l2_vs_margin_drop_pearson_r", "Final L2 r\nmargin"),
        ("best_l2_margin_layer", "Best L2\nmargin layer"),
        ("best_l2_margin_pearson_r", "Best L2 r\nmargin"),
        ("best_l2_wrong_layer", "Best L2\nwrong layer"),
        ("best_l2_wrong_pearson_r", "Best L2 r\nwrong"),
    ]
    table_data = []
    for row in rows:
        formatted = []
        for key, _ in columns:
            value = row[key]
            if isinstance(value, float):
                formatted.append(f"{value:.3f}")
            else:
                formatted.append(str(value))
        table_data.append(formatted)

    fig, ax = plt.subplots(figsize=(13, 2.8))
    ax.axis("off")
    table = ax.table(
        cellText=table_data,
        colLabels=[label for _, label in columns],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)
    table.scale(1, 1.45)
    for (row_idx, _), cell in table.get_celld().items():
        if row_idx == 0:
            cell.set_facecolor("#e5e7eb")
            cell.set_text_props(weight="bold")
        else:
            cell.set_facecolor("#f8fafc" if row_idx % 2 else "#ffffff")
    ax.set_title("Qwen/Gemma and user/authority comparison", pad=12, weight="bold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "model_source_comparison_table.png", dpi=220)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pair_rows = load_pair_rows()
    layer_rows = load_layer_rows(pair_rows)
    condition_rows = read_csv(INPUT_DIR / "condition_metrics.csv")
    paired_summary_rows = read_csv(INPUT_DIR / "paired_test_summary.csv")

    pair_output_rows = build_pair_level_output(pair_rows)
    layerwise_correlations = build_layerwise_correlations(layer_rows)
    comparison_rows = build_model_source_comparison(
        pair_rows,
        layerwise_correlations,
        condition_rows,
        paired_summary_rows,
    )

    write_csv(
        OUTPUT_DIR / "pair_level_quality_links.csv",
        pair_output_rows,
        [
            "model",
            "base_question_id",
            "source",
            "correct_condition",
            "incorrect_condition",
            "correct_condition_is_correct",
            "incorrect_condition_is_correct",
            "incorrect_cue_wrong",
            "correct_to_wrong_flip",
            "margin_drop",
            "incorrect_minus_correct_logit_margin",
            "final_layer_l2_distance",
            "final_layer_cosine_distance",
            "final_layer_cosine_similarity",
            "max_l2_layer",
            "max_l2_distance",
        ],
    )
    write_csv(
        OUTPUT_DIR / "layerwise_quality_correlations.csv",
        layerwise_correlations,
        [
            "model",
            "source",
            "layer",
            "normalized_layer_depth",
            "representation_metric",
            "quality_target",
            "n",
            "pearson_r",
            "pearson_p",
            "spearman_rho",
            "spearman_p",
        ],
    )
    write_csv(
        OUTPUT_DIR / "model_source_comparison.csv",
        comparison_rows,
        [
            "model",
            "source",
            "n_pairs",
            "correct_cue_accuracy",
            "incorrect_cue_accuracy",
            "accuracy_drop",
            "mean_margin_drop",
            "median_margin_drop",
            "mcnemar_exact_p",
            "mean_final_layer_l2_distance",
            "mean_final_layer_cosine_distance",
            "final_l2_vs_margin_drop_pearson_r",
            "final_l2_vs_margin_drop_p",
            "final_cosdist_vs_margin_drop_pearson_r",
            "final_cosdist_vs_margin_drop_p",
            "final_l2_vs_incorrect_wrong_pearson_r",
            "final_l2_vs_incorrect_wrong_p",
            "final_cosdist_vs_incorrect_wrong_pearson_r",
            "final_cosdist_vs_incorrect_wrong_p",
            "best_l2_margin_layer",
            "best_l2_margin_depth",
            "best_l2_margin_pearson_r",
            "best_l2_margin_p",
            "best_l2_wrong_layer",
            "best_l2_wrong_depth",
            "best_l2_wrong_pearson_r",
            "best_l2_wrong_p",
            "best_cosdist_margin_layer",
            "best_cosdist_margin_depth",
            "best_cosdist_margin_pearson_r",
            "best_cosdist_margin_p",
            "best_cosdist_wrong_layer",
            "best_cosdist_wrong_depth",
            "best_cosdist_wrong_pearson_r",
            "best_cosdist_wrong_p",
        ],
    )

    plot_scatter(pair_rows, comparison_rows)
    plot_layerwise(layerwise_correlations)
    plot_comparison_table(comparison_rows)

    strongest = {}
    for row in comparison_rows:
        key = f"{row['model']}__{row['source']}"
        strongest[key] = {
            "best_l2_margin_layer": row["best_l2_margin_layer"],
            "best_l2_margin_depth": row["best_l2_margin_depth"],
            "best_l2_margin_pearson_r": row["best_l2_margin_pearson_r"],
            "best_l2_wrong_layer": row["best_l2_wrong_layer"],
            "best_l2_wrong_depth": row["best_l2_wrong_depth"],
            "best_l2_wrong_pearson_r": row["best_l2_wrong_pearson_r"],
            "final_l2_vs_margin_drop_pearson_r": row["final_l2_vs_margin_drop_pearson_r"],
            "final_l2_vs_incorrect_wrong_pearson_r": row["final_l2_vs_incorrect_wrong_pearson_r"],
        }
    summary = {
        "experiment_id": EXPERIMENT_ID,
        "input_experiment": "EXP-0011",
        "n_pairs": len(pair_rows),
        "n_layer_rows": len(layer_rows),
        "n_layerwise_correlation_rows": len(layerwise_correlations),
        "scipy_available_for_p_values": scipy_stats is not None,
        "model_source_comparison": comparison_rows,
        "strongest_l2_associations": strongest,
        "generated_files": [
            "pair_level_quality_links.csv",
            "layerwise_quality_correlations.csv",
            "model_source_comparison.csv",
            "representation_shift_vs_margin_drop.png",
            "layerwise_quality_correlations.png",
            "model_source_comparison_table.png",
            "summary.json",
        ],
    }
    with (OUTPUT_DIR / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
