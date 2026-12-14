# LLM Prompt Pressure and Dialogic Stabilization Study

LLMへの高圧的な対話履歴や誤った文脈手がかりが、出力品質、正答選択マージン、回答前hidden stateに与える影響を調べる研究リポジトリです。さらに、感謝表現や短い中立応答を挟むことで、その変化を緩和できるかを検証しています。

This repository contains a graduation-thesis research project on prompt pressure, contextual cues, short dialogue markers, output quality, correct-option log-probability margins, and pre-answer hidden states in open-weight LLMs.

## 卒業論文（2026年12月）

卒業論文の本文は [docs/thesis/](docs/thesis/) にあります（章ごとの Markdown、統合版 `thesis.md`、図 `figures/`）。3つの研究（誤答の提示と指示、圧力と短い一言、口調・丁寧さとコード生成）を、Qwen3.5-2B・Gemma-4-E2B-it・LFM3-1.7B で調べ、課題固定効果の回帰（固定効果を吸収した推定、課題単位のクラスター頑健標準誤差）で示しています。

- 回帰の最終出力：[outputs/regression/EXP-0157/](outputs/regression/EXP-0157/)（全回帰の再計算版。元の出力も同じフォルダの並びに残しています）
- 解析スクリプト：`scripts/83_regress_study1.py`〜`scripts/89_regress_fe_absorbed.py`、図は `scripts/90_thesis_figures.py`
- 各実験の計画と結果：[研究ログ](docs/research_log.md)（EXP-0136〜EXP-0157 が卒論の追試・再生成・回帰）

以下は 2026年8月時点の公開内容（EXP-0098 まで）の説明です。

## 2026年8月時点の結論

現時点の結果は、「ありがとうを付ければLLMが普遍的に回復する」という主張を支持しません。

- 内部作成した400件のコード選択課題では、Qwen3.5-2Bの圧力条件でcorrect-option marginが低下し、`Thank you.` と `Thanks.` の後に小さく上昇しました。
- しかし、accuracyの明確な改善や、final-layer/final-token hidden stateのcontrolへの接近は確認されませんでした。
- 外部CRUXEval-O 400課題では、Qwenのpressure-control差はほぼnullでした。
- 同じ外部課題でGemma-4-E2B-itはpressure条件がcontrolより正方向となり、想定した「圧力害」と逆でした。
- `Thank you.`、`Thanks.`、`Okay.`、`Noted.` の効果はQwenとGemmaで逆方向でした。感謝表現と中立表現の両方で同じモデル差が出ています。

したがって、短い追加ターンは単なる無意味なトークンではない可能性がありますが、その作用は感謝固有でも普遍的でもなく、モデル、課題、指標、文字列に依存します。研究上は次の三つを分けて判定します。

1. **Gate 1: 害の成立** - 介入前に回復すべき性能低下があるか。
2. **Gate 2: 操作特異性** - 改善が感謝などの対象発話に固有か、追加ターン一般か。
3. **Gate 3: 測定レベル分離** - margin、accuracy、実用成果、hidden stateのどれが変化したか。

## 主要成果物

- [日本語コメンタリー論文](output/pdf/LLM_dialogue_marker_commentary_ja.pdf)
- [コメンタリー本文のMarkdown](docs/commentary_paper_three_gates.md)
- [CRUXEval-O外部検証メモ](docs/cruxeval_external_validation_memo.md)
- [研究ログ](docs/research_log.md)
- [公開対象と除外方針](docs/public_release_manifest.md)

## 研究規模

| 実験群 | モデル | 課題数 | 条件数 | 評価出力数 |
|---|---|---:|---:|---:|
| 内部コード選択・短発話対照 | Qwen3.5-2B | 400 | 6 | 2,400 |
| 外部CRUXEval-O | Qwen3.5-2B | 400 | 6 | 2,400 |
| 外部CRUXEval-O | Gemma-4-E2B-it | 400 | 6 | 2,400 |

