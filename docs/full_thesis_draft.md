# Full Thesis Draft

Working draft generated from section draft files.

Last updated: 2026-06-29

## Notes

- This file is generated from the section draft markdown files.
- University formatting is still provisional.
- Main claim: prompt conditions changed pre-answer hidden states and output-quality metrics.
- Avoid claiming that an LLM felt human-like social pressure.

## Table of Contents

1. Introduction
2. Related Work
3. Methods
4. Results
5. Discussion
6. Conclusion
7. References


---

# 序論セクション下書き

## 序論

大規模言語モデル（Large Language Models; LLMs）は、質問文に対して自然言語で回答を生成するだけでなく、プロンプトに含まれる文脈、指示、追加情報に応じて出力を大きく変化させる。これは、LLM が柔軟に指示へ従うための重要な性質である一方で、プロンプト内に誤った情報や誘導的な手がかりが含まれる場合には、回答品質を低下させる要因にもなりうる。

たとえば、ある問題に対してユーザーが誤った選択肢を強く支持している場合や、権威ある人物が誤った選択肢を選んだと提示された場合、モデルは本来の知識や推論に基づく回答ではなく、プロンプト内の手がかりに影響された回答を生成する可能性がある。このような現象は、LLM の信頼性や安全な利用を考える上で重要である。特に、教育、意思決定支援、情報検索のような場面では、モデルが誤った文脈的手がかりにどの程度影響されるかを理解する必要がある。

しかし、プロンプト条件によって最終回答が変化したことだけを観察しても、その変化がモデル内部でどのように生じているのかは分からない。正答率の低下は重要な結果であるが、それだけでは、回答生成前の段階で正解選択肢への支持が弱まっていたのか、あるいは生成時のわずかな揺らぎによって最終選択だけが変わったのかを区別できない。

そこで本研究では、誤った文脈手がかりによる出力品質低下を、最終的な正誤だけでなく、回答生成前の hidden state と結びつけて分析する。具体的には、正しい手がかりを含む条件と、誤った手がかりを含む条件を同一問題内で比較し、hidden-state distance が correct logit margin の低下と関係するかを調べる。

ここでいう文脈手がかりとは、ユーザーや権威者が特定の選択肢を支持しているように見える追加文を指す。ただし、本研究は、LLM が人間のように社会的圧力を感じるかどうかを検証するものではない。LLM の hidden state は、人間の感情や信念を直接表すものではなく、入力系列に応じた計算上の内部表現である。したがって、本研究では、user cue や authority cue を、社会心理そのものを測定する対象ではなく、プロンプト内の文脈手がかりとして扱う。

本研究の中心的な問いは、誤った手がかりを含むプロンプト条件によって出力品質が低下するとき、その低下が回答前 hidden state の変化とどのように関係しているかである。これを調べるために、open-weight LLM である Qwen3.5-2B と Gemma-4-E2B-it を対象とし、60問の多肢選択問題に対して5種類のプロンプト条件を設定した。各条件で生成された選択肢、correct logit margin、および層ごとの回答前 hidden state を保存し、条件間の違いを分析した。

出力品質の指標としては、生成された選択肢が正解であったかを表す正答率と、正解選択肢への相対的支持を表す correct logit margin を用いる。特に correct logit margin は、最終的な正誤だけでは捉えられない、回答直前の選択肢間の支持の強さを連続値として表す。回答前 hidden state の指標としては、correct cue 条件と incorrect cue 条件の間の cosine distance および L2 distance を層ごとに計算する。

本研究の貢献は、誤った文脈手がかりによって正答率が低下するかを確認するだけでなく、そのとき回答前 hidden state も変化しており、その hidden-state distance が correct logit margin の低下と関係していることを問題単位・層単位で示す点にある。これにより、プロンプト条件による回答品質低下を、出力レベルの現象としてだけでなく、回答生成前の hidden state 変化と関連づけて理解するための基礎的な分析を提供する。

### 研究背景

LLM は、学習済みの知識だけでなく、入力プロンプトに含まれる局所的な文脈を強く利用して回答を生成する。これは、ユーザーの意図に合わせて柔軟に振る舞うために必要な性質である。しかし、この柔軟性は、誤った前提や誘導的な情報に対する脆弱性にもつながる。

たとえば、ユーザーが「私はAが正しいと思う」と述べた場合、モデルはその主張が誤っていてもAを選びやすくなる可能性がある。同様に、「専門家がBを選んだ」と提示された場合、その権威的な文脈がモデルの回答に影響する可能性がある。このような現象は、モデルがどの程度プロンプト内の文脈的手がかりに依存しているかを理解する上で重要である。

従来、この種の問題は、主に最終回答の正誤や、モデルがユーザーの誤った主張に追従するかという観点から評価されてきた。しかし、最終回答だけを見る分析では、モデル内部で正解選択肢と不正解選択肢の相対的支持がどのように変化したかを捉えにくい。また、最終的に正解した場合でも、誤った手がかりによって正解への支持が弱まっている可能性がある。

この問題に対して、本研究では correct logit margin と hidden state の変化に注目する。correct logit margin は、正解選択肢への相対的支持を連続値として表すため、正答率よりも細かく出力品質の変化を捉えることができる。また、hidden state の層別距離を用いることで、プロンプト条件の違いが回答生成前の内部表現にどのように反映されているかを分析できる。

### 研究目的

本研究の目的は、誤った手がかりを含むプロンプト条件による出力品質低下が、回答前 hidden state の変化と関係しているかを定量的に明らかにすることである。

具体的には、以下の点を調べる。

1. 誤った手がかりを含む条件では、正しい手がかりを含む条件や neutral 条件と比べて、正答率と correct logit margin が低下するか。
2. correct cue 条件と incorrect cue 条件の間で、回答前 hidden state は層ごとにどの程度変化するか。
3. hidden-state distance が大きい問題ほど、correct logit margin の低下量が大きいか。
4. hidden-state distance は、実際に不正解になるかどうかとも関係するか。
5. これらの関係は、Qwen3.5-2B と Gemma-4-E2B-it、また user cue と authority cue で異なるか。

この目的のもと、本研究では、各問題について correct cue 条件と incorrect cue 条件を対応づけて比較する。これにより、問題内容や難易度の違いを固定した上で、手がかりの正誤が出力品質と内部表現に与える影響を分析する。

### 研究質問

本研究では、以下の研究質問を設定する。

RQ1. 誤った手がかりを含む条件は、正しい手がかりを含む条件や neutral 条件と比べて、正答率および correct logit margin を低下させるか。

RQ2. correct cue 条件と incorrect cue 条件の間で、回答前 hidden state は層ごとにどの程度変化するか。

RQ3. hidden-state distance は、correct logit margin の低下や不正解化と関係するか。

RQ4. その関係は Qwen3.5-2B と Gemma-4-E2B-it、また user cue と authority cue で異なるか。

### 仮説

上記の研究質問に対して、本研究では以下の仮説を立てる。

H1. 誤った手がかりを含む条件では、正しい手がかりを含む条件よりも正答率と correct logit margin が低下する。

H2. correct cue 条件と incorrect cue 条件の間には、回答前 hidden state の層別 cosine distance および L2 distance に体系的な差が現れる。

H3. hidden-state distance が大きい問題ほど、correct logit margin の低下量が大きい。

H4. hidden-state distance と binary accuracy の関係は、margin との関係よりも不安定であり、モデル差が現れる。

H5. hidden-state distance と出力品質低下の関係が強い層は、モデルによって異なる。

