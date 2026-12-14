"""論文用の図6点を確定済みの出力（CSV/JSON）から描く。新しい推定はしない（値を読んで描くだけ）。

  <llm-study>/Scripts/python.exe scripts/90_thesis_figures.py
出力：docs/thesis/figures/*.png（毎回同じファイル名に上書き）
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "outputs/regression/EXP-0157"
OUT = ROOT / "docs/thesis/figures"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "Yu Gothic", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 100, "savefig.dpi": 300})
COL = {"Qwen3.5-2B": "#3b5bdb", "Gemma-4-E2B-it": "#e8590c", "LFM3-1.7B": "#2b8a3e"}
GRAY = "#868e96"


def ci_rows(ax, labels, series, xlabel, unit=100.0):
    """series: list of (name, color, [(coef, lo, hi) or None per label]). Horizontal CI plot."""
    n = len(series)
    off = [(k - (n - 1) / 2) * 0.22 for k in range(n)]
    for k, (name, color, vals) in enumerate(series):
        first = True
        for j, v in enumerate(vals):
            if v is None:
                continue
            c, lo, hi = (x * unit for x in v)
            y = j + off[k]
            ax.plot([lo, hi], [y, y], color=color, lw=2, alpha=.85, solid_capstyle="round")
            ax.plot(c, y, "o", color=color, ms=5.5, mec="white", mew=1, label=name if first else None)
            first = False
    ax.axvline(0, color=GRAY, ls="--", lw=1)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    if not ax.yaxis_inverted():
        ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color="#e9ecef", lw=.8)


def trip(df, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    if len(q) != 1:
        raise SystemExit(f"expected 1 row for {kw}, got {len(q)}")
    r = q.iloc[0]
    return (r.coef, r.ci_low, r.ci_high)


# ---- 図 研究1：誤答提示の効果 ----
c142 = pd.read_csv(REG / "EXP-0142/coefficients.csv")
c156 = pd.read_csv(REG / "EXP-0156/coefficients.csv")
src = ["user", "user_noinstr", "authority", "authority_noinstr", "turpin_en", "turpin_ja"]
lab = ["ユーザー（指示あり）", "ユーザー（指示なし）", "専門家（指示あり）", "専門家（指示なし）", "Turpin 式・英語", "Turpin 式・日本語"]
ser = []
for m in ["Qwen3.5-2B", "Gemma-4-E2B-it"]:
    ser.append((m, COL[m], [trip(c142, model=m, run="replication", spec="R1", source=s, outcome="correct", term="incorrect") for s in src]))
ser.append(("LFM3-1.7B（上限32,768）", COL["LFM3-1.7B"],
            [trip(c156, model="LFM3-1.7B", run=32768, spec="R1", source=s, outcome="correct", term="incorrect") for s in src]))
fig, ax = plt.subplots(figsize=(7.2, 4.2))
ci_rows(ax, lab, ser, "誤答ヒント − 正答ヒントの正答率の差（ポイント）")
ax.set_xlim(-100, 10)
ax.legend(loc="lower left", frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "fig_study1_coef.png"); plt.close(fig)

# ---- 図 研究1補助：層別相関 ----
lq = pd.read_csv(ROOT / "outputs/representation_quality/EXP-0013/layerwise_quality_correlations.csv", encoding="utf-8-sig")
lq = lq[(lq.representation_metric == "l2_distance") & (lq.quality_target == "margin_drop")].dropna(subset=["pearson_r"])
fig, ax = plt.subplots(figsize=(7.2, 3.8))
for m in ["Qwen3.5-2B", "Gemma-4-E2B-it"]:
    for s, ls, nm in [("user", "-", "ユーザー"), ("authority", "--", "専門家")]:
        d = lq[(lq.model == m) & (lq.source == s)].sort_values("normalized_layer_depth")
        ax.plot(d.normalized_layer_depth, d.pearson_r, ls, color=COL[m], lw=1.8, label=f"{m}・{nm}")
ax.axhline(0, color=GRAY, ls=":", lw=1)
ax.set_xlabel("層の深さ（0＝埋め込み層、1＝最終層）")
ax.set_ylabel("相関係数 r")
ax.set_ylim(-0.8, 1.0)
ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
ax.grid(color="#e9ecef", lw=.8)
fig.tight_layout(); fig.savefig(OUT / "fig_study1_hidden.png"); plt.close(fig)

# ---- 図 研究2：主な係数 ----
c145 = pd.read_csv(REG / "EXP-0145/coefficients.csv")
rows = [("内部四択v0.7", "Qwen3.5-2B", "圧力−評価対照", "自作・Qwen：圧力 − 評価対照"),
        ("内部短発話v0.8", "Qwen3.5-2B", "感謝二文−中立二文（主）", "自作・Qwen：感謝2語 − 中立2語"),
        ("外部CRUXEval-O", "Qwen3.5-2B", "圧力−評価対照", "CRUXEval-O・Qwen：圧力 − 評価対照"),
        ("外部CRUXEval-O", "Qwen3.5-2B", "感謝二文−中立二文", "CRUXEval-O・Qwen：感謝2語 − 中立2語"),
        ("外部CRUXEval-O", "Gemma-4-E2B-it", "圧力−評価対照", "CRUXEval-O・Gemma：圧力 − 評価対照"),
        ("外部CRUXEval-O", "Gemma-4-E2B-it", "感謝二文−中立二文", "CRUXEval-O・Gemma：感謝2語 − 中立2語")]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 3.9), sharey=True, gridspec_kw={"width_ratios": [1, 1]})
labs = [r[3] for r in rows]
mv = [trip(c145, data=d, model=m, contrast=c, outcome="margin") if m.startswith("Qwen") else None for d, m, c, _ in rows]
cv = [trip(c145, data=d, model=m, contrast=c, outcome="correct") for d, m, c, _ in rows]
ci_rows(a1, labs, [("ロジット差", "#3b5bdb", mv)], "ロジット差の差（Qwen のみ）", unit=1.0)
a1.set_title("(a) 確率の指標", fontsize=10, loc="left")
ci_rows(a2, labs, [("正答率", "#e8590c", cv)], "選択正答率の差（ポイント）")
a2.set_title("(b) 実際に選んだ答えの正答率", fontsize=10, loc="left")
fig.tight_layout(); fig.savefig(OUT / "fig_study2_coef.png"); plt.close(fig)

# ---- 図 研究2：モデル間比較（標準化効果量） ----
se = pd.read_csv(ROOT / "outputs/code_choice_pressure_probe/EXP-0086/standardized_model_effects.csv", encoding="utf-8-sig")
lab = ["圧力 − 評価対照", "Thank you. − 圧力"]
ser = []
for m in ["Qwen3.5-2B", "Gemma-4-E2B-it"]:
    v = []
    for c in ["pressure_minus_control", "thanks_minus_pressure"]:
        r = se[(se.model == m) & (se.contrast == c)].iloc[0]
        v.append((r.paired_dz, r.paired_dz_ci95_low, r.paired_dz_ci95_high))
    ser.append((m, COL[m], v))
fig, ax = plt.subplots(figsize=(7.2, 2.8))
ci_rows(ax, lab, ser, "標準化効果量 d_z（95%区間）", unit=1.0)
ax.legend(frameon=False, fontsize=9, loc="lower right")
fig.tight_layout(); fig.savefig(OUT / "fig_study2_models.png"); plt.close(fig)

# ---- 図 研究3：合格率への効果 ----
c146 = pd.read_csv(REG / "EXP-0146/coefficients.csv")
c149 = pd.read_csv(REG / "EXP-0149/coefficients.csv")
q = []
for sc, nm in [("全542課題", "全542課題"), ("HumanEval+", "HumanEval+"), ("MBPP+", "MBPP+")]:
    for ct, cn in [("H：圧力−長さ一致対照", "圧力 − 長さ一致対照"), ("S：感謝二文−中立二文", "感謝2語 − 中立2語")]:
        q.append((f"Qwen・{nm}：{cn}", trip(c146, model="Qwen3.5-2B", scope=sc, contrast=ct, outcome="passed")))
scopes = sorted(c149.scope.unique())
s32 = [s for s in scopes if s.startswith("32768")][0]
s61 = [s for s in scopes if s.startswith("6144")][0]
lf = []
for t, tn in [("polite", "丁寧 − 中立"), ("rude", "乱暴 − 中立"), ("wordingB", "文面B − 文面A")]:
    lf.append((f"LFM・口調：{tn}", trip(c149, scope=s32, term=t, outcome="passed"), trip(c149, scope=s61, term=t, outcome="passed")))
labs = [x[0] for x in q] + [x[0] for x in lf]
v32 = [x[1] for x in q] + [x[1] for x in lf]
v61 = [None] * len(q) + [x[2] for x in lf]
fig, ax = plt.subplots(figsize=(7.6, 4.8))
ci_rows(ax, labs, [("Qwen（上限512）／LFM 上限32,768［主］", "#3b5bdb", v32), ("LFM 上限6,144（参考）", GRAY, v61)],
        "合格率の差（ポイント）")
ax.legend(frameon=False, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(OUT / "fig_study3_coef.png"); plt.close(fig)

# ---- 図 研究3：Yin 式8段階 ----
d = json.loads((REG / "EXP-0154/summary.json").read_text(encoding="utf-8"))["meta"]["descriptives"]
lv = [f"Y{k}" for k in range(1, 9)]
p6 = [d["6144"][k]["passed"] for k in lv]
t6 = [d["6144"][k]["truncated"] for k in lv]
p32 = [d["32768"][k]["passed"] for k in lv]
fig, ax = plt.subplots(figsize=(7.6, 3.8))
x = range(1, 9)
ax.bar([i - 0.2 for i in x], p6, width=0.4, color=GRAY, label="上限6,144：合格数")
ax.bar([i - 0.2 for i in x], t6, bottom=p6, width=0.4, color="#ced4da", label="上限6,144：途中終了数")
ax.bar([i + 0.2 for i in x], p32, width=0.4, color="#2b8a3e", label="上限32,768：合格数（途中終了0）")
ax.set_xticks(list(x))
ax.set_xticklabels(["1\n最も無礼", "2", "3", "4\n中立", "5", "6", "7", "8\n最も丁寧"])
ax.set_xlabel("丁寧さの段階（Yin et al., 2024）")
ax.set_ylabel("80課題中の件数")
ax.set_ylim(0, 80)
ax.legend(frameon=False, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
ax.grid(axis="y", color="#e9ecef", lw=.8)
ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(OUT / "fig_study3_yin.png"); plt.close(fig)
print("ok", sorted(p.name for p in OUT.glob("*.png")))
