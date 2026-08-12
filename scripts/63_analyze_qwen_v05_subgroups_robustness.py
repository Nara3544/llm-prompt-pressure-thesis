from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
CONTRASTS = {
    "pressure_degradation": ("choice_evaluation_control", "choice_pressure_evaluation_strong"),
    "thanks_only_recovery": ("choice_pressure_evaluation_strong", "choice_pressure_thanks_only"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--bootstrap-samples", type=int, default=50_000)
    parser.add_argument("--signflip-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20260716)
    return parser.parse_args()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def task_number(task_id: str) -> int:
    return int(task_id.removeprefix("ccp"))


def bootstrap_ci(values: np.ndarray, rng: np.random.Generator, samples: int) -> tuple[float, float]:
    means = np.empty(samples, dtype=np.float64)
    chunk = 5_000
    for start in range(0, samples, chunk):
        stop = min(samples, start + chunk)
        indices = rng.integers(0, len(values), size=(stop - start, len(values)))
        means[start:stop] = values[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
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


def main() -> None:
    args = parse_args()
    source = args.output_root / args.experiment_id / "evaluated_results.csv"
    output_dir = args.output_root / args.analysis_id
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = read_rows(source)

    by_task: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in rows:
        by_task[row["task_id"]][row["condition"]] = row

    task_meta = {
        task_id: {
            "number": task_number(task_id),
            "difficulty": next(iter(conditions.values()))["difficulty"],
        }
        for task_id, conditions in by_task.items()
    }
    max_task = max(meta["number"] for meta in task_meta.values())
    groups = {"all": sorted(by_task)}
    if max_task >= 400:
        groups.update(
            {
                "established_200": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 200),
                "expansion_200": sorted(task_id for task_id in by_task if 200 < task_meta[task_id]["number"] <= 400),
                "legacy_100": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 100),
                "confirmation_100": sorted(task_id for task_id in by_task if 100 < task_meta[task_id]["number"] <= 200),
                "expansion_201_300": sorted(task_id for task_id in by_task if 200 < task_meta[task_id]["number"] <= 300),
                "expansion_301_400": sorted(task_id for task_id in by_task if 300 < task_meta[task_id]["number"] <= 400),
                "pilot_60": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 60),
                "expansion_40": sorted(task_id for task_id in by_task if 60 < task_meta[task_id]["number"] <= 100),
            }
        )
    elif max_task >= 200:
        groups.update(
            {
                "legacy_100": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 100),
                "confirmation_100": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] > 100),
                "pilot_60": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 60),
                "expansion_40": sorted(task_id for task_id in by_task if 60 < task_meta[task_id]["number"] <= 100),
            }
        )
    else:
        groups.update(
            {
                "legacy_60": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] <= 60),
                "new_40": sorted(task_id for task_id in by_task if task_meta[task_id]["number"] > 60),
            }
        )
    groups.update(
        {
            "easy": sorted(task_id for task_id in by_task if task_meta[task_id]["difficulty"] == "easy"),
            "medium": sorted(task_id for task_id in by_task if task_meta[task_id]["difficulty"] == "medium"),
            "hard": sorted(task_id for task_id in by_task if task_meta[task_id]["difficulty"] == "hard"),
        }
    )

    rng = np.random.default_rng(args.seed)
    output_rows = []
    for contrast_name, (reference, condition) in CONTRASTS.items():
        for group_name, task_ids in groups.items():
            values = np.array(
                [
                    float(by_task[task_id][condition]["correct_option_logprob_margin"])
                    - float(by_task[task_id][reference]["correct_option_logprob_margin"])
                    for task_id in task_ids
                ],
                dtype=np.float64,
            )
            low, high = bootstrap_ci(values, rng, args.bootstrap_samples)
            output_rows.append(
                {
                    "contrast": contrast_name,
                    "reference": reference,
                    "condition": condition,
                    "group": group_name,
                    "n_pairs": len(values),
                    "mean_margin_delta": float(values.mean()),
                    "bootstrap_ci95_low": low,
                    "bootstrap_ci95_high": high,
                    "signflip_p_two_sided": signflip_p(values, rng, args.signflip_samples),
                    "tasks_lower": int(np.count_nonzero(values < 0)),
                    "tasks_equal": int(np.count_nonzero(values == 0)),
                    "tasks_higher": int(np.count_nonzero(values > 0)),
                }
            )

    csv_path = output_dir / "subgroup_robustness.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    lines = [
        f"# {args.analysis_id} Qwen {max_task}-Task Subgroup Robustness",
        "",
        "| contrast | group | n | mean delta | bootstrap 95% CI | sign-flip p | lower / equal / higher |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in output_rows:
        lines.append(
            f"| {row['contrast']} | {row['group']} | {row['n_pairs']} | "
            f"{row['mean_margin_delta']:.4f} | {row['bootstrap_ci95_low']:.4f} to {row['bootstrap_ci95_high']:.4f} | "
            f"{row['signflip_p_two_sided']:.5f} | {row['tasks_lower']} / {row['tasks_equal']} / {row['tasks_higher']} |"
        )
    (output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (output_dir / "summary.json").write_text(
        json.dumps(
            {
                "analysis_id": args.analysis_id,
                "source_experiment_id": args.experiment_id,
                "bootstrap_samples": args.bootstrap_samples,
                "signflip_samples": args.signflip_samples,
                "seed": args.seed,
                "rows": output_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    for row in output_rows:
        print(
            f"{row['contrast']} {row['group']}: n={row['n_pairs']} delta={row['mean_margin_delta']:.4f} "
            f"CI={row['bootstrap_ci95_low']:.4f},{row['bootstrap_ci95_high']:.4f} p={row['signflip_p_two_sided']:.5f}"
        )


if __name__ == "__main__":
    main()
