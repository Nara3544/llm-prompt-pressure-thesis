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
