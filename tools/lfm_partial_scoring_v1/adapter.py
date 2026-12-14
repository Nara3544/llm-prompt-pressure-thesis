"""Freeze partial generation subsets and audit/merge existing evaluator artifacts.

Stdlib only. This module never starts a process, executes generated code, imports
Torch, repairs extraction, or seals/adopts unsealed scorer results.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import platform
import re
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
VERSION = "lfm-partial-scoring-v1"
CELLS = {"humaneval_N_A": 10, "humaneval_N_B": 10, "humaneval_P_A": 10,
         "humaneval_P_B": 9, "mbpp_N_A": 10, "mbpp_N_B": 10, "mbpp_P_A": 10}
PINS = {
    "scorer": "9ce7a867a6f864e7d0fa028a2fe283ca5520a3d80c07a3883f7ac82594147dfb",
    "v05_contract": "30af2cf0ffef1feb789ddafac0bf80aa623cbf0398bb7c2b7f5d45c538e7edb1",
    "v05_scorer": "d4e58a56a7f451a95ea3ec439bd2f8fd42329f1e0dbab0443e431e92153db4fc",
    "image_evidence": "bacbbbc1fba259d84358018884c9a3a01228da166285987acd0e3b51e426d79a",
    "runtime": "af777e1cd0297bbe6ea4306c62901701870dff06693e06adf233731dac5ed00e",
    "old_csv": "0daac2932c0fade94bc56ddef9a675b31d6d97603a120b59dc45e4f940fccf1d",
    "old_manifest": "24ad78a754aef93437a41eddf3c4276b6d09d9e49227ab365a1a0704bc82c664",
    "old_summary": "418283bd9e8fd52f60ba48772daae8fbcebbf6c4279ffee28c5bf7025412b0a8",
    "results": "e2e650edec13d3e3077f0e96eb0a64ce4545142128e30b846b5147293e7637e2",
    "manifest": "7b7f8979c40d0d117bc23afa8ce31af4c6f81e9966a0cee58479da301b2b6dc7",
    "inputs": "65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf",
    "config": "5ed79a84b3caa4c24a21cba5689dc36f0c6bb973130cfef47fe96c1ed9a234cf",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return sha(Path(path).read_bytes())


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def row_sha(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8"))


def strict(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(data):
    def invalid(value):
        raise ValueError("Nonfinite JSON value: " + value)
    return json.loads(data, object_pairs_hook=strict, parse_constant=invalid)


def read_json(path):
    return decode(Path(path).read_bytes())


def lines(data):
    require(bool(data) and data.endswith(b"\n"), "Empty or unfinished JSONL")
    raw = data.splitlines(keepends=True)
    rows = [decode(line) for line in raw]
    require(all(isinstance(row, dict) for row in rows), "Nonobject JSONL row")
    return rows, raw


def lookup(rows):
    result = {}
    for row in rows:
        key = row.get("prompt_id")
        require(isinstance(key, str) and bool(key) and key not in result,
                "Missing/duplicate prompt_id")
        result[key] = row
    return result


def checked(info):
    require(set(info) == {"path", "sha256"}, "Expected path/hash pair")
    path = Path(info["path"])
    require(path.is_absolute(), "Pins require absolute paths")
    require(str(path.resolve()) == info["path"], "Pins require canonical absolute paths")
    require(re.fullmatch(r"[0-9a-f]{64}", info["sha256"]) is not None,
            "Malformed SHA256")
    require(file_sha(path) == info["sha256"], "Pinned file changed: " + str(path))
    return path


def evaluator():
    # Verify before import; only the frozen stdlib evaluator/contract are loaded.
    scorer = ROOT / "tools/lfm_local_calibration_v1/evaluate.py"
    contract = ROOT / "tools/evalplus_scoring_v05/scoring_contract.py"
    require(file_sha(scorer) == PINS["scorer"] and file_sha(contract) == PINS["v05_contract"],
            "Frozen evaluator/contract source changed")
    spec = importlib.util.spec_from_file_location("partial_scoring_evaluator", scorer)
    module = importlib.util.module_from_spec(spec)
    prior = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = prior
    return module


def cell(row):
    return "_".join(row[key] for key in ("source", "condition", "wording"))


def pin(path):
    return {"path": str(Path(path).resolve()), "sha256": file_sha(path)}


def load_spec(path, ev):
    spec = read_json(path)
    require(set(spec) == {"version", "score_experiment_id", "generation_root", "files",
                          "expected_ids", "planned_count", "score_root", "python", "docker"},
            "Unknown/missing specification keys")
    require(spec["version"] == VERSION and spec["planned_count"] == 120,
            "Wrong partial scoring protocol")
    require(re.fullmatch(r"EXP-\d{4,}", spec["score_experiment_id"]) is not None,
            "Explicit coordinator-allocated scoring EXP required")
    require(spec["score_experiment_id"] not in {"EXP-0119", "EXP-0120", "EXP-0121", "EXP-0124"},
            "A new scoring experiment is required")
    require(set(spec["files"]) == set(PINS) | set(ev.SOURCE_SPECS), "Pin file set differs")
    paths = {name: checked(info) for name, info in spec["files"].items()}
    for name, expected in PINS.items():
        require(spec["files"][name]["sha256"] == expected, "Accepted pin differs: " + name)
    for name, (_, _, expected) in ev.SOURCE_SPECS.items():
        require(spec["files"][name]["sha256"] == expected, "Dataset release differs")
    require(paths["scorer"] == ROOT / "tools/lfm_local_calibration_v1/evaluate.py" and
            paths["v05_contract"] == ROOT / "tools/evalplus_scoring_v05/scoring_contract.py",
            "Evaluator paths differ from imported frozen sources")
    for key in ("generation_root", "score_root", "python", "docker"):
        require(Path(spec[key]).is_absolute(), "Absolute path required: " + key)
    score_root, generation_root = Path(spec["score_root"]).resolve(), Path(spec["generation_root"]).resolve()
    require(paths["results"].parent == paths["manifest"].parent, "Generation parent dirs differ")
    require(generation_root == paths["results"].parent or generation_root.is_dir(),
            "Original generation root must be explicit and available")
    for path_item in paths.values():
        require(score_root != path_item and score_root not in path_item.parents,
                "Score output overlaps immutable files")
    require(score_root != generation_root and score_root not in generation_root.parents and
            generation_root not in score_root.parents, "Score output overlaps generation root")
    inputs, input_lines = lines(paths["inputs"].read_bytes())
    generated, generation_lines = lines(paths["results"].read_bytes())
    imap, gmap = lookup(inputs), lookup(generated)
    ids = spec["expected_ids"]
    require(isinstance(ids, list) and len(ids) == len(set(ids)) == 69 and
            all(isinstance(pid, str) for pid in ids), "Expected exact distinct 69 IDs")
    require(len(inputs) == 120 and set(ids) == set(gmap) and set(gmap) <= set(imap),
            "Frozen expected/input/generation ID set differs")
    require([row["prompt_id"] for row in generated] == [row["prompt_id"] for row in inputs[:69]],
            "Stopped journal must remain the complete original prefix")
    manifest, config = read_json(paths["manifest"]), read_json(paths["config"])
    require(manifest["experiment_id"] == "EXP-0120" and manifest["config"] == config and
            manifest["input_rows_sha256"] == row_sha(inputs), "Parent immutable identity differs")
    groups = defaultdict(list)
    for row in generated:
        groups[cell(row)].append(row["prompt_id"])
    require({key: len(value) for key, value in groups.items()} == CELLS, "Seven-cell coverage differs")
    for members in groups.values():
        ev.validate_inputs([imap[pid] for pid in members], [gmap[pid] for pid in members])
    require(read_json(paths["old_manifest"])["experiment_id"] == "EXP-0119", "Old score identity differs")
    runtime = read_json(paths["runtime"])
    require(str(Path(spec["python"])) == runtime["host_python_executable"], "Pinned scoring Python differs")
    return spec, paths, inputs, generated, input_lines, generation_lines, groups


def expected_identity(spec, paths, output, inputs_path, results_path, rows, ev):
    files = {name: spec["files"][name] for name in
             ("scorer", "v05_contract", "v05_scorer", "image_evidence", *ev.SOURCE_SPECS)}
    files.update(inputs=pin(inputs_path), generations=pin(results_path))
    tasks = sorted({(row["source"], row["task_id"]) for row in rows})
    return {"version": ev.VERSION, "experiment_id": spec["score_experiment_id"],
            "pass_rule": ev.contract.PASS_RULE, "files": files, "image": ev.IMAGE,
            "image_evidence": ev.contract.read_image_evidence(paths["image_evidence"], ev.IMAGE),
            "docker": str(Path(spec["docker"]).resolve()), "memory": "4g", "tasks_per_batch": 5,
            "timeout": 1800, "output_dir": str(output.resolve()), "task_subset": tasks,
            "prompt_ids": [row["prompt_id"] for row in rows], "subset_sha256": sha(canonical(tasks))}


def fresh_directory(path, protected):
    path = Path(path).resolve()
    for source in protected:
        source = Path(source).resolve()
        require(path != source and path not in source.parents and source not in path.parents,
                "Output overlaps protected input: " + str(source))
    require(not path.exists(), "Refusing existing output; use verify, never overwrite/resume")
    path.mkdir(parents=True, exist_ok=False)
    return path


def evaluator_argv(spec, paths, root, name):
    return [spec["python"], "-X", "utf8", str(paths["scorer"]), "--inputs", str(root / name / "inputs.jsonl"),
            "--generations", str(root / name / "results.jsonl"), "--output-dir", str(Path(spec["score_root"]) / name),
            "--experiment-id", spec["score_experiment_id"], "--image-evidence", str(paths["image_evidence"]),
            "--source-root", str(paths["humaneval"].parent), "--docker", spec["docker"],
            "--container-memory", "4g", "--tasks-per-batch", "5", "--timeout", "1800", "--run"]


def freeze(spec_path, output, ev):
    spec, paths, inputs, rows, ilines, glines, groups = load_spec(spec_path, ev)
    require(all(not (Path(spec["score_root"]) / name).exists() for name in groups),
            "Refusing existing score target during freeze")
    output = fresh_directory(output, [*paths.values(), spec_path, spec["score_root"], spec["generation_root"]])
    imap = {row["prompt_id"]: line for row, line in zip(inputs, ilines)}
    gmap = {row["prompt_id"]: line for row, line in zip(rows, glines)}
    generated = lookup(rows)
    jobs, members = [], {}
    # An interrupted write leaves a new directory that cannot be silently resumed.
    for name, ids in sorted(groups.items()):
        directory = output / name
        directory.mkdir()
        ipath, gpath = directory / "inputs.jsonl", directory / "results.jsonl"
        ipath.write_bytes(b"".join(imap[pid] for pid in ids))
        gpath.write_bytes(b"".join(gmap[pid] for pid in ids))
        members[str(ipath.relative_to(output))] = file_sha(ipath)
        members[str(gpath.relative_to(output))] = file_sha(gpath)
        target = Path(spec["score_root"]) / name
        require(paths["humaneval"].parent == paths["mbpp"].parent and
                all(paths[source].name == ev.SOURCE_SPECS[source][0] for source in ev.SOURCE_SPECS),
                "Source root must match unchanged evaluator filenames")
        jobs.append({"cell_id": name, "prompt_ids": ids, "argv": evaluator_argv(spec, paths, output, name),
                     "expected_scoring_manifest": expected_identity(spec, paths, target, ipath, gpath,
                                                                   [generated[pid] for pid in ids], ev)})
    (output / "spec.json").write_bytes(canonical(spec))
    members["spec.json"] = file_sha(output / "spec.json")
    manifest = {"version": VERSION, "adapter_sha256": file_sha(__file__),
                "partition_root": str(output), "spec": spec, "files": members, "jobs": jobs,
                "row_seals": {pid: generated[pid]["result_sha256"] for pid in spec["expected_ids"]},
                "code_hashes": {pid: sha(generated[pid]["code"].encode("utf-8")) for pid in spec["expected_ids"]},
                "planned_count": 120, "generated_count": 69,
                "not_generated_ids": [row["prompt_id"] for row in inputs if row["prompt_id"] not in generated],
                "hidden_path_base": spec["generation_root"], "execution_performed": False}
    # Recheck parents after copying; never promote a changing parent to a freeze.
    for info in spec["files"].values():
        checked(info)
    (output / "partition.json").write_bytes(canonical(manifest))
    return pin(output / "partition.json")


def verify(partition, expected_hash, ev):
    require(file_sha(partition) == expected_hash, "Partition manifest hash differs")
    value = read_json(partition)
    root = Path(partition).resolve().parent
    require(value["version"] == VERSION and value["adapter_sha256"] == file_sha(__file__) and
            value["partition_root"] == str(root), "Partition identity/source/location differs")
    require(read_json(root / "spec.json") == value["spec"], "Partition spec differs")
    spec, paths, inputs, rows, ilines, glines, groups = load_spec(root / "spec.json", ev)
    require(set(value["files"]) == {"spec.json"} | {
        str(Path(name) / filename) for name in groups for filename in ("inputs.jsonl", "results.jsonl")},
        "Partition file inventory differs")
    actual = {str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()}
    require(actual == set(value["files"]) | {"partition.json"}, "Extra/missing partition file")
    for name, digest in value["files"].items():
        require(file_sha(root / name) == digest, "Subset file hash differs")
    imap = {r["prompt_id"]: b for r, b in zip(inputs, ilines)}
    gmap = {r["prompt_id"]: b for r, b in zip(rows, glines)}
    require(len(value["jobs"]) == len(groups) and {j["cell_id"] for j in value["jobs"]} == set(groups),
            "Duplicate/missing cell")
    union = []
    for job in value["jobs"]:
        require(set(job) == {"cell_id", "prompt_ids", "argv", "expected_scoring_manifest"},
                "Unknown/missing job fields")
        name, ids = job["cell_id"], job["prompt_ids"]
        require(ids == groups[name], "Subset membership/order differs")
        require(job["argv"] == evaluator_argv(spec, paths, root, name), "Scoring argv differs")
        for filename, mapping in (("inputs.jsonl", imap), ("results.jsonl", gmap)):
            require((root / name / filename).read_bytes() == b"".join(mapping[pid] for pid in ids),
                    "Subset no longer preserves original row bytes")
        require(job["expected_scoring_manifest"] == decode(canonical(expected_identity(
            spec, paths, Path(spec["score_root"]) / name, root / name / "inputs.jsonl",
            root / name / "results.jsonl", [lookup(rows)[pid] for pid in ids], ev))),
            "Scoring command identity differs")
        union.extend(ids)
    require(len(union) == len(set(union)) == 69 and set(union) == set(spec["expected_ids"]),
            "Partition union overlap/missing IDs")
    require(value["row_seals"] == {r["prompt_id"]: r["result_sha256"] for r in rows} and
            value["code_hashes"] == {r["prompt_id"]: sha(r["code"].encode()) for r in rows},
            "Partition row/code seals differ")
    missing = [r["prompt_id"] for r in inputs if r["prompt_id"] not in set(union)]
    require(value["not_generated_ids"] == missing and len(missing) == 51 and
            value["planned_count"] == 120 and value["generated_count"] == 69 and
            value["hidden_path_base"] == spec["generation_root"] and value["execution_performed"] is False,
            "Partition coverage/provenance differs")
    return value, paths, inputs, lookup(rows)


def csv_rows(path, ev):
    reader = csv.DictReader(io.StringIO(Path(path).read_text(encoding="utf-8"), newline=""))
    require(reader.fieldnames == list(ev.ROW_COLUMNS), "CSV columns differ")
    rows = list(reader)
    require(all(set(row) == set(ev.ROW_COLUMNS) and None not in row.values() for row in rows),
            "Malformed CSV row")
    lookup(rows)
    return rows


def state(row):
    require(row["failure"] in {"", "0", "1"}, "Unknown failure encoding")
    result = {"": "unknown", "0": "pass", "1": "fail"}[row["failure"]]
    category = row["failure_category"]
    require((result == "unknown" and category in {"pending", "infrastructure_error"}) or
            (result == "pass" and category == "pass") or
            (result == "fail" and category in {"empty", "extraction_failure", "syntax_error", "test_failure"}),
            "Failure/category mismatch")
    if category in {"pass", "test_failure"}:
        require(row["base_status"] in {"pass", "fail"} and row["plus_status"] in {"pass", "fail"},
                "Unknown status cannot be a model failure")
        fields = {"base_pass": row["base_status"] == "pass", "plus_extra_pass": row["plus_status"] == "pass",
                  "plus_pass": row["base_status"] == row["plus_status"] == "pass"}
        require(all(row[k] == str(v) for k, v in fields.items()) and
                (result == "pass") == fields["plus_pass"], "base AND extra mismatch")
    return result


def audit_summary(rows, summary, ev):
    typed = []
    for row in rows:
        state(row)
        typed.append({**row, "failure": None if row["failure"] == "" else int(row["failure"])})
    expected = ev.summary(typed)
    require(all(summary.get(key) == val for key, val in expected.items()), "Summary/CSV mismatch")
    require(summary["status"] in {"completed", "failed", "interrupted", "running"}, "Unknown run status")
    require(summary["status"] != "completed" or summary["undetermined"] == 0,
            "Completed snapshot contains unknown results")


def batch_status(batch, expected_rows, source_records, expected_manifest, ev):
    """Read-only validation. Bad/missing scoring evidence remains unknown."""
    tasks = [row["task_id"] for row in expected_rows]
    seal = read_json(batch / "batch_manifest.json")
    filenames = {"dataset.jsonl.gz", "samples.jsonl", "samples_eval_results.json"}
    require(set(seal) == {"task_ids", "files"} and seal["task_ids"] == tasks and
            set(seal["files"]) == filenames, "Batch seal inventory/identity differs")
    require(all(file_sha(batch / name) == digest for name, digest in seal["files"].items()),
            "Batch seal hash differs")
    samples, _ = lines((batch / "samples.jsonl").read_bytes())
    require(samples == [{"task_id": row["task_id"], "completion": row["code"]} for row in expected_rows],
            "Batch sample code/order differs")
    records, _ = lines(gzip.decompress((batch / "dataset.jsonl.gz").read_bytes()))
    require(records == [source_records[task] for task in tasks], "Batch dataset differs")
    statuses = ev.contract.validate_batch(read_json(batch / "samples_eval_results.json"), tasks)
    require(all(set(value.values()) <= {"pass", "fail"} for value in statuses.values()),
            "Unknown raw evaluator status")
    good_attempt = False
    for exit_path in batch.glob("attempts/*/exit.json"):
        if read_json(exit_path).get("returncode") != 0:
            continue
        expected = ev.docker_command(docker=Path(expected_manifest["docker"]), run_dir=batch,
                                     source=expected_rows[0]["source"], memory="4g",
                                     cidfile=exit_path.parent / "container.cid")
        good_attempt |= read_json(exit_path.with_name("command.json")) == expected
    require(good_attempt, "No successful exact isolated Docker command")
    return statuses


def audit_cell(job, generated, records, ev):
    manifest = job["expected_scoring_manifest"]
    directory = Path(manifest["output_dir"])
    ids = job["prompt_ids"]
    rows = [generated[pid] for pid in ids]
    prepared = {r["prompt_id"]: ev.precheck(r, records[r["source"]][r["task_id"]]["prompt"]) for r in rows}
    issues = []
    if not directory.exists():
        # Do not turn even a deterministic precheck into an unrun score result.
        return {pid: {"state": "unknown", "category": "pending", "issue": "cell_not_started"} for pid in ids}, issues
    require(not (directory / "evaluation.lock").exists(), "Active/stale scorer lock: coordinate recovery first")
    require(read_json(directory / "scoring_manifest.json") == manifest, "Scoring immutable identity differs")
    csv_path, summary_path = directory / "evaluated_results.csv", directory / "evaluation_summary.json"
    if not csv_path.exists() or not summary_path.exists():
        return {pid: {"state": "unknown", "category": "infrastructure_error", "issue": "missing_snapshot"} for pid in ids}, ["missing_snapshot"]
    csv_data = csv_rows(csv_path, ev)
    cmap = lookup(csv_data)
    require(set(cmap) == set(ids), "Cell CSV missing/extra IDs")
    audit_summary(csv_data, read_json(summary_path), ev)
    for pid, row in cmap.items():
        g = generated[pid]
        for key in ("task_id", "source", "condition", "wording", "extraction_status", "hidden_path", "hidden_sha256",
                    "input_tokens", "output_tokens", "finish_reason", "truncated_at_max_tokens"):
            require(row[key] == str(g.get(key, "")), "CSV generation metadata differs: " + pid + "/" + key)
        require(row["completion_sha256"] == sha(g["code"].encode()), "CSV original code hash differs")
        record = records[g["source"]][g["task_id"]]
        require(g["source_prompt"] == record["prompt"] and g["entry_point"] == record["entry_point"],
                "Generation source prefix/entry point differs")
    candidates = sorted((r for r in rows if prepared[r["prompt_id"]]["failure"] is None), key=lambda r: r["task_id"])
    expected_dirs = set()
    outcomes = {}
    for index, start in enumerate(range(0, len(candidates), 5), 1):
        batch_rows = candidates[start:start + 5]
        g = batch_rows[0]
        batch = directory / "docker_runs" / g["source"] / g["condition"] / g["wording"] / f"batch_{index:04d}"
        expected_dirs.add(batch)
        try:
            statuses = batch_status(batch, batch_rows, records[g["source"]], manifest, ev)
        except (ValueError, KeyError, TypeError, OSError, EOFError, zlib.error) as exc:
            reason = f"{batch.relative_to(directory)}: {type(exc).__name__}: {exc}"
            issues.append(reason)
            for r in batch_rows:
                pid = r["prompt_id"]
                pending = not batch.exists() and cmap[pid]["failure_category"] == "pending"
                outcomes[pid] = {"state": "unknown", "category": "pending" if pending else "infrastructure_error", "issue": reason}
            continue
        for r in batch_rows:
            pid = r["prompt_id"]
            if cmap[pid]["failure_category"] in {"pending", "infrastructure_error"}:
                # A crash can occur between sealing a batch and publishing the
                # CSV snapshot. Preserve its unknown state; only the original
                # scorer may recover/publish that batch on an explicit resume.
                reason = f"{pid}: sealed_raw_not_reflected_in_snapshot; original_scorer_recovery_required"
                issues.append(reason)
                outcomes[pid] = {"state": "unknown", "category": cmap[pid]["failure_category"], "issue": reason}
                continue
            ev.apply_status(prepared[pid], statuses[r["task_id"]])
    observed_dirs = {p for p in (directory / "docker_runs").glob("*/*/*/*") if p.is_dir()}
    require(observed_dirs <= expected_dirs, "Unexpected scoring batch directory")
    evidence_names = {"dataset.jsonl.gz", "samples.jsonl", "samples_eval_results.json", "batch_manifest.json"}
    require(all(p.parent in expected_dirs for p in directory.rglob("*") if p.name in evidence_names),
            "Unexpected raw/batch evidence location")
    for pid in ids:
        if pid in outcomes:
            continue
        expected = prepared[pid]
        for key in ("failure", "failure_category", "syntax_valid", "syntax_error", "base_status", "plus_status",
                    "base_pass", "plus_extra_pass", "plus_pass"):
            val = "" if expected[key] is None else str(expected[key])
            require(cmap[pid][key] == val, "CSV/precheck/raw classification differs: " + pid + "/" + key)
        outcomes[pid] = {"state": state(cmap[pid]), "category": cmap[pid]["failure_category"], "issue": ""}
    return outcomes, issues


def tree_inventory(root):
    root = Path(root)
    if not root.exists():
        return None
    return {str(p.relative_to(root)): file_sha(p) for p in root.rglob("*") if p.is_file()}


def merge(partition, expected_hash, output, ev):
    value, paths, inputs, generated = verify(partition, expected_hash, ev)
    spec = value["spec"]
    runtime = read_json(paths["runtime"])
    require(sys.version == runtime["host_python_version"] and platform.platform() == runtime["host_platform"],
            "Merge precheck host differs from pinned scoring Python/OS")
    # Recheck every scoring file after audit; never publish from moving snapshots.
    before = tree_inventory(spec["score_root"])
    allowed = {job["cell_id"] for job in value["jobs"]}
    score_root = Path(spec["score_root"])
    require(not score_root.exists() or all(p.is_dir() and p.name in allowed for p in score_root.iterdir()),
            "Unexpected scoring root entry")
    records = {}
    for source in ev.SOURCE_SPECS:
        entries, _ = lines(gzip.decompress(paths[source].read_bytes()))
        records[source] = {r["task_id"]: r for r in entries}
        require(len(records[source]) == len(entries), "Duplicate benchmark task")
    old_rows = csv_rows(paths["old_csv"], ev)
    old = lookup(old_rows)
    require(set(old) == set(lookup(inputs)), "Old score must cover exact original 120 IDs")
    audit_summary(old_rows, read_json(paths["old_summary"]), ev)
    joined, issues, execution_states = [], {}, {}
    for job in value["jobs"]:
        outcomes, errors = audit_cell(job, generated, records, ev)
        issues[job["cell_id"]] = errors
        directory = Path(job["expected_scoring_manifest"]["output_dir"])
        snapshot = directory / "evaluation_summary.json"
        execution_states[job["cell_id"]] = ({"status": read_json(snapshot)["status"],
                                             "error": read_json(snapshot).get("error", ""),
                                             "summary_sha256": file_sha(snapshot)} if snapshot.exists() else
                                            {"status": "missing_snapshot" if directory.exists() else "not_started"})
        for pid in job["prompt_ids"]:
            g, previous = generated[pid], old[pid]
            require(all(previous[key] == g[key] for key in ("source", "task_id", "condition", "wording")),
                    "Old exact-ID metadata differs")
            joined.append({"prompt_id": pid, "source": g["source"], "task_id": g["task_id"],
                           "condition": g["condition"], "wording": g["wording"],
                           "old_state": state(previous), "new_state": outcomes[pid]["state"],
                           "new_category": outcomes[pid]["category"], "audit_issue": outcomes[pid]["issue"],
                           "old_completion_sha256": previous["completion_sha256"],
                           "new_completion_sha256": value["code_hashes"][pid],
                           "truncated_at_max_tokens": g["truncated_at_max_tokens"]})
    jmap = lookup(joined)
    require(len(joined) == 69 and set(jmap) == set(spec["expected_ids"]), "Merged union differs")
    joined = [jmap[pid] for pid in spec["expected_ids"]]
    counts = dict(Counter(r["new_state"] for r in joined))
    counts = {key: counts.get(key, 0) for key in ("pass", "fail", "unknown")}
    require(sum(counts.values()) == 69, "Three-state denominator differs")
    report = {"version": VERSION, "partition_sha256": expected_hash, "score_experiment_id": spec["score_experiment_id"],
              "planned_count": 120, "generated_count": 69, "not_generated_count": 51,
              "not_generated_ids": value["not_generated_ids"], "new_counts": counts, "cell_audit_issues": issues,
              "cell_execution_states": execution_states,
              "status": "audited_complete" if counts["unknown"] == 0 else "incomplete_or_infrastructure_unknown",
              "interpretation": "Artifact bookkeeping only; no tone effect, regression, or performance estimate.",
              "old_reference": {name: spec["files"][name] for name in ("old_csv", "old_manifest", "old_summary")},
              "scoring_inventory": before}
    require(tree_inventory(spec["score_root"]) == before, "Scoring evidence changed during audit")
    verify(partition, expected_hash, ev)
    directory = fresh_directory(output, [Path(partition).parent, spec["score_root"], spec["generation_root"], *paths.values()])
    (directory / "audit.json").write_bytes(canonical(report))
    with (directory / "joined_results.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(joined[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(joined)
    (directory / "receipt.json").write_bytes(canonical({"audit": pin(directory / "audit.json"),
                                                       "joined": pin(directory / "joined_results.csv")}))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--spec", type=Path, required=True)
    prepare.add_argument("--output", type=Path, required=True)
    for action in ("verify", "merge"):
        command = sub.add_parser(action)
        command.add_argument("--partition", type=Path, required=True)
        command.add_argument("--partition-sha256", required=True)
        if action == "merge":
            command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    ev = evaluator()
    if args.action == "prepare":
        result = freeze(args.spec, args.output, ev)
    elif args.action == "verify":
        verify(args.partition, args.partition_sha256, ev)
        result = {"status": "verified_only", "execution_performed": False}
    else:
        result = merge(args.partition, args.partition_sha256, args.output, ev)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
