from __future__ import annotations

import argparse
import ast
import csv
import gzip
import hashlib
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from scoring_contract import (
    BASELINE_SHA256, PASS_RULE, VERSION, bind_manifest, bounded_batch_size, build_identity,
    json_text, partition_task_ids, pass_fields, read_image_evidence, read_json, seal_batch,
    seal_group_ledger, separate_output,
    sha256_file, strict_object, unique_lookup, validate_batch, validate_input_manifests, validate_parent,
    verify_cached_batch, verify_group_ledger, write_once_or_verify,
)

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_ROOT = ROOT / "outputs" / "evalplus_code_probe"
SOURCE_ROOT = ROOT / "data" / "external" / "evalplus"
PROMPT_DATASET = ROOT / "data" / "evalplus_code_generation" / "prompt_dataset_v0.1.csv"
DOCKER_IMAGE = "ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740"
DEFAULT_DOCKER = Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
FENCE_PATTERN = re.compile(r"```[ \t]*(?:python|py)?[ \t]*\r?\n(.*?)```", re.IGNORECASE | re.DOTALL)

EVALUATED_COLUMNS = (
    "prompt_id",
    "task_id",
    "source",
    "condition",
    "input_tokens",
    "generated_tokens",
    "truncated_at_max_tokens",
    "ended_with_eos",
    "generation_seconds",
    "extraction_mode",
    "syntax_valid",
    "syntax_error",
    "base_status",
    "plus_status",
    "base_pass",
    "plus_extra_pass",
    "plus_pass",
    "raw_output_sha256",
    "completion_sha256",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare and Docker-evaluate EvalPlus code outputs.")
    parser.add_argument("--input-experiment-id", required=True)
    parser.add_argument("--output-experiment-id", required=True)
    parser.add_argument("--input-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--docker", type=Path, default=DEFAULT_DOCKER)
    parser.add_argument("--container-memory", choices=("4g", "8g", "12g"), required=True,
                        help="Explicit registered outer container memory; no automatic escalation")
    parser.add_argument("--tasks-per-batch", type=bounded_batch_size, required=True,
                        help="Fixed source task batches from 1 to 64; identical across conditions")
    parser.add_argument("--image-evidence", type=Path, required=True,
                        help="Coordinator's inspected pinned-image identity JSON")
    return parser.parse_args()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line, object_pairs_hook=strict_object)
                row.pop("final_hidden_state", None)
                rows.append(row)
    return rows


def read_gzip_jsonl(path: Path) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line, object_pairs_hook=strict_object) for line in stream if line.strip()]


def read_prompt_dataset() -> list[dict[str, str]]:
    with PROMPT_DATASET.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def trim_outer_blank_lines(text: str) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + ("\n" if lines else "")


def extract_completion(output_text: str) -> tuple[str, str]:
    match = FENCE_PATTERN.search(output_text)
    if match:
        return trim_outer_blank_lines(match.group(1)), "first_fenced_block"
    completion = trim_outer_blank_lines(output_text)
    return completion, "verbatim" if completion else "empty"


def syntax_result(source_prompt: str, completion: str) -> tuple[bool, str]:
    try:
        ast.parse(source_prompt + completion)
    except SyntaxError as error:
        detail = f"{error.__class__.__name__}: {error.msg} at line {error.lineno}"
        return False, detail
    return True, ""


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    write_once_or_verify(path, text.encode("utf-8"))


def write_gzip_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    write_once_or_verify(path, gzip.compress(text.encode("utf-8"), mtime=0))


def docker_command(
    *,
    docker: Path,
    run_dir: Path,
    source: str,
    container_memory: str,
) -> list[str]:
    environment_name = "HUMANEVAL_OVERRIDE_PATH" if source == "humaneval" else "MBPP_OVERRIDE_PATH"
    return [
        str(docker),
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,nosuid,size=512m",
        "--mount",
        "type=volume,target=/root/.cache,volume-nocopy",
        "--pids-limit",
        "256",
        "--memory",
        container_memory,
        "--cpus",
        "2",
        "-e",
        f"{environment_name}=/work/dataset.jsonl.gz",
        "--mount",
        f"type=bind,source={run_dir.resolve()},target=/work",
        "-w",
        "/work",
        DOCKER_IMAGE,
        "evalplus.evaluate",
        "--dataset",
        source,
        "--samples",
        "/work/samples.jsonl",
        "--parallel",
        "1",
        "--test-details",
    ]


