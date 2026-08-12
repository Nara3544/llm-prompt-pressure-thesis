---
title: 『ありがとう』はLLMを回復させるのか
subtitle: 対話マーカー効果を判定する三つのゲート
document_type: COMMENTARY / EMPIRICAL REANALYSIS
date: 2026-08-08
note: 卒業論文に基づくコメンタリー論文・外部二モデル検証追加版
---

## 要旨

大規模言語モデル（LLM）に感謝や謝罪を伝えると出力が改善する、という説明は直感的である。しかし、この説明は、短い追加ターンの効果、特定の文字列への条件付き反応、正答候補への連続的な支持、最終選択、内部表現の変化を一つの「回復」にまとめてしまう。本稿は、卒業論文で行った誤答手がかり実験、自由生成コード実験、コード選択実験を再検討し、対話的回復を主張するための三つの報告ゲートを提案する。第一は、介入前に回復すべき害が成立しているか。第二は、改善が追加ターン一般ではなく、検討対象の発話に特異的か。第三は、正答選択マージン、選択正答率、実用的タスク成果、内部表現の各レベルを分離したか、である。内部作成した400件のコード選択課題では、Qwen3.5-2Bにおいて二つの感謝文字列の平均が二つの中立acknowledgmentより正答選択マージンで+0.1275高かった（bootstrap 95% CI [+0.1150, +0.1403]）。ただし、明瞭なaccuracy改善はなく、final-layer/final-token L2距離もcontrolへ近づかなかった。さらに、外部benchmark CRUXEval-Oから固定した400件をQwenとGemmaの両方で評価した。pressure-control差はQwenで+0.0159（95% CI [−0.0187, +0.0506]）、Gemmaで+1.5450（[+1.2112, +1.8752]）となり、どちらも回復対象となる圧力害を示さなかった。感謝二文字列と中立acknowledgment二文字列の差はQwenで+0.0091、Gemmaで+0.0097だったが、Gemmaの区間は0を含み、両モデルともGate 1不成立のため回復とは解釈できない。四つの短発話はQwenではpressure-onlyより小さな負方向、Gemmaではすべて正方向であり、標準化したモデル間interactionは+0.0622から+0.0677だった。したがって、本稿が提案するのは普遍的な「感謝プロンプト」ではなく、モデル、課題、指標、文字列を明記し、害の存在を先に検証する条件付きの報告・設計原則である。

**キーワード：** 大規模言語モデル、プロンプト感受性、sycophancy、対話マーカー、正答選択マージン、hidden state、再現性

## 1. 「AIには丁寧に話すべきか」という問いの落とし穴

「ありがとう」と言われたLLMは、いったん乱れた判断を立て直すのだろうか。この問いは分かりやすい。しかし、実験上は少なくとも四つの異なる問いを含んでいる。第一に、先行する対話履歴は本当に成績を悪化させたのか。第二に、後続発話の効果は感謝の語用内容によるのか、それとも追加ターン、追加トークン、話題境界の合図によるのか。第三に、変化したのは正答候補への相対的支持なのか、実際の選択なのか、テストを通る成果物なのか。第四に、hidden stateが動いたことは、行動の回復や因果機構を意味するのか。後二者は、異なる測定レベルを分離する一つのゲートにまとめられる。

