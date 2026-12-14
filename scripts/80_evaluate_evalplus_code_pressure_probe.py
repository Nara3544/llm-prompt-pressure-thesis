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


ROOT = Path(__file__).resolve().parents[1]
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
    "plus_pass",
    "raw_output_sha256",
    "completion_sha256",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare and Docker-evaluate EvalPlus code outputs.")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--docker", type=Path, default=DEFAULT_DOCKER)
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def read_gzip_jsonl(path: Path) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def read_prompt_dataset() -> dict[str, dict[str, str]]:
    with PROMPT_DATASET.open(encoding="utf-8-sig", newline="") as stream:
        return {row["prompt_id"]: row for row in csv.DictReader(stream)}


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
    path.write_text(text, encoding="utf-8")


def write_gzip_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))


def run_docker(
    *,
    docker: Path,
    run_dir: Path,
    source: str,
    force: bool,
) -> Path:
    result_path = run_dir / "samples_eval_results.json"
    if result_path.exists() and not force:
        return result_path
    environment_name = "HUMANEVAL_OVERRIDE_PATH" if source == "humaneval" else "MBPP_OVERRIDE_PATH"
    command = [
        str(docker),
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,nosuid,size=512m",
        "--tmpfs",
        "/root/.cache:rw,nosuid,size=512m",
        "--pids-limit",
        "256",
        "--memory",
        "2g",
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
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    output_dir = args.output_root / args.experiment_id
    raw_path = output_dir / "partial_results.jsonl"
    summary_path = output_dir / "summary.json"
    if not raw_path.exists() or not summary_path.exists():
        raise FileNotFoundError("Inference partial_results.jsonl and summary.json are required")
    if not args.docker.exists():
        raise FileNotFoundError(args.docker)

    raw_rows = read_jsonl(raw_path)
    inference_summary = json.loads(summary_path.read_text(encoding="utf-8"))
    prompt_lookup = read_prompt_dataset()
    expected_prompt_ids = {
        prompt_id
        for prompt_id, row in prompt_lookup.items()
        if row["task_id"] in set(inference_summary["task_ids"])
    }
    if {row["prompt_id"] for row in raw_rows} != expected_prompt_ids:
        raise AssertionError("Raw inference rows do not match the selected seven-condition task set")

    source_records = {
        "humaneval": {
            row["task_id"]: row
            for row in read_gzip_jsonl(SOURCE_ROOT / "HumanEvalPlus.jsonl.gz")
        },
        "mbpp": {
            row["task_id"]: row
            for row in read_gzip_jsonl(SOURCE_ROOT / "MbppPlus.jsonl.gz")
        },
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
    for (source, condition), items in sorted(grouped.items()):
        run_dir = run_root / source / condition
        run_dir.mkdir(parents=True, exist_ok=True)
        ordered = sorted(items, key=lambda item: item["task_id"])
        selected_records = [source_records[source][item["task_id"]] for item in ordered]
        sample_rows = [
            {"task_id": item["task_id"], "completion": item["completion"]}
            for item in ordered
        ]
        write_gzip_jsonl(run_dir / "dataset.jsonl.gz", selected_records)
        write_jsonl(run_dir / "samples.jsonl", sample_rows)
        result_path = run_docker(
            docker=args.docker,
            run_dir=run_dir,
            source=source,
            force=args.force,
        )
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        for task_id, results in payload["eval"].items():
            if len(results) != 1:
                raise AssertionError(f"Expected one completion for {source} {condition} {task_id}")
            prompt_id = next(
                item["prompt_id"] for item in ordered if item["task_id"] == task_id
            )
            evaluation_lookup[prompt_id] = {
                "base_status": results[0]["base_status"],
                "plus_status": results[0]["plus_status"],
            }

    if set(evaluation_lookup) != set(prepared):
        raise AssertionError("Evaluation results are incomplete")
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
                "base_pass": statuses["base_status"] == "pass",
                "plus_pass": statuses["plus_status"] == "pass",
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
        "plus_pass_rate",
        "syntax_valid_rate",
        "truncation_rate",
        "mean_generated_tokens",
    )
    write_csv(output_dir / "condition_summary.csv", summary_rows, condition_columns)
    evaluation_summary = {
        "experiment_id": args.experiment_id,
        "row_count": len(evaluated_rows),
        "task_count": len({row["task_id"] for row in evaluated_rows}),
        "source_counts": dict(sorted(Counter(row["source"] for row in evaluated_rows).items())),
        "condition_counts": dict(sorted(Counter(row["condition"] for row in evaluated_rows).items())),
        "syntax_valid_count": sum(bool(row["syntax_valid"]) for row in evaluated_rows),
        "truncated_count": sum(bool(row["truncated_at_max_tokens"]) for row in evaluated_rows),
        "base_pass_count": sum(bool(row["base_pass"]) for row in evaluated_rows),
        "plus_pass_count": sum(bool(row["plus_pass"]) for row in evaluated_rows),
        "fenced_output_count": sum(row["extraction_mode"] == "first_fenced_block" for row in evaluated_rows),
        "docker_image": DOCKER_IMAGE,
        "extraction_rule": "First Python/generic fenced block if present; otherwise verbatim response with only outer blank lines removed.",
        "raw_outputs_in_public_csv": False,
    }
    (output_dir / "evaluation_summary.json").write_text(
        json.dumps(evaluation_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evaluation_summary, ensure_ascii=False, indent=2))


def _group_rows(rows: list[dict[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["source"], row["condition"])].append(row)
    return grouped


if __name__ == "__main__":
    main()
