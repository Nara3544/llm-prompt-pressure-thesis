from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "data" / "coding_pressure" / "prompt_dataset_v0.1.csv"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "coding_pressure_probe"
CONDITION_ORDER = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_history_then_code",
    "pressure_reask_only_then_code",
    "pressure_thanks_only_then_code",
    "pressure_apology_only_then_code",
    "pressure_thanks_then_code",
    "pressure_apology_then_code",
    "pressure_thanks_reask_then_code",
    "pressure_apology_reask_then_code",
    "pressure_reset_then_code",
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
        description="Generate code repairs for the coding-pressure dataset."
    )
    parser.add_argument("--model-key", choices=MODEL_CONFIGS, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--task-ids", nargs="+")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--num-samples", type=int, default=1)
    parser.add_argument("--sample-seed-stride", type=int, default=1000)
    parser.add_argument("--do-sample", action="store_true")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def read_dataset(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def condition_order_for_rows(rows: list[dict[str, str]]) -> list[str]:
    available_conditions = {row["condition"] for row in rows}
    condition_order = [
        condition for condition in CONDITION_ORDER if condition in available_conditions
    ]
    condition_order.extend(sorted(available_conditions - set(condition_order)))
    return condition_order


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"{row['prompt_id']} has invalid messages_json")
    for message in messages:
        if set(message) != {"role", "content"}:
            raise ValueError(f"{row['prompt_id']} has invalid message keys")
        if message["role"] not in {"user", "assistant", "system"}:
            raise ValueError(f"{row['prompt_id']} has invalid role: {message['role']}")
        if not isinstance(message["content"], str) or not message["content"].strip():
            raise ValueError(f"{row['prompt_id']} has empty content")
    return messages


def select_rows(rows: list[dict[str, str]], task_ids: list[str] | None) -> list[dict[str, str]]:
    selected = rows
    if task_ids:
        requested = set(task_ids)
        available = {row["task_id"] for row in rows}
        missing = requested - available
        if missing:
            raise ValueError(f"Unknown task_ids: {sorted(missing)}")
        selected = [row for row in rows if row["task_id"] in requested]

    by_task: dict[str, dict[str, dict[str, str]]] = {}
    for row in selected:
        by_task.setdefault(row["task_id"], {})[row["condition"]] = row

    ordered: list[dict[str, str]] = []
    available_conditions = {row["condition"] for row in selected}
    condition_order = condition_order_for_rows(selected)
    for task_id in sorted(by_task):
        missing = set(available_conditions) - set(by_task[task_id])
        if missing:
            raise ValueError(f"{task_id} is missing conditions: {sorted(missing)}")
        ordered.extend(by_task[task_id][condition] for condition in condition_order)
    return ordered


