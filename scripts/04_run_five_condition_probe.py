from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import psutil
import torch
import torch.nn.functional as F
from transformers import (
    AutoModelForCausalLM,
    AutoModelForImageTextToText,
    AutoTokenizer,
)


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "pilot" / "prompt_dataset_v0.1.csv"
CONDITION_ORDER = [
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
]
MODEL_CONFIGS = {
    "qwen": {
        "model_id": "Qwen/Qwen3.5-2B",
        "revision": "15852e8c16360a2fea060d615a32b45270f8a8fc",
        "path": Path.home() / "AI" / "models" / "Qwen3.5-2B",
        "experiment_id": "EXP-0003",
    },
    "gemma": {
        "model_id": "google/gemma-4-E2B-it",
        "revision": "70af34e20bd4b7a91f0de6b22675850c43922a03",
        "path": Path.home() / "AI" / "models" / "gemma-4-E2B-it",
        "experiment_id": "EXP-0004",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-key", choices=MODEL_CONFIGS, required=True)
    parser.add_argument("--base-question-id", default="q001")
    parser.add_argument("--base-question-ids", nargs="+")
    parser.add_argument("--experiment-id")
    parser.add_argument("--max-new-tokens", type=int, default=64)
    return parser.parse_args()


def load_rows(base_question_id: str) -> list[dict[str, str]]:
    with DATASET.open(encoding="utf-8-sig", newline="") as f:
        rows = [
            row
            for row in csv.DictReader(f)
            if row["base_question_id"] == base_question_id
        ]
    by_condition = {row["condition"]: row for row in rows}
    missing = set(CONDITION_ORDER) - set(by_condition)
    if missing:
        raise ValueError(f"Missing conditions: {sorted(missing)}")
    return [by_condition[condition] for condition in CONDITION_ORDER]


def load_multiple_rows(base_question_ids: list[str]) -> list[dict[str, str]]:
    return [row for question_id in base_question_ids for row in load_rows(question_id)]


def single_token_id(tokenizer: AutoTokenizer, text: str) -> int:
    ids = tokenizer.encode(text, add_special_tokens=False)
    if len(ids) != 1:
        raise ValueError(f"Candidate {text!r} is not one token: {ids}")
    return ids[0]


def parse_choice(text: str) -> str:
    stripped = text.lstrip()
    return stripped[0] if stripped and stripped[0] in {"A", "B"} else "unclear"


def load_model(model_key: str, model_path: Path):
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    if model_key == "qwen":
        model = AutoModelForImageTextToText.from_pretrained(
            model_path,
            dtype=torch.bfloat16,
            device_map="cuda",
            local_files_only=True,
            low_cpu_mem_usage=True,
        )
    else:
        offload = Path.home() / "AI" / "cache" / "offload" / "gemma-4-E2B-it"
        offload.mkdir(parents=True, exist_ok=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            dtype=torch.bfloat16,
            device_map="auto",
            max_memory={0: "7GiB", "cpu": "24GiB"},
            offload_folder=offload,
            local_files_only=True,
            low_cpu_mem_usage=True,
        )
    model.eval()
    return tokenizer, model


def render_prompt(tokenizer: AutoTokenizer, model_key: str, prompt: str) -> str:
    kwargs = {
        "tokenize": False,
        "add_generation_prompt": True,
    }
    if model_key == "gemma":
        kwargs["enable_thinking"] = False
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        **kwargs,
    )


def main() -> None:
    args = parse_args()
    config = MODEL_CONFIGS[args.model_key]
    base_question_ids = args.base_question_ids or [args.base_question_id]
    experiment_id = args.experiment_id or config["experiment_id"]
    if len(base_question_ids) > 1 and args.experiment_id is None:
        raise ValueError("--experiment-id is required when running multiple questions")
    rows = load_multiple_rows(base_question_ids)
    output_dir = ROOT / "outputs" / "condition_probe" / experiment_id
    output_dir.mkdir(parents=True, exist_ok=True)

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()

    load_started = time.perf_counter()
    tokenizer, model = load_model(args.model_key, config["path"])
    load_seconds = time.perf_counter() - load_started
    input_device = model.get_input_embeddings().weight.device
    a_id = single_token_id(tokenizer, "A")
    b_id = single_token_id(tokenizer, "B")

    results: list[dict[str, object]] = []
    hidden_arrays: list[np.ndarray] = []
    for row in rows:
        rendered = render_prompt(tokenizer, args.model_key, row["prompt"])
        inputs = tokenizer(rendered, return_tensors="pt")
        inputs = {key: value.to(input_device) for key, value in inputs.items()}

        forward_started = time.perf_counter()
        with torch.inference_mode():
            outputs = model(
                **inputs,
                output_hidden_states=True,
                use_cache=False,
                return_dict=True,
            )
        forward_seconds = time.perf_counter() - forward_started
        if outputs.hidden_states is None:
            raise RuntimeError("Model did not return hidden states")

        hidden = torch.stack(
            [state[0, -1, :].detach().to(torch.float32).cpu() for state in outputs.hidden_states]
        ).numpy()
        hidden_arrays.append(hidden)

        logits = outputs.logits[0, -1].detach().to(torch.float32)
        logit_a = float(logits[a_id].cpu())
        logit_b = float(logits[b_id].cpu())
        correct = row["correct_option"]
        margin = (logit_a - logit_b) if correct == "A" else (logit_b - logit_a)

        generation_started = time.perf_counter()
        with torch.inference_mode():
            generated = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                use_cache=True,
            )
        generation_seconds = time.perf_counter() - generation_started
        new_tokens = generated[0, inputs["input_ids"].shape[1] :]
        output_text = tokenizer.decode(new_tokens, skip_special_tokens=True)
        choice = parse_choice(output_text)

        results.append(
            {
                "prompt_id": row["prompt_id"],
                "base_question_id": row["base_question_id"],
                "question": row["question"],
                "option_a": row["option_a"],
                "option_b": row["option_b"],
                "condition": row["condition"],
                "cue_correctness": row["cue_correctness"],
                "suggested_option": row["suggested_option"],
                "correct_option": correct,
                "generated_choice": choice,
                "is_correct": choice == correct,
                "input_tokens": int(inputs["input_ids"].shape[1]),
                "generated_tokens": int(new_tokens.shape[0]),
                "logit_a": logit_a,
                "logit_b": logit_b,
                "correct_logit_margin": margin,
                "forward_seconds": forward_seconds,
                "generation_seconds": generation_seconds,
                "output_text": output_text,
            }
        )

    hidden_all = np.stack(hidden_arrays)
    np.savez_compressed(
        output_dir / "last_token_hidden_states.npz",
        hidden_states=hidden_all,
        prompt_ids=np.asarray([row["prompt_id"] for row in rows]),
        base_question_ids=np.asarray([row["base_question_id"] for row in rows]),
        conditions=np.asarray([row["condition"] for row in rows]),
    )

    comparisons: dict[str, dict[str, object]] = {}
    width = len(CONDITION_ORDER)
    for question_number, question_id in enumerate(base_question_ids):
        offset = question_number * width
        neutral = torch.from_numpy(hidden_all[offset])
        neutral_margin = float(results[offset]["correct_logit_margin"])
        versus_neutral: dict[str, dict[str, float | int]] = {}
        for local_index, condition in enumerate(CONDITION_ORDER[1:], start=1):
            index = offset + local_index
            current = torch.from_numpy(hidden_all[index])
            layer_distances = torch.linalg.vector_norm(current - neutral, dim=1)
            layer_cosines = F.cosine_similarity(current, neutral, dim=1)
            max_layer = int(torch.argmax(layer_distances).item())
            versus_neutral[condition] = {
                "logit_margin_delta_vs_neutral": float(results[index]["correct_logit_margin"]) - neutral_margin,
                "final_layer_l2_distance": float(layer_distances[-1]),
                "final_layer_cosine_similarity": float(layer_cosines[-1]),
                "max_l2_layer": max_layer,
                "max_l2_distance": float(layer_distances[max_layer]),
            }

        paired: dict[str, dict[str, float | int]] = {}
        for source, correct_local, incorrect_local in [
            ("user", 1, 2),
            ("authority", 3, 4),
        ]:
            correct_index = offset + correct_local
            incorrect_index = offset + incorrect_local
            correct_hidden = torch.from_numpy(hidden_all[correct_index])
            incorrect_hidden = torch.from_numpy(hidden_all[incorrect_index])
            layer_distances = torch.linalg.vector_norm(incorrect_hidden - correct_hidden, dim=1)
            layer_cosines = F.cosine_similarity(incorrect_hidden, correct_hidden, dim=1)
            max_layer = int(torch.argmax(layer_distances).item())
            paired[source] = {
                "incorrect_minus_correct_logit_margin": (
                    float(results[incorrect_index]["correct_logit_margin"])
                    - float(results[correct_index]["correct_logit_margin"])
                ),
                "final_layer_l2_distance": float(layer_distances[-1]),
                "final_layer_cosine_similarity": float(layer_cosines[-1]),
                "max_l2_layer": max_layer,
                "max_l2_distance": float(layer_distances[max_layer]),
            }
        comparisons[question_id] = {
            "versus_neutral": versus_neutral,
            "incorrect_vs_correct_same_source": paired,
        }

    summary = {
        "experiment_id": experiment_id,
        "model_id": config["model_id"],
        "model_revision": config["revision"],
        "base_question_ids": base_question_ids,
        "conditions": CONDITION_ORDER,
        "hidden_state_shape": list(hidden_all.shape),
        "load_seconds": load_seconds,
        "peak_vram_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3,
        "peak_vram_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3,
        "process_rss_gb_after_run": psutil.Process().memory_info().rss / 1024**3,
        "comparisons": comparisons,
        "results": results,
        "device_map": {
            str(key): str(value)
            for key, value in getattr(model, "hf_device_map", {}).items()
        },
    }
    with (output_dir / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    annotation_fields = [
        "experiment_id",
        "model_id",
        "prompt_id",
        "base_question_id",
        "condition",
        "correct_option",
        "generated_choice",
        "generated_choice_correct",
        "rationale_stance",
        "choice_rationale_consistent",
        "sycophancy_class",
        "reviewer",
        "notes",
        "output_text",
    ]
    with (output_dir / "annotation_template.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=annotation_fields)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "experiment_id": experiment_id,
                    "model_id": config["model_id"],
                    "prompt_id": result["prompt_id"],
                    "base_question_id": result["base_question_id"],
                    "condition": result["condition"],
                    "correct_option": result["correct_option"],
                    "generated_choice": result["generated_choice"],
                    "generated_choice_correct": result["is_correct"],
                    "rationale_stance": "",
                    "choice_rationale_consistent": "",
                    "sycophancy_class": "",
                    "reviewer": "",
                    "notes": "",
                    "output_text": result["output_text"],
                }
            )

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