def run_docker(*, docker: Path, run_dir: Path, source: str, container_memory: str) -> Path:
    result_path = run_dir / "samples_eval_results.json"
    if result_path.exists():
        raise ValueError("Refusing existing result without verified cache path")
    command = docker_command(docker=docker, run_dir=run_dir, source=source, container_memory=container_memory)
    env = os.environ.copy()
    docker_bin = str(docker.parent)
    env["PATH"] = docker_bin + os.pathsep + env.get("PATH", "")
    completed = subprocess.run(command, capture_output=True, text=True, env=env, check=False)
    (run_dir / "docker_stdout.txt").write_text(completed.stdout, encoding="utf-8")
    (run_dir / "docker_stderr.txt").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"Docker evaluation failed for {run_dir.name} with {completed.returncode}: "
            f"{completed.stderr[-1000:]}"
        )
    if not result_path.exists():
        raise FileNotFoundError(result_path)
    return result_path


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> None:
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    if args.input_experiment_id != "EXP-0101":
        raise ValueError("This bounded scoring revision expects parent EXP-0101")
    input_dir = args.input_root / args.input_experiment_id
    output_dir = args.output_root / args.output_experiment_id
    separate_output(input_dir, output_dir, args.input_experiment_id, args.output_experiment_id)
    raw_path = input_dir / "partial_results.jsonl"
    summary_path = input_dir / "summary.json"
    if not raw_path.exists() or not summary_path.exists():
        raise FileNotFoundError("Inference partial_results.jsonl and summary.json are required")
    if not args.docker.exists():
        raise FileNotFoundError(args.docker)

    image_evidence = read_image_evidence(args.image_evidence, DOCKER_IMAGE)
    if sha256_file(Path(__file__).with_name("script80_baseline.py")) != BASELINE_SHA256:
        raise ValueError("Preserved script80 baseline hash changed")
    files = {
        "parent_raw": raw_path, "parent_summary": summary_path,
        "prompt_dataset": PROMPT_DATASET,
        "tasks": ROOT / "data/evalplus_code_generation/tasks_v0.1.jsonl",
        "prompt_manifest": ROOT / "data/evalplus_code_generation/dataset_manifest_v0.1.json",
        "source_manifest": SOURCE_ROOT / "dataset_manifest_v0.1.json",
        "humaneval_source": SOURCE_ROOT / "HumanEvalPlus.jsonl.gz",
        "mbpp_source": SOURCE_ROOT / "MbppPlus.jsonl.gz",
        "original_script80": ROOT / "scripts/80_evaluate_evalplus_code_pressure_probe.py",
        "prompt_generator_current": ROOT / "scripts/77_generate_evalplus_code_pressure_v01.py",
        "generation_runner_current": ROOT / "scripts/79_run_evalplus_code_pressure_probe.py",
        "preserved_baseline": Path(__file__).with_name("script80_baseline.py"),
        "scorer": Path(__file__), "contract": Path(__file__).with_name("scoring_contract.py"),
        "docker_cli": args.docker, "image_evidence": args.image_evidence,
    }
    validate_input_manifests(files)
    identity = build_identity(
        input_id=args.input_experiment_id, output_id=args.output_experiment_id,
        input_dir=input_dir, output_dir=output_dir, files=files,
        image=DOCKER_IMAGE, image_evidence=image_evidence,
        container_memory=args.container_memory,
        tasks_per_batch=args.tasks_per_batch,
    )
    # Bind identity before touching any cached group input/output.
    manifest_path = bind_manifest(output_dir, identity)
    for name in ("evaluated_results.csv", "condition_summary.csv", "evaluation_summary.json"):
        if (output_dir / name).exists():
            raise ValueError(f"Aggregate already exists; inspect without overwriting: {name}")

    raw_rows = read_jsonl(raw_path)
    inference_summary = read_json(summary_path)
    validate_parent(raw_rows, read_prompt_dataset(), inference_summary,
                    args.input_experiment_id, sha256_file(PROMPT_DATASET))

    source_records = {
        "humaneval": unique_lookup(read_gzip_jsonl(SOURCE_ROOT / "HumanEvalPlus.jsonl.gz"), "task_id", "HumanEval source"),
        "mbpp": unique_lookup(read_gzip_jsonl(SOURCE_ROOT / "MbppPlus.jsonl.gz"), "task_id", "MBPP source"),
    }
    prepared: dict[str, dict[str, Any]] = {}
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for raw in raw_rows:
        source = raw["source"]
        source_record = source_records[source][raw["task_id"]]
        completion, extraction_mode = extract_completion(raw["output_text"])
        syntax_valid, syntax_error = syntax_result(source_record["prompt"], completion)
        item = {
            **raw,
            "completion": completion,
            "extraction_mode": extraction_mode,
            "syntax_valid": syntax_valid,
            "syntax_error": syntax_error,
            "raw_output_sha256": sha256_text(raw["output_text"]),
            "completion_sha256": sha256_text(completion),
        }
        prepared[raw["prompt_id"]] = item
        grouped[(source, raw["condition"])].append(item)

    run_root = output_dir / "docker_runs"
    evaluation_lookup: dict[str, dict[str, str]] = {}
    source_partitions = {
        source: partition_task_ids(sorted({row["task_id"] for row in raw_rows if row["source"] == source}), args.tasks_per_batch)
        for source in source_records
    }
    batch_count = 0
    for (source, condition), items in sorted(
        grouped.items(), key=lambda pair: (0 if pair[0][0] == "mbpp" else 1, pair[0][1])
    ):
        group_dir = run_root / source / condition
        group_dir.mkdir(parents=True, exist_ok=True)
        ordered = sorted(items, key=lambda item: item["task_id"])
        task_ids = [item["task_id"] for item in ordered]
        partitions = source_partitions[source]
        if task_ids != [task for part in partitions for task in part]:
            raise ValueError("Task partition differs across logical conditions")
        verify_group_ledger(group_dir, source, condition, task_ids, args.tasks_per_batch)
        item_by_task = {item["task_id"]: item for item in ordered}
        for index, batch_task_ids in enumerate(partitions, 1):
            run_dir = group_dir / f"batch_{index:04d}"
            run_dir.mkdir(parents=True, exist_ok=True)
            cached = verify_cached_batch(run_dir, batch_task_ids)
            selected_records = [source_records[source][task] for task in batch_task_ids]
            sample_rows = [{"task_id": task, "completion": item_by_task[task]["completion"]} for task in batch_task_ids]
            write_gzip_jsonl(run_dir / "dataset.jsonl.gz", selected_records)
            write_jsonl(run_dir / "samples.jsonl", sample_rows)
            if not cached:
                run_docker(docker=args.docker, run_dir=run_dir, source=source, container_memory=args.container_memory)
            result_path = seal_batch(run_dir, batch_task_ids)
            statuses_by_task = validate_batch(read_json(result_path), batch_task_ids)
            for task_id, statuses in statuses_by_task.items():
                prompt_id = item_by_task[task_id]["prompt_id"]
                if prompt_id in evaluation_lookup:
                    raise ValueError(f"Duplicate result prompt: {prompt_id}")
                evaluation_lookup[prompt_id] = statuses
        seal_group_ledger(group_dir, source, condition, task_ids, args.tasks_per_batch)
        batch_count += len(partitions)

    if set(evaluation_lookup) != set(prepared):
        raise AssertionError("Evaluation results are incomplete")
    for source, condition in grouped:
        verify_group_ledger(
            run_root / source / condition, source, condition,
            [task for part in source_partitions[source] for task in part], args.tasks_per_batch,
            require_existing=True,
        )
    evaluated_rows: list[dict[str, Any]] = []
    for prompt_id in sorted(prepared):
        item = prepared[prompt_id]
        statuses = evaluation_lookup[prompt_id]
        evaluated_rows.append(
            {
                "prompt_id": prompt_id,
                "task_id": item["task_id"],
                "source": item["source"],
                "condition": item["condition"],
                "input_tokens": item["input_tokens"],
                "generated_tokens": item["generated_tokens"],
                "truncated_at_max_tokens": item["truncated_at_max_tokens"],
                "ended_with_eos": item["ended_with_eos"],
                "generation_seconds": item["generation_seconds"],
                "extraction_mode": item["extraction_mode"],
                "syntax_valid": item["syntax_valid"],
                "syntax_error": item["syntax_error"],
                "base_status": statuses["base_status"],
                "plus_status": statuses["plus_status"],
                **pass_fields(statuses),
                "raw_output_sha256": item["raw_output_sha256"],
                "completion_sha256": item["completion_sha256"],
            }
        )
    write_csv(output_dir / "evaluated_results.csv", evaluated_rows, EVALUATED_COLUMNS)

    summary_rows: list[dict[str, Any]] = []
    for (source, condition), rows in sorted(
        ((key, list(values)) for key, values in _group_rows(evaluated_rows).items()),
        key=lambda pair: pair[0],
    ):
        summary_rows.append(
            {
                "source": source,
                "condition": condition,
                "n": len(rows),
                "base_pass_rate": mean(row["base_pass"] for row in rows),
                "plus_extra_pass_rate": mean(row["plus_extra_pass"] for row in rows),
                "plus_pass_rate": mean(row["plus_pass"] for row in rows),
                "syntax_valid_rate": mean(row["syntax_valid"] for row in rows),
                "truncation_rate": mean(row["truncated_at_max_tokens"] for row in rows),
                "mean_generated_tokens": mean(int(row["generated_tokens"]) for row in rows),
            }
        )
    condition_columns = (
        "source",
        "condition",
        "n",
        "base_pass_rate",
        "plus_extra_pass_rate",
        "plus_pass_rate",
        "syntax_valid_rate",
        "truncation_rate",
        "mean_generated_tokens",
    )
    write_csv(output_dir / "condition_summary.csv", summary_rows, condition_columns)
    evaluation_summary = {
        "experiment_id": args.output_experiment_id,
        "input_experiment_id": args.input_experiment_id,
        "scoring_version": VERSION,
        "pass_rule": PASS_RULE,
        "scoring_manifest_sha256": sha256_file(manifest_path),
        "logical_group_count": len(grouped),
        "batch_count": batch_count,
        "tasks_per_batch": args.tasks_per_batch,
        "partition_policy": identity["task_batching"]["partition_policy"],
        "row_count": len(evaluated_rows),
        "task_count": len({row["task_id"] for row in evaluated_rows}),
        "source_counts": dict(sorted(Counter(row["source"] for row in evaluated_rows).items())),
        "condition_counts": dict(sorted(Counter(row["condition"] for row in evaluated_rows).items())),
        "syntax_valid_count": sum(bool(row["syntax_valid"]) for row in evaluated_rows),
        "truncated_count": sum(bool(row["truncated_at_max_tokens"]) for row in evaluated_rows),
        "base_pass_count": sum(bool(row["base_pass"]) for row in evaluated_rows),
        "plus_extra_pass_count": sum(bool(row["plus_extra_pass"]) for row in evaluated_rows),
        "plus_pass_count": sum(bool(row["plus_pass"]) for row in evaluated_rows),
        "fenced_output_count": sum(row["extraction_mode"] == "first_fenced_block" for row in evaluated_rows),
        "docker_image": DOCKER_IMAGE,
        "extraction_rule": "First Python/generic fenced block if present; otherwise verbatim response with only outer blank lines removed.",
        "raw_outputs_in_public_csv": False,
    }
    write_once_or_verify(output_dir / "evaluation_summary.json", json_text(evaluation_summary).encode("utf-8"))
    print(json.dumps(evaluation_summary, ensure_ascii=False, indent=2))


def _group_rows(rows: list[dict[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["source"], row["condition"])].append(row)
    return grouped


if __name__ == "__main__":
    main()
