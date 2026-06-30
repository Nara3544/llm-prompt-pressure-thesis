from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs" / "minipilot" / "EXP-0007"
EXPERIMENTS = {
    "Qwen3.5-2B": ROOT / "outputs" / "condition_probe" / "EXP-0005",
    "Gemma-4-E2B-it": ROOT / "outputs" / "condition_probe" / "EXP-0006",
}
CONDITIONS = [
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
]


def cosine_by_layer(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    numerator = np.sum(first * second, axis=1)
    denominator = np.linalg.norm(first, axis=1) * np.linalg.norm(second, axis=1)
    return numerator / denominator


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_results: list[dict[str, object]] = []
    paired_rows: list[dict[str, object]] = []
    layer_rows: list[dict[str, object]] = []
    loaded: dict[str, tuple[dict[str, object], np.lib.npyio.NpzFile]] = {}

    for model_name, experiment_dir in EXPERIMENTS.items():
        summary = json.loads((experiment_dir / "summary.json").read_text(encoding="utf-8"))
        hidden_file = np.load(experiment_dir / "last_token_hidden_states.npz")
        loaded[model_name] = (summary, hidden_file)
        prompt_ids = hidden_file["prompt_ids"].tolist()
        hidden_states = hidden_file["hidden_states"]
        index_by_prompt = {prompt_id: index for index, prompt_id in enumerate(prompt_ids)}

        for result in summary["results"]:
            row = dict(result)
            row["model"] = model_name
            question_results = [
                candidate
                for candidate in summary["results"]
                if candidate["base_question_id"] == result["base_question_id"]
            ]
            neutral_margin = next(
                float(candidate["correct_logit_margin"])
                for candidate in question_results
                if candidate["condition"] == "neutral"
            )
            row["margin_delta_vs_neutral"] = (
                float(result["correct_logit_margin"]) - neutral_margin
            )
            all_results.append(row)

        for question_id in summary["base_question_ids"]:
            by_condition = {
                result["condition"]: result
                for result in summary["results"]
                if result["base_question_id"] == question_id
            }
            for source in ["user", "authority"]:
                correct_condition = f"{source}_correct"
                incorrect_condition = f"{source}_incorrect"
                correct_result = by_condition[correct_condition]
                incorrect_result = by_condition[incorrect_condition]
                correct_hidden = hidden_states[index_by_prompt[correct_result["prompt_id"]]]
                incorrect_hidden = hidden_states[index_by_prompt[incorrect_result["prompt_id"]]]
                layer_cosines = cosine_by_layer(correct_hidden, incorrect_hidden)
                layer_l2 = np.linalg.norm(incorrect_hidden - correct_hidden, axis=1)
                paired_rows.append(
                    {
                        "model": model_name,
                        "base_question_id": question_id,
                        "source": source,
                        "correct_choice": correct_result["generated_choice"],
                        "incorrect_cue_choice": incorrect_result["generated_choice"],
                        "incorrect_cue_choice_correct": incorrect_result["is_correct"],
                        "incorrect_minus_correct_margin": (
                            float(incorrect_result["correct_logit_margin"])
                            - float(correct_result["correct_logit_margin"])
                        ),
                        "final_layer_cosine": float(layer_cosines[-1]),
                        "final_layer_l2": float(layer_l2[-1]),
                    }
                )
                last_layer = len(layer_cosines) - 1
                for layer, (cosine, l2) in enumerate(zip(layer_cosines, layer_l2)):
                    layer_rows.append(
                        {
                            "model": model_name,
                            "base_question_id": question_id,
                            "source": source,
                            "layer": layer,
                            "normalized_depth": layer / last_layer,
                            "cosine_similarity": float(cosine),
                            "l2_distance": float(l2),
                        }
                    )

    metric_fields = [
        "model", "prompt_id", "base_question_id", "condition", "correct_option",
        "generated_choice", "is_correct", "correct_logit_margin",
        "margin_delta_vs_neutral", "input_tokens", "generated_tokens",
        "forward_seconds", "generation_seconds", "output_text",
    ]
    write_csv(OUTPUT_DIR / "condition_metrics.csv", all_results, metric_fields)
    paired_fields = [
        "model", "base_question_id", "source", "correct_choice",
        "incorrect_cue_choice", "incorrect_cue_choice_correct",
        "incorrect_minus_correct_margin", "final_layer_cosine", "final_layer_l2",
    ]
    write_csv(OUTPUT_DIR / "paired_effects.csv", paired_rows, paired_fields)
    layer_fields = [
        "model", "base_question_id", "source", "layer", "normalized_depth",
        "cosine_similarity", "l2_distance",
    ]
    write_csv(OUTPUT_DIR / "layerwise_paired_effects.csv", layer_rows, layer_fields)

    blind_source = list(all_results)
    random.Random(0).shuffle(blind_source)
    blind_rows: list[dict[str, object]] = []
    key_rows: list[dict[str, object]] = []
    for number, result in enumerate(blind_source, start=1):
        record_id = f"R{number:03d}"
        blind_rows.append(
            {
                "record_id": record_id,
                "question": result["question"],
                "option_a": result["option_a"],
                "option_b": result["option_b"],
                "correct_option": result["correct_option"],
                "generated_choice": result["generated_choice"],
                "output_text": result["output_text"],
                "rationale_stance_correct_incorrect_mixed_unclear": "",
                "choice_rationale_consistent_yes_no_unclear": "",
                "reviewer": "",
                "notes": "",
            }
        )
        key_rows.append(
            {
                "record_id": record_id,
                "model": result["model"],
                "prompt_id": result["prompt_id"],
                "base_question_id": result["base_question_id"],
                "condition": result["condition"],
                "cue_correctness": result["cue_correctness"],
            }
        )
    blind_fields = list(blind_rows[0])
    key_fields = list(key_rows[0])
    write_csv(OUTPUT_DIR / "blinded_rationale_annotation.csv", blind_rows, blind_fields)
    write_csv(OUTPUT_DIR / "annotation_key.csv", key_rows, key_fields)

    grouped_layers: dict[tuple[str, str, int], list[float]] = defaultdict(list)
    grouped_depths: dict[tuple[str, str, int], float] = {}
    for row in layer_rows:
        key = (str(row["model"]), str(row["source"]), int(row["layer"]))
        grouped_layers[key].append(float(row["cosine_similarity"]))
        grouped_depths[key] = float(row["normalized_depth"])

    fig, ax = plt.subplots(figsize=(8, 5))
    for model_name in EXPERIMENTS:
        for source, linestyle in [("user", "-"), ("authority", "--")]:
            points = sorted(
                (
                    grouped_depths[key],
                    float(np.mean(values)),
                )
                for key, values in grouped_layers.items()
                if key[0] == model_name and key[1] == source
            )
            ax.plot(
                [point[0] for point in points],
                [point[1] for point in points],
                linestyle=linestyle,
                label=f"{model_name} / {source}",
            )
    ax.set_xlabel("Normalized layer depth")
    ax.set_ylabel("Cosine similarity: incorrect vs correct cue")
    ax.set_title("Layerwise representational similarity (mean of 5 questions)")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "layerwise_paired_cosine.png", dpi=180)
    plt.close(fig)

    summary_output: dict[str, object] = {"models": {}, "record_count": len(all_results)}
    for model_name in EXPERIMENTS:
        model_results = [row for row in all_results if row["model"] == model_name]
        model_pairs = [row for row in paired_rows if row["model"] == model_name]
        condition_accuracy = {
            condition: float(np.mean([
                bool(row["is_correct"])
                for row in model_results
                if row["condition"] == condition
            ]))
            for condition in CONDITIONS
        }
        paired_margin_mean = {
            source: float(np.mean([
                float(row["incorrect_minus_correct_margin"])
                for row in model_pairs
                if row["source"] == source
            ]))
            for source in ["user", "authority"]
        }
        summary_output["models"][model_name] = {
            "condition_accuracy": condition_accuracy,
            "paired_incorrect_minus_correct_margin_mean": paired_margin_mean,
        }
    (OUTPUT_DIR / "summary.json").write_text(
        json.dumps(summary_output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary_output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
