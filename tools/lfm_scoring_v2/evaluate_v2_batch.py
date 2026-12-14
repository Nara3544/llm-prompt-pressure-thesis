"""Batch scoring adapter v2 (SETUP-0077, measure C1).

Reuses the frozen v1.1 adapter module unchanged (precheck, apply_status, docker_command, run_docker, summary,
generation_digest, source_records, the pinned image and the v0.5 seal contract). Differences from v1.1/v1.2:
  - no 20-task cap and no "same condition/wording coverage" rule: any complete set of registered rows is accepted
    (condition labels P/N/R and Y1..Y8, wording A/B/Y, as in v1.1 + v1.2);
  - several Docker batches may run at once (--jobs, default 1 = sequential like v1.1); container resources stay at
    the v1.1 values unless --container-cpus / --evalplus-parallel are given explicitly (recorded in the manifest);
  - snapshot writes retry os.replace briefly (OneDrive / antivirus locks on Windows).
Batching is the same as v1.1: rows grouped by (source, condition, wording), sorted by task_id, chunked by
--tasks-per-batch. Pass rule unchanged: base AND plus; EvalPlus "timeout" = fail (test_timeout).
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import re
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
V11_PATH = ROOT / "tools" / "lfm_local_calibration_v1" / "evaluate_v1_1_timeout.py"
V11_SHA256 = "dd0fb454442fa02a0e0166cbc4312eb3418d747039a31dd8dc1ed7225b0da085"
_spec = importlib.util.spec_from_file_location("lfm_eval_v1_1", V11_PATH)
assert _spec and _spec.loader
v11 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v11)
contract = v11.contract
V11_DOCKER_COMMAND = v11.docker_command

VERSION = "lfm-local-evaluation-v2.0-batch"
CONDITIONS = {"P", "N", "R"} | {f"Y{i}" for i in range(1, 9)}
WORDINGS = {"A", "B", "Y"}


def replace_with_retry(src: Path, dst: Path, attempts: int = 20, wait: float = 0.5) -> None:
    for i in range(attempts):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            time.sleep(wait)


def snapshot(output: Path, rows: list[dict[str, Any]], *, status: str, error: str = "") -> None:
    path = output / "evaluated_results.csv"
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=v11.ROW_COLUMNS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    replace_with_retry(temporary, path)
    report = v11.summary(rows)
    report.update(version=VERSION, status=status, error=error, updated_at=v11.now())
    temporary = output / "evaluation_summary.json.tmp"
    temporary.write_bytes(v11.canonical(report))
    replace_with_retry(temporary, output / "evaluation_summary.json")


def validate_inputs(inputs: list[dict[str, Any]], generations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not inputs:
        raise ValueError("No input rows")
    prompts = contract.unique_lookup(inputs, "prompt_id", "input")
    generated = contract.unique_lookup(generations, "prompt_id", "generation")
    if set(prompts) != set(generated):
        raise ValueError("Generation/input prompt coverage differs; score a complete registered input set")
    combinations = set()
    for prompt_id, item in prompts.items():
        if item["source"] not in v11.SOURCE_SPECS or item["condition"] not in CONDITIONS or item["wording"] not in WORDINGS:
            raise ValueError("Unknown source, condition or wording")
        key = (item["source"], item["task_id"], item["condition"], item["wording"])
        if key in combinations:
            raise ValueError("Duplicate task/condition/wording")
        combinations.add(key)
        row = generated[prompt_id]
        payload = {k: v for k, v in row.items() if k != "result_sha256"}
        if row.get("result_sha256") != v11.generation_digest(payload) or row.get("input_row_sha256") != v11.generation_digest(item):
            raise ValueError(f"Generation/input row seal differs: {prompt_id}")
        for field in ("task_id", "source", "condition", "wording"):
            if row.get(field) != item[field]:
                raise ValueError(f"Generation metadata differs: {prompt_id}/{field}")
        if not isinstance(row.get("code"), str) or row.get("extraction_status") not in v11.OK_EXTRACTION | v11.BAD_EXTRACTION:
            raise ValueError(f"Missing or unknown extraction contract: {prompt_id}")
        if row.get("error") or row.get("status") in {"error", "failed"}:
            raise ValueError("Generation infrastructure failure must be recovered before scoring")
    return [generated[item["prompt_id"]] for item in inputs]


def docker_command(*, docker, run_dir, source, memory, cidfile, cpus, parallel):
    command = V11_DOCKER_COMMAND(docker=docker, run_dir=run_dir, source=source, memory=memory, cidfile=cidfile)
    command[command.index("--cpus") + 1] = str(cpus)
    command[command.index("--parallel") + 1] = str(parallel)
    return command


def run(args: argparse.Namespace) -> dict[str, Any]:
    if contract.sha256_file(V11_PATH) != V11_SHA256:
        raise ValueError("Frozen v1.1 adapter changed")
    if not re.fullmatch(r"EXP-\d{4,}", args.experiment_id):
        raise ValueError("An explicit EXP ID is required")
    if not 1 <= args.tasks_per_batch <= 20 or args.timeout < 30 or not 1 <= args.jobs <= 8:
        raise ValueError("Invalid registered resource bound")
    input_rows, raw_rows = v11.load_jsonl(args.inputs), v11.load_jsonl(args.generations)
    ordered = validate_inputs(input_rows, raw_rows)
    records = v11.source_records(args.source_root)
    for row in ordered:
        if row["task_id"] not in records[row["source"]]:
            raise ValueError("Selected task absent from pinned source")
    image_evidence = contract.read_image_evidence(args.image_evidence, v11.IMAGE)
    identity = {
        "version": VERSION, "experiment_id": args.experiment_id, "pass_rule": contract.PASS_RULE,
        "files": {name: {"path": str(path.resolve()), "sha256": contract.sha256_file(path)} for name, path in {
            "inputs": args.inputs, "generations": args.generations, "scorer": Path(__file__), "v1_1_adapter": V11_PATH,
            "v05_contract": v11.UPSTREAM / "scoring_contract.py", "v05_scorer": v11.UPSTREAM / "run_scorer.py",
            "image_evidence": args.image_evidence, **{s: args.source_root / spec[0] for s, spec in v11.SOURCE_SPECS.items()}
        }.items()},
        "image": v11.IMAGE, "image_evidence": image_evidence, "docker": str(args.docker.resolve()),
        "memory": args.container_memory, "tasks_per_batch": args.tasks_per_batch, "timeout": args.timeout,
        "jobs": args.jobs, "container_cpus": args.container_cpus, "evalplus_parallel": args.evalplus_parallel,
        "output_dir": str(args.output_dir.resolve()),
        "task_subset": sorted({(row["source"], row["task_id"]) for row in ordered}),
        "prompt_ids": [row["prompt_id"] for row in ordered],
    }
    identity["subset_sha256"] = v11.digest(v11.canonical(identity["task_subset"]))
    if not args.run:
        return {"status": "validated_only", "rows": len(ordered), "tasks": len(identity["task_subset"])}
    log = (ROOT / "docs" / "research_log.md").read_text(encoding="utf-8")
    if not re.search(r"^###\s+" + re.escape(args.experiment_id) + r"\b", log, re.MULTILINE):
        raise ValueError("EXP must be registered in canonical research log before evaluation")
    inspected = subprocess.run([str(args.docker), "image", "inspect", v11.IMAGE, "--format", "{{.Id}}"],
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
    contract.write_once_or_verify(manifest, v11.canonical(identity))
    lock = output / "evaluation.lock"
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps({"pid": os.getpid(), "at": v11.now()}))
    prepared = {row["prompt_id"]: v11.precheck(row, records[row["source"]][row["task_id"]]["prompt"]) for row in ordered}
    prepared_rows = [prepared[row["prompt_id"]] for row in ordered]
    v11.docker_command = lambda **kw: docker_command(**kw, cpus=args.container_cpus, parallel=args.evalplus_parallel)
    try:
        snapshot(output, prepared_rows, status="running")
        groups = defaultdict(list)
        for row in ordered:
            if prepared[row["prompt_id"]]["failure"] is None:
                groups[(row["source"], row["condition"], row["wording"])].append(row)
        batches = []
        for (source, condition, wording), items in sorted(groups.items()):
            items.sort(key=lambda row: row["task_id"])
            for index, start in enumerate(range(0, len(items), args.tasks_per_batch), 1):
                batch = items[start:start + args.tasks_per_batch]
                batch_dir = output / "docker_runs" / source / condition / wording / f"batch_{index:04d}"
                batches.append((source, batch, batch_dir))

        def score(job):
            source, batch, batch_dir = job
            task_ids = [row["task_id"] for row in batch]
            batch_dir.mkdir(parents=True, exist_ok=True)
            dataset = "".join(json.dumps(records[source][t], ensure_ascii=False) + "\n" for t in task_ids)
            samples = "".join(json.dumps({"task_id": r["task_id"], "completion": r["code"]}, ensure_ascii=False) + "\n" for r in batch)
            contract.write_once_or_verify(batch_dir / "dataset.jsonl.gz", v11.gzip.compress(dataset.encode("utf-8"), mtime=0))
            contract.write_once_or_verify(batch_dir / "samples.jsonl", samples.encode("utf-8"))
            if not contract.verify_cached_batch(batch_dir, task_ids):
                v11.run_docker(docker=args.docker, run_dir=batch_dir, source=source,
                               memory=args.container_memory, timeout=args.timeout)
            result_path = contract.seal_batch(batch_dir, task_ids)
            return batch, contract.validate_batch(contract.read_json(result_path), task_ids)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for batch, statuses in pool.map(score, batches):
                for row in batch:
                    v11.apply_status(prepared[row["prompt_id"]], statuses[row["task_id"]])
                snapshot(output, prepared_rows, status="running")
        snapshot(output, prepared_rows, status="completed")
        report = v11.summary(prepared_rows)
        report["version"] = VERSION
        return report
    except BaseException as exc:
        snapshot(output, prepared_rows, status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed", error=repr(exc))
        raise
    finally:
        lock.unlink()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--generations", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--experiment-id", required=True)
    p.add_argument("--image-evidence", type=Path, required=True)
    p.add_argument("--source-root", type=Path, default=ROOT / "data/external/evalplus")
    p.add_argument("--docker", type=Path, default=v11.DEFAULT_DOCKER)
    p.add_argument("--container-memory", required=True, choices=("4g", "8g", "12g"))
    p.add_argument("--tasks-per-batch", required=True, type=int)
    p.add_argument("--timeout", type=int, default=1800)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--container-cpus", type=int, default=2, choices=(1, 2, 4, 8))
    p.add_argument("--evalplus-parallel", type=int, default=1, choices=(1, 2, 4, 6, 8))
    p.add_argument("--run", action="store_true")
    return p.parse_args()


if __name__ == "__main__":
    print(json.dumps(run(parse_args()), ensure_ascii=False, indent=2))
