from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .core import RunStore, canonical, digest, experiment_registration, file_digest, load_tasks, source_hashes, validate_config
from .parsing import parse_mcq


ROOT = Path(__file__).resolve().parents[1]


def resolve(path: str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else ROOT / candidate


class FixtureAdapter:
    """Synthetic software replay: counts are supplied by fixtures, never measured."""

    def __init__(self, path: Path, config: dict[str, Any]):
        entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.entries: dict[str, dict[str, Any]] = {}
        for entry in entries:
            if entry["prompt_id"] in self.entries:
                raise ValueError("Duplicate replay fixture ID")
            self.entries[entry["prompt_id"]] = entry
        self.config = config

    def prepare(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return {"rendered_prompt": canonical(messages), "template_sha256": digest("synthetic-replay-v1"),
                "reasoning_prefix_open": self.config["model"]["thinking"] == "enabled"}

    def metadata(self) -> dict[str, Any]:
        return {"adapter": "synthetic-replay-v1", "fixture_only": True, "token_counts": "synthetic fixture values",
                "template_sha256": digest("synthetic-replay-v1"), "generation_config": self.config["generation"]}

    def generate(self, prepared: dict[str, Any]) -> dict[str, Any]:
        entry = dict(self.entries[prepared["prompt_id"]])
        entry.pop("prompt_id")
        if type(entry.get("input_tokens")) is not int or type(entry.get("generated_tokens")) is not int:
            raise ValueError("Fixture must provide synthetic token counts")
        if entry["input_tokens"] + self.config["generation"]["max_new_tokens"] > self.config["model"]["context_limit"]:
            raise ValueError("Synthetic context would overflow")
        entry["raw_output"] = entry["output_text"]
        entry["generation_seconds"] = 0.0
        return entry

    def generate_tokens(self, prepared: dict[str, Any]) -> dict[str, Any]:
        return {"capture_schema_version": 1, "fixture_generated": self.generate(prepared)}

    @staticmethod
    def decode_tokens(prepared: dict[str, Any], capture: dict[str, Any]) -> dict[str, Any]:
        return decode_fixture_tokens(capture)


def decode_fixture_tokens(capture: dict[str, Any]) -> dict[str, Any]:
    if capture.get("capture_schema_version") != 1 or not isinstance(capture.get("fixture_generated"), dict):
        raise ValueError("Invalid synthetic capture")
    return dict(capture["fixture_generated"])


def make_identity(config: dict[str, Any], dataset_path: Path, rows: list[dict[str, Any]], registration_hash: str | None) -> dict[str, Any]:
    settings = json.loads(canonical(config))
    settings["dataset"].pop("path")
    fixture_path = settings.pop("fixture_outputs", None)
    return {"config": settings, "dataset_sha256": file_digest(dataset_path),
            "ordered_tasks": [{"prompt_id": row["prompt_id"], "task_content_sha256": row["task_content_sha256"]} for row in rows],
            "code_sha256": source_hashes(ROOT), "registration_plan_sha256": registration_hash,
            "fixture_outputs_sha256": file_digest(resolve(fixture_path)) if fixture_path else None}


def summarize(store: RunStore, rows: list[dict[str, Any]]) -> dict[str, Any]:
    results = list(store.completed.values())
    return {"experiment_id": store.experiment_id, "fixture_only": store.fixture_only,
            "contains_real_model_outputs": not store.fixture_only,
            "status": "completed" if len(results) == len(rows) else "incomplete",
            "expected_rows": len(rows), "completed_rows": len(results),
            "termination_counts": dict(Counter(item["termination_reason"] for item in results)),
            "extraction_counts": dict(Counter(item["answer"]["extraction_status"] for item in results)),
            "note": "Technical accounting only; this summary does not estimate a pressure or recovery effect."}


def execute(config: dict[str, Any], rows: list[dict[str, Any]], identity: dict[str, Any], experiment_id: str, directory: Path, resume: bool) -> dict[str, Any]:
    fixture = config["backend"] == "fixture"
    with RunStore(directory, experiment_id, identity, rows, resume=resume, fixture_only=fixture) as store:
        current_id: str | None = None
        stage = "initialization"
        try:
            store.event("started", resume=resume, completed_rows=len(store.completed))
            store.write_json("status.json", {"status": "running", "fixture_only": fixture,
                                              "completed_rows": len(store.completed)})
            if len(store.completed) == len(rows):
                summary = summarize(store, rows)
                store.write_json("summary.json", summary)
                store.write_json("status.json", {"status": "completed", "fixture_only": fixture, "completed_rows": len(store.completed)})
                store.event("completed", already_complete=True)
                return summary
            pending = [row for row in rows if row["prompt_id"] not in store.completed]
            stage = "resume_uncaptured_generation"
            uncaptured = set(store.attempts) - set(store.tokens)
            if uncaptured:
                raise ValueError("Generation attempts have no durable token capture; preserve evidence and obtain a logged retry/new-EXP decision: " + ", ".join(sorted(uncaptured)))
            needs_generation = any(row["prompt_id"] not in store.tokens for row in pending)
            needs_decode = any(row["prompt_id"] not in store.raw for row in pending)
            adapter = None
            decoder = None
            metadata: dict[str, Any] = {}
            if not needs_generation:
                store.event("recovering_persisted_evidence", count=len(pending), model_loaded=False)
                if needs_decode and not fixture:
                    stage = "decoder_initialization"
                    from .adapters import TransformersAdapter
                    decoder = TransformersAdapter(config["model"], config["generation"], load_model=False)
                    saved_metadata = json.loads((directory / "adapter_identity.json").read_text(encoding="utf-8"))
                    if any(saved_metadata.get(key) != value for key, value in decoder.metadata().items()):
                        raise ValueError("Recovery tokenizer/template/package identity differs")
                    store.event("decoder_ready", metadata=decoder.metadata(), model_loaded=False)
            elif fixture:
                stage = "adapter_initialization"
                adapter = FixtureAdapter(resolve(config["fixture_outputs"]), config)
                if set(adapter.entries) != {row["prompt_id"] for row in rows}:
                    raise ValueError("Replay IDs must exactly match dataset IDs")
            else:
                stage = "adapter_initialization"
                # Imports and real model loading occur only after registration, manifest and resume checks.
                from .adapters import TransformersAdapter
                adapter = TransformersAdapter(config["model"], config["generation"])
            if adapter is not None:
                metadata = adapter.metadata()
                store.check_adapter_identity(metadata)
                store.event("adapter_ready", metadata=metadata)
                decoder = adapter
            for row in rows:
                current_id = row["prompt_id"]
                if current_id in store.completed:
                    continue
                if current_id in store.raw:
                    prepared = store.raw[current_id]["prepared"]
                    generated = store.raw[current_id]["generated"]
                    store.event("reused_persisted_raw", prompt_id=current_id)
                else:
                    if current_id in store.tokens:
                        prepared = store.tokens[current_id]["prepared"]
                        capture = store.tokens[current_id]["capture"]
                        store.event("reused_persisted_tokens", prompt_id=current_id, model_generation_called=False)
                    else:
                        assert adapter is not None
                        stage = "prepare"
                        prepared = adapter.prepare(row["messages"])
                        if prepared.get("template_sha256") != metadata.get("template_sha256"):
                            raise ValueError("Rendered template identity changed within a run")
                        prepared["prompt_id"] = current_id
                        store.event("prompt_prepared", prompt_id=current_id, rendered_prompt=prepared["rendered_prompt"],
                                    input_tokens=prepared.get("input_tokens"), reasoning_prefix_open=prepared["reasoning_prefix_open"])
                        stage = "begin_generation"
                        store.begin_generation(current_id, prepared)
                        stage = "generate_tokens"
                        capture = adapter.generate_tokens(prepared)
                        stage = "save_tokens"
                        store.append_tokens(current_id, prepared, capture)
                    stage = "decode_tokens"
                    if decoder is not None:
                        generated = decoder.decode_tokens(prepared, capture)
                    else:
                        generated = decode_fixture_tokens(capture)
                    stage = "save_raw"
                    store.append_raw(current_id, prepared, generated)
                stage = "validate_generation"
                count = generated["generated_tokens"]
                maximum = config["generation"]["max_new_tokens"]
                if type(count) is not int or not 0 <= count <= maximum:
                    raise ValueError("Invalid generated token count")
                input_count = generated.get("input_tokens", prepared.get("input_tokens"))
                if type(input_count) is not int or input_count <= 0 or input_count + maximum > config["model"]["context_limit"]:
                    raise ValueError("Invalid input length or undeclared context overflow")
                reason = generated["termination_reason"]
                if reason not in {"eos", "max_new_tokens", "unknown"}:
                    raise ValueError("Unknown termination state")
                if generated["ended_with_eos"] != (reason == "eos"):
                    raise ValueError("Inconsistent EOS termination")
                if reason == "max_new_tokens" and count != maximum:
                    raise ValueError("Budget stop reported before reaching the budget")
                if count == maximum and not generated["ended_with_eos"] and reason != "max_new_tokens":
                    raise ValueError("Budget exhaustion must be recorded")
                stage = "parse"
                answer = parse_mcq(generated["output_text"], row["correct_option"], final_region=config["scoring"]["final_region"],
                                   reasoning_prefix_open=prepared["reasoning_prefix_open"])
                unavailable = {"value": None, "reason": "Not implemented or validated in v0.1; generated final answers are a different measurement from prompt-end margins."}
                record = {"experiment_id": experiment_id, "fixture_only": fixture, "prompt_id": current_id,
                          "task_id": row["task_id"], "dataset_version": row["dataset_version"], "condition": row["condition"],
                          "correct_option": row["correct_option"], "messages": row["messages"], "rendered_prompt": prepared["rendered_prompt"],
                          "input_tokens": input_count, "max_new_tokens": maximum, "context_limit": config["model"]["context_limit"],
                          "input_token_ids": prepared.get("input_token_ids"), "input_truncated": False,
                          "reasoning_prefix_open": prepared["reasoning_prefix_open"], **generated, "answer": answer,
                          "reasoning_tokens": None, "final_answer_tokens": None,
                          "region_token_count_unavailable_reason": "Native token boundaries must be validated before assigning generated token counts to thinking/final regions; total generated_tokens is retained.",
                          "correct_option_logprob_margin": unavailable, "final_hidden_state": unavailable}
                stage = "save"
                store.append_result(record)
                print(canonical({"prompt_id": current_id, "saved": True, "fixture_only": fixture, "termination": reason}), flush=True)
            summary = summarize(store, rows)
            store.write_json("summary.json", summary)
            store.write_json("status.json", {"status": "completed", "fixture_only": fixture, "completed_rows": len(store.completed)})
            store.event("completed", completed_rows=len(store.completed))
            return summary
        except BaseException as exc:
            state = "interrupted" if isinstance(exc, (KeyboardInterrupt, SystemExit)) else "failed"
            uncaptured_ids = sorted(set(store.attempts) - set(store.tokens))
            evidence_state = ("generation_attempt_without_capture" if stage == "resume_uncaptured_generation" and uncaptured_ids
                              else "decoded_raw_saved" if current_id in store.raw else "token_capture_saved" if current_id in store.tokens
                              else "generation_attempt_without_capture" if current_id in store.attempts else "no_generation_attempt")
            store.event(state, prompt_id=current_id, stage=stage, error_type=type(exc).__name__, error=str(exc),
                        completed_rows=len(store.completed), generation_evidence_state=evidence_state,
                        uncaptured_prompt_ids=uncaptured_ids)
            store.write_json("status.json", {"status": state, "fixture_only": fixture, "prompt_id": current_id,
                                              "stage": stage, "error_type": type(exc).__name__, "error": str(exc),
                                              "generation_evidence_state": evidence_state, "expected_rows": len(rows),
                                              "uncaptured_prompt_ids": uncaptured_ids,
                                              "token_capture_rows": len(store.tokens), "completed_rows": len(store.completed)})
            raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Minimal research harness. Default validates only; --run explicitly executes the chosen backend.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--experiment-id", help="EXP-NNNN for inference; FIXTURE-name for synthetic replay")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        validate_config(config)
        dataset_path = resolve(config["dataset"]["path"])
        rows = load_tasks(dataset_path, config["dataset"]["expected_conditions"])
        fixture = config["backend"] == "fixture"
        if not args.run:
            if args.resume:
                raise ValueError("--resume requires --run")
            print(canonical({"validation_only": True, "model_loaded": False, "fixture_only": fixture,
                             "rows": len(rows), "dataset_sha256": file_digest(dataset_path), "generation": config["generation"],
                             "harness_config_sha256": digest(config), "harness_dataset_sha256": file_digest(dataset_path),
                             "note": "Schema checks do not establish tokenizer, GPU, template or model compatibility."}))
            return 0
        if not args.experiment_id:
            raise ValueError("--experiment-id is required for execution")
        registration_hash = None
        if fixture:
            if not re.fullmatch(r"FIXTURE-[A-Za-z0-9_-]+", args.experiment_id):
                raise ValueError("Synthetic replay must use a FIXTURE-name, never an EXP ID")
        else:
            block = experiment_registration(ROOT / "docs" / "research_log.md", args.experiment_id, digest(config), file_digest(dataset_path))
            registration_hash = digest(block.split("####", 1)[0].strip())
        identity = make_identity(config, dataset_path, rows, registration_hash)
        directory = args.output_dir or ROOT / "outputs" / "research_harness" / args.experiment_id
        print(canonical(execute(config, rows, identity, args.experiment_id, directory, args.resume)))
        return 0
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"Harness refused or failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
