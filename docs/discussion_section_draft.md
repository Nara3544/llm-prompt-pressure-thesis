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
