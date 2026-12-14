"""Split a truncation re-generation into scoring subsets the frozen evaluators accept (DEC-0068 scoring).

The frozen evaluators (v1.1 / v1.2) accept at most 20 tasks per call, and every task in one call must have the
same (condition, wording) coverage. Rows here are irregular (only truncated + check rows), so we group tasks by
coverage pattern and chunk each group to <= 20 tasks. Input and generation lines are copied byte-for-byte.

usage: split_for_scoring.py --inputs IN.jsonl [IN2.jsonl ...] --generations G.jsonl [G2.jsonl ...] --out DIR
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def lines(paths):
    out = {}
    for p in paths:
        for raw in Path(p).read_bytes().split(b"\n"):
            if raw.strip():
                pid = json.loads(raw)["prompt_id"]
                if pid in out:
                    raise SystemExit(f"duplicate prompt_id {pid}")
                out[pid] = raw
    return out


ap = argparse.ArgumentParser()
ap.add_argument("--inputs", nargs="+", required=True)
ap.add_argument("--generations", nargs="+", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
inp, gen = lines(a.inputs), lines(a.generations)
if set(inp) != set(gen):
    raise SystemExit("input/generation prompt coverage differs")
by_task = defaultdict(list)
for pid, raw in inp.items():
    r = json.loads(raw)
    by_task[(r["source"], r["task_id"])].append((r["condition"], r["wording"], pid))
patterns = defaultdict(list)
for task, items in by_task.items():
    patterns[tuple(sorted((c, w) for c, w, _ in items))].append(task)
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
subsets, k = [], 0
for pattern in sorted(patterns):
    tasks = sorted(patterns[pattern])
    for i in range(0, len(tasks), 20):
        k += 1
        chunk = tasks[i:i + 20]
        pids = [pid for t in chunk for _, _, pid in sorted(by_task[t])]
        ip, gp = out / f"inputs_s{k:02d}.jsonl", out / f"generations_s{k:02d}.jsonl"
        ip.write_bytes(b"\n".join(inp[p] for p in pids) + b"\n")
        gp.write_bytes(b"\n".join(gen[p] for p in pids) + b"\n")
        subsets.append({"subset": f"s{k:02d}", "coverage": ["/".join(x) for x in pattern], "tasks": len(chunk),
                        "prompts": len(pids), "inputs_sha256": hashlib.sha256(ip.read_bytes()).hexdigest(),
                        "generations_sha256": hashlib.sha256(gp.read_bytes()).hexdigest()})
(out / "split_manifest.json").write_text(json.dumps({"total_prompts": len(inp), "subsets": subsets}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"total_prompts": len(inp), "subsets": len(subsets), "sizes": [s["prompts"] for s in subsets]}))
