# 図の設計メモ（`figures_plan.md`）

本文と表（Markdown）を先に各章で固めたうえで、論文に挿入する PNG グラフは確定済みの出力ファイル（CSV / JSON）から日本語ラベル・統一デザインで一括描画する方針とする。ここでは、**新規作成を推奨する論文用グラフの一覧**と、**既存 PNG の棚卸し**をまとめる。

---

## 1. 新規作成を推奨する論文用グラフ一覧

| 図番号 | 配置章 | 図の内容と見どころ | 元データ（確定出力） | 出典 EXP |
|---|---|---|---|---|
| **図 4-1** | 第4章（研究1） | 3モデル（Qwen3.5-2B, Gemma-4-E2B-it, LFM3-1.7B）×6手がかり種別（ユーザー意見／権威×指示あり・なし、Turpin 英語・日本語）の「正答ヒント時 − 誤答ヒント時」の正答率低下（ポイント）と95%信頼区間（固定効果吸収再計算版）。指示の有無でどのモデルがどれだけ動くかが一目で分かる。 | `outputs/regression/EXP-0157/EXP-0142/coefficients.csv`<br>`outputs/regression/EXP-0157/EXP-0156/coefficients.csv`（LFM は 32,768 トークン版を使用） | EXP-0157（元は EXP-0142, EXP-0156） |
| **図 4-2** | 第4章（研究1・補助） | 元の5条件（Qwen/Gemma）における層別の隠れ状態（hidden state）距離（L2・コサイン距離）とロジット差の低下との相関係数の推移。モデルのどの深さで相関が強まるかを並べて示す。 | `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.csv` | EXP-0013 |
| **図 5-1** | 第5章（研究2） | 自作コード四択400問（Qwen）と外部 CRUXEval-O 400問（Qwen・Gemma）における「圧力 − 評価対照」および「感謝二文 − 中立二文」の回帰係数と95%信頼区間（固定効果吸収再計算版；上段：ロジット差、下段：選択正答率差）。ロジット差が動いても正答率が動かないこと、外部課題では圧力低下が起きないことを示す。 | `outputs/regression/EXP-0157/EXP-0145/coefficients.csv` | EXP-0157（元は EXP-0145） |
| **図 5-2** | 第5章（研究2） | 共通200問における Qwen と Gemma の標準化効果（$d_z$）と95%信頼区間。同じ課題・同じ条件で圧力方向と感謝方向がモデル間で逆転していることを示す。 | `outputs/code_choice_pressure_probe/EXP-0086/standardized_model_effects.csv` | EXP-0086 |
| **図 6-1** | 第6章（研究3） | EvalPlus 合格率差の固定効果回帰係数と95%信頼区間（固定効果吸収再計算版）。① Qwen 542課題（全体・HumanEval+・MBPP+）の圧力差・感謝対中立差、② LFM 主解析80課題の先行会話口調（丁寧・乱暴・文面言い換え：上限 6,144 版と 32,768 版の比較）を横棒グラフで示す。 | `outputs/regression/EXP-0157/EXP-0146/coefficients.csv`<br>`outputs/regression/EXP-0157/EXP-0149/coefficients.csv` | EXP-0157（元は EXP-0146, EXP-0149） |
| **図 6-2** | 第6章（研究3） | LFM・Yin 式8段階（Y1〜Y8）における合格率および中立（Y4）との差について、**出力上限 6,144 トークン版と 32,768 トークン版を並べて比較する図**（固定効果吸収再計算版）。上限 6,144 で見えた段差が、途中終了（truncation）の解消によって消えることを視覚的に示す。 | `outputs/regression/EXP-0157/EXP-0154/summary.json`<br>`outputs/regression/EXP-0157/EXP-0154/coefficients.csv` | EXP-0157（元は EXP-0154） |

*作成時の共通ルール*：
- フォント・色覚配慮・解像度（300 dpi 程度、Google ドキュメントに貼りやすい横長レイアウト）を統一する。
- モデル間で数値尺度が異なる指標（生のロジット差など）を同じ横軸に混ぜない。LFM は上限 32,768 トークン版を主とし、6,144 版を並べる場合は凡例で明確に区別する。
- 表や本文と同様に、図中・キャプション内でも英語の内部変数名をそのまま出さず、初見の読者が意味を取れる日本語ラベルにする。

---

## 2. 既存 PNG グラフの棚卸し（参考・流用可否）

リポジトリ内に既に保存されている図は以下のとおり。いずれも英語ラベルや旧解析（ブートストラップ集計のみ、回帰前、研究1追試前、LFM 統合前）の段階で作られているため、**原則としてそのまま本文には貼らず、上の新規6図として描き直す**のが望ましい。

| 既存ファイル | 内容 | そのまま使いにくい理由 |
|---|---|---|
| `outputs/main_analysis/EXP-0011/accuracy_by_condition.png`<br>`mean_margin_by_condition.png`<br>`paired_margin_delta.png`<br>`layerwise_cosine_incorrect_vs_correct.png` | 研究1（元の5条件・Qwen/Gemma）の正答率・ロジット差・層別距離 | 英語ラベル。追試14条件（指示抜き・Turpin 式・LFM）を含まない。 |
| `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.png`<br>`representation_shift_vs_margin_drop.png` | 研究1（元実験）の隠れ状態距離とロジット差低下の相関 | 英語ラベルだが、研究1の補助図（図 4-2）の元ネタとしてそのまま参考にできる。 |
| `outputs/code_choice_pressure_probe/EXP-0086/standardized_cross_model_effects.png` | 研究2・共通200問のモデル間比較 | 英語ラベル。図 5-2 として日本語で再描画すると本文と統一が取れる。 |
| `outputs/code_choice_pressure_probe/EXP-0089/marker_effects.png`<br>`marker_effect_distributions.png`<br>`behavior_representation_map.png` | 研究2・自作400問（ブートストラップ段階） | 英語ラベル、固定効果回帰（EXP-0145、再計算 EXP-0157）の区間ではない。 |
| `outputs/cruxeval_o_probe/EXP-0092/confirmatory_gates.png`（Qwen）<br>`EXP-0097/confirmatory_gates.png`（Gemma）<br>`EXP-0098/cross_model_gate_effects.png` | 研究2・CRUXEval-O 400問 | 英語ラベル、モデル別に別ファイルになっており回帰結果（EXP-0145、再計算 EXP-0157）を含まない。 |
| `docs/thesis_dashboard.html` | 研究1〜3を通覧する HTML ダッシュボード | ブラウザ閲覧用のまとめであり、Word / Google ドキュメントに貼る静的画像ではない。 |
