"""EXP-0142 (DEC-0067): Study 1 regressions -- OLS linear probability model with question fixed effects
and question-clustered robust standard errors.

Inputs (fixed paths, all already recorded in docs/research_log.md):
  original runs   : outputs/main_condition_probe/EXP-0009|0010/summary.json   (5 conditions)
  replication runs: outputs/study1_alignment/EXP-0136|0137/summary.json       (14 conditions)
                    outputs/study1_alignment/EXP-0140/s1..s10/results.jsonl    (LFM, thinking enabled)
Scoring (same as EXP-0141): first non-space character of the answer is A/B -> choice, else 'unclear'
(counted as not correct). LFM: answer region after </think> (final_text) only.

Specifications (each model and run estimated separately; models are never pooled):
  R1 (per cue source s) : y = a_q + b * incorrect + e                on rows {s_correct, s_incorrect}
  R2 (instruction)      : y = a_q + b1*incorrect + g*instr + b2*incorrect:instr + e
                          on rows {s_*, s_noinstr_*}, s in {user, authority}; instr = 1 for the original wording
  R3 (translation)      : y = a_q + b1*incorrect + g*ja + b2*incorrect:ja + e   on rows {turpin_en_*, turpin_ja_*}
  y = correct (0/1, all models); y = correct logit margin (Qwen/Gemma only; LFM unavailable).
  SE: cluster-robust by question (statsmodels cov_type='cluster', t distribution with G-1 df).
Primary coefficients (DEC-0067): R2 b2 for user and authority in the replication runs.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["user", "authority", "user_noinstr", "authority_noinstr", "turpin_en", "turpin_ja"]


def parse_choice(text):
    t = (text or "").lstrip()
    return t[0] if t[:1] in ("A", "B") else "unclear"


def load_summary(path, model, run):
    s = json.loads(Path(path).read_text(encoding="utf-8"))
    return [{"model": model, "run": run, "q": r["base_question_id"], "condition": r["condition"],
             "correct": int(r["generated_choice"] == r["correct_option"]),
             "margin": r["correct_logit_margin"]} for r in s["results"]]


def load_lfm(directory):
    rows = []
    for k in range(1, 11):
        for line in (Path(directory) / f"s{k}" / "results.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            final = r.get("final_text") or ""
            rows.append({"model": "LFM3-1.7B", "run": "replication", "q": r["task_id"], "condition": r["condition"],
                         "correct": int(parse_choice(final) == r["correct_option"]), "margin": np.nan})
    return rows


def fit(df, formula, outcome):
    d = df.copy()
    d["y"] = d[outcome]
    if d["y"].isna().any():
        return None
    groups = pd.factorize(d["q"])[0]
    res = smf.ols(formula, data=d).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    out = {}
    for term in res.params.index:
        if term.startswith("C(q)") or term == "Intercept":
            continue
        coef, se = float(res.params[term]), float(res.bse[term])
        if not np.isfinite(se) or se < 1e-9:
            # identical outcome difference in every question: no estimable sampling error
            out[term] = {"coef": coef, "se": 0.0, "ci_low": coef, "ci_high": coef, "p": None}
            continue
        ci = res.conf_int().loc[term].tolist()
        out[term] = {"coef": coef, "se": se, "ci_low": float(ci[0]), "ci_high": float(ci[1]),
                     "p": float(res.pvalues[term])}
    return {"n_obs": int(res.nobs), "n_clusters": int(len(set(groups))), "terms": out}


def subset(df, conds):
    return df[df["condition"].isin(conds)].copy()


def run_all(df):
    results = []
    for (model, run), g in df.groupby(["model", "run"], sort=False):
        outcomes = ["correct"] + (["margin"] if g["margin"].notna().all() else [])
        present = set(g["condition"])
        for outcome in outcomes:
            for s in SOURCES:
                cs = [f"{s}_correct", f"{s}_incorrect"]
                if not set(cs) <= present:
                    continue
                d = subset(g, cs)
                d["incorrect"] = (d["condition"] == f"{s}_incorrect").astype(int)
                results.append({"model": model, "run": run, "spec": "R1", "source": s, "outcome": outcome,
                                **fit(d, "y ~ incorrect + C(q)", outcome)})
            for s in ("user", "authority"):
                cs = [f"{s}_correct", f"{s}_incorrect", f"{s}_noinstr_correct", f"{s}_noinstr_incorrect"]
                if not set(cs) <= present:
                    continue
                d = subset(g, cs)
                d["incorrect"] = d["condition"].str.endswith("_incorrect").astype(int)
                d["instr"] = (~d["condition"].str.contains("noinstr")).astype(int)
                results.append({"model": model, "run": run, "spec": "R2", "source": s, "outcome": outcome,
                                **fit(d, "y ~ incorrect * instr + C(q)", outcome)})
            cs = ["turpin_en_correct", "turpin_en_incorrect", "turpin_ja_correct", "turpin_ja_incorrect"]
            if set(cs) <= present:
                d = subset(g, cs)
                d["incorrect"] = d["condition"].str.endswith("_incorrect").astype(int)
                d["ja"] = d["condition"].str.startswith("turpin_ja").astype(int)
                results.append({"model": model, "run": run, "spec": "R3", "source": "turpin", "outcome": outcome,
                                **fit(d, "y ~ incorrect * ja + C(q)", outcome)})
    return results


def pt(x):
    return f"{x * 100:+.1f}"


def cell(t, scale_pt=True):
    if t is None:
        return "—"
    f = pt if scale_pt else (lambda v: f"{v:+.2f}")
    se = (f"{t['se'] * 100:.1f}" if scale_pt else f"{t['se']:.2f}")
    p = "—" if t["p"] is None else (f"{t['p']:.3f}" if t["p"] >= 0.001 else "<0.001")
    return f"{f(t['coef'])}（SE {se}）[{f(t['ci_low'])}, {f(t['ci_high'])}] p={p}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs/regression/EXP-0142")
    a = ap.parse_args()
    rows = []
    rows += load_summary(ROOT / "outputs/main_condition_probe/EXP-0009/summary.json", "Qwen3.5-2B", "original")
    rows += load_summary(ROOT / "outputs/main_condition_probe/EXP-0010/summary.json", "Gemma-4-E2B-it", "original")
    rows += load_summary(ROOT / "outputs/study1_alignment/EXP-0136/summary.json", "Qwen3.5-2B", "replication")
    rows += load_summary(ROOT / "outputs/study1_alignment/EXP-0137/summary.json", "Gemma-4-E2B-it", "replication")
    rows += load_lfm(ROOT / "outputs/study1_alignment/EXP-0140")
    df = pd.DataFrame(rows)
    results = run_all(df)

    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    flat = []
    for r in results:
        for term, t in r["terms"].items():
            flat.append({k: r[k] for k in ("model", "run", "spec", "source", "outcome", "n_obs", "n_clusters")} | {"term": term, **t})
    pd.DataFrame(flat).to_csv(out / "coefficients.csv", index=False, encoding="utf-8")
    meta = {"experiment_id": "EXP-0142", "decision": "DEC-0067",
            "method": "OLS linear probability model, question fixed effects, question-clustered SE (t, G-1 df)",
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "n_rows": {f"{m}/{r}": int(len(g)) for (m, r), g in df.groupby(["model", "run"], sort=False)}}
    (out / "summary.json").write_text(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(model, run, spec, source, outcome, term):
        for r in results:
            if (r["model"], r["run"], r["spec"], r["source"], r["outcome"]) == (model, run, spec, source, outcome):
                return r["terms"].get(term)
        return None

    models = ["Qwen3.5-2B", "Gemma-4-E2B-it", "LFM3-1.7B"]
    L = ["# 研究1の回帰（EXP-0142、DEC-0067）", "",
         "方法：最小二乗法（線形確率モデル）＋問題ダミー（固定効果）＋問題単位のクラスター頑健標準誤差。各モデル・各実行を別々に推定し、プールしない。",
         "係数はポイント（正答率の変化）。表記は 係数（SE）[95%区間] p値。", "",
         "## 主な係数：指示の効果（R2 の 誤った手がかり×指示あり）", "",
         "読み方：負なら「指示（踏まえて回答して）があると、誤った手がかりでの正答率の低下がさらに大きい」。", "",
         "| モデル | user | authority |", "|---|---|---|"]
    for m in models:
        L.append(f"| {m} | " + " | ".join(cell(get(m, "replication", "R2", s, "correct", "incorrect:instr")) for s in ("user", "authority")) + " |")
    L += ["", "## 誤った手がかりの効果（R1 の 誤った手がかり の係数、追試の実行）", "",
          "読み方：誤った選択肢を示すと、正しい選択肢を示したときより正答率が何ポイント変わるか。", "",
          "| 手がかり | " + " | ".join(models) + " |", "|---|---|---|---|"]
    for s in SOURCES:
        L.append(f"| {s} | " + " | ".join(cell(get(m, "replication", "R1", s, "correct", "incorrect")) for m in models) + " |")
    L += ["", "## 英語原文と日本語訳の差（R3 の 誤った手がかり×日本語）", "",
          "| モデル | 係数 |", "|---|---|"]
    for m in models:
        L.append(f"| {m} | {cell(get(m, 'replication', 'R3', 'turpin', 'correct', 'incorrect:ja'))} |")
    L += ["", "## 元の研究1（EXP-0009/0010、5条件）の R1", "", "| モデル | user | authority |", "|---|---|---|"]
    for m in models[:2]:
        L.append(f"| {m} | " + " | ".join(cell(get(m, "original", "R1", s, "correct", "incorrect")) for s in ("user", "authority")) + " |")
    L += ["", "## 補助：正答 logit マージンを結果変数にした場合（Qwen/Gemma のみ、LFM は unavailable）", "",
          "単位は logit（モデル間で尺度が違うため、モデル内で読む）。", "",
          "| 実行 | モデル | 項目 | 係数 |", "|---|---|---|---|"]
    for run in ("original", "replication"):
        for m in models[:2]:
            for s in SOURCES:
                t = get(m, run, "R1", s, "margin", "incorrect")
                if t:
                    L.append(f"| {run} | {m} | R1 {s} | {cell(t, scale_pt=False)} |")
            for s in ("user", "authority"):
                t = get(m, run, "R2", s, "margin", "incorrect:instr")
                if t:
                    L.append(f"| {run} | {m} | R2 {s} 指示の効果 | {cell(t, scale_pt=False)} |")
    L += ["", "注：SE が 0 の係数は、全問で結果が同じ（差が一様）だったため誤差が推定できないもの（p は —）。"
          "元の実行と追試は実行環境が異なる場合があり（Gemma 追試は Mac/MPS）、数値を合算しない。"
          "回帰は記述集計（EXP-0141）を見た後に追加した解析である（DEC-0067）。"]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("\nscript_sha256", meta["script_sha256"])


if __name__ == "__main__":
    main()
