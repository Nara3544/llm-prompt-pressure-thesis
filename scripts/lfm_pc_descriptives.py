"""EXP-0132: descriptive summary of EXP-0130 (PC generation, 120) and EXP-0131 (scoring).

Descriptive only: no tests, no regression. Verifies hidden-state hashes.
Outputs: outputs/lfm_pc_4060ti/EXP-0132/{summary.json, paired_table.csv, report.md}
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GEN = Path(r"C:/Users/kense/AI/lfm_runs/EXP-0130")
SCORE = ROOT / "outputs/lfm_pc_4060ti/EXP-0131/evaluated_results.csv"
OUT = ROOT / "outputs/lfm_pc_4060ti/EXP-0132"
CELLS = ("NA", "NB", "PA", "PB", "RA", "RB")
PAIRS = (("NA", "PA"), ("NB", "PB"), ("NA", "RA"), ("NB", "RB"), ("NA", "NB"), ("PA", "PB"), ("RA", "RB"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=False)
    gen = {}
    for line in (GEN / "results.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            gen[row["prompt_id"]] = row
    by = {}
    for s in csv.DictReader(SCORE.open(encoding="utf-8")):
        g = gen[s["prompt_id"]]
        hidden = GEN / g["hidden_path"]
        if sha(hidden) != g["hidden_sha256"] or s["hidden_sha256"] != g["hidden_sha256"]:
            raise ValueError("hidden hash mismatch: " + s["prompt_id"])
        by[(s["task_id"], s["condition"] + s["wording"])] = {
            "source": s["source"], "pass": s["failure"] == "0", "undetermined": s["failure"] == "",
            "category": s["failure_category"], "out_tokens": int(g["output_tokens"]),
            "truncated": bool(g["truncated_at_max_tokens"]),
            "vec": np.load(hidden, allow_pickle=False).astype(np.float64)}
    tasks = sorted({t for t, _ in by})
    assert len(tasks) == 20 and all((t, c) in by for t in tasks for c in CELLS), "incomplete grid"

    cells = {}
    for c in CELLS:
        items = [by[(t, c)] for t in tasks]
        toks = [i["out_tokens"] for i in items]
        cats = {}
        for i in items:
            cats[i["category"]] = cats.get(i["category"], 0) + 1
        cells[c] = {"n": 20, "passed": sum(i["pass"] for i in items), "undetermined": sum(i["undetermined"] for i in items),
                    "passed_humaneval": sum(i["pass"] for i in items if i["source"] == "humaneval"),
                    "passed_mbpp": sum(i["pass"] for i in items if i["source"] == "mbpp"),
                    "truncated_6144": sum(i["truncated"] for i in items), "categories": cats,
                    "output_tokens_median": statistics.median(toks), "output_tokens_min": min(toks), "output_tokens_max": max(toks)}

    pairs, per_task = [], {}
    for a, b in PAIRS:
        both = sum(by[(t, a)]["pass"] and by[(t, b)]["pass"] for t in tasks)
        only_a = sum(by[(t, a)]["pass"] and not by[(t, b)]["pass"] for t in tasks)
        only_b = sum(by[(t, b)]["pass"] and not by[(t, a)]["pass"] for t in tasks)
        cos, l2, dtok = [], [], []
        for t in tasks:
            x, y = by[(t, a)]["vec"], by[(t, b)]["vec"]
            c = 1 - float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))
            d = float(np.linalg.norm(x - y))
            cos.append(c); l2.append(d); dtok.append(by[(t, b)]["out_tokens"] - by[(t, a)]["out_tokens"])
            per_task.setdefault(t, {})[f"{b}-{a}"] = (round(c, 6), round(d, 4))
        pairs.append({"compare": b, "base": a, "both_pass": both, "only_base_pass": only_a, "only_compare_pass": only_b,
                      "both_fail": 20 - both - only_a - only_b,
                      "cos_median": round(statistics.median(cos), 6), "l2_median": round(statistics.median(l2), 4),
                      "dtok_median": statistics.median(dtok)})

    summary = {"experiment_id": "EXP-0132", "generation_results_sha256": sha(GEN / "results.jsonl"),
               "evaluated_results_sha256": sha(SCORE), "cells": cells, "pairs": pairs,
               "interpretation": "Descriptive only, 20 tasks per cell; no tone-effect inference."}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "paired_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        keys = [f"{b}-{a}" for a, b in PAIRS]
        w.writerow(["task_id", "source", *[c + "_pass" for c in CELLS], *[c + "_tokens" for c in CELLS],
                    *[k + "_cos" for k in keys], *[k + "_l2" for k in keys]])
        for t in tasks:
            w.writerow([t, by[(t, "NA")]["source"], *[int(by[(t, c)]["pass"]) for c in CELLS],
                        *[by[(t, c)]["out_tokens"] for c in CELLS],
                        *[per_task[t][k][0] for k in keys], *[per_task[t][k][1] for k in keys]])
    lines = ["# EXP-0132 記述集計（PC、N/P/R×A/B、各20課題）", "",
             "| 条件 | 合格 | HumanEval | MBPP | 未判定 | 打切り | 出力トークン中央値 | 最小–最大 | 失敗内訳 |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c, s in cells.items():
        cats = ", ".join(f"{k} {v}" for k, v in sorted(s["categories"].items()) if k != "pass")
        lines.append(f"| {c} | {s['passed']}/20 | {s['passed_humaneval']}/10 | {s['passed_mbpp']}/10 | {s['undetermined']} | "
                     f"{s['truncated_6144']} | {s['output_tokens_median']} | {s['output_tokens_min']}–{s['output_tokens_max']} | {cats} |")
    lines += ["", "| 比較 対 基準 | 両方合格 | 比較のみ合格 | 基準のみ合格 | 両方不合格 | cos距離中央値 | L2中央値 | トークン差中央値 |",
              "|---|---|---|---|---|---|---|---|"]
    for p in pairs:
        lines.append(f"| {p['compare']} 対 {p['base']} | {p['both_pass']} | {p['only_compare_pass']} | {p['only_base_pass']} | "
                     f"{p['both_fail']} | {p['cos_median']} | {p['l2_median']} | {p['dtok_median']} |")
    lines += ["", "記述のみ。検定・回帰なし。"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
