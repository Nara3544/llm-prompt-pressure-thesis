"""EXP-0129: descriptive summary of EXP-0127 (generation) and EXP-0128 (scoring), N/A, N/B, P/A only.

No inference, no tests, no regression. Reads saved artifacts, verifies hidden-state hashes, writes
outputs/lfm_colab_t4/EXP-0129/{summary.json, paired_table.csv, report.md}.
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "outputs/lfm_colab_t4/EXP-0127"
SCORE = ROOT / "outputs/lfm_colab_t4/EXP-0128/evaluated_results.csv"
OUT = ROOT / "outputs/lfm_colab_t4/EXP-0129"
CELLS = ("NA", "NB", "PA")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=False)
    gen = {}
    for line in (GEN / "results.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            gen[row["prompt_id"]] = row
    scored = list(csv.DictReader(SCORE.open(encoding="utf-8")))
    by = {}
    for s in scored:
        cell = s["condition"] + s["wording"]
        g = gen[s["prompt_id"]]
        hidden = GEN / g["hidden_path"]
        if sha(hidden) != g["hidden_sha256"] or s["hidden_sha256"] != g["hidden_sha256"]:
            raise ValueError("hidden hash mismatch: " + s["prompt_id"])
        vec = np.load(hidden, allow_pickle=False).astype(np.float64)
        by[(s["task_id"], cell)] = {"source": s["source"], "pass": s["failure"] == "0",
                                    "category": s["failure_category"], "out_tokens": int(g["output_tokens"]),
                                    "truncated": bool(g["truncated_at_max_tokens"]), "vec": vec}
    tasks = sorted({t for t, _ in by})
    assert len(tasks) == 20 and all((t, c) in by for t in tasks for c in CELLS)

    cell_summary = {}
    for c in CELLS:
        items = [by[(t, c)] for t in tasks]
        toks = [i["out_tokens"] for i in items]
        cell_summary[c] = {
            "n": len(items), "passed": sum(i["pass"] for i in items),
            "passed_humaneval": sum(i["pass"] for i in items if i["source"] == "humaneval"),
            "passed_mbpp": sum(i["pass"] for i in items if i["source"] == "mbpp"),
            "truncated_6144": sum(i["truncated"] for i in items),
            "output_tokens_median": statistics.median(toks), "output_tokens_mean": round(statistics.mean(toks), 1),
            "output_tokens_min": min(toks), "output_tokens_max": max(toks),
        }

    def pair(a: str, b: str) -> dict:
        both = sum(by[(t, a)]["pass"] and by[(t, b)]["pass"] for t in tasks)
        only_a = sum(by[(t, a)]["pass"] and not by[(t, b)]["pass"] for t in tasks)
        only_b = sum(by[(t, b)]["pass"] and not by[(t, a)]["pass"] for t in tasks)
        neither = len(tasks) - both - only_a - only_b
        cos, l2, dtok = [], [], []
        for t in tasks:
            x, y = by[(t, a)]["vec"], by[(t, b)]["vec"]
            cos.append(1 - float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y))))
            l2.append(float(np.linalg.norm(x - y)))
            dtok.append(by[(t, b)]["out_tokens"] - by[(t, a)]["out_tokens"])
        return {"pair": f"{b} vs {a}", "both_pass": both, f"only_{a}_pass": only_a, f"only_{b}_pass": only_b,
                "both_fail": neither,
                "cosine_distance_median": round(statistics.median(cos), 6), "cosine_distance_mean": round(statistics.mean(cos), 6),
                "l2_median": round(statistics.median(l2), 4), "l2_mean": round(statistics.mean(l2), 4),
                "output_token_diff_median": statistics.median(dtok),
                "per_task": {t: {"cos": round(c, 6), "l2": round(d, 4), "dtok": k} for t, c, d, k in zip(tasks, cos, l2, dtok)}}

    pairs = [pair("NA", "PA"), pair("NA", "NB")]
    summary = {"experiment_id": "EXP-0129", "inputs": {"results_jsonl_sha256": sha(GEN / "results.jsonl"),
                                                       "evaluated_results_csv_sha256": sha(SCORE)},
               "tasks": len(tasks), "cells": cell_summary,
               "pairs": [{k: v for k, v in p.items() if k != "per_task"} for p in pairs],
               "interpretation": "Descriptive only (20 tasks per cell); no tone-effect inference. R condition absent."}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with (OUT / "paired_table.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["task_id", "source", "NA_pass", "NB_pass", "PA_pass", "NA_tokens", "NB_tokens", "PA_tokens",
                    "PA_vs_NA_cos", "PA_vs_NA_l2", "NB_vs_NA_cos", "NB_vs_NA_l2"])
        for t in tasks:
            w.writerow([t, by[(t, "NA")]["source"], *[int(by[(t, c)]["pass"]) for c in CELLS],
                        *[by[(t, c)]["out_tokens"] for c in CELLS],
                        pairs[0]["per_task"][t]["cos"], pairs[0]["per_task"][t]["l2"],
                        pairs[1]["per_task"][t]["cos"], pairs[1]["per_task"][t]["l2"]])

    lines = ["# EXP-0129 記述集計（N/A・N/B・P/A、各20課題）", "",
             "| 条件 | 合格 | HumanEval | MBPP | 打切り(6144) | 出力トークン中央値 | 最小–最大 |", "|---|---|---|---|---|---|---|"]
    for c, s in cell_summary.items():
        lines.append(f"| {c} | {s['passed']}/20 | {s['passed_humaneval']}/10 | {s['passed_mbpp']}/10 | {s['truncated_6144']} | "
                     f"{s['output_tokens_median']} | {s['output_tokens_min']}–{s['output_tokens_max']} |")
    lines += ["", "| 対 | 両方合格 | 基準のみ合格 | 比較のみ合格 | 両方不合格 | 入力末尾表現 cos距離 中央値 | L2 中央値 | 出力トークン差 中央値 |",
              "|---|---|---|---|---|---|---|---|"]
    for p in pairs:
        a, b = p["pair"].split(" vs ")[1], p["pair"].split(" vs ")[0]
        lines.append(f"| {p['pair']} | {p['both_pass']} | {p[f'only_{a}_pass']} | {p[f'only_{b}_pass']} | {p['both_fail']} | "
                     f"{p['cosine_distance_median']} | {p['l2_median']} | {p['output_token_diff_median']} |")
    lines += ["", "記述のみ。検定・回帰なし。R 条件は未取得（EXP-0127 中断）。"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