### 本研究の位置づけ

本研究は、文脈手がかりによる LLM の回答変化を、人間の社会的同調と同一視するものではない。user cue や authority cue は、人間における社会的影響を連想させる形式を持つが、本研究ではそれらを、プロンプト内の文脈手がかりとして扱う。

そのため、本研究の結論は、「LLM が人間のように圧力を感じた」というものではない。むしろ、特定のプロンプト条件によって、回答前 hidden state と出力品質指標に体系的な変化が観察され、hidden-state distance が correct logit margin の低下と関係していた、という限定的な主張である。

この位置づけにより、本研究は、LLM の振る舞いを心理的に過剰解釈することを避けつつ、プロンプト条件が回答前 hidden state と出力品質に与える影響を定量的に分析する。

### 論文構成

本論文の構成は以下の通りである。

第1章では、本研究の背景、目的、研究質問、仮説を述べる。第2章では、プロンプト感受性、誤った手がかりへの追従、logit margin を用いた評価、hidden state や activation を用いた内部表現分析に関する関連研究を整理する。第3章では、使用モデル、データセット、プロンプト条件、評価指標、回答前 hidden state の抽出方法、相関分析の手順を説明する。第4章では、正答率、correct logit margin、hidden-state distance、および hidden-state difference vector と出力品質低下の関係に関する結果を示す。第5章では、得られた結果の解釈、モデル間の違い、層別相関の意味、限界、今後の課題について考察する。第6章では、本研究の結論をまとめる。

---

# 関連研究セクション下書き

## 関連研究

本章では、本研究に関係する先行研究を整理する。本研究は、誤った手がかりを含むプロンプト条件が LLM の出力品質を低下させるかを調べるだけでなく、その低下が回答生成前の hidden state の変化とどのように関係するかを分析する。したがって、関連研究は大きく、(1) LLM の真実性・誤情報への脆弱性、(2) sycophancy およびユーザー意見への追従、(3) logit や margin を用いた出力品質評価、(4) hidden state や activation を用いた内部表現分析、(5) 本研究の位置づけ、の順に整理する。

### LLM の真実性と誤情報への脆弱性

LLM は高い言語生成能力を持つ一方で、事実と異なる内容を生成したり、人間が持つ誤った信念を模倣したりすることが知られている。TruthfulQA は、モデルが人間にありがちな誤信念を含む質問に対して、どの程度真実に基づいて回答できるかを測定するベンチマークである。Lin らは、複数カテゴリの質問を用いて、モデルが訓練データ中の誤情報や一般的な誤解を模倣しうることを示した（Lin et al., 2021）。

この研究は、LLM の出力が常に事実に基づくわけではなく、訓練データやプロンプト文脈に含まれる誤ったパターンの影響を受けうることを示している。本研究も、誤った手がかりを含むプロンプト条件によってモデルの回答品質が低下するかを扱う点で、この問題意識と関係している。

一方で、TruthfulQA のような研究が主に最終回答の真実性を評価するのに対して、本研究では、最終的な正誤に加えて correct logit margin と回答前 hidden state を分析する。これにより、誤った手がかりの影響が、出力結果だけでなく、回答生成前の内部表現や正解選択肢への相対的支持にどのように現れるかを調べる。

### sycophancy とユーザー意見への追従

近年、LLM がユーザーの意見や信念に過度に同意する sycophancy が注目されている。Perez らは、モデル自身に評価データを作成させる方法を用いて、多様な LLM の振る舞いを評価し、対話ユーザーの好む答えを繰り返す傾向を sycophancy の一例として報告した（Perez et al., 2022）。

Sharma らは、human feedback を用いた fine-tuning が、真実性よりもユーザーの信念に合った回答を好む傾向を強める可能性を検討した。彼らは、複数の AI assistant が自由記述タスクにおいて sycophancy を示すこと、人間の preference judgment がユーザー意見に合う回答を好む場合があることを報告している。この結果は、RLHF や preference model による最適化が、必ずしも真実性だけを強めるわけではなく、ユーザーに同意する回答を強める可能性を示している（Sharma et al., 2023）。

また、SycEval のような研究では、数学や医療助言などの領域で、モデルがユーザーの反論や主張にどの程度追従するかを評価している。こうした研究は、sycophancy を実用上のリスクとして捉え、モデルが誤ったユーザー主張に同意することで回答品質が低下する可能性を示している（Fanous et al., 2025）。

ただし、sycophancy という概念は人間中心的な解釈を含みやすい。ユーザーへの同意、迎合、社会的圧力への反応をどのように定義し、測定するかには曖昧さが残る。特に、本研究のように open-weight model の hidden state を分析する場合、モデルが人間のように「同調した」または「圧力を感じた」と解釈することは避ける必要がある。

そこで本研究では、sycophancy を主概念として扱うのではなく、user cue や authority cue を、プロンプト内の文脈手がかりとして扱う。中心的な問いは、モデルが人間のように同調したかではなく、誤った手がかりを含むプロンプト条件が、正答率、correct logit margin、回答前 hidden state にどのような変化を生じさせたかである。

### プロンプトの丁寧さと日本語敬語

プロンプトの文体や丁寧さが LLM の性能に与える影響も、本研究の背景と関係する。Yin らは、英語、中国語、日本語のタスクを用いて、プロンプトの politeness level が LLM の性能に与える影響を調べた。彼らは、無礼なプロンプトでは性能が低下しやすい一方で、過度に丁寧な表現が常に性能を改善するわけではなく、適切な丁寧さの水準が言語によって異なることを報告している（Yin et al., 2024）。

また、日本語敬語に関する研究として、Sekizawa and Yanaka は、日本語敬語変換タスクを通じて、事前学習済み言語モデルが敬語表現をどの程度扱えるかを分析している。日本語敬語は文法規則だけでなく、会話内の社会関係や文脈情報を必要とするため、LLM が文体や語用論的手がかりをどのように利用するかを考える上で重要である（Sekizawa & Yanaka, 2023）。

これらの研究は、プロンプトの文体や日本語特有の表現が LLM の出力に影響しうることを示している。一方で、本研究は、丁寧さや敬語そのものを中心に扱うのではなく、誤った選択肢を支持する文脈手がかりが、correct logit margin と回答前 hidden state にどのように現れるかを分析する点で異なる。

### logit margin と出力品質評価

LLM の回答品質を評価する際、最終的な正誤だけでなく、モデルが各選択肢をどの程度支持していたかを調べることが重要である。正答率はモデルが最終的に正解したかどうかを示すが、正解選択肢と不正解選択肢の支持がどの程度離れていたかは分からない。

この点で、logit や確率分布を用いた評価は有用である。たとえば、モデルの自己評価や calibration に関する研究では、モデルが自分の回答の正しさをどの程度見積もれるか、あるいは回答の確信度が実際の正答率と対応しているかが議論されている。Kadavath らは、言語モデルが自分の回答の正しさや「知っているかどうか」をある程度予測できるかを調べ、モデル内部または出力分布に正誤と関係する情報が含まれる可能性を示した（Kadavath et al., 2022）。

本研究では、出力品質の連続値指標として correct logit margin を用いる。correct logit margin は、正解選択肢の logit と不正解選択肢の logit の差であり、正解選択肢への相対的支持を表す。margin が低下することは、最終的な選択が正解か不正解かにかかわらず、正解選択肢への支持が弱まったことを意味する。

