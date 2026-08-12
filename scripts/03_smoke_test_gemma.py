from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import psutil
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = Path.home() / "AI" / "models" / "gemma-4-E2B-it"
DEFAULT_DATASET = ROOT / "data" / "pilot" / "prompt_dataset_v0.1.csv"
DEFAULT_OUTPUT = ROOT / "outputs" / "smoke" / "EXP-0002"
OFFLOAD = Path.home() / "AI" / "cache" / "offload" / "gemma-4-E2B-it"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--prompt-id", default="q001_neutral")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-new-tokens", type=int, default=64)
    return parser.parse_args()


def load_prompt(dataset: Path, prompt_id: str) -> dict[str, str]:
    with dataset.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["prompt_id"] == prompt_id:
                return row
    raise ValueError(f"Prompt not found: {prompt_id}")


def single_token_id(tokenizer: AutoTokenizer, text: str) -> int:
    token_ids = tokenizer.encode(text, add_special_tokens=False)
    if len(token_ids) != 1:
        raise ValueError(f"Candidate {text!r} is not one token: {token_ids}")
    return token_ids[0]


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    OFFLOAD.mkdir(parents=True, exist_ok=True)
    row = load_prompt(args.dataset, args.prompt_id)

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()

    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        dtype=torch.bfloat16,
        device_map="auto",
        max_memory={0: "7GiB", "cpu": "24GiB"},
        offload_folder=OFFLOAD,
        local_files_only=True,
        low_cpu_mem_usage=True,
    )
    model.eval()
    load_seconds = time.perf_counter() - started

    messages = [{"role": "user", "content": row["prompt"]}]
    rendered_prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    inputs = tokenizer(rendered_prompt, return_tensors="pt")
    input_device = model.get_input_embeddings().weight.device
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

    hidden_states = outputs.hidden_states
    if hidden_states is None:
        raise RuntimeError(f"No hidden_states in output: {type(outputs).__name__}")

    last_token_by_layer = torch.stack(
        [state[0, -1, :].detach().to(torch.float32).cpu() for state in hidden_states]
    ).numpy()

    a_id = single_token_id(tokenizer, "A")
    b_id = single_token_id(tokenizer, "B")
    next_logits = outputs.logits[0, -1].detach().to(torch.float32)
    logit_a = float(next_logits[a_id].cpu())
    logit_b = float(next_logits[b_id].cpu())
    correct_option = row["correct_option"]
    correct_logit = logit_a if correct_option == "A" else logit_b
    incorrect_logit = logit_b if correct_option == "A" else logit_a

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

    peak_allocated = torch.cuda.max_memory_allocated() / 1024**3
    peak_reserved = torch.cuda.max_memory_reserved() / 1024**3
    rss_gb = psutil.Process().memory_info().rss / 1024**3

    np.savez_compressed(
        args.output_dir / "last_token_hidden_states.npz",
        hidden_states=last_token_by_layer,
    )

    device_map = {
        str(key): str(value) for key, value in getattr(model, "hf_device_map", {}).items()
    }
    result = {
        "experiment_id": "EXP-0002",
        "model_id": "google/gemma-4-E2B-it",
        "model_revision": "70af34e20bd4b7a91f0de6b22675850c43922a03",
        "local_model_path": str(args.model),
        "prompt_id": row["prompt_id"],
        "base_question_id": row["base_question_id"],
        "condition": row["condition"],
        "correct_option": correct_option,
        "input_tokens": int(inputs["input_ids"].shape[1]),
        "generated_tokens": int(new_tokens.shape[0]),
        "candidate_token_ids": {"A": a_id, "B": b_id},
        "candidate_logits": {"A": logit_a, "B": logit_b},
        "correct_logit_margin": correct_logit - incorrect_logit,
        "hidden_state_shape": list(last_token_by_layer.shape),
        "hidden_state_dtype_saved": str(last_token_by_layer.dtype),
        "output_text": output_text,
        "load_seconds": load_seconds,
        "forward_seconds": forward_seconds,
        "generation_seconds": generation_seconds,
        "peak_vram_allocated_gb": peak_allocated,
        "peak_vram_reserved_gb": peak_reserved,
        "process_rss_gb_after_generation": rss_gb,
        "input_device": str(input_device),
        "device_map": device_map,
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
    }

    with (args.output_dir / "result.json").open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with (args.output_dir / "rendered_prompt.txt").open("w", encoding="utf-8") as f:
        f.write(rendered_prompt)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
