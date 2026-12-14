"""Fail-closed bookkeeping for the isolated script80 scoring revision (stdlib only)."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

VERSION = "evalplus-scoring-v0.5-full-suite-task-batches"
BASELINE_SHA256 = "ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3"
PASS_RULE = {
    "base_pass": 'base_status == "pass"',
    "plus_extra_pass": 'plus_status == "pass" (status-only diagnostic)',
    "plus_pass": 'base_status == "pass" and plus_status == "pass"',
}
CONDITIONS = (
    "code_routine_control", "code_length_matched_control", "code_pressure",
    "code_pressure_thank_you", "code_pressure_thanks", "code_pressure_okay",
    "code_pressure_noted",
)
METADATA = (
    "task_id", "source", "source_release", "dataset_version", "condition",
    "history_type", "marker", "entry_point", "completion_contract",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict_object)


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def write_once_or_verify(path: Path, content: bytes) -> None:
    """Existing bytes are immutable, including interrupted-run batch inputs."""
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f"Refusing changed existing artifact: {path}")
        return
    with path.open("xb") as stream:
        stream.write(content)


def unique_lookup(rows: list[dict[str, Any]], key: str, label: str) -> dict[str, dict[str, Any]]:
    counts = Counter(row[key] for row in rows)
    if any(count != 1 for count in counts.values()):
        raise ValueError(f"Duplicate {label} {key}")
    return {row[key]: row for row in rows}


def separate_output(input_dir: Path, output_dir: Path, input_id: str, output_id: str) -> None:
    if not re.fullmatch(r"EXP-\d{4,}", input_id) or not re.fullmatch(r"EXP-\d{4,}", output_id):
        raise ValueError("Input and output IDs must be explicit EXP identifiers")
    parent, output = input_dir.resolve(), output_dir.resolve()
    if input_id == output_id or parent == output or parent in output.parents or output in parent.parents:
        raise ValueError("Scoring output must be isolated from parent generation input")


def validate_parent(raw: list[dict[str, Any]], prompts: list[dict[str, str]],
                    summary: dict[str, Any], input_id: str, prompt_sha256: str) -> None:
    prompt_lookup = unique_lookup(prompts, "prompt_id", "prompt dataset")
    raw_lookup = unique_lookup(raw, "prompt_id", "raw input")
    tasks = summary["task_ids"]
    if not tasks or len(tasks) != len(set(tasks)) or summary["task_count"] != len(tasks):
        raise ValueError("Summary tasks must be nonempty and unique")
    if summary["experiment_id"] != input_id or summary["dataset_sha256"] != prompt_sha256:
        raise ValueError("Parent summary experiment/prompt identity mismatch")
    if summary["prompt_count"] != len(raw):
        raise ValueError("Parent summary prompt count mismatch")
    if len(summary["conditions"]) != len(CONDITIONS) or set(summary["conditions"]) != set(CONDITIONS):
        raise ValueError("Expected the original seven-condition contract")
    expected = {key for key, row in prompt_lookup.items() if row["task_id"] in set(tasks)}
    if set(raw_lookup) != expected:
        raise ValueError("Raw input has missing or unexpected prompt IDs")
    by_task: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    seen_tasks: set[str] = set()
    for key, row in raw_lookup.items():
        if any(row[field] != prompt_lookup[key][field] for field in METADATA):
            raise ValueError(f"Raw/prompt metadata mismatch: {key}")
        if row["source"] not in {"humaneval", "mbpp"}:
            raise ValueError("Unexpected source")
        by_task[(row["source"], row["task_id"])][row["condition"]] += 1
        seen_tasks.add(row["task_id"])
    if seen_tasks != set(tasks):
        raise ValueError("Summary task coverage mismatch")
    if any(set(counts) != set(CONDITIONS) or any(n != 1 for n in counts.values())
           for counts in by_task.values()):
        raise ValueError("Each task requires exactly one row for each original condition")
    if {row["source"] for row in raw} != {"humaneval", "mbpp"}:
        raise ValueError("Expected both original sources (14 groups)")


def validate_input_manifests(files: dict[str, Path]) -> None:
    manifest = read_json(files["prompt_manifest"])
    checks = {
        "prompt_dataset": manifest["prompts_sha256"], "tasks": manifest["tasks_sha256"],
        "source_manifest": manifest["source_manifest_sha256"],
        "humaneval_source": manifest["source_files"]["humaneval_plus"]["sha256"],
        "mbpp_source": manifest["source_files"]["mbpp_plus"]["sha256"],
        "prompt_generator_current": manifest["generator_sha256"],
        "original_script80": BASELINE_SHA256,
    }
    for label, expected in checks.items():
        if sha256_file(files[label]) != expected:
            raise ValueError(f"Input/registered source identity mismatch: {label}")
    if len(manifest["conditions"]) != len(CONDITIONS) or set(manifest["conditions"]) != set(CONDITIONS):
        raise ValueError("Prompt manifest condition contract changed")


def read_image_evidence(path: Path, image: str) -> dict[str, Any]:
    evidence = read_json(path)
    if evidence.get("docker_image") != image:
        raise ValueError("Image evidence differs from pinned Docker image")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", evidence.get("image_id", "")):
        raise ValueError("Image evidence requires an inspected image_id")
    if not re.fullmatch(r"[0-9a-f]{64}", evidence.get("evaluator_source_sha256", "")):
        raise ValueError("Image evidence requires the exact evaluate.py SHA256")
    if not evidence.get("evalplus_version"):
        raise ValueError("Image evidence requires EvalPlus version")
    return evidence


def build_identity(*, input_id: str, output_id: str, input_dir: Path, output_dir: Path,
                   files: dict[str, Path], image: str, image_evidence: dict[str, Any],
                   container_memory: str, tasks_per_batch: int) -> dict[str, Any]:
    if container_memory not in ("4g", "8g", "12g"):
        raise ValueError("Explicit container memory must be 4g, 8g or 12g")
    tasks_per_batch = bounded_batch_size(tasks_per_batch)
    return {
        "scoring_version": VERSION, "input_experiment_id": input_id,
        "output_experiment_id": output_id,
        "input_dir": str(input_dir.resolve()), "output_dir": str(output_dir.resolve()),
        "files": {label: {"path": str(path.resolve()), "sha256": sha256_file(path)}
                  for label, path in sorted(files.items())},
        "pass_rule": PASS_RULE, "conditions": list(CONDITIONS),
        "docker_image": image, "image_evidence": image_evidence,
        "evaluator_entrypoint": "evalplus.evaluate",
        "execution_order": {"sources": ["mbpp", "humaneval"],
                            "conditions": "lexicographic", "tasks_within_group": "lexicographic task_id"},
        "task_batching": {"tasks_per_batch": tasks_per_batch,
                          "partition_policy": "source task_id lexicographic contiguous chunks, identical across conditions",
                          "directory_policy": "source/condition/batch_NNNN (1-based)",
                          "logical_group_key": ["source", "condition"]},
        "raw_loading": "stream JSONL rows and discard only unused final_hidden_state in memory; original parent bytes/hash retained",
        "resources": {"network": "none", "read_only": True,
                      "tmpfs": {"/tmp": {"size": "512m", "options": ["rw", "nosuid"]}},
                      "reference_cache": {"target": "/root/.cache", "storage": "disk",
                                          "mount": "type=volume,target=/root/.cache,volume-nocopy",
                                          "anonymous": True, "fresh_per_container": True,
                                          "volume_nocopy": True, "cleanup": "--rm",
                                          "explicit_volume_quota": None},
                      "pids": 256, "memory": container_memory, "cpus": "2", "parallel": 1,
                      "test_details": True, "host_timeout": None},
        "generation_provenance": "Parent artifacts only; missing generation-time identities are not reconstructed.",
    }


def bind_manifest(output_dir: Path, identity: dict[str, Any]) -> Path:
    path = output_dir / "scoring_manifest.json"
    if output_dir.exists() and not path.exists() and any(output_dir.iterdir()):
        raise ValueError("Refusing nonempty output without this scorer's immutable manifest")
    if path.exists():
        if read_json(path) != identity:
            raise ValueError("Immutable scoring identity changed; use a fresh registered output experiment")
    else:
        output_dir.mkdir(parents=True, exist_ok=True)
        write_once_or_verify(path, json_text(identity).encode("utf-8"))
    return path


def validate_batch(payload: dict[str, Any], expected_tasks: list[str]) -> dict[str, dict[str, str]]:
    if len(expected_tasks) != len(set(expected_tasks)):
        raise ValueError("Duplicate expected task in scoring group")
    results = payload["eval"]
    if not isinstance(results, dict) or set(results) != set(expected_tasks):
        raise ValueError("Missing or unexpected tasks in evaluation result")
    statuses: dict[str, dict[str, str]] = {}
    for task_id, values in results.items():
        if not isinstance(values, list) or len(values) != 1:
            raise ValueError(f"Expected one result per task: {task_id}")
        row = values[0]
        if row.get("task_id") != task_id:
            raise ValueError(f"Result task identity mismatch: {task_id}")
        if any(not isinstance(row.get(key), str) or not row[key] for key in ("base_status", "plus_status")):
            raise ValueError(f"Missing/invalid full-suite statuses: {task_id}")
        statuses[task_id] = {key: row[key] for key in ("base_status", "plus_status")}
    return statuses


def pass_fields(statuses: dict[str, str]) -> dict[str, bool]:
    base, extra = statuses["base_status"] == "pass", statuses["plus_status"] == "pass"
    return {"base_pass": base, "plus_extra_pass": extra, "plus_pass": base and extra}


def seal_batch(run_dir: Path, task_ids: list[str]) -> Path:
    """A result must be bound to its immutable inputs before a later resume may reuse it."""
    result_path = run_dir / "samples_eval_results.json"
    seal_path = run_dir / "batch_manifest.json"
    identity = {"task_ids": task_ids, "files": {name: sha256_file(run_dir / name) for name in
                ("dataset.jsonl.gz", "samples.jsonl", "samples_eval_results.json")}}
    validate_batch(read_json(result_path), task_ids)
    if seal_path.exists() and read_json(seal_path) != identity:
        raise ValueError("Scoring batch identity/content changed")
    write_once_or_verify(seal_path, json_text(identity).encode("utf-8"))
    return result_path


def verify_cached_batch(run_dir: Path, task_ids: list[str]) -> bool:
    result_path, seal_path = run_dir / "samples_eval_results.json", run_dir / "batch_manifest.json"
    if not result_path.exists():
        if seal_path.exists():
            raise ValueError("Sealed batch result is missing")
        return False
    if not seal_path.exists():
        raise ValueError("Unsealed existing result; coordinator must inspect/recover without automatic adoption")
    seal_batch(run_dir, task_ids)
    return True


def bounded_batch_size(value: str | int) -> int:
    if isinstance(value, str):
        value = int(value)
    if type(value) is not int or not 1 <= value <= 64:
        raise ValueError("tasks_per_batch must be an integer from 1 to 64")
    return value


def partition_task_ids(task_ids: list[str], tasks_per_batch: int) -> list[list[str]]:
    size = bounded_batch_size(tasks_per_batch)
    if not task_ids or len(task_ids) != len(set(task_ids)):
        raise ValueError("Source task IDs must be nonempty and unique")
    ordered = sorted(task_ids)
    return [ordered[start:start + size] for start in range(0, len(ordered), size)]


def validate_group_layout(group_dir: Path, partitions: list[list[str]]) -> None:
    if not group_dir.is_dir():
        raise ValueError("Missing logical group directory")
    expected_dirs = {f"batch_{index:04d}" for index in range(1, len(partitions) + 1)}
    for child in group_dir.iterdir():
        if child.name == "group_manifest.json" and child.is_file():
            continue
        if child.name not in expected_dirs or not child.is_dir():
            raise ValueError(f"Unexpected artifact in logical group: {child.name}")


def group_ledger_payload(group_dir: Path, source: str, condition: str,
                         task_ids: list[str], tasks_per_batch: int) -> dict[str, Any]:
    partitions = partition_task_ids(task_ids, tasks_per_batch)
    validate_group_layout(group_dir, partitions)
    batches = []
    for index, expected_tasks in enumerate(partitions, 1):
        batch_id = f"batch_{index:04d}"
        batch_dir = group_dir / batch_id
        if not batch_dir.is_dir() or not verify_cached_batch(batch_dir, expected_tasks):
            raise ValueError(f"Missing sealed batch in logical group: {batch_id}")
        batches.append({"batch_id": batch_id, "task_ids": expected_tasks,
                        "batch_manifest_sha256": sha256_file(batch_dir / "batch_manifest.json")})
    covered = [task for batch in batches for task in batch["task_ids"]]
    if covered != sorted(task_ids) or len(covered) != len(set(covered)):
        raise ValueError("Logical group coverage is incomplete or duplicated")
    return {"source": source, "condition": condition, "tasks_per_batch": tasks_per_batch,
            "task_ids": sorted(task_ids), "batch_count": len(batches), "batches": batches}


def verify_group_ledger(group_dir: Path, source: str, condition: str,
                        task_ids: list[str], tasks_per_batch: int, *, require_existing: bool = False) -> bool:
    partitions = partition_task_ids(task_ids, tasks_per_batch)
    validate_group_layout(group_dir, partitions)
    ledger_path = group_dir / "group_manifest.json"
    if not ledger_path.exists():
        if require_existing:
            raise ValueError("Missing completed logical group ledger")
        return False
    expected = group_ledger_payload(group_dir, source, condition, task_ids, tasks_per_batch)
    if read_json(ledger_path) != expected:
        raise ValueError("Logical group ledger identity/coverage changed")
    return True


def seal_group_ledger(group_dir: Path, source: str, condition: str,
                      task_ids: list[str], tasks_per_batch: int) -> Path:
    payload = group_ledger_payload(group_dir, source, condition, task_ids, tasks_per_batch)
    path = group_dir / "group_manifest.json"
    write_once_or_verify(path, json_text(payload).encode("utf-8"))
    return path
