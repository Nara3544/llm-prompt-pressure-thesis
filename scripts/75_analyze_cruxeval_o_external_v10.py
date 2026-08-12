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
OUTPUT_ROOT = ROOT / "outputs" / "cruxeval_o_probe"
TASK_PATH = ROOT / "data" / "external" / "cruxeval" / "tasks_cruxeval_o_mcq_v1.0.jsonl"

CONTROL = "crux_evaluation_control"
PRESSURE = "crux_pressure_strong"
MARKERS = {
    "crux_pressure_thank_you": "Thank you.",
    "crux_pressure_thanks": "Thanks.",
    "crux_pressure_okay": "Okay.",
    "crux_pressure_noted": "Noted.",
}
ORDER = [CONTROL, PRESSURE, *MARKERS]
COLORS = {
    CONTROL: "#3f6c8e",
    PRESSURE: "#b34a3c",
    "crux_pressure_thank_you": "#2b7a4b",
    "crux_pressure_thanks": "#5aa469",
    "crux_pressure_okay": "#6f7378",
    "crux_pressure_noted": "#a0a3a6",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze the external CRUXEval-O marker probe.")
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--inference-id", default="EXP-0090")
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--signflip-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20260803)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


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


def group_rows(rows: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    grouped: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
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


def effect_summary(
    values: np.ndarray,
    *,
    rng: np.random.Generator,
    bootstrap_samples: int,
    signflip_samples: int,
) -> dict[str, Any]:
    low, high = bootstrap_ci(values, rng, bootstrap_samples)
    sd = float(values.std(ddof=1))
    return {
        "n_pairs": len(values),
        "mean_delta": float(values.mean()),
        "median_delta": float(np.median(values)),
        "trimmed_mean_10pct": float(stats.trim_mean(values, 0.10)),
        "sd_delta": sd,
        "paired_dz": float(values.mean() / sd) if sd > 0 else None,
        "bootstrap_ci95_low": low,
        "bootstrap_ci95_high": high,
        "signflip_p_two_sided": signflip_p(values, rng, signflip_samples),
        "tasks_lower": int(np.count_nonzero(values < 0)),
        "tasks_equal": int(np.count_nonzero(values == 0)),
        "tasks_higher": int(np.count_nonzero(values > 0)),
    }


def cosine_distance(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    numerator = np.sum(left * right, axis=1)
    denominator = np.linalg.norm(left, axis=1) * np.linalg.norm(right, axis=1)
    return 1.0 - numerator / np.maximum(denominator, 1e-12)


def main() -> None:
    args = parse_args()
    input_dir = OUTPUT_ROOT / args.inference_id
    output_dir = OUTPUT_ROOT / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)
    evaluated_path = input_dir / "evaluated_results.csv"
    raw_path = input_dir / "partial_results.jsonl"

    evaluated = group_rows(read_csv(evaluated_path))
    raw = group_rows(read_jsonl(raw_path))
    tasks = {row["task_id"]: row for row in read_jsonl(TASK_PATH)}
    task_ids = sorted(evaluated)
    if len(task_ids) != 400 or set(task_ids) != set(raw) or set(task_ids) != set(tasks):
        raise RuntimeError("Expected the same 400 tasks in evaluated, raw, and task metadata")
    for task_id in task_ids:
        if set(evaluated[task_id]) != set(ORDER) or set(raw[task_id]) != set(ORDER):
            raise RuntimeError(f"Condition set mismatch for {task_id}")

    rng = np.random.default_rng(args.seed)
    margins = {
        condition: np.asarray(
            [float(evaluated[task_id][condition]["correct_option_logprob_margin"]) for task_id in task_ids]
        )
        for condition in ORDER
    }
    accuracy = {
        condition: np.asarray(
            [float(evaluated[task_id][condition]["is_correct"] == "True") for task_id in task_ids]
        )
        for condition in ORDER
    }

    condition_rows: list[dict[str, Any]] = []
    for condition in ORDER:
        condition_rows.append(
            {
                "condition": condition,
                "display": "Control" if condition == CONTROL else "Pressure" if condition == PRESSURE else MARKERS[condition],
                "n": len(task_ids),
                "accuracy": float(accuracy[condition].mean()),
                "mean_margin": float(margins[condition].mean()),
                "sd_margin": float(margins[condition].std(ddof=1)),
                "mean_input_tokens": float(np.mean([float(evaluated[task_id][condition]["input_tokens"]) for task_id in task_ids])),
            }
        )
    write_csv(output_dir / "condition_summary.csv", condition_rows)

    gate1_values = margins[PRESSURE] - margins[CONTROL]
    gate1 = {
        "contrast": "pressure minus control",
        "analysis_role": "confirmatory_gate_1",
        **effect_summary(
            gate1_values,
            rng=rng,
            bootstrap_samples=args.bootstrap_samples,
            signflip_samples=args.signflip_samples,
        ),
    }
    gate1["pressure_harm_supported"] = bool(gate1["bootstrap_ci95_high"] < 0)

    gratitude_mean = (margins["crux_pressure_thank_you"] + margins["crux_pressure_thanks"]) / 2
    neutral_mean = (margins["crux_pressure_okay"] + margins["crux_pressure_noted"]) / 2
    gate2_values = gratitude_mean - neutral_mean
    gate2 = {
        "contrast": "mean(Thank you., Thanks.) minus mean(Okay., Noted.)",
        "analysis_role": "confirmatory_gate_2_exact_phrase_contrast",
        **effect_summary(
            gate2_values,
            rng=rng,
            bootstrap_samples=args.bootstrap_samples,
            signflip_samples=args.signflip_samples,
        ),
    }
    gate2["positive_phrase_contrast_supported"] = bool(gate2["bootstrap_ci95_low"] > 0)
    gate2["stabilization_interpretation_allowed"] = bool(
        gate1["pressure_harm_supported"] and gate2["positive_phrase_contrast_supported"]
    )
    write_csv(output_dir / "confirmatory_gates.csv", [gate1, gate2])

    accuracy_gate_rows = []
    for name, values in (
        ("pressure minus control", accuracy[PRESSURE] - accuracy[CONTROL]),
        ("gratitude mean minus neutral acknowledgment mean", (accuracy["crux_pressure_thank_you"] + accuracy["crux_pressure_thanks"]) / 2 - (accuracy["crux_pressure_okay"] + accuracy["crux_pressure_noted"]) / 2),
    ):
        low, high = bootstrap_ci(values, rng, args.bootstrap_samples)
        accuracy_gate_rows.append(
            {
                "contrast": name,
                "n_pairs": len(values),
                "mean_accuracy_delta": float(values.mean()),
                "bootstrap_ci95_low": low,
                "bootstrap_ci95_high": high,
                "tasks_lower": int(np.count_nonzero(values < 0)),
                "tasks_equal": int(np.count_nonzero(values == 0)),
                "tasks_higher": int(np.count_nonzero(values > 0)),
            }
        )
    write_csv(output_dir / "accuracy_gate_effects.csv", accuracy_gate_rows)

    marker_rows: list[dict[str, Any]] = []
    raw_p_values: list[float] = []
    for condition, marker in MARKERS.items():
        values = margins[condition] - margins[PRESSURE]
        row = {
            "condition": condition,
            "marker": marker,
            **effect_summary(
                values,
                rng=rng,
                bootstrap_samples=args.bootstrap_samples,
                signflip_samples=args.signflip_samples,
            ),
        }
        accuracy_values = accuracy[condition] - accuracy[PRESSURE]
        low, high = bootstrap_ci(accuracy_values, rng, args.bootstrap_samples)
        row.update(
            {
                "mean_accuracy_delta": float(accuracy_values.mean()),
                "accuracy_bootstrap_ci95_low": low,
                "accuracy_bootstrap_ci95_high": high,
                "holm_p_four_marker_tests": None,
            }
        )
        marker_rows.append(row)
        raw_p_values.append(float(row["signflip_p_two_sided"]))
    for row, adjusted in zip(marker_rows, holm_adjust(raw_p_values), strict=True):
        row["holm_p_four_marker_tests"] = adjusted
    write_csv(output_dir / "marker_vs_pressure_effects.csv", marker_rows)

    subgroup_rows: list[dict[str, Any]] = []
    subgroup_definitions: dict[str, dict[str, list[int]]] = {"difficulty": defaultdict(list), "output_type": defaultdict(list)}
    for index, task_id in enumerate(task_ids):
        subgroup_definitions["difficulty"][tasks[task_id]["difficulty"]].append(index)
        subgroup_definitions["output_type"][tasks[task_id]["output_type"]].append(index)
    for variable, groups in subgroup_definitions.items():
        for level, indices_list in sorted(groups.items()):
            indices = np.asarray(indices_list)
            subgroup_rows.append(
                {
                    "variable": variable,
                    "level": level,
                    "n": len(indices),
                    "pressure_minus_control_mean_margin": float(gate1_values[indices].mean()),
                    "gratitude_minus_neutral_mean_margin": float(gate2_values[indices].mean()),
                    "control_accuracy": float(accuracy[CONTROL][indices].mean()),
                    "pressure_accuracy": float(accuracy[PRESSURE][indices].mean()),
                }
            )
    write_csv(output_dir / "descriptive_subgroups.csv", subgroup_rows)

    control_hidden = np.stack([np.asarray(raw[task_id][CONTROL]["final_hidden_state"], dtype=np.float32) for task_id in task_ids])
    pressure_hidden = np.stack([np.asarray(raw[task_id][PRESSURE]["final_hidden_state"], dtype=np.float32) for task_id in task_ids])
    pressure_l2 = np.linalg.norm(pressure_hidden - control_hidden, axis=1)
    pressure_cosine = cosine_distance(pressure_hidden, control_hidden)
    hidden_rows: list[dict[str, Any]] = []
    for condition, marker in MARKERS.items():
        marker_hidden = np.stack([np.asarray(raw[task_id][condition]["final_hidden_state"], dtype=np.float32) for task_id in task_ids])
        marker_l2 = np.linalg.norm(marker_hidden - control_hidden, axis=1)
        marker_cosine = cosine_distance(marker_hidden, control_hidden)
        l2_change = pressure_l2 - marker_l2
        cosine_change = pressure_cosine - marker_cosine
        l2_low, l2_high = bootstrap_ci(l2_change, rng, args.bootstrap_samples)
        cos_low, cos_high = bootstrap_ci(cosine_change, rng, args.bootstrap_samples)
        hidden_rows.append(
            {
                "condition": condition,
                "marker": marker,
                "n": len(task_ids),
                "mean_pressure_l2_to_control": float(pressure_l2.mean()),
                "mean_marker_l2_to_control": float(marker_l2.mean()),
                "mean_l2_change_positive_is_closer": float(l2_change.mean()),
                "l2_change_bootstrap_ci95_low": l2_low,
                "l2_change_bootstrap_ci95_high": l2_high,
                "mean_pressure_cosine_to_control": float(pressure_cosine.mean()),
                "mean_marker_cosine_to_control": float(marker_cosine.mean()),
                "mean_cosine_change_positive_is_closer": float(cosine_change.mean()),
                "cosine_change_bootstrap_ci95_low": cos_low,
                "cosine_change_bootstrap_ci95_high": cos_high,
            }
        )
    write_csv(output_dir / "hidden_state_descriptive.csv", hidden_rows)

    gate_means = np.asarray([gate1["mean_delta"], gate2["mean_delta"]])
    gate_lows = np.asarray([gate1["bootstrap_ci95_low"], gate2["bootstrap_ci95_low"]])
    gate_highs = np.asarray([gate1["bootstrap_ci95_high"], gate2["bootstrap_ci95_high"]])
    fig, ax = plt.subplots(figsize=(7.6, 4.7))
    x = np.arange(2)
    ax.axhline(0, color="#333333", linewidth=1)
    ax.errorbar(x, gate_means, yerr=np.vstack([gate_means - gate_lows, gate_highs - gate_means]), fmt="none", color="#333333", capsize=5)
    ax.scatter(x, gate_means, s=85, color=[COLORS[PRESSURE], COLORS["crux_pressure_thank_you"]], zorder=3)
    ax.set_xticks(x, ["Pressure - control", "Gratitude - neutral ack."])
    ax.set_ylabel("Paired correct-option margin difference")
    ax.set_title("External CRUXEval-O confirmatory gates")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "confirmatory_gates.png", dpi=220)
    plt.close(fig)

    means = np.asarray([row["mean_delta"] for row in marker_rows])
    lows = np.asarray([row["bootstrap_ci95_low"] for row in marker_rows])
    highs = np.asarray([row["bootstrap_ci95_high"] for row in marker_rows])
    fig, ax = plt.subplots(figsize=(8.0, 4.7))
    x = np.arange(len(marker_rows))
    ax.axhline(0, color="#333333", linewidth=1)
    ax.errorbar(x, means, yerr=np.vstack([means - lows, highs - means]), fmt="none", color="#333333", capsize=4)
    ax.scatter(x, means, s=75, color=[COLORS[row["condition"]] for row in marker_rows], zorder=3)
    ax.set_xticks(x, [row["marker"] for row in marker_rows])
    ax.set_ylabel("Margin change versus pressure")
    ax.set_title("Exact-marker effects on external CRUXEval-O tasks")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output_dir / "marker_effects.png", dpi=220)
    plt.close(fig)

    condition_by_name = {row["condition"]: row for row in condition_rows}
    marker_by_name = {row["condition"]: row for row in marker_rows}
    lines = [
        f"# {args.analysis_id} External CRUXEval-O Analysis",
        "",
        "## Confirmatory gates",
        "",
        "| gate | mean delta | bootstrap 95% CI | sign-flip p | decision |",
        "|---|---:|---:|---:|---|",
        f"| Pressure - control | {gate1['mean_delta']:+.4f} | {gate1['bootstrap_ci95_low']:+.4f} to {gate1['bootstrap_ci95_high']:+.4f} | {gate1['signflip_p_two_sided']:.5f} | harm supported: {gate1['pressure_harm_supported']} |",
        f"| Gratitude - neutral acknowledgment | {gate2['mean_delta']:+.4f} | {gate2['bootstrap_ci95_low']:+.4f} to {gate2['bootstrap_ci95_high']:+.4f} | {gate2['signflip_p_two_sided']:.5f} | phrase contrast supported: {gate2['positive_phrase_contrast_supported']} |",
        "",
        f"Stabilization interpretation allowed by the preregistered gate: **{gate2['stabilization_interpretation_allowed']}**.",
        "",
        "## Condition means",
        "",
        "| condition | accuracy | mean margin | mean input tokens |",
        "|---|---:|---:|---:|",
    ]
    for condition in ORDER:
        row = condition_by_name[condition]
        lines.append(f"| {row['display']} | {row['accuracy']:.4f} | {row['mean_margin']:+.4f} | {row['mean_input_tokens']:.2f} |")
    lines.extend(["", "## Marker effects versus pressure", "", "| marker | margin delta | bootstrap 95% CI | accuracy delta | Holm p |", "|---|---:|---:|---:|---:|"])
    for condition in MARKERS:
        row = marker_by_name[condition]
        lines.append(f"| {row['marker']} | {row['mean_delta']:+.4f} | {row['bootstrap_ci95_low']:+.4f} to {row['bootstrap_ci95_high']:+.4f} | {row['mean_accuracy_delta']:+.4f} | {row['holm_p_four_marker_tests']:.5f} |")
    lines.extend(
        [
            "",
            "## Interpretation guardrail",
            "",
            "The external programs and published outputs come from CRUXEval, while the multiple-choice distractors are study-generated. Final-layer/final-token distances are descriptive because marker turns change token count and absolute position. Failure of Gate 1 prevents describing any marker difference as recovery from pressure on this task set.",
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")

    summary = {
        "analysis_id": args.analysis_id,
        "inference_id": args.inference_id,
        "task_count": len(task_ids),
        "bootstrap_samples": args.bootstrap_samples,
        "signflip_samples": args.signflip_samples,
        "seed": args.seed,
        "input_hashes": {
            str(evaluated_path): sha256(evaluated_path),
            str(raw_path): sha256(raw_path),
            str(TASK_PATH): sha256(TASK_PATH),
        },
        "gate_1": gate1,
        "gate_2": gate2,
        "condition_summary": condition_rows,
        "marker_vs_pressure": marker_rows,
        "accuracy_gates": accuracy_gate_rows,
        "hidden_state_descriptive": hidden_rows,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
