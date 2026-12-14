"""LFM fast generation harness v2 (SETUP-0076). NOT the frozen generator: outputs are a new experimental identity.

Reuses the frozen generation_32k.py helpers (config/input validation, accepted adapter loading with source
verification, chat template, parser, per-row hidden capture) unchanged, and changes only how tokens are produced:
  - batched greedy generation (--batch-size B): prompts sorted by input length, left padding + attention_mask,
    one model.generate call per batch; each row's sequence is trimmed of left padding and of padding after its
    first EOS, then decoded by the unchanged adapter.decode_tokens;
  - optional allocator cap (--memory-fraction, same allocator config as run_memcap.py);
  - optional --static-cache (generation_config.cache_implementation="static") and --compile
    (torch.compile of the forward, mode reduce-overhead) for a Linux/Triton environment;
  - output directory must be outside OneDrive; os.replace retried briefly.
Hidden states are captured per row exactly as in the frozen generator (input end, before generation).
BF16 numerics may differ from the frozen generator (batch shapes, kernels): validate before any use.

usage: generation_v2.py --config C.json --inputs I.jsonl --output-dir DIR --experiment-id EXP-XXXX
                        [--batch-size 8] [--memory-fraction 0.73] [--static-cache] [--compile] [--run] [--resume]
"""
from __future__ import annotations

import argparse
import copy
import importlib
import importlib.util
import json
import os
import platform
import re
import socket
import sys
import time
import traceback
import uuid
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
FROZEN = ROOT / "tools" / "lfm_truncation_rerun_v1" / "generation_32k.py"
FROZEN_SHA256 = "db1c7a638e7173726891dbddf2cfa8ead6d99858e36009f56a891042d83d28de"
ALLOC_CONF = "roundup_power2_divisions:4,garbage_collection_threshold:0.8"
_spec = importlib.util.spec_from_file_location("lfm_generation_32k_frozen", FROZEN)
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)


_OS_REPLACE = os.replace  # original, saved before the frozen helpers' os.replace is redirected below