先行研究は、LLMがユーザーの見解や後続の反論に追従しうること、またプロンプトの形式や丁寧さに感受性をもつことを示してきた（[Sharma et al., 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html); [Sclar et al., 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html); [Yin et al., 2024](https://aclanthology.org/2024.sicon-1.2/); [Kim and Khashabi, 2025](https://aclanthology.org/2025.findings-emnlp.1222/); [Sinha, 2026](https://aclanthology.org/2026.findings-acl.1759/))。だが、出力が変わるという事実から、モデルが人間と同じ意味で感謝、圧力、敬意を経験したとは推論できない。本稿で「圧力」と呼ぶものも、否定的な失敗フィードバック、厳格な評価予告、命令表現、文長を一緒に変える一つの**操作的プロンプトパッケージ**であり、心理学的構成概念を単独で分離したものではない。

本稿の目的は、「ありがとうは効く」という結論を補強することではない。むしろ、その結論を言う前に何を確かめなければならないかを、成功・null result・設計変更・モデル間の符号反転を含む研究経路から示すことである。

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
| 選好 | 正答候補への相対的支持が動いたか | correct-option log-probability margin | 実用的品質そのものではない |
| 選択 | decision boundaryを越えたか | generated-choice accuracy | 天井・床で変化を見落としうる |
| 実用成果 | 生成物が課題を解いたか | unit-test pass、部分点 | 課題仕様や採点器に依存する |

したがって、本稿では “behavioral recovery” という広い語を避け、観察量に合わせて「正答選択マージンの上昇」「accuracyの変化」「final-layer/final-token L2距離の変化」と書く。とくに追加発話条件では入力トークン数と絶対位置が異なるため、最終トークンベクトルの距離は語彙意味だけでなく、長さ、位置、chat templateの影響を含む。また、margin差と距離差はどちらもpressure条件との差を含むため、その共通部分だけで課題単位の相関が生じる可能性がある。

追加実験EXP-0082が直接検証するのはGate 2である。Gate 1は既存のQwen v0.7比較を根拠とし、Gate 3は同じ出力に対するaccuracyと表現指標を分離して報告することで扱う。

## 3. 追加実験：五つの短発話は同じ働きをするか

### 3.1 方法と事前固定した解析

対象はQwen3.5-2Bと、内部作成した400件の四択コード判断課題である。同じ課題に六条件を対応づけた。五つの短発話条件では圧力履歴、assistant bridge、対象課題、turn構造を揃え、これらとは別に短発話を含まない強い評価圧力条件を完全再実行した。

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

generated-choice accuracyは慎重に扱う必要がある。Qwenのformat rateは全条件100%だったが、Gemmaはcontrol 25.0%、pressure 48.5%、marker条件51.75%から53.75%だった。そこで主なモデル比較は、生成文の形式に依存せず、選択肢文字列の次token確率から計算したcorrect-option marginに置いた。最終層・最終トークンのhidden stateは、両モデルとも四つの追加発話すべてでcontrolからのL2距離がpressure-onlyより大きかった。ただし、追加ターンは入力長と最終token位置を変えるため、各モデル内でも記述的であり、raw距離をモデル間で比較することはできない。

外部検証は、内部課題で得た圧力害と部分回復の連鎖を再現しなかった。残ったのは、短い追加ターンへの反応方向そのものがモデルによって異なるという結果である。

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

第一に、主要な内部400課題は研究過程で作成され、通常のtask bootstrapはテンプレートやtask familyによるclusterを完全には反映しない。CRUXEval-Oによる外部400課題を追加したが、四択の誤答選択肢は研究側で生成しており、元benchmarkそのものの生成評価ではない。外部検証も一つのbenchmarkと二つのcheckpointに限られる。第二に、短発話は二つの感謝文字列、二つの中立acknowledgment、一つの肯定的feedbackだけであり、発話をランダム効果とするのに足りない。「感謝カテゴリ」や「positive valence」の一般効果は推定できない。第三に、各発話はトークン数とtokenizationを完全に揃えていない。第四に、内部課題のQwen accuracyは天井に近い。外部課題ではQwen accuracyが45%前後まで下がったが圧力害は成立せず、Gemmaではgenerated-choice format rateがcontrol 25.0%、他条件48.5%から53.75%と異なったため、accuracyのモデル間比較には形式追従性が混ざる。

第五に、pressure-controlは複数の語用要素と長さを同時に変えるため、心理学的な「圧力」を単離していない。第六に、表現分析は主にfinal-layer/final-tokenであり、追加発話による位置ずれを含む。tuned lensやactivation interventionの研究が示すように、中間表現から最終挙動への関係を論じるには層別読出しや因果介入が必要である（[Belrose et al., 2023](https://arxiv.org/abs/2303.08112); [Li et al., 2023](https://papers.nips.cc/paper_files/paper/2023/hash/81b8390039b7302c909cb769f8b6cd93-Abstract-Conference.html)）。一つのL2距離が近づかなかったことは、他層、他方向、他の表現要約での変化を排除しない。

次の実験では、複数の外部task source、複数checkpoint、token-lengthを近づけた複数paraphrase、内容を最小化した追加ターン対照を用い、task familyとutteranceを交差因子として扱うべきである。外部選択課題では誤答選択肢も独立に作成・監査し、pressure-onlyを上回ることと中立発話を上回ることを分けて検定する必要がある。accuracyが変わらないという主張を重視するなら、実用上意味のある等価幅も事前に定めるべきである。

## 再現性声明

追加実験はQwen3.5-2BとGemma-4-E2B-itのローカルcheckpoint、greedy decoding、seed 0、最大8生成tokenで実行した。内部v0.8データはQwenの400課題×6条件=2,400行であり、dataset SHA-256は `b8a565d0f8e3073dea063d538a00815d3c5600adf622cd92a79c45c8b4621aaa` である。外部CRUXEval-Oデータは同じ400課題×6条件を各モデルで実行し、合計4,800行である。prompt dataset SHA-256は `65e6ec06d54178f9668803567cbd65cd2ea91575e5ffeff1b0418fd81112c5ea`、CRUXEval raw source SHA-256は `8368b81047dc5014e4caf5a2f97604eff7644e0ecd7415e3ceeb184bbc2e0c96`、Qwen raw output SHA-256は `7f229077ffbf464b2c7bb6b9a599c2aef55442cf4a94ec4e004541ae8e79a476`、Gemma raw output SHA-256は `e7dc38c9d37f7a1aca0c393e169878421f9d112fa8017ca8f3921319b0bdfb2c` である。モデル内ゲートとモデル間interactionに50,000回の課題bootstrapと100,000回の対応sign-flipを用いた。model weight/config/tokenizer/index SHA-256、Python・Torch・Transformers版、実行コマンド、中断、失敗、訂正は `docs/research_log.md` に保存した。旧virtual-environment launcherが壊れていたため、base Pythonから既存site-packagesを参照した。この記録は同一ローカル実行を識別可能にするが、第三者環境での完全再現を保証しない。

## 8. 結論

問うべきなのは、LLMに「ありがとう」が通じるかではない。まず回復すべき害が存在するか、次に改善が対象発話に特異的か、そして最後に何の測定レベルが変わったのかを問うべきである。

卒業論文から追加実験までの経路は、文脈手がかりがLLMのhidden stateと出力分布を大きく変えうる一方、その変化の方向と実用的意味がモデル、課題、難度、文字列、指標に依存することを示した。内部400課題では試した五つの文字列の範囲でGate 2を支持したが、Gate 3が要求する分離によって、marginは上昇してもaccuracyに明瞭な改善はなく、final-state L2距離はcontrolへ近づかなかった。外部CRUXEval-O 400課題では、Qwenのpressure-control効果はほぼnull、Gemmaは明瞭な正方向であり、どちらもGate 1の圧力害を支持しなかった。gratitude-neutral差はモデル間でほぼ変わらず、四つの短発話はQwenの小さな負方向からGemmaの正方向へ一括して反転した。これは感謝固有の回復より、追加ターンへの反応がモデル依存であることを示す。内部・外部のモデル差とGate 1不成立は、対話介入を普遍的な作法として配布する根拠を退ける。

> 「ありがとう」を魔法の修復語として扱うのではなく、害の成立、発話特異性、測定レベルを順に検証する。対話的介入は礼儀の一般則ではなく、反証可能な条件付き操作として設計されるべきである。

## 参考文献

Belrose, N., Furman, Z., Smith, L., Halawi, D., Ostrovsky, I., McKinney, L., Biderman, S., and Steinhardt, J. (2023). [Eliciting Latent Predictions from Transformers with the Tuned Lens](https://arxiv.org/abs/2303.08112).

Gu, A., Rozière, B., Leather, H., Solar-Lezama, A., Synnaeve, G., and Wang, S. I. (2024). [CRUXEval: A Benchmark for Code Reasoning, Understanding and Execution](https://arxiv.org/abs/2401.03065).

Kim, S. W., and Khashabi, D. (2025). [Challenging the Evaluator: LLM Sycophancy Under User Rebuttal](https://aclanthology.org/2025.findings-emnlp.1222/). Findings of EMNLP 2025.

Li, K., Patel, O., Viégas, F., Pfister, H., and Wattenberg, M. (2023). [Inference-Time Intervention: Eliciting Truthful Answers from a Language Model](https://papers.nips.cc/paper_files/paper/2023/hash/81b8390039b7302c909cb769f8b6cd93-Abstract-Conference.html). NeurIPS 2023.

Sclar, M., Choi, Y., Tsvetkov, Y., and Suhr, A. (2024). [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I Learned to Start Worrying about Prompt Formatting](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html). ICLR 2024.

Sharma, M., Tong, M., Korbak, T., et al. (2024). [Towards Understanding Sycophancy in Language Models](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html). ICLR 2024.

Sinha, D. (2026). [SycoBench-600: Measuring Sycophancy and Correction Selectivity in LLM Assistants](https://aclanthology.org/2026.findings-acl.1759/). Findings of ACL 2026.

Wang, K., Li, J., Yang, S., Zhang, Z., and Wang, D. (2026). [When Truth Is Overridden: Uncovering the Internal Origins of Sycophancy in Large Language Models](https://ojs.aaai.org/index.php/AAAI/article/download/40645/44606). Proceedings of AAAI 2026. https://doi.org/10.1609/aaai.v40i39.40645

Yin, S., et al. (2024). [Should We Respect LLMs? A Cross-Lingual Study on the Influence of Prompt Politeness on LLM Performance](https://aclanthology.org/2024.sicon-1.2/). Proceedings of SICON 2024.
