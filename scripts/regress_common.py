"""Shared helper for DEC-0067 regressions: OLS with task fixed effects and task-clustered robust SE."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def fit(d, formula, outcome, cluster="task"):
    """Return {term: coef/se/ci/p} for every non-fixed-effect term. y column is created from `outcome`."""
    d = d.copy()
    d["y"] = d[outcome].astype(float)
    if d["y"].isna().any():
        raise ValueError(f"missing outcome values in {outcome}")
    groups = pd.factorize(d[cluster])[0]
    res = smf.ols(formula, data=d).fit(cov_type="cluster", cov_kwds={"groups": groups}, use_t=True)
    out = {}
    for term in res.params.index:
        if term.startswith("C(") or term == "Intercept":
            continue
        coef, se = float(res.params[term]), float(res.bse[term])
        if not np.isfinite(se) or se < 1e-9:
            out[term] = {"coef": coef, "se": 0.0, "ci_low": coef, "ci_high": coef, "p": None}
            continue
        ci = res.conf_int().loc[term].tolist()
        out[term] = {"coef": coef, "se": se, "ci_low": float(ci[0]), "ci_high": float(ci[1]), "p": float(res.pvalues[term])}
    return {"n_obs": int(res.nobs), "n_clusters": int(len(set(groups))), "terms": out}


def fmt(t, scale=100.0, digits=1):
    """coef (SE) [CI] p. scale=100 shows proportions as percentage points."""
    if t is None:
        return "—"
    f = lambda v: f"{v * scale:+.{digits}f}"
    p = "—" if t["p"] is None else (f"{t['p']:.3f}" if t["p"] >= 0.001 else "<0.001")
    return f"{f(t['coef'])}（SE {t['se'] * scale:.{digits}f}）[{f(t['ci_low'])}, {f(t['ci_high'])}] p={p}"


def write_outputs(out, experiment_id, results, report_lines, script_path, extra_meta=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    flat = []
    for r in results:
        keys = {k: v for k, v in r.items() if k != "terms"}
        for term, t in r["terms"].items():
            flat.append(keys | {"term": term, **t})
    pd.DataFrame(flat).to_csv(out / "coefficients.csv", index=False, encoding="utf-8")
    meta = {"experiment_id": experiment_id, "decision": "DEC-0067",
            "method": "OLS (linear probability model for 0/1 outcomes), task fixed effects, task-clustered SE (t, G-1 df)",
            "script_sha256": hashlib.sha256(Path(script_path).read_bytes()).hexdigest(),
            "helper_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), **(extra_meta or {})}
    (out / "summary.json").write_text(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print("\n".join(report_lines))
    print("\nscript_sha256", meta["script_sha256"], "helper_sha256", meta["helper_sha256"])
