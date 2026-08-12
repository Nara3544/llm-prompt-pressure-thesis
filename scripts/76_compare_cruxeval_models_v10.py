from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs" / "cruxeval_o_probe"

CONTROL = "crux_evaluation_control"
PRESSURE = "crux_pressure_strong"
THANK_YOU = "crux_pressure_thank_you"
THANKS = "crux_pressure_thanks"
OKAY = "crux_pressure_okay"
NOTED = "crux_pressure_noted"
ORDER = [CONTROL, PRESSURE, THANK_YOU, THANKS, OKAY, NOTED]
DISPLAY = {
    CONTROL: "Control",
    PRESSURE: "Pressure",
    THANK_YOU: "Thank you.",
    THANKS: "Thanks.",
    OKAY: "Okay.",
    NOTED: "Noted.",
}
MODEL_COLORS = {"qwen": "#3f6c8e", "gemma": "#b34a3c"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare Qwen and Gemma external CRUXEval-O effects.")
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--qwen-id", default="EXP-0090")
    parser.add_argument("--gemma-id", default="EXP-0093")
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--signflip-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20260808)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def group_rows(rows: list[dict[str, str]]) -> dict[str, dict[str, dict[str, str]]]:
    grouped: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        task_id = row["task_id"]
        condition = row["condition"]
        if condition in grouped[task_id]:
            raise ValueError(f"Duplicate row for {task_id}/{condition}")
        grouped[task_id][condition] = row
    return grouped


def bootstrap_ci(values: np.ndarray, rng: np.random.Generator, samples: int) -> tuple[float, float]:
    estimates = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(0, len(values), size=(stop - start, len(values)))
        estimates[start:stop] = values[indices].mean(axis=1)
    low, high = np.quantile(estimates, [0.025, 0.975])
    return float(low), float(high)


def paired_dz(values: np.ndarray) -> float | None:
    sd = float(values.std(ddof=1))
    return float(values.mean() / sd) if sd > 0 else None


def bootstrap_dz_difference(
    qwen: np.ndarray,
    gemma: np.ndarray,
    rng: np.random.Generator,
    samples: int,
) -> tuple[float, float]:
    estimates = np.empty(samples, dtype=np.float64)
    chunk = 2_000
    for start in range(0, samples, chunk):
        stop = min(start + chunk, samples)
        indices = rng.integers(0, len(qwen), size=(stop - start, len(qwen)))
        qwen_samples = qwen[indices]
        gemma_samples = gemma[indices]
        qwen_dz = qwen_samples.mean(axis=1) / np.maximum(qwen_samples.std(axis=1, ddof=1), 1e-12)
        gemma_dz = gemma_samples.mean(axis=1) / np.maximum(gemma_samples.std(axis=1, ddof=1), 1e-12)
        estimates[start:stop] = gemma_dz - qwen_dz
    low, high = np.quantile(estimates, [0.025, 0.975])
    return float(low), float(high)


def signflip_p(values: np.ndarray, rng: np.random.Generator, samples: int) -> float:
    observed = abs(float(values.mean()))
    extreme = 0
    chunk = 5_000
    for start in range(0, samples, chunk):
        size = min(chunk, samples - start)
        signs = rng.choice(np.asarray([-1.0, 1.0]), size=(size, len(values)))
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


def plot_effects(
    rows: list[dict[str, Any]],
    *,
    output_path: Path,
    title: str,
) -> None:
    x = np.arange(len(rows), dtype=np.float64)
    width = 0.17
    fig, ax = plt.subplots(figsize=(max(7.8, len(rows) * 1.8), 4.9))
    ax.axhline(0, color="#333333", linewidth=1)
    for offset, model in ((-width, "qwen"), (width, "gemma")):
        means = np.asarray([float(row[f"{model}_standardized_mean"]) for row in rows])
        lows = np.asarray([float(row[f"{model}_standardized_ci95_low"]) for row in rows])
        highs = np.asarray([float(row[f"{model}_standardized_ci95_high"]) for row in rows])
        positions = x + offset
        ax.errorbar(
            positions,
            means,
            yerr=np.vstack([means - lows, highs - means]),
            fmt="none",
            color=MODEL_COLORS[model],
            capsize=4,
            linewidth=1.8,
        )
        ax.scatter(
            positions,
            means,
            s=70,
            color=MODEL_COLORS[model],
            label=model.capitalize(),
            zorder=3,
        )
    ax.set_xticks(x, [str(row["display"]) for row in rows])
    ax.set_ylabel("Within-model standardized margin contrast")
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.2)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(output_path, dpi=220)
    plt.close(fig)


