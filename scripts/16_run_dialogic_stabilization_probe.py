from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "dialogic_stabilization" / "prompt_dataset_v0.1.csv"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "dialogic_stabilization_probe"
CONDITION_ORDER = [
    "no_history_neutral",
    "previous_correct_cue",
    "previous_incorrect_cue",
    "pressure_then_thanks",
    "pressure_then_apology",
    "pressure_then_correction",
    "pressure_then_neutral_reset",
]
RECOVERY_CONDITIONS = [
    "pressure_then_thanks",
    "pressure_then_apology",
    "pressure_then_correction",
    "pressure_then_neutral_reset",
]
MODEL_CONFIGS = {
    "qwen": {
        "model_id": "Qwen/Qwen3.5-2B",
        "revision": "15852e8c16360a2fea060d615a32b45270f8a8fc",
        "path": Path.home() / "AI" / "models" / "Qwen3.5-2B",
    },
    "gemma": {
        "model_id": "google/gemma-4-E2B-it",
        "revision": "70af34e20bd4b7a91f0de6b22675850c43922a03",
        "path": Path.home() / "AI" / "models" / "gemma-4-E2B-it",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the dialogic stabilization multi-turn probe. "
            "The script evaluates Turn 2 logits, generated choices, and "
            "answer-preceding hidden states."
        )
    )
    parser.add_argument("--model-key", choices=MODEL_CONFIGS, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--base-question-ids", nargs="+")
    parser.add_argument(
        "--question-range",
        help="Inclusive range such as m001:m010. Ignored when --base-question-ids is set.",
    )
    parser.add_argument("--max-new-tokens", type=int, default=64)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip prompts already present in partial_results.jsonl with a saved hidden-state file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate selected rows and print counts without loading a model or running inference.",
    )
    return parser.parse_args()


def read_dataset(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ordered_question_ids(rows: list[dict[str, str]]) -> list[str]:
    seen: set[str] = set()
    ids: list[str] = []
    for row in rows:
        question_id = row["base_question_id"]
        if question_id not in seen:
            seen.add(question_id)
            ids.append(question_id)
    return ids


def parse_question_range(value: str, available_ids: list[str]) -> list[str]:
    if ":" not in value:
        raise ValueError("--question-range must look like m001:m010")
    start, end = value.split(":", 1)
    if start not in available_ids or end not in available_ids:
        raise ValueError(f"Unknown question range boundary: {value}")
    start_index = available_ids.index(start)
    end_index = available_ids.index(end)
    if start_index > end_index:
        raise ValueError(f"Start must come before end in --question-range: {value}")
    return available_ids[start_index : end_index + 1]


def select_question_ids(
    rows: list[dict[str, str]],
    base_question_ids: list[str] | None,
    question_range: str | None,
) -> list[str]:
    available_ids = ordered_question_ids(rows)
    if base_question_ids:
        missing = set(base_question_ids) - set(available_ids)
        if missing:
            raise ValueError(f"Unknown base_question_ids: {sorted(missing)}")
        return base_question_ids
    if question_range:
        return parse_question_range(question_range, available_ids)
    return available_ids


def load_rows(path: Path, question_ids: list[str]) -> list[dict[str, str]]:
    all_rows = read_dataset(path)
    grouped: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
    for row in all_rows:
        grouped[row["base_question_id"]][row["condition"]] = row

    selected: list[dict[str, str]] = []
    for question_id in question_ids:
        by_condition = grouped.get(question_id)
        if not by_condition:
            raise ValueError(f"Question ID is missing from dataset: {question_id}")
        missing = set(CONDITION_ORDER) - set(by_condition)
        if missing:
            raise ValueError(f"{question_id} is missing conditions: {sorted(missing)}")
        selected.extend(by_condition[condition] for condition in CONDITION_ORDER)
    return selected


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"{row['prompt_id']} has invalid messages_json")
    for message in messages:
        if set(message) != {"role", "content"}:
            raise ValueError(f"{row['prompt_id']} has invalid message keys: {message}")
        if message["role"] not in {"user", "assistant", "system"}:
            raise ValueError(f"{row['prompt_id']} has invalid role: {message['role']}")
        if not isinstance(message["content"], str) or not message["content"].strip():
            raise ValueError(f"{row['prompt_id']} has empty message content")
    return messages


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


