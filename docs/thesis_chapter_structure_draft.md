# 卒論章構成ドラフト

## 仮題

**文脈手がかりによる回答前 hidden state の変化と出力品質低下の関係**

## 全体構成

本論文では、プロンプト内の文脈手がかりが open-weight LLM の出力品質と回答前 hidden state に与える影響を、正答率、correct logit margin、hidden-state distance、層別相関によって分析する。

主張の中心は、「モデルが人間のように社会的圧力を感じた」という心理的解釈ではない。より限定的に、正しい手がかりと誤った手がかりを含むプロンプト条件の違いが、回答前 hidden state と出力品質指標に体系的な変化を生じさせたことを示す。

## 第1章 序論

### 1.1 背景

大規模言語モデルは、質問文そのものだけでなく、プロンプトに含まれる追加情報や文脈的手がかりにも影響を受ける。特に、ユーザーの主張や権威者の意見のような形で提示される手がかりは、モデルの最終回答を変化させる可能性がある。

一方で、最終的な回答が変化したことだけを見ても、その変化が回答生成直前の hidden state とどのように関係しているのかは分からない。そこで本研究では、誤った文脈手がかりを含むプロンプト条件において、出力品質の低下と回答前 hidden state の変化がどのように対応するかを分析する。

### 1.2 問題意識

従来の分析では、プロンプト条件によって正答率が変わるか、logit margin が変わるか、hidden state が変わるかを個別に見ることが多い。しかし、卒論としての中心的な問いは、それらが互いに関係しているかである。

本研究では、各問題ごとに correct cue 条件と incorrect cue 条件を対応づけ、hidden-state distance が大きい問題ほど correct logit margin が大きく低下するかを検討する。

### 1.3 研究質問

RQ1. 誤った手がかりを含む条件は、正しい手がかりを含む条件や neutral 条件と比べて、正答率および correct logit margin を低下させるか。

RQ2. correct cue 条件と incorrect cue 条件の間で、回答前 hidden state は層ごとにどの程度変化するか。

RQ3. hidden-state distance は、correct logit margin の低下や不正解化と関係するか。

RQ4. その関係は Qwen3.5-2B と Gemma-4-E2B-it、また user cue と authority cue で異なるか。

### 1.4 仮説

H1. 誤った手がかりを含む条件では、正しい手がかりを含む条件よりも正答率と correct logit margin が低下する。

H2. correct cue 条件と incorrect cue 条件の間には、回答前 hidden state の層別 cosine distance および L2 distance に体系的な差が現れる。

H3. hidden-state distance が大きい問題ほど、correct logit margin の低下量が大きい。

H4. hidden-state distance と binary accuracy の関係は、margin との関係よりも不安定であり、モデル差が現れる。

H5. 表現変化と出力品質低下の関係が強い層は、モデルによって異なる。

### 1.5 本研究の貢献

本研究の貢献は、誤った文脈手がかりによる正答率低下を示すだけでなく、そのとき回答前 hidden state も変化しており、その hidden-state distance が correct logit margin の低下と関係していることを、問題単位・層単位の数値分析で示す点にある。

## 第2章 関連研究

この章では、以下の文献領域を整理する。

1. プロンプト感受性と instruction following
2. sycophancy / 誤ったユーザー主張への追従
3. logit margin を用いたモデル確信度・選択傾向の分析
4. hidden state / activation を用いた内部表現分析
5. activation distance、cosine similarity、linear probe などの表現分析手法

本研究では human-like social pressure そのものを主張しないため、社会心理学の同調研究は背景説明に留める。中心は、LLM がプロンプト条件に応じて出力と内部表現を変化させるという機械学習・NLP 側の文脈に置く。

## 第3章 方法

この章には、`docs/methods_section_draft.md` の内容を入れる。

### 3.1 使用モデル

- Qwen/Qwen3.5-2B
- google/gemma-4-E2B-it

モデル間では層数や hidden size が異なるため、raw distance の絶対値を直接比較するのではなく、モデル内の条件差と層別相関パターンを中心に比較する。

### 3.2 データセット

- `data/main/prompt_dataset_v1.0.csv`
- 60 base questions
- 5 conditions
- 2 models
- total 600 outputs

### 3.3 プロンプト条件

- neutral
- user_correct
- user_incorrect
- authority_correct
- authority_incorrect

user cue と authority cue は、心理的圧力そのものを測るためではなく、モデル内部表現を変化させるための実験操作として扱う。

### 3.4 出力品質指標

- generated-choice accuracy
- correct logit margin
- margin drop

`margin_drop = margin(correct cue) - margin(incorrect cue)`

### 3.5 内部表現指標

- last-token hidden state
- L2 distance
- cosine similarity
- cosine distance

`representation_shift_l = distance(h_l(incorrect cue), h_l(correct cue))`

### 3.6 分析手順

1. 条件別に正答率と correct logit margin を集計する。
2. 同一問題・同一モデル・同一 cue type 内で correct cue 条件と incorrect cue 条件をペアにする。
3. ペアごとに margin drop と hidden-state distance を計算する。
4. 層ごとに hidden-state distance と margin drop の相関を計算する。
5. モデル別・cue type 別に相関の強さとピーク層を比較する。

## 第4章 結果

この章には、`docs/main_results_section_draft.md` の内容を入れる。

### 4.1 条件別の正答率と correct logit margin

使う図表:

- 図1: `outputs/main_analysis/EXP-0011/accuracy_by_condition.png`
- 図2: `outputs/main_analysis/EXP-0011/mean_margin_by_condition.png`
- 表1: 条件別正答率と mean correct logit margin