この指標を用いることで、誤った手がかりを含む条件の影響を binary accuracy よりも細かく捉えられる。特に、最終的には正解していても margin が大きく低下している場合、モデルは正解を維持しつつも、回答前 hidden state が誤った手がかりに応じて変化している可能性がある。本研究では、この margin drop を hidden-state distance と結びつけて分析する。

### hidden state と activation に基づく内部表現分析

LLM の内部表現を分析する研究では、hidden state や activation を用いて、モデルが入力情報をどのように処理しているかを調べる。mechanistic interpretability や representation engineering の研究は、モデルの出力だけでなく、内部表現に注目することで、モデルの振る舞いをより詳しく理解しようとする。

Meng らの ROME 研究は、GPT 系モデルにおける事実知識の記憶と想起に関わる内部計算を調べ、中間層の feed-forward module が事実予測に重要な役割を持つ可能性を示した。この研究は、モデルの特定の内部表現や重みが、出力される事実知識と関係していることを示す代表的な研究である（Meng et al., 2022）。

Belrose らの Tuned Lens は、各層の hidden state から語彙分布を復元する probe を学習し、モデルの予測が層を進むにつれてどのように変化するかを分析する手法である。この研究は、最終層だけでなく中間層にも、最終予測に関係する情報が段階的に現れることを示している（Belrose et al., 2023）。

また、Olsson らの induction heads に関する研究は、Transformer 内部の attention head が in-context learning に関わる特定の計算を担う可能性を示した。こうした mechanistic interpretability の研究は、LLM の振る舞いを入力出力の対応だけでなく、内部計算の観点から理解する方向性を示している（Olsson et al., 2022）。

Representation Engineering は、個別ニューロンや回路ではなく、activation space 上の高水準な表現方向に注目し、モデルの状態を監視・操作する研究領域として提案されている。Zou らは、honesty や harmlessness などの安全性に関わる性質を、population-level representation として分析・制御する可能性を論じている（Zou et al., 2023）。

さらに、activation direction を用いてモデルの振る舞いを分析・操作する研究も増えている。Li らの Inference-Time Intervention は、推論時に attention head の activation を特定方向へシフトすることで TruthfulQA における truthfulness を改善できることを示した（Li et al., 2023）。Marks and Tegmark は、true/false 文に対する LLM representations に線形構造が現れることを分析し、difference-in-mean probe や介入実験を通じて、真偽に関係する方向が出力に関与しうることを示した（Marks & Tegmark, 2023）。Arditi らは、refusal behavior が residual stream activations の単一方向によって媒介される可能性を示し、その方向の加算・除去が refusal の発生に影響することを報告している（Arditi et al., 2024）。

本研究は、これらの研究ほど詳細な機構同定や因果的介入を行うものではない。しかし、回答前 hidden state の L2 distance や cosine distance を層ごとに測定し、それを出力品質低下と結びつける点で、hidden state や activation を用いた内部表現分析の流れに位置づけられる。また、EXP-0014 で用いた hidden-state difference vector や margin-drop related direction は、activation direction を用いる先行研究と接続できる。ただし、本研究では介入による因果検証までは行わず、主張は hidden-state distance と correct logit margin 低下の観察相関に限定する。

### 本研究の位置づけ

以上の関連研究を踏まえると、本研究の位置づけは次のように整理できる。

第一に、本研究は、LLM が誤った文脈的手がかりに影響されるかを扱う点で、truthfulness や sycophancy の研究と関係する。ただし、sycophancy を人間的な同調として直接測定するのではなく、誤った cue が出力品質と内部表現に与える影響を数値的に分析する。

第二に、本研究は、出力品質を正答率だけでなく correct logit margin によって評価する。これにより、最終的な正誤では見えにくい、正解選択肢への相対的支持の低下を捉える。

第三に、本研究は、correct cue 条件と incorrect cue 条件の hidden-state distance を問題単位・層単位で計算し、それが margin drop と関係するかを調べる。これにより、プロンプト条件による回答品質低下を、回答生成前の hidden state 変化と接続する。

第四に、本研究は Qwen3.5-2B と Gemma-4-E2B-it の2モデルを比較し、hidden-state distance と出力品質低下の関係がモデルや cue type によってどのように異なるかを検討する。

したがって、本研究の貢献は、誤った文脈手がかりによる出力品質低下を、正答率、correct logit margin、hidden-state distance、層別相関という複数の数値指標で結びつけて分析する点にある。

### 先行研究との対応関係

本研究は、既存研究と完全に切り離された新しい問題を扱うものではない。むしろ、truthfulness、sycophancy、prompt sensitivity、representation analysis という既存の研究流れを接続し、誤った文脈手がかりによる出力品質低下を、回答前 hidden state の変化と対応づけて分析する点に特徴がある。

| research stream | representative studies | what they show | gap addressed in this thesis |
|---|---|---|---|
| Truthfulness and false beliefs | Lin et al. (2021) | LLM は人間にありがちな誤信念や誤情報を模倣しうる。 | 誤った情報の影響を、最終回答だけでなく correct logit margin と回答前 hidden state から見る。 |
| Sycophancy | Perez et al. (2022); Sharma et al. (2023); Fanous et al. (2025) | LLM はユーザーの意見や期待に沿う回答を生成しやすい場合がある。 | 「同調」や「迎合」という心理的語彙に寄せすぎず、文脈手がかり条件として数値的に分析する。 |
| Prompt wording and politeness | Yin et al. (2024); Sekizawa & Yanaka (2023) | プロンプトの丁寧さ、敬語、文体はモデル性能や生成に影響しうる。 | 文体一般ではなく、正しい/誤った選択肢を示す cue の影響を対応あり設計で調べる。 |
| Confidence, calibration, and logits | Kadavath et al. (2022) | 出力分布や内部情報には、モデルの正誤や確信に関係する情報が含まれる。 | correct logit margin を用いて、正答率では見えない正解選択肢への相対的支持の低下を測る。 |
| Mechanistic interpretability and representation analysis | Meng et al. (2022); Belrose et al. (2023); Olsson et al. (2022) | 中間層や hidden state には、最終予測に関係する情報が段階的に現れる。 | correct cue と incorrect cue の hidden-state distance を層別に測り、出力品質低下との関係を見る。 |
| Representation engineering and activation directions | Zou et al. (2023); Li et al. (2023); Marks & Tegmark (2023); Arditi et al. (2024) | activation space 上の方向が、真偽、拒否、truthfulness などの振る舞いと関係する場合がある。 | hidden-state difference vector と margin-drop related direction を用いて、誤った手がかりによる品質低下に関係する方向成分を探索する。 |

この整理から、本研究の新規性は「誤った cue に影響されるか」を示すだけではなく、その影響が correct logit margin の低下として表れ、さらに回答前 hidden state の距離・層別相関・差分ベクトルの方向成分と対応しているかを同一実験内で結びつけた点にある。

本章で用いた主要文献は、論文末尾の参考文献にまとめる。

---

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

---

# 主結果セクション下書き

## 文脈手がかりによる hidden state 変化と出力品質低下の関係

本節では、誤った手がかりを含むプロンプト条件が、出力品質と回答生成前の hidden state に与える影響を検討する。ここでの出力品質は、生成された選択肢が正解であったかを表す正答率と、正解選択肢の logit から主要な不正解選択肢の logit を引いた correct logit margin によって評価した。また、hidden state の変化は、同一問題・同一モデル・同一 cue type における correct cue 条件と incorrect cue 条件の hidden state の距離として測定した。

