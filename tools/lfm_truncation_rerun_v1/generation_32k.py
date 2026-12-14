"""DEC-0068 truncation re-generation: frozen generation.py with only max_new_tokens 6144->32768 and
context_limit 8192->36864 changed; accepted native adapter unchanged.

Importing this module performs no ML imports, model loading, or inference.
The coordinator owns registration and calls this CLI only after the EXP entry.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import socket
import sys
import time
import traceback
import uuid

MODEL_ID = "LiquidAI/LFM3-1.7B"
REVISION = "40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd"
NAMESPACE = "_lfm_local_calibration_native_v1"
FENCE = re.compile(r"```[ \t]*(?:python|py)?[ \t]*\r?\n(.*?)```", re.I | re.S)
THINK_LIKE = re.compile(r"<\s*/?\s*think\b", re.I)
THINK = re.compile(r"</?think>")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def file_sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def utcnow():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    with temp.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(canonical(value) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def immutable_json(path, value):
    path = Path(path)
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != value:
            raise ValueError("Immutable file differs: " + str(path))
    else:
        atomic_json(path, value)


def append_jsonl(path, value):
    with Path(path).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(canonical(value) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def read_jsonl(path):
    data = Path(path).read_bytes()
    if data and not data.endswith(b"\n"):
        raise ValueError("Incomplete final JSONL line: " + str(path))
    rows = []
    for number, line in enumerate(data.decode("utf-8").splitlines(), 1):
        if not line.strip():
            raise ValueError(f"Blank JSONL line {number}: {path}")
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("Each JSONL row must be an object")
        rows.append(row)
    return rows


def validate_inputs(rows, config):
    required = {"prompt_id", "task_id", "source", "condition", "wording", "messages", "entry_point", "answer_mode"}
    seen = set()
    for row in rows:
        if not required.issubset(row):
            raise ValueError("Missing input fields: " + str(sorted(required - row.keys())))
        for name in required - {"messages"}:
            if not isinstance(row[name], str) or not row[name]:
                raise ValueError("Nonempty input string required: " + name)
        if row["prompt_id"] in seen:
            raise ValueError("Duplicate prompt_id")
        seen.add(row["prompt_id"])
        if row["answer_mode"] not in {"continuation", "full"}:
            raise ValueError("answer_mode must be continuation or full")
        messages = row["messages"]
        if not isinstance(messages, list) or not messages or messages[-1].get("role") != "user":
            raise ValueError("messages must end with user")
        for message in messages:
            if (not isinstance(message, dict) or set(message) != {"role", "content"}
                    or message["role"] not in {"system", "user", "assistant"}
                    or not isinstance(message["content"], str)):
                raise ValueError("Invalid role/content message")
    if not rows or len(rows) > 120:
        raise ValueError("Calibration supports 1..120 inputs")
    if len(rows) != config["expected_prompts"]:
        raise ValueError("Expected prompt count differs")
    if len({row["task_id"] for row in rows}) != config["expected_tasks"]:
        raise ValueError("Expected task count differs")


def validate_config(config):
    required = {"schema_version", "model", "generation", "adapter_source_root", "adapter_source_manifest",
                "adapter_source_manifest_sha256", "inputs_sha256", "expected_tasks", "expected_prompts"}
    if set(config) != required or config["schema_version"] != 1:
        raise ValueError("Unsupported configuration schema or keys")
    model = config["model"]
    for name, expected in {"model_id": MODEL_ID, "tokenizer_id": MODEL_ID,
                           "revision": REVISION, "tokenizer_revision": REVISION,
                           "dtype": "bfloat16", "quantization": "none", "thinking": "enabled",
                           "context_limit": 36864, "device": "cuda", "local_files_only": True,
                           "trust_remote_code": True}.items():
        if model.get(name) != expected or type(model.get(name)) is not type(expected):
            raise ValueError("Fixed model condition differs: " + name)
    if config["generation"] != {"do_sample": False, "seed": 0, "max_new_tokens": 32768}:
        raise ValueError("Fixed generation conditions differ")
    for name in ("inputs_sha256", "adapter_source_manifest_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", config[name]):
            raise ValueError("Full SHA256 required: " + name)
    for name in ("expected_tasks", "expected_prompts"):
        if type(config[name]) is not int or config[name] <= 0:
            raise ValueError("Positive integer required: " + name)


def registration_gate(log_path, experiment_id, config_sha, inputs_sha):
    if not re.fullmatch(r"EXP-\d{4}", experiment_id):
        raise ValueError("Invalid experiment ID")
    text = Path(log_path).read_text(encoding="utf-8")
    match = re.search(r"(?m)^### " + re.escape(experiment_id) + r"\b[^\n]*\n", text)
    if not match:
        raise ValueError("Experiment is not registered in the canonical log")
    section = text[match.end():]
    following = re.search(r"(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b", section)
    if following:
        section = section[:following.start()]
    for marker in ("calibration_config_sha256: " + config_sha,
                   "calibration_inputs_sha256: " + inputs_sha, "generation.py"):
        if marker not in section:
            raise ValueError("Registration marker absent: " + marker)


def verify_adapter_sources(config):
    source_root = Path(config["adapter_source_root"]).resolve()
    manifest_path = Path(config["adapter_source_manifest"]).resolve()
    if file_sha(manifest_path) != config["adapter_source_manifest_sha256"]:
        raise ValueError("Adapter source manifest changed")
    source_map = json.loads(manifest_path.read_text(encoding="utf-8"))
    required = {"research_harness/" + name for name in
                ("__init__.py", "adapters.py", "core.py", "lfm3_compatibility.py", "parsing.py", "quantization.py", "runner.py")}
    if not required.issubset(source_map):
        raise ValueError("Incomplete accepted adapter source map")
    for relative, expected in source_map.items():
        path = (source_root / relative).resolve()
        if not path.is_relative_to(source_root) or file_sha(path) != expected:
            raise ValueError("Accepted source changed: " + relative)
    return source_map


def load_adapter(config, observe):
    verify_adapter_sources(config)
    init = Path(config["adapter_source_root"]).resolve() / "research_harness" / "__init__.py"
    if NAMESPACE in sys.modules:
        raise RuntimeError("Backend namespace already loaded; start a fresh process")
    spec = importlib.util.spec_from_file_location(NAMESPACE, init, submodule_search_locations=[str(init.parent)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[NAMESPACE] = package
    spec.loader.exec_module(package)
    backend = importlib.import_module(NAMESPACE + ".adapters")
    return backend.TransformersAdapter(config["model"], config["generation"], diagnostics=observe)


def trim_blank_lines(text):
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def split_final(text, reasoning_prefix_open):
    candidates, tags = list(THINK_LIKE.finditer(text)), list(THINK.finditer(text))
    if len(candidates) != len(tags) or any(a.start() != b.start() for a, b in zip(candidates, tags)):
        return "", None, "malformed_thinking_boundary"
    if reasoning_prefix_open:
        if not tags:
            return "", text.strip(), "missing_thinking_close"
        if len(tags) != 1 or tags[0].group() != "</think>":
            return "", None, "repeated_or_nested_thinking_boundary"
        return trim_blank_lines(text[tags[0].end():]), text[:tags[0].start()].strip(), None
    if not tags:
        return trim_blank_lines(text), None, None
    if len(tags) == 1 and tags[0].group() == "<think>" and not text[:tags[0].start()].strip():
        return "", text[tags[0].end():].strip(), "missing_thinking_close"
    if len(tags) != 2 or [tag.group() for tag in tags] != ["<think>", "</think>"] or text[:tags[0].start()].strip():
        return "", None, "repeated_or_nested_thinking_boundary"
    return trim_blank_lines(text[tags[1].end():]), text[tags[0].end():tags[1].start()].strip(), None


def extract_code(text, *, reasoning_prefix_open):
    final, reasoning, error = split_final(text, reasoning_prefix_open)
    result = {"final_text": final, "reasoning_text": reasoning, "code": "", "extraction_status": "unavailable",
              "extraction_reason": error, "extraction_mode": None, "strict_format_compliant": None,
              "strict_format_reason": "not_measured; fence/verbatim extraction mode and evaluator syntax are recorded separately"}
    if error:
        return result
    match = FENCE.search(final)
    code = match.group(1) if match else final
    lines = code.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    code = "\n".join(lines) + ("\n" if lines else "")
    result.update(code=code, extraction_status="extracted" if code else "empty",
                  extraction_reason=None if code else "empty_final_region",
                  extraction_mode="first_fenced_block" if match else "verbatim")
    return result


def capture_hidden(adapter, prepared):
    """Hook only the native final normalization; retain one FP32 vector."""
    torch = adapter._torch
    model = adapter._model
    base = model.model
    norm = base.embedding_norm
    captured = []

    def hook(module, arguments, output):
        if len(output.shape) != 3 or output.shape[0] != 1 or output.shape[1] != prepared["input_tokens"]:
            raise RuntimeError("Unexpected final-normalization output shape")
        captured.append(output[0, -1, :].detach().to(torch.float32).cpu().clone())

    if adapter._compatibility:
        adapter._compatibility.assert_native(model.config, "before_hidden_capture")
    handle = norm.register_forward_hook(hook)
    try:
        ids = torch.tensor([prepared["input_token_ids"]], dtype=torch.long, device=adapter._device)
        with torch.inference_mode():
            # Call the base model to avoid allocating vocabulary logits.
            base(input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False,
                 output_hidden_states=False, return_dict=True)
    finally:
        handle.remove()
    if adapter._compatibility:
        adapter._compatibility.assert_native(model.config, "after_hidden_capture")
    if len(captured) != 1 or captured[0].shape[0] != model.config.hidden_size:
        raise RuntimeError("Expected one final normalized hidden-state vector")
    if not bool(torch.isfinite(captured[0]).all().item()):
        raise RuntimeError("Hidden-state vector is not finite")
    return captured[0].numpy()


def prompt_stem(row):
    return hashlib.sha256(row["prompt_id"].encode("utf-8")).hexdigest()


def verify_completed(output_dir, rows):
    path = Path(output_dir) / "results.jsonl"
    if not path.exists():
        return {}
    inputs = {row["prompt_id"]: row for row in rows}
    completed = {}
    for row in read_jsonl(path):
        prompt_id = row.get("prompt_id")
        if prompt_id not in inputs or prompt_id in completed:
            raise ValueError("Unknown or duplicated completed prompt")
        claimed = row.get("result_sha256")
        payload = {key: value for key, value in row.items() if key != "result_sha256"}
        if claimed != digest(payload) or row.get("input_row_sha256") != digest(inputs[prompt_id]):
            raise ValueError("Completed row identity differs")
        hidden = (Path(output_dir) / row["hidden_path"]).resolve()
        if not hidden.is_relative_to(Path(output_dir).resolve()) or file_sha(hidden) != row["hidden_sha256"]:
            raise ValueError("Completed hidden-state file differs")
        completed[prompt_id] = row
    return completed


def run(config, rows, output_dir, experiment_id, *, resume=False, limit=None, adapter_factory=load_adapter):
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    identity = {"schema_version": 1, "experiment_id": experiment_id, "config": copy.deepcopy(config),
                "input_rows_sha256": digest(rows), "generation_source_sha256": file_sha(__file__),
                "python": sys.version, "platform": platform.platform(), "hostname": socket.gethostname(),
                "parser_version": "final-think-boundary-first-code-fence-v1",
                "hidden_measurement": "model.embedding_norm: input final token, post-norm, before generated thinking, FP32"}
    manifest = output_dir / "manifest.json"
    if manifest.exists() and not resume:
        raise ValueError("Existing run requires explicit --resume")
    if resume and not manifest.exists():
        raise ValueError("Cannot resume without an existing manifest")
    if not manifest.exists() and any(output_dir.iterdir()):
        raise ValueError("New output directory is not empty")
    immutable_json(manifest, identity)
    completed = verify_completed(output_dir, rows)
    pending = [row for row in rows if row["prompt_id"] not in completed]
    if limit is not None:
        if type(limit) is not int or limit <= 0:
            raise ValueError("limit must be a positive integer")
        pending = pending[:limit]
    lock = output_dir / "run.lock"
    descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(canonical({"pid": os.getpid(), "host": socket.gethostname(), "started_at": utcnow()}))
        stream.flush()
        os.fsync(stream.fileno())
    started = time.perf_counter()
    status = {"experiment_id": experiment_id, "status": "running", "started_at": utcnow(),
              "total_prompts": len(rows), "completed_prompts": len(completed), "new_generations": 0}
    observe = lambda value: append_jsonl(output_dir / "events.jsonl", {"time": utcnow(), **value})
    try:
        atomic_json(output_dir / "status.json", status)
        if pending:
            adapter = adapter_factory(config, observe)
            immutable_json(output_dir / "adapter_identity.json", adapter.metadata())
            immutable_json(output_dir / "chat_template.json", {"template": adapter._template,
                                                               "sha256": adapter._template_sha256})
        for row in pending:
            prompt_id = row["prompt_id"]
            status["current_prompt_id"] = prompt_id
            atomic_json(output_dir / "status.json", status)
            observe({"stage": "prompt_started", "prompt_id": prompt_id})
            stem = prompt_stem(row)
            prompt_dir = output_dir / "prompts" / stem
            prompt_dir.mkdir(parents=True, exist_ok=True)
            prepared = adapter.prepare(row["messages"])
            immutable_json(prompt_dir / "prepared.json", {"input_row_sha256": digest(row), **prepared})
            if not prepared.get("reasoning_prefix_open"):
                raise RuntimeError("Thinking-enabled native prompt must end with an open <think> tag")
            torch = adapter._torch
            torch.cuda.reset_peak_memory_stats()
            trial_started = time.perf_counter()
            hidden_path = prompt_dir / "hidden.npy"
            hidden_meta_path = prompt_dir / "hidden.json"
            if hidden_meta_path.exists():
                hidden_meta = json.loads(hidden_meta_path.read_text(encoding="utf-8"))
                if hidden_meta["prepared_sha256"] != digest(prepared) or hidden_meta["sha256"] != file_sha(hidden_path):
                    raise ValueError("Persisted hidden-state identity differs")
                numpy = importlib.import_module("numpy")
                restored_vector = numpy.load(hidden_path, allow_pickle=False)
                if (str(restored_vector.dtype) != "float32" or restored_vector.ndim != 1
                        or list(restored_vector.shape) != hidden_meta["shape"]
                        or hidden_meta["dtype"] != "float32" or not numpy.isfinite(restored_vector).all()
                        or hidden_meta["module"] != "model.embedding_norm"
                        or hidden_meta["position"] != prepared["input_tokens"] - 1
                        or hidden_meta["timing"] != "input_end_before_generation"):
                    raise ValueError("Persisted hidden-state measurement metadata differs")
                del restored_vector
            else:
                if hidden_path.exists():
                    raise ValueError("Orphan hidden.npy without completion metadata; preserve and investigate")
                prefill_started = time.perf_counter()
                vector = capture_hidden(adapter, prepared)
                hidden_seconds = time.perf_counter() - prefill_started
                numpy = importlib.import_module("numpy")
                temp = prompt_dir / ("hidden.tmp-" + uuid.uuid4().hex)
                with temp.open("xb") as stream:
                    numpy.save(stream, vector, allow_pickle=False)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp, hidden_path)
                hidden_meta = {"prepared_sha256": digest(prepared), "sha256": file_sha(hidden_path),
                               "shape": list(vector.shape), "dtype": str(vector.dtype),
                               "hidden_capture_seconds": hidden_seconds, "module": "model.embedding_norm",
                               "position": prepared["input_tokens"] - 1, "timing": "input_end_before_generation"}
                immutable_json(hidden_meta_path, hidden_meta)
                del vector
            capture_path = prompt_dir / "tokens.json"
            if capture_path.exists():
                saved = json.loads(capture_path.read_text(encoding="utf-8"))
                if saved["prepared_sha256"] != digest(prepared) or saved["capture_sha256"] != digest(saved["capture"]):
                    raise ValueError("Saved token capture differs")
                capture = saved["capture"]
                regenerated = False
            else:
                capture = adapter.generate_tokens(prepared)
                immutable_json(capture_path, {"prepared_sha256": digest(prepared), "capture_sha256": digest(capture), "capture": capture})
                regenerated = True
                status["new_generations"] += 1
            decoded = adapter.decode_tokens(prepared, capture)
            extraction = extract_code(decoded["output_text"], reasoning_prefix_open=prepared["reasoning_prefix_open"])
            result = {key: value for key, value in row.items() if key != "messages"}
            result.update(input_row_sha256=digest(row), raw_text=decoded["raw_output"], output_text=decoded["output_text"],
                          **extraction, input_tokens=prepared["input_tokens"], output_tokens=decoded["generated_tokens"],
                          input_truncated=False, finish_reason=decoded["termination_reason"],
                          truncated_at_max_tokens=decoded["termination_reason"] == "max_new_tokens",
                          ended_with_eos=decoded["ended_with_eos"], generation_seconds=decoded["generation_seconds"],
                          tokens_per_second=(decoded["generated_tokens"] / decoded["generation_seconds"] if decoded["generation_seconds"] > 0 else None),
                          hidden_path=hidden_path.relative_to(output_dir).as_posix(), hidden_sha256=hidden_meta["sha256"],
                          hidden_shape=hidden_meta["shape"], hidden_dtype=hidden_meta["dtype"],
                          hidden_capture_seconds=hidden_meta["hidden_capture_seconds"],
                          peak_cuda_allocated_bytes=int(torch.cuda.max_memory_allocated()),
                          peak_cuda_reserved_bytes=int(torch.cuda.max_memory_reserved()),
                          trial_seconds=time.perf_counter() - trial_started,
                          recovered_saved_tokens=not regenerated, completed_at=utcnow())
            result["result_sha256"] = digest(result)
            append_jsonl(output_dir / "results.jsonl", result)
            completed[prompt_id] = result
            status["completed_prompts"] = len(completed)
            atomic_json(output_dir / "status.json", status)
            observe({"stage": "prompt_completed", "prompt_id": prompt_id,
                     "finish_reason": result["finish_reason"], "extraction_status": result["extraction_status"]})
        status.update(status="completed" if len(completed) == len(rows) else "partial",
                      completed_at=utcnow(), runtime_seconds=time.perf_counter() - started)
        status.pop("current_prompt_id", None)
        atomic_json(output_dir / "status.json", status)
        return status
    except BaseException as error:
        status.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                      completed_at=utcnow(), runtime_seconds=time.perf_counter() - started,
                      error_type=type(error).__name__, error=str(error))
        append_jsonl(output_dir / "errors.jsonl", {**status, "traceback": traceback.format_exc()})
        atomic_json(output_dir / "status.json", status)
        raise
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--research-log", type=Path, default=Path(__file__).resolve().parents[2] / "docs/research_log.md")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    validate_config(config)
    if file_sha(args.inputs) != config["inputs_sha256"]:
        raise ValueError("Input dataset SHA256 differs")
    rows = read_jsonl(args.inputs)
    validate_inputs(rows, config)
    source_map = verify_adapter_sources(config)
    if not args.run:
        print(canonical({"status": "offline_validated", "config_sha256": file_sha(args.config),
                         "inputs_sha256": file_sha(args.inputs), "accepted_source_files": len(source_map),
                         "tasks": config["expected_tasks"], "prompts": len(rows)}))
        return
    registration_gate(args.research_log, args.experiment_id, file_sha(args.config), file_sha(args.inputs))
    result = run(config, rows, args.output_dir, args.experiment_id, resume=args.resume, limit=args.limit)
    print(canonical(result))


if __name__ == "__main__":
    main()
