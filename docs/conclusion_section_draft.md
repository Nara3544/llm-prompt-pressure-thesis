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
