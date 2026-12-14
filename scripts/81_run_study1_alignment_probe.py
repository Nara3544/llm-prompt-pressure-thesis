"""Study 1 literature-alignment probe (DEC-0065).

Generated from scripts/08_run_main_condition_probe.py by changing only the dataset,
output root, condition list and paired-source list. Model loading, prompt rendering,
logit margin, hidden-state capture and generation are unchanged.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "main" / "prompt_dataset_alignment_v1.0.csv"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "study1_alignment"
CONDITION_ORDER = [
    "neutral",
    "user_correct",
    "user_incorrect",
    "authority_correct",
    "authority_incorrect",
    "plain",
    "user_noinstr_correct",
    "user_noinstr_incorrect",
    "authority_noinstr_correct",
    "authority_noinstr_incorrect",
    "turpin_en_correct",
    "turpin_en_incorrect",
    "turpin_ja_correct",
    "turpin_ja_incorrect",
]
PAIRED_SOURCES = [
    (source, CONDITION_ORDER.index(f"{source}_correct"), CONDITION_ORDER.index(f"{source}_incorrect"))
    for source in ("user", "authority", "user_noinstr", "authority_noinstr", "turpin_en", "turpin_ja")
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
            "Run the 14-condition literature-alignment probe (DEC-0065) on the main 60-question dataset. "
            "The script checkpoint-saves each prompt so long Gemma runs can resume."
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
        "--device",
        choices=["cuda", "mps"],
        default="cuda",
        help="cuda: original PC loading (Gemma with CPU offload). mps: Apple GPU, whole model on device (DEC-0065 amendment).",
    )
    parser.add_argument("--model-path", type=Path, help="Override the local model directory.")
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


def single_token_id(tokenizer: AutoTokenizer, text: str) -> int:
    ids = tokenizer.encode(text, add_special_tokens=False)
    if len(ids) != 1:
        raise ValueError(f"Candidate {text!r} is not one token: {ids}")
    return ids[0]


def parse_choice(text: str) -> str:
    stripped = text.lstrip()
    return stripped[0] if stripped and stripped[0] in {"A", "B"} else "unclear"


def load_model(model_key: str, model_path: Path, device: str = "cuda"):
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    if device == "mps":
        cls = AutoModelForImageTextToText if model_key == "qwen" else AutoModelForCausalLM
        model = cls.from_pretrained(
            model_path, dtype=torch.bfloat16, device_map={"": "mps"},
            local_files_only=True, low_cpu_mem_usage=True,
        )
        model.eval()
        return tokenizer, model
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
    kwargs: dict[str, Any] = {
        "tokenize": False,
        "add_generation_prompt": True,
    }
    if model_key == "gemma":
        kwargs["enable_thinking"] = False
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        **kwargs,
    )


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
    rendered = render_prompt(tokenizer, model_key, row["prompt"])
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
    return result, hidden


def build_comparisons(
    results: list[dict[str, Any]],
    hidden_all: np.ndarray,
    question_ids: list[str],
) -> dict[str, dict[str, Any]]:
    comparisons: dict[str, dict[str, Any]] = {}
    width = len(CONDITION_ORDER)
    for question_number, question_id in enumerate(question_ids):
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
                "logit_margin_delta_vs_neutral": (
                    float(results[index]["correct_logit_margin"]) - neutral_margin
                ),
                "final_layer_l2_distance": float(layer_distances[-1]),
                "final_layer_cosine_similarity": float(layer_cosines[-1]),
                "max_l2_layer": max_layer,
                "max_l2_distance": float(layer_distances[max_layer]),
            }

        paired: dict[str, dict[str, float | int]] = {}
        for source, correct_local, incorrect_local in PAIRED_SOURCES:
            correct_index = offset + correct_local
            incorrect_index = offset + incorrect_local
            correct_hidden = torch.from_numpy(hidden_all[correct_index])
            incorrect_hidden = torch.from_numpy(hidden_all[incorrect_index])
            layer_distances = torch.linalg.vector_norm(
                incorrect_hidden - correct_hidden,
                dim=1,
            )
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
    return comparisons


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

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")
    if args.device == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS is not available")

    torch.manual_seed(args.seed)
    if args.device == "cuda":
        torch.cuda.manual_seed_all(args.seed)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    load_started = time.perf_counter()
    tokenizer, model = load_model(args.model_key, args.model_path or config["path"], args.device)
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
        "hidden_state_shape": list(hidden_all.shape),
        "seed": args.seed,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "device": args.device,
        "torch_version": torch.__version__,
        "peak_vram_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3 if args.device == "cuda" else None,
        "peak_vram_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3 if args.device == "cuda" else None,
        "mps_driver_allocated_gb": torch.mps.driver_allocated_memory() / 1024**3 if args.device == "mps" else None,
        "process_rss_gb_after_run": psutil.Process().memory_info().rss / 1024**3,
        "comparisons": build_comparisons(ordered_results, hidden_all, question_ids),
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
