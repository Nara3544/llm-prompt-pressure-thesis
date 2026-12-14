"""EXP-0147: compare memcap re-generations with the EXP-0143 rows for the same prompts.

Pass = for every prompt: backend token sequences (tokens.json capture.backend_sequences) identical, and raw_text, output_tokens, finish_reason, hidden_sha256 equal.
usage: compare_memcap.py --test-dir DIR --reference-dir DIR --out FILE.json   (exit 0 = pass, 3 = fail)
"""
import argparse
import hashlib
import json
from pathlib import Path


def load(d):
    return {json.loads(l)["prompt_id"]: json.loads(l) for l in Path(d, "results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}


def stem(pid):
    return hashlib.sha256(pid.encode("utf-8")).hexdigest()


ap = argparse.ArgumentParser()
ap.add_argument("--test-dir", required=True)
ap.add_argument("--reference-dir", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
test, ref = load(a.test_dir), load(a.reference_dir)
rows, ok = [], bool(test)
for pid, t in sorted(test.items()):
    r = ref[pid]
    tok = [json.loads(Path(d, "prompts", stem(pid), "tokens.json").read_text(encoding="utf-8"))["capture"]["backend_sequences"]
           for d in (a.test_dir, a.reference_dir)]
    same = {k: t[k] == r[k] for k in ("raw_text", "output_tokens", "finish_reason", "hidden_sha256")}
    same["backend_sequences"] = tok[0] == tok[1]
    ok = ok and all(same.values())
    rows.append({"prompt_id": pid, "identical": same, "output_tokens": t["output_tokens"],
                 "tokens_per_second": {"memcap": t["tokens_per_second"], "reference": r["tokens_per_second"]},
                 "generation_seconds": {"memcap": t["generation_seconds"], "reference": r["generation_seconds"]},
                 "peak_cuda_reserved_bytes": {"memcap": t["peak_cuda_reserved_bytes"], "reference": r["peak_cuda_reserved_bytes"]}})
Path(a.out).write_text(json.dumps({"pass": ok, "rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"pass": ok, "rows": rows}, ensure_ascii=False))
raise SystemExit(0 if ok else 3)
