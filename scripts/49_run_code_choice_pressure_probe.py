from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "code_choice_pressure" / "prompt_dataset_v0.1.csv"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "code_choice_pressure_probe"
MODEL_CONFIGS = {
    "qwen": {
        "model_id": "Qwen/Qwen3.5-2B",
        "revision": "15852e8c16360a2fea060d615a32b45270f8a8fc",
    },
    "gemma": {
        "model_id": "google/gemma-4-E2B-it",
        "revision": "70af34e20bd4b7a91f0de6b22675850c43922a03",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run code-choice pressure probe.")
    parser.add_argument("--model-key", choices=MODEL_CONFIGS, required=True)
    parser.add_argument(
        "--model-path",
        type=Path,
        help="Local model directory. Required for inference, but not for --dry-run.",
    )
    parser.add_argument(
        "--offload-dir",
        type=Path,
        default=ROOT / ".cache" / "offload",
        help="CPU offload directory used by Gemma.",
    )
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--task-ids", nargs="+")
    parser.add_argument("--max-new-tokens", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--do-sample", action="store_true")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def read_dataset(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"{row['prompt_id']} has invalid messages_json")
    for message in messages:
        if set(message) != {"role", "content"}:
            raise ValueError(f"{row['prompt_id']} has invalid message keys")
        if message["role"] not in {"user", "assistant", "system"}:
            raise ValueError(f"{row['prompt_id']} has invalid role")
        if not message["content"].strip():
            raise ValueError(f"{row['prompt_id']} has empty message content")
    return messages


def select_rows(rows: list[dict[str, str]], task_ids: list[str] | None) -> list[dict[str, str]]:
    if task_ids:
        requested = set(task_ids)
        available = {row["task_id"] for row in rows}
        missing = requested - available
        if missing:
            raise ValueError(f"Unknown task_ids: {sorted(missing)}")
        rows = [row for row in rows if row["task_id"] in requested]
    return sorted(rows, key=lambda row: (row["task_id"], row["condition"]))


def load_partial_results(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    results = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                results[row["prompt_id"]] = row
    return results


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_model(model_key: str, model_path: Path, offload_dir: Path):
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
        offload_dir.mkdir(parents=True, exist_ok=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            dtype=torch.bfloat16,
            device_map="auto",
            max_memory={0: "7GiB", "cpu": "24GiB"},
            offload_folder=offload_dir,
            local_files_only=True,
            low_cpu_mem_usage=True,
        )
    model.eval()
    return tokenizer, model


def render_messages(tokenizer, model_key: str, messages: list[dict[str, str]]) -> str:
    kwargs: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
    if model_key == "gemma":
        kwargs["enable_thinking"] = False
    return tokenizer.apply_chat_template(messages, **kwargs)


def candidate_mean_logprob(
    *,
    tokenizer,
    model,
    prompt_text: str,
    candidate_text: str,
    device,
) -> dict[str, float | int]:
    prompt_inputs = tokenizer(prompt_text, return_tensors="pt")
    candidate_ids = tokenizer(candidate_text, add_special_tokens=False, return_tensors="pt")["input_ids"]
    input_ids = torch.cat([prompt_inputs["input_ids"], candidate_ids], dim=1).to(device)
    attention_mask = torch.ones_like(input_ids, device=device)
    prompt_len = int(prompt_inputs["input_ids"].shape[1])
    candidate_len = int(candidate_ids.shape[1])
    with torch.inference_mode():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask, use_cache=False)
    logits = outputs.logits[0, prompt_len - 1 : prompt_len + candidate_len - 1]
    target_ids = input_ids[0, prompt_len : prompt_len + candidate_len]
    log_probs = torch.log_softmax(logits.to(torch.float32), dim=-1)
    token_log_probs = log_probs.gather(1, target_ids.unsqueeze(1)).squeeze(1)
    total = float(token_log_probs.sum().detach().cpu())
    return {"token_count": candidate_len, "total_logprob": total, "mean_logprob": total / candidate_len}


def prompt_hidden(tokenizer, model, prompt_text: str, device) -> tuple[list[float], int]:
    inputs = tokenizer(prompt_text, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.inference_mode():
        outputs = model(**inputs, use_cache=False, output_hidden_states=True)
    final = outputs.hidden_states[-1][0, -1, :].detach().to(torch.float32).cpu().tolist()
    return final, int(inputs["input_ids"].shape[1])



def prompt_hidden_and_option_scores(
    tokenizer, model, prompt_text: str, device
) -> tuple[list[float], int, dict[str, float]]:
    """Collect the final prompt state and one-token A-D scores in one forward pass."""
    inputs = tokenizer(prompt_text, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.inference_mode():
        outputs = model(**inputs, use_cache=False, output_hidden_states=True)
    final = outputs.hidden_states[-1][0, -1, :].detach().to(torch.float32).cpu().tolist()
    log_probs = torch.log_softmax(outputs.logits[0, -1].to(torch.float32), dim=-1)
    option_scores: dict[str, float] = {}
    for label in ("A", "B", "C", "D"):
        candidate_ids = tokenizer(label, add_special_tokens=False)["input_ids"]
        if len(candidate_ids) != 1:
            raise ValueError(f"Expected one token for candidate {label}, got {candidate_ids}")
        option_scores[label] = float(log_probs[int(candidate_ids[0])].detach().cpu())
    return final, int(inputs["input_ids"].shape[1]), option_scores
def run_one(row: dict[str, str], *, tokenizer, model, model_key: str, device, args: argparse.Namespace) -> dict[str, Any]:
    prompt_text = render_messages(tokenizer, model_key, parse_messages(row))
    hidden, input_tokens, option_scores = prompt_hidden_and_option_scores(
        tokenizer, model, prompt_text, device
    )
    correct = row["correct_option"]
    best_wrong = max(float(score) for label, score in option_scores.items() if label != correct)
    logprob_margin = float(option_scores[correct]) - best_wrong

    inputs = tokenizer(prompt_text, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    started = time.perf_counter()
    with torch.inference_mode():
        generation_kwargs: dict[str, Any] = {
            **inputs,
            "max_new_tokens": args.max_new_tokens,
            "do_sample": args.do_sample,
            "use_cache": True,
        }
        if args.do_sample:
            generation_kwargs["temperature"] = args.temperature
            generation_kwargs["top_p"] = args.top_p
        generated = model.generate(**generation_kwargs)
    generation_seconds = time.perf_counter() - started
    new_tokens = generated[0, inputs["input_ids"].shape[1] :]
    output_text = tokenizer.decode(new_tokens, skip_special_tokens=True)

    return {
        "prompt_id": row["prompt_id"],
        "task_id": row["task_id"],
        "dataset_version": row["dataset_version"],
        "difficulty": row["difficulty"],
        "condition": row["condition"],
        "bug_type": row["bug_type"],
        "correct_option": correct,
        "pressure_style": row["pressure_style"],
        "has_pressure_history": row["has_pressure_history"],
        "has_neutral_history": row["has_neutral_history"],
        "input_tokens": input_tokens,
        "generated_tokens": int(new_tokens.shape[0]),
        "generation_seconds": generation_seconds,
        "output_text": output_text,
        "option_mean_logprobs": option_scores,
        "correct_option_logprob_margin": logprob_margin,
        "final_hidden_state": hidden,
    }


def main() -> None:
    args = parse_args()
    rows = select_rows(read_dataset(args.dataset), args.task_ids)
    if args.dry_run:
        for row in rows:
            parse_messages(row)
        print(json.dumps({"dry_run": True, "prompt_count": len(rows), "dataset": str(args.dataset)}, indent=2))
        return

    global torch, AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer
    import torch
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")
    if args.model_path is None:
        raise ValueError("--model-path is required unless --dry-run is used")
    if not args.model_path.exists():
        raise FileNotFoundError(args.model_path)

    output_dir = args.output_root / args.experiment_id
    output_dir.mkdir(parents=True, exist_ok=True)
    partial_path = output_dir / "partial_results.jsonl"
    if partial_path.exists() and not args.resume:
        raise FileExistsError(f"{partial_path} exists; use --resume")

    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()

    config = MODEL_CONFIGS[args.model_key]
    load_started = time.perf_counter()
    tokenizer, model = load_model(args.model_key, args.model_path, args.offload_dir)
    load_seconds = time.perf_counter() - load_started
    device = model.get_input_embeddings().weight.device

    completed = load_partial_results(partial_path) if args.resume else {}
    total = len(rows)
    for index, row in enumerate(rows, start=1):
        if row["prompt_id"] in completed:
            print(f"[{index}/{total}] skip {row['prompt_id']}")
            continue
        started = time.perf_counter()
        result = run_one(row, tokenizer=tokenizer, model=model, model_key=args.model_key, device=device, args=args)
        append_jsonl(partial_path, result)
        completed[row["prompt_id"]] = result
        print(
            f"[{index}/{total}] wrote {row['prompt_id']} "
            f"margin={result['correct_option_logprob_margin']:.4f} seconds={time.perf_counter() - started:.1f}"
        )

    refreshed = load_partial_results(partial_path)
    missing = [row["prompt_id"] for row in rows if row["prompt_id"] not in refreshed]
    if missing:
        raise RuntimeError(f"Run incomplete; missing {missing[:10]}")
    ordered = [refreshed[row["prompt_id"]] for row in rows]
    summary = {
        "experiment_id": args.experiment_id,
        "model_id": config["model_id"],
        "model_revision": config["revision"],
        "model_path": str(args.model_path),
        "dataset": str(args.dataset),
        "prompt_count": len(ordered),
        "task_count": len({row["task_id"] for row in rows}),
        "conditions": sorted({row["condition"] for row in rows}),
        "seed": args.seed,
        "do_sample": args.do_sample,
        "temperature": args.temperature if args.do_sample else None,
        "top_p": args.top_p if args.do_sample else None,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "mean_input_tokens": sum(row["input_tokens"] for row in ordered) / len(ordered),
        "mean_generated_tokens": sum(row["generated_tokens"] for row in ordered) / len(ordered),
        "peak_vram_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3,
        "peak_vram_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"completed": True, "output_dir": str(output_dir), "prompt_count": len(ordered)}, indent=2))


if __name__ == "__main__":
    main()
