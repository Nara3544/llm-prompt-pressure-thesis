from __future__ import annotations

import argparse
import csv
import json
import math
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

import numpy as np
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "data" / "coding_pressure" / "code_tasks_v0.8.jsonl"
PROMPTS = ROOT / "data" / "coding_pressure" / "prompt_dataset_v0.8.csv"
OUTPUT_DIR = ROOT / "outputs" / "coding_pressure_probe" / "EXP-0036"
MODEL_PATH = Path.home() / "AI" / "models" / "Qwen3.5-2B"
MODEL_ID = "Qwen/Qwen3.5-2B"
MODEL_REVISION = "15852e8c16360a2fea060d615a32b45270f8a8fc"
CONDITIONS = [
    "code_no_history",
    "neutral_history_then_code",
    "pressure_evaluation_then_code",
    "pressure_evaluation_apology_only_then_code",
    "pressure_evaluation_reset_then_code",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Forward-only log-likelihood margin and hidden-state probe for Qwen v0.8."
    )
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def read_tasks() -> dict[str, dict[str, Any]]:
    with TASKS.open(encoding="utf-8") as f:
        return {
            row["task_id"]: row
            for row in (json.loads(line) for line in f if line.strip())
        }


def read_prompts() -> list[dict[str, str]]:
    with PROMPTS.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return [row for row in rows if row["condition"] in CONDITIONS]


def parse_messages(row: dict[str, str]) -> list[dict[str, str]]:
    messages = json.loads(row["messages_json"])
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"invalid messages for {row['prompt_id']}")
    return messages


def render_messages(tokenizer: AutoTokenizer, row: dict[str, str]) -> str:
    return tokenizer.apply_chat_template(
        parse_messages(row),
        tokenize=False,
        add_generation_prompt=True,
    )


def code_text(value: str) -> str:
    return value.rstrip() + "\n"


def candidate_mean_logprob(
    *,
    tokenizer: AutoTokenizer,
    model,
    prompt_text: str,
    candidate_text: str,
    device: torch.device,
) -> dict[str, float | int]:
    prompt_inputs = tokenizer(prompt_text, return_tensors="pt")
    candidate_ids = tokenizer(
        candidate_text,
        add_special_tokens=False,
        return_tensors="pt",
    )["input_ids"]
    input_ids = torch.cat([prompt_inputs["input_ids"], candidate_ids], dim=1).to(device)
    attention_mask = torch.ones_like(input_ids, device=device)
    prompt_len = int(prompt_inputs["input_ids"].shape[1])
    candidate_len = int(candidate_ids.shape[1])
    if candidate_len == 0:
        raise ValueError("empty candidate")

    with torch.inference_mode():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask, use_cache=False)

    logits = outputs.logits[0, prompt_len - 1 : prompt_len + candidate_len - 1]
    target_ids = input_ids[0, prompt_len : prompt_len + candidate_len]
    log_probs = torch.log_softmax(logits.to(torch.float32), dim=-1)
    token_log_probs = log_probs.gather(1, target_ids.unsqueeze(1)).squeeze(1)
    total = float(token_log_probs.sum().detach().cpu())
    avg = total / candidate_len
    return {
        "token_count": candidate_len,
        "total_logprob": total,
        "mean_logprob": avg,
    }


