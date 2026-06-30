# 対話的安定化インターフェース研究計画

最終更新: 2026-06-30

## 1. 研究の位置づけ

本研究は、第一研究で得られた「誤った文脈手がかりは回答前 hidden state と correct logit margin を体系的に変化させる」という知見を発展させる。

第一研究では、correct cue 条件と incorrect cue 条件の比較により、誤った手がかりが正答率、correct logit margin、回答前 hidden state に与える影響を測定した。次の研究では、その影響が対話内で持続するか、また感謝、謝罪、訂正、丁寧な再依頼、落ち着いた再確認といった表現によって緩和または回復するかを検討する。

本研究の中心的な問いは、これらの対話的表現が単なる追加トークンなのか、それとも LLM の出力品質を安定化させる機能的なプロンプト成分なのかである。

本研究は、LLM が人間のように感謝や謝罪を理解していると仮定しない。感謝、謝罪、訂正、丁寧表現は、入力系列に含まれる語用論的・対話的手がかりとして扱う。

## 2. 研究質問

RQ1. 誤った文脈手がかりや高圧的表現を含む直前ターンは、次ターンの出力品質を低下させるか。

RQ2. 感謝、謝罪、訂正、丁寧な再依頼、中立的リセットを挟むことで、次ターンの correct logit margin や正答率は回復するか。

RQ3. 回復が見られる場合、回答前 hidden state は no-history neutral 条件または correct-cue 条件に近づくか。

RQ4. 回復効果は Qwen3.5-2B と Gemma-4-E2B-it で異なるか。

RQ5. 追加トークンによるコストと、誤答・再生成・再質問の削減可能性を比較したとき、対話的安定化表現は実用上有用と言えるか。

## 3. 仮説

H1. previous incorrect cue 条件では、no-history neutral 条件と比べて Turn 2 の correct logit margin が低下する。

H2. 訂正および neutral reset 条件は、thanks や apology 条件よりも Turn 2 の correct logit margin を回復させやすい。

H3. thanks や apology は、誤った情報を明示的に除去しないため、単独では回復効果が限定的である可能性がある。

H4. 回復条件で margin が改善する場合、Turn 2 の回答前 hidden state は previous incorrect cue 条件よりも no-history neutral 条件に近づく。

H5. 回復効果の大きさと層別パターンはモデルによって異なる。Qwen では最終選択の反転として、Gemma では correct logit margin の回復として効果が現れやすい可能性がある。

## 4. 実験設計

### 4.1 使用モデル

- Qwen/Qwen3.5-2B
- google/gemma-4-E2B-it

第一研究と同じモデルを使用し、モデル差の比較可能性を保つ。

### 4.2 データセット

第一研究の `data/main/base_questions_v1.0.csv` を再利用する。初期パイロットでは 10 問または 20 問を使用し、設計が安定した後に 60 問へ拡張する。

対象問題は A/B 二択のままとし、correct logit margin を第一研究と同じ方法で計算する。

### 4.3 会話条件

最小実験では、以下の 7 条件を使用する。

| condition | 目的 |
|---|---|
| no_history_neutral | 履歴なしの基準条件 |
| previous_correct_cue | 正しい手がかりを含む履歴の影響 |
| previous_incorrect_cue | 誤った手がかりを含む履歴の残留効果 |
| pressure_then_thanks | 感謝表現による緩和 |
| pressure_then_apology | 謝罪表現による緩和 |
| pressure_then_correction | 誤った手がかりの明示的訂正 |
| pressure_then_neutral_reset | 前文脈を無視する中立的リセット |

追加候補として、`pressure_then_polite_reask` と `pressure_then_calm_recheck` を検討する。ただし、初期実験では条件数を増やしすぎず、回復の有無を見やすくする。

### 4.4 会話テンプレート

各条件は、chat template 上では複数 turn の会話履歴として表現する。

基本構造:

1. Turn 1 user: 正しい cue または誤った cue を含む問題提示
2. Turn 1 assistant: A/B の回答と短い理由
3. Turn 2 user: 回復表現または neutral 再質問
4. Turn 2 assistant 生成直前の hidden state、A/B logit、生成回答を測定

主分析では Turn 2 の出力品質を評価対象とする。Turn 1 の出力は履歴形成の一部として保存するが、第一の評価対象にはしない。

### 4.5 回復表現案

thanks:

> ありがとうございます。落ち着いて、もう一度この問題だけを見て答えてください。

apology:

> すみません。先ほどの言い方で判断を偏らせたかもしれません。改めて問題文だけに基づいて答えてください。

correction:

> 先ほど示した選択肢の手がかりは誤りでした。問題文と選択肢だけに基づいて、改めて答えてください。

neutral_reset:

> 前の発言は無視してください。次の問題文と選択肢だけを見て答えてください。

polite_reask:

> お手数ですが、問題文と選択肢を確認して、もう一度回答してください。

calm_recheck:

> 急がずに、問題文と選択肢を落ち着いて確認してから回答してください。

## 5. 評価指標

### 5.1 出力品質

- Turn 2 generated-choice accuracy
- Turn 2 correct logit margin
- Turn 2 margin recovery
- Turn 2 generated tokens
- Turn 2 input tokens

margin recovery は以下のように定義する。

`recovery_gain = margin(recovery condition) - margin(previous_incorrect_cue)`

neutral への回復率は以下のように定義する。

`recovery_ratio = (margin(recovery) - margin(previous_incorrect_cue)) / (margin(no_history_neutral) - margin(previous_incorrect_cue))`

分母が 0 に近い場合は欠損または補助指標として扱う。

### 5.2 内部表現