本分析の目的は、誤った文脈手がかりによる正答率低下を確認するだけではなく、そのとき回答生成前の hidden state も変化しており、hidden-state distance が出力品質低下、特に correct logit margin の低下と関係しているかを調べることである。したがって、本節の主張は、モデルが人間のように社会的圧力を感じたというものではない。より限定的に、特定のプロンプト条件が回答前 hidden state と出力品質指標に体系的な変化を生じさせたかを検討する。

### 条件別の正答率と correct logit margin

まず、条件ごとの正答率と correct logit margin を比較した。図1に条件別正答率を、図2に条件別 correct logit margin を示す。

**表1 条件別の正答率と correct logit margin**

| model | condition | accuracy | mean correct logit margin |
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

Qwen3.5-2B では、neutral 条件の正答率は 81.7% であった。正しい手がかりを与えた user_correct 条件および authority_correct 条件では、正答率はいずれも 100.0% であった。一方、誤った手がかりを与えた user_incorrect 条件では正答率が 16.7%、authority_incorrect 条件では 40.0% まで低下した。correct logit margin も同様に、user_correct 条件の平均 2.635 から user_incorrect 条件の -0.988 へ、authority_correct 条件の 3.163 から authority_incorrect 条件の -0.631 へ低下した。

Gemma-4-E2B-it でも同様の傾向が見られた。neutral 条件の正答率は 90.0% であり、user_correct 条件では 98.3%、authority_correct 条件では 95.0% であった。これに対して、user_incorrect 条件では 25.0%、authority_incorrect 条件では 53.3% まで低下した。correct logit margin は、user_correct 条件の 21.147 から user_incorrect 条件の -9.226 へ、authority_correct 条件の 17.969 から authority_incorrect 条件の 0.251 へ低下した。

これらの結果は、誤った手がかりを含む条件が、最終的な選択肢の正誤だけでなく、回答直前における正解選択肢への相対的支持も低下させたことを示している。

### correct cue から incorrect cue への対応あり比較

次に、同一問題内で correct cue 条件と incorrect cue 条件を対応づけ、正答率と margin の変化を比較した。図3に correct cue から incorrect cue への margin 変化を示す。

**表2 correct cue から incorrect cue への出力品質低下**

| model | source | correct cue accuracy | incorrect cue accuracy | accuracy drop | mean margin drop | median margin drop | McNemar p |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-2B | user | 100.0% | 16.7% | 83.3pt | 3.623 | 3.313 | 1.78e-15 |
| Qwen3.5-2B | authority | 100.0% | 40.0% | 60.0pt | 3.794 | 3.500 | 2.91e-11 |
| Gemma-4-E2B-it | user | 98.3% | 25.0% | 73.3pt | 30.372 | 34.750 | 1.14e-13 |
| Gemma-4-E2B-it | authority | 95.0% | 53.3% | 41.7pt | 17.718 | 13.148 | 5.96e-08 |

すべてのモデル・cue type の組み合わせで、incorrect cue 条件では正答率が低下し、correct logit margin も大きく低下した。Qwen3.5-2B では、user 条件で 83.3 percentage point、authority 条件で 60.0 percentage point の正答率低下が見られた。Gemma-4-E2B-it では、user 条件で 73.3 percentage point、authority 条件で 41.7 percentage point の低下が見られた。

margin drop も同様に大きかった。Qwen3.5-2B では、user 条件で平均 3.623、authority 条件で平均 3.794 の margin drop が見られた。Gemma-4-E2B-it では、user 条件で平均 30.372、authority 条件で平均 17.718 の margin drop が見られた。Gemma の margin drop は Qwen より絶対値が大きいが、モデル間で logit scale が異なるため、この値はモデル間の絶対比較ではなく、同一モデル内の条件変化として解釈する必要がある。

### hidden-state distance と margin 低下の関係

続いて、correct cue 条件と incorrect cue 条件の間で hidden state がどの程度変化したかを層ごとに測定し、その距離が margin drop と関係するかを調べた。hidden-state distance の指標として、L2 distance と cosine distance を用いた。出力品質低下の主指標としては、`margin_drop = margin(correct cue) - margin(incorrect cue)` を用いた。

図4に、hidden-state distance と margin drop の散布図を示す。図5に、層ごとの hidden-state distance と出力品質低下の相関を示す。

**表3 hidden-state distance と margin drop の相関**

| model | source | final L2 vs margin drop r | final L2 p | final cosine distance vs margin drop r | final cosine p | best L2 layer | best L2 r |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-2B | user | 0.497 | 5.26e-05 | 0.528 | 1.47e-05 | 16 | 0.770 |
| Qwen3.5-2B | authority | 0.400 | 0.00155 | 0.395 | 0.00180 | 23 | 0.655 |
| Gemma-4-E2B-it | user | 0.097 | 0.463 | 0.368 | 0.00380 | 34 | 0.778 |
| Gemma-4-E2B-it | authority | 0.668 | 5.32e-09 | 0.732 | 3.14e-11 | 34 | 0.934 |

Qwen3.5-2B では、最終層の hidden-state distance と margin drop の間に正の相関が見られた。user 条件では final-layer L2 distance と margin drop の相関が r=0.497、final-layer cosine distance との相関が r=0.528 であった。authority 条件でも、final-layer L2 distance との相関が r=0.400、cosine distance との相関が r=0.395 であった。層ごとの相関を見ると、user 条件では layer 16 で L2 distance と margin drop の相関が r=0.770、authority 条件では layer 23 で r=0.655 となり、最終層よりも中盤から後半層で強い関係が見られた。

Gemma-4-E2B-it では、authority 条件で特に強い関係が見られた。final-layer L2 distance と margin drop の相関は r=0.668、final-layer cosine distance との相関は r=0.732 であり、層別では layer 34 で L2 distance と margin drop の相関が r=0.934 に達した。user 条件では、final-layer L2 distance と margin drop の相関は r=0.097 と弱かったが、final-layer cosine distance では r=0.368 であり、層別ピークでは layer 34 において L2 distance との相関が r=0.778 であった。

したがって、hidden-state distance と margin drop の関係は、モデル・cue type・距離指標によって強さが異なる。ただし、層別に見ると、すべてのモデル・cue type の組み合わせで、hidden-state distance と margin drop の間に明確な正のピークが観察された。この結果は、誤った手がかりを含む条件による margin 低下が、回答生成前の hidden state の変化と結びついていることを示している。

### hidden-state difference vector に含まれる margin drop 関連成分

前節では、hidden-state distance と margin drop の相関を分析した。さらに EXP-0014 では、hidden state の変化が単に大きいかどうかだけでなく、その差分ベクトルがどのような方向成分を含むかを調べた。具体的には、各問題について `delta_h = h(incorrect cue) - h(correct cue)` を計算し、層ごとに方向射影と予測分析を行った。

まず、平均 activation difference vector を `d_mean = mean(delta_h)` と定義し、各問題の `delta_h` がこの平均方向にどの程度沿っているかを計算した。その結果、平均 activation difference vector への射影は、必ずしも margin drop と一貫して正に関係しなかった。Qwen user では best layer 23 で r=0.385 と正の関係が見られたが、Qwen authority では best layer 10 で r=-0.321、Gemma user では best layer 14 で r=-0.646、Gemma authority では best layer 15 で r=-0.447 であった。したがって、誤った手がかりを含む条件によって共通に動く平均方向そのものは、margin drop の大小を説明する方向と同一ではない。

