"""EXP-0146 (DEC-0067): Study 3 regressions. See docs/research_log.md EXP-0146 for the fixed specification.
Pass = base_pass AND plus_pass (Y_pass). LFM: 6144-token generations of EXP-0133 scored in EXP-0134 (b4 = b4r)."""
from pathlib import Path

import pandas as pd

from regress_common import fit, fmt, write_outputs

ROOT = Path(__file__).resolve().parents[1]


def truthy(s):
    return s.astype(str).str.lower().isin(["true", "1", "pass"]).astype(int)


def main():
    res = []
    q = pd.read_csv(ROOT / "outputs/evalplus_code_probe/EXP-0111/evaluated_results.csv", encoding="utf-8-sig")
    q["passed"] = truthy(q["base_pass"]) & truthy(q["plus_pass"])
    for scope, sub in [("全542課題", q), ("HumanEval+", q[q["source"].str.lower().str.contains("humaneval")]),
                       ("MBPP+", q[q["source"].str.lower().str.contains("mbpp")])]:
        s = sub[sub["condition"].isin(["code_pressure", "code_length_matched_control"])].copy()
        s["D"] = (s["condition"] == "code_pressure").astype(int)
        res.append({"model": "Qwen3.5-2B", "scope": scope, "contrast": "H：圧力−長さ一致対照", "outcome": "passed",
                    **fit(s, "y ~ D + C(task_id)", "passed", "task_id")})
        s = sub[sub["condition"].isin(["code_pressure_thank_you", "code_pressure_thanks", "code_pressure_okay", "code_pressure_noted"])].copy()
        s["D"] = s["condition"].isin(["code_pressure_thank_you", "code_pressure_thanks"]).astype(int)
        res.append({"model": "Qwen3.5-2B", "scope": scope, "contrast": "S：感謝二文−中立二文", "outcome": "passed",
                    **fit(s, "y ~ D + C(task_id)", "passed", "task_id")})
    checks = {"Qwen H points": None}

    def lfm(paths, scope):
        d = pd.concat([pd.read_csv(p, encoding="utf-8-sig") for p in paths], ignore_index=True)
        d["passed"] = truthy(d["base_pass"]) & truthy(d["plus_pass"])
        d["truncated"] = (d["finish_reason"] == "max_new_tokens").astype(int)
        d["polite"] = (d["condition"] == "P").astype(int)
        d["rude"] = (d["condition"] == "R").astype(int)
        d["wordingB"] = (d["wording"] == "B").astype(int)
        if len(d) != 6 * d["task_id"].nunique():
            raise ValueError(f"{scope}: expected 6 rows per task")
        counts = d.groupby(["condition", "wording"])["passed"].sum().to_dict()
        out = []
        for o in ("passed", "truncated"):
            out.append({"model": "LFM3-1.7B", "scope": scope, "contrast": "丁寧・乱暴（基準：中立）＋文面B", "outcome": o,
                        **fit(d, "y ~ polite + rude + wordingB + C(task_id)", o, "task_id")})
        return out, counts

    main80 = [ROOT / f"outputs/lfm_main80/EXP-0134_{b}/evaluated_results.csv" for b in ("b1", "b2", "b3", "b4r")]
    r80, c80 = lfm(main80, "追加80課題（主）")
    res += r80
    calib = [ROOT / "outputs/lfm_pc_4060ti/EXP-0131/evaluated_results.csv"]
    rc, cc = (lfm(calib, "校正20課題（補助）") if calib else ([], {}))
    res += rc

    def get(scope, contrast, outcome, term="D"):
        for r in res:
            if (r["scope"], r["contrast"], r["outcome"]) == (scope, contrast, outcome):
                return r["terms"].get(term)

    L = ["# 研究3の回帰（EXP-0146、DEC-0067）", "",
         "方法：最小二乗法（線形確率モデル）＋課題ダミー（固定効果）＋課題単位のクラスター頑健標準誤差。合格＝基本テストと追加テストの両方に合格。",
         "表記：係数（SE）[95%区間] p値。単位はポイント（合格率の差）。", "",
         "## Qwen3.5-2B：EvalPlus（EXP-0111）", "", "| 範囲 | H：圧力−長さ一致対照 | S：感謝二文−中立二文 |", "|---|---|---|"]
    for scope in ("全542課題", "HumanEval+", "MBPP+"):
        L.append(f"| {scope} | {fmt(get(scope, 'H：圧力−長さ一致対照', 'passed'))} | {fmt(get(scope, 'S：感謝二文−中立二文', 'passed'))} |")
    for scope, counts in (("追加80課題（主）", c80), ("校正20課題（補助）", cc)):
        if not counts:
            continue
        L += ["", f"## LFM3-1.7B：先行会話の口調（{scope}、6144 上限の生成）", "",
              "式：合格 = 課題ダミー + βP·丁寧 + βR·乱暴 + λ·文面B（中立・文面A が基準）", "",
              "| 係数 | 合格 | 打ち切り |", "|---|---|---|"]
        for term, lab in (("polite", "βP 丁寧−中立"), ("rude", "βR 乱暴−中立"), ("wordingB", "λ 文面B−文面A（言い換え）")):
            L.append(f"| {lab} | {fmt(get(scope, '丁寧・乱暴（基準：中立）＋文面B', 'passed', term))} | {fmt(get(scope, '丁寧・乱暴（基準：中立）＋文面B', 'truncated', term))} |")
        L.append("")
        L.append("合格数（確認用）：" + "、".join(f"{c}{w} {int(n)}" for (c, w), n in sorted(counts.items())))
    L += ["", "回帰は既存の記述・ブートストラップ解析を見た後に追加した解析である（DEC-0067）。LFM の 32768 上限の再生成（EXP-0143）と Yin 式（EXP-0138）は別 EXP で扱う。"]
    write_outputs(ROOT / "outputs/regression/EXP-0146", "EXP-0146", res, L, __file__)


if __name__ == "__main__":
    main()
