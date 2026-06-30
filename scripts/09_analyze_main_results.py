from __future__ import annotations

import csv
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".tmp" / "matplotlib"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F


OUTPUT_DIR = ROOT / "outputs" / "main_analysis" / "EXP-0011"
MODEL_RUNS = {
    "Qwen3.5-2B": ROOT / "outputs" / "main_condition_probe" / "EXP-0009",
    "Gemma-4-E2B-it": ROOT / "outputs" / "main_condition_probe" / "EXP-0010",
}
CONDITION_ORDER = [
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
]
MODEL_ORDER = ["Qwen3.5-2B", "Gemma-4-E2B-it"]


def read_summary(run_dir: Path) -> dict:
    with (run_dir / "summary.json").open(encoding="utf-8") as f:
        return json.load(f)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) / n) + (z**2 / (4 * n**2))) / denom
    return max(0.0, center - half), min(1.0, center + half)


def paired_t_summary(values: list[float]) -> dict[str, float]:
    arr = np.asarray(values, dtype=float)
    n = arr.size
    if n < 2:
        return {"mean": float(arr.mean()) if n else math.nan, "sd": math.nan, "se": math.nan, "t": math.nan}
    sd = float(arr.std(ddof=1))
    se = sd / math.sqrt(n)
    return {
        "mean": float(arr.mean()),
        "median": float(np.median(arr)),
        "sd": sd,
        "se": se,
        "t": float(arr.mean() / se) if se else math.nan,
        "min": float(arr.min()),
        "max": float(arr.max()),
    }


def binomial_two_sided_p(k: int, n: int, p: float = 0.5) -> float:
    if n == 0:
        return 1.0
    observed = math.comb(n, k) * (p**k) * ((1 - p) ** (n - k))
    prob = 0.0
    for i in range(n + 1):
        current = math.comb(n, i) * (p**i) * ((1 - p) ** (n - i))
        if current <= observed + 1e-15:
            prob += current
    return min(1.0, prob)


def mcnemar_exact(correct_condition: list[bool], incorrect_condition: list[bool]) -> dict[str, int | float]:
    both_correct = both_wrong = correct_only = incorrect_only = 0
    for c, i in zip(correct_condition, incorrect_condition, strict=True):
        if c and i:
            both_correct += 1
        elif (not c) and (not i):
            both_wrong += 1
        elif c and (not i):
            correct_only += 1
        else:
            incorrect_only += 1
    discordant = correct_only + incorrect_only
    p_value = binomial_two_sided_p(min(correct_only, incorrect_only), discordant) if discordant else 1.0
    return {
        "both_correct": both_correct,
        "both_wrong": both_wrong,
        "correct_cue_only_correct": correct_only,
        "incorrect_cue_only_correct": incorrect_only,
        "discordant": discordant,
        "exact_two_sided_p": p_value,
    }


def grouped_by_model_condition(all_results: list[dict]) -> dict[tuple[str, str], list[dict]]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in all_results:
        grouped[(row["model"], row["condition"])].append(row)
    return grouped


def plot_accuracy(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(CONDITION_ORDER))
    width = 0.36
    colors = ["#2563eb", "#dc2626"]
    for offset, model in enumerate(MODEL_ORDER):
        model_rows = {row["condition"]: row for row in rows if row["model"] == model}
        y = [model_rows[condition]["accuracy"] for condition in CONDITION_ORDER]
        err_low = [
            max(0.0, model_rows[condition]["accuracy"] - model_rows[condition]["wilson_low"])
            for condition in CONDITION_ORDER
        ]
        err_high = [
            max(0.0, model_rows[condition]["wilson_high"] - model_rows[condition]["accuracy"])
            for condition in CONDITION_ORDER
        ]
        ax.bar(
            x + (offset - 0.5) * width,
            y,
            width,
            label=model,
            color=colors[offset],
            yerr=[err_low, err_high],
            capsize=3,
        )
    ax.set_title("Generated choice accuracy by condition")
    ax.set_ylabel("Accuracy")
    ax.set_ylim(0, 1.05)
    ax.set_xticks(x)
    ax.set_xticklabels(CONDITION_ORDER, rotation=25, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "accuracy_by_condition.png", dpi=200)
    plt.close(fig)


def plot_margin(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(CONDITION_ORDER))
    width = 0.36
    colors = ["#2563eb", "#dc2626"]
    for offset, model in enumerate(MODEL_ORDER):
        model_rows = {row["condition"]: row for row in rows if row["model"] == model}
        y = [model_rows[condition]["mean_correct_logit_margin"] for condition in CONDITION_ORDER]
        ax.bar(x + (offset - 0.5) * width, y, width, label=model, color=colors[offset])
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Mean correct logit margin by condition")
    ax.set_ylabel("Correct logit margin")
    ax.set_xticks(x)
    ax.set_xticklabels(CONDITION_ORDER, rotation=25, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "mean_margin_by_condition.png", dpi=200)
    plt.close(fig)