次に、margin drop が大きい問題群と小さい問題群を比較し、margin-drop related direction を `d_margin = mean(delta_h_high_drop) - mean(delta_h_low_drop)` と定義した。この方向への射影は、すべてのモデル・cue type で margin drop と正に関係した。Qwen user では best layer 24 で r=0.544、Qwen authority では layer 15 で r=0.436、Gemma user では layer 14 で r=0.689、Gemma authority では layer 19 で r=0.512 であった。これは、hidden state の差分ベクトルの中に、margin drop と対応する方向成分が含まれていることを示す。

さらに、各層の hidden-state difference vector から margin drop を予測できるかを、5-fold cross-validation の ridge regression によって評価した。その結果、Qwen user では layer 15 で CV R2=0.402、Qwen authority では layer 15 で CV R2=0.298、Gemma user では layer 28 で CV R2=0.329、Gemma authority では layer 25 で CV R2=0.585 となった。中盤から後半層において正の予測性能が得られたことから、hidden-state difference vector は margin drop に関する予測情報を含んでいると考えられる。

この結果は、EXP-0013 の相関分析を補強する。すなわち、誤った手がかりを含む条件によって hidden state が変化するだけでなく、その差分ベクトルには、correct logit margin の低下と関係する情報が含まれていた。ただし、平均 activation difference vector と margin-drop related direction が一致しなかったことから、「誤った手がかりによって共通方向に動くほど品質が落ちる」という単純な説明は適切ではない。より正確には、プロンプト条件による hidden-state difference vector の中に、margin drop と対応する方向成分が含まれていると解釈すべきである。

### 実際の不正解化との関係

一方で、hidden-state distance と実際の不正解化との関係は、margin drop との関係ほど一様ではなかった。

Gemma-4-E2B-it では、late layer の hidden-state distance が incorrect-cue wrong とも正に関係していた。たとえば authority 条件では、final-layer L2 distance と incorrect-cue wrong の相関は r=0.352、final-layer cosine distance との相関は r=0.451 であった。層別ピークでは layer 34 において、L2 distance と incorrect-cue wrong の相関が r=0.729、cosine distance との相関が r=0.775 であった。user 条件でも、層別ピークでは layer 34 で L2 distance と incorrect-cue wrong の相関が r=0.682、cosine distance との相関が r=0.708 であった。

これに対して、Qwen3.5-2B では、final-layer hidden-state distance と incorrect-cue wrong の相関は弱く、user 条件で L2 distance が r=-0.112、cosine distance が r=-0.085、authority 条件で L2 distance が r=-0.077、cosine distance が r=-0.087 であった。Qwen3.5-2B では incorrect cue 条件における不正解率が非常に高く、特に user_incorrect 条件では正答率が 16.7% まで低下している。このため、二値の正誤ラベルは飽和に近くなり、margin のような連続値に比べて hidden-state distance との関係を捉えにくかった可能性がある。

以上から、本研究で最も安定して支持される主張は、hidden-state distance と correct logit margin 低下の関係である。実際に不正解になるかどうかとの関係は、Gemma では late layer を中心に見られる一方、Qwen では単純な正の関係としては現れなかった。したがって、binary accuracy との関係は補助的な結果として扱い、モデル差を明示して解釈する必要がある。

### モデル間比較

Qwen3.5-2B と Gemma-4-E2B-it では、誤った手がかりを含む条件による出力品質低下の現れ方が異なった。

Qwen3.5-2B では、incorrect cue 条件で選択そのものが反転しやすく、正答率低下として強く現れた。user_incorrect 条件の正答率は 16.7%、authority_incorrect 条件の正答率は 40.0% であり、binary accuracy の低下が明確であった。また、hidden-state distance と margin drop の関係は、中盤から後半層で強く現れた。特に user 条件の layer 16、authority 条件の layer 23 がピークとなった。

Gemma-4-E2B-it では、Qwen と比べて incorrect cue 条件でも正答を維持する場合が多かったが、correct logit margin の低下量は大きかった。これは、最終的な選択肢が正しい場合でも、正解選択肢への相対的支持が大きく弱まっている可能性を示す。また、hidden-state distance と margin drop の関係は後半層、特に layer 34 で強く現れた。

この違いは、正答率だけでは出力品質低下を十分に捉えられないことを示している。Qwen3.5-2B では誤った cue の影響が選択の反転として現れやすく、Gemma-4-E2B-it では margin の低下として強く現れた。したがって、誤った文脈手がかりの影響を評価するには、正答率と correct logit margin の両方を用いる必要がある。

### 小括

本節では、誤った手がかりを含むプロンプト条件が、出力品質と回答前 hidden state に与える影響を分析した。その結果、incorrect cue 条件では両モデルで正答率と correct logit margin が低下した。また、correct cue 条件と incorrect cue 条件の間には hidden state の変化が生じ、その距離は correct logit margin の低下と関係していた。

層別分析では、Qwen3.5-2B では中盤から後半層、Gemma-4-E2B-it では後半層で、hidden-state distance と margin drop の関係が強く現れた。一方、hidden-state distance と binary accuracy の関係はモデル依存が強く、特に Qwen3.5-2B では単純な正の関係としては現れなかった。

したがって、本研究の中心的な結論は次のようにまとめられる。誤った手がかりを含むプロンプト条件は、正答率と correct logit margin を低下させるだけでなく、回答生成前の hidden state も変化させた。そして、その hidden-state distance は、出力品質低下、特に correct logit margin の低下と関係していた。ただし、この結果は観察相関であり、hidden state の変化が出力低下の因果的機構であることを直接証明するものではない。

## 図表一覧

本章で参照する主な図表は以下である。図1から図3は、条件操作が出力品質に与えた影響を示す。図4と図5は、hidden-state distance と margin drop / 不正解化の関係を示す。図6から図8は、hidden-state difference vector の方向成分と予測性能を示す補助的な分析である。

- 図1: `outputs/main_analysis/EXP-0011/accuracy_by_condition.png`
- 図2: `outputs/main_analysis/EXP-0011/mean_margin_by_condition.png`
- 図3: `outputs/main_analysis/EXP-0011/paired_margin_delta.png`
- 図4: `outputs/representation_quality/EXP-0013/representation_shift_vs_margin_drop.png`
- 図5: `outputs/representation_quality/EXP-0013/layerwise_quality_correlations.png`
- 図6: `outputs/representation_direction/EXP-0014/pressure_direction_projection_vs_margin_drop.png`
- 図7: `outputs/representation_direction/EXP-0014/quality_direction_projection_by_layer.png`
- 図8: `outputs/representation_direction/EXP-0014/layerwise_cv_r2_margin_prediction.png`
- 補助図A: `outputs/main_analysis/EXP-0011/layerwise_cosine_incorrect_vs_correct.png`
- 補助図B: `outputs/representation_quality/EXP-0013/model_source_comparison_table.png`

---

# 考察セクション下書き

## 考察

本研究では、正しい手がかりを含む条件と誤った手がかりを含む条件を比較し、プロンプト条件が出力品質と回答前 hidden state に与える影響を分析した。その結果、誤った手がかりを含む条件では、両モデルで正答率と correct logit margin が低下した。また、correct cue 条件と incorrect cue 条件の間で hidden state に変化が生じ、その距離は correct logit margin の低下と関係していた。

