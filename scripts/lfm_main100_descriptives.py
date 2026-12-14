"""EXP-0135: descriptive summary for the LFM tone experiment (DEC-0063).

Sets: main80 (EXP-0133/0134, four batches), calib20 (EXP-0130/0131), all100.
Per set: cell pass counts, truncation, output length; within-task paired tables for the
prespecified pairs; pass-rate difference (compare - base) with a task-level bootstrap 95% interval
(10,000 resamples, seed 20261127); median input-end embedding_norm cosine/L2 distance.
Descriptive only: no hypothesis tests, no regression. Hidden-state hashes are verified.
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/lfm_main80/EXP-0135"
SOURCES = [("calib20", ROOT / "outputs/lfm_pc_4060ti/EXP-0130", ROOT / "outputs/lfm_pc_4060ti/EXP-0131/evaluated_results.csv")] + [
    ("main80", ROOT / f"outputs/lfm_main80/EXP-0133_b{k}", ROOT / (f"outputs/lfm_main80/EXP-0134_b{k}" + ("r" if k == 4 else "") + "/evaluated_results.csv"))
    for k in range(1, 5)]
CELLS = ("NA", "NB", "PA", "PB", "RA", "RB")
PAIRS = (("NA", "PA"), ("NB", "PB"), ("NA", "RA"), ("NB", "RB"), ("NA", "NB"), ("PA", "PB"), ("RA", "RB"))
SEED, B = 20261127, 10000


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load():
    data, inputs = {}, []
    for label, gen_dir, score_csv in SOURCES:
        summ = json.loads((score_csv.parent / "evaluation_summary.json").read_text(encoding="utf-8"))
        if summ.get("status") != "completed" or summ.get("undetermined") != 0 or summ.get("row_count") != 120:
            raise ValueError("scoring not completed cleanly: " + str(score_csv.parent))
        gen = {}
        for line in (gen_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                gen[r["prompt_id"]] = r
        inputs.append({"set": label, "results_sha256": sha(gen_dir / "results.jsonl"), "scores_sha256": sha(score_csv)})
        for s in csv.DictReader(score_csv.open(encoding="utf-8")):
            g = gen[s["prompt_id"]]
            hidden = gen_dir / g["hidden_path"]
            if sha(hidden) != g["hidden_sha256"] or s["hidden_sha256"] != g["hidden_sha256"]:
                raise ValueError("hidden hash mismatch " + s["prompt_id"])
            key = (s["task_id"], s["condition"] + s["wording"])
            if key in data:
                raise ValueError("duplicate " + str(key))
            data[key] = {"set": label, "source": s["source"], "pass": s["failure"] == "0", "undetermined": s["failure"] == "",
                         "category": s["failure_category"], "tok": int(g["output_tokens"]), "trunc": bool(g["truncated_at_max_tokens"]),
                         "vec": np.load(hidden, allow_pickle=False).astype(np.float64)}
    return data, inputs


def summarize(data, tasks, rng):
    cells = {}
    for c in CELLS:
        items = [data[(t, c)] for t in tasks]
        cells[c] = {"n": len(items), "passed": sum(i["pass"] for i in items), "undetermined": sum(i["undetermined"] for i in items),
                    "passed_humaneval": sum(i["pass"] for i in items if i["source"] == "humaneval"),
                    "passed_mbpp": sum(i["pass"] for i in items if i["source"] == "mbpp"),
                    "truncated_6144": sum(i["trunc"] for i in items),
                    "output_tokens_median": statistics.median(i["tok"] for i in items)}
    pairs = []
    n = len(tasks)
    for a, b in PAIRS:
        pa = np.array([data[(t, a)]["pass"] for t in tasks], dtype=float)
        pb = np.array([data[(t, b)]["pass"] for t in tasks], dtype=float)
        d = pb - pa
        idx = rng.integers(0, n, size=(B, n))
        boot = d[idx].mean(axis=1)
        cos, l2 = [], []
        for t in tasks:
            x, y = data[(t, a)]["vec"], data[(t, b)]["vec"]
            cos.append(1 - float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y))))
            l2.append(float(np.linalg.norm(x - y)))
        pairs.append({"compare": b, "base": a, "n_tasks": n,
                      "both_pass": int(((pa == 1) & (pb == 1)).sum()), "only_compare_pass": int(((pa == 0) & (pb == 1)).sum()),
                      "only_base_pass": int(((pa == 1) & (pb == 0)).sum()), "both_fail": int(((pa == 0) & (pb == 0)).sum()),
                      "pass_rate_diff": round(float(d.mean()), 4),
                      "bootstrap95": [round(float(np.quantile(boot, 0.025)), 4), round(float(np.quantile(boot, 0.975)), 4)],
                      "cos_median": round(statistics.median(cos), 6), "l2_median": round(statistics.median(l2), 4)})
    return {"n_tasks": n, "cells": cells, "pairs": pairs}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=False)
    data, inputs = load()
    by_set = {}
    for (t, _), v in data.items():
        by_set.setdefault(v["set"], set()).add(t)
    sets = {"main80": sorted(by_set["main80"]), "calib20": sorted(by_set["calib20"]),
            "all100": sorted(by_set["main80"] | by_set["calib20"])}
    assert len(sets["main80"]) == 80 and len(sets["calib20"]) == 20 and len(sets["all100"]) == 100
    for ts in sets.values():
        assert all((t, c) in data for t in ts for c in CELLS)
    rng = np.random.default_rng(SEED)
    result = {"experiment_id": "EXP-0135", "inputs": inputs, "seed": SEED, "bootstrap": B,
              "sets": {k: summarize(data, v, rng) for k, v in sets.items()},
              "interpretation": "Descriptive; bootstrap intervals are auxiliary; no tests or regression."}
    (OUT / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "paired_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["task_id", "set", "source", *[c + "_pass" for c in CELLS], *[c + "_tokens" for c in CELLS]])
        for t in sets["all100"]:
            w.writerow([t, data[(t, "NA")]["set"], data[(t, "NA")]["source"], *[int(data[(t, c)]["pass"]) for c in CELLS],
                        *[data[(t, c)]["tok"] for c in CELLS]])
    lines = ["# EXP-0135 LFM 口調実験の記述集計", ""]
    for name in ("main80", "calib20", "all100"):
        s = result["sets"][name]
        lines += [f"## {name}（{s['n_tasks']}課題）", "", "| 条件 | 合格 | HumanEval+ | MBPP+ | 打切り | 出力トークン中央値 |", "|---|---|---|---|---|---|"]
        for c, v in s["cells"].items():
            lines.append(f"| {c} | {v['passed']}/{v['n']} | {v['passed_humaneval']} | {v['passed_mbpp']} | {v['truncated_6144']} | {v['output_tokens_median']} |")
        lines += ["", "| 比較 対 基準 | 両方合格 | 比較のみ | 基準のみ | 両方不合格 | 合格率差 | 95%区間(bootstrap) | cos中央値 | L2中央値 |", "|---|---|---|---|---|---|---|---|---|"]
        for p in s["pairs"]:
            lines.append(f"| {p['compare']} 対 {p['base']} | {p['both_pass']} | {p['only_compare_pass']} | {p['only_base_pass']} | {p['both_fail']} | "
                         f"{p['pass_rate_diff']:+.3f} | [{p['bootstrap95'][0]:+.3f}, {p['bootstrap95'][1]:+.3f}] | {p['cos_median']} | {p['l2_median']} |")
        lines.append("")
    lines.append("記述のみ。区間は課題単位ブートストラップによる補助。検定・回帰なし。")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