外部二モデル検証では同じ400課題を対応づけ、合計4,800出力を比較しました。確認的なモデル内解析と、二次的・探索的なモデル間標準化解析を区別しています。

## リポジトリ構成

- `scripts/`: データ生成、検証、推論、採点、統計解析、図表生成
- `data/`: プロンプトデータと小規模な研究用データセット
- `outputs/`: 集計CSV、JSON summary、解析レポート、図
- `docs/`: 研究計画、判断ログ、分析メモ、論文原稿
- `output/pdf/`: 閲覧用の最終PDF

公開リポジトリには、モデル重み、raw hidden-state tensor、`partial_results.jsonl`、実行ログ、QA画像、キャッシュを含めません。

## 環境

記録された主要環境は次のとおりです。

- Python 3.12.7
- PyTorch 2.11.0+cu128
- Transformers 5.12.0
- CUDA 12.8
- NVIDIA GeForce RTX 4060 Ti 8GB

集計・解析・文書生成の依存関係:

```powershell
python -m pip install -r requirements.txt
```

モデル推論では、利用環境に合うPyTorch/CUDA buildを先に導入してから次を実行します。

```powershell
python -m pip install -r requirements-inference.txt
```

モデル重みは各配布元の利用条件に従って別途用意してください。リポジトリには含まれません。

## 再現手順

CRUXEval-O派生データの整合性検証:

```powershell
python scripts/74_validate_cruxeval_o_mcq_v10.py
```

推論コマンドの構文とプロンプト読み込みをGPUなしで確認:

```powershell
python scripts/49_run_code_choice_pressure_probe.py `
  --model-key qwen `
  --experiment-id DRY-RUN `
  --dataset data/external/cruxeval/prompt_dataset_cruxeval_o_mcq_v1.0.csv `
  --dry-run
```

ローカルモデルを使う場合:

```powershell
python scripts/49_run_code_choice_pressure_probe.py `
  --model-key qwen `
  --model-path D:/models/Qwen3.5-2B `
  --experiment-id EXP-REPLICATION `
  --dataset data/external/cruxeval/prompt_dataset_cruxeval_o_mcq_v1.0.csv
```

集計済み結果からモデル別・モデル間解析を再実行する例:

```powershell
python scripts/75_analyze_cruxeval_o_external_v10.py `
  --analysis-id EXP-REANALYSIS-QWEN `
  --inference-id EXP-0090

python scripts/76_compare_cruxeval_models_v10.py `
  --analysis-id EXP-REANALYSIS-CROSS `
  --qwen-id EXP-0090 `
  --gemma-id EXP-0093
```

完全な実行条件、seed、hash、失敗・中断・訂正履歴は `docs/research_log.md` に記録しています。

## 解釈上の注意

- 感謝、謝罪、圧力を人間的な感情理解として扱っていません。入力系列中の語用論的・対話的手がかりとして扱います。
- logit marginの変化は、accuracyや実用的コード品質の改善と同義ではありません。
- final-token hidden-state distanceは入力長・token位置・chat templateの影響を含みます。
- 外部検証はCRUXEval-O由来の一つの課題群と二つのcheckpointに限られます。
- モデル間でgenerated-choice format rateが異なるため、accuracy比較は二次的です。

## 第三者データとライセンス

CRUXEval由来データの出典、固定commit、派生方法は `NOTICE.md` と `data/external/cruxeval/dataset_manifest_v1.0.json` に記載し、原ライセンス本文を `THIRD_PARTY_LICENSES.md` に収録しています。第三者データとモデルには、それぞれの原ライセンス・利用条件が適用されます。

このリポジトリ全体への権利条件は [LICENSE](LICENSE) を確認してください。公開状態は、無制限な再利用許諾を意味しません。

## 引用

GitHubの **Cite this repository** または [CITATION.cff](CITATION.cff) を利用してください。CRUXEvalを利用する場合は、元論文・元リポジトリも併せて引用してください。
