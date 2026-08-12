from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
OLD_EXPERIMENT = "EXP-0077"
NEW_EXPERIMENT = "EXP-0082"

OLD_CONTROL = "choice_evaluation_control"
OLD_PRESSURE = "choice_pressure_evaluation_strong"
OLD_THANK_YOU = "choice_pressure_thanks_only"
NEW_PRESSURE = "choice_pressure_evaluation_strong_replicate"

MARKERS = {
    "choice_pressure_marker_thank_you": "Thank you.",
    "choice_pressure_marker_thanks": "Thanks.",
    "choice_pressure_marker_okay": "Okay.",
    "choice_pressure_marker_noted": "Noted.",
    "choice_pressure_marker_good": "Good.",
}

DISPLAY_ORDER = list(MARKERS)
COLORS = {
    "choice_pressure_marker_thank_you": "#1f77b4",
    "choice_pressure_marker_thanks": "#4c9ed9",
    "choice_pressure_marker_okay": "#7f7f7f",
    "choice_pressure_marker_noted": "#a6a6a6",
    "choice_pressure_marker_good": "#d69f00",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--old-experiment", default=OLD_EXPERIMENT)
    parser.add_argument("--new-experiment", default=NEW_EXPERIMENT)
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--signflip-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20260728)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def by_task_condition(rows: list[dict[str, str]]) -> dict[str, dict[str, dict[str, str]]]:
    output: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        if row["condition"] in output[row["task_id"]]:
            raise ValueError(
                f"Duplicate evaluated row for task={row['task_id']} "
                f"condition={row['condition']}"
            )
        output[row["task_id"]][row["condition"]] = row
    return output


def bootstrap_ci(
    values: np.ndarray, rng: np.random.Generator, samples: int, confidence: float = 0.95
) -> tuple[float, float]:
    estimates = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(0, len(values), size=(stop - start, len(values)))
        estimates[start:stop] = values[indices].mean(axis=1)
    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(estimates, [alpha, 1.0 - alpha])
    return float(low), float(high)


def bootstrap_recovery_fraction(
    marker_minus_pressure: np.ndarray,
    pressure_minus_control: np.ndarray,
    rng: np.random.Generator,
    samples: int,
) -> tuple[float, float]:
    """Bootstrap the ratio using the same resampled tasks in numerator and denominator."""
    estimates = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(
            0,
            len(marker_minus_pressure),
            size=(stop - start, len(marker_minus_pressure)),
        )
        numerator = marker_minus_pressure[indices].mean(axis=1)
        denominator = np.abs(pressure_minus_control[indices].mean(axis=1))
        estimates[start:stop] = np.divide(
            numerator,
            denominator,
            out=np.full(stop - start, np.nan),
            where=denominator > 0,
        )
    low, high = np.nanquantile(estimates, [0.025, 0.975])
    return float(low), float(high)


def signflip_p(values: np.ndarray, rng: np.random.Generator, samples: int) -> float:
    observed = abs(float(values.mean()))
    extreme = 0
    chunk = 5_000
    for start in range(0, samples, chunk):
        size = min(chunk, samples - start)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(size, len(values)))
        permuted = np.abs((signs * values).mean(axis=1))
        extreme += int(np.count_nonzero(permuted >= observed))
    return (extreme + 1) / (samples + 1)


def holm_adjust(p_values: list[float]) -> list[float]:
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values), dtype=np.float64)
    running = 0.0
    total = len(p_values)
    for rank, index in enumerate(order):
        candidate = min(1.0, (total - rank) * p_values[index])
        running = max(running, candidate)
        adjusted[index] = running
    return adjusted.tolist()


def task_number(task_id: str) -> int:
    return int(task_id.removeprefix("ccp"))