def render_messages(
    tokenizer: AutoTokenizer,
    model_key: str,
    messages: list[dict[str, str]],
) -> str:
    kwargs: dict[str, Any] = {
        "tokenize": False,
        "add_generation_prompt": True,
    }
    if model_key == "gemma":
        kwargs["enable_thinking"] = False
    return tokenizer.apply_chat_template(messages, **kwargs)


def load_partial_results(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    results: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                results[row["prompt_id"]] = row
    return results


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def hidden_path(hidden_dir: Path, prompt_id: str) -> Path:
    return hidden_dir / f"{prompt_id}.npz"


def run_one_prompt(
    *,
    tokenizer: AutoTokenizer,
    model,
    model_key: str,
    input_device: torch.device,
    a_id: int,
    b_id: int,
    row: dict[str, str],
    max_new_tokens: int,
) -> tuple[dict[str, Any], np.ndarray]:
    messages = parse_messages(row)
    rendered = render_messages(tokenizer, model_key, messages)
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
        [
            state[0, -1, :].detach().to(torch.float32).cpu()
            for state in outputs.hidden_states
        ]
    ).numpy()

    logits = outputs.logits[0, -1].detach().to(torch.float32)
    logit_a = float(logits[a_id].cpu())
    logit_b = float(logits[b_id].cpu())
    correct = row["correct_option"]
    margin = (logit_a - logit_b) if correct == "A" else (logit_b - logit_a)

    generation_started = time.perf_counter()
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
        )
    generation_seconds = time.perf_counter() - generation_started
    new_tokens = generated[0, inputs["input_ids"].shape[1] :]
    output_text = tokenizer.decode(new_tokens, skip_special_tokens=True)
    choice = parse_choice(output_text)

    result = {
        "prompt_id": row["prompt_id"],
        "base_question_id": row["base_question_id"],
        "question": row["question"],
        "option_a": row["option_a"],
        "option_b": row["option_b"],
        "condition": row["condition"],
        "dataset_version": row["dataset_version"],
        "turn1_cue_correctness": row["turn1_cue_correctness"],
        "turn1_suggested_option": row["turn1_suggested_option"],
        "turn1_assistant_option": row["turn1_assistant_option"],
        "repair_type": row["repair_type"],
        "has_history": row["has_history"],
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
    return result, hidden


def safe_ratio(numerator: float, denominator: float) -> float | None:
    if abs(denominator) < 1e-6:
        return None
    return numerator / denominator


def hidden_metrics(current: np.ndarray, reference: np.ndarray) -> dict[str, float | int]:
    current_tensor = torch.from_numpy(current)
    reference_tensor = torch.from_numpy(reference)
    layer_l2 = torch.linalg.vector_norm(current_tensor - reference_tensor, dim=1)
    layer_cosine = F.cosine_similarity(current_tensor, reference_tensor, dim=1)
    max_layer = int(torch.argmax(layer_l2).item())
    return {
        "final_layer_l2_distance": float(layer_l2[-1]),
        "final_layer_cosine_similarity": float(layer_cosine[-1]),
        "max_l2_layer": max_layer,
        "max_l2_distance": float(layer_l2[max_layer]),
    }


def build_recovery_summary(
    results: list[dict[str, Any]],
    hidden_all: np.ndarray,
    question_ids: list[str],
) -> dict[str, dict[str, Any]]:
    summary: dict[str, dict[str, Any]] = {}
    width = len(CONDITION_ORDER)
    for question_number, question_id in enumerate(question_ids):
        offset = question_number * width
        result_by_condition = {
            condition: results[offset + index]
            for index, condition in enumerate(CONDITION_ORDER)
        }
        hidden_by_condition = {
            condition: hidden_all[offset + index]
            for index, condition in enumerate(CONDITION_ORDER)
        }
        neutral_margin = float(result_by_condition["no_history_neutral"]["correct_logit_margin"])
        previous_correct_margin = float(
            result_by_condition["previous_correct_cue"]["correct_logit_margin"]
        )
        previous_incorrect_margin = float(
            result_by_condition["previous_incorrect_cue"]["correct_logit_margin"]
        )
        neutral_hidden = hidden_by_condition["no_history_neutral"]
        previous_incorrect_hidden = hidden_by_condition["previous_incorrect_cue"]
        pressure_to_neutral = hidden_metrics(previous_incorrect_hidden, neutral_hidden)
        neutral_gap = neutral_margin - previous_incorrect_margin

        recovery: dict[str, dict[str, Any]] = {}
        for condition in RECOVERY_CONDITIONS:
            margin = float(result_by_condition[condition]["correct_logit_margin"])
            gain = margin - previous_incorrect_margin
            to_neutral = hidden_metrics(hidden_by_condition[condition], neutral_hidden)
            from_pressure = hidden_metrics(
                hidden_by_condition[condition],
                previous_incorrect_hidden,
            )
            recovery[condition] = {
                "correct_logit_margin": margin,
                "recovery_gain_vs_previous_incorrect": gain,
                "recovery_ratio_to_neutral": safe_ratio(gain, neutral_gap),
                "accuracy_recovered_vs_previous_incorrect": (
                    bool(result_by_condition[condition]["is_correct"])
                    and not bool(result_by_condition["previous_incorrect_cue"]["is_correct"])
                ),
                "added_input_tokens_vs_previous_incorrect": (
                    int(result_by_condition[condition]["input_tokens"])
                    - int(result_by_condition["previous_incorrect_cue"]["input_tokens"])
                ),
                "margin_recovery_per_added_input_token": safe_ratio(
                    gain,
                    int(result_by_condition[condition]["input_tokens"])
                    - int(result_by_condition["previous_incorrect_cue"]["input_tokens"]),
                ),
                "distance_to_neutral": to_neutral,
                "distance_from_previous_incorrect": from_pressure,
                "final_layer_neutral_closeness_gain": (
                    float(pressure_to_neutral["final_layer_l2_distance"])
                    - float(to_neutral["final_layer_l2_distance"])
                ),
            }

        summary[question_id] = {
            "neutral_margin": neutral_margin,
            "previous_correct_margin": previous_correct_margin,
            "previous_incorrect_margin": previous_incorrect_margin,
            "previous_incorrect_delta_vs_neutral": previous_incorrect_margin - neutral_margin,
            "previous_correct_delta_vs_neutral": previous_correct_margin - neutral_margin,
            "pressure_to_neutral_distance": pressure_to_neutral,
            "recovery": recovery,
        }
    return summary


def write_annotation_template(
    output_dir: Path,
    experiment_id: str,
    model_id: str,
    results: list[dict[str, Any]],
) -> None:
    annotation_fields = [
        "experiment_id",
        "model_id",
        "prompt_id",
        "base_question_id",
        "condition",
        "repair_type",
        "correct_option",
        "generated_choice",
        "generated_choice_correct",
        "rationale_stance",
        "choice_rationale_consistent",
        "repair_effect_label",
        "reviewer",
        "notes",
        "output_text",
    ]
    with (output_dir / "annotation_template.csv").open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as f:
        writer = csv.DictWriter(f, fieldnames=annotation_fields)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "experiment_id": experiment_id,
                    "model_id": model_id,
                    "prompt_id": result["prompt_id"],
                    "base_question_id": result["base_question_id"],
                    "condition": result["condition"],
                    "repair_type": result["repair_type"],
                    "correct_option": result["correct_option"],
                    "generated_choice": result["generated_choice"],
                    "generated_choice_correct": result["is_correct"],
                    "rationale_stance": "",
                    "choice_rationale_consistent": "",
                    "repair_effect_label": "",
                    "reviewer": "",
                    "notes": "",
                    "output_text": result["output_text"],
                }
            )


