"""Offline feasibility check of saved first attempts. Never calls a generation model."""
import csv
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "outputs/repair_turn_pilot/EXP-0116"
PARENT = ROOT / "outputs/evalplus_code_probe"
CONDITION = "code_routine_control"
SALT = "repair-turn-feasibility-v1/"
MANIFEST_SHA = "845468f1f75131769dc78fe30e204ec94ee21d823c0f0b9f094c18f36db9ff63"
SCORES_SHA = "8f1bb1b3203cb9d3e125e2c0f4c78506806ce8bfe6325a110a3c90e5ab29ce56"
MODEL_DIR = Path.home() / "AI/models/Qwen3.5-2B"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Fingerprint mismatch: {path}")


def indexed(rows):
    result = {}
    for row in rows:
        if row["condition"] != CONDITION:
            continue
        task = row["task_id"]
        if task in result:
            raise ValueError(f"Duplicate source task: {task}")
        result[task] = row
    return result


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return indexed(csv.DictReader(stream))


def flag(value):
    if value not in ("True", "False"):
        raise ValueError(f"Invalid Boolean field: {value!r}")
    return value == "True"


def collect():
    manifest_path = PARENT / "EXP-0111/scoring_manifest.json"
    scores_path = PARENT / "EXP-0111/evaluated_results.csv"
    verify(manifest_path, MANIFEST_SHA)
    verify(scores_path, SCORES_SHA)
    recorded = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]
    paths = {"prompt_dataset": ROOT / "data/evalplus_code_generation/prompt_dataset_v0.1.csv",
             "parent_raw": PARENT / "EXP-0101/partial_results.jsonl",
             "scorer": ROOT / "tools/evalplus_scoring_v05/run_scorer.py",
             "contract": ROOT / "tools/evalplus_scoring_v05/scoring_contract.py"}
    for name, path in paths.items():
        verify(path, recorded[name]["sha256"])
    sys.path.insert(0, str(paths["scorer"].parent))
    from run_scorer import extract_completion
    prompts, scores = read_csv(paths["prompt_dataset"]), read_csv(scores_path)
    with paths["parent_raw"].open(encoding="utf-8") as f:
        raw = indexed(json.loads(line) for line in f if line.strip())
    if len(raw) != 542 or set(raw) != set(scores) or set(raw) != set(prompts):
        raise ValueError("Incomplete original task coverage")
    counts = {"humaneval": Counter(), "mbpp": Counter()}
    eligible = {source: [] for source in counts}
    for task, score in scores.items():
        original, prompt = raw[task], prompts[task]
        source = score["source"]
        if any(len({r[k] for r in (original, prompt, score)}) != 1 for k in ("source", "task_id", "prompt_id")):
            raise ValueError(f"Identity mismatch: {task}")
        text = original["output_text"]
        completion, mode = extract_completion(text)
        if (sha(text.encode()) != score["raw_output_sha256"] or
                sha(completion.encode()) != score["completion_sha256"] or mode != score["extraction_mode"]):
            raise ValueError(f"Scored completion mismatch: {task}")
        base, plus = score["base_status"], score["plus_status"]
        if (flag(score["plus_pass"]) != (base == plus == "pass") or
                flag(score["ended_with_eos"]) != original["ended_with_eos"] or
                flag(score["truncated_at_max_tokens"]) != original["truncated_at_max_tokens"]):
            raise ValueError(f"Stop or pass flags differ: {task}")
        if base == plus == "pass":
            group = "first_pass"
        elif not {base, plus} <= {"pass", "fail"}:
            group = "unresolved_or_timeout"
        elif not original["ended_with_eos"] or original["truncated_at_max_tokens"]:
            group = "incomplete_output"
        elif not flag(score["syntax_valid"]) or not completion.strip():
            group = "invalid_or_empty"
        else:
            group = "eligible_failure"
            messages = json.loads(prompt["messages_json"])
            if ([m["role"] for m in messages] != ["user", "assistant", "user"] or
                    messages[-1]["content"] != prompt["target_user_prompt"] or
                    sha(messages[-1]["content"].encode()) != prompt["target_prompt_sha256"]):
                raise ValueError(f"Invalid source messages: {task}")
            eligible[source].append(dict(task_id=task, source=source, initial_messages=messages,
                                         raw=text, completion=completion, prompt_id=score["prompt_id"],
                                         raw_output_sha256=score["raw_output_sha256"],
                                         completion_sha256=score["completion_sha256"]))
        counts[source][group] += 1
    if [sum(counts[s].values()) for s in ("humaneval", "mbpp")] != [164, 378]:
        raise ValueError("Incomplete source coverage")
    return counts, eligible, extract_completion


def main():
    from tools.repair_turn_pilot_proposal.render_inputs import render_pairs
    if OUT.exists():
        raise FileExistsError(OUT)
    counts, eligible, extract = collect()
    pilot, roster = [], []
    for source, cases in eligible.items():
        ordered = sorted(cases, key=lambda r: sha((SALT + r["task_id"]).encode()))
        if len(ordered) < 6:
            raise ValueError(f"Insufficient eligible cases: {source}")
        pilot.extend(ordered[:6])
        for i, row in enumerate(ordered):
            roster.append({k: row[k] for k in ("task_id","source","prompt_id","raw_output_sha256","completion_sha256")} |
                          {"use": "pilot_candidate" if i < 6 else "reserve"})
    packets, render = render_pairs(pilot, MODEL_DIR, extract_completion=extract)
    if len(packets) != 2 * len(pilot):
        raise ValueError("Unexpected number of prepared inputs")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT.parent) as scratch:
        stage = Path(scratch) / "publish"
        stage.mkdir()
        for name, value in [("cohort.json", roster), ("paired_inputs.jsonl", packets)]:
            with (stage / name).open("x", encoding="utf-8", newline="\n") as stream:
                if name.endswith(".jsonl"):
                    for packet in value:
                        stream.write(json.dumps(packet, ensure_ascii=False) + "\n")
                else:
                    json.dump(value, stream, ensure_ascii=False, indent=2)
                    stream.write("\n")
        meta = {"id": "EXP-0116", "stage": "offline_inputs_only", "first_condition": CONDITION,
                "rule_order": ["first_pass", "unresolved_or_timeout", "incomplete_output", "invalid_or_empty", "eligible_failure"],
                "by_source": counts, "pilot_ids": [r["task_id"] for r in pilot],
                "rank_salt": SALT, "source_manifest_sha256": MANIFEST_SHA, "source_scores_sha256": SCORES_SHA,
                "render": render, "repair_model_calls": 0,
                "sha256": {p.name: sha(p.read_bytes()) for p in stage.iterdir()}}
        (stage / "summary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        stage.rename(OUT)


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    main()