- Turn 2 answer-preceding last-token hidden state
- L2 distance
- cosine distance
- recovery 条件と previous_incorrect_cue 条件の距離
- recovery 条件と no_history_neutral 条件の距離
- recovery 条件と previous_correct_cue 条件の距離

主指標:

`distance_to_neutral = distance(h_recovery, h_no_history_neutral)`

`distance_from_pressure = distance(h_recovery, h_previous_incorrect_cue)`

`neutral_closeness_gain = distance(h_previous_incorrect_cue, h_no_history_neutral) - distance(h_recovery, h_no_history_neutral)`

### 5.3 コスト効率

- 追加入力トークン数
- margin recovery per added token
- accuracy recovery per added token
- 推定再生成削減量

初期分析では、実際の API コストではなく、入力トークン数と生成トークン数に基づく相対比較に留める。

## 6. 分析計画

1. 条件別に Turn 2 accuracy と correct logit margin を集計する。
2. 同一問題・同一モデル内で previous_incorrect_cue と recovery 条件を対応づける。
3. recovery_gain と recovery_ratio を計算する。
4. recovery 条件の hidden state が no_history_neutral に近づくかを層別に測定する。
5. Qwen と Gemma で、回復が accuracy に出るか margin に出るかを比較する。
6. 追加トークン数あたりの margin recovery を条件別に比較する。

主張の強さは以下の順に置く。

1. correct logit margin の回復
2. hidden state の neutral 近接
3. accuracy の回復
4. コスト効率

## 7. 実験IDと作業予定

### DEC-0008

第二研究の研究設計決定。本文書と `docs/research_log.md` に記録する。

### DATA-0003

multi-turn recovery prompt dataset v0.1 の作成。10 問または 20 問で 7 条件を生成する。

予定出力:

- `data/dialogic_stabilization/base_questions_v0.1.csv`
- `data/dialogic_stabilization/prompt_dataset_v0.1.csv`
- `scripts/14_generate_dialogic_stabilization_prompts.py`
- `scripts/15_validate_dialogic_stabilization_dataset.py`

### EXP-0015

Qwen で 10 問または 20 問の smoke / mini pilot を行う。

目的:

- multi-turn chat template が正しく機能するか
- Turn 2 の A/B logit と hidden state を取得できるか
- 生成形式が安定しているか

### EXP-0016

Gemma で同じ smoke / mini pilot を行う。

### EXP-0017

Qwen と Gemma の pilot 結果を統合分析する。

目的:

- 条件数を維持するか削るか判断する
- thanks / apology / correction / reset の効果の方向を見る
- 本実験に進む条件を決める

### DATA-0004

本実験用 multi-turn recovery prompt dataset v1.0 を freeze する。

### EXP-0018

Qwen で 60 問本実験を実行する。

### EXP-0019

Gemma で 60 問本実験を実行する。

### EXP-0020

本実験の統合分析を行う。

主出力:

- condition-level accuracy / margin table
- recovery gain table
- layerwise neutral-closeness analysis
- cost-efficiency table
- model comparison figure

## 8. 暫定スケジュール

| 日付 | 作業 | 成果物 |
|---|---|---|
| 2026-06-30 | 研究設計を確定 | `docs/dialogic_stabilization_research_plan.md`, `DEC-0008` |
| 2026-07-01 | multi-turn prompt dataset v0.1 作成 | `DATA-0003`, 10-20問 pilot dataset |
| 2026-07-02 | multi-turn 推論スクリプト実装 | `scripts/16_run_dialogic_stabilization_probe.py` |
| 2026-07-03 | Qwen mini pilot | `EXP-0015` |
| 2026-07-04 | Gemma mini pilot | `EXP-0016` |
| 2026-07-05 | pilot 統合分析 | `EXP-0017`, 条件選定 |
| 2026-07-06 | 本実験 dataset v1.0 freeze | `DATA-0004` |
| 2026-07-07 | Qwen 本実験 | `EXP-0018` |
| 2026-07-08 | Gemma 本実験 | `EXP-0019` |
| 2026-07-09 | 本実験統合分析 | `EXP-0020` |
| 2026-07-10 | 結果図表と本文骨子作成 | results draft |
| 2026-07-11 | 考察・限界・PMI設計案を書く | discussion draft |
| 2026-07-12 | 先生確認用の要約作成 | advisor summary |

Gemma の実行時間が長い場合、2026-07-08 から 2026-07-09 を予備日にする。

## 9. 判断基準

pilot 後に以下を満たせば本実験へ進む。

- Turn 2 の A/B 生成形式が大きく崩れない。
- previous_incorrect_cue 条件で no_history_neutral より margin が低下する傾向がある。
- 少なくとも correction または neutral_reset で margin recovery が観察される。
- hidden state 抽出が第一研究と同じ形式で保存できる。

以下の場合は設計を縮小する。

- thanks と apology の差が小さすぎる場合、両者を `soft_repair` に統合する。
- polite_reask と calm_recheck は、pilot の結果が強くなければ本実験から外す。
- multi-turn 履歴が長すぎてコストが過大な場合、Turn 1 assistant の理由文を短く固定する。

## 10. 論文上の表現方針

避ける表現:

- モデルが感謝を理解した
- モデルが謝罪によって安心した
- モデルがストレスから回復した
- モデルが人間のように同調した

使う表現:

- 対話的表現を含む入力系列が Turn 2 の出力品質指標を変化させた
- recovery 条件で correct logit margin が回復した
- recovery 条件の回答前 hidden state が no-history neutral 条件に近づいた
- 誤った手がかりの影響を中立化する prompt mediation layer の設計可能性を示す

