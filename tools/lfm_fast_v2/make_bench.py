"""Build the fixed 16-prompt benchmark inputs/configs for comparing generation_v2.py with the frozen generator.

Rows (fixed before any v2 inference): from EXP-0143 (configs/lfm_truncation_rerun_v1/main80, 32768 budget), the 8
determinism-check rows plus the 8 truncated_6144 rows whose EXP-0143 output was shortest (ties by prompt_id).
The EXP-0143 results (frozen generator, Windows, batch 1) are the reference for token/raw_text/hidden identity.
Input lines are byte copies of main80/inputs_r1.jsonl. Two configs are written that differ only in host paths:
  config_win.json (Windows paths) and config_wsl.json (/mnt/c paths). Package pins are identical.

usage: make_bench.py [--out configs/lfm_fast_v2/bench16]
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "configs/lfm_truncation_rerun_v1/main80"
REF = ROOT / "outputs/lfm_truncation_rerun/EXP-0143_r1/results.jsonl"
N_TRUNC = 8


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def to_wsl(path):
    p = path.replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "configs/lfm_fast_v2/bench16"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    selection = json.loads((SRC / "selection_manifest.json").read_text(encoding="utf-8"))["selection"]
    ref = {json.loads(l)["prompt_id"]: json.loads(l) for l in REF.read_text(encoding="utf-8").splitlines() if l.strip()}
    checks = [s["prompt_id"] for s in selection if s["reason"] == "determinism_check_eos"]
    trunc = sorted((s["prompt_id"] for s in selection if s["reason"] == "truncated_6144"),
                   key=lambda pid: (ref[pid]["output_tokens"], pid))[:N_TRUNC]
    chosen = set(checks) | set(trunc)
    lines = [l for l in (SRC / "inputs_r1.jsonl").read_bytes().split(b"\n") if l.strip()]
    picked = [l for l in lines if json.loads(l)["prompt_id"] in chosen]
    if len(picked) != len(chosen):
        raise SystemExit("selection mismatch")
    ip = out / "inputs.jsonl"
    ip.write_bytes(b"\n".join(picked) + b"\n")
    rows = [json.loads(l) for l in picked]
    base = json.loads((SRC / "config_r1.json").read_text(encoding="utf-8"))
    base.update(inputs_sha256=sha(ip), expected_prompts=len(rows), expected_tasks=len({r["task_id"] for r in rows}))
    files = {}
    for name, conv in (("config_win.json", lambda s: s), ("config_wsl.json", to_wsl)):
        cfg = json.loads(json.dumps(base))
        cfg["adapter_source_root"] = conv(base["adapter_source_root"])
        cfg["adapter_source_manifest"] = conv(base["adapter_source_manifest"])
        (out / name).write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        files[name] = sha(out / name)
    manifest = {"name": "bench16", "reference": "EXP-0143_r1 (frozen generation_32k.py, Windows, batch 1)",
                "inputs_sha256": sha(ip), "configs": files,
                "rows": [{"prompt_id": pid, "reason": "determinism_check_eos" if pid in checks else "truncated_6144",
                          "reference_output_tokens": ref[pid]["output_tokens"], "reference_result_sha256": ref[pid]["result_sha256"]}
                         for pid in [json.loads(l)["prompt_id"] for l in picked]]}
    manifest["reference_total_output_tokens"] = sum(r["reference_output_tokens"] for r in manifest["rows"])
    (out / "bench_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "rows"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
