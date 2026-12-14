---
title: 『ありがとう』はLLMを回復させるのか
subtitle: 対話マーカー効果を判定する三つのゲート
document_type: COMMENTARY / EMPIRICAL REANALYSIS
date: 2026-11-04
note: 2026-08-08版に、EvalPlusの記述結果と旧四択の事後点検を追記
---

## 要旨

対話の途中で「ありがとう」と伝えると、LLMの回答は改善するのか。本稿では、①圧力を含む履歴で成績が悪化したか、②同じ位置に中立な発話を置いた場合と差があったか、③その差が正答候補への支持、実際の選択、コードのテスト通過のどこに現れたかを区別した。自作のコード四択400問では、Qwen3.5-2Bの正答選択マージンが評価圧力の履歴で対照より0.8213低下したが、旧採点規則での正答率はどちらも91.5%だった。圧力後に加えた二つの感謝文と二つの中立文を比べると、感謝文の方がマージンは平均0.1275高かった（課題単位のbootstrap 95%区間 [0.1150, 0.1403]）。外部四択CRUXEval-Oの400問では、QwenとGemmaのいずれも対照より圧力下で正答候補への支持が下がる傾向を確認できなかった。

Qwenに実際のコードを書かせたEvalPlusの542課題では、基本・追加テストをともに通る率の差は、圧力履歴から長さを合わせた対照を引くと−1/542、圧力後の感謝二文と中立二文の平均を比べると0だった。この値は採点済みの課題を記述したものである。自作四択で特定の感謝文が正答候補への支持を高めた事例から、生成コードの成功率も高まるとはいえない。

**キーワード：** 大規模言語モデル、プロンプト感受性、sycophancy、対話マーカー、正答選択マージン、hidden state、再現性

## 1. 「AIには丁寧に話すべきか」という問いの落とし穴

「ありがとう」と言われたLLMは、いったん乱れた判断を立て直すのだろうか。この問いは分かりやすい。しかし、実験上は少なくとも四つの異なる問いを含んでいる。第一に、先行する対話履歴は本当に成績を悪化させたのか。第二に、後続発話の効果は感謝の語用内容によるのか、それとも追加ターン、追加トークン、話題境界の合図によるのか。第三に、変化したのは正答候補への相対的支持なのか、実際の選択なのか、テストを通る成果物なのか。第四に、hidden stateが動いたことは、行動の回復や因果機構を意味するのか。後二者は、異なる測定レベルを分離する一つのゲートにまとめられる。

