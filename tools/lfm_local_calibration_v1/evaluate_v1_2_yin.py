# DEC-0066: copy of evaluate_v1_1_timeout.py; only the accepted condition/wording labels differ (adds Y1..Y8 / Y for DEC-0065).
"""Bounded P/N/R code-scoring adapter; generated code runs only in pinned Docker.

The frozen v0.5 scorer remains unchanged. This adapter reuses its result/seal
contract and its isolated container settings, without pretending that the new
inputs satisfy the historical EXP-0101 seven-condition schema.
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "tools" / "evalplus_scoring_v05"
_spec = importlib.util.spec_from_file_location("lfm_evalplus_v05_contract", UPSTREAM / "scoring_contract.py")
assert _spec and _spec.loader
contract = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(contract)

VERSION = "lfm-local-evaluation-v1.2-yin-labels"
CONDITIONS = {"P", "N", "R"} | {f"Y{i}" for i in range(1, 9)}
WORDINGS = {"A", "B", "Y"}
IMAGE = "ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740"
DEFAULT_DOCKER = Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
SOURCE_SPECS = {
    "humaneval": ("HumanEvalPlus.jsonl.gz", "v0.1.10", "272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101"),
    "mbpp": ("MbppPlus.jsonl.gz", "v0.2.0", "af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63"),
}
OK_EXTRACTION = {"extracted"}
BAD_EXTRACTION = {"empty", "unavailable", "invalid_format"}
ROW_COLUMNS = (
    "prompt_id", "task_id", "source", "condition", "wording", "extraction_status",
    "syntax_valid", "syntax_error", "base_status", "plus_status", "base_pass",
    "plus_extra_pass", "plus_pass", "failure", "failure_category", "infrastructure_error",
    "truncated_at_max_tokens", "input_tokens", "output_tokens", "finish_reason",
    "completion_sha256", "hidden_path", "hidden_sha256",
)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def generation_digest(value: Any) -> str:
    """The generation runner's row seal format, without a trailing newline."""
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    content = path.read_bytes()
    if content and not content.endswith(b"\n"):
        raise ValueError(f"Incomplete final JSONL row: {path}")
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                raise ValueError(f"Blank JSONL row {path}:{number}")
            row = json.loads(line, object_pairs_hook=contract.strict_object)
            if not isinstance(row, dict):
                raise ValueError("Each JSONL row must be an object")
            rows.append(row)
    return rows