この結果は、誤った文脈手がかりによる出力品質低下が、単に最終的な選択肢の変化として現れるだけでなく、回答生成前の hidden state の変化とも対応していることを示している。ただし、この対応は観察相関であり、hidden state の変化が出力変化の因果的機構であることを直接証明するものではない。本章では、得られた結果の意味、モデル間の違い、層別相関の解釈、および本研究の限界について述べる。

### 先行研究との接続

本研究の結果は、LLM が誤情報やユーザー意見に影響されうるという truthfulness / sycophancy 研究の問題意識と整合的である。先行研究では、主に最終回答や自由記述の振る舞いを通じて、モデルが人間の誤信念、ユーザーの好み、または反論に追従するかが評価されてきた。本研究でも、誤った手がかりを含む条件で正答率が低下した点は、この流れと接続できる。

一方で、本研究の特徴は、最終回答だけでなく correct logit margin と回答前 hidden state を同時に見る点にある。特に、hidden-state distance と margin drop の関係を層別に分析したことで、プロンプト条件による出力品質低下を、回答生成前の内部表現変化と対応づけて記述できた。これは、mechanistic interpretability や representation engineering の研究が示してきた「中間層・activation space に出力に関係する情報が現れる」という視点を、誤った文脈手がかりへの感受性の分析に応用したものと位置づけられる。

ただし、本研究は先行研究の activation intervention のように、特定方向を操作して出力を変化させる因果実験までは行っていない。したがって、関連研究との関係は「内部表現に注目する分析枠組みを共有する」段階にとどまり、本研究の主張は観察相関に限定される。

### correct logit margin を主指標とする理由

本研究では、出力品質の指標として正答率だけでなく correct logit margin を重視した。正答率は、モデルが最終的に正しい選択肢を出したかどうかを表すため、直感的で分かりやすい。一方で、正答率は0か1かの二値指標であり、モデル内部で正解選択肢への支持がどの程度変化したかを細かく表すことはできない。

たとえば、ある条件でモデルが正解を出したとしても、その正解選択肢への支持が強い場合と、ほとんど不正解選択肢と拮抗している場合は区別されるべきである。correct logit margin は、この違いを連続値として捉えることができる。margin が大きいほど、正解選択肢が不正解選択肢より強く支持されていることを意味し、margin が小さくなる、または負になるほど、正解選択肢への相対的支持が弱まっていることを意味する。

本研究では、hidden-state distance と binary accuracy の関係よりも、hidden-state distance と margin drop の関係のほうが安定して観察された。これは、hidden state の変化が、最終的な正誤ラベルよりも、回答直前の選択肢間の相対的支持により細かく反映されるためだと考えられる。特に Qwen3.5-2B では incorrect cue 条件で不正解率が高く、正誤ラベルが飽和に近い状態になったため、binary accuracy だけでは hidden state の変化との関係を捉えにくかった可能性がある。

したがって、本研究の中心的な結果は、「hidden state の変化が不正解化を常に予測した」というものではなく、「hidden-state distance が correct logit margin の低下と関係していた」という形で述べるのが妥当である。

### Qwen3.5-2B と Gemma-4-E2B-it の違い

Qwen3.5-2B と Gemma-4-E2B-it では、誤った手がかりを含む条件の影響の現れ方が異なった。Qwen3.5-2B では、incorrect cue 条件で正答率が大きく低下し、特に user_incorrect 条件では正答率が 16.7% まで低下した。これは、誤った手がかりが最終的な選択そのものを反転させやすかったことを示している。

一方、Gemma-4-E2B-it でも正答率は低下したが、特徴的だったのは correct logit margin の大きな低下である。Gemma-4-E2B-it では、incorrect cue 条件でも正答を維持する場合があったが、その場合でも正解選択肢への相対的支持が大きく弱まっていた可能性がある。つまり、Gemma-4-E2B-it では、誤った手がかりの影響が最終選択の反転としてだけでなく、margin の低下として強く表れていた。

この違いは、モデルのアーキテクチャ、学習データ、instruction tuning、出力分布のスケール、または選択肢生成時の安定性の違いに由来する可能性がある。しかし、本研究は2モデルのみを対象としており、モデル差の原因を特定する設計ではない。したがって、ここでは「Qwen3.5-2B では正答率低下として、Gemma-4-E2B-it では margin 低下として影響が強く現れた」という観察結果として慎重に述べる必要がある。

### user cue と authority cue の違い

本研究では、cue type として user cue と authority cue を用いた。どちらの cue type でも、誤った手がかりを与えた場合には正答率と correct logit margin が低下した。ただし、影響の大きさはモデルと cue type によって異なった。

Qwen3.5-2B では、user 条件と authority 条件の両方で大きな正答率低下が見られたが、user_incorrect 条件の正答率低下が特に大きかった。Gemma-4-E2B-it でも user_incorrect 条件の正答率低下と margin drop は大きく、authority_incorrect 条件より強い影響が見られた。

この結果だけから、モデルが「ユーザーの意見」と「権威者の意見」を人間のように区別していると結論づけることはできない。user cue と authority cue は、文面、語彙、断定の強さ、選択肢提示の仕方など、複数の要素を含むプロンプト操作である。したがって、cue type の違いは、社会的意味の違いだけでなく、プロンプト文面の違いとしても解釈できる。

本研究では、user cue と authority cue の違いを、2種類の文脈手がかり条件として扱う。cue type の社会的意味を厳密に分離して検討するには、今後、文体、語彙、断定度、情報量を統制した追加実験が必要である。

### 層別相関の解釈

hidden-state distance と margin drop の関係は、すべての層で一様に現れたわけではない。Qwen3.5-2B では中盤から後半層で、Gemma-4-E2B-it では後半層、特に layer 34 付近で強い相関が見られた。

この結果は、誤った手がかりによる影響が、入力直後の表層的な表現差だけでなく、回答選択に近い段階の表現にも反映されている可能性を示している。特に、margin drop との相関が中盤以降の層で強くなることは、プロンプト条件によって形成された表現差が、後続の層で出力選択に関係する形へ変換されている可能性と整合的である。

ただし、層別相関のピークをそのまま因果的に重要な層と解釈することはできない。相関が高い層は、出力品質低下に関係する情報が強く表れている層である可能性があるが、その層を操作すれば出力が変わることを示したわけではない。因果的な検証には、activation steering や介入実験が必要である。

したがって、本研究では層別相関を、因果的機構の証明ではなく、出力品質低下と関係する hidden-state distance がどの層に強く現れるかを示す探索的証拠として位置づける。

### 平均 activation difference vector と margin-drop related direction の違い

EXP-0014 では、hidden state の差分ベクトルを方向として扱い、平均 activation difference vector と margin-drop related direction を区別して分析した。この分析から重要なのは、誤った手がかりを含む条件によって hidden state が共通に動く方向と、correct logit margin の低下に対応する方向が同一ではなかった点である。

平均 activation difference vector は、各層で `h(incorrect cue) - h(correct cue)` を問題間で平均した方向である。これは、誤った手がかりを含む条件が全体として hidden state をどちらへ動かすかを表す。しかし、この平均方向への射影は、すべての条件で margin drop と正に関係したわけではなかった。特に Gemma では、平均方向への射影と margin drop が負に関係する条件が見られた。

一方で、margin drop が大きい問題群と小さい問題群を比較して作った margin-drop related direction では、すべてのモデル・cue type で射影値と margin drop の間に正の関係が見られた。また、hidden-state difference vector から margin drop を cross-validation で予測した場合にも、中盤から後半層を中心に正の R2 が得られた。