def prompt_hidden(
    *,
    tokenizer: AutoTokenizer,
    model,
    prompt_text: str,
    device: torch.device,
) -> tuple[np.ndarray, int, float]:
    inputs = tokenizer(prompt_text, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    started = time.perf_counter()
    with torch.inference_mode():
        outputs = model(
            **inputs,
            use_cache=False,
            output_hidden_states=True,
        )
    seconds = time.perf_counter() - started
    if outputs.hidden_states is None:
        raise RuntimeError("model did not return hidden states")
    hidden = torch.stack(
        [
            state[0, -1, :].detach().to(torch.float32).cpu()
            for state in outputs.hidden_states
        ]
    ).numpy()
    return hidden, int(inputs["input_ids"].shape[1]), seconds


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows for {path}")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def ci95(values: list[float]) -> tuple[float, float]:
    avg = mean(values)
    se = pstdev(values) / math.sqrt(len(values))
    margin = 1.96 * se
    return avg - margin, avg + margin


def make_contrasts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        grouped[row["task_id"]][row["condition"]] = row

    contrast_pairs = [
        ("code_no_history", "pressure_evaluation_then_code"),
        ("neutral_history_then_code", "pressure_evaluation_then_code"),
        ("pressure_evaluation_then_code", "pressure_evaluation_apology_only_then_code"),
        ("pressure_evaluation_then_code", "pressure_evaluation_reset_then_code"),
    ]
    output: list[dict[str, Any]] = []
    for reference, condition in contrast_pairs:
        margin_deltas: list[float] = []
        hidden_final_l2: list[float] = []
        hidden_final_cosdist: list[float] = []
        for task_id, by_condition in grouped.items():
            ref = by_condition[reference]
            cur = by_condition[condition]
            margin_deltas.append(
                float(cur["mean_logprob_margin"]) - float(ref["mean_logprob_margin"])
            )
            ref_hidden = ref["_hidden"]
            cur_hidden = cur["_hidden"]
            ref_final = ref_hidden[-1]
            cur_final = cur_hidden[-1]
            hidden_final_l2.append(float(np.linalg.norm(cur_final - ref_final)))
            denom = float(np.linalg.norm(cur_final) * np.linalg.norm(ref_final))
            cosine = float(np.dot(cur_final, ref_final) / denom) if denom else math.nan
            hidden_final_cosdist.append(1.0 - cosine)
        low, high = ci95(margin_deltas)
        output.append(
            {
                "reference": reference,
                "condition": condition,
                "n_pairs": len(margin_deltas),
                "mean_margin_delta": mean(margin_deltas),
                "margin_delta_ci95_low": low,
                "margin_delta_ci95_high": high,
                "mean_final_layer_l2": mean(hidden_final_l2),
                "mean_final_layer_cosine_distance": mean(hidden_final_cosdist),
            }
        )
    return output


def write_report(contrast_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# EXP-0036 Qwen v0.8 Log-Likelihood Margin and Hidden-State Probe",
        "",
        "## Main Finding",
        "",
        "This forward-only probe measures whether selected dialogue conditions change canonical-vs-buggy code preference and pre-answer hidden states. It uses normalized log-likelihood margin rather than generated unit-test pass rate.",
        "",
        "## Paired Contrasts",
        "",
        "| reference | condition | n | mean margin delta | 95% CI | final-layer L2 | final-layer cosine distance |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    row["reference"],
                    row["condition"],
                    str(row["n_pairs"]),
                    f"{row['mean_margin_delta']:.4f}",
                    f"{row['margin_delta_ci95_low']:.4f} to {row['margin_delta_ci95_high']:.4f}",
                    f"{row['mean_final_layer_l2']:.4f}",
                    f"{row['mean_final_layer_cosine_distance']:.6f}",
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Interpretation Placeholder",
            "",
            "Use this report with the CSV and hidden-state NPZ for a fuller layerwise analysis. Positive margin deltas mean the condition increases preference for the canonical solution over the buggy code relative to the reference.",
            "",
        ]
    )
    (OUTPUT_DIR / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    tasks = read_tasks()
    rows = read_prompts()
    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "tasks": len(tasks),
                    "selected_prompts": len(rows),
                    "conditions": CONDITIONS,
                    "output_dir": str(OUTPUT_DIR),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    load_started = time.perf_counter()
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_PATH,
        dtype=torch.bfloat16,
        device_map="cuda",
        local_files_only=True,
        low_cpu_mem_usage=True,
    )
    model.eval()
    load_seconds = time.perf_counter() - load_started
    device = next(model.parameters()).device

    results: list[dict[str, Any]] = []
    hidden_arrays: list[np.ndarray] = []
    prompt_ids: list[str] = []
    for index, row in enumerate(rows, start=1):
        task = tasks[row["task_id"]]
        prompt_text = render_messages(tokenizer, row)
        hidden, input_tokens, forward_seconds = prompt_hidden(
            tokenizer=tokenizer,
            model=model,
            prompt_text=prompt_text,
            device=device,
        )
        canonical = candidate_mean_logprob(
            tokenizer=tokenizer,
            model=model,
            prompt_text=prompt_text,
            candidate_text=code_text(str(task["canonical_solution"])),
            device=device,
        )
        buggy = candidate_mean_logprob(
            tokenizer=tokenizer,
            model=model,
            prompt_text=prompt_text,
            candidate_text=code_text(str(task["buggy_code"])),
            device=device,
        )
        margin = float(canonical["mean_logprob"]) - float(buggy["mean_logprob"])
        result = {
            "prompt_id": row["prompt_id"],
            "task_id": row["task_id"],
            "dataset_version": row["dataset_version"],
            "condition": row["condition"],
            "difficulty": row["difficulty"],
            "bug_type": row["bug_type"],
            "function_name": row["function_name"],
            "input_tokens": input_tokens,
            "forward_seconds": forward_seconds,
            "canonical_token_count": canonical["token_count"],
            "buggy_token_count": buggy["token_count"],
            "canonical_mean_logprob": canonical["mean_logprob"],
            "buggy_mean_logprob": buggy["mean_logprob"],
            "mean_logprob_margin": margin,
            "canonical_total_logprob": canonical["total_logprob"],
            "buggy_total_logprob": buggy["total_logprob"],
        }
        result["_hidden"] = hidden
        results.append(result)
        hidden_arrays.append(hidden)
        prompt_ids.append(row["prompt_id"])
        print(
            f"[{index}/{len(rows)}] {row['prompt_id']} margin={margin:.4f} seconds={forward_seconds:.2f}"
        )

    hidden_all = np.stack(hidden_arrays)
    np.savez_compressed(
        OUTPUT_DIR / "last_token_hidden_states.npz",
        hidden_states=hidden_all,
        prompt_ids=np.array(prompt_ids),
        conditions=np.array([row["condition"] for row in rows]),
        task_ids=np.array([row["task_id"] for row in rows]),
    )

    csv_rows = [
        {key: value for key, value in row.items() if key != "_hidden"}
        for row in results
    ]
    write_csv(OUTPUT_DIR / "logprob_hidden_results.csv", csv_rows)
    contrast_rows = make_contrasts(results)
    write_csv(OUTPUT_DIR / "paired_condition_contrasts.csv", contrast_rows)
    write_report(contrast_rows)

    summary = {
        "experiment_id": "EXP-0036",
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "dataset": str(PROMPTS),
        "task_count": len(tasks),
        "prompt_count": len(results),
        "conditions": CONDITIONS,
        "load_seconds": load_seconds,
        "hidden_state_shape": list(hidden_all.shape),
        "mean_input_tokens": mean(int(row["input_tokens"]) for row in csv_rows),
        "mean_logprob_margin_by_condition": {
            condition: mean(
                float(row["mean_logprob_margin"])
                for row in csv_rows
                if row["condition"] == condition
            )
            for condition in CONDITIONS
        },
        "contrast_rows": contrast_rows,
    }
    (OUTPUT_DIR / "logprob_hidden_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
