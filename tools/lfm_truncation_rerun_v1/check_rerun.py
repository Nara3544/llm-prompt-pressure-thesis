"""DEC-0068 checks for a truncation re-generation (EXP-0143 / EXP-0144).

For each row of selection_manifest.json:
  - determinism_check_eos rows: the re-generated row must equal the original in raw_text (the pre-registered
    criterion), and we also record output_tokens, finish_reason, hidden_sha256 and backend token sequences.
  - truncated_6144 rows: record the new finish_reason / output_tokens, and check that the original 6144-token
    backend sequence is an exact prefix of the new one (supplementary determinism evidence).
Rows not yet generated are reported as missing (use --allow-missing for an in-progress run).

usage: check_rerun.py --manifest M.json --rerun-dirs D1 [D2 ...] --original-template "outputs/x/EXP-0133_{batch}"
                      --out OUT.json [--allow-missing]
exit 0 = all determinism rows identical in raw_text and no unexpected missing rows; 3 otherwise.
"""
import argparse
import hashlib
import json
from pathlib import Path


def load(d):
    rows = {}
    for line in Path(d, "results.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["prompt_id"]] = (r, Path(d))
    return rows


def seq(d, pid):
    p = Path(d, "prompts", hashlib.sha256(pid.encode("utf-8")).hexdigest(), "tokens.json")
    if not p.exists():
        return None
    s = json.loads(p.read_text(encoding="utf-8"))["capture"]["backend_sequences"]
    if len(s) != 1:
        raise SystemExit(f"expected one backend sequence: {pid}")
    return s[0]


ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--rerun-dirs", nargs="+", required=True)
ap.add_argument("--original-template", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--allow-missing", action="store_true")
a = ap.parse_args()

manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
new = {}
for d in a.rerun_dirs:
    if Path(d, "results.jsonl").exists():
        new.update(load(d))
orig_cache = {}
checks, truncs, missing = [], [], []
for s in manifest["selection"]:
    pid, b = s["prompt_id"], s["source_batch"]
    if pid not in new:
        missing.append(pid)
        continue
    if b not in orig_cache:
        orig_cache[b] = load(a.original_template.format(batch=b))
    o, od = orig_cache[b][pid]
    n, nd = new[pid]
    if o["result_sha256"] != s["original_result_sha256"]:
        raise SystemExit(f"original row changed: {pid}")
    so, sn = seq(od, pid), seq(nd, pid)
    if s["reason"] == "determinism_check_eos":
        same = {k: o[k] == n[k] for k in ("raw_text", "output_tokens", "finish_reason", "hidden_sha256")}
        same["backend_sequences"] = (so == sn) if so is not None and sn is not None else None
        checks.append({"prompt_id": pid, "source_batch": b, "output_tokens": n["output_tokens"], "identical": same})
    else:
        prefix = (sn[:len(so)] == so) if so is not None and sn is not None else None
        truncs.append({"prompt_id": pid, "source_batch": b, "condition": s["condition"], "finish_reason": n["finish_reason"],
                       "output_tokens": n["output_tokens"], "extraction_status": n["extraction_status"],
                       "original_prefix_identical": prefix, "tokens_per_second": n["tokens_per_second"],
                       "peak_cuda_reserved_bytes": n["peak_cuda_reserved_bytes"]})

det_ok = all(c["identical"]["raw_text"] for c in checks)
ok = det_ok and (a.allow_missing or not missing)
toks = sorted(t["output_tokens"] for t in truncs)
summary = {
    "pass": ok,
    "determinism_rows": len(checks),
    "determinism_raw_text_identical": sum(c["identical"]["raw_text"] for c in checks),
    "determinism_all_fields_identical": sum(all(v is not False for v in c["identical"].values()) for c in checks),
    "truncated_rows": len(truncs),
    "truncated_prefix_identical": sum(t["original_prefix_identical"] is True for t in truncs),
    "truncated_prefix_unknown": sum(t["original_prefix_identical"] is None for t in truncs),
    "new_finish_reason": {k: sum(t["finish_reason"] == k for t in truncs) for k in sorted({t["finish_reason"] for t in truncs})},
    "new_extraction_status": {k: sum(t["extraction_status"] == k for t in truncs) for k in sorted({t["extraction_status"] for t in truncs})},
    "new_output_tokens": {"min": toks[0], "median": toks[len(toks) // 2], "max": toks[-1]} if toks else None,
    "missing": len(missing),
}
Path(a.out).write_text(json.dumps({"summary": summary, "determinism": checks, "truncated": truncs, "missing": missing},
                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
raise SystemExit(0 if ok else 3)
