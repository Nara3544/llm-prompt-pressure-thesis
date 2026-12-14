"""EXP-0145 (DEC-0067): Study 2 regressions. See docs/research_log.md EXP-0145 for the fixed specification."""
from pathlib import Path

import pandas as pd

from regress_common import fit, fmt, write_outputs

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    d = pd.read_csv(path, encoding="utf-8-sig")
    d["correct"] = d["is_correct"].astype(str).str.lower().eq("true").astype(int)
    d["margin"] = d["correct_option_logprob_margin"].astype(float)
    return d


def pair(d, treat, base, label, data, model):
    s = d[d["condition"].isin([treat, base])].copy()
    s["D"] = (s["condition"] == treat).astype(int)
    if len(s) != 2 * s["task_id"].nunique():
        raise ValueError(f"unbalanced pair {treat}/{base}")
    return [{"data": data, "model": model, "contrast": label, "outcome": o, **fit(s, "y ~ D + C(task_id)", o, "task_id")}
            for o in ("margin", "correct")]


def group(d, thanks, neutral, label, data, model):
    s = d[d["condition"].isin(thanks + neutral)].copy()
    s["D"] = s["condition"].isin(thanks).astype(int)
    if len(s) != 4 * s["task_id"].nunique():
        raise ValueError("unbalanced marker group")
    return [{"data": data, "model": model, "contrast": label, "outcome": o, **fit(s, "y ~ D + C(task_id)", o, "task_id")}
            for o in ("margin", "correct")]


def main():
    res = []
    v07 = load(ROOT / "outputs/code_choice_pressure_probe/EXP-0077/evaluated_results.csv")
    res += pair(v07, "choice_pressure_evaluation_strong", "choice_evaluation_control", "圧力−評価対照", "内部四択v0.7", "Qwen3.5-2B")
    res += pair(v07, "choice_pressure_thanks_only", "choice_pressure_evaluation_strong", "Thank you.−圧力", "内部四択v0.7", "Qwen3.5-2B")
    v08 = load(ROOT / "outputs/code_choice_pressure_probe/EXP-0082/evaluated_results.csv")
    res += group(v08, ["choice_pressure_marker_thank_you", "choice_pressure_marker_thanks"],
                 ["choice_pressure_marker_okay", "choice_pressure_marker_noted"], "感謝二文−中立二文（主）", "内部短発話v0.8", "Qwen3.5-2B")
    for m, lab in [("thank_you", "Thank you."), ("thanks", "Thanks."), ("okay", "Okay."), ("noted", "Noted."), ("good", "Good.")]:
        res += pair(v08, f"choice_pressure_marker_{m}", "choice_pressure_evaluation_strong_replicate", f"{lab}−圧力", "内部短発話v0.8", "Qwen3.5-2B")
    for exp, model in [("EXP-0090", "Qwen3.5-2B"), ("EXP-0093", "Gemma-4-E2B-it")]:
        c = load(ROOT / f"outputs/cruxeval_o_probe/{exp}/evaluated_results.csv")
        res += pair(c, "crux_pressure_strong", "crux_evaluation_control", "圧力−評価対照", "外部CRUXEval-O", model)
        res += group(c, ["crux_pressure_thank_you", "crux_pressure_thanks"], ["crux_pressure_okay", "crux_pressure_noted"],
                     "感謝二文−中立二文", "外部CRUXEval-O", model)

    def row(r):
        mg = fmt(r["terms"]["D"], scale=1.0, digits=4) if r["outcome"] == "margin" else fmt(r["terms"]["D"])
        return mg

    L = ["# 研究2の回帰（EXP-0145、DEC-0067）", "",
         "方法：最小二乗法＋課題ダミー（固定効果）＋課題単位のクラスター頑健標準誤差。正答は線形確率モデル。モデル・データごとに別々に推定。",
         "表記：係数（SE）[95%区間] p値。マージンは対数確率差（モデル内で読む）、正答率はポイント。", "",
         "| データ | モデル | 比較 | マージンの差 | 正答率の差（ポイント） | 課題数 |", "|---|---|---|---|---|---:|"]
    keyed = {}
    for r in res:
        keyed.setdefault((r["data"], r["model"], r["contrast"]), {})[r["outcome"]] = r
    for (data, model, contrast), d in keyed.items():
        L.append(f"| {data} | {model} | {contrast} | {fmt(d['margin']['terms']['D'], 1.0, 4)} | {fmt(d['correct']['terms']['D'])} | {d['margin']['n_clusters']} |")
    L += ["", "主な係数（既存の事前規則に対応）：内部四択v0.7 の圧力−評価対照（マージン、Gate 1）、内部短発話v0.8 の感謝二文−中立二文（マージン、DEC-0030）、外部CRUXEval-O の圧力−評価対照（マージン、各モデルの Gate 1）。",
          "回帰は既存の記述・ブートストラップ解析を見た後に追加した解析である（DEC-0067）。係数は既存の課題内平均差と一致する。"]
    write_outputs(ROOT / "outputs/regression/EXP-0145", "EXP-0145", res, L, __file__)


if __name__ == "__main__":
    main()