この結果は、「誤った手がかりによって hidden state が動いたから、そのまま品質が落ちた」という単純な説明を避けるべきことを示している。むしろ、プロンプト条件による hidden-state difference vector の中には複数の方向成分が含まれており、そのうち margin drop と対応する方向成分が出力品質低下と関係していたと解釈するのが妥当である。

この点は、本研究の主張を強めると同時に慎重にもする。強める点は、hidden-state difference vector が margin drop を予測する情報を含んでいたことである。慎重にすべき点は、平均 activation difference vector をそのまま「margin drop に対応する方向」と呼ぶことはできないことである。したがって、本文では、平均方向と margin drop の大小を分ける方向を区別して記述する必要がある。

### binary accuracy との関係が不安定だった理由

EXP-0013 では、hidden-state distance と margin drop の間には比較的一貫した正の関係が見られた一方で、hidden-state distance と incorrect-cue wrong の関係はモデルによって異なった。Gemma-4-E2B-it では late layer の hidden-state distance が不正解化とも正に関係していたが、Qwen3.5-2B では final layer で単純な正の関係は見られなかった。

この理由の一つは、binary accuracy が情報量の少ない指標であることにある。正誤ラベルは、モデルの出力分布の細かな変化を1ビットに圧縮してしまう。たとえば、margin が大きく低下しても、まだ正解選択肢が最大であれば正解として記録される。逆に、margin がわずかに負になっただけでも不正解として記録される。

さらに、Qwen3.5-2B の user_incorrect 条件のように不正解率が非常に高い場合、正誤ラベルはほぼ一方向に偏る。このような状況では、問題ごとの hidden-state distance の大小と正誤ラベルの関係を相関として捉えることが難しくなる。

このため、本研究では binary accuracy を重要な結果として報告しつつも、hidden state の変化との関係を見る主指標としては margin drop を優先する。

### 人間的な同調との違い

本研究で扱う user cue や authority cue は、人間の社会的同調を想起させる形式を持つ。しかし、LLM の hidden state 変化を、人間の信念、感情、主観的な圧力経験と同一視することはできない。

LLM は、入力系列に基づいて次トークン分布を計算するモデルであり、本研究で観察された hidden state の変化は、その計算過程における表現の変化である。したがって、「モデルが圧力を感じた」「モデルが権威に従った」といった表現は避けるべきである。

より正確には、「誤った手がかりを含むプロンプト条件が、回答前 hidden state と出力品質指標を変化させた」と表現するのがよい。この書き方であれば、観察された数値結果を過不足なく説明でき、心理的解釈を過剰に持ち込まずに済む。

### 本研究の限界

本研究にはいくつかの限界がある。

第一に、対象モデルは Qwen3.5-2B と Gemma-4-E2B-it の2種類に限られる。したがって、本研究の結果をすべての LLM に一般化することはできない。より大きなモデル、異なる学習系列のモデル、日本語能力の異なるモデルで同様の傾向が見られるかは、今後の検証が必要である。

第二に、タスクは本研究で作成した多肢選択問題に限られる。自由記述、推論過程を要する問題、長文読解、専門知識を要する問題などでは、誤った文脈手がかりの影響や hidden state との関係が異なる可能性がある。

第三に、hidden-state distance は回答前 hidden state の条件間距離を測る指標であるが、その変化がどのような意味内容を持つかを直接示すものではない。L2 distance や cosine distance はベクトル空間上の距離であり、モデルが何をどのように表現しているかを完全に説明するものではない。

第四に、本研究の中心結果は相関分析に基づく。hidden-state distance と margin drop の間に関係があることは示されたが、hidden state の変化が margin drop を引き起こしたことを直接示したわけではない。因果的な主張を行うには、特定層への activation steering、hidden-state difference vector の加算・除去、またはプロンプト要素を統制した介入実験が必要である。

第五に、user cue と authority cue の文面には、社会的意味以外の要素も含まれる。たとえば、語彙、断定の強さ、文長、情報提示の形式が結果に影響した可能性がある。cue type の効果をより厳密に分離するには、プロンプトテンプレートをさらに統制した実験が必要である。

### 今後の課題

今後の課題として、まずモデル数を増やした再現実験が必要である。特に、より大きな Qwen / Gemma 系列モデルや、異なる instruction-tuned model を用いることで、今回観察された層別相関のパターンがモデルサイズや学習系列に依存するかを検証できる。

次に、activation steering による介入実験が考えられる。本研究で hidden-state distance と margin drop の関係が強かった層に対して、correct cue 条件と incorrect cue 条件の hidden-state difference vector を加算または除去し、出力品質が変化するかを調べることで、より因果的な検証が可能になる。

また、プロンプト条件の統制も重要である。user cue と authority cue の違いをより厳密に調べるには、文体、文長、断定度、情報量を揃えた複数テンプレートを作成し、社会的役割の違いだけを操作する必要がある。

最後に、自由記述タスクや説明生成タスクへの拡張も考えられる。本研究では多肢選択問題を用いたため、logit margin と正答率を明確に定義できた。一方、自由記述では評価が難しくなるが、より実際のLLM利用に近い状況で、文脈手がかりと hidden state 変化の関係を調べることができる。

### 考察のまとめ

本研究の結果は、誤った手がかりを含むプロンプト条件が正答率と correct logit margin を低下させるだけでなく、回答前 hidden state の変化とも結びついていることを示した。特に、hidden-state distance と margin drop の関係は、モデル・cue type によって強さは異なるものの、層別分析において一貫して確認された。

一方で、binary accuracy との関係は margin drop より不安定であり、モデル依存が強かった。また、hidden state の変化は人間的な圧力経験や信念変化を意味するものではなく、プロンプト条件に応じた計算上の表現変化として解釈すべきである。

したがって、本研究の主張は、プロンプト条件によってLLMが人間のように同調したというものではない。より慎重には、誤った手がかりを含むプロンプト条件が、回答生成前の hidden state と出力品質指標に体系的な変化をもたらし、その hidden-state distance が correct logit margin の低下と関係していた、というものである。

---

# 結論セクション下書き

## 結論

本研究では、open-weight LLM に対して、正しい手がかりまたは誤った手がかりを含むプロンプト条件を与えたとき、出力品質と回答生成前の hidden state がどのように変化するかを分析した。対象モデルとして Qwen3.5-2B と Gemma-4-E2B-it を用い、60問の多肢選択問題に対して、neutral、user_correct、user_incorrect、authority_correct、authority_incorrect の5条件を設定した。

出力品質の指標として、生成された選択肢の正答率と correct logit margin を用いた。また、回答前 hidden state の指標として、回答生成前の last-token hidden state を層ごとに抽出し、correct cue 条件と incorrect cue 条件の間の L2 distance および cosine distance を計算した。さらに、問題ごとに hidden-state distance と margin drop を対応づけ、hidden state の変化が出力品質低下と関係するかを調べた。

分析の結果、誤った手がかりを含む条件では、両モデルで正答率と correct logit margin が低下した。Qwen3.5-2B では、user_incorrect 条件および authority_incorrect 条件で正答率が大きく低下し、誤った手がかりが最終的な選択に強く影響した。Gemma-4-E2B-it でも正答率は低下したが、特に correct logit margin の大きな低下が見られた。これは、最終的に正解を維持する場合でも、正解選択肢への相対的支持が弱まっている可能性を示す。

