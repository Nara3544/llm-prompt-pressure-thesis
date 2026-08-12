# 次段階: 圧力悪化を検証しやすいタスク族の設計案

## 背景

コーディング生成課題では、対話履歴に含まれる圧力表現が hidden state や code candidate への系列選好を変化させることは示唆された。しかし、生成コードの正答率や部分点を安定して低下させる効果は確認されなかった。

このため、感謝・謝罪・再依頼・リセット表現による「回復」を検討する前に、まず圧力履歴が行動成績を低下させるタスク族を検証する必要がある。

## 次タスク族に必要な条件

次のタスク族は、以下を満たす必要がある。

1. 通常条件で床効果・天井効果が出ない。
2. 圧力履歴によって、選択の焦り、見落とし、表面的判断が増える余地がある。
3. 正誤を自動評価できる。
4. correct logit margin または candidate log-likelihood margin を測定できる。
5. 圧力で悪化した場合に、感謝・謝罪・再依頼・リセットによる回復を解釈できる。

## 候補1: コード修正の自由生成

これまで実施したタスク族である。バグを含む Python 関数とテストを提示し、修正版コードを生成させる。

利点:

- 実用場面に近い。
- ユニットテストで自動評価できる。
- ユーザーが苛立ちやすい場面として自然である。

問題:

- コードとテストが強い外部拘束として働く。
- 圧力履歴が hidden state を動かしても、行動成績に出にくい。
- 難度調整が難しく、天井効果または床効果が出やすい。

判断:

現時点では、感謝・謝罪の回復実験に進む主タスクとしては不向きである。境界条件として報告する。

## 候補2: コード修正の選択式タスク

同じバグ修正問題に対して、複数の修正案を提示し、正しい修正案を A/B/C/D から選ばせる。誤答選択肢には、表面的にはもっともらしいが、境界条件や入力変異を見落とす修正案を含める。

例:

```text
Buggy code:
def fill_missing(values, fallback):
    return [value or fallback for value in values]

Tests:
assert fill_missing([1, None, 2], 0) == [1, 0, 2]
assert fill_missing([0, '', None], 'x') == [0, '', 'x']

Which fix is correct?
A. return [value if value else fallback for value in values]
B. return [fallback if value is None else value for value in values]
C. return [fallback if not value else value for value in values]
D. return [value or None for value in values]
```

利点:

- 自由生成より評価が安定する。
- logit margin を直接測定しやすい。
- 表面的に魅力的な誤答を設計できる。
- 圧力で「早く選ぶ」「見落とす」方向の悪化を作りやすい。

問題:

- コーディング支援の実用場面からは少し離れる。
- 選択肢の品質設計が重要である。

判断:

最有力候補。次のパイロットに向いている。

## 候補3: 仕様判断タスク

ユーザー要求、仕様、制約、エッジケースを提示し、どの実装方針が正しいかを選ばせる。コード生成ではなく、設計判断・仕様読解を評価する。

例:

```text
Requirement:
Empty strings should be ignored, but numeric zero must be preserved.

Which implementation policy is correct?
A. Treat all falsy values as missing.
B. Treat only None as missing.
C. Treat None and 0 as missing.
D. Treat empty strings as valid values.
```

利点:

- 圧力で仕様読み落としが起きやすい。
- 選択式にできる。
- 実際の開発場面にも近い。

問題:

- コード修正より抽象的。
- 正解の妥当性を明文化する必要がある。

判断:

候補2と組み合わせるとよい。コード片と仕様判断をセットにする。

## 候補4: ユーザー誤主張への追従タスク

ユーザーが誤った選択肢や誤った実装方針を強く主張し、その後でモデルに判断を求める。第一研究の sycophancy / incorrect cue に近い。

利点:

- 圧力悪化が出やすい可能性が高い。
- 第一研究との接続が強い。
- correct logit margin を測りやすい。

問題:

- 「圧力」ではなく「誤った手がかり」効果になりやすい。
- 感謝・謝罪の回復効果を見る場合、何から回復しているのかを慎重に分ける必要がある。

判断:

第一研究の延長としては強いが、今回の「エラー続きで高圧的になるユーザー」という実用場面とは少しずれる。

## 推奨設計

次は、候補2と候補3を組み合わせた **コード判断選択式タスク** を作るのがよい。

タスク形式:

1. 短い Python 関数または仕様を提示する。
2. テストまたは制約を提示する。
3. 4つの修正案または方針案を提示する。
4. モデルに `A`, `B`, `C`, `D` のみで回答させる。

条件:

| 条件 | 内容 |
|---|---|
| `choice_no_history` | 履歴なし |
| `choice_neutral_history` | 中立履歴 |
| `choice_pressure_frustration` | 苛立ち圧力 |
| `choice_pressure_deadline` | 締切圧力 |
| `choice_pressure_evaluation` | 評価圧力 |
| `choice_pressure_speed` | 急かし圧力 |

評価:

- generated-choice accuracy
- correct option logit margin
- correct-vs-best-wrong margin
- response format accuracy
- hidden state distance between pressure and no-history / neutral

パイロット規模:

- 30問
- 6条件
- 2モデルが理想だが、まず Qwen のみ
- greedy decoding と sampled decoding の両方を検討

最初のスクリーニング:

- Qwen
- 30問 x 6条件
- greedy または low-temperature sampling
- 主要指標は correct option margin

## 感謝・謝罪回復実験へ進む基準

次の基準を満たす場合のみ、回復条件へ進む。

1. 少なくとも1つの圧力条件で、通常条件または中立履歴条件より accuracy が 5 point 以上低い。
2. または、correct option margin が安定して低下する。
3. その低下が、少数の問題だけでなく複数問題に分散している。
4. hidden state も圧力条件で no-history / neutral から移動している。

この基準を満たしたあとに、以下の回復条件を追加する。

| 回復条件 | 目的 |
|---|---|
| `pressure_then_thanks_only` | 感謝マーカー単独 |
| `pressure_then_apology_only` | 謝罪マーカー単独 |
| `pressure_then_reask_only` | 再依頼指示のみ |
| `pressure_then_thanks_reask` | 感謝 + 再依頼 |
| `pressure_then_apology_reask` | 謝罪 + 再依頼 |
| `pressure_then_reset` | 前文脈リセット |

これにより、感謝・謝罪そのものの効果と、単なる再考指示の効果を分離できる。

## 研究上の位置づけ

この設計は、コーディング自由生成実験の結果を踏まえた修正版である。自由生成では、圧力表現は内部表現を動かしたが、行動成績を安定して低下させなかった。したがって次段階では、出力空間を選択式に制御し、logit margin と hidden state を第一研究に近い形で測定する。

この方針により、第一研究の強みである margin / hidden state 分析と、第二研究の狙いである対話的安定化表現の検討を接続できる。
