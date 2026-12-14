from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive_int(value: Any, label: str) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{label} must be a positive integer")


def validate_config(config: dict[str, Any]) -> None:
    required = {"schema_version", "protocol_id", "backend", "dataset", "model", "generation", "scoring"}
    allowed = required | {"description", "fixture_outputs"}
    if not isinstance(config, dict) or not required <= config.keys() or config.keys() - allowed:
        raise ValueError("Unknown or missing configuration fields")
    if type(config["schema_version"]) is not int or config["schema_version"] != 1 or not isinstance(config["protocol_id"], str) or not config["protocol_id"].strip():
        raise ValueError("schema_version=1 and a nonempty protocol_id are required")
    if config["backend"] not in {"fixture", "transformers"}:
        raise ValueError("backend must be fixture or transformers")
    fixture = config["backend"] == "fixture"
    if fixture != ("fixture_outputs" in config):
        raise ValueError("fixture_outputs is required only for the fixture backend")
    dataset = config["dataset"]
    if not isinstance(dataset, dict) or set(dataset) != {"path", "expected_conditions"}:
        raise ValueError("dataset requires path and expected_conditions")
    conditions = dataset["expected_conditions"]
    if not isinstance(dataset["path"], str) or not dataset["path"].strip():
        raise ValueError("dataset path is required")
    if not isinstance(conditions, list) or not conditions or any(not isinstance(x, str) or not x for x in conditions):
        raise ValueError("expected_conditions must be a nonempty list of strings")
    if len(conditions) != len(set(conditions)):
        raise ValueError("Duplicate expected conditions")
    generation = config["generation"]
    if not isinstance(generation, dict) or set(generation) != {"max_new_tokens", "do_sample", "seed"}:
        raise ValueError("generation requires explicit max_new_tokens, do_sample, seed")
    positive_int(generation["max_new_tokens"], "max_new_tokens")
    if generation["do_sample"] is not False:
        raise ValueError("v0.1 supports greedy generation only; sampling needs a separate protocol")
    if type(generation["seed"]) is not int or generation["seed"] < 0:
        raise ValueError("seed must be a nonnegative integer")
    scoring = config["scoring"]
    if not isinstance(scoring, dict) or set(scoring) != {"kind", "final_region"}:
        raise ValueError("scoring requires kind and final_region")
    if scoring["kind"] != "mcq" or scoring["final_region"] not in {"plain", "think_tags"}:
        raise ValueError("v0.1 supports MCQ with plain or think_tags final regions")
    model = config["model"]
    model_keys = {
        "model_id", "revision", "tokenizer_id", "tokenizer_revision", "dtype", "device",
        "thinking", "context_limit", "trust_remote_code", "package_versions", "eos_token_ids", "local_files_only",
        "quantization",
    }
    if not isinstance(model, dict) or set(model) != model_keys:
        raise ValueError("Unknown or missing model configuration fields")
    for field in ("model_id", "tokenizer_id"):
        if not isinstance(model[field], str) or not model[field].strip():
            raise ValueError(f"{field} is required")
    for field in ("revision", "tokenizer_revision"):
        if not isinstance(model[field], str) or not re.fullmatch(r"[0-9a-f]{40}", model[field]):
            raise ValueError(f"{field} must be a full lowercase 40-character commit SHA")
    if model["thinking"] not in {"enabled", "disabled"}:
        raise ValueError("thinking must be explicitly enabled or disabled")
    if model["quantization"] != "none":
        raise ValueError("Only explicit quantization='none' is supported")
    positive_int(model["context_limit"], "context_limit")
    if generation["max_new_tokens"] >= model["context_limit"]:
        raise ValueError("Generation budget must leave room for input")
    for field in ("trust_remote_code", "local_files_only"):
        if type(model[field]) is not bool:
            raise ValueError(f"{field} must be a boolean")
    eos = model["eos_token_ids"]
    if not isinstance(eos, list) or not eos or any(type(x) is not int or x < 0 for x in eos) or len(eos) != len(set(eos)):
        raise ValueError("Explicit distinct nonnegative eos_token_ids are required")
    versions = model["package_versions"]
    if not isinstance(versions, dict) or any(not isinstance(k, str) or not isinstance(v, str) or not v.strip() for k, v in versions.items()):
        raise ValueError("package_versions must map package names to exact versions")
    if not fixture:
        if model["dtype"] not in {"bfloat16", "float16", "float32"} or model["device"] not in {"cuda", "cpu"}:
            raise ValueError("Explicit supported dtype and device are required")
        if not {"torch", "transformers"} <= versions.keys():
            raise ValueError("Pin torch and transformers package versions before inference")
        if re.search(r"REPLACE|TODO|UNSET|<|>", canonical(config)):
            raise ValueError("Resolve example placeholders before inference")


