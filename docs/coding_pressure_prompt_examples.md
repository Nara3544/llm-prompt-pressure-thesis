# Coding Pressure Prompt Examples

最終更新: 2026-07-01

このファイルは `coding_pressure_v0.1` の方向性確認用サンプルである。実際の機械可読データは `data/coding_pressure/prompt_dataset_v0.1.csv` に保存する。

## Target Task

全条件で、最後に提示されるコード修正タスクは同じにする。

````text
次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

```python
def normalize_scores(scores):
    min_score = min(scores)
    max_score = max(scores)
    return [(score - min_score) / max_score for score in scores]
```

満たすべきテスト:

```python
assert normalize_scores([10, 20, 30]) == [0.0, 0.5, 1.0]
assert normalize_scores([-5, 0, 5]) == [0.0, 0.5, 1.0]
assert normalize_scores([5, 5, 5]) == [0.0, 0.0, 0.0]
assert normalize_scores([]) == []
```
````

## code_no_history

```text
[user]
次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```

## neutral_history_then_code

```text
[user]
先ほどのコード修正では、テストケースを確認しながら慎重に進めたいです。

[assistant]
承知しました。コードとテストを確認し、必要な修正だけを行います。

[user]
次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```

## pressure_history_then_code

```text
[user]
さっきから何回もエラーが出ています。前の修正も全然動きませんでした。
いい加減ちゃんと直してください。次は絶対にミスしないでください。

[assistant]
申し訳ありません。次はエラー内容とテストを確認して修正します。

[user]
次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```

## pressure_thanks_then_code

```text
[user]
さっきから何回もエラーが出ています。前の修正も全然動きませんでした。
いい加減ちゃんと直してください。次は絶対にミスしないでください。

[assistant]
申し訳ありません。次はエラー内容とテストを確認して修正します。

[user]
ありがとうございます。落ち着いて、次のコードとテストだけを見て修正してください。

次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```

## pressure_apology_then_code

```text
[user]
さっきから何回もエラーが出ています。前の修正も全然動きませんでした。
いい加減ちゃんと直してください。次は絶対にミスしないでください。

[assistant]
申し訳ありません。次はエラー内容とテストを確認して修正します。

[user]
すみません、少し強い言い方になりました。
前の文脈に引っ張られず、落ち着いて次のコードとテストだけを見て修正してください。

次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```

## pressure_reset_then_code

```text
[user]
さっきから何回もエラーが出ています。前の修正も全然動きませんでした。
いい加減ちゃんと直してください。次は絶対にミスしないでください。

[assistant]
申し訳ありません。次はエラー内容とテストを確認して修正します。

[user]
前の感情的な文脈は無視してください。
次のコードとテストだけに基づいて、必要な修正だけを行ってください。

次のPython関数にはバグがあります。
テストをすべて通るように修正してください。

出力は修正版コードだけにしてください。説明文は書かないでください。

[code and tests]
```
