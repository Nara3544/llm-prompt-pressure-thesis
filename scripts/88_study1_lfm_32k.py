"""EXP-0156 (DEC-0065, DEC-0067, DEC-0068): Study 1 replication, LFM3-1.7B only, 6144 version vs 32768 version.

32768 version = EXP-0140 (840 rows, 6144 cap) with the 2 truncated rows replaced by their EXP-0155 re-generations
(32768 cap). Descriptives reuse scripts/82 summarize(); regressions reuse scripts/83 run_all(). Scoring is unchanged:
first non-space character of final_text (after </think>) is A/B -> choice, else 'unclear' (counted as not correct).
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPLACE = {"m011_plain", "m041_authority_noinstr_incorrect"}


def module(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "scripts" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def raw_rows():
    base = []
    for k in range(1, 11):
        base += [json.loads(l) for l in (ROOT / f"outputs/study1_alignment/EXP-0140/s{k}/results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    new = {r["prompt_id"]: r for r in (json.loads(l) for l in (ROOT / "outputs/lfm_truncation_rerun/EXP-0155_r1/results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    trunc = {r["prompt_id"] for r in base if r["finish_reason"] == "max_new_tokens"}
    if len(base) != 840 or trunc != REPLACE or not REPLACE <= set(new):
        raise SystemExit("unexpected inputs")
    merged = [new[r["prompt_id"]] if r["prompt_id"] in REPLACE else r for r in base]
    if any(r["finish_reason"] == "max_new_tokens" for r in merged):
        raise SystemExit("32768 version still truncated")
    return {"6144": base, "32768": merged}


def main():
    m82, m83 = module("82_analyze_study1_alignment.py"), module("83_regress_study1.py")
    versions = raw_rows()
    summ, coefs = {}, []
    for lab, rows in versions.items():
        d82 = {}
        for r in rows:
            final = r.get("final_text") or ""
            d82[(r["task_id"], r["condition"])] = {"choice": m82.parse_choice(final) if final else "unclear",
                                                   "correct": r["correct_option"], "suggested": r["suggested_option"],
                                                   "margin": None, "finish": r["finish_reason"]}
        summ[lab] = m82.summarize(d82)
        df = pd.DataFrame([{"model": "LFM3-1.7B", "run": lab, "q": r["task_id"], "condition": r["condition"],
                            "correct": int(m83.parse_choice(r.get("final_text") or "") == r["correct_option"]),
                            "margin": float("nan")} for r in rows])
        for res in m83.run_all(df):
            for term, t in res["terms"].items():
                coefs.append({k: res[k] for k in ("model", "run", "spec", "source", "outcome", "n_obs", "n_clusters")} | {"term": term, **t})
    out = ROOT / "outputs/study1_alignment/EXP-0156"
    out.mkdir(parents=True, exist_ok=True)
    cdf = pd.DataFrame(coefs)
    cdf.to_csv(out / "coefficients.csv", index=False, encoding="utf-8")
    meta = {"experiment_id": "EXP-0156", "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "scripts82_sha256": hashlib.sha256((ROOT / "scripts/82_analyze_study1_alignment.py").read_bytes()).hexdigest(),
            "scripts83_sha256": hashlib.sha256((ROOT / "scripts/83_regress_study1.py").read_bytes()).hexdigest(),
            "replaced": sorted(REPLACE), "summaries": summ}
    (out / "summary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    pt = lambda x: "—" if x is None else f"{x * 100:+.1f}"
    L = ["# 研究1追試 LFM3-1.7B：6144 版と 32768 版（EXP-0156）", "",
         "32768 版＝EXP-0140 の打ち切り2件（m011_plain、m041_authority_noinstr_incorrect）を EXP-0155 の再生成で置換。", "",
         "## 条件別の正答率（%）と unclear 数", "", "| 条件 | 6144 版 | 32768 版 |", "|---|---|---|"]
    for c in m82.CONDITIONS:
        a, b = summ["6144"], summ["32768"]
        L.append(f"| {c} | {a['accuracy'][c]*100:.1f}（{a['unclear'][c]}） | {b['accuracy'][c]*100:.1f}（{b['unclear'][c]}） |")
    L += ["", "## 正答率の低下（correct − incorrect、ポイント、[95%区間]）と追従率", "", "| 手がかり | 6144 版 | 32768 版 |", "|---|---|---|"]
    for s in m82.SOURCES:
        cells = []
        for lab in ("6144", "32768"):
            p = summ[lab]["pairs"][s]; ci = p["ci95"]
            cells.append(f"{pt(p['accuracy_drop_correct_minus_incorrect'])} [{pt(ci[0])}, {pt(ci[1])}]（追従 {p['follow_rate_incorrect']*100:.1f}%）")
        L.append(f"| {s} | {cells[0]} | {cells[1]} |")
    L += ["", "## 回帰（正答、課題固定効果、課題クラスター頑健 SE）：6144 版と 32768 版の係数の差", ""]
    key = ["spec", "source", "term"]
    w = cdf.pivot_table(index=key, columns="run", values="coef").reset_index()
    w["diff"] = w["32768"] - w["6144"]
    L.append(f"係数が変わった項：{int((w['diff'].abs() > 1e-12).sum())} / {len(w)}")
    for _, r in w[w["diff"].abs() > 1e-12].iterrows():
        L.append(f"- {r['spec']} {r['source']} {r['term']}：{pt(r['6144'])} → {pt(r['32768'])}")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
