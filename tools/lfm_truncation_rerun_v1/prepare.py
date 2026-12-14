"""Build the truncation re-generation input/config for one source experiment (DEC-0068).

Selection (fixed before any re-generation):
  - every prompt whose original result ended with finish_reason == "max_new_tokens" (6144 cap), and
  - determinism check rows: in each source batch, the EOS-terminated prompt with the largest and the one with
    the smallest output_tokens (ties broken by prompt_id).
Input lines are copied byte-for-byte from the original inputs files. Config = original batch config with only
generation.max_new_tokens, model.context_limit, inputs_sha256, expected_tasks and expected_prompts changed.

usage: prepare.py --name main80 --batches b1 b2 b3 b4 --inputs-dir configs/lfm_main80_v1
                  --results-dir outputs/lfm_main80 --results-prefix EXP-0133_ --out configs/lfm_truncation_rerun_v1/main80
"""
import argparse
import hashlib
import json
from pathlib import Path

MAX_NEW, CONTEXT, LIMIT = 32768, 36864, 120


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--batches", nargs="+", required=True)
    ap.add_argument("--inputs-dir", required=True)
    ap.add_argument("--results-dir", required=True)
    ap.add_argument("--results-prefix", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    selected_lines, selection, base_config = [], [], None
    for b in a.batches:
        lines = Path(a.inputs_dir, f"inputs_{b}.jsonl").read_bytes().split(b"\n")
        by_id = {json.loads(l)["prompt_id"]: l for l in lines if l.strip()}
        cfg = json.loads(Path(a.inputs_dir, f"config_{b}.json").read_text(encoding="utf-8"))
        if base_config is None:
            base_config = cfg
        results = [json.loads(l) for l in Path(a.results_dir, f"{a.results_prefix}{b}", "results.jsonl").read_text(encoding="utf-8").splitlines()]
        if len(results) != len(by_id):
            raise SystemExit(f"{b}: results incomplete ({len(results)}/{len(by_id)})")
        trunc = [r for r in results if r["finish_reason"] == "max_new_tokens"]
        eos = sorted((r for r in results if r["finish_reason"] == "eos"), key=lambda r: (r["output_tokens"], r["prompt_id"]))
        checks = [eos[-1], eos[0]] if len(eos) >= 2 else eos
        for r, why in [(r, "truncated_6144") for r in trunc] + [(r, "determinism_check_eos") for r in checks]:
            selected_lines.append(by_id[r["prompt_id"]])
            selection.append({"prompt_id": r["prompt_id"], "task_id": r["task_id"], "condition": r["condition"],
                              "source_batch": b, "reason": why, "original_output_tokens": r["output_tokens"],
                              "original_result_sha256": r["result_sha256"]})
    chunks = [selected_lines[i:i + LIMIT] for i in range(0, len(selected_lines), LIMIT)]
    manifest = {"name": a.name, "max_new_tokens": MAX_NEW, "context_limit": CONTEXT, "selection": selection, "runs": {}}
    for k, chunk in enumerate(chunks, 1):
        ip = out / f"inputs_r{k}.jsonl"
        ip.write_bytes(b"\n".join(chunk) + b"\n")
        rows = [json.loads(l) for l in chunk]
        cfg = json.loads(json.dumps(base_config))
        cfg["generation"]["max_new_tokens"] = MAX_NEW
        cfg["model"]["context_limit"] = CONTEXT
        cfg["inputs_sha256"] = sha(ip)
        cfg["expected_prompts"] = len(rows)
        cfg["expected_tasks"] = len({r["task_id"] for r in rows})
        cp = out / f"config_r{k}.json"
        cp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest["runs"][f"r{k}"] = {"inputs_sha256": sha(ip), "config_sha256": sha(cp), "prompts": len(rows),
                                     "tasks": cfg["expected_tasks"]}
    (out / "selection_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    n_t = sum(s["reason"] == "truncated_6144" for s in selection)
    print(json.dumps({"truncated": n_t, "checks": len(selection) - n_t, "runs": manifest["runs"]}, indent=2))


if __name__ == "__main__":
    main()
