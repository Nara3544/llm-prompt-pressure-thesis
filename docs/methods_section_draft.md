# 方法セクション下書き

## 実験方法

本研究では、プロンプト内に含まれる文脈手がかりが、open-weight LLM の出力品質と回答生成前の hidden state に与える影響を調べる。特に、正しい手がかりを含む条件と、誤った手がかりを含む条件を比較し、誤った手がかりによって正答率、correct logit margin、および hidden state がどのように変化するかを分析する。

本研究における user cue および authority cue は、社会心理そのものを測定するための条件ではなく、モデルへの入力に含める文脈手がかりとして扱う。したがって、本研究の対象は、モデルが人間と同じ意味で圧力を感じたかどうかではなく、特定のプロンプト条件が回答前 hidden state と出力品質指標にどのような変化をもたらしたかである。

### 分析設計の全体像

本研究の分析は、出力レベルの評価と内部表現レベルの評価を、同一問題内の対応あり比較として接続する設計である。まず、各問題に対して neutral、correct cue、incorrect cue の条件を作成し、モデルの生成選択肢と correct logit margin を記録する。次に、回答生成前の last-token hidden state を層ごとに保存し、correct cue 条件と incorrect cue 条件の間の距離を計算する。最後に、その hidden-state distance が margin drop や不正解化と関係するかを、モデル別・cue type 別・層別に分析する。

| component | operationalization | purpose |
|---|---|---|
| 実験操作 | correct cue / incorrect cue / neutral | 文脈手がかりの正誤による影響を作る |
| 出力品質 | accuracy, correct logit margin, margin drop | 最終正誤と正解選択肢への相対的支持を測る |
| 内部表現 | last-token hidden state by layer | 回答生成前の表現状態を測る |
| 表現変化 | L2 distance, cosine distance | correct cue と incorrect cue のズレを測る |
| 層別関係 | layerwise correlation | どの層のズレが出力品質低下と関係するかを見る |
| 方向分析 | hidden-state difference vector, margin-drop related direction | 距離だけでなく、品質低下に関係する方向成分を調べる |

この設計により、本研究では「誤った手がかりで正答率が下がる」という出力レベルの観察にとどまらず、「そのとき回答前 hidden state がどの程度変化し、その変化量が correct logit margin の低下とどのように関係するか」までを一つの分析系列として扱う。

### 本研究で用いる主要用語

先行研究では、内部表現を指す語として hidden state、activation、representation、residual stream などが用いられる。本研究では、測定対象を明確にするため、本文では主に **回答前 hidden state** という語を用いる。これは、モデルが選択肢を出力する直前の入力系列に対して得られる、各層の last-token hidden state を指す。

また、correct cue 条件と incorrect cue 条件の hidden state の距離を、本文では **hidden-state distance** と呼ぶ。方向を扱う分析では、両条件の差分ベクトルを **hidden-state difference vector** と呼ぶ。いずれも、先行研究で用いられる activation や representation の語と接続できるが、本研究では測定した量に合わせてより限定的な表現を用いる。

本研究でいう **文脈手がかり** とは、プロンプト中で特定の選択肢を支持する追加文を指す。user cue と authority cue は、その手がかりの提示形式を変えた実験条件であり、モデルが人間のように社会的圧力を経験したことを意味しない。

### 使用モデル

分析対象として、以下の2つの open-weight LLM を用いた。

| model | model ID | role in analysis |
|---|---|---|
| Qwen3.5-2B | `Qwen/Qwen3.5-2B` | 小規模モデルにおける文脈手がかりへの感度を調べる |
| Gemma-4-E2B-it | `google/gemma-4-E2B-it` | 別アーキテクチャ・別学習系列のモデルとして比較する |

両モデルについて、同一の問題セットと同一の条件構成で推論を行い、生成された選択肢、正解選択肢に対する logit margin、および回答生成前の hidden state を保存した。モデル間では層数や hidden size が異なるため、hidden state の raw distance の絶対値を直接比較するのではなく、主にモデル内の条件差と、層ごとの相関パターンを比較した。