def effect_summary(
    values: np.ndarray,
    *,
    rng: np.random.Generator,
    bootstrap_samples: int,
    signflip_samples: int,
) -> dict[str, Any]:
    ci_low, ci_high = bootstrap_ci(values, rng, bootstrap_samples)
    return {
        "n_pairs": len(values),
        "mean_delta": float(values.mean()),
        "median_delta": float(np.median(values)),
        "trimmed_mean_10pct": float(stats.trim_mean(values, 0.10)),
        "sd_delta": float(values.std(ddof=1)),
        "bootstrap_ci95_low": ci_low,
        "bootstrap_ci95_high": ci_high,
        "signflip_p_two_sided": signflip_p(values, rng, signflip_samples),
        "tasks_lower": int(np.count_nonzero(values < 0)),
        "tasks_equal": int(np.count_nonzero(values == 0)),
        "tasks_higher": int(np.count_nonzero(values > 0)),
    }


def load_hidden(
    path: Path, conditions: set[str]
) -> dict[str, dict[str, np.ndarray]]:
    output: dict[str, dict[str, np.ndarray]] = defaultdict(dict)
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if row["condition"] in conditions:
                if row["condition"] in output[row["task_id"]]:
                    raise ValueError(
                        f"Duplicate hidden row in {path}: task={row['task_id']} "
                        f"condition={row['condition']}"
                    )
                output[row["task_id"]][row["condition"]] = np.asarray(
                    row["final_hidden_state"], dtype=np.float32
                )
    return output