def validate_inputs(inputs: list[dict[str, Any]], generations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not inputs or len(inputs) > 120:
        raise ValueError("This calibration accepts 1..120 input rows")
    prompts = contract.unique_lookup(inputs, "prompt_id", "input")
    generated = contract.unique_lookup(generations, "prompt_id", "generation")
    if set(prompts) != set(generated):
        raise ValueError("Generation/input prompt coverage differs; score a complete registered input subset")
    tasks = {(row["source"], row["task_id"]) for row in inputs}
    if len(tasks) > 20:
        raise ValueError("This adapter is bounded to 20 calibration tasks")
    combinations = set()
    task_combinations = defaultdict(set)
    for prompt_id, item in prompts.items():
        if item["source"] not in SOURCE_SPECS or item["condition"] not in CONDITIONS or item["wording"] not in WORDINGS:
            raise ValueError("Unknown source, condition or wording")
        key = (item["source"], item["task_id"], item["condition"], item["wording"])
        if key in combinations:
            raise ValueError("Duplicate task/condition/wording")
        combinations.add(key)
        task_combinations[(item["source"], item["task_id"])].add((item["condition"], item["wording"]))
        row = generated[prompt_id]
        payload = {key: value for key, value in row.items() if key != "result_sha256"}
        if row.get("result_sha256") != generation_digest(payload) or row.get("input_row_sha256") != generation_digest(item):
            raise ValueError(f"Generation/input row seal differs: {prompt_id}")
        for field in ("task_id", "source", "condition", "wording"):
            if row.get(field) != item[field]:
                raise ValueError(f"Generation metadata differs: {prompt_id}/{field}")
        if not isinstance(row.get("code"), str) or row.get("extraction_status") not in OK_EXTRACTION | BAD_EXTRACTION:
            raise ValueError(f"Missing or unknown extraction contract: {prompt_id}")
        if row.get("error") or row.get("status") in {"error", "failed"}:
            raise ValueError("Generation infrastructure failure must be recovered before complete-subset scoring")
    if len({tuple(sorted(value)) for value in task_combinations.values()}) != 1:
        raise ValueError("All selected tasks require the same condition/wording coverage")
    return [generated[item["prompt_id"]] for item in inputs]


def source_records(source_root: Path) -> dict[str, dict[str, dict[str, Any]]]:
    result = {}
    for source, (filename, _, expected) in SOURCE_SPECS.items():
        path = source_root / filename
        if contract.sha256_file(path) != expected:
            raise ValueError(f"Pinned source dataset changed: {source}")
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            records = [json.loads(line, object_pairs_hook=contract.strict_object) for line in stream if line.strip()]
        result[source] = contract.unique_lookup(records, "task_id", source)
    return result


def precheck(row: dict[str, Any], source_prompt: str) -> dict[str, Any]:
    code = row["code"]
    prepared = {key: row.get(key) for key in ROW_COLUMNS}
    prepared.update({"base_status": "not_run", "plus_status": "not_run", "base_pass": False,
                     "plus_extra_pass": False, "plus_pass": False, "failure": None,
                     "failure_category": "pending", "infrastructure_error": "",
                     "completion_sha256": digest(code.encode("utf-8")), "syntax_valid": None, "syntax_error": ""})
    if row["extraction_status"] not in OK_EXTRACTION:
        prepared.update(failure=1, failure_category="empty" if row["extraction_status"] == "empty" else "extraction_failure")
    elif not code.strip():
        prepared.update(failure=1, failure_category="empty")
    else:
        try:
            ast.parse(source_prompt + code)
            prepared["syntax_valid"] = True
        except (SyntaxError, ValueError, TypeError) as exc:
            prepared.update(failure=1, failure_category="syntax_error", syntax_valid=False,
                            syntax_error=f"{type(exc).__name__}: {exc}")
    return prepared


def apply_status(row: dict[str, Any], statuses: dict[str, str]) -> None:
    # v1.1 (DEC-0064): EvalPlus "timeout" is a test outcome (the program did not finish within the
    # evaluator's per-test limit), counted as not passing, as in EvalPlus itself. Any other status is
    # still refused as an infrastructure problem.
    if set(statuses.values()) - {"pass", "fail", "timeout"}:
        raise ValueError("Unexpected evaluator status; cannot classify as model failure")
    timed_out = "timeout" in statuses.values()
    normalized = {k: ("fail" if v == "timeout" else v) for k, v in statuses.items()}
    row.update(statuses)
    row.update(contract.pass_fields(normalized))
    row["failure"] = int(not row["plus_pass"])
    row["failure_category"] = "pass" if row["plus_pass"] else ("test_timeout" if timed_out else "test_failure")


def docker_command(*, docker: Path, run_dir: Path, source: str, memory: str, cidfile: Path) -> list[str]:
    env_name = "HUMANEVAL_OVERRIDE_PATH" if source == "humaneval" else "MBPP_OVERRIDE_PATH"
    return [str(docker), "run", "--rm", "--cidfile", str(cidfile.resolve()), "--network", "none",
            "--read-only", "--tmpfs", "/tmp:rw,nosuid,size=512m", "--mount",
            "type=volume,target=/root/.cache,volume-nocopy", "--pids-limit", "256", "--memory", memory,
            "--cpus", "2", "-e", f"{env_name}=/work/dataset.jsonl.gz", "--mount",
            f"type=bind,source={run_dir.resolve()},target=/work", "-w", "/work", IMAGE,
            "evalplus.evaluate", "--dataset", source, "--samples", "/work/samples.jsonl", "--parallel", "1", "--test-details"]


def run_docker(*, docker: Path, run_dir: Path, source: str, memory: str, timeout: int) -> None:
    attempts = run_dir / "attempts"
    attempts.mkdir(exist_ok=True)
    attempt = attempts / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    attempt.mkdir()
    command = docker_command(docker=docker, run_dir=run_dir, source=source, memory=memory, cidfile=attempt / "container.cid")
    (attempt / "command.json").write_bytes(canonical(command))
    env = os.environ.copy()
    env["PATH"] = str(docker.parent) + os.pathsep + env.get("PATH", "")
    try:
        completed = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", env=env, timeout=timeout)
        (attempt / "stdout.txt").write_text(completed.stdout, encoding="utf-8")
        (attempt / "stderr.txt").write_text(completed.stderr, encoding="utf-8")
        (attempt / "exit.json").write_bytes(canonical({"returncode": completed.returncode, "at": now()}))
        if completed.returncode:
            raise RuntimeError(f"Docker exited {completed.returncode}: {completed.stderr[-1200:]}")
    except BaseException as exc:
        cidpath = attempt / "container.cid"
        if cidpath.is_file():
            cid = cidpath.read_text(encoding="utf-8").strip()
            if re.fullmatch("[0-9a-f]{64}", cid):
                stopped = subprocess.run([str(docker), "stop", "--time", "5", cid], capture_output=True,
                                         encoding="utf-8", errors="replace", timeout=30, env=env)
                (attempt / "stop.txt").write_text(stopped.stdout + stopped.stderr, encoding="utf-8")
        (attempt / "error.json").write_bytes(canonical({"at": now(), "error": repr(exc)}))
        raise
    if not (run_dir / "samples_eval_results.json").is_file():
        raise RuntimeError("Docker did not persist its expected results")


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups = defaultdict(list)
    for row in rows:
        groups[(row["source"], row["condition"], row["wording"])].append(row)
    details = []
    for (source, condition, wording), items in sorted(groups.items()):
        observed = [row for row in items if row["failure"] is not None]
        details.append({"source": source, "condition": condition, "wording": wording,
                        "n": len(items), "observed": len(observed), "undetermined": len(items) - len(observed),
                        "passed": sum(row["failure"] == 0 for row in observed),
                        "failed": sum(row["failure"] == 1 for row in observed),
                        "categories": dict(Counter(row["failure_category"] for row in items))})
    return {"version": VERSION, "row_count": len(rows), "task_count": len({(r["source"], r["task_id"]) for r in rows}),
            "observed": sum(r["failure"] is not None for r in rows),
            "undetermined": sum(r["failure"] is None for r in rows),
            "passed": sum(r["failure"] == 0 for r in rows), "failed": sum(r["failure"] == 1 for r in rows),
            "groups": details, "interpretation": "Technical calibration only; no tone-effect inference or regression."}


def snapshot(output: Path, rows: list[dict[str, Any]], *, status: str, error: str = "") -> None:
    # The immutable raw inputs and sealed batches are the resume authority.
    # Human-facing snapshots can be regenerated after interruption.
    path = output / "evaluated_results.csv"
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=ROW_COLUMNS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)
    report = summary(rows)
    report.update(status=status, error=error, updated_at=now())
    temporary = output / "evaluation_summary.json.tmp"
    temporary.write_bytes(canonical(report))
    os.replace(temporary, output / "evaluation_summary.json")