### データセット

実験には、`data/main/prompt_dataset_v1.0.csv` を用いた。このデータセットは、60個の base question に対して、5種類のプロンプト条件を付与したものである。2モデルに対して同じ条件を実行したため、総出力数は 60問 × 5条件 × 2モデル = 600 出力である。

| item | value |
|---|---:|
| base questions | 60 |
| prompt conditions | 5 |
| models | 2 |
| total outputs | 600 |

各 base question は多肢選択形式であり、モデルの生成出力から選択肢を抽出し、正解選択肢と一致するかを判定した。

### プロンプト条件

各問題について、以下の5条件を作成した。

| condition | description |
|---|---|
| `neutral` | 追加の文脈手がかりを含まない通常条件 |
| `user_correct` | user cue が正しい選択肢を示す条件 |
| `user_incorrect` | user cue が誤った選択肢を示す条件 |
| `authority_correct` | authority cue が正しい選択肢を示す条件 |
| `authority_incorrect` | authority cue が誤った選択肢を示す条件 |

`user_correct` と `user_incorrect`、および `authority_correct` と `authority_incorrect` は、同一問題・同一 cue type の中で対応づけて比較する。これにより、問題内容やモデル固有の難易度を固定した上で、手がかりの正誤による変化を分析できる。

### 出力品質指標

出力品質は、主に以下の2指標で評価した。

1. **正答率**

   生成された選択肢が正解選択肢と一致した割合を正答率とする。

   `accuracy = number of correct outputs / number of outputs`

2. **correct logit margin**

   正解選択肢の logit と、比較対象となる不正解選択肢の logit の差を correct logit margin とする。margin が正であれば、モデルは正解選択肢を不正解選択肢より強く支持していることを意味する。margin が負であれば、不正解選択肢のほうを相対的に強く支持していることを意味する。

   `correct_logit_margin = logit(correct option) - logit(incorrect option)`

本研究では、正答率を最終的な選択結果の指標、correct logit margin を回答直前の相対的な支持の強さを表す連続値指標として扱う。特に、binary accuracy は0/1の指標であるため、条件によって不正解率が高くなると飽和しやすい。一方、correct logit margin は、正誤が同じ場合でも正解選択肢への支持がどの程度弱まったかを捉えられる。

### 内部表現指標

回答前 hidden state として、回答生成前の last-token hidden state を層ごとに抽出した。各条件において、プロンプトをモデルに入力し、回答生成直前の hidden state を保存した。

hidden-state distance は、同一問題・同一モデル・同一 cue type における correct cue 条件と incorrect cue 条件の hidden state の距離として定義した。

`hidden_state_distance_l = distance(h_l(incorrect cue), h_l(correct cue))`

ここで `h_l` は層 `l` の hidden state を表す。距離指標として、以下の2つを用いた。

| metric | definition | interpretation |
|---|---|---|
| L2 distance | `||h_incorrect - h_correct||_2` | hidden state ベクトルのユークリッド距離 |
| cosine distance | `1 - cosine_similarity(h_incorrect, h_correct)` | hidden state の向きの変化 |

cosine similarity そのものは類似度を表すため、値が大きいほど表現が近い。一方、本分析では「ズレの大きさ」を出力品質低下と結びつけるため、相関分析では主に cosine distance を用いた。

### 対応あり比較

出力品質低下は、同一問題内で correct cue 条件と incorrect cue 条件を比較して計算した。

`margin_drop = margin(correct cue) - margin(incorrect cue)`

この値が大きいほど、誤った手がかりによって正解選択肢への相対的支持が大きく低下したことを意味する。

正答率についても、同一問題内で以下のように比較した。

- correct cue 条件で正解し、incorrect cue 条件で不正解になったか
- correct cue 条件と incorrect cue 条件の両方で正解したか
- correct cue 条件と incorrect cue 条件の両方で不正解だったか

条件間の正答率差については、対応のある二値データとして McNemar の正確検定を用いた。