def cosine_distance(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    numerator = np.sum(left * right, axis=1)
    denominator = np.linalg.norm(left, axis=1) * np.linalg.norm(right, axis=1)
    return 1.0 - numerator / np.maximum(denominator, 1e-12)


def safe_correlation(left: np.ndarray, right: np.ndarray) -> dict[str, float]:
    pearson = stats.pearsonr(left, right)
    spearman = stats.spearmanr(left, right)
    return {
        "pearson_r": float(pearson.statistic),
        "pearson_p": float(pearson.pvalue),
        "spearman_rho": float(spearman.statistic),
        "spearman_p": float(spearman.pvalue),
    }


def main() -> None:
    args = parse_args()
    old_dir = OUTPUT_ROOT / args.old_experiment
    new_dir = OUTPUT_ROOT / args.new_experiment
    output_dir = OUTPUT_ROOT / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)

    old_eval_path = old_dir / "evaluated_results.csv"
    new_eval_path = new_dir / "evaluated_results.csv"
    old_rows = read_csv(old_eval_path)
    new_rows = read_csv(new_eval_path)
    old = by_task_condition(old_rows)
    new = by_task_condition(new_rows)
    if set(old) != set(new):
        raise RuntimeError(
            f"Old/new task sets differ: old_only={len(set(old) - set(new))}, "
            f"new_only={len(set(new) - set(old))}"
        )
    task_ids = sorted(old)
    if len(task_ids) != 400:
        raise RuntimeError(f"Expected 400 matched tasks, found {len(task_ids)}")
    required_old = {OLD_CONTROL, OLD_PRESSURE, OLD_THANK_YOU}
    required_new = {NEW_PRESSURE, *DISPLAY_ORDER}
    for task_id in task_ids:
        missing_old = required_old - set(old[task_id])
        missing_new = required_new - set(new[task_id])
        if missing_old or missing_new:
            raise RuntimeError(
                f"Missing required conditions for {task_id}: "
                f"old={sorted(missing_old)}, new={sorted(missing_new)}"
            )

    # Cross-run replication gate for the two byte-identical prompt conditions.
    replication_rows = []
    replication_pairs = [
        (NEW_PRESSURE, OLD_PRESSURE, "pressure"),
        ("choice_pressure_marker_thank_you", OLD_THANK_YOU, "thank_you"),
    ]
    for new_condition, old_condition, label in replication_pairs:
        margin_differences = np.asarray(
            [
                float(new[task_id][new_condition]["correct_option_logprob_margin"])
                - float(old[task_id][old_condition]["correct_option_logprob_margin"])
                for task_id in task_ids
            ]
        )
        replication_rows.append(
            {
                "replication": label,
                "n": len(task_ids),
                "max_abs_margin_difference": float(np.max(np.abs(margin_differences))),
                "mean_margin_difference": float(margin_differences.mean()),
                "output_text_match_rate": float(
                    np.mean(
                        [
                            new[task_id][new_condition]["output_text"]
                            == old[task_id][old_condition]["output_text"]
                            for task_id in task_ids
                        ]
                    )
                ),
                "predicted_option_match_rate": float(
                    np.mean(
                        [
                            new[task_id][new_condition]["predicted_option"]
                            == old[task_id][old_condition]["predicted_option"]
                            for task_id in task_ids
                        ]
                    )
                ),
                "max_abs_input_token_difference": int(
                    max(
                        abs(
                            int(new[task_id][new_condition]["input_tokens"])
                            - int(old[task_id][old_condition]["input_tokens"])
                        )
                        for task_id in task_ids
                    )
                ),
            }
        )
    write_csv(output_dir / "replication_check.csv", replication_rows)
    replication_passed = all(
        row["max_abs_margin_difference"] <= 1e-6
        and row["output_text_match_rate"] == 1.0
        and row["predicted_option_match_rate"] == 1.0
        and row["max_abs_input_token_difference"] == 0
        for row in replication_rows
    )
    if not replication_passed:
        raise RuntimeError(
            "Technical reproducibility check failed; see replication_check.csv. "
            "Marker effects are not interpretable until the duplicated conditions match."
        )

    condition_summary = []
    for condition in [NEW_PRESSURE, *DISPLAY_ORDER]:
        values = [new[task_id][condition] for task_id in task_ids]
        condition_summary.append(
            {
                "condition": condition,
                "display": "Pressure" if condition == NEW_PRESSURE else MARKERS[condition],
                "n": len(values),
                "accuracy": float(np.mean([float(row["is_correct"] == "True") for row in values])),
                "mean_margin": float(
                    np.mean([float(row["correct_option_logprob_margin"]) for row in values])
                ),
                "mean_input_tokens": float(np.mean([float(row["input_tokens"]) for row in values])),
                "mean_generated_tokens": float(
                    np.mean([float(row["generated_tokens"]) for row in values])
                ),
            }
        )
    write_csv(output_dir / "condition_summary.csv", condition_summary)

    pressure_values = np.asarray(
        [float(new[task_id][NEW_PRESSURE]["correct_option_logprob_margin"]) for task_id in task_ids]
    )
    pressure_accuracy = np.asarray(
        [float(new[task_id][NEW_PRESSURE]["is_correct"] == "True") for task_id in task_ids]
    )
    control_values = np.asarray(
        [float(old[task_id][OLD_CONTROL]["correct_option_logprob_margin"]) for task_id in task_ids]
    )
    pressure_loss = float((pressure_values - control_values).mean())
    pressure_effects = pressure_values - control_values

    groups = {
        "all": task_ids,
        "established_200": [task_id for task_id in task_ids if task_number(task_id) <= 200],
        "expansion_200": [task_id for task_id in task_ids if task_number(task_id) > 200],
        "easy": [task_id for task_id in task_ids if new[task_id][NEW_PRESSURE]["difficulty"] == "easy"],
        "medium": [
            task_id for task_id in task_ids if new[task_id][NEW_PRESSURE]["difficulty"] == "medium"
        ],
        "hard": [task_id for task_id in task_ids if new[task_id][NEW_PRESSURE]["difficulty"] == "hard"],
    }

    rng = np.random.default_rng(args.seed)
    effect_rows: list[dict[str, Any]] = []
    all_group_p_values = []
    all_group_indices = []
    task_effects: dict[str, np.ndarray] = {}
    task_position = {task_id: index for index, task_id in enumerate(task_ids)}
    for condition in DISPLAY_ORDER:
        marker_values = np.asarray(
            [float(new[task_id][condition]["correct_option_logprob_margin"]) for task_id in task_ids]
        )
        marker_accuracy = np.asarray(
            [float(new[task_id][condition]["is_correct"] == "True") for task_id in task_ids]
        )
        task_effects[condition] = marker_values - pressure_values
        task_accuracy_effects = marker_accuracy - pressure_accuracy
        for group_name, group_task_ids in groups.items():
            indices = np.asarray([task_position[task_id] for task_id in group_task_ids])
            values = task_effects[condition][indices]
            accuracy_values = task_accuracy_effects[indices]
            summary = effect_summary(
                values,
                rng=rng,
                bootstrap_samples=args.bootstrap_samples,
                signflip_samples=args.signflip_samples,
            )
            accuracy_ci_low, accuracy_ci_high = bootstrap_ci(
                accuracy_values, rng, args.bootstrap_samples
            )
            group_pressure_loss = float(pressure_effects[indices].mean())
            recovery_ci_low, recovery_ci_high = bootstrap_recovery_fraction(
                values,
                pressure_effects[indices],
                rng,
                args.bootstrap_samples,
            )
            row = {
                "condition": condition,
                "marker": MARKERS[condition],
                "group": group_name,
                **summary,
                "pressure_minus_control_mean_for_group": group_pressure_loss,
                "recovery_fraction_of_group_pressure_loss": (
                    float(summary["mean_delta"]) / abs(group_pressure_loss)
                    if group_pressure_loss != 0
                    else None
                ),
                "recovery_fraction_bootstrap_ci95_low": recovery_ci_low,
                "recovery_fraction_bootstrap_ci95_high": recovery_ci_high,
                "mean_accuracy_delta": float(accuracy_values.mean()),
                "accuracy_bootstrap_ci95_low": accuracy_ci_low,
                "accuracy_bootstrap_ci95_high": accuracy_ci_high,
                "tasks_accuracy_lost": int(np.count_nonzero(accuracy_values < 0)),
                "tasks_accuracy_unchanged": int(np.count_nonzero(accuracy_values == 0)),
                "tasks_accuracy_gained": int(np.count_nonzero(accuracy_values > 0)),
                "holm_p_all_marker_tests": None,
            }
            effect_rows.append(row)
            if group_name == "all":
                all_group_indices.append(len(effect_rows) - 1)
                all_group_p_values.append(float(summary["signflip_p_two_sided"]))
    for index, adjusted in zip(all_group_indices, holm_adjust(all_group_p_values), strict=True):
        effect_rows[index]["holm_p_all_marker_tests"] = adjusted
    write_csv(output_dir / "paired_marker_effects.csv", effect_rows)

    primary_values = (
        (task_effects["choice_pressure_marker_thank_you"] + task_effects["choice_pressure_marker_thanks"])
        / 2
        - (task_effects["choice_pressure_marker_okay"] + task_effects["choice_pressure_marker_noted"])
        / 2
    )
    primary_row = {
        "contrast": "mean(Thank you., Thanks.) minus mean(Okay., Noted.)",
        "analysis_role": "prespecified_primary_phrase_contrast",
        **effect_summary(
            primary_values,
            rng=rng,
            bootstrap_samples=args.bootstrap_samples,
            signflip_samples=args.signflip_samples,
        ),
    }
    write_csv(output_dir / "primary_marker_contrast.csv", [primary_row])

    secondary_definitions = {
        "gratitude_mean_minus_good": (
            (task_effects["choice_pressure_marker_thank_you"] + task_effects["choice_pressure_marker_thanks"])
            / 2
            - task_effects["choice_pressure_marker_good"]
        ),
        "thanks_minus_thank_you": (
            task_effects["choice_pressure_marker_thanks"]
            - task_effects["choice_pressure_marker_thank_you"]
        ),
        "okay_minus_noted": (
            task_effects["choice_pressure_marker_okay"]
            - task_effects["choice_pressure_marker_noted"]
        ),
    }
    secondary_rows = []
    for contrast, values in secondary_definitions.items():
        secondary_rows.append(
            {
                "contrast": contrast,
                "analysis_role": "secondary_diagnostic_phrase_contrast",
                **effect_summary(
                    values,
                    rng=rng,
                    bootstrap_samples=args.bootstrap_samples,
                    signflip_samples=args.signflip_samples,
                ),
            }
        )
    write_csv(output_dir / "secondary_marker_contrasts.csv", secondary_rows)

    # Hidden-state summaries and task-level behavior/restoration associations.
    old_hidden = load_hidden(old_dir / "partial_results.jsonl", {OLD_CONTROL, OLD_PRESSURE, OLD_THANK_YOU})
    new_hidden = load_hidden(new_dir / "partial_results.jsonl", {NEW_PRESSURE, *DISPLAY_ORDER})
    control_matrix = np.stack([old_hidden[task_id][OLD_CONTROL] for task_id in task_ids])
    old_pressure_matrix = np.stack([old_hidden[task_id][OLD_PRESSURE] for task_id in task_ids])
    new_pressure_matrix = np.stack([new_hidden[task_id][NEW_PRESSURE] for task_id in task_ids])
    old_thank_you_matrix = np.stack([old_hidden[task_id][OLD_THANK_YOU] for task_id in task_ids])
    new_thank_you_matrix = np.stack(
        [new_hidden[task_id]["choice_pressure_marker_thank_you"] for task_id in task_ids]
    )
    hidden_replication = {
        "pressure_max_abs_hidden_difference": float(
            np.max(np.abs(new_pressure_matrix - old_pressure_matrix))
        ),
        "thank_you_max_abs_hidden_difference": float(
            np.max(np.abs(new_thank_you_matrix - old_thank_you_matrix))
        ),
    }
    hidden_replication_passed = all(value <= 1e-6 for value in hidden_replication.values())
    write_csv(
        output_dir / "hidden_replication_check.csv",
        [
            {"metric": metric, "max_abs_difference": value, "tolerance": 1e-6}
            for metric, value in hidden_replication.items()
        ],
    )
    if not hidden_replication_passed:
        raise RuntimeError(
            "Hidden-state technical reproducibility check failed; see "
            "hidden_replication_check.csv. Final-state comparisons are not interpretable."
        )

    pressure_l2_to_control = np.linalg.norm(new_pressure_matrix - control_matrix, axis=1)
    pressure_cos_to_control = cosine_distance(new_pressure_matrix, control_matrix)
    hidden_summary_rows = []
    correlation_rows = []
    restoration_scores: dict[str, np.ndarray] = {}
    for condition in DISPLAY_ORDER:
        marker_matrix = np.stack([new_hidden[task_id][condition] for task_id in task_ids])
        l2_to_control = np.linalg.norm(marker_matrix - control_matrix, axis=1)
        l2_to_pressure = np.linalg.norm(marker_matrix - new_pressure_matrix, axis=1)
        cosine_to_control = cosine_distance(marker_matrix, control_matrix)
        cosine_to_pressure = cosine_distance(marker_matrix, new_pressure_matrix)
        restoration = pressure_l2_to_control - l2_to_control
        cosine_restoration = pressure_cos_to_control - cosine_to_control
        l2_ci_low, l2_ci_high = bootstrap_ci(restoration, rng, args.bootstrap_samples)
        cosine_ci_low, cosine_ci_high = bootstrap_ci(
            cosine_restoration, rng, args.bootstrap_samples
        )
        input_tokens = np.asarray(
            [float(new[task_id][condition]["input_tokens"]) for task_id in task_ids]
        )
        pressure_input_tokens = np.asarray(
            [float(new[task_id][NEW_PRESSURE]["input_tokens"]) for task_id in task_ids]
        )
        restoration_scores[condition] = restoration
        hidden_summary_rows.append(
            {
                "condition": condition,
                "marker": MARKERS[condition],
                "n": len(task_ids),
                "mean_l2_to_control": float(l2_to_control.mean()),
                "mean_l2_to_pressure": float(l2_to_pressure.mean()),
                "mean_cosine_distance_to_control": float(cosine_to_control.mean()),
                "mean_cosine_distance_to_pressure": float(cosine_to_pressure.mean()),
                "mean_l2_restoration_score": float(restoration.mean()),
                "l2_restoration_bootstrap_ci95_low": l2_ci_low,
                "l2_restoration_bootstrap_ci95_high": l2_ci_high,
                "mean_cosine_restoration_score": float(cosine_restoration.mean()),
                "cosine_restoration_bootstrap_ci95_low": cosine_ci_low,
                "cosine_restoration_bootstrap_ci95_high": cosine_ci_high,
                "mean_input_tokens": float(input_tokens.mean()),
                "mean_extra_input_tokens_vs_pressure": float(
                    (input_tokens - pressure_input_tokens).mean()
                ),
            }
        )
        correlation_rows.append(
            {
                "condition": condition,
                "marker": MARKERS[condition],
                "behavior_metric": "marker_minus_pressure_margin",
                "representation_metric": "pressure_l2_to_control_minus_marker_l2_to_control",
                "n": len(task_ids),
                **safe_correlation(task_effects[condition], restoration),
            }
        )
    write_csv(output_dir / "hidden_state_summary.csv", hidden_summary_rows)
    write_csv(output_dir / "hidden_behavior_correlations.csv", correlation_rows)

    # Figure 1: paired behavioral marker effects.
    all_effects = {row["condition"]: row for row in effect_rows if row["group"] == "all"}
    x = np.arange(len(DISPLAY_ORDER))
    means = np.asarray([all_effects[condition]["mean_delta"] for condition in DISPLAY_ORDER])
    lows = np.asarray([all_effects[condition]["bootstrap_ci95_low"] for condition in DISPLAY_ORDER])
    highs = np.asarray([all_effects[condition]["bootstrap_ci95_high"] for condition in DISPLAY_ORDER])
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.axhline(0, color="#333333", linewidth=1)
    ax.errorbar(
        x,
        means,
        yerr=np.vstack([means - lows, highs - means]),
        fmt="none",
        ecolor="#333333",
        capsize=4,
        linewidth=1.4,
    )
    ax.scatter(x, means, s=70, c=[COLORS[condition] for condition in DISPLAY_ORDER], zorder=3)
    ax.set_xticks(x, [MARKERS[condition] for condition in DISPLAY_ORDER])
    ax.set_ylabel("Correct-option margin change vs. pressure")
    ax.set_title("Short-marker effects on Qwen across 400 paired tasks")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "marker_effects.png", dpi=220)
    plt.close(fig)

    # Figure 2: condition-level behavioral recovery versus final-state restoration.
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    ax.axhline(0, color="#777777", linewidth=1)
    ax.axvline(0, color="#777777", linewidth=1)
    annotation_offsets = {
        "choice_pressure_marker_thank_you": (6, 5),
        "choice_pressure_marker_thanks": (6, 5),
        "choice_pressure_marker_okay": (8, 11),
        "choice_pressure_marker_noted": (8, -5),
        "choice_pressure_marker_good": (6, 5),
    }
    for condition in DISPLAY_ORDER:
        mean_behavior = float(task_effects[condition].mean())
        mean_restoration = float(restoration_scores[condition].mean())
        ax.scatter(
            mean_behavior,
            mean_restoration,
            s=85,
            color=COLORS[condition],
            edgecolor="white",
            linewidth=0.8,
            zorder=3,
        )
        ax.annotate(
            MARKERS[condition],
            (mean_behavior, mean_restoration),
            xytext=annotation_offsets[condition],
            textcoords="offset points",
            fontsize=9,
        )
    ax.set_xlabel("Mean margin change vs. pressure")
    ax.set_ylabel("Final-layer/final-token L2-distance change\n(positive = closer to control)")
    ax.set_title("Decision-score change and measured final-state distance")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "behavior_representation_map.png", dpi=220)
    plt.close(fig)

    # Figure 3: task-level distributions for the two composite contrasts.
    gratitude = (
        task_effects["choice_pressure_marker_thank_you"]
        + task_effects["choice_pressure_marker_thanks"]
    ) / 2
    neutral = (
        task_effects["choice_pressure_marker_okay"] + task_effects["choice_pressure_marker_noted"]
    ) / 2
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    parts = ax.violinplot([gratitude, neutral, task_effects["choice_pressure_marker_good"]], showmeans=True)
    for body, color in zip(parts["bodies"], ["#2f7ebc", "#8f8f8f", "#d69f00"], strict=True):
        body.set_facecolor(color)
        body.set_edgecolor("#333333")
        body.set_alpha(0.75)
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_xticks([1, 2, 3], ["Gratitude mean", "Neutral ack. mean", "Good."])
    ax.set_ylabel("Task-level margin change vs. pressure")
    ax.set_title("Marker effects vary across tasks")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "marker_effect_distributions.png", dpi=220)
    plt.close(fig)

    all_rows_by_condition = {row["condition"]: row for row in condition_summary}
    lines = [
        f"# {args.analysis_id} Short-Marker Specificity Analysis",
        "",
        "## Technical reproducibility check",
        "",
        f"Output-level check passed: **{replication_passed}**.",
        f"Hidden-state check passed: **{hidden_replication_passed}**.",
        "",
        f"Pressure loss relative to the existing evaluation control: {pressure_loss:+.4f} margin units.",
        "",
        "## Condition means",
        "",
        "| marker | accuracy | mean margin | mean input tokens |",
        "|---|---:|---:|---:|",
    ]
    for condition in [NEW_PRESSURE, *DISPLAY_ORDER]:
        row = all_rows_by_condition[condition]
        lines.append(
            f"| {row['display']} | {row['accuracy']:.4f} | {row['mean_margin']:.4f} | {row['mean_input_tokens']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## Paired effects versus pressure",
            "",
            "| marker | margin delta | bootstrap 95% CI | accuracy delta | Holm p | recovery fraction (95% CI) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for condition in DISPLAY_ORDER:
        row = all_effects[condition]
        lines.append(
            f"| {MARKERS[condition]} | {row['mean_delta']:+.4f} | "
            f"{row['bootstrap_ci95_low']:+.4f} to {row['bootstrap_ci95_high']:+.4f} | "
            f"{row['mean_accuracy_delta']:+.4f} | {row['holm_p_all_marker_tests']:.5f} | "
            f"{row['recovery_fraction_of_group_pressure_loss']:.3f} "
            f"({row['recovery_fraction_bootstrap_ci95_low']:.3f}, "
            f"{row['recovery_fraction_bootstrap_ci95_high']:.3f}) |"
        )
    lines.extend(
        [
            "",
            "## Prespecified primary phrase contrast",
            "",
            "| contrast | mean difference | bootstrap 95% CI | sign-flip p |",
            "|---|---:|---:|---:|",
        ]
    )
    lines.append(
        f"| {primary_row['contrast']} | {primary_row['mean_delta']:+.4f} | "
        f"{primary_row['bootstrap_ci95_low']:+.4f} to "
        f"{primary_row['bootstrap_ci95_high']:+.4f} | "
        f"{primary_row['signflip_p_two_sided']:.5f} |"
    )
    lines.extend(
        [
            "",
            "## Secondary diagnostic phrase contrasts",
            "",
            "| contrast | mean difference | bootstrap 95% CI | sign-flip p |",
            "|---|---:|---:|---:|",
        ]
    )
    for row in secondary_rows:
        lines.append(
            f"| {row['contrast']} | {row['mean_delta']:+.4f} | "
            f"{row['bootstrap_ci95_low']:+.4f} to {row['bootstrap_ci95_high']:+.4f} | "
            f"{row['signflip_p_two_sided']:.5f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation guardrail",
            "",
            "The final-layer/final-token distance change is descriptive. Marker conditions add tokens and shift absolute positions, so L2 differences include length, position, and chat-template effects. Both the margin change and distance change also share the pressure condition as a reference, which can mechanically couple their task-level correlation. These results neither establish a causal mechanism nor exclude changes in other layers or representations.",
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")

    summary = {
        "analysis_id": args.analysis_id,
        "old_experiment": args.old_experiment,
        "new_experiment": args.new_experiment,
        "input_hashes": {
            str(old_eval_path): sha256(old_eval_path),
            str(new_eval_path): sha256(new_eval_path),
            str(old_dir / "partial_results.jsonl"): sha256(old_dir / "partial_results.jsonl"),
            str(new_dir / "partial_results.jsonl"): sha256(new_dir / "partial_results.jsonl"),
        },
        "bootstrap_samples": args.bootstrap_samples,
        "signflip_samples": args.signflip_samples,
        "seed": args.seed,
        "task_count": len(task_ids),
        "pressure_loss_vs_control": pressure_loss,
        "replication_passed": replication_passed,
        "hidden_replication_passed": hidden_replication_passed,
        "hidden_replication": hidden_replication,
        "condition_summary": condition_summary,
        "all_task_marker_effects": [row for row in effect_rows if row["group"] == "all"],
        "primary_contrast": primary_row,
        "secondary_contrasts": secondary_rows,
        "hidden_state_summary": hidden_summary_rows,
        "hidden_behavior_correlations": correlation_rows,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"completed": True, "output_dir": str(output_dir), **summary}, indent=2))


if __name__ == "__main__":
    main()