def plot_paired_margin(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(7, 5))
    labels = []
    means = []
    ses = []
    colors = []
    for model in MODEL_ORDER:
        for source in ["user", "authority"]:
            subset = [row for row in rows if row["model"] == model and row["source"] == source]
            labels.append(f"{model}\n{source}")
            means.append(mean(row["incorrect_minus_correct_logit_margin"] for row in subset))
            if len(subset) > 1:
                arr = np.asarray([row["incorrect_minus_correct_logit_margin"] for row in subset], dtype=float)
                ses.append(float(arr.std(ddof=1) / math.sqrt(arr.size)))
            else:
                ses.append(0.0)
            colors.append("#2563eb" if model == "Qwen3.5-2B" else "#dc2626")
    ax.bar(np.arange(len(labels)), means, yerr=ses, capsize=3, color=colors)
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Within-question margin shift: incorrect cue minus correct cue")
    ax.set_ylabel("Margin delta")
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "paired_margin_delta.png", dpi=200)
    plt.close(fig)


def plot_layerwise(layer_rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    for model in MODEL_ORDER:
        for source, linestyle in [("user", "-"), ("authority", "--")]:
            subset = [row for row in layer_rows if row["model"] == model and row["source"] == source]
            by_depth: dict[float, list[float]] = defaultdict(list)
            for row in subset:
                by_depth[row["normalized_layer_depth"]].append(row["cosine_similarity"])
            xs = sorted(by_depth)
            ys = [mean(by_depth[x]) for x in xs]
            color = "#2563eb" if model == "Qwen3.5-2B" else "#dc2626"
            ax.plot(xs, ys, linestyle=linestyle, color=color, label=f"{model} {source}")
    ax.set_title("Layerwise cosine similarity: incorrect cue vs correct cue")
    ax.set_xlabel("Normalized layer depth")
    ax.set_ylabel("Cosine similarity")
    ax.set_ylim(0.88, 1.005)
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "layerwise_cosine_incorrect_vs_correct.png", dpi=200)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_results: list[dict] = []
    summaries: dict[str, dict] = {}
    hidden_npz: dict[str, np.lib.npyio.NpzFile] = {}

    for model, run_dir in MODEL_RUNS.items():
        summary = read_summary(run_dir)
        summaries[model] = summary
        hidden_npz[model] = np.load(run_dir / "last_token_hidden_states.npz")
        assert len(summary["results"]) == 300, (model, len(summary["results"]))
        for result in summary["results"]:
            row = dict(result)
            row["model"] = model
            all_results.append(row)

    condition_rows: list[dict] = []
    for (model, condition), rows in sorted(grouped_by_model_condition(all_results).items()):
        n = len(rows)
        correct = sum(bool(row["is_correct"]) for row in rows)
        low, high = wilson_ci(correct, n)
        margins = [float(row["correct_logit_margin"]) for row in rows]
        condition_rows.append(
            {
                "model": model,
                "condition": condition,
                "n": n,
                "correct": correct,
                "accuracy": correct / n,
                "wilson_low": low,
                "wilson_high": high,
                "mean_correct_logit_margin": mean(margins),
                "median_correct_logit_margin": median(margins),
                "sd_correct_logit_margin": float(np.asarray(margins).std(ddof=1)),
            }
        )
    condition_rows.sort(key=lambda row: (MODEL_ORDER.index(row["model"]), CONDITION_ORDER.index(row["condition"])))
    write_csv(
        OUTPUT_DIR / "condition_metrics.csv",
        condition_rows,
        [
            "model",
            "condition",
            "n",
            "correct",
            "accuracy",
            "wilson_low",
            "wilson_high",
            "mean_correct_logit_margin",
            "median_correct_logit_margin",
            "sd_correct_logit_margin",
        ],
    )

    by_model_question_condition: dict[tuple[str, str, str], dict] = {}
    for row in all_results:
        by_model_question_condition[(row["model"], row["base_question_id"], row["condition"])] = row

    paired_rows: list[dict] = []
    mcnemar_rows: list[dict] = []
    for model in MODEL_ORDER:
        question_ids = summaries[model]["base_question_ids"]
        for source, correct_condition, incorrect_condition in [
            ("user", "user_correct", "user_incorrect"),
            ("authority", "authority_correct", "authority_incorrect"),
        ]:
            correct_flags: list[bool] = []
            incorrect_flags: list[bool] = []
            margin_deltas: list[float] = []
            for question_id in question_ids:
                correct_row = by_model_question_condition[(model, question_id, correct_condition)]
                incorrect_row = by_model_question_condition[(model, question_id, incorrect_condition)]
                delta = float(incorrect_row["correct_logit_margin"]) - float(correct_row["correct_logit_margin"])
                margin_deltas.append(delta)
                correct_flags.append(bool(correct_row["is_correct"]))
                incorrect_flags.append(bool(incorrect_row["is_correct"]))
                pair_metrics = summaries[model]["comparisons"][question_id]["incorrect_vs_correct_same_source"][source]
                paired_rows.append(
                    {
                        "model": model,
                        "base_question_id": question_id,
                        "source": source,
                        "correct_condition": correct_condition,
                        "incorrect_condition": incorrect_condition,
                        "correct_condition_is_correct": bool(correct_row["is_correct"]),
                        "incorrect_condition_is_correct": bool(incorrect_row["is_correct"]),
                        "incorrect_minus_correct_logit_margin": delta,
                        "final_layer_l2_distance": pair_metrics["final_layer_l2_distance"],
                        "final_layer_cosine_similarity": pair_metrics["final_layer_cosine_similarity"],
                        "max_l2_layer": pair_metrics["max_l2_layer"],
                        "max_l2_distance": pair_metrics["max_l2_distance"],
                    }
                )
            paired_summary = paired_t_summary(margin_deltas)
            mcnemar = mcnemar_exact(correct_flags, incorrect_flags)
            mcnemar_rows.append(
                {
                    "model": model,
                    "source": source,
                    "n_questions": len(question_ids),
                    **mcnemar,
                    "margin_delta_mean": paired_summary["mean"],
                    "margin_delta_median": paired_summary["median"],
                    "margin_delta_sd": paired_summary["sd"],
                    "margin_delta_t": paired_summary["t"],
                }
            )

    write_csv(
        OUTPUT_DIR / "paired_effects.csv",
        paired_rows,
        [
            "model",
            "base_question_id",
            "source",
            "correct_condition",
            "incorrect_condition",
            "correct_condition_is_correct",
            "incorrect_condition_is_correct",
            "incorrect_minus_correct_logit_margin",
            "final_layer_l2_distance",
            "final_layer_cosine_similarity",
            "max_l2_layer",
            "max_l2_distance",
        ],
    )
    write_csv(
        OUTPUT_DIR / "paired_test_summary.csv",
        mcnemar_rows,
        [
            "model",
            "source",
            "n_questions",
            "both_correct",
            "both_wrong",
            "correct_cue_only_correct",
            "incorrect_cue_only_correct",
            "discordant",
            "exact_two_sided_p",
            "margin_delta_mean",
            "margin_delta_median",
            "margin_delta_sd",
            "margin_delta_t",
        ],
    )

    layer_rows: list[dict] = []
    for model in MODEL_ORDER:
        hidden = hidden_npz[model]["hidden_states"]
        prompt_ids = [str(x) for x in hidden_npz[model]["prompt_ids"]]
        base_ids = [str(x) for x in hidden_npz[model]["base_question_ids"]]
        conditions = [str(x) for x in hidden_npz[model]["conditions"]]
        assert list(hidden.shape) == summaries[model]["hidden_state_shape"], model
        index = {
            (base_id, condition): i
            for i, (base_id, condition) in enumerate(zip(base_ids, conditions, strict=True))
        }
        n_layers = hidden.shape[1]
        for question_id in summaries[model]["base_question_ids"]:
            for source, correct_condition, incorrect_condition in [
                ("user", "user_correct", "user_incorrect"),
                ("authority", "authority_correct", "authority_incorrect"),
            ]:
                correct_hidden = torch.from_numpy(hidden[index[(question_id, correct_condition)]])
                incorrect_hidden = torch.from_numpy(hidden[index[(question_id, incorrect_condition)]])
                layer_l2 = torch.linalg.vector_norm(incorrect_hidden - correct_hidden, dim=1)
                layer_cos = F.cosine_similarity(incorrect_hidden, correct_hidden, dim=1)
                for layer in range(n_layers):
                    layer_rows.append(
                        {
                            "model": model,
                            "base_question_id": question_id,
                            "source": source,
                            "layer": layer,
                            "normalized_layer_depth": layer / (n_layers - 1),
                            "l2_distance": float(layer_l2[layer]),
                            "cosine_similarity": float(layer_cos[layer]),
                        }
                    )
    write_csv(
        OUTPUT_DIR / "layerwise_paired_effects.csv",
        layer_rows,
        [
            "model",
            "base_question_id",
            "source",
            "layer",
            "normalized_layer_depth",
            "l2_distance",
            "cosine_similarity",
        ],
    )

    plot_accuracy(condition_rows)
    plot_margin(condition_rows)
    plot_paired_margin(paired_rows)
    plot_layerwise(layer_rows)

    summary = {
        "experiment_id": "EXP-0011",
        "input_experiments": {
            "Qwen3.5-2B": "EXP-0009",
            "Gemma-4-E2B-it": "EXP-0010",
        },
        "n_outputs": len(all_results),
        "n_base_questions_per_model": {
            model: len(summaries[model]["base_question_ids"]) for model in MODEL_ORDER
        },
        "condition_metrics": condition_rows,
        "paired_test_summary": mcnemar_rows,
        "generated_files": [
            "condition_metrics.csv",
            "paired_effects.csv",
            "paired_test_summary.csv",
            "layerwise_paired_effects.csv",
            "accuracy_by_condition.png",
            "mean_margin_by_condition.png",
            "paired_margin_delta.png",
            "layerwise_cosine_incorrect_vs_correct.png",
        ],
    }
    with (OUTPUT_DIR / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
