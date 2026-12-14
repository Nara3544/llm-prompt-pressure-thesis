"""EXP-0149 (DEC-0067, DEC-0068): Study 3 LFM regression on the 32768-token version.
EXP-0134 rows (6144-token generations of EXP-0133, b4 = b4r) with the 79 truncated rows replaced by their
32768-token re-generations scored in EXP-0148. Same formula as EXP-0146; the 6144 version is shown side by side."""
import json
from pathlib import Path

import pandas as pd

from regress_common import fit, fmt, write_outputs

ROOT = Path(__file__).resolve().parents[1]


def truthy(s):
    return s.astype(str).str.lower().isin(["true", "1", "pass"]).astype(int)


def prep(d):
    d = d.copy()
    d["passed"] = truthy(d["base_pass"]) & truthy(d["plus_pass"])
    d["truncated"] = (d["finish_reason"] == "max_new_tokens").astype(int)
    d["polite"] = (d["condition"] == "P").astype(int)
    d["rude"] = (d["condition"] == "R").astype(int)
    d["wordingB"] = (d["wording"] == "B").astype(int)
    if len(d) != 6 * d["task_id"].nunique() or d["prompt_id"].duplicated().any():
        raise ValueError("expected 6 unique rows per task")
    return d


def main():
    base = pd.concat([pd.read_csv(ROOT / f"outputs/lfm_main80/EXP-0134_{b}/evaluated_results.csv", encoding="utf-8-sig")
                      for b in ("b1", "b2", "b3", "b4r")], ignore_index=True)
    sel = json.loads((ROOT / "configs/lfm_truncation_rerun_v1/main80/selection_manifest.json").read_text(encoding="utf-8"))
    trunc_ids = {s["prompt_id"] for s in sel["selection"] if s["reason"] == "truncated_6144"}
    new = pd.concat([pd.read_csv(p, encoding="utf-8-sig") for p in sorted((ROOT / "outputs/lfm_truncation_rerun").glob("EXP-0148_s*/evaluated_results.csv"))],
                    ignore_index=True)
    if len(new) != 87 or set(trunc_ids) - set(new["prompt_id"]):
        raise ValueError("EXP-0148 rows incomplete")
    if set(base.loc[base["finish_reason"] == "max_new_tokens", "prompt_id"]) != trunc_ids:
        raise ValueError("truncated set differs from selection manifest")
    merged = pd.concat([base[~base["prompt_id"].isin(trunc_ids)], new[new["prompt_id"].isin(trunc_ids)]], ignore_index=True)
    merged = merged[base.columns]
    d6, d32 = prep(base), prep(merged)
    if d32["truncated"].sum() != 0:
        raise ValueError("32768 version still has truncated rows")
    res = []
    for label, d in (("6144 上限（EXP-0146 と同じ）", d6), ("32768 上限（打ち切り79件を置換）", d32)):
        res.append({"model": "LFM3-1.7B", "scope": label, "contrast": "丁寧・乱暴（基準：中立）＋文面B", "outcome": "passed",
                    **fit(d, "y ~ polite + rude + wordingB + C(task_id)", "passed", "task_id")})
    counts = {lab: d.groupby(["condition", "wording"])["passed"].sum().to_dict() for lab, d in (("6144", d6), ("32768", d32))}

    def get(scope, term):
        return next(r["terms"].get(term) for r in res if r["scope"] == scope)

    L = ["# 研究3 LFM の回帰：32768 上限版（EXP-0149、DEC-0067・DEC-0068）", "",
         "方法：最小二乗法（線形確率モデル）＋課題ダミー（固定効果）＋課題単位のクラスター頑健標準誤差。合格＝基本テストと追加テストの両方に合格。",
         "式：合格 = 課題ダミー + βP·丁寧 + βR·乱暴 + λ·文面B（中立・文面A が基準）。追加80課題×6条件＝480行。",
         "表記：係数（SE）[95%区間] p値。単位はポイント（合格率の差）。", "",
         "| 係数 | 6144 上限（元の事前計画） | 32768 上限（主に読む版） |", "|---|---|---|"]
    for term, lab in (("polite", "βP 丁寧−中立"), ("rude", "βR 乱暴−中立"), ("wordingB", "λ 文面B−文面A（言い換え）")):
        L.append(f"| {lab} | {fmt(get(res[0]['scope'], term))} | {fmt(get(res[1]['scope'], term))} |")
    L.append("")
    for lab in ("6144", "32768"):
        c = counts[lab]
        L.append(f"合格数（{lab}）：" + "、".join(f"{k[0]}{k[1]} {int(n)}" for k, n in sorted(c.items())) + f"（計 {int(sum(c.values()))}/480）")
    L += ["", "32768 版では打ち切りが0件のため、打ち切りを結果変数にした補助回帰は行わない。6144 版の結果は消さずに並べて示す（DEC-0068）。"]
    write_outputs(ROOT / "outputs/regression/EXP-0149", "EXP-0149", res, L, __file__)


if __name__ == "__main__":
    main()
