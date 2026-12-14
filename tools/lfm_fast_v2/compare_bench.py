"""Compare a generation_v2.py benchmark run against the frozen reference (EXP-0143_r1) and report speed.

Per prompt: identical generated token sequence, first divergent generated-token index, raw_text identity,
hidden_sha256 identity, finish_reason, output_tokens (test vs reference). Speed: total generated tokens / sum of
distinct batch generation wall times (batch_completed events), and the same for the reference rows.

usage: compare_bench.py --run DIR --manifest configs/lfm_fast_v2/bench16/bench_manifest.json --out OUT.json
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF_DIR = ROOT / "outputs/lfm_truncation_rerun/EXP-0143_r1"


def read_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def seq(run_dir, row):
    stem = Path(row["hidden_path"]).parent
    cap = json.loads((Path(run_dir) / stem / "tokens.json").read_text(encoding="utf-8"))["capture"]
    s = cap["backend_sequences"]
    if len(s) != 1:
        raise SystemExit("unexpected backend_sequences shape")
    return s[0][row["input_tokens"]:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    ids = [r["prompt_id"] for r in man["rows"]]
    test = {r["prompt_id"]: r for r in read_jsonl(Path(a.run) / "results.jsonl")}
    ref = {r["prompt_id"]: r for r in read_jsonl(REF_DIR / "results.jsonl") if r["prompt_id"] in set(ids)}
    rows = []
    for pid in ids:
        if pid not in test:
            rows.append({"prompt_id": pid, "missing": True})
            continue
        t, r = test[pid], ref[pid]
        ts, rs = seq(a.run, t), seq(REF_DIR, r)
        div = next((i for i, (x, y) in enumerate(zip(ts, rs)) if x != y), None)
        if div is None and len(ts) != len(rs):
            div = min(len(ts), len(rs))
        rows.append({"prompt_id": pid, "tokens_identical": ts == rs, "first_divergence": div,
                     "raw_text_identical": t["raw_text"] == r["raw_text"], "hidden_identical": t["hidden_sha256"] == r["hidden_sha256"],
                     "finish_test": t["finish_reason"], "finish_ref": r["finish_reason"],
                     "output_tokens_test": t["output_tokens"], "output_tokens_ref": r["output_tokens"],
                     "extraction_test": t["extraction_status"], "extraction_ref": r["extraction_status"]})
    events = read_jsonl(Path(a.run) / "events.jsonl")
    batches = [e for e in events if e.get("stage") == "batch_completed"]
    if batches:
        gen_sec = sum(e["seconds"] for e in batches)
        gen_tok = sum(e["generated_tokens"] for e in batches)
    else:  # frozen-generator run (batch 1): per-row generation_seconds
        gen_sec = sum(test[pid]["generation_seconds"] for pid in ids if pid in test)
        gen_tok = sum(test[pid]["output_tokens"] for pid in ids if pid in test)
    ref_sec = sum(r["generation_seconds"] for r in ref.values())
    ref_tok = sum(r["output_tokens"] for r in ref.values())
    present = [x for x in rows if not x.get("missing")]
    summary = {"prompts": len(ids), "present": len(present),
               "tokens_identical": sum(x["tokens_identical"] for x in present),
               "raw_text_identical": sum(x["raw_text_identical"] for x in present),
               "hidden_identical": sum(x["hidden_identical"] for x in present),
               "finish_same": sum(x["finish_test"] == x["finish_ref"] for x in present),
               "test_generated_tokens": gen_tok, "test_generation_seconds": round(gen_sec, 1),
               "test_tokens_per_second": round(gen_tok / gen_sec, 2) if gen_sec else None,
               "reference_generated_tokens": ref_tok, "reference_generation_seconds": round(ref_sec, 1),
               "reference_tokens_per_second": round(ref_tok / ref_sec, 2) if ref_sec else None}
    Path(a.out).write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