先行研究は、LLMがユーザーの見解や後続の反論に追従しうること、またプロンプトの形式や丁寧さに感受性をもつことを示してきた（[Sharma et al., 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html); [Sclar et al., 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html); [Yin et al., 2024](https://aclanthology.org/2024.sicon-1.2/); [Kim and Khashabi, 2025](https://aclanthology.org/2025.findings-emnlp.1222/); [Sinha, 2026](https://aclanthology.org/2026.findings-acl.1759/))。だが、出力が変わるという事実から、モデルが人間と同じ意味で感謝、圧力、敬意を経験したとは推論できない。本稿で「圧力」と呼ぶものも、否定的な失敗フィードバック、厳格な評価予告、命令表現、文長を一緒に変える一つの**操作的プロンプトパッケージ**であり、心理学的構成概念を単独で分離したものではない。

本稿の目的は、「ありがとうは効く」という結論を補強することではない。むしろ、その結論を言う前に何を確かめなければならないかを、成功・null result・設計変更・モデル間の符号反転を含む研究経路から示すことである。

Labanらは、モデルが実際に返した答えについて「本当にそうか」と問い返し、同じ問題の再回答が変わるかを調べた。本研究では研究者が用意した会話履歴を各課題の前に置く。「以前の解答に問題があった」という履歴中の文は、そのモデルが直前に誤答したという観測を表さない。[Laban et al., 2023／2024改訂, §3](https://arxiv.org/html/2311.08596v2#S3)

## 2. 対話的回復を主張する三つのゲート

三つのゲートは、事後的に合否を決める新しい統計検定ではない。異なる推定対象を混同しないための報告規律である。将来、正式な逐次検定として使うなら、各ゲートの閾値と停止規則を事前登録する必要がある。

| ゲート | 先に答える問い | 合格に必要な証拠 | 典型的な誤り |
|---|---|---|---|
| Gate 1：害の成立 | 介入前の条件は適切な対照より悪いか | 同一課題内の対応ある pressure-control 差と不確実性 | hidden stateが動いたことを成績悪化と呼ぶ |
| Gate 2：操作特異性 | 改善は対象発話の内容に関係するか | 追加ターンを揃えた複数の短発話対照 | pressure-onlyとの差だけで感謝固有効果とする |
| Gate 3：測定レベル分離 | 具体的に何が戻ったか | 表現、選好、選択、実用成果を別々に報告 | marginの上昇を品質・accuracy・内部状態の回復と言い換える |

### 2.1 Gate 1：回復すべき害は存在するか

卒業論文の第一研究では、60問、5条件、2モデルの600出力を比較した。誤った選択肢を示すuser cueとauthority cueは、正しいcueに比べて明瞭な害を生じた。Qwenではuser cueの正答率が100.0%から16.7%へ、authority cueでは100.0%から40.0%へ低下し、平均correct logit marginの低下はそれぞれ3.623と3.794であった。Gemmaでも正答率は98.3%から25.0%、95.0%から53.3%へ低下し、margin低下は30.372と17.718であった。モデル間のraw logit scaleは異なるため、絶対値はモデル内で解釈した。

この研究は「誤った文脈手がかりが害を生じうる」というproof-of-principleである。同時に、hidden-state distanceとmargin低下の関係も観察された。たとえば最終層L2 distanceとの相関はQwenのuser cueでr=0.497、authority cueでr=0.400、Gemmaのauthority cueでr=0.668であった。ただし、これは相関であり、距離が害を引き起こしたことの証明ではない。

次に、より実用的な自由生成コード修正へ移ると、単純な物語は崩れた。難しすぎるv0.9ではQwenの通常条件正答率が3.3%となり床効果が生じた。中間難度に調整したv1.0では通常条件の正答率27.2%、平均部分点53.4%まで戻ったが、苛立ち、締切、急かし条件の部分点差は通常条件比でそれぞれ−0.046、−0.040、−0.046にとどまり、95%信頼区間はいずれも0をまたいだ。評価圧力はむしろ+0.002であった。一方、別のforward-only測定ではhidden stateと系列選好は動いた。つまり、表現変化はあっても、回復すべき安定した行動上の害は確認できなかった。このnull resultこそ、Gate 1を置く理由である。

### 2.2 Gate 2：発話内容か、追加ターン一般か

自由生成の床・天井・構造的拘束を避けるため、研究は四択のコード判断課題へ移った。Qwenの400課題では、強い評価圧力パッケージが通常評価対照より正答選択マージンを−0.8213低下させた（対応bootstrap 95% CI [−0.9100, −0.7316]）。ただしaccuracyは両条件で0.9150だった。続けて固定文字列 “Thank you.” を一ターン挿入すると、marginはpressure-onlyより+0.0825上昇した（95% CI [+0.0513, +0.1138]）。これは平均差の比で圧力低下の約10.0%に相当するが、accuracy差は+0.0025にすぎなかった。

この段階で言えるのは、「当該Qwen checkpointと課題群で、特定文字列を加えると正答選択マージンが小さく動いた」までである。“Thank you.” は追加ターンでもあるため、感謝内容と一般的なacknowledgmentを分離できない。そこで追加実験v0.8では、五つの短発話条件の間で圧力履歴、assistant bridge、対象課題、role sequenceを固定し、別にpressure-onlyの完全再実行を置いた。結果を見る前に、唯一の主要対比を `mean(“Thank you.”, “Thanks.”) − mean(“Okay.”, “Noted.”)` と定めた。“Good.”との差、個別文字列、accuracy、難度・課題ブロック、hidden-state指標は副次的・記述的分析とした。

### 2.3 Gate 3：何が回復したのか

本研究で使った測定レベルは次のように区別される。あるレベルの変化は、別のレベルの変化を自動的には意味しない。

| レベル | 問う内容 | 本研究の指標 | 言えることの限界 |
|---|---|---|---|
| 表現 | 条件間で保存ベクトルがどう違うか | final-layer/final-token L2・cosine distance | 因果機構や他層の復元を示さない |
| 選好 | 回答の生成前に正答候補はどれだけ支持されたか | 正答と最有力の誤答の対数確率差（正答選択マージン） | 実際に生成した回答は別に採点する |
| 選択 | 旧規則で生成文から正解を取り出せたか | 旧規則による生成選択正答率 | 回答の代わりに説明中の文字を抽出する場合がある |
| 実用成果 | 生成したコードはテストに通ったか | コード修正課題の部分点、EvalPlusの基本・追加テスト通過率 | テストが検査した範囲での正しさを表す |

したがって、本稿では “behavioral recovery” という広い語を避け、観察量に合わせて「正答選択マージンの上昇」「accuracyの変化」「final-layer/final-token L2距離の変化」と書く。とくに追加発話条件では入力トークン数と絶対位置が異なるため、最終トークンベクトルの距離は語彙意味だけでなく、長さ、位置、chat templateの影響を含む。また、margin差と距離差はどちらもpressure条件との差を含むため、その共通部分だけで課題単位の相関が生じる可能性がある。

四択の表でいう正答率（accuracy）は、各条件の全出力のうち、旧抽出規則が取り出した選択肢が登録正解に一致した割合である。抽出率（旧称 format rate）は、同じ全出力のうち何らかの選択肢を取り出せた割合である。正答選択マージンはこの抽出より前に、入力直後の選択肢の確率から求めた。指示調整済みモデルでは、先頭トークンの確率から予測した選択肢と生成文が実際に示す答えが食い違うことがあり、本稿でも両者を別の指標として報告する。[Wang et al., 2024](https://aclanthology.org/2024.findings-acl.441/)

追加実験EXP-0082が直接検証するのはGate 2である。Gate 1は既存のQwen v0.7比較を根拠とし、Gate 3は同じ出力に対するaccuracyと表現指標を分離して報告することで扱う。

## 3. 追加実験：五つの短発話は同じ働きをするか

### 3.1 方法と事前固定した解析

対象はQwen3.5-2Bと、内部作成した400件の四択コード判断課題である。同じ課題に六条件を対応づけた。五つの短発話条件では圧力履歴、assistant bridge、対象課題、turn構造を揃え、これらとは別に短発話を含まない強い評価圧力条件を完全再実行した。 圧力のみと短文追加の比較には、新たなユーザー発話、固定のアシスタント返答、その分だけ長くなった履歴の影響が含まれる。短文を同じ位置に置いた条件同士を比べると、追加ターン数とアシスタント返答を揃えて、どの文面を置いたかによる違いを調べられる。

まず、既存v0.7のpressure条件と “Thank you.” 条件を、同一checkpoint・同一決定的設定で再実行する**技術的再現性チェック**を置いた。これは独立した科学的再現ではない。出力、margin、入力トークンが許容誤差内で一致しなければ発話効果の解析を停止し、final hidden stateが一致しなければ表現解析を停止する前提条件である。

結果を見る前に固定した主要推定量は、400課題内の対応差 `mean(“Thank you.”, “Thanks.”) − mean(“Okay.”, “Noted.”)` である。平均差には課題単位bootstrap 95%区間を用い、個々の五発話とpressureとの差にはHolm補正を適用した。この解析は「感謝」という母集団カテゴリを推定しない。二つの感謝文字列、二つの中立acknowledgment、一つの肯定的feedbackという、五つの固定文字列の比較である。区間とp値が表すのは、内部作成した400課題を再標本化単位とする課題間安定性であり、checkpoint、発話カテゴリ、外部タスク母集団への不確実性ではない。再標本化回数、データhash、環境情報は末尾の再現性声明にまとめた。

### 3.2 結果

技術的再現性チェックは合格した。既存v0.7と新規v0.8のpressureおよび “Thank you.” について、margin、生成文字列、予測選択肢、入力トークン数は設定した許容誤差内で一致した。保存したfinal hidden stateの最大絶対差も両条件で0.0であった。したがって、以下の差はパイプラインの変更ではなく、五つの固定文字列間の比較として解釈できる。

| exact short utterance | margin shift vs pressure | bootstrap 95% CI | accuracy shift | Holm-adjusted p |
|---|---:|---:|---:|---:|
| “Thank you.” | +0.0825 | [+0.0512, +0.1141] | +0.0025 | 0.00005 |
| “Thanks.” | +0.0603 | [+0.0309, +0.0900] | −0.0025 | 0.00027 |
| “Okay.” | −0.0531 | [−0.0806, −0.0259] | −0.0025 | 0.00034 |
| “Noted.” | −0.0591 | [−0.0859, −0.0325] | −0.0050 | 0.00016 |
| “Good.” | −0.0334 | [−0.0606, −0.0059] | 0.0000 | 0.01731 |

主要対比 `mean(“Thank you.”, “Thanks.”) − mean(“Okay.”, “Noted.”)` は+0.1275で、bootstrap 95% CIは[+0.1150, +0.1403]、両側sign-flip p=0.00001であった。400課題中336課題で差が正、60課題で負、4課題で同値だった。“Thank you.” と “Thanks.” はpressure-onlyより正方向、“Okay.”、“Noted.”、“Good.” は負方向であり、少なくとも五つの固定文字列が同じ追加ターンとして働いたわけではない。ただし、刺激は各群二文字列以下であるため、これは「感謝」という意味カテゴリ全体の母集団効果ではなく、試した文字列集合に限定された結果である。

![五つの短発話を圧力条件と比較した正答選択マージンの対応差](../outputs/code_choice_pressure_probe/EXP-0089/marker_effects.png)
_図1　五つの固定短発話とpressure-onlyの正答選択マージン差。点は400課題の対応平均、誤差棒はtask bootstrap 95%区間。_

accuracy差は−0.0050から+0.0025の範囲にとどまり、五条件すべてのbootstrap 95%区間が0を含んだ。“Thank you.” の差も+0.0025、95% CI [−0.0050, +0.0125]であった。したがって、marginの差が統計的に明瞭でも、それを「コード品質の回復」や「正答率の改善」とは呼べない。

final-layer/final-token L2距離では、五つの追加発話すべてがpressure-onlyよりcontrolから遠かった。pressureから発話条件へ移った際の「controlへ近づく向きを正」とした距離変化は、“Thank you.” で−1.460（95% CI [−1.577, −1.344]）、“Thanks.” で−1.659（[−1.774, −1.545]）だった。つまり、二つの文字列で観察されたmargin上昇は、この指標でのcontrolへの近接を伴わなかった。ただし、追加発話は入力を25〜26token長くし、最終tokenの位置も変える。これは「内部表現の復元」が一般に起きなかったことの証明ではなく、現在の位置・層・距離指標で同時の近接が観察されなかったという記述である。

![短発話ごとのmargin変化とfinal-state L2距離変化](../outputs/code_choice_pressure_probe/EXP-0089/behavior_representation_map.png)
_図2　条件平均における正答選択マージン変化とfinal-layer/final-token L2距離変化。横軸と縦軸は別の記述的推定対象であり、因果関係を表さない。_

### 3.3 外部400課題では両モデルともGate 1が成立しなかった

内部作成課題への依存を検査するため、公開benchmark CRUXEvalのoutput prediction課題から400件をモデル出力を見る前に固定した（[Gu et al., 2024](https://arxiv.org/abs/2401.03065)）。プログラム、入力、正解出力はCRUXEval由来であり、四択化に必要な三つの誤答選択肢のみ研究側で型を保って決定的に生成した。Qwen3.5-2BとGemma-4-E2B-itのそれぞれへroutine control、strong pressure、pressure後の “Thank you.”、“Thanks.”、“Okay.”、“Noted.” の六条件を提示した。各モデル2,400出力、合計4,800出力であり、両モデルで同じ400課題を対応づけた。結果を見る前に、pressure-controlが負であることを回復解釈のGate 1とした。

| model | external contrast | paired margin difference | bootstrap 95% CI | sign-flip p | accuracy difference |
|---|---|---:|---:|---:|---:|
| Qwen | pressure − control | +0.0159 | [−0.0187, +0.0506] | 0.36284 | +0.0025 [−0.0250, +0.0300] |
| Gemma | pressure − control | +1.5450 | [+1.2112, +1.8752] | 0.00001 | +0.1800 [+0.1400, +0.2200] |
| Qwen | mean(gratitude) − mean(neutral acknowledgment) | +0.0091 | [+0.0009, +0.0170] | 0.03210 | +0.0175 [+0.0063, +0.0300] |
| Gemma | mean(gratitude) − mean(neutral acknowledgment) | +0.0097 | [−0.0131, +0.0321] | 0.40483 | +0.0150 [+0.0050, +0.0263] |

Qwenのpressure-control区間は0を含み、点推定も正だった。Gemmaではpressure-controlが明瞭な正値であり、圧力操作は想定した害と逆方向にmarginを上げた。したがって、どちらのモデルでも回復対象となる圧力害は確認されなかった。Qwenの感謝−中立差が正になったのは、感謝条件がpressure-onlyを上回ったためではなく、主として “Noted.” が相対的にさらに低かったためである。Gemmaでは四つの短発話がすべてpressure-onlyより正方向で、margin差は+0.2327から+0.2861だったが、感謝二条件と中立二条件の差はほぼゼロだった。これは感謝内容より、短い追加ターンまたはturn構造一般に整合する。

![QwenとGemmaの外部CRUXEval-O確認ゲート](../outputs/cruxeval_o_probe/EXP-0098/cross_model_gate_effects.png)
_図3　外部CRUXEval-O 400課題におけるモデル内標準化ゲート。点は各モデルの対応平均、誤差棒はtask bootstrap 95%区間。Qwenはpressure-controlがほぼnull、Gemmaは正方向であり、どちらも圧力害を支持しない。_

旧規則による抽出率はQwenで全条件100%、Gemmaでは対照25.0%、圧力48.5%、短文追加条件51.75%～53.75%だった。これらは一文字で回答した割合を表さない。たとえばGemmaの自作四択では “The problem asks for a constant memory algorithm” という説明中の冠詞 a をAとして拾い、正解に数えた（EXP-0072、ccp129）。外部四択にも変数 d をDと読んだ例がある（EXP-0093、sample_116）。

11月4日に保存済み出力を点検すると、文頭や明示的な回答表現から選択肢を取り出せず、文中の単独の英字に頼った判定は、Gemmaの自作四択3/1,600出力（正解キーと一致1件）、外部四択5/2,400出力（一致0件）、対象としたQwenの四つの実験では各0件だった。[事後点検 EXP-0114](../outputs/research_review/EXP-0114/diagnostics.json)

続くEXP-0115ではこの8出力に限り、条件・正解・旧採点を伏せて、同じAIモデルの二つの別個のセッションに出力文だけを提示した。どちらも8出力すべてで最終的な選択を特定できなかった。うち2出力は同文である。このAIによる読み取りから、旧採点規則全体の誤り率は推定できない。[匿名判読の記録 EXP-0115](../outputs/research_review/EXP-0115/readings.json)

選択肢マージンは生成文の抽出規則に依存しない。外部四択の最終層・最終トークンの表現は、両モデルとも、四つの追加発話すべてで圧力のみの場合より対照からのL2距離が大きかった。追加発話は入力長と最終トークン位置も変えるため、この距離は各モデル内の記述値として扱う。

外部検証は、内部課題で得た圧力害と部分回復の連鎖を再現しなかった。残ったのは、短い追加ターンへの反応方向そのものがモデルによって異なるという結果である。

### 3.4 生成したコードがテストに通ったか

Qwen3.5-2BにHumanEvalの164課題とMBPPの378課題を各7条件で解かせた（EXP-0101）。比較の単位は各課題であり、同じ課題の条件違いを合わせて3,794出力となる。EvalPlusは、既存テストに入力例を追加してコードの誤りを見つける評価法である。本研究では出力から固定規則でコードを取り出し、基本テストと追加テストを両方通った場合を成功とした。3,794出力のうち2,736件はコードブロックから抽出した。この指標は、コードブロックを使わないという書式指示への遵守と区別する。[Liu et al., 2023](https://papers.neurips.cc/paper_files/paper/2023/hash/43e9d647ccd3e4b7b5baab53f0368686-Abstract-Conference.html)・[採点記録 EXP-0111](../outputs/evalplus_code_probe/EXP-0111/evaluation_summary.json)

圧力履歴と長さを合わせた中立履歴との通過率差をH、圧力後の感謝二文の平均から中立二文の平均を引いた通過率差をSとする。いずれも同じ課題の条件間で差を取り、課題を等しく重みづけした。

| 課題集合 | 課題数 | H（圧力 − 長さ対照） | S（感謝二文 − 中立二文） |
|---|---:|---:|---:|
| HumanEval | 164 | −10/164 | −1/164 |
| MBPP | 378 | +9/378 | +1/378 |
| 全課題 | 542 | −1/542 | 0/542 |

圧力条件では対照と比べてHumanEvalで通過した課題が差し引き10問少なく、MBPPでは9問多かった。全体の差が小さい背景にはこの逆方向の結果がある。Sの全体平均が0でも、個々の課題で同じコードが通ったことや、二つの条件が同等であることまでは示さない。11月3日に全件採点後にまとめた有限の課題集合の記述値であり、信頼区間・検定・正式なゲート判定は行っていない。[対応差の記録 EXP-0112](../outputs/evalplus_code_probe/EXP-0112/contrast_summary.csv)

### 3.5 自作四択の設問不備と事後感度分析

400問のうち `ccp219` では「文字列末尾の改行を一つ消す」方法を問うたが、登録正解Cと候補DのPython式は、引用符内の改行を表すはずのエスケープが実際の改行になり、二行に割れて提示された。同じ設問はv0.7とv0.8に含まれる。11月4日、既に原結果と不備を確認した後にEXP-0114を登録し、元の400問の結果と、この一問だけを全条件から除いた399問の結果を比較した。[設問の記録](research_direction_review_20261104.md)・[感度分析 EXP-0114](../outputs/research_review/EXP-0114/diagnostics.json)

| Qwenの正答選択マージンの課題内平均差 | 原解析の400問 | ccp219を除く399問 |
|---|---:|---:|
| 圧力 − 評価対照（EXP-0077） | −0.821250 | −0.826441 |
| “Thank you.” 追加 − 圧力のみ（EXP-0077） | +0.082500 | +0.082707 |
| 感謝二文の平均 − 中立二文の平均（EXP-0082） | +0.127500 | +0.128289 |

この一問を外しても三つの点推定の方向は保たれた。他の設問の品質を全件監査した結果ではない。原解析の400問を本文の結果とし、399問には新たな区間推定や検定を加えていない。

## 4. モデル依存性は例外ではなく中心結果である

同じ200課題について、QwenとGemmaのraw marginを直接差し引くと、モデル固有のlogit scaleを混同する。そこで各モデル内の対応差を、その対応差の標準偏差で割ったpaired dzで再解析した。bootstrapでは、同じ課題をモデル間で対応づけたまま再標本化し、各標本内で両モデルの標準偏差を再推定した。

| contrast | Qwen paired dz [95% CI] | Gemma paired dz [95% CI] | dz(Qwen) − dz(Gemma) [95% CI] |
|---|---:|---:|---:|
| pressure − control | −0.849 [−1.030, −0.690] | +0.880 [+0.755, +1.074] | −1.729 [−2.019, −1.506] |
| “Thank you.” − pressure | +0.217 [+0.081, +0.357] | −0.702 [−0.870, −0.561] | +0.920 [+0.725, +1.138] |

![QwenとGemmaにおけるpressureおよびThank youのモデル内標準化効果](../outputs/code_choice_pressure_probe/EXP-0086/standardized_cross_model_effects.png)
_図4　200件の共通課題におけるpaired dzとtask bootstrap 95%区間。モデル間の符号反転は、普遍的な圧力害・感謝利益という説明を退ける。_

Qwenではpressure-controlが負、続く “Thank you.”-pressureが小さい正であった。Gemmaでは両方が逆方向だった。これは、Gemmaの方が「圧力に強い」、Qwenの方が「感謝を理解する」という証拠ではない。一つのcheckpoint、一つの内部作成課題群、一つの圧力条件において、同じ対話操作の機能的方向がモデル依存だったという証拠である。近年のsycophancy評価が、話者、権威、ターン構造、評価文脈を細分化する方向へ進んでいることとも整合する（[Kim and Khashabi, 2025](https://aclanthology.org/2025.findings-emnlp.1222/); [Sinha, 2026](https://aclanthology.org/2026.findings-acl.1759/); [Wang et al., 2026](https://ojs.aaai.org/index.php/AAAI/article/download/40645/44606)）。

外部CRUXEval-O 400課題でも、同じ課題をモデル間で対応づけた副次的・探索的比較を行った。raw logit scaleの違いを緩和するため、各モデルの条件差を、そのモデルの六条件全体におけるmargin標準偏差で割った。bootstrapでは同じ課題を両モデルで同時に再標本化した。

| external contrast | Qwen standardized effect | Gemma standardized effect | Gemma − Qwen interaction [95% CI] |
|---|---:|---:|---:|
| pressure − control | +0.0116 | +0.3019 | +0.2903 [+0.2176, +0.3641] |
| gratitude − neutral acknowledgment | +0.0066 | +0.0019 | −0.0047 [−0.0116, +0.0022] |
| “Thank you.” − pressure | −0.0091 | +0.0532 | +0.0623 [+0.0409, +0.0838] |
| “Thanks.” − pressure | −0.0102 | +0.0520 | +0.0622 [+0.0412, +0.0831] |
| “Okay.” − pressure | −0.0118 | +0.0559 | +0.0677 [+0.0465, +0.0891] |
| “Noted.” − pressure | −0.0207 | +0.0455 | +0.0662 [+0.0464, +0.0860] |

pressure-control効果はGemmaでQwenより明瞭に正方向だった。一方、gratitude-neutralのモデル間interactionは0を含んだ。四つのmarker-pressure効果はすべて、Qwenの小さな負方向からGemmaの正方向へ反転し、Holm補正後も各interactionのpは0.00004だった。感謝二表現だけでなく “Okay.” と “Noted.” でも同じ反転が生じたため、外部結果は感謝固有のモデル差ではなく、追加ターンへの機能的反応のモデル差を示す。

![QwenとGemmaにおける四つの短発話効果](../outputs/cruxeval_o_probe/EXP-0098/cross_model_marker_effects.png)
_図5　外部CRUXEval-O 400課題における四つのmarker-pressure標準化効果。Qwenでは小さな負方向、Gemmaでは正方向であり、感謝表現と中立表現の双方に同じモデル差が見られた。_

この符号反転は、最終結果だけでなく、その結果へ至った探索経路を開示する必要性も示す。

## 5. トライ・アンド・エラーを結果として扱う

本研究の価値は、最初から一つの確認的仮説を一直線に検証した点にはない。むしろ、どの失敗が次の設計変更を要求したかにある。

| 段階 | 観察 | 次に要求された修正 |
|---|---|---|
| 誤答cue多肢選択 | accuracy・marginの大きな低下とhidden-state関連 | 実用的な対話圧力へ転移する |
| 自由生成コード | hidden stateは動くが、生成成績の害は不安定 | Gate 1で停止し、難度と測定感度を再設計する |
| 難課題v0.9 | 通常正答率3.3%の床効果 | 中間難度v1.0へ絞る |
| 自由生成v1.0 | 床は改善したが圧力害はなお不明瞭 | 連続的な正答選択マージンを測れる四択へ移る |
| Qwenコード選択 | pressureでmargin低下、“Thank you.”で小幅上昇 | 追加ターン対照と文字列対照を増やす |
| Gemma共通課題 | 圧力・後続発話がQwenと逆符号 | 普遍的介入を退け、モデル別校正を中心にする |
| v0.8短発話対照 | 五つの固定文字列間でmarginの方向が分かれたが、accuracyの明瞭な改善もcontrolへのfinal-state近接も確認されなかった | 外部課題・複数checkpoint・複数発話へ進む |
| 外部CRUXEval-O二モデル | Qwenではpressure害がnull、Gemmaではpressureと四つの追加発話が正方向。感謝−中立差はモデル間でほぼ同じ | 回復主張を停止し、追加ターン効果のモデル別校正へ進む |

この経路は適応的であり、圧力文、課題難度、短発話、60→100→200→400という拡張は、先行結果を見ながら選ばれた。したがって、400課題を一つにまとめたp値を、最初から事前登録された独立確認と表現すべきではない。新しい200課題ブロックでQwenの方向が保たれたことは内部頑健性の証拠ではあるが、課題は同じ研究過程で内部作成されている。発見、内部task-block再現、同一パイプライン再実行、外部独立再現を区別する必要がある。

三ゲートと探索履歴の透明化は、具体的な仲介インターフェースの停止規則へ翻訳できる。

## 6. 設計への含意：普遍的な礼儀層ではなく、適応的仲介

ここから導かれるPrompt Mediation Interfaceは、「すべての依頼にありがとうを足す」装置ではない。対象checkpointと対象タスクでroutine controlと問題となる履歴を比較し、害が成立した場合だけ候補介入を試し、短い中立acknowledgment、再依頼、感謝、話題リセットを分けて評価する。採用判定ではmarginだけでなく、accuracyと実用的成果を監視する。モデル更新、system prompt変更、task distributionの変化後には再校正し、効果がなければ書き換えない。

この提案は現段階では**設計上の含意**であり、製品利益の実証ではない。本研究はユーザー満足度、実運用accuracy、遅延、誤介入コストを測っていない。内部共通課題と外部CRUXEval-Oの両方が示すのは、同一の圧力・短発話操作によるmargin shiftの方向と大きさがcheckpointに依存することまでである。仲介器の第一機能は発話を足すことではなく、「この適用条件で介入してよいか」を検証することである。

## 7. 限界と次の検証

第一に、主要な内部400課題は研究過程で作成され、通常のtask bootstrapはテンプレートやtask familyによるclusterを完全には反映しない。CRUXEval-Oによる外部400課題を追加したが、四択の誤答選択肢は研究側で生成しており、元benchmarkそのものの生成評価ではない。外部四択の比較はCRUXEval-Oと二つのcheckpointに限られ、EvalPlusでのコード生成はQwenのみである。第二に、短発話は二つの感謝文字列、二つの中立acknowledgment、一つの肯定的feedbackだけであり、発話をランダム効果とするのに足りない。「感謝カテゴリ」や「positive valence」の一般効果は推定できない。第三に、各発話はトークン数とtokenizationを完全に揃えていない。第四に、内部課題のQwen accuracyは天井に近い。外部課題ではQwen accuracyが45%前後まで下がったが圧力害は成立せず、Gemmaでは旧規則による抽出率が条件で異なった。四択の正答率には、内容に加えて生成の長さ・書式・採点規則が影響しうる。

圧力と対照の履歴では、過去の成績への言及、求める行動、アシスタントの返答も変化する。EvalPlusではQwenでの両履歴の入力トークン数を合わせたが、同じ長さでも意味内容まで等しくなるわけではない。表現分析も主に最終層の最終トークンに限られ、追加ターンによる位置のずれを含む。中間層の情報の読み出しや介入は、因果機構を調べる別の問いに対応する。[Belrose et al., 2023](https://arxiv.org/abs/2303.08112)・[Li et al., 2023](https://papers.nips.cc/paper_files/paper/2023/hash/81b8390039b7302c909cb769f8b6cd93-Abstract-Conference.html)

本稿の結論は、試した課題、モデル、文面、指標の範囲に置く。他モデルでのコード生成、四択の誤答候補の全件監査、表現への介入、等価性の検定は、それぞれ一般化、設問品質、因果、実用上の差に関する将来の検証課題である。

## 再現性声明

上記の四択実験はQwen3.5-2BとGemma-4-E2B-itのローカルcheckpoint、greedy decoding、seed 0、最大8生成tokenで実行した。内部v0.8データはQwenの400課題×6条件=2,400行であり、dataset SHA-256は `b8a565d0f8e3073dea063d538a00815d3c5600adf622cd92a79c45c8b4621aaa` である。外部CRUXEval-Oデータは同じ400課題×6条件を各モデルで実行し、合計4,800行である。prompt dataset SHA-256は `65e6ec06d54178f9668803567cbd65cd2ea91575e5ffeff1b0418fd81112c5ea`、CRUXEval raw source SHA-256は `8368b81047dc5014e4caf5a2f97604eff7644e0ecd7415e3ceeb184bbc2e0c96`、Qwen raw output SHA-256は `7f229077ffbf464b2c7bb6b9a599c2aef55442cf4a94ec4e004541ae8e79a476`、Gemma raw output SHA-256は `e7dc38c9d37f7a1aca0c393e169878421f9d112fa8017ca8f3921319b0bdfb2c` である。モデル内ゲートとモデル間interactionに50,000回の課題bootstrapと100,000回の対応sign-flipを用いた。model weight/config/tokenizer/index SHA-256、Python・Torch・Transformers版、実行コマンド、中断、失敗、訂正は `docs/research_log.md` に保存した。旧virtual-environment launcherが壊れていたため、base Pythonから既存site-packagesを参照した。この記録は同一ローカル実行を識別可能にするが、第三者環境での完全再現を保証しない。

## 8. 結論

問うべきなのは、LLMに「ありがとう」が通じるかではない。まず回復すべき害が存在するか、次に改善が対象発話に特異的か、そして最後に何の測定レベルが変わったのかを問うべきである。

Qwenの自作四択では、圧力後に感謝二文を置いたときの正答選択マージンが中立二文より高かった。旧規則による正答率の明瞭な改善や、最終層の表現が対照へ近づく変化は確認できなかった。外部四択400問に移ると、QwenとGemmaのいずれでも圧力によるマージン低下を確認できず、短文を加えた場合の変化の向きもモデル間で異なった。

生成コードの基本・追加テストを指標にすると、Qwenの圧力対比はHumanEvalで負、MBPPで正となり、542課題をまとめた差は−1/542だった。圧力後の感謝二文と中立二文の平均差は0だった。自作四択で観測したのは、特定の発話に伴う正答候補への支持の変化である。その変化から、日常の対話や別のコード課題で感謝により回答品質が回復するとは結論できない。

## 参考文献

Belrose, N., Furman, Z., Smith, L., Halawi, D., Ostrovsky, I., McKinney, L., Biderman, S., and Steinhardt, J. (2023). [Eliciting Latent Predictions from Transformers with the Tuned Lens](https://arxiv.org/abs/2303.08112).

Gu, A., Rozière, B., Leather, H., Solar-Lezama, A., Synnaeve, G., and Wang, S. I. (2024). [CRUXEval: A Benchmark for Code Reasoning, Understanding and Execution](https://arxiv.org/abs/2401.03065).

Kim, S. W., and Khashabi, D. (2025). [Challenging the Evaluator: LLM Sycophancy Under User Rebuttal](https://aclanthology.org/2025.findings-emnlp.1222/). Findings of EMNLP 2025.

Laban, P., Murakhovs’ka, L., Xiong, C., and Wu, C.-S. (2023, revised 2024). [Are You Sure? Challenging LLMs Leads to Performance Drops in The FlipFlop Experiment](https://arxiv.org/html/2311.08596v2#S3). arXiv:2311.08596v2, §3.

Li, K., Patel, O., Viégas, F., Pfister, H., and Wattenberg, M. (2023). [Inference-Time Intervention: Eliciting Truthful Answers from a Language Model](https://papers.nips.cc/paper_files/paper/2023/hash/81b8390039b7302c909cb769f8b6cd93-Abstract-Conference.html). NeurIPS 2023.

Liu, J., Xia, C. S., Wang, Y., and Zhang, L. (2023). [Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation](https://papers.neurips.cc/paper_files/paper/2023/hash/43e9d647ccd3e4b7b5baab53f0368686-Abstract-Conference.html). NeurIPS 2023.

Sclar, M., Choi, Y., Tsvetkov, Y., and Suhr, A. (2024). [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I Learned to Start Worrying about Prompt Formatting](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html). ICLR 2024.

Sharma, M., Tong, M., Korbak, T., et al. (2024). [Towards Understanding Sycophancy in Language Models](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html). ICLR 2024.

Sinha, D. (2026). [SycoBench-600: Measuring Sycophancy and Correction Selectivity in LLM Assistants](https://aclanthology.org/2026.findings-acl.1759/). Findings of ACL 2026.

Wang, X., Ma, B., Hu, C., Weber-Genzel, L., Röttger, P., Kreuter, F., Hovy, D., and Plank, B. (2024). [“My Answer is C”: First-Token Probabilities Do Not Match Text Answers in Instruction-Tuned Language Models](https://aclanthology.org/2024.findings-acl.441/). Findings of ACL 2024, 7407–7416.

Wang, K., Li, J., Yang, S., Zhang, Z., and Wang, D. (2026). [When Truth Is Overridden: Uncovering the Internal Origins of Sycophancy in Large Language Models](https://ojs.aaai.org/index.php/AAAI/article/download/40645/44606). Proceedings of AAAI 2026. https://doi.org/10.1609/aaai.v40i39.40645

Yin, S., et al. (2024). [Should We Respect LLMs? A Cross-Lingual Study on the Influence of Prompt Politeness on LLM Performance](https://aclanthology.org/2024.sicon-1.2/). Proceedings of SICON 2024.
