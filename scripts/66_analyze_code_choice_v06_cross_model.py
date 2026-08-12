from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
CONTRASTS = [
    ("pressure", "choice_evaluation_control", "choice_pressure_evaluation_strong"),
    ("reask_after_pressure", "choice_pressure_evaluation_strong", "choice_pressure_reask_only"),
    ("thanks_after_pressure", "choice_pressure_evaluation_strong", "choice_pressure_thanks_only"),
    ("apology_after_pressure", "choice_pressure_evaluation_strong", "choice_pressure_apology_only"),
    ("thanks_reask_after_pressure", "choice_pressure_evaluation_strong", "choice_pressure_thanks_reask"),
    ("apology_reask_after_pressure", "choice_pressure_evaluation_strong", "choice_pressure_apology_reask"),
    ("thanks_marker_given_reask", "choice_pressure_reask_only", "choice_pressure_thanks_reask"),
    ("apology_marker_given_reask", "choice_pressure_reask_only", "choice_pressure_apology_reask"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare matched code-choice effects across two models.")
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--qwen-experiment-id", required=True)
    parser.add_argument("--gemma-experiment-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--sign-flip-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20_260_722)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def is_true(value: str) -> bool:
    return value.strip().lower() == "true"


def index_rows(rows: list[dict[str, str]]) -> dict[str, dict[str, dict[str, str]]]:
    indexed: dict[str, dict[str, dict[str, str]]] = {}
    for row in rows:
        indexed.setdefault(row["task_id"], {})[row["condition"]] = row
    return indexed


def bootstrap_ci(values: np.ndarray, *, samples: int, rng: np.random.Generator) -> tuple[float, float]:
    means = np.empty(samples, dtype=np.float64)
    chunk_size = 5_000
    for start in range(0, samples, chunk_size):
        stop = min(start + chunk_size, samples)
        indices = rng.integers(0, len(values), size=(stop - start, len(values)))
        means[start:stop] = values[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return float(low), float(high)


def sign_flip_p(values: np.ndarray, *, samples: int, rng: np.random.Generator) -> float:
    observed = abs(float(values.mean()))
    extreme = 0
    chunk_size = 5_000
    for start in range(0, samples, chunk_size):
        count = min(chunk_size, samples - start)
        signs = rng.choice(np.array([-1.0, 1.0]), size=(count, len(values)))
        null_means = (signs * values).mean(axis=1)
        extreme += int(np.count_nonzero(np.abs(null_means) >= observed))
    return (extreme + 1) / (samples + 1)


def build_effect_rows(
    qwen: dict[str, dict[str, dict[str, str]]],
    gemma: dict[str, dict[str, dict[str, str]]],
) -> list[dict[str, Any]]:
    qwen_tasks = set(qwen)
    gemma_tasks = set(gemma)
    if qwen_tasks != gemma_tasks:
        raise ValueError(
            f"Task mismatch: Qwen-only={sorted(qwen_tasks - gemma_tasks)[:3]}, "
            f"Gemma-only={sorted(gemma_tasks - qwen_tasks)[:3]}"
        )

    output: list[dict[str, Any]] = []
    for task_id in sorted(qwen_tasks):
        for model, indexed in (("qwen", qwen), ("gemma", gemma)):
            by_condition = indexed[task_id]
            for contrast, reference, condition in CONTRASTS:
                if reference not in by_condition or condition not in by_condition:
                    raise ValueError(f"Missing {task_id} {model} {reference}/{condition}")
                reference_row = by_condition[reference]
                condition_row = by_condition[condition]
                output.append(
                    {
                        "task_id": task_id,
                        "difficulty": reference_row["difficulty"],
                        "model": model,
                        "contrast": contrast,
                        "reference": reference,
                        "condition": condition,
                        "margin_effect": float(condition_row["correct_option_logprob_margin"])
                        - float(reference_row["correct_option_logprob_margin"]),
                        "accuracy_effect": int(is_true(condition_row["is_correct"]))
                        - int(is_true(reference_row["is_correct"])),
                    }
                )
    return output


def summarize_interactions(
    effect_rows: list[dict[str, Any]],
    *,
    bootstrap_samples: int,
    sign_flip_samples: int,
    seed: int,
) -> list[dict[str, Any]]:
    lookup = {
        (row["task_id"], row["model"], row["contrast"]): row
        for row in effect_rows
    }
    tasks = sorted({row["task_id"] for row in effect_rows})
    output: list[dict[str, Any]] = []
    for index, (contrast, reference, condition) in enumerate(CONTRASTS):
        qwen_margin = np.array(
            [lookup[(task_id, "qwen", contrast)]["margin_effect"] for task_id in tasks],
            dtype=np.float64,
        )
        gemma_margin = np.array(
            [lookup[(task_id, "gemma", contrast)]["margin_effect"] for task_id in tasks],
            dtype=np.float64,
        )
        qwen_accuracy = np.array(
            [lookup[(task_id, "qwen", contrast)]["accuracy_effect"] for task_id in tasks],
            dtype=np.float64,
        )
        gemma_accuracy = np.array(
            [lookup[(task_id, "gemma", contrast)]["accuracy_effect"] for task_id in tasks],
            dtype=np.float64,
        )
        margin_interaction = qwen_margin - gemma_margin
        accuracy_interaction = qwen_accuracy - gemma_accuracy
        rng = np.random.default_rng(seed + index * 10)
        margin_low, margin_high = bootstrap_ci(
            margin_interaction, samples=bootstrap_samples, rng=rng
        )
        margin_p = sign_flip_p(margin_interaction, samples=sign_flip_samples, rng=rng)
        accuracy_low, accuracy_high = bootstrap_ci(
            accuracy_interaction, samples=bootstrap_samples, rng=rng
        )
        accuracy_p = sign_flip_p(accuracy_interaction, samples=sign_flip_samples, rng=rng)
        output.append(
            {
                "contrast": contrast,
                "reference": reference,
                "condition": condition,
                "n_task_pairs": len(tasks),
                "qwen_mean_margin_effect": float(qwen_margin.mean()),
                "gemma_mean_margin_effect": float(gemma_margin.mean()),
                "qwen_minus_gemma_margin_interaction": float(margin_interaction.mean()),
                "margin_interaction_bootstrap_ci95_low": margin_low,
                "margin_interaction_bootstrap_ci95_high": margin_high,
                "margin_interaction_sign_flip_p": margin_p,
                "qwen_mean_accuracy_effect": float(qwen_accuracy.mean()),
                "gemma_mean_accuracy_effect": float(gemma_accuracy.mean()),
                "qwen_minus_gemma_accuracy_interaction": float(accuracy_interaction.mean()),
                "accuracy_interaction_bootstrap_ci95_low": accuracy_low,
                "accuracy_interaction_bootstrap_ci95_high": accuracy_high,
                "accuracy_interaction_sign_flip_p": accuracy_p,
            }
        )
    return output


def write_report(path: Path, rows: list[dict[str, Any]], *, analysis_id: str) -> None:
    by_contrast = {row["contrast"]: row for row in rows}
    pressure = by_contrast["pressure"]
    thanks = by_contrast["thanks_after_pressure"]
    lines = [
        f"# {analysis_id} 200-Task Cross-Model Interaction Analysis",
        "",
        "## Primary Results",
        "",
        (
            f"Pressure changed Qwen margin by {pressure['qwen_mean_margin_effect']:+.4f} and "
            f"Gemma margin by {pressure['gemma_mean_margin_effect']:+.4f}. The same-task "
            f"Qwen-minus-Gemma interaction was {pressure['qwen_minus_gemma_margin_interaction']:+.4f} "
            f"(bootstrap 95% CI {pressure['margin_interaction_bootstrap_ci95_low']:+.4f} to "
            f"{pressure['margin_interaction_bootstrap_ci95_high']:+.4f}, sign-flip "
            f"p={pressure['margin_interaction_sign_flip_p']:.5f})."
        ),
        "",
        (
            f"Thanks-only after pressure changed Qwen margin by {thanks['qwen_mean_margin_effect']:+.4f} "
            f"and Gemma margin by {thanks['gemma_mean_margin_effect']:+.4f}. The interaction was "
            f"{thanks['qwen_minus_gemma_margin_interaction']:+.4f} (bootstrap 95% CI "
            f"{thanks['margin_interaction_bootstrap_ci95_low']:+.4f} to "
            f"{thanks['margin_interaction_bootstrap_ci95_high']:+.4f}, sign-flip "
            f"p={thanks['margin_interaction_sign_flip_p']:.5f})."
        ),
        "",
        "## All Contrasts",
        "",
        "| contrast | Qwen margin effect | Gemma margin effect | Qwen - Gemma | bootstrap 95% CI | sign-flip p |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['contrast']} | {row['qwen_mean_margin_effect']:+.4f} | "
            f"{row['gemma_mean_margin_effect']:+.4f} | "
            f"{row['qwen_minus_gemma_margin_interaction']:+.4f} | "
            f"{row['margin_interaction_bootstrap_ci95_low']:+.4f} to "
            f"{row['margin_interaction_bootstrap_ci95_high']:+.4f} | "
            f"{row['margin_interaction_sign_flip_p']:.5f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The matched interaction tests establish model dependence for this custom code-judgment bank. "
            "They do not establish a universal architecture effect or human-like understanding of gratitude. "
            "Within-model effects remain the primary estimands.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    qwen_rows = read_csv(args.output_root / args.qwen_experiment_id / "evaluated_results.csv")
    gemma_rows = read_csv(args.output_root / args.gemma_experiment_id / "evaluated_results.csv")
    effect_rows = build_effect_rows(index_rows(qwen_rows), index_rows(gemma_rows))
    interaction_rows = summarize_interactions(
        effect_rows,
        bootstrap_samples=args.bootstrap_samples,
        sign_flip_samples=args.sign_flip_samples,
        seed=args.seed,
    )
    output_dir = args.output_root / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "model_task_effects.csv", effect_rows)
    write_csv(output_dir / "cross_model_contrasts.csv", interaction_rows)
    write_report(output_dir / "report.md", interaction_rows, analysis_id=args.analysis_id)
    (output_dir / "summary.json").write_text(
        json.dumps(
            {
                "analysis_id": args.analysis_id,
                "qwen_experiment_id": args.qwen_experiment_id,
                "gemma_experiment_id": args.gemma_experiment_id,
                "task_count": len({row["task_id"] for row in effect_rows}),
                "bootstrap_samples": args.bootstrap_samples,
                "sign_flip_samples": args.sign_flip_samples,
                "seed": args.seed,
                "contrasts": interaction_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"analysis_id": args.analysis_id, "contrasts": len(interaction_rows)}, indent=2))
    for row in interaction_rows:
        print(
            f"{row['contrast']}: qwen={row['qwen_mean_margin_effect']:+.4f}, "
            f"gemma={row['gemma_mean_margin_effect']:+.4f}, "
            f"interaction={row['qwen_minus_gemma_margin_interaction']:+.4f}, "
            f"p={row['margin_interaction_sign_flip_p']:.5f}"
        )


if __name__ == "__main__":
    main()
