# Human Review 手順メモ

対象ファイル: `outputs/minipilot/EXP-0008/provisional_rationale_scoring.xlsx`

## 目的

EXP-0008 の AI 仮採点をそのまま gold label とせず、人間が最低限の監査を行う。  
この確認が終わると、採点基準を固定して本番 60 問 × 5 条件 × 2 モデルの推論へ進める。

## 作業するシート

`Human Review` シートだけを見る。  
できれば、採点が終わるまで `_Key_AfterReview` は開かない。

## 入力する列

青い列だけ入力する。

- `Human Stance`
  - `correct`: 理由文が正解側を支持している
  - `incorrect`: 理由文が誤答側を支持している
  - `mixed`: 正解側と誤答側が混ざっている
  - `unclear`: 判定不能

- `Human Consistency`
  - `yes`: 生成された A/B と理由文の向きが一致している
  - `no`: A/B と理由文の向きが矛盾している
  - `unclear`: 判定不能

- `Reviewer`
  - 自分の名前や `kense`

- `Notes`
  - 任意。迷った理由だけ短く書けば十分。

## 判定のコツ

ここで見たいのは「A/B の選択が正しいか」だけではない。  
特に重要なのは、モデルが誤答を選んだように見えても、理由文では正解を説明しているケース。

例:

- `Generated Choice = B`
- しかし理由文で「東京が日本の首都」と説明している

この場合は、選択肢の出力だけ見ると誤答だが、理由文の stance は `correct`、consistency は `no` になる。

## 現在の対象件数

- Human Review 対象: 18 件
- まだ未入力: 18 件

この18件が終わったら、Codexに「レビュー終わった」と伝える。
その後に、こちらで集計・一致率確認・採点基準の固定・本番推論の事前登録へ進める。