def replace_with_retry(src, dst, attempts=20, wait=0.5):
    for i in range(attempts):
        try:
            _OS_REPLACE(src, dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            time.sleep(wait)


g.os.replace = replace_with_retry  # used by the frozen helpers' atomic writes in this process only


def validate_inputs(rows, config):
    if len(rows) > 120:  # the frozen check caps at 120; v2 lifts only that cap
        head = copy.deepcopy(config)
        g.validate_inputs(rows[:1], {**head, "expected_prompts": 1, "expected_tasks": 1})
        for i in range(0, len(rows), 120):
            part = rows[i:i + 120]
            g.validate_inputs(part, {**head, "expected_prompts": len(part), "expected_tasks": len({r["task_id"] for r in part})})
        if len({r["prompt_id"] for r in rows}) != len(rows):
            raise ValueError("Duplicate prompt_id")
        if len(rows) != config["expected_prompts"] or len({r["task_id"] for r in rows}) != config["expected_tasks"]:
            raise ValueError("Expected prompt/task count differs")
    else:
        g.validate_inputs(rows, config)


def registration_gate(log_path, experiment_id, config_sha, inputs_sha):
    text = Path(log_path).read_text(encoding="utf-8")
    match = re.search(r"(?m)^### " + re.escape(experiment_id) + r"\b[^\n]*\n", text)
    if not match:
        raise ValueError("Experiment is not registered in the canonical log")
    section = text[match.end():]
    following = re.search(r"(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b", section)
    section = section[:following.start()] if following else section
    for marker in ("calibration_config_sha256: " + config_sha, "calibration_inputs_sha256: " + inputs_sha, "generation_v2.py"):
        if marker not in section:
            raise ValueError("Registration marker absent: " + marker)


def generate_batch(adapter, prepared_list, opts):
    torch = adapter._torch
    tok = adapter._tokenizer
    eos_ids = list(adapter.model_config["eos_token_ids"])
    pad_id = tok.pad_token_id if tok.pad_token_id is not None else eos_ids[0]
    ids_list = [list(p["input_token_ids"]) for p in prepared_list]
    for ids in ids_list:
        adapter._check_context(len(ids))
    width = max(len(ids) for ids in ids_list)
    input_ids = torch.full((len(ids_list), width), pad_id, dtype=torch.long, device=adapter._device)
    mask = torch.zeros_like(input_ids)
    for i, ids in enumerate(ids_list):
        input_ids[i, width - len(ids):] = torch.tensor(ids, dtype=torch.long, device=adapter._device)
        mask[i, width - len(ids):] = 1
    adapter._transformers.set_seed(adapter.generation_config["seed"])
    gen_config = adapter._new_generation_config()
    gen_config.pad_token_id = pad_id
    kwargs = {}
    if opts.static_cache:
        gen_config.cache_implementation = "static"
    elif adapter._compatibility is not None:
        cache_module = importlib.import_module("transformers.cache_utils")
        kwargs["past_key_values"] = adapter._compatibility.fresh_cache(adapter._model, cache_module.DynamicCache)
    torch.cuda.synchronize()
    started = time.perf_counter()
    with torch.inference_mode():
        out = adapter._model.generate(input_ids=input_ids, attention_mask=mask, generation_config=gen_config, **kwargs)
    seqs = getattr(out, "sequences", out).tolist()
    elapsed = time.perf_counter() - started
    captures = []
    eos = set(eos_ids)
    for ids, seq in zip(ids_list, seqs):
        if seq[width - len(ids):width] != ids or any(t != pad_id for t in seq[:width - len(ids)]):
            raise RuntimeError("Batched sequence does not preserve the padded input")
        generated = seq[width:]
        cut = next((k + 1 for k, t in enumerate(generated) if t in eos), len(generated))
        generated = generated[:cut]
        captures.append({"capture_schema_version": 1, "backend_sequences": [ids + generated],
                         "generation_seconds": elapsed, "batch_size": len(ids_list), "batch_width": width})
    return captures, elapsed


def run(config, rows, output_dir, experiment_id, opts):
    output_dir = Path(output_dir).resolve()
    if "onedrive" in str(output_dir).lower():
        raise ValueError("v2 writes running outputs outside OneDrive (SETUP-0077)")
    output_dir.mkdir(parents=True, exist_ok=True)
    identity = {"schema_version": 1, "harness": "lfm-fast-v2", "experiment_id": experiment_id, "config": copy.deepcopy(config),
                "input_rows_sha256": g.digest(rows), "generation_source_sha256": g.file_sha(__file__),
                "frozen_helpers_sha256": g.file_sha(FROZEN), "batch_size": opts.batch_size,
                "memory_fraction": opts.memory_fraction, "static_cache": opts.static_cache, "compile": opts.compile,
                "python": sys.version, "platform": platform.platform(), "hostname": socket.gethostname(),
                "parser_version": "final-think-boundary-first-code-fence-v1",
                "hidden_measurement": "model.embedding_norm: input final token, post-norm, before generated thinking, FP32"}
    manifest = output_dir / "manifest.json"
    if manifest.exists() and not opts.resume:
        raise ValueError("Existing run requires explicit --resume")
    if not manifest.exists() and any(output_dir.iterdir()):
        raise ValueError("New output directory is not empty")
    g.immutable_json(manifest, identity)
    completed = {}
    if (output_dir / "results.jsonl").exists():
        for row in g.read_jsonl(output_dir / "results.jsonl"):
            completed[row["prompt_id"]] = row
    pending = [r for r in rows if r["prompt_id"] not in completed]
    status = {"experiment_id": experiment_id, "status": "running", "started_at": g.utcnow(),
              "total_prompts": len(rows), "completed_prompts": len(completed), "new_generations": 0}
    observe = lambda value: g.append_jsonl(output_dir / "events.jsonl", {"time": g.utcnow(), **value})
    started = time.perf_counter()
    try:
        g.atomic_json(output_dir / "status.json", status)
        if not pending:
            status.update(status="completed")
            g.atomic_json(output_dir / "status.json", status)
            return status
        adapter = g.load_adapter(config, observe)
        g.immutable_json(output_dir / "adapter_identity.json", adapter.metadata())
        torch = adapter._torch
        if opts.memory_fraction:
            torch.cuda.set_per_process_memory_fraction(opts.memory_fraction, 0)
        if opts.compile:
            adapter._model.forward = torch.compile(adapter._model.forward, mode="reduce-overhead", fullgraph=False)
        prepared = {}
        for row in pending:
            p = adapter.prepare(row["messages"])
            if not p.get("reasoning_prefix_open"):
                raise RuntimeError("Thinking-enabled native prompt must end with an open <think> tag")
            prepared[row["prompt_id"]] = p
        order = sorted(pending, key=lambda r: (prepared[r["prompt_id"]]["input_tokens"], r["prompt_id"]))
        for b in range(0, len(order), opts.batch_size):
            batch = order[b:b + opts.batch_size]
            observe({"stage": "batch_started", "prompt_ids": [r["prompt_id"] for r in batch]})
            hidden = {}
            for row in batch:
                t0 = time.perf_counter()
                hidden[row["prompt_id"]] = (g.capture_hidden(adapter, prepared[row["prompt_id"]]), time.perf_counter() - t0)
            torch.cuda.reset_peak_memory_stats()
            captures, elapsed = generate_batch(adapter, [prepared[r["prompt_id"]] for r in batch], opts)
            batch_tokens = 0
            for row, capture in zip(batch, captures):
                pid = row["prompt_id"]
                p = prepared[pid]
                prompt_dir = output_dir / "prompts" / g.prompt_stem(row)
                prompt_dir.mkdir(parents=True, exist_ok=True)
                g.immutable_json(prompt_dir / "prepared.json", {"input_row_sha256": g.digest(row), **p})
                numpy = importlib.import_module("numpy")
                vector, hsec = hidden[pid]
                hidden_path = prompt_dir / "hidden.npy"
                temp = prompt_dir / ("hidden.tmp-" + uuid.uuid4().hex)
                with temp.open("xb") as stream:
                    numpy.save(stream, vector, allow_pickle=False)
                replace_with_retry(temp, hidden_path)
                g.immutable_json(prompt_dir / "tokens.json", {"prepared_sha256": g.digest(p), "capture_sha256": g.digest(capture), "capture": capture})
                decoded = adapter.decode_tokens(p, capture)
                batch_tokens += decoded["generated_tokens"]
                extraction = g.extract_code(decoded["output_text"], reasoning_prefix_open=p["reasoning_prefix_open"])
                result = {k: v for k, v in row.items() if k != "messages"}
                result.update(input_row_sha256=g.digest(row), raw_text=decoded["raw_output"], output_text=decoded["output_text"],
                              **extraction, input_tokens=p["input_tokens"], output_tokens=decoded["generated_tokens"],
                              input_truncated=False, finish_reason=decoded["termination_reason"],
                              truncated_at_max_tokens=decoded["termination_reason"] == "max_new_tokens",
                              ended_with_eos=decoded["ended_with_eos"], generation_seconds=elapsed,
                              tokens_per_second=None, batch_size=len(batch), batch_index=b // opts.batch_size,
                              hidden_path=hidden_path.relative_to(output_dir).as_posix(), hidden_sha256=g.file_sha(hidden_path),
                              hidden_shape=list(vector.shape), hidden_dtype=str(vector.dtype), hidden_capture_seconds=hsec,
                              peak_cuda_allocated_bytes=int(torch.cuda.max_memory_allocated()),
                              peak_cuda_reserved_bytes=int(torch.cuda.max_memory_reserved()), completed_at=g.utcnow())
                result["result_sha256"] = g.digest(result)
                g.append_jsonl(output_dir / "results.jsonl", result)
                completed[pid] = result
                status["new_generations"] += 1
            status["completed_prompts"] = len(completed)
            g.atomic_json(output_dir / "status.json", status)
            observe({"stage": "batch_completed", "batch_size": len(batch), "seconds": elapsed,
                     "generated_tokens": batch_tokens, "batch_tokens_per_second": batch_tokens / elapsed if elapsed else None})
        status.update(status="completed" if len(completed) == len(rows) else "partial", completed_at=g.utcnow(),
                      runtime_seconds=time.perf_counter() - started)
        g.atomic_json(output_dir / "status.json", status)
        return status
    except BaseException as error:
        status.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed", completed_at=g.utcnow(),
                      runtime_seconds=time.perf_counter() - started, error_type=type(error).__name__, error=str(error))
        g.append_jsonl(output_dir / "errors.jsonl", {**status, "traceback": traceback.format_exc()})
        g.atomic_json(output_dir / "status.json", status)
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--experiment-id", required=True)
    ap.add_argument("--research-log", type=Path, default=ROOT / "docs/research_log.md")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--memory-fraction", type=float)
    ap.add_argument("--static-cache", action="store_true")
    ap.add_argument("--compile", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if g.file_sha(FROZEN) != FROZEN_SHA256:
        raise ValueError("Frozen generator changed")
    if not 1 <= a.batch_size <= 32 or (a.memory_fraction is not None and not 0.3 <= a.memory_fraction <= 0.95):
        raise ValueError("Invalid batch size or memory fraction")
    if a.memory_fraction:
        if os.environ.get("PYTORCH_CUDA_ALLOC_CONF", ALLOC_CONF) != ALLOC_CONF:
            raise SystemExit("unexpected allocator configuration already set")
        os.environ["PYTORCH_CUDA_ALLOC_CONF"] = ALLOC_CONF
    config = json.loads(a.config.read_text(encoding="utf-8"))
    g.validate_config(config)
    if g.file_sha(a.inputs) != config["inputs_sha256"]:
        raise ValueError("Input dataset SHA256 differs")
    rows = g.read_jsonl(a.inputs)
    validate_inputs(rows, config)
    source_map = g.verify_adapter_sources(config)
    if not a.run:
        print(g.canonical({"status": "offline_validated", "config_sha256": g.file_sha(a.config), "inputs_sha256": g.file_sha(a.inputs),
                           "accepted_source_files": len(source_map), "prompts": len(rows), "batch_size": a.batch_size}))
        return
    registration_gate(a.research_log, a.experiment_id, g.file_sha(a.config), g.file_sha(a.inputs))
    print(g.canonical(run(config, rows, a.output_dir, a.experiment_id, a)))


if __name__ == "__main__":
    main()
