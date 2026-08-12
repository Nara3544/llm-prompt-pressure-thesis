# CRUXEval-O外部検証メモ

## 位置づけ

内部作成した400件のコード選択課題では、Qwen3.5-2Bにおいて強い評価圧力がcorrect-option log-probability marginを低下させ、`Thank you.`がその一部を戻す結果が得られた。EXP-0090からEXP-0098では、この順序が独立に公開された短いPython課題でも再現するか、さらに同じ課題でQwenとGemmaの方向が一致するかを検証した。

CRUXEvalの800件から、モデル出力を見ずに400件を固定した。プログラム、入力、正解出力はCRUXEval由来であり、四択化に必要な三つの誤答選択肢のみ研究側で決定的に生成した。Qwen3.5-2BとGemma-4-E2B-itのそれぞれに、routine control、strong pressure、pressure後の`Thank you.`、`Thanks.`、`Okay.`、`Noted.`の六条件を提示した。各モデル2,400出力、合計4,800出力である。

両モデルとも400課題と六条件が完全に対応し、prompt IDの重複、条件欠損、marginまたはhidden-state値の欠損はなかった。モデル間比較は同じ課題を対応づけたまま行った。ただし、raw logit marginの分散はモデル間で異なるため、モデル間interactionでは各モデルの六条件を通じたmargin標準偏差で条件差を標準化した。raw hidden-state空間はアーキテクチャ間で直接比較していない。

## モデル内の主要ゲート

| model | contrast | paired margin difference | bootstrap 95% CI | sign-flip p | gate decision |
|---|---|---:|---:|---:|---|
| Qwen | pressure - control | +0.0159 | [-0.0187, +0.0506] | 0.36284 | pressure harmなし |
| Gemma | pressure - control | +1.5450 | [+1.2112, +1.8752] | 0.00001 | pressure harmなし。逆に正方向 |
| Qwen | gratitude - neutral acknowledgment | +0.0091 | [+0.0009, +0.0170] | 0.03210 | 文字列差あり。ただし回復解釈不可 |
| Gemma | gratitude - neutral acknowledgment | +0.0097 | [-0.0131, +0.0321] | 0.40483 | 感謝文字列差なし |

Qwenではpressure-control差がほぼゼロで、control accuracy 45.0%、pressure accuracy 45.25%だった。したがって、回復対象となる圧力害は確認されなかった。感謝二条件と中立応答二条件の小さな差は残ったが、`Thank you.`と`Thanks.`はいずれもpressure-onlyよりmarginが低く、主として`Noted.`の低下によって複合差が正になっていた。

Gemmaではpressure-control差が明瞭な正値で、control accuracy 14.0%、pressure accuracy 32.0%だった。これは圧力が性能を害したという仮説と逆方向である。四つの追加発話はすべてpressure-onlyよりmarginを上げ、差は`Noted.`の+0.2327から`Okay.`の+0.2861までだった。感謝二条件と中立二条件の差はほぼゼロであるため、Gemmaの結果は感謝内容よりも、追加された短い応答ターンまたはそのturn構造に整合する。

## Qwen-Gemmaの対応比較

モデル内の条件差を各モデルのpooled margin SDで割った標準化interactionでは、pressure-control効果はQwenの+0.0116に対してGemmaは+0.3019だった。Gemma-Qwen差は+0.2903、95% CI [+0.2176, +0.3641]、p=0.00001である。一方、gratitude-neutral効果のモデル間差は-0.0047、95% CI [-0.0116, +0.0022]、p=0.18355で、モデル間差を支持しなかった。

四つのmarker-pressure効果は、Qwenでは-0.0091から-0.0207、Gemmaでは+0.0455から+0.0559となった。標準化interactionは+0.0622から+0.0677で、四条件すべての95% CIが0より上、Holm-adjusted pは0.00004だった。重要なのは、感謝表現だけでなく`Okay.`と`Noted.`でも同じモデル間反転が生じた点である。したがって、ここで安定しているのは「感謝の利益」ではなく、「短い追加ターンへの反応がモデルに依存する」という結果である。

## 測定上の注意

Qwenのgenerated-choice format rateは全条件で100%だったが、Gemmaはcontrol 25.0%、pressure 48.5%、marker条件51.75%から53.75%だった。このため、モデル間のgenerated accuracy差は形式追従性を含む副次指標として扱う。主結論は、選択肢文字列の次token確率から直接計算したcorrect-option marginに置く。

最終層・最終トークンのhidden stateは、両モデルとも四つのmarker条件すべてでcontrolからのL2距離がpressure-onlyより大きかった。controlへの表現回復は観察されなかった。ただし、marker条件では追加ターンによってトークン数と絶対位置が変わるため、この距離は各モデル内の記述的指標であり、モデル間のraw距離は比較できない。

## 結論

外部検証は、内部課題で得た「圧力害から感謝で部分回復」という連鎖をQwenでもGemmaでも再現しなかった。Qwenでは圧力害がnull、Gemmaでは圧力操作がむしろ正方向だった。Gemmaで四つの短発話すべてがpressure-onlyを上回り、Qwenでは同じ四発話が小さな負方向だったことから、最もdefensibleな主張は「短い追加ターンはモデルと課題に依存してdecision marginを変えるが、感謝固有の回復効果は確認されていない」である。

Prompt Mediation Interfaceを実用化するには、対象モデルとタスクごとに害を先に確認し、感謝表現をpressure-onlyだけでなく、turn数と長さを揃えた複数の中立対照と比較する必要がある。モデル更新後には同じ校正を再実行し、Gate 1またはGate 2が成立しなければ介入を採用しない。
