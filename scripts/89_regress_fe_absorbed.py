"""EXP-0157 (DEC-0071): re-run every DEC-0067 regression with the task fixed effects absorbed (within transformation).

DEC-0067 fitted OLS with task dummies C(task_id) as regressors and statsmodels' cluster-robust SE. Its small-sample
factor G/(G-1)*(N-1)/(N-K) then counts the G dummies in K, which inflates the SE (about sqrt(2) for a two-condition
contrast). Here y and every non-fixed-effect regressor are demeaned within task, OLS without intercept is fitted, and the
task-clustered SE uses K = number of non-fixed-effect regressors (as xtreg, fe vce(cluster) / reghdfe do when the fixed
effects are nested in the clusters). Coefficients are unchanged.

The original scripts (83-88) are loaded unchanged; only their estimation function is replaced and outputs are redirected
to outputs/regression/EXP-0157/<original EXP>/. A comparison of old and new SE/p is written to EXP-0157/comparison.*.
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "outputs/regression/EXP-0157"
sys.path.insert(0, str(SCRIPTS))


def within_fit(d, formula, outcome, cluster):
    d = d.copy()
    d["y"] = d[outcome].astype(float)
    if d["y"].isna().any():
        return None
    rhs = formula.split("~", 1)[1]
    terms = [t.strip() for t in rhs.split("+") if t.strip() and not t.strip().startswith("C(")]
    X = patsy.dmatrix(" + ".join(terms), d, return_type="dataframe").drop(columns="Intercept")
    groups = pd.factorize(d[cluster])[0]
    yd = d["y"] - d.groupby(groups)["y"].transform("mean")
    Xd = X - X.groupby(groups).transform("mean")
    res = sm.OLS(yd.to_numpy(), Xd).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    out = {}
    for term in X.columns:
        coef, se = float(res.params[term]), float(res.bse[term])
        if not np.isfinite(se) or se < 1e-9:
            out[term] = {"coef": coef, "se": 0.0, "ci_low": coef, "ci_high": coef, "p": None}
            continue
        ci = res.conf_int().loc[term].tolist()
        out[term] = {"coef": coef, "se": se, "ci_low": float(ci[0]), "ci_high": float(ci[1]), "p": float(res.pvalues[term])}
    return {"n_obs": int(res.nobs), "n_clusters": int(len(set(groups))), "terms": out}


import regress_common  # noqa: E402

_orig_write = regress_common.write_outputs
regress_common.fit = lambda d, formula, outcome, cluster="task": within_fit(d, formula, outcome, cluster)


def redirected_write(out, experiment_id, results, report_lines, script_path, extra_meta=None):
    lines = list(report_lines)
    lines[0] = lines[0] + "：DEC-0071 による再計算（EXP-0157、固定効果を吸収した推定）"
    meta = dict(extra_meta or {}, decision="DEC-0071 (recomputation of DEC-0067)", recomputed_in="EXP-0157",
                original_experiment=experiment_id,
                recompute_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    _orig_write(OUT / experiment_id, experiment_id, results, lines, script_path, meta)


regress_common.write_outputs = redirected_write


def load(name):
    spec = importlib.util.spec_from_file_location("m" + name[:2], SCRIPTS / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def flat_from_csv(path, exp):
    df = pd.read_csv(path)
    df["source_exp"] = exp
    return df


def compare(old, new, keys):
    m = old.merge(new, on=keys, suffixes=("_old", "_new"))
    if len(m) != len(old) or len(m) != len(new):
        raise SystemExit(f"row mismatch {len(old)} {len(new)} {len(m)}")
    if (m["coef_old"] - m["coef_new"]).abs().max() > 1e-9:
        raise SystemExit("coefficients changed")
    m["crosses0_old"] = (m["ci_low_old"] <= 0) & (m["ci_high_old"] >= 0)
    m["crosses0_new"] = (m["ci_low_new"] <= 0) & (m["ci_high_new"] >= 0)
    m["se_ratio"] = m["se_old"] / m["se_new"].replace(0, np.nan)
    return m


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m83 = load("83_regress_study1.py")
    m83.fit = lambda df, formula, outcome: within_fit(df, formula, outcome, "q")
    sys.argv = ["83", "--out", str((OUT / "EXP-0142").relative_to(ROOT))]
    m83.main()
    rp = OUT / "EXP-0142/report.md"
    rp.write_text(rp.read_text(encoding="utf-8").replace("（EXP-0142、DEC-0067）", "（EXP-0142、DEC-0067）：DEC-0071 による再計算（EXP-0157、固定効果を吸収した推定）", 1), encoding="utf-8")

    for name in ("84_regress_study2.py", "85_regress_study3.py", "86_regress_study3_32k.py", "87_yin_32k.py"):
        load(name).main()

    # EXP-0156 (LFM study 1, 32768 version): regression part only (its descriptives do not depend on the SE)
    m88 = load("88_study1_lfm_32k.py")
    m88.module = lambda name: m83 if name.startswith("83") else load(name)
    rows = m88.raw_rows()["32768"]
    df = pd.DataFrame([{"model": "LFM3-1.7B", "run": "32768", "q": r["task_id"], "condition": r["condition"],
                        "correct": int(m83.parse_choice(r.get("final_text") or "") == r["correct_option"]),
                        "margin": float("nan")} for r in rows])
    flat = []
    for res in m83.run_all(df):
        for term, t in res["terms"].items():
            flat.append({k: res[k] for k in ("model", "run", "spec", "source", "outcome", "n_obs", "n_clusters")} | {"term": term, **t})
    (OUT / "EXP-0156").mkdir(exist_ok=True)
    pd.DataFrame(flat).to_csv(OUT / "EXP-0156/coefficients.csv", index=False, encoding="utf-8")

    # comparison old vs new
    pairs = {"EXP-0142": ["model", "run", "spec", "source", "outcome", "term"],
             "EXP-0145": ["data", "model", "contrast", "outcome", "term"],
             "EXP-0146": ["model", "scope", "contrast", "outcome", "term"],
             "EXP-0149": ["model", "scope", "contrast", "outcome", "term"],
             "EXP-0154": ["model", "scope", "contrast", "outcome", "term"]}
    allc = []
    for exp, keys in pairs.items():
        old = pd.read_csv(ROOT / f"outputs/regression/{exp}/coefficients.csv")
        new = pd.read_csv(OUT / exp / "coefficients.csv")
        c = compare(old, new, keys)
        c.insert(0, "exp", exp)
        c["label"] = c[keys].astype(str).agg(" / ".join, axis=1)
        allc.append(c)
    old156 = pd.read_csv(ROOT / "outputs/study1_alignment/EXP-0156/coefficients.csv")
    old156 = old156[old156["run"].astype(str) == "32768"]
    new156 = pd.read_csv(OUT / "EXP-0156/coefficients.csv")
    old156["run"] = old156["run"].astype(str)
    new156["run"] = new156["run"].astype(str)
    k156 = ["model", "run", "spec", "source", "outcome", "term"]
    c = compare(old156, new156, k156)
    c.insert(0, "exp", "EXP-0156")
    c["label"] = c[k156].astype(str).agg(" / ".join, axis=1)
    allc.append(c)
    cmp_ = pd.concat(allc, ignore_index=True)
    cols = ["exp", "label", "coef_old", "se_old", "se_new", "se_ratio", "p_old", "p_new", "ci_low_new", "ci_high_new", "crosses0_old", "crosses0_new"]
    cmp_[cols].to_csv(OUT / "comparison.csv", index=False, encoding="utf-8")
    changed = cmp_[cmp_["crosses0_old"] != cmp_["crosses0_new"]]
    L = ["# EXP-0157：固定効果を吸収した推定による再計算（DEC-0071）", "",
         f"比較した係数：{len(cmp_)}。係数はすべて元と一致。SE の比（元/新）：中央値 {cmp_['se_ratio'].median():.3f}、範囲 {cmp_['se_ratio'].min():.3f}〜{cmp_['se_ratio'].max():.3f}（SE 0 の項を除く）。", "",
         f"## 95% 区間が0をまたぐかどうかが変わった項（{len(changed)}）", "",
         "| 元の EXP | 項 | 係数 | 元の SE / p | 新しい SE / p | 新しい 95% 区間 |", "|---|---|---|---|---|---|"]
    for _, r in changed.iterrows():
        p_old = "—" if pd.isna(r["p_old"]) else f"{r['p_old']:.3f}"
        p_new = "—" if pd.isna(r["p_new"]) else f"{r['p_new']:.4f}"
        L.append(f"| {r['exp']} | {r['label']} | {r['coef_old']:+.4f} | {r['se_old']:.4f} / {p_old} | {r['se_new']:.4f} / {p_new} | [{r['ci_low_new']:+.4f}, {r['ci_high_new']:+.4f}] |")
    L += ["", "係数の単位：正答・合格は割合（×100 でポイント）、マージンは対数確率差。"]
    (OUT / "comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("script_sha256", hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