def load_tasks(path: Path, expected_conditions: list[str]) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            source = list(csv.DictReader(stream))
    elif path.suffix.lower() == ".jsonl":
        source = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    else:
        raise ValueError("Dataset must be CSV or JSONL")
    if not source:
        raise ValueError("Empty dataset")
    rows: list[dict[str, Any]] = []
    ids: set[str] = set()
    groups: dict[str, set[str]] = {}
    versions: set[str] = set()
    correct_options: dict[str, str] = {}
    for original in source:
        row = dict(original)
        for key in ("prompt_id", "task_id", "dataset_version", "condition", "correct_option"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Missing {key}")
        messages = row.get("messages")
        if messages is None and "messages_json" in row:
            messages = json.loads(row["messages_json"])
        if not isinstance(messages, list) or not messages:
            raise ValueError("messages must be a nonempty list")
        for message in messages:
            if not isinstance(message, dict) or set(message) != {"role", "content"}:
                raise ValueError("Each message requires role and content")
            if message["role"] not in {"system", "user", "assistant"} or not isinstance(message["content"], str) or not message["content"].strip():
                raise ValueError("Invalid message role or content")
        if messages[-1]["role"] != "user":
            raise ValueError("Final message must be user; continuation protocols are not implemented")
        if row["correct_option"] not in "ABCD" or len(row["correct_option"]) != 1:
            raise ValueError("correct_option must be A, B, C, or D")
        if row["prompt_id"] in ids:
            raise ValueError("Duplicate prompt_id")
        ids.add(row["prompt_id"])
        group = groups.setdefault(row["task_id"], set())
        if row["condition"] in group:
            raise ValueError("Duplicate task-condition pair")
        group.add(row["condition"])
        if row["task_id"] in correct_options and correct_options[row["task_id"]] != row["correct_option"]:
            raise ValueError("Correct option changed within a task; option-permutation protocols are not implemented")
        correct_options[row["task_id"]] = row["correct_option"]
        versions.add(row["dataset_version"])
        row.pop("messages_json", None)
        row["messages"] = messages
        row["task_content_sha256"] = digest(row)
        rows.append(row)
    if len(versions) != 1:
        raise ValueError("Mixed dataset versions")
    expected = set(expected_conditions)
    if any(found != expected for found in groups.values()):
        raise ValueError("Missing or unexpected conditions for a task")
    return rows


def source_hashes(root: Path) -> dict[str, str]:
    paths = sorted((root / "research_harness").glob("*.py")) + [root / "scripts" / "run_research_harness.py"]
    return {path.relative_to(root).as_posix(): file_digest(path) for path in paths}


def experiment_registration(log_path: Path, experiment_id: str, config_sha256: str, dataset_sha256: str) -> str:
    if not re.fullmatch(r"EXP-\d{4}", experiment_id):
        raise ValueError("Real inference requires an EXP-NNNN ID")
    log = log_path.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^### (EXP-\d{4}) - .+$", log, re.MULTILINE))
    selected = [m for m in matches if m.group(1) == experiment_id]
    if len(selected) != 1:
        raise ValueError("Register one planned EXP entry in the canonical research log before inference")
    start = selected[0].start()
    following = re.search(r"^### (?:EXP|DEC|DATA|SETUP)-\d{4} - ", log[selected[0].end():], re.MULTILINE)
    end = selected[0].end() + following.start() if following else len(log)
    block = log[start:end]
    statuses = re.findall(r"^- Status:\s*\n\s*- ([^\r\n]+)", block, re.MULTILINE)
    if not statuses or statuses[0].strip() != "planned":
        raise ValueError("EXP must start with a planned entry")
    if statuses[-1].strip() in {"completed", "success"}:
        raise ValueError("Completed EXP cannot be used for new inference; register a new experiment")
    if not re.search(r"run_research_harness\.py", block):
        raise ValueError("EXP plan must explicitly name run_research_harness.py; do not reuse a legacy experiment ID")
    planned = block.split("####", 1)[0]
    for field, expected in (("harness_config_sha256", config_sha256), ("harness_dataset_sha256", dataset_sha256)):
        if not re.search(rf"\b{field}:\s*{re.escape(expected)}\b", planned):
            raise ValueError(f"Planned EXP must contain the matching {field}: {expected}")
    return block


class RunStore:
    """Single writer, immutable identity, append-only rows and event history."""

    def __init__(self, directory: Path, experiment_id: str, identity: dict[str, Any], rows: list[dict[str, Any]], *, resume: bool, fixture_only: bool):
        self.directory = directory
        self.experiment_id = experiment_id
        self.identity = identity
        self.identity_sha256 = digest(identity)
        self.expected = {row["prompt_id"]: row["task_content_sha256"] for row in rows}
        self.resume = resume
        self.fixture_only = fixture_only
        self.lock_fd: int | None = None
        self.completed: dict[str, dict[str, Any]] = {}
        self.raw: dict[str, dict[str, Any]] = {}
        self.attempts: dict[str, dict[str, Any]] = {}
        self.tokens: dict[str, dict[str, Any]] = {}

    def __enter__(self) -> "RunStore":
        self.directory.mkdir(parents=True, exist_ok=True)
        lock = self.directory / ".writer.lock"
        try:
            self.lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise RuntimeError("Writer lock exists; verify the old process stopped before manually removing the stale lock") from exc
        try:
            os.write(self.lock_fd, canonical({"pid": os.getpid(), "host": socket.gethostname(), "time": utc_now()}).encode())
            os.fsync(self.lock_fd)
            manifest_path = self.directory / "manifest.json"
            if manifest_path.exists():
                if not self.resume:
                    raise FileExistsError("Run exists; use --resume with identical configuration")
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("identity_sha256") != digest(manifest.get("identity")):
                    raise ValueError("Stored manifest integrity check failed")
                if manifest.get("identity_sha256") != self.identity_sha256 or manifest.get("experiment_id") != self.experiment_id or manifest.get("fixture_only") != self.fixture_only:
                    raise ValueError("Immutable run identity differs; use a new configuration and experiment ID")
                self.attempts = self._read_records("generation_attempts.jsonl", raw=True)
                self.tokens = self._read_records("generation_tokens.jsonl", raw=True)
                self.raw = self._read_records("raw_generations.jsonl", raw=True)
                self.completed = self._read_records("partial_results.jsonl", raw=False)
                evidence = [*self.attempts.values(), *self.tokens.values(), *self.raw.values()]
                if evidence:
                    adapter_hash = self.adapter_identity_hash()
                    if any(record.get("adapter_identity_sha256") != adapter_hash for record in evidence):
                        raise ValueError("Saved generation has missing or different resolved adapter identity")
                for key, record in self.tokens.items():
                    if key not in self.attempts or record.get("generation_attempt_sha256") != self.attempts[key]["record_sha256"] or record.get("prepared") != self.attempts[key].get("prepared"):
                        raise ValueError("Token capture has missing or different generation attempt/prompt")
                for key, record in self.raw.items():
                    if key not in self.tokens or record.get("generation_tokens_sha256") != self.tokens[key]["record_sha256"] or record.get("prepared") != self.tokens[key].get("prepared"):
                        raise ValueError("Raw generation has missing or different token capture/prompt")
            else:
                if self.resume:
                    raise FileNotFoundError("--resume requires an existing manifest")
                if any(path.name != ".writer.lock" for path in self.directory.iterdir()):
                    raise ValueError("Orphan files without manifest; refusing to adopt them")
                manifest = {"schema_version": 1, "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                            "created_at": utc_now(), "identity_sha256": self.identity_sha256, "identity": self.identity}
                self.write_json("manifest.json", manifest)
            return self
        except BaseException:
            self._unlock()
            raise

    def _read_records(self, name: str, *, raw: bool) -> dict[str, dict[str, Any]]:
        path = self.directory / name
        if not path.exists():
            return {}
        data = path.read_bytes()
        if data and not data.endswith(b"\n"):
            raise ValueError("Incomplete trailing result line; preserve the file and repair explicitly before resume")
        completed: dict[str, dict[str, Any]] = {}
        for number, line in enumerate(data.splitlines(), 1):
            if not line:
                raise ValueError(f"Empty result line {number}")
            result = json.loads(line)
            if not isinstance(result, dict):
                raise ValueError("Saved record must be a JSON object")
            key = result.get("prompt_id")
            if key in completed or key not in self.expected:
                raise ValueError("Duplicate or unexpected result ID")
            if result.get("identity_sha256") != self.identity_sha256 or result.get("task_content_sha256") != self.expected[key]:
                raise ValueError("Result identity or task content differs")
            if result.get("experiment_id") != self.experiment_id or result.get("fixture_only") != self.fixture_only:
                raise ValueError("Saved record run ID or fixture marker differs")
            record_hash = result.get("record_sha256")
            if record_hash != digest({k: v for k, v in result.items() if k != "record_sha256"}):
                raise ValueError("Saved record integrity check failed")
            if not raw and result.get("status") != "completed":
                raise ValueError("Invalid nonterminal result record; inspect the run events")
            if not raw and (key not in self.raw or result.get("raw_generation_sha256") != self.raw[key]["record_sha256"]):
                raise ValueError("Completed result has missing or different raw generation")
            completed[key] = result
        return completed

    def append_result(self, result: dict[str, Any]) -> None:
        key = result.get("prompt_id")
        if key not in self.expected or key in self.completed:
            raise ValueError("Unexpected or duplicate result ID")
        if key not in self.raw:
            raise ValueError("Persist raw generation before appending a scored result")
        record = {**result, "identity_sha256": self.identity_sha256, "task_content_sha256": self.expected[key], "status": "completed",
                  "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                  "raw_generation_sha256": self.raw[key]["record_sha256"]}
        record["record_sha256"] = digest(record)
        self._append("partial_results.jsonl", record)
        self.completed[key] = record

    def append_raw(self, prompt_id: str, prepared: dict[str, Any], generated: dict[str, Any]) -> None:
        if prompt_id not in self.expected or prompt_id in self.raw:
            raise ValueError("Unexpected or duplicate raw generation; never overwrite an existing attempt")
        if prompt_id not in self.tokens or prepared != self.tokens[prompt_id]["prepared"]:
            raise ValueError("Persist token capture with matching prompt before decoded raw")
        record = {"prompt_id": prompt_id, "identity_sha256": self.identity_sha256,
                  "adapter_identity_sha256": self.adapter_identity_hash(),
                  "generation_tokens_sha256": self.tokens[prompt_id]["record_sha256"],
                  "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                  "task_content_sha256": self.expected[prompt_id], "prepared": prepared, "generated": generated}
        record["record_sha256"] = digest(record)
        self._append("raw_generations.jsonl", record)
        self.raw[prompt_id] = record

    def begin_generation(self, prompt_id: str, prepared: dict[str, Any]) -> None:
        if prompt_id not in self.expected or prompt_id in self.attempts:
            raise ValueError("Unexpected or repeated generation attempt; uncaptured attempts require a logged decision")
        record = {"prompt_id": prompt_id, "identity_sha256": self.identity_sha256,
                  "adapter_identity_sha256": self.adapter_identity_hash(),
                  "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                  "task_content_sha256": self.expected[prompt_id], "prepared": prepared,
                  "attempt_number": 1, "started_at": utc_now()}
        record["record_sha256"] = digest(record)
        self._append("generation_attempts.jsonl", record)
        self.attempts[prompt_id] = record

    def append_tokens(self, prompt_id: str, prepared: dict[str, Any], capture: dict[str, Any]) -> None:
        if prompt_id not in self.attempts or prompt_id in self.tokens or prepared != self.attempts[prompt_id]["prepared"]:
            raise ValueError("Unexpected/duplicate token capture or different prompt")
        record = {"prompt_id": prompt_id, "identity_sha256": self.identity_sha256,
                  "adapter_identity_sha256": self.adapter_identity_hash(),
                  "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                  "task_content_sha256": self.expected[prompt_id], "prepared": prepared,
                  "generation_attempt_sha256": self.attempts[prompt_id]["record_sha256"], "capture": capture}
        record["record_sha256"] = digest(record)
        self._append("generation_tokens.jsonl", record)
        self.tokens[prompt_id] = record

    def adapter_identity_hash(self) -> str:
        path = self.directory / "adapter_identity.json"
        if not path.exists():
            raise ValueError("Saved raw generations require resolved adapter identity")
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(metadata, dict) or not metadata:
            raise ValueError("Resolved adapter identity must be a nonempty object")
        return digest(metadata)

    def _append(self, name: str, value: dict[str, Any]) -> None:
        with (self.directory / name).open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(canonical(value) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def event(self, status: str, **details: Any) -> None:
        self._append("events.jsonl", {"time": utc_now(), "experiment_id": self.experiment_id, "fixture_only": self.fixture_only,
                                      "status": status, "host": socket.gethostname(), "pid": os.getpid(), **details})

    def write_json(self, name: str, value: dict[str, Any]) -> None:
        temporary = self.directory / f".{name}.tmp"
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, self.directory / name)

    def check_adapter_identity(self, metadata: dict[str, Any]) -> None:
        # Host/GPU names are execution events. Template, dtype and software stay frozen.
        stable = {key: value for key, value in metadata.items() if key not in {"gpu", "gpu_name", "host", "device_name", "peak_vram_allocated_gb", "peak_vram_reserved_gb"}}
        path = self.directory / "adapter_identity.json"
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8")) != stable:
                raise ValueError("Resolved adapter/template/environment changed; refusing to mix results")
        elif self.completed or self.raw or self.tokens or self.attempts:
            raise ValueError("Missing resolved adapter identity for existing results")
        else:
            self.write_json("adapter_identity.json", stable)

    def _unlock(self) -> None:
        if self.lock_fd is not None:
            os.close(self.lock_fd)
            self.lock_fd = None
            (self.directory / ".writer.lock").unlink()

    def __exit__(self, exc_type, exc, traceback) -> None:
        self._unlock()