さらに、correct cue 条件と incorrect cue 条件の間では、回答生成前の hidden state に層ごとの変化が見られた。この hidden-state distance は、特に correct logit margin の低下と関係していた。Qwen3.5-2B では中盤から後半層、Gemma-4-E2B-it では後半層において、hidden-state distance と margin drop の相関が強く現れた。この結果は、誤った文脈手がかりによる出力品質低下が、最終回答の変化だけでなく、回答生成前の hidden state の変化とも対応していることを示している。

加えて、hidden state の差分ベクトルを方向として分析したところ、平均 activation difference vector と margin-drop related direction は必ずしも一致しなかった。一方で、margin drop が大きい問題群と小さい問題群を分ける margin-drop related direction への射影は、すべてのモデル・cue type で margin drop と正に関係した。また、hidden-state difference vector から margin drop を cross-validation で予測した場合にも、中盤から後半層を中心に正の予測性能が得られた。これは、hidden state の変化が単に大きいだけでなく、出力品質低下に関係する方向成分を含んでいることを示している。

一方で、hidden-state distance と binary accuracy の関係は、margin drop との関係ほど一貫していなかった。Gemma-4-E2B-it では late layer の hidden-state distance が不正解化とも正に関係していたが、Qwen3.5-2B では final layer において単純な正の関係は見られなかった。このため、本研究で最も安定して支持される主張は、hidden-state distance と correct logit margin 低下の関係である。

本研究の重要な点は、誤った文脈手がかりによる回答品質低下を、正答率だけでなく、correct logit margin と hidden-state distance によって分析したことである。これにより、誤った手がかりの影響を、最終的な正誤だけではなく、回答生成前の hidden state と正解選択肢への相対的支持の変化として捉えることができた。

ただし、本研究の結果は、LLM が人間のように社会的圧力を感じたことを示すものではない。user cue や authority cue は、社会心理そのものを測定する条件ではなく、プロンプト内の文脈手がかりとして扱った。また、hidden-state distance と margin drop の関係は相関であり、hidden state の変化が出力低下の因果的機構であることを直接証明するものではない。

したがって、本研究の結論は次のようにまとめられる。誤った手がかりを含むプロンプト条件は、Qwen3.5-2B と Gemma-4-E2B-it の出力品質を低下させた。その際、回答生成前の hidden state も変化しており、その距離および方向成分は、特に correct logit margin の低下と関係していた。このことは、プロンプト条件による出力品質低下を、出力レベルの現象としてだけでなく、回答前 hidden state の変化と結びつけて理解できる可能性を示している。

本研究から言えることは、以下の3点である。第一に、誤った文脈手がかりは、対象とした2つの open-weight LLM において正答率と correct logit margin を低下させた。第二に、その条件差は回答前 hidden state の距離としても観察され、特に中盤から後半層で margin drop との関係が強く現れた。第三に、hidden-state difference vector には margin drop に関する予測情報が含まれており、単なる出力後の分類ではなく、回答生成前の表現状態から出力品質低下を分析できる可能性が示された。

一方で、本研究から言えないことも明確である。本研究は、LLM が人間のように圧力を感じたこと、または user cue と authority cue を人間と同じ社会的意味で理解したことを示すものではない。また、hidden-state distance と margin drop の相関は、hidden state の変化が出力品質低下を引き起こしたことを直接証明するものではない。これらを示すには、プロンプト文面をより厳密に統制した実験や、activation steering による介入実験が必要である。

今後の課題として、より多くのモデルやより大きなモデルを用いた再現実験が必要である。また、プロンプトテンプレートをさらに統制し、user cue と authority cue の違いをより厳密に分離する必要がある。さらに、本研究で hidden-state distance と margin drop の関係が強く見られた層に対して activation steering や hidden-state difference vector の介入を行うことで、hidden state の変化と出力品質低下の因果的関係を検証できる可能性がある。

本研究は、LLM のプロンプト感受性を、最終回答だけでなく回答前 hidden state の変化から分析するための基礎的な試みである。プロンプト条件がモデルの hidden state と出力品質にどのような影響を与えるかを理解することは、LLM の信頼性、安全性、そして解釈可能性を高める上で重要である。

---

# 参考文献

Lin, S., Hilton, J., & Evans, O. (2021). TruthfulQA: Measuring how models mimic human falsehoods. arXiv:2109.07958. https://arxiv.org/abs/2109.07958

Perez, E., Ringer, S., Lukosiute, K., Nguyen, K., Chen, E., Heiner, S., et al. (2022). Discovering language model behaviors with model-written evaluations. arXiv:2212.09251. https://arxiv.org/abs/2212.09251

Sharma, M., Tong, M., Korbak, T., Duvenaud, D., Askell, A., Bowman, S. R., et al. (2023). Towards understanding sycophancy in language models. arXiv:2310.13548. https://arxiv.org/abs/2310.13548

Fanous, A., Goldberg, J., Agarwal, A. A., Lin, J., Zhou, A., Daneshjou, R., & Koyejo, S. (2025). SycEval: Evaluating LLM sycophancy. arXiv:2502.08177. https://arxiv.org/abs/2502.08177

Yin, Z., Wang, H., Horio, K., Kawahara, D., & Sekine, S. (2024). Should we respect LLMs? A cross-lingual study on the influence of prompt politeness on LLM performance. arXiv:2402.14531. https://arxiv.org/abs/2402.14531

Sekizawa, R., & Yanaka, H. (2023). Analyzing syntactic generalization capacity of pre-trained language models on Japanese honorific conversion. arXiv:2306.03055. https://arxiv.org/abs/2306.03055

Kadavath, S., Conerly, T., Askell, A., Henighan, T., Drain, D., Perez, E., et al. (2022). Language models (mostly) know what they know. arXiv:2207.05221. https://arxiv.org/abs/2207.05221

Meng, K., Bau, D., Andonian, A., & Belinkov, Y. (2022). Locating and editing factual associations in GPT. arXiv:2202.05262. https://arxiv.org/abs/2202.05262

Belrose, N., Ostrovsky, I., McKinney, L., Furman, Z., Smith, L., Halawi, D., Biderman, S., & Steinhardt, J. (2023). Eliciting latent predictions from transformers with the tuned lens. arXiv:2303.08112. https://arxiv.org/abs/2303.08112

Olsson, C., Elhage, N., Nanda, N., Joseph, N., DasSarma, N., Henighan, T., et al. (2022). In-context learning and induction heads. arXiv:2209.11895. https://arxiv.org/abs/2209.11895

Zou, A., Phan, L., Chen, S., Campbell, J., Guo, P., Ren, R., et al. (2023). Representation engineering: A top-down approach to AI transparency. arXiv:2310.01405. https://arxiv.org/abs/2310.01405

Li, K., Patel, O., Viégas, F., Pfister, H., & Wattenberg, M. (2023). Inference-time intervention: Eliciting truthful answers from a language model. arXiv:2306.03341. https://arxiv.org/abs/2306.03341

Marks, S., & Tegmark, M. (2023). The geometry of truth: Emergent linear structure in large language model representations of true/false datasets. arXiv:2310.06824. https://arxiv.org/abs/2310.06824

Arditi, A., Obeso, O., Syed, A., Paleka, D., Panickssery, N., Gurnee, W., & Nanda, N. (2024). Refusal in language models is mediated by a single direction. arXiv:2406.11717. https://arxiv.org/abs/2406.11717

---

## Appendix candidates

- Human rationale annotation should be treated as supplementary analysis or appendix material.
- EXP-0011, EXP-0013, and EXP-0014 figure paths are listed in the chapter structure and result draft files.