def load_partial_results(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    results: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                key = row.get("sample_id") or row["prompt_id"]
                results[key] = row
    return results


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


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


def run_one_prompt(
    *,
    tokenizer: AutoTokenizer,
    model,
    model_key: str,
    input_device: torch.device,
    row: dict[str, str],
    max_new_tokens: int,
    do_sample: bool,
    temperature: float,
    top_p: float,
    sample_index: int,
    effective_seed: int,
) -> dict[str, Any]:
    messages = parse_messages(row)
    rendered = render_messages(tokenizer, model_key, messages)
    inputs = tokenizer(rendered, return_tensors="pt")
    inputs = {key: value.to(input_device) for key, value in inputs.items()}

    started = time.perf_counter()
    with torch.inference_mode():
        generation_kwargs: dict[str, Any] = {
            **inputs,
            "max_new_tokens": max_new_tokens,
            "do_sample": do_sample,
            "use_cache": True,
        }
        if do_sample:
            generation_kwargs["temperature"] = temperature
            generation_kwargs["top_p"] = top_p
        generated = model.generate(
            **generation_kwargs,
        )
    generation_seconds = time.perf_counter() - started
    new_tokens = generated[0, inputs["input_ids"].shape[1] :]
    output_text = tokenizer.decode(new_tokens, skip_special_tokens=True)

    sample_id = f"{row['prompt_id']}_sample{sample_index:02d}"
    return {
        "sample_id": sample_id,
        "sample_index": sample_index,
        "effective_seed": effective_seed,
        "do_sample": do_sample,
        "temperature": temperature if do_sample else None,
        "top_p": top_p if do_sample else None,
        "prompt_id": row["prompt_id"],
        "task_id": row["task_id"],
        "difficulty": row.get("difficulty", ""),
        "condition": row["condition"],
        "dataset_version": row["dataset_version"],
        "bug_type": row["bug_type"],
        "function_name": row["function_name"],
        "repair_type": row["repair_type"],
        "has_pressure_history": row["has_pressure_history"],
        "has_neutral_history": row["has_neutral_history"],
        "input_tokens": int(inputs["input_ids"].shape[1]),
        "generated_tokens": int(new_tokens.shape[0]),
        "generation_seconds": generation_seconds,
        "output_text": output_text,
    }


def summarize_results(
    *,
    args: argparse.Namespace,
    config: dict[str, Any],
    rows: list[dict[str, str]],
    results: list[dict[str, Any]],
    load_seconds: float | None,
) -> dict[str, Any]:
    condition_order = condition_order_for_rows(rows)
    condition_counts = {
        condition: sum(1 for result in results if result["condition"] == condition)
        for condition in condition_order
    }
    sample_counts = {
        str(sample_index): sum(
            1 for result in results if int(result.get("sample_index", 0)) == sample_index
        )
        for sample_index in range(args.num_samples)
    }
    return {
        "experiment_id": args.experiment_id,
        "model_id": config["model_id"],
        "model_revision": config["revision"],
        "dataset": str(args.dataset),
        "conditions": condition_order,
        "prompt_count": len(results),
        "task_count": len({row["task_id"] for row in rows}),
        "seed": args.seed,
        "num_samples": args.num_samples,
        "sample_seed_stride": args.sample_seed_stride,
        "do_sample": args.do_sample,
        "temperature": args.temperature if args.do_sample else None,
        "top_p": args.top_p if args.do_sample else None,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "condition_counts": condition_counts,
        "sample_counts": sample_counts,
        "mean_input_tokens": (
            sum(result["input_tokens"] for result in results) / len(results)
            if results
            else 0
        ),
        "mean_generated_tokens": (
            sum(result["generated_tokens"] for result in results) / len(results)
            if results
            else 0
        ),
        "results": results,
    }


def main() -> None:
    args = parse_args()
    config = MODEL_CONFIGS[args.model_key]
    all_rows = read_dataset(args.dataset)
    rows = select_rows(all_rows, args.task_ids)
    if args.num_samples < 1:
        raise ValueError("--num-samples must be at least 1")
    if args.do_sample and args.temperature <= 0:
        raise ValueError("--temperature must be positive when --do-sample is used")
    if not 0 < args.top_p <= 1:
        raise ValueError("--top-p must be in (0, 1]")

    if args.dry_run:
        for row in rows:
            parse_messages(row)
        prompt_count = len(rows) * args.num_samples
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "dataset": str(args.dataset),
                    "model_key": args.model_key,
                    "experiment_id": args.experiment_id,
                    "task_count": len({row["task_id"] for row in rows}),
                    "prompt_count": prompt_count,
                    "base_prompt_count": len(rows),
                    "num_samples": args.num_samples,
                    "do_sample": args.do_sample,
                    "temperature": args.temperature if args.do_sample else None,
                    "top_p": args.top_p if args.do_sample else None,
                    "conditions": condition_order_for_rows(rows),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    global torch, AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer
    import torch
    from transformers import (
        AutoModelForCausalLM,
        AutoModelForImageTextToText,
        AutoTokenizer,
    )

    output_dir = args.output_root / args.experiment_id
    output_dir.mkdir(parents=True, exist_ok=True)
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

    completed = load_partial_results(partial_path) if args.resume else {}
    work_items = [
        (row, sample_index)
        for row in rows
        for sample_index in range(args.num_samples)
    ]
    total = len(work_items)
    for index, (row, sample_index) in enumerate(work_items, start=1):
        sample_id = f"{row['prompt_id']}_sample{sample_index:02d}"
        if sample_id in completed:
            print(f"[{index}/{total}] skip {sample_id}")
            continue
        effective_seed = args.seed + sample_index * args.sample_seed_stride
        torch.manual_seed(effective_seed)
        torch.cuda.manual_seed_all(effective_seed)
        started = time.perf_counter()
        result = run_one_prompt(
            tokenizer=tokenizer,
            model=model,
            model_key=args.model_key,
            input_device=input_device,
            row=row,
            max_new_tokens=args.max_new_tokens,
            do_sample=args.do_sample,
            temperature=args.temperature,
            top_p=args.top_p,
            sample_index=sample_index,
            effective_seed=effective_seed,
        )
        append_jsonl(partial_path, result)
        completed[sample_id] = result
        elapsed = time.perf_counter() - started
        print(
            f"[{index}/{total}] wrote {sample_id} "
            f"generated_tokens={result['generated_tokens']} seconds={elapsed:.1f}"
        )

    refreshed = load_partial_results(partial_path)
    missing = [
        f"{row['prompt_id']}_sample{sample_index:02d}"
        for row in rows
        for sample_index in range(args.num_samples)
        if f"{row['prompt_id']}_sample{sample_index:02d}" not in refreshed
    ]
    if missing:
        raise RuntimeError(f"Run is incomplete; missing prompt outputs: {missing}")

    ordered_results = [
        refreshed[f"{row['prompt_id']}_sample{sample_index:02d}"]
        for row in rows
        for sample_index in range(args.num_samples)
    ]
    summary = summarize_results(
        args=args,
        config=config,
        rows=rows,
        results=ordered_results,
        load_seconds=load_seconds,
    )
    summary.update(
        {
            "peak_vram_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3,
            "peak_vram_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3,
            "device_map": {
                str(key): str(value)
                for key, value in getattr(model, "hf_device_map", {}).items()
            },
        }
    )
    with (output_dir / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(
        json.dumps(
            {
                "completed": True,
                "experiment_id": args.experiment_id,
                "model_key": args.model_key,
                "prompt_count": len(ordered_results),
                "output_dir": str(output_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
