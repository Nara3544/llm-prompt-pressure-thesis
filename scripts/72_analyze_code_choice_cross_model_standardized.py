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

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
MODEL_EXPERIMENTS = {
    "Qwen3.5-2B": "EXP-0067",
    "Gemma-4-E2B-it": "EXP-0072",
}
CONTROL = "choice_evaluation_control"
PRESSURE = "choice_pressure_evaluation_strong"
THANKS = "choice_pressure_thanks_only"
CONTRASTS = {
    "pressure_minus_control": (CONTROL, PRESSURE),
    "thanks_minus_pressure": (PRESSURE, THANKS),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--seed", type=int, default=20260728)
    return parser.parse_args()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


EXPECTED_COLUMNS = {
    "prompt_id",
    "task_id",
    "dataset_version",
    "difficulty",
    "condition",
    "bug_type",
    "correct_option",
    "predicted_option",
    "is_correct",
    "correct_option_logprob_margin",
    "input_tokens",
    "generated_tokens",
    "output_text",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def index_rows(
    rows: list[dict[str, str]], model: str
) -> tuple[dict[str, dict[str, dict[str, str]]], str]:
    if not rows:
        raise ValueError(f"No evaluated rows for {model}")
    columns = set(rows[0])
    if columns != EXPECTED_COLUMNS:
        raise ValueError(
            f"Unexpected columns for {model}: "
            f"missing={sorted(EXPECTED_COLUMNS - columns)}, extra={sorted(columns - EXPECTED_COLUMNS)}"
        )
    output: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    prompt_ids: set[str] = set()
    for row in rows:
        if set(row) != EXPECTED_COLUMNS:
            raise ValueError(f"Inconsistent row schema for {model}: {row.get('prompt_id')}")
        if row["prompt_id"] in prompt_ids:
            raise ValueError(f"Duplicate prompt_id for {model}: {row['prompt_id']}")
        prompt_ids.add(row["prompt_id"])
        if row["condition"] in output[row["task_id"]]:
            raise ValueError(
                f"Duplicate task/condition for {model}: "
                f"{row['task_id']} / {row['condition']}"
            )
        output[row["task_id"]][row["condition"]] = row
    required = {CONTROL, PRESSURE, THANKS}
    for task_id, conditions in output.items():
        missing = required - set(conditions)
        if missing:
            raise ValueError(f"Missing conditions for {model}/{task_id}: {sorted(missing)}")
    dataset_versions = {row["dataset_version"] for row in rows}
    if len(dataset_versions) != 1:
        raise ValueError(f"Multiple dataset versions for {model}: {sorted(dataset_versions)}")
    return output, next(iter(dataset_versions))


def bootstrap_metrics(
    values: np.ndarray, rng: np.random.Generator, samples: int
) -> dict[str, tuple[float, float]]:
    mean_estimates = np.empty(samples, dtype=np.float64)
    dz_estimates = np.empty(samples, dtype=np.float64)
    sign_balance_estimates = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(0, len(values), size=(stop - start, len(values)))
        draws = values[indices]
        mean_estimates[start:stop] = draws.mean(axis=1)
        standard_deviations = draws.std(axis=1, ddof=1)
        dz_estimates[start:stop] = np.divide(
            draws.mean(axis=1),
            standard_deviations,
            out=np.full(stop - start, np.nan),
            where=standard_deviations > 0,
        )
        sign_balance_estimates[start:stop] = (
            np.sum(draws > 0, axis=1) - np.sum(draws < 0, axis=1)
        ) / len(values)
    output = {}
    for name, estimates in {
        "mean": mean_estimates,
        "paired_dz": dz_estimates,
        "sign_balance": sign_balance_estimates,
    }.items():
        low, high = np.nanquantile(estimates, [0.025, 0.975])
        output[name] = (float(low), float(high))
    return output


def bootstrap_paired_dz_interaction(
    qwen: np.ndarray,
    gemma: np.ndarray,
    rng: np.random.Generator,
    samples: int,
) -> tuple[float, float]:
    """Bootstrap dz(Qwen) - dz(Gemma), recomputing both SDs in every draw."""
    if len(qwen) != len(gemma):
        raise ValueError("Cross-model interaction requires matched task counts")
    estimates = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(0, len(qwen), size=(stop - start, len(qwen)))
        qwen_draws = qwen[indices]
        gemma_draws = gemma[indices]
        qwen_sd = qwen_draws.std(axis=1, ddof=1)
        gemma_sd = gemma_draws.std(axis=1, ddof=1)
        qwen_dz = np.divide(
            qwen_draws.mean(axis=1),
            qwen_sd,
            out=np.full(stop - start, np.nan),
            where=qwen_sd > 0,
        )
        gemma_dz = np.divide(
            gemma_draws.mean(axis=1),
            gemma_sd,
            out=np.full(stop - start, np.nan),
            where=gemma_sd > 0,
        )
        estimates[start:stop] = qwen_dz - gemma_dz
    low, high = np.nanquantile(estimates, [0.025, 0.975])
    return float(low), float(high)


def main() -> None:
    args = parse_args()
    output_dir = OUTPUT_ROOT / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    input_paths = {
        model: OUTPUT_ROOT / experiment / "evaluated_results.csv"
        for model, experiment in MODEL_EXPERIMENTS.items()
    }
    indexed = {}
    dataset_versions = {}
    for model, path in input_paths.items():
        indexed[model], dataset_versions[model] = index_rows(read_rows(path), model)
    if len(set(dataset_versions.values())) != 1:
        raise RuntimeError(f"Cross-model dataset versions differ: {dataset_versions}")
    task_sets = {model: set(rows) for model, rows in indexed.items()}
    if len({frozenset(task_ids) for task_ids in task_sets.values()}) != 1:
        raise RuntimeError(
            "Cross-model task sets differ: "
            + ", ".join(f"{model}={len(task_ids)}" for model, task_ids in task_sets.items())
        )
    task_ids = sorted(next(iter(task_sets.values())))
    if len(task_ids) != 200:
        raise RuntimeError(f"Expected 200 matched tasks, found {len(task_ids)}")
    metadata_fields = ("difficulty", "bug_type", "correct_option")
    qwen_rows = indexed["Qwen3.5-2B"]
    gemma_rows = indexed["Gemma-4-E2B-it"]
    for task_id in task_ids:
        for field in metadata_fields:
            qwen_value = qwen_rows[task_id][CONTROL][field]
            gemma_value = gemma_rows[task_id][CONTROL][field]
            if qwen_value != gemma_value:
                raise RuntimeError(
                    f"Task metadata mismatch for {task_id}/{field}: "
                    f"Qwen={qwen_value!r}, Gemma={gemma_value!r}"
                )

    result_rows: list[dict[str, Any]] = []
    deltas: dict[tuple[str, str], np.ndarray] = {}
    for model, rows in indexed.items():
        control_distribution = np.asarray(
            [float(rows[task_id][CONTROL]["correct_option_logprob_margin"]) for task_id in task_ids]
        )
        control_iqr = float(np.subtract(*np.quantile(control_distribution, [0.75, 0.25])))
        for contrast_name, (reference, condition) in CONTRASTS.items():
            values = np.asarray(
                [
                    float(rows[task_id][condition]["correct_option_logprob_margin"])
                    - float(rows[task_id][reference]["correct_option_logprob_margin"])
                    for task_id in task_ids
                ]
            )
            deltas[(model, contrast_name)] = values
            intervals = bootstrap_metrics(values, rng, args.bootstrap_samples)
            sd = float(values.std(ddof=1))
            result_rows.append(
                {
                    "model": model,
                    "source_experiment": MODEL_EXPERIMENTS[model],
                    "contrast": contrast_name,
                    "n_pairs": len(values),
                    "mean_raw_delta": float(values.mean()),
                    "mean_raw_ci95_low": intervals["mean"][0],
                    "mean_raw_ci95_high": intervals["mean"][1],
                    "median_raw_delta": float(np.median(values)),
                    "sd_paired_delta": sd,
                    "paired_dz": float(values.mean() / sd),
                    "paired_dz_ci95_low": intervals["paired_dz"][0],
                    "paired_dz_ci95_high": intervals["paired_dz"][1],
                    "control_margin_iqr": control_iqr,
                    "delta_per_control_iqr": float(values.mean() / control_iqr),
                    "tasks_lower": int(np.count_nonzero(values < 0)),
                    "tasks_equal": int(np.count_nonzero(values == 0)),
                    "tasks_higher": int(np.count_nonzero(values > 0)),
                    "sign_balance": float(
                        (np.count_nonzero(values > 0) - np.count_nonzero(values < 0)) / len(values)
                    ),
                    "sign_balance_ci95_low": intervals["sign_balance"][0],
                    "sign_balance_ci95_high": intervals["sign_balance"][1],
                }
            )
    write_csv(output_dir / "standardized_model_effects.csv", result_rows)

    # A paired, task-matched standardized interaction. Each bootstrap draw
    # recomputes each model's paired-delta SD before taking dz(Qwen) - dz(Gemma).
    interaction_rows = []
    for contrast_name in CONTRASTS:
        qwen = deltas[("Qwen3.5-2B", contrast_name)]
        gemma = deltas[("Gemma-4-E2B-it", contrast_name)]
        qwen_dz = float(qwen.mean() / qwen.std(ddof=1))
        gemma_dz = float(gemma.mean() / gemma.std(ddof=1))
        interaction_low, interaction_high = bootstrap_paired_dz_interaction(
            qwen, gemma, rng, args.bootstrap_samples
        )
        fixed_scale_task_difference = qwen / qwen.std(ddof=1) - gemma / gemma.std(ddof=1)
        interaction_rows.append(
            {
                "contrast": contrast_name,
                "n_matched_tasks": len(task_ids),
                "qwen_paired_dz": qwen_dz,
                "gemma_paired_dz": gemma_dz,
                "paired_dz_qwen_minus_gemma": qwen_dz - gemma_dz,
                "bootstrap_ci95_low": interaction_low,
                "bootstrap_ci95_high": interaction_high,
                "fixed_scale_tasks_qwen_lower": int(
                    np.count_nonzero(fixed_scale_task_difference < 0)
                ),
                "fixed_scale_tasks_equal": int(
                    np.count_nonzero(fixed_scale_task_difference == 0)
                ),
                "fixed_scale_tasks_qwen_higher": int(
                    np.count_nonzero(fixed_scale_task_difference > 0)
                ),
            }
        )
    write_csv(output_dir / "standardized_model_interactions.csv", interaction_rows)

    fig, ax = plt.subplots(figsize=(8.0, 4.9))
    positions = {"pressure_minus_control": 0, "thanks_minus_pressure": 1}
    offsets = {"Qwen3.5-2B": -0.13, "Gemma-4-E2B-it": 0.13}
    colors = {"Qwen3.5-2B": "#2f7ebc", "Gemma-4-E2B-it": "#d0802b"}
    for model in MODEL_EXPERIMENTS:
        model_rows = [row for row in result_rows if row["model"] == model]
        xs = [positions[row["contrast"]] + offsets[model] for row in model_rows]
        means = np.asarray([row["paired_dz"] for row in model_rows])
        lows = np.asarray([row["paired_dz_ci95_low"] for row in model_rows])
        highs = np.asarray([row["paired_dz_ci95_high"] for row in model_rows])
        ax.errorbar(
            xs,
            means,
            yerr=np.vstack([means - lows, highs - means]),
            fmt="o",
            color=colors[model],
            capsize=4,
            label=model,
        )
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_xticks([0, 1], ["Pressure - control", "Thank you - pressure"])
    ax.set_ylabel("Paired standardized effect (dz)")
    ax.set_title("The same dialogue manipulation reverses direction across models")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "standardized_cross_model_effects.png", dpi=220)
    plt.close(fig)

    lines = [
        f"# {args.analysis_id} Standardized Cross-Model Reanalysis",
        "",
        "Raw logit margins are not directly comparable across model families. This reanalysis therefore reports each model's paired standardized effect, sign balance, and control-IQR-scaled effect before presenting a task-matched dz interaction.",
        "",
        "| model | contrast | raw delta | paired dz (95% CI) | sign balance | delta / control IQR |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in result_rows:
        lines.append(
            f"| {row['model']} | {row['contrast']} | {row['mean_raw_delta']:+.4f} | "
            f"{row['paired_dz']:+.3f} ({row['paired_dz_ci95_low']:+.3f}, {row['paired_dz_ci95_high']:+.3f}) | "
            f"{row['sign_balance']:+.3f} | {row['delta_per_control_iqr']:+.3f} |"
        )
    lines.extend(
        [
            "",
            "## Task-matched standardized interactions",
            "",
            "| contrast | dz(Qwen) - dz(Gemma) | bootstrap 95% CI |",
            "|---|---:|---:|",
        ]
    )
    for row in interaction_rows:
        lines.append(
            f"| {row['contrast']} | {row['paired_dz_qwen_minus_gemma']:+.3f} | "
            f"{row['bootstrap_ci95_low']:+.3f} to {row['bootstrap_ci95_high']:+.3f} |"
        )
    lines.extend(
        [
            "",
            "The standardized results support a direction reversal, not a claim that one model is universally more pressure-sensitive. Only one checkpoint per family and one task bank were tested.",
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (output_dir / "summary.json").write_text(
        json.dumps(
            {
                "analysis_id": args.analysis_id,
                "model_experiments": MODEL_EXPERIMENTS,
                "dataset_versions": dataset_versions,
                "input_hashes": {model: sha256(path) for model, path in input_paths.items()},
                "task_count": len(task_ids),
                "bootstrap_samples": args.bootstrap_samples,
                "seed": args.seed,
                "effects": result_rows,
                "standardized_interactions": interaction_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"completed": True, "output_dir": str(output_dir)}, indent=2))


if __name__ == "__main__":
    main()