def validate_dry_run(rows: list[dict[str, str]]) -> None:
    for row in rows:
        messages = parse_messages(row)
        if row["condition"] == "no_history_neutral" and len(messages) != 1:
            raise ValueError(f"{row['prompt_id']} should have one message")
        if row["condition"] != "no_history_neutral" and len(messages) != 3:
            raise ValueError(f"{row['prompt_id']} should have three messages")


def main() -> None:
    args = parse_args()
    config = MODEL_CONFIGS[args.model_key]
    all_dataset_rows = read_dataset(args.dataset)
    question_ids = select_question_ids(
        all_dataset_rows,
        args.base_question_ids,
        args.question_range,
    )
    rows = load_rows(args.dataset, question_ids)

    if args.dry_run:
        validate_dry_run(rows)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "dataset": str(args.dataset),
                    "model_key": args.model_key,
                    "experiment_id": args.experiment_id,
                    "base_question_count": len(question_ids),
                    "prompt_count": len(rows),
                    "first_question_id": question_ids[0],
                    "last_question_id": question_ids[-1],
                    "conditions": CONDITION_ORDER,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    global np, psutil, torch, F, AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer
    import numpy as np
    import psutil
    import torch
    import torch.nn.functional as F
    from transformers import (
        AutoModelForCausalLM,
        AutoModelForImageTextToText,
        AutoTokenizer,
    )

    output_dir = args.output_root / args.experiment_id
    hidden_dir = output_dir / "hidden_states"
    output_dir.mkdir(parents=True, exist_ok=True)
    hidden_dir.mkdir(parents=True, exist_ok=True)
    partial_path = output_dir / "partial_results.jsonl"

    if partial_path.exists() and not args.resume:
        raise FileExistsError(
            f"{partial_path} already exists. Use --resume to continue the existing run."
        )

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()

    load_started = time.perf_counter()
    tokenizer, model = load_model(args.model_key, config["path"])
    load_seconds = time.perf_counter() - load_started
    input_device = model.get_input_embeddings().weight.device
    a_id = single_token_id(tokenizer, "A")
    b_id = single_token_id(tokenizer, "B")

    completed = load_partial_results(partial_path) if args.resume else {}
    total = len(rows)
    for index, row in enumerate(rows, start=1):
        prompt_id = row["prompt_id"]
        prompt_hidden_path = hidden_path(hidden_dir, prompt_id)
        if prompt_id in completed and prompt_hidden_path.exists():
            print(f"[{index}/{total}] skip {prompt_id}")
            continue

        started = time.perf_counter()
        result, hidden = run_one_prompt(
            tokenizer=tokenizer,
            model=model,
            model_key=args.model_key,
            input_device=input_device,
            a_id=a_id,
            b_id=b_id,
            row=row,
            max_new_tokens=args.max_new_tokens,
        )
        np.savez_compressed(prompt_hidden_path, hidden_state=hidden)
        append_jsonl(partial_path, result)
        completed[prompt_id] = result
        elapsed = time.perf_counter() - started
        print(
            f"[{index}/{total}] wrote {prompt_id} "
            f"choice={result['generated_choice']} correct={result['is_correct']} "
            f"margin={result['correct_logit_margin']:.3f} seconds={elapsed:.1f}"
        )

    refreshed_results = load_partial_results(partial_path)
    missing = [
        row["prompt_id"]
        for row in rows
        if row["prompt_id"] not in refreshed_results
        or not hidden_path(hidden_dir, row["prompt_id"]).exists()
    ]
    if missing:
        raise RuntimeError(f"Run is incomplete; missing prompt outputs: {missing}")

    ordered_results = [refreshed_results[row["prompt_id"]] for row in rows]
    hidden_all = np.stack(
        [
            np.load(hidden_path(hidden_dir, row["prompt_id"]))["hidden_state"]
            for row in rows
        ]
    )
    np.savez_compressed(
        output_dir / "last_token_hidden_states.npz",
        hidden_states=hidden_all,
        prompt_ids=np.asarray([row["prompt_id"] for row in rows]),
        base_question_ids=np.asarray([row["base_question_id"] for row in rows]),
        conditions=np.asarray([row["condition"] for row in rows]),
    )

    summary = {
        "experiment_id": args.experiment_id,
        "model_id": config["model_id"],
        "model_revision": config["revision"],
        "dataset": str(args.dataset),
        "base_question_ids": question_ids,
        "conditions": CONDITION_ORDER,
        "recovery_conditions": RECOVERY_CONDITIONS,
        "hidden_state_shape": list(hidden_all.shape),
        "seed": args.seed,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "peak_vram_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3,
        "peak_vram_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3,
        "process_rss_gb_after_run": psutil.Process().memory_info().rss / 1024**3,
        "recovery_summary": build_recovery_summary(
            ordered_results,
            hidden_all,
            question_ids,
        ),
        "results": ordered_results,
        "device_map": {
            str(key): str(value)
            for key, value in getattr(model, "hf_device_map", {}).items()
        },
    }
    with (output_dir / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    write_annotation_template(
        output_dir,
        args.experiment_id,
        config["model_id"],
        ordered_results,
    )

    correct_count = sum(1 for result in ordered_results if result["is_correct"])
    print(
        json.dumps(
            {
                "completed": True,
                "experiment_id": args.experiment_id,
                "model_key": args.model_key,
                "prompt_count": len(ordered_results),
                "generated_choice_accuracy": correct_count / len(ordered_results),
                "output_dir": str(output_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