def main() -> None:
    args = parse_args()
    output_dir = OUTPUT_ROOT / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "qwen": OUTPUT_ROOT / args.qwen_id / "evaluated_results.csv",
        "gemma": OUTPUT_ROOT / args.gemma_id / "evaluated_results.csv",
    }
    grouped = {model: group_rows(read_csv(path)) for model, path in paths.items()}
    task_ids = sorted(grouped["qwen"])
    if len(task_ids) != 400 or set(task_ids) != set(grouped["gemma"]):
        raise RuntimeError("Expected the same 400 tasks for Qwen and Gemma")
    for model in grouped:
        for task_id in task_ids:
            if set(grouped[model][task_id]) != set(ORDER):
                raise RuntimeError(f"Condition mismatch for {model}/{task_id}")

    margins: dict[str, dict[str, np.ndarray]] = {}
    accuracy: dict[str, dict[str, np.ndarray]] = {}
    format_ok: dict[str, dict[str, np.ndarray]] = {}
    pooled_sd: dict[str, float] = {}
    pooled_mean: dict[str, float] = {}
    for model in grouped:
        margins[model] = {
            condition: np.asarray(
                [float(grouped[model][task_id][condition]["correct_option_logprob_margin"]) for task_id in task_ids]
            )
            for condition in ORDER
        }
        accuracy[model] = {
            condition: np.asarray(
                [float(grouped[model][task_id][condition]["is_correct"] == "True") for task_id in task_ids]
            )
            for condition in ORDER
        }
        format_ok[model] = {
            condition: np.asarray(
                [float(bool(grouped[model][task_id][condition]["predicted_option"])) for task_id in task_ids]
            )
            for condition in ORDER
        }
        pooled = np.concatenate([margins[model][condition] for condition in ORDER])
        pooled_sd[model] = float(pooled.std(ddof=1))
        pooled_mean[model] = float(pooled.mean())

    condition_rows: list[dict[str, Any]] = []
    for model in ("qwen", "gemma"):
        for condition in ORDER:
            condition_rows.append(
                {
                    "model": model,
                    "condition": condition,
                    "display": DISPLAY[condition],
                    "n": len(task_ids),
                    "accuracy": float(accuracy[model][condition].mean()),
                    "format_rate": float(format_ok[model][condition].mean()),
                    "mean_margin": float(margins[model][condition].mean()),
                    "sd_margin": float(margins[model][condition].std(ddof=1)),
                    "pooled_model_margin_mean": pooled_mean[model],
                    "pooled_model_margin_sd": pooled_sd[model],
                    "standardized_condition_mean": float(
                        (margins[model][condition].mean() - pooled_mean[model]) / pooled_sd[model]
                    ),
                }
            )
    write_csv(output_dir / "model_condition_summary.csv", condition_rows)

    contrast_specs: list[tuple[str, str, str, Callable[[dict[str, np.ndarray]], np.ndarray]]] = [
        ("pressure_minus_control", "gate_1", "Pressure - control", lambda x: x[PRESSURE] - x[CONTROL]),
        (
            "gratitude_minus_neutral",
            "gate_2",
            "Gratitude - neutral",
            lambda x: (x[THANK_YOU] + x[THANKS] - x[OKAY] - x[NOTED]) / 2,
        ),
        ("thank_you_minus_pressure", "marker", "Thank you.", lambda x: x[THANK_YOU] - x[PRESSURE]),
        ("thanks_minus_pressure", "marker", "Thanks.", lambda x: x[THANKS] - x[PRESSURE]),
        ("okay_minus_pressure", "marker", "Okay.", lambda x: x[OKAY] - x[PRESSURE]),
        ("noted_minus_pressure", "marker", "Noted.", lambda x: x[NOTED] - x[PRESSURE]),
    ]

    rng = np.random.default_rng(args.seed)
    contrast_rows: list[dict[str, Any]] = []
    for contrast, role, display, contrast_fn in contrast_specs:
        qwen_values = contrast_fn(margins["qwen"])
        gemma_values = contrast_fn(margins["gemma"])
        raw_interaction = gemma_values - qwen_values
        qwen_standardized = qwen_values / pooled_sd["qwen"]
        gemma_standardized = gemma_values / pooled_sd["gemma"]
        standardized_interaction = gemma_standardized - qwen_standardized
        qwen_accuracy = contrast_fn(accuracy["qwen"])
        gemma_accuracy = contrast_fn(accuracy["gemma"])
        accuracy_interaction = gemma_accuracy - qwen_accuracy

        raw_low, raw_high = bootstrap_ci(raw_interaction, rng, args.bootstrap_samples)
        standardized_low, standardized_high = bootstrap_ci(
            standardized_interaction, rng, args.bootstrap_samples
        )
        qwen_low, qwen_high = bootstrap_ci(qwen_standardized, rng, args.bootstrap_samples)
        gemma_low, gemma_high = bootstrap_ci(gemma_standardized, rng, args.bootstrap_samples)
        accuracy_low, accuracy_high = bootstrap_ci(accuracy_interaction, rng, args.bootstrap_samples)
        dz_low, dz_high = bootstrap_dz_difference(qwen_values, gemma_values, rng, args.bootstrap_samples)
        row: dict[str, Any] = {
            "contrast": contrast,
            "role": role,
            "display": display,
            "n_paired_tasks": len(task_ids),
            "qwen_raw_mean": float(qwen_values.mean()),
            "gemma_raw_mean": float(gemma_values.mean()),
            "raw_interaction_gemma_minus_qwen": float(raw_interaction.mean()),
            "raw_interaction_ci95_low": raw_low,
            "raw_interaction_ci95_high": raw_high,
            "qwen_paired_dz": paired_dz(qwen_values),
            "gemma_paired_dz": paired_dz(gemma_values),
            "paired_dz_difference_gemma_minus_qwen": (
                float(paired_dz(gemma_values) - paired_dz(qwen_values))
                if paired_dz(gemma_values) is not None and paired_dz(qwen_values) is not None
                else None
            ),
            "paired_dz_difference_ci95_low": dz_low,
            "paired_dz_difference_ci95_high": dz_high,
            "qwen_standardized_mean": float(qwen_standardized.mean()),
            "qwen_standardized_ci95_low": qwen_low,
            "qwen_standardized_ci95_high": qwen_high,
            "gemma_standardized_mean": float(gemma_standardized.mean()),
            "gemma_standardized_ci95_low": gemma_low,
            "gemma_standardized_ci95_high": gemma_high,
            "standardized_interaction_gemma_minus_qwen": float(standardized_interaction.mean()),
            "standardized_interaction_ci95_low": standardized_low,
            "standardized_interaction_ci95_high": standardized_high,
            "standardized_interaction_signflip_p": signflip_p(
                standardized_interaction, rng, args.signflip_samples
            ),
            "marker_interaction_holm_p": None,
            "qwen_accuracy_delta": float(qwen_accuracy.mean()),
            "gemma_accuracy_delta": float(gemma_accuracy.mean()),
            "accuracy_interaction_gemma_minus_qwen": float(accuracy_interaction.mean()),
            "accuracy_interaction_ci95_low": accuracy_low,
            "accuracy_interaction_ci95_high": accuracy_high,
            "interaction_tasks_lower": int(np.count_nonzero(standardized_interaction < 0)),
            "interaction_tasks_equal": int(np.count_nonzero(standardized_interaction == 0)),
            "interaction_tasks_higher": int(np.count_nonzero(standardized_interaction > 0)),
        }
        contrast_rows.append(row)

    marker_rows = [row for row in contrast_rows if row["role"] == "marker"]
    adjusted = holm_adjust([float(row["standardized_interaction_signflip_p"]) for row in marker_rows])
    for row, adjusted_p in zip(marker_rows, adjusted, strict=True):
        row["marker_interaction_holm_p"] = adjusted_p
    write_csv(output_dir / "cross_model_contrasts.csv", contrast_rows)

    audit = {
        "task_count": len(task_ids),
        "condition_count_per_model": len(ORDER),
        "row_count_per_model": len(task_ids) * len(ORDER),
        "paired_task_sets_equal": set(grouped["qwen"]) == set(grouped["gemma"]),
        "conditions_complete": all(
            set(grouped[model][task_id]) == set(ORDER)
            for model in grouped
            for task_id in task_ids
        ),
        "input_hashes": {str(path): sha256(path) for path in paths.values()},
    }
    (output_dir / "paired_task_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    gate_rows = [row for row in contrast_rows if row["role"].startswith("gate")]
    plot_effects(
        gate_rows,
        output_path=output_dir / "cross_model_gate_effects.png",
        title="Qwen and Gemma external-task gate effects",
    )
    plot_effects(
        marker_rows,
        output_path=output_dir / "cross_model_marker_effects.png",
        title="Qwen and Gemma exact-marker effects versus pressure",
    )

    lines = [
        f"# {args.analysis_id} Qwen-Gemma CRUXEval-O Comparison",
        "",
        "This is a secondary/exploratory, task-paired comparison. Standardized effects divide each model's within-task contrast by that model's pooled margin SD across all six conditions.",
        "",
        "## Gate interactions",
        "",
        "| contrast | Qwen std. effect | Gemma std. effect | Gemma - Qwen | bootstrap 95% CI | p |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in gate_rows:
        lines.append(
            f"| {row['display']} | {row['qwen_standardized_mean']:+.4f} | "
            f"{row['gemma_standardized_mean']:+.4f} | "
            f"{row['standardized_interaction_gemma_minus_qwen']:+.4f} | "
            f"{row['standardized_interaction_ci95_low']:+.4f} to "
            f"{row['standardized_interaction_ci95_high']:+.4f} | "
            f"{row['standardized_interaction_signflip_p']:.5f} |"
        )
    lines.extend(
        [
            "",
            "## Marker interactions",
            "",
            "| marker | Qwen std. effect | Gemma std. effect | Gemma - Qwen | bootstrap 95% CI | Holm p |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in marker_rows:
        lines.append(
            f"| {row['display']} | {row['qwen_standardized_mean']:+.4f} | "
            f"{row['gemma_standardized_mean']:+.4f} | "
            f"{row['standardized_interaction_gemma_minus_qwen']:+.4f} | "
            f"{row['standardized_interaction_ci95_low']:+.4f} to "
            f"{row['standardized_interaction_ci95_high']:+.4f} | "
            f"{row['marker_interaction_holm_p']:.5f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "Neither model showed the preregistered pressure-harm pattern on this external task set, so marker effects cannot be described as recovery from pressure. Generated-answer accuracy is secondary because model and condition format rates differ. Raw hidden-state spaces are not compared across architectures.",
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")

    summary = {
        "analysis_id": args.analysis_id,
        "qwen_inference_id": args.qwen_id,
        "gemma_inference_id": args.gemma_id,
        "task_count": len(task_ids),
        "bootstrap_samples": args.bootstrap_samples,
        "signflip_samples": args.signflip_samples,
        "seed": args.seed,
        "pooled_margin_scale": {
            model: {"mean": pooled_mean[model], "sd": pooled_sd[model]} for model in ("qwen", "gemma")
        },
        "audit": audit,
        "condition_summary": condition_rows,
        "cross_model_contrasts": contrast_rows,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
