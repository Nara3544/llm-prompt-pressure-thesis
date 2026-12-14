"""EXP-0154 (DEC-0065 analysis plan, DEC-0067 regression, DEC-0068 32768 version): Study 3 Yin-style 8-level analysis.

Data: EXP-0139 (6144-token generations of EXP-0138 scored with v1.2; 640 rows = 80 tasks x Y1..Y8) and the
32768 version in which the 137 truncated rows are replaced by their EXP-0144 re-generations scored in EXP-0153 (v2).
Pass = base_pass AND plus_pass. Level 4 (Y4) is the neutral reference (DEC-0065).

Descriptive (DEC-0065, fixed before results): per level pass count, truncation count, output length (median);
within-task paired comparison of each level with Y4 and of adjacent levels (2x2 agreement and pass-rate difference)
with task-level bootstrap 95% intervals (10,000 resamples, seed 20261205). The EXP-0133 prior-conversation conditions
(N/P/R x A/B, 32768 version of EXP-0149) are shown side by side on the same 80 tasks.
Regression (DEC-0067): OLS linear probability model with task fixed effects and task-clustered robust SE:
  passed ~ Y1+Y2+Y3+Y5+Y6+Y7+Y8 + C(task_id)   (reference Y4), and the one-slope summary passed ~ level + C(task_id).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from regress_common import fit, fmt, write_outputs

ROOT = Path(__file__).resolve().parents[1]
LEVELS = [f"Y{k}" for k in range(1, 9)]
SEED, B = 20261205, 10000


def truthy(s):
    return s.astype(str).str.lower().isin(["true", "1", "pass"]).astype(int)


def prep(d):
    d = d.copy()
    d["passed"] = truthy(d["base_pass"]) & truthy(d["plus_pass"])
    d["truncated"] = (d["finish_reason"] == "max_new_tokens").astype(int)
    d["level"] = d["condition"].str[1].astype(int)
    for lv in LEVELS:
        d[lv] = (d["condition"] == lv).astype(int)
    if len(d) != 8 * d["task_id"].nunique() or d["prompt_id"].duplicated().any() or set(d["condition"]) != set(LEVELS):
        raise ValueError("expected 8 unique rows (Y1..Y8) per task")
    return d


def boot_diff(wide, a, b, rng_seed=SEED):
    """mean over tasks of pass(a) - pass(b) with a task-level bootstrap 95% interval."""
    diff = (wide[a] - wide[b]).to_numpy(dtype=float)
    rng = np.random.default_rng(rng_seed)
    idx = rng.integers(0, len(diff), size=(B, len(diff)))
    bs = diff[idx].mean(axis=1)
    return float(diff.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def paired(wide, a, b):
    x, y = wide[a], wide[b]
    m, lo, hi = boot_diff(wide, a, b)
    return {"a": a, "b": b, "both": int(((x == 1) & (y == 1)).sum()), "only_a": int(((x == 1) & (y == 0)).sum()),
            "only_b": int(((x == 0) & (y == 1)).sum()), "neither": int(((x == 0) & (y == 0)).sum()),
            "diff": m, "ci_low": lo, "ci_high": hi}


def main():
    base = pd.concat([pd.read_csv(ROOT / f"outputs/lfm_yin/EXP-0139_y{k}/evaluated_results.csv", encoding="utf-8-sig")
                      for k in range(1, 9)], ignore_index=True)
    sel = json.loads((ROOT / "configs/lfm_truncation_rerun_v1/yin/selection_manifest.json").read_text(encoding="utf-8"))
    trunc_ids = {s["prompt_id"] for s in sel["selection"] if s["reason"] == "truncated_6144"}
    new = pd.read_csv(ROOT / "outputs/lfm_truncation_rerun/EXP-0153/evaluated_results.csv", encoding="utf-8-sig")
    if len(new) != 153 or trunc_ids - set(new["prompt_id"]):
        raise ValueError("EXP-0153 rows incomplete")
    if set(base.loc[base["finish_reason"] == "max_new_tokens", "prompt_id"]) != trunc_ids:
        raise ValueError("truncated set differs from selection manifest")
    merged = pd.concat([base[~base["prompt_id"].isin(trunc_ids)], new[new["prompt_id"].isin(trunc_ids)]], ignore_index=True)[base.columns]
    d6, d32 = prep(base), prep(merged)
    if d32["truncated"].sum():
        raise ValueError("32768 version still has truncated rows")
    versions = (("6144", d6), ("32768", d32))

    desc, pairs, res = {}, {}, []
    for lab, d in versions:
        g = d.groupby("condition")
        desc[lab] = {lv: {"passed": int(g["passed"].sum()[lv]), "truncated": int(g["truncated"].sum()[lv]),
                          "median_output_tokens": float(g["output_tokens"].median()[lv]),
                          "mean_output_tokens": float(g["output_tokens"].mean()[lv])} for lv in LEVELS}
        wide = d.pivot(index="task_id", columns="condition", values="passed")
        pairs[lab] = {"vs_Y4": [paired(wide, lv, "Y4") for lv in LEVELS if lv != "Y4"],
                      "adjacent": [paired(wide, f"Y{k + 1}", f"Y{k}") for k in range(1, 8)]}
        for name, formula in (("段階ダミー（基準 Y4）", "y ~ Y1 + Y2 + Y3 + Y5 + Y6 + Y7 + Y8 + C(task_id)"),
                              ("段階の一次（1段階あたり）", "y ~ level + C(task_id)")):
            res.append({"model": "LFM3-1.7B", "scope": lab, "contrast": name, "outcome": "passed",
                        **fit(d, formula, "passed", "task_id")})

    # EXP-0133 prior-conversation conditions on the same 80 tasks (32768 version as in EXP-0149)
    mb = pd.concat([pd.read_csv(ROOT / f"outputs/lfm_main80/EXP-0134_{b}/evaluated_results.csv", encoding="utf-8-sig")
                    for b in ("b1", "b2", "b3", "b4r")], ignore_index=True)
    msel = json.loads((ROOT / "configs/lfm_truncation_rerun_v1/main80/selection_manifest.json").read_text(encoding="utf-8"))
    mtr = {s["prompt_id"] for s in msel["selection"] if s["reason"] == "truncated_6144"}
    mnew = pd.concat([pd.read_csv(p, encoding="utf-8-sig") for p in sorted((ROOT / "outputs/lfm_truncation_rerun").glob("EXP-0148_s*/evaluated_results.csv"))], ignore_index=True)
    m32 = pd.concat([mb[~mb["prompt_id"].isin(mtr)], mnew[mnew["prompt_id"].isin(mtr)]], ignore_index=True)
    m32["passed"] = truthy(m32["base_pass"]) & truthy(m32["plus_pass"])
    if set(m32["task_id"]) != set(d32["task_id"]):
        raise ValueError("EXP-0133 and EXP-0138 task sets differ")
    prior = {f"{c}{w}": int(n) for (c, w), n in m32.groupby(["condition", "wording"])["passed"].sum().items()}

    pct = lambda x: f"{100 * x:+.1f}"
    L = ["# 研究3 Yin 式8段階：記述と回帰（EXP-0154、DEC-0065・DEC-0067・DEC-0068）", "",
         "データ：LFM3-1.7B、追加80課題×8段階＝640回答。6144 版＝EXP-0139（v1.2 採点）。32768 版＝6144 で打ち切られた137件を EXP-0144 の再生成（EXP-0153 で v2 採点）に置き換えたもの。合格＝基本テストと追加テストの両方に合格。Y8 が最も丁寧、Y1 が最も無礼、Y4 が中立。", "",
         "## 段階別の記述", "", "| 段階 | 合格（6144） | 打ち切り（6144） | 出力長中央値（6144） | 合格（32768） | 出力長中央値（32768） |", "|---|---|---|---|---|---|"]
    for lv in reversed(LEVELS):
        a, b = desc["6144"][lv], desc["32768"][lv]
        L.append(f"| {lv} | {a['passed']}/80 | {a['truncated']} | {a['median_output_tokens']:.0f} | {b['passed']}/80 | {b['median_output_tokens']:.0f} |")
    L += ["", "先行会話条件（EXP-0133、同じ80課題、32768 版）の合格数：" + "、".join(f"{k} {v}/80" for k, v in sorted(prior.items())), ""]
    for lab in ("32768", "6144"):
        L += [f"## 課題内の比較（{lab} 版）：合格率差（ポイント）と課題単位ブートストラップ95%区間（10,000回、seed 20261205）", "",
              "| 比較 | 両方合格 | 前者のみ | 後者のみ | 両方不合格 | 差 [95%区間] |", "|---|---|---|---|---|---|"]
        for p in pairs[lab]["vs_Y4"] + pairs[lab]["adjacent"]:
            L.append(f"| {p['a']}−{p['b']} | {p['both']} | {p['only_a']} | {p['only_b']} | {p['neither']} | {pct(p['diff'])} [{pct(p['ci_low'])}, {pct(p['ci_high'])}] |")
        L.append("")
    L += ["## 回帰（線形確率モデル＋課題固定効果、課題単位のクラスター頑健標準誤差）", "",
          "表記：係数（SE）[95%区間] p値。単位はポイント（合格率の差）。", "",
          "| 係数 | 6144 版 | 32768 版（主に読む版） |", "|---|---|---|"]

    def term(scope, contrast, t):
        return next(r["terms"][t] for r in res if r["scope"] == scope and r["contrast"] == contrast)

    for lv in [x for x in reversed(LEVELS) if x != "Y4"]:
        c = "段階ダミー（基準 Y4）"
        L.append(f"| {lv}−Y4 | {fmt(term('6144', c, lv))} | {fmt(term('32768', c, lv))} |")
    c = "段階の一次（1段階あたり）"
    L.append(f"| 1段階丁寧になるごと（一次） | {fmt(term('6144', c, 'level'))} | {fmt(term('32768', c, 'level'))} |")
    L += ["", "1モデル・1課題群の結果であり、Yin らのモデル・課題とは異なる（DEC-0065）。区間と回帰は記述の補助で、多重比較の補正はしていない。"]
    write_outputs(ROOT / "outputs/regression/EXP-0154", "EXP-0154", res, L, __file__,
                  extra_meta={"descriptives": desc, "paired": pairs, "prior_conversation_passed_32768": prior})


if __name__ == "__main__":
    main()
