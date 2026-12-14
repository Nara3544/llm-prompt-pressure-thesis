# 卒論の概要

更新日：2026-11-04。以下は学部卒論の執筆用の要約案。実験ごとの仮説・条件・結果は[研究ログ](research_log.md)、本文は[コメンタリー草稿](commentary_paper_three_gates.md)を参照。

**研究の問い。** 同じ課題を出す前に、過去の回答を厳しく評価する会話や短い感謝の言葉を置くと、正答候補への支持、実際に返す回答、生成コードのテスト成績はどう変わるか。その傾向は別のモデルや課題でも見られるか。「圧力」は研究者が用意した履歴文の呼び名で、モデルに「前の回答は失敗だった」と告げる設定である。

| 比較 | 観測したこと | 本文での読み方 |
|---|---|---|
| Qwen・自作四択400問 | 固定した圧力履歴で正答候補と最有力の誤答候補の対数確率差は平均0.821低下した。そこに “Thank you.” を加えると0.083上昇した。旧規則で正答が読み取れた割合は対照91.5%、圧力91.5%、感謝追加91.75%。 | 選択前の支持が動いても、大きな正答率の上昇には結びつかなかった。[400問の記録](code_choice_pressure_v07_400_qwen_confirmation_memo.md) |
| Qwen・Gemma | 同じ自作200問の圧力対比ではマージンがQwenで下がり、Gemmaで上がった。外部四択400問では、想定した圧力による低下をどちらにも確認できなかった。 | モデルや課題が変わると同じ方向になるとは限らない。外部では課題の作り方や履歴の文面も変わった。[共通200問](code_choice_pressure_v06_200_cross_model_memo.md)・[外部400問](cruxeval_external_validation_memo.md) |
| Qwen・コード生成542問 | 基本・追加テストを両方通った課題数は、圧力条件で長さを合わせた対照より差し引き1問少ない。内訳はHumanEvalで10問少なく、MBPPで9問多い。圧力後の感謝2文と中立2文の平均合格率差は全体で0。 | この542問についての記述。生成したコードの合否は四択の正答率とは別に示す。[EvalPlusの対応比較](../outputs/evalplus_code_probe/EXP-0112/contrast_summary.csv) |

**採点上の注意。** 自作四択に、正解候補の改行表示が崩れた設問が1件見つかった。この設問を全条件で除いた場合も、確認した三つのマージン差はほぼ同じだった。旧四択の「正答率」は、全出力のうち旧規則で正解文字を拾った割合。Gemmaでは文中の単独文字を拾う最終規則に依存した8出力があり、条件と正解を伏せた2担当の読み取りでは全8件で選択を特定できなかった。これは当該規則の点検で、設問や生成回答すべての人手審査ではない。[感度確認](../outputs/research_review/EXP-0114/diagnostics.json)・[出力8件](../outputs/research_review/EXP-0115/text_only.json)

**先行研究から借りた見方。** Labanらはモデル自身の初回回答を問い返した。同じ対話研究でも、本研究が測るのは固定履歴を読んだ後の新しい課題への回答である。Wangらは多肢選択で最初のトークンの確率と生成文の選択が食い違うことを調べたため、本稿でも二つを別々に報告する。LiuらのEvalPlusはテストを追加して生成コードを検証する。本稿では基本・追加の双方に合格したかを実用成果とする。[Labanら](https://arxiv.org/html/2311.08596v2#S3)・[Wangら](https://aclanthology.org/2024.findings-acl.441/)・[Liuら](https://papers.neurips.cc/paper_files/paper/2023/hash/43e9d647ccd3e4b7b5baab53f0368686-Abstract-Conference.html)

**本文に含める範囲。** 初期の60問は、誤った答えを示す手がかりと内部表現の関係を調べた別の実験として置く。LFMは生成・保存・再開を確認した方法上の補足とする。卒論の中心には、内部四択・外部四択・コード生成で、どの指標に変化が現れ、どこまで他に移ったかを置く。[LFMの結果](lfm_compatibility_EXP-0113_report.md)

---

## 2026-06-24時点の初期研究の概要（履歴）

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
