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
