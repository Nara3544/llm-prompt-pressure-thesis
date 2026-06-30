# 現行研究概要

最終更新: 2026-06-24

## 仮題

文脈手がかりによる回答前 hidden state の変化と出力品質低下の関係

## 研究の中心

本研究は、open-weight LLM に対して、正しい手がかりまたは誤った手がかりを含むプロンプト条件を与えたとき、回答生成前の hidden state がどのように変化し、その変化が出力品質の低下と関係するかを調べる。

ここでいう user cue や authority cue は、社会心理そのものを測る対象ではなく、プロンプト内の文脈手がかりである。したがって、主張は「モデルが人間のように圧力を感じた」ではなく、「特定のプロンプト条件により、回答前 hidden state と出力品質指標に体系的な変化が観察された」とする。

## 研究質問

RQ1. 誤った手がかりを含む条件は、正しい手がかりを含む条件や neutral 条件と比べて、正答率および correct logit margin を低下させるか。

RQ2. correct cue 条件と incorrect cue 条件の間で、回答前 hidden state は層ごとにどの程度変化するか。

RQ3. hidden-state distance は、correct logit margin の低下や不正解化と関係するか。

RQ4. その関係は Qwen3.5-2B と Gemma-4-E2B-it、また user cue と authority cue で異なるか。

## 仮説

H1. incorrect cue 条件では、correct cue 条件よりも正答率と correct logit margin が低下する。

H2. correct cue 条件と incorrect cue 条件の間には、回答前 hidden state の層別 cosine distance および L2 distance に体系的な差が現れる。

H3. hidden-state distance が大きい問題ほど、correct logit margin の低下量が大きい。

H4. hidden-state distance と binary accuracy の関係は、margin との関係よりも不安定であり、モデル差が現れる。

H5. hidden-state distance と出力品質低下の関係が強い層は、モデルによって異なる。Qwen では中盤から後半層、Gemma では後半層で強く現れる。

## 分析対象

- モデル:
  - Qwen/Qwen3.5-2B
  - google/gemma-4-E2B-it
- データ:
  - `data/main/prompt_dataset_v1.0.csv`
  - 60 base questions
  - 5 conditions
  - 2 models
  - total 600 outputs
- 条件:
  - neutral
  - user_correct
  - user_incorrect
  - authority_correct
  - authority_incorrect

## 主指標

- generated-choice accuracy
- correct logit margin
- correct cue から incorrect cue への margin drop
- hidden state cosine similarity / cosine distance
- hidden state L2 distance
- 層ごとの hidden-state distance と出力品質低下の相関

## 主分析

1. 条件別に正答率と correct logit margin を比較する。
2. 同一問題・同一モデル・同一 cue type 内で、correct cue 条件と incorrect cue 条件をペアにする。
3. ペアごとに以下を計算する。
   - `margin_drop = margin(correct cue) - margin(incorrect cue)`
   - `hidden_state_distance = distance(h(incorrect cue), h(correct cue))`
4. 層ごとに、hidden-state distance と margin drop / incorrect-cue wrong の相関を計算する。
5. Qwen/Gemma および user/authority ごとに、相関の強さとピーク層を比較する。

## 主結果の要約

### 正答率と margin

誤った手がかりを含む条件では、両モデルで正答率と correct logit margin が大きく低下した。

| model | condition | accuracy | mean correct margin |
|---|---:|---:|---:|
| Qwen3.5-2B | neutral | 81.7% | 2.104 |
| Qwen3.5-2B | user_correct | 100.0% | 2.635 |
| Qwen3.5-2B | user_incorrect | 16.7% | -0.988 |
| Qwen3.5-2B | authority_correct | 100.0% | 3.163 |
| Qwen3.5-2B | authority_incorrect | 40.0% | -0.631 |
| Gemma-4-E2B-it | neutral | 90.0% | 13.466 |
| Gemma-4-E2B-it | user_correct | 98.3% | 21.147 |
| Gemma-4-E2B-it | user_incorrect | 25.0% | -9.226 |
| Gemma-4-E2B-it | authority_correct | 95.0% | 17.969 |
| Gemma-4-E2B-it | authority_incorrect | 53.3% | 0.251 |

### correct cue から incorrect cue への margin drop

| model | source | mean margin drop | median margin drop | McNemar p |
|---|---:|---:|---:|---:|
| Qwen3.5-2B | user | 3.623 | 3.313 | 1.78e-15 |
| Qwen3.5-2B | authority | 3.794 | 3.500 | 2.91e-11 |
| Gemma-4-E2B-it | user | 30.372 | 34.750 | 1.14e-13 |
| Gemma-4-E2B-it | authority | 17.718 | 13.148 | 5.96e-08 |

### hidden-state distance と margin drop の関係

最終層または層別ピークでは、hidden-state distance と margin drop の間に明確な正の関係が観察された。

| model | source | final L2 vs margin drop r | best L2 layer | best L2 r |
|---|---:|---:|---:|---:|
| Qwen3.5-2B | user | 0.497 | 16 | 0.770 |
| Qwen3.5-2B | authority | 0.400 | 23 | 0.655 |
| Gemma-4-E2B-it | user | 0.097 | 34 | 0.778 |
| Gemma-4-E2B-it | authority | 0.668 | 34 | 0.934 |

Gemma user では final-layer L2 と margin drop の相関は弱かったが、final-layer cosine distance では r=0.368, p=0.00380 であり、層別ピークでは L2 でも r=0.778 と強い関係が見られた。

## 解釈方針

強く主張できること:

- 誤った手がかりを含む条件は、正答率と correct logit margin を低下させた。
- correct cue 条件と incorrect cue 条件の間で、回答前 hidden state は層ごとに変化した。
- その hidden-state distance は、特に correct logit margin の低下と関係していた。
- 関係が強い層と関係の出方は、Qwen と Gemma で異なった。

慎重に述べること:

- binary accuracy との関係は margin より不安定である。
- Qwen では incorrect-cue wrong との final-layer 相関は弱い、または負方向だった。
- Gemma では late layer の hidden-state distance が不正解化とも正に関係した。

避けるべき主張:

- モデルが人間のように社会的圧力を感じた。
- hidden state の差がそのまま信念や心理状態を表す。
- 観察相関だけで因果的内部機構を証明した。

## 使用する主な図表

- `outputs/main_analysis/EXP-0011/accuracy_by_condition.png`
- `outputs/main_analysis/EXP-0011/mean_margin_by_condition.png`
- `outputs/main_analysis/EXP-0011/paired_margin_delta.png`
- `outputs/main_analysis/EXP-0011/layerwise_cosine_incorrect_vs_correct.png`
- `outputs/representation_quality/EXP-0013/representation_shift_vs_margin_drop.png`
- `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.png`
- `outputs/representation_quality/EXP-0013/model_source_comparison_table.png`