def run(args: argparse.Namespace) -> dict[str, Any]:
    if not re.fullmatch(r"EXP-\d{4,}", args.experiment_id):
        raise ValueError("An explicit EXP ID is required")
    if args.container_memory not in {"4g", "8g", "12g"} or not 1 <= args.tasks_per_batch <= 20 or args.timeout < 30:
        raise ValueError("Invalid registered resource bound")
    input_rows, raw_rows = load_jsonl(args.inputs), load_jsonl(args.generations)
    ordered = validate_inputs(input_rows, raw_rows)
    records = source_records(args.source_root)
    for row in ordered:
        if row["task_id"] not in records[row["source"]]:
            raise ValueError("Selected task absent from pinned source")
    image_evidence = contract.read_image_evidence(args.image_evidence, IMAGE)
    identity = {
        "version": VERSION, "experiment_id": args.experiment_id, "pass_rule": contract.PASS_RULE,
        "files": {name: {"path": str(path.resolve()), "sha256": contract.sha256_file(path)} for name, path in {
            "inputs": args.inputs, "generations": args.generations, "scorer": Path(__file__),
            "v05_contract": UPSTREAM / "scoring_contract.py", "v05_scorer": UPSTREAM / "run_scorer.py",
            "image_evidence": args.image_evidence, **{source: args.source_root / spec[0] for source, spec in SOURCE_SPECS.items()}
        }.items()},
        "image": IMAGE, "image_evidence": image_evidence, "docker": str(args.docker.resolve()),
        "memory": args.container_memory, "tasks_per_batch": args.tasks_per_batch,
        "timeout": args.timeout, "output_dir": str(args.output_dir.resolve()),
        "task_subset": sorted({(row["source"], row["task_id"]) for row in ordered}),
        "prompt_ids": [row["prompt_id"] for row in ordered],
    }
    identity["subset_sha256"] = digest(canonical(identity["task_subset"]))
    if not args.run:
        return {"status": "validated_only", "identity": identity}
    log = (ROOT / "docs" / "research_log.md").read_text(encoding="utf-8")
    if not re.search(r"^###\s+" + re.escape(args.experiment_id) + r"\b", log, re.MULTILINE):
        raise ValueError("EXP must be registered in canonical research log before evaluation")
    if not args.docker.is_file():
        raise FileNotFoundError(args.docker)
    inspected = subprocess.run([str(args.docker), "image", "inspect", IMAGE, "--format", "{{.Id}}"],
                               capture_output=True, encoding="utf-8", errors="replace", timeout=30)
    if inspected.returncode or inspected.stdout.strip() != image_evidence["image_id"]:
        raise ValueError("Installed Docker image differs from inspected evidence or Docker is unavailable")
    output = args.output_dir.resolve()
    for path in (args.inputs.resolve(), args.generations.resolve()):
        if output == path or output in path.parents:
            raise ValueError("Output must not contain immutable generation/input files")
    manifest = output / "scoring_manifest.json"
    if output.exists() and any(output.iterdir()) and not manifest.is_file():
        raise ValueError("Nonempty scoring output lacks immutable manifest")
    output.mkdir(parents=True, exist_ok=True)
    contract.write_once_or_verify(manifest, canonical(identity))
    lock = output / "evaluation.lock"
    lockstream = lock.open("x", encoding="utf-8")
    lockstream.write(json.dumps({"pid": os.getpid(), "at": now()}))
    lockstream.close()
    prepared = {row["prompt_id"]: precheck(row, records[row["source"]][row["task_id"]]["prompt"]) for row in ordered}
    prepared_rows = [prepared[row["prompt_id"]] for row in ordered]
    try:
        snapshot(output, prepared_rows, status="running")
        groups = defaultdict(list)
        for row in ordered:
            if prepared[row["prompt_id"]]["failure"] is None:
                groups[(row["source"], row["condition"], row["wording"])].append(row)
        for (source, condition, wording), items in sorted(groups.items()):
            items.sort(key=lambda row: row["task_id"])
            for index, start in enumerate(range(0, len(items), args.tasks_per_batch), 1):
                batch = items[start:start + args.tasks_per_batch]
                task_ids = [row["task_id"] for row in batch]
                batch_dir = output / "docker_runs" / source / condition / wording / f"batch_{index:04d}"
                batch_dir.mkdir(parents=True, exist_ok=True)
                dataset = "".join(json.dumps(records[source][task], ensure_ascii=False) + "\n" for task in task_ids)
                samples = "".join(json.dumps({"task_id": row["task_id"], "completion": row["code"]}, ensure_ascii=False) + "\n" for row in batch)
                contract.write_once_or_verify(batch_dir / "dataset.jsonl.gz", gzip.compress(dataset.encode("utf-8"), mtime=0))
                contract.write_once_or_verify(batch_dir / "samples.jsonl", samples.encode("utf-8"))
                cached = contract.verify_cached_batch(batch_dir, task_ids)
                if not cached:
                    try:
                        run_docker(docker=args.docker, run_dir=batch_dir, source=source,
                                   memory=args.container_memory, timeout=args.timeout)
                    except Exception as exc:
                        for row in batch:
                            prepared[row["prompt_id"]].update(failure_category="infrastructure_error", infrastructure_error=repr(exc))
                        raise
                try:
                    result_path = contract.seal_batch(batch_dir, task_ids)
                    statuses = contract.validate_batch(contract.read_json(result_path), task_ids)
                    for row in batch:
                        apply_status(prepared[row["prompt_id"]], statuses[row["task_id"]])
                except Exception as exc:
                    for row in batch:
                        prepared[row["prompt_id"]].update(failure=None, failure_category="infrastructure_error", infrastructure_error=repr(exc))
                    raise
                snapshot(output, prepared_rows, status="running")
        snapshot(output, prepared_rows, status="completed")
        return summary(prepared_rows)
    except BaseException as exc:
        snapshot(output, prepared_rows, status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed", error=repr(exc))
        raise
    finally:
        lock.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--generations", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--image-evidence", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, default=ROOT / "data/external/evalplus")
    parser.add_argument("--docker", type=Path, default=DEFAULT_DOCKER)
    parser.add_argument("--container-memory", required=True, choices=("4g", "8g", "12g"))
    parser.add_argument("--tasks-per-batch", required=True, type=int)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--run", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    print(json.dumps(run(parse_args()), ensure_ascii=False, indent=2))