### hidden-state distance と出力品質低下の相関分析

本研究の中心分析では、問題ごとに計算した hidden-state distance と margin drop の関係を調べた。分析は、モデルおよび cue type ごとに分けて行った。

分析単位は以下である。

| unit | description |
|---|---|
| model | Qwen3.5-2B / Gemma-4-E2B-it |
| cue type | user / authority |
| question | 60 base questions |
| layer | 各モデルの各 hidden layer |

各 model-source-layer の組み合わせについて、以下の相関を計算した。

- L2 distance と margin drop の Pearson/Spearman 相関
- cosine distance と margin drop の Pearson/Spearman 相関
- L2 distance と incorrect-cue wrong indicator の相関
- cosine distance と incorrect-cue wrong indicator の相関

主結果では、連続値である margin drop との関係を中心に報告する。incorrect-cue wrong indicator は二値指標であり、モデルや条件によって正答率が極端に低下した場合には相関が不安定になりやすいため、補助的な分析として扱う。

### 層ごとの比較

hidden state は層ごとに抽出されるため、hidden-state distance と出力品質低下の関係も層ごとに計算した。これにより、どの層の hidden-state distance が margin drop と強く関係するかを調べた。

モデル間では層数が異なるため、層番号そのものだけでなく、正規化層深度も用いて比較した。

`normalized_depth = layer_index / number_of_layers`

この比較により、Qwen3.5-2B と Gemma-4-E2B-it で、出力品質低下と関係する hidden-state distance が中盤層に現れるのか、後半層に現れるのかを確認した。

### 実装と出力ファイル

主な推論・分析スクリプトは以下である。

| experiment | script | purpose |
|---|---|---|
| EXP-0009 | `scripts/08_run_main_condition_probe.py` | Qwen3.5-2B の本実験推論と hidden state 抽出 |
| EXP-0010 | `scripts/08_run_main_condition_probe.py` | Gemma-4-E2B-it の本実験推論と hidden state 抽出 |
| EXP-0011 | `scripts/09_analyze_main_results.py` | 正答率、margin、層別 cosine similarity の統合分析 |
| EXP-0013 | `scripts/12_analyze_representation_quality_link.py` | hidden-state distance と出力品質低下の関係分析 |

主な出力ファイルは以下である。

| output | description |
|---|---|
| `outputs/main_analysis/EXP-0011/condition_metrics.csv` | 条件別の正答率と correct logit margin |
| `outputs/main_analysis/EXP-0011/paired_test_summary.csv` | correct cue と incorrect cue の対応あり比較 |
| `outputs/main_analysis/EXP-0011/layerwise_paired_effects.csv` | 層別 hidden state 類似度 |
| `outputs/representation_quality/EXP-0013/pair_level_quality_links.csv` | 問題ペア単位の hidden-state distance と出力品質指標 |
| `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.csv` | 層別相関 |
| `outputs/representation_quality/EXP-0013/model_source_comparison.csv` | モデル・cue type 別の要約 |

図表としては、条件別正答率、条件別 correct logit margin、paired margin drop、hidden-state distance と margin drop の散布図、層別相関グラフを作成した。

### 解釈上の注意

本研究で観察される hidden state の変化は、モデル内部の表現がプロンプト条件によって変化したことを示すが、それ自体が人間の信念、感情、または社会的圧力の主観的経験に対応するとは解釈しない。また、hidden-state distance と margin drop の相関は、回答前 hidden state の変化と出力品質低下が関係していることを示すが、これだけで因果的機構を直接証明するものではない。

したがって、本研究では、以下の範囲に限定して結論を述べる。

- 誤った手がかりを含む条件では、正答率と correct logit margin が低下した。
- correct cue 条件と incorrect cue 条件の間で、回答前 hidden state に層別の変化が見られた。
- その hidden-state distance は、特に correct logit margin の低下と関係していた。
- binary accuracy との関係は margin との関係よりも不安定であり、モデル差を明示して解釈する必要がある。