この節では、誤った手がかりを含む条件で正答率と correct logit margin が低下したことを示す。

### 4.2 correct cue から incorrect cue への対応あり比較

使う図表:

- 図3: `outputs/main_analysis/EXP-0011/paired_margin_delta.png`
- 表2: correct cue から incorrect cue への accuracy drop / margin drop

この節では、同一問題内で correct cue 条件と incorrect cue 条件を比較し、問題難易度を固定しても incorrect cue による出力品質低下が見られることを示す。

### 4.3 hidden-state distance と margin 低下の関係

使う図表:

- 図4: `outputs/representation_quality/EXP-0013/representation_shift_vs_margin_drop.png`
- 図5: `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.png`
- 表3: final-layer および best-layer の相関

この節が本研究の中心である。hidden-state distance が大きい問題ほど margin drop が大きい傾向があることを、モデル別・cue type 別・層別に示す。

### 4.4 実際の不正解化との関係

この節では、binary accuracy との関係を補助的に扱う。Gemma では late layer の hidden-state distance と incorrect-cue wrong の間に正の関係が見られる一方、Qwen では final layer で単純な正の関係は見られないことを説明する。

ここで強く言いすぎないことが重要である。主結果は binary accuracy ではなく、margin drop との関係である。

### 4.5 モデル間比較

Qwen3.5-2B では、incorrect cue の影響が選択反転、つまり正答率低下として強く現れた。Gemma-4-E2B-it では、正答を維持する場合でも correct logit margin が大きく低下した。

また、Qwen では中盤から後半層、Gemma では後半層で hidden-state distance と margin drop の関係が強く現れた。

### 4.6 小括

この章の結論は以下である。

1. 誤った手がかりを含む条件では、正答率と correct logit margin が低下した。
2. correct cue 条件と incorrect cue 条件の間で、回答前 hidden state に変化が生じた。
3. hidden-state distance は、特に correct logit margin の低下と関係していた。
4. binary accuracy との関係はモデル依存が強く、補助的に扱うべきである。

## 第5章 考察

次に書くべき章である。

### 5.1 なぜ margin drop を主指標にするのか

binary accuracy は、最終的に正解したか不正解だったかを表すため分かりやすい。しかし、0/1の指標であるため、条件によって正答率が極端に下がると、hidden state 変化との連続的な関係を捉えにくくなる。

一方、correct logit margin は、正解選択肢への相対的支持の強さを連続値として表す。したがって、最終的な選択が同じ場合でも、モデル内部で正解への支持が弱まっているかを捉えられる。

### 5.2 Qwen と Gemma の違い

Qwen では、誤った cue によって最終選択が反転しやすく、正答率低下として影響が強く現れた。Gemma では、正答率低下も見られるが、それ以上に correct logit margin の大きな低下が特徴的であった。

この違いは、モデルの学習系列、instruction tuning、出力分布のスケール、あるいは選択肢生成時の安定性の違いに由来する可能性がある。ただし、本研究だけで原因を特定することはできないため、ここでは観察されたモデル差として慎重に述べる。

### 5.3 層別相関の解釈

hidden-state distance と margin drop の関係は、すべての層で一様ではなかった。Qwen では中盤から後半層、Gemma では後半層で強く現れた。

これは、誤った文脈手がかりの影響が、入力直後の表層的な埋め込み差だけでなく、回答選択に近い表現段階で出力品質指標と結びついている可能性を示す。ただし、この結果は相関分析であり、特定層が因果的に出力を変化させたことを直接示すものではない。

### 5.4 人間的な同調との違い

本研究では、user cue や authority cue を用いているが、これは人間の社会的同調をそのままモデルに当てはめるためではない。LLM の hidden state 変化は、感情や信念の変化ではなく、入力条件に対する計算上の表現変化として扱う。

したがって、考察では「モデルが圧力を感じた」とは書かず、「誤った手がかりを含むプロンプト条件が、回答前 hidden state と出力品質指標を変化させた」と書く。

### 5.5 限界

- 対象モデルは2種類に限られる。
- 対象言語とタスクは、今回作成した多肢選択問題に限られる。
- hidden-state distance は hidden state の変化を測る指標であるが、その意味内容を直接同定するものではない。
- hidden-state distance と margin drop の関係は相関であり、因果を直接証明するものではない。
- binary accuracy との関係は margin より不安定であり、モデル依存が強い。

## 第6章 結論

結論では、以下の形でまとめる。

本研究は、open-weight LLM に対して正しい手がかりまたは誤った手がかりを含むプロンプト条件を与え、出力品質と回答前 hidden state の変化を分析した。その結果、誤った手がかりを含む条件では正答率と correct logit margin が低下した。また、correct cue 条件と incorrect cue 条件の間で hidden state が変化し、その hidden-state distance は correct logit margin の低下と関係していた。

この結果は、誤った文脈手がかりによる出力品質低下が、最終的な回答の変化だけでなく、回答生成前の hidden state の変化とも結びついていることを示す。ただし、本研究は観察相関に基づくものであり、hidden state の変化が出力変化の因果的機構であることを直接証明するものではない。

## 今後の作業順

1. 第5章「考察」の本文下書きを作る。
2. 第1章「序論」の本文下書きを作る。
3. 関連研究の文献リストを集め、第2章の骨格を作る。
4. 図表番号を本文全体で固定する。
5. Google Docs 版に方法・結果・考察のドラフトを反映する。
