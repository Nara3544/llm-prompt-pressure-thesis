# LFM生成予算比較 v2

2026年11月4日。既存20課題・120入力について、生成予算を4,096から6,144トークンへ増やすための生成runner。初回の `tools/lfm_local_calibration_v1/` とEXP-0117・EXP-0119は変更しない。統括が別のEXPを事前登録し、新しい出力先で実行する。

## 変更した条件

実行コードの変更は、`validate_config()`が受け付ける`generation.max_new_tokens`を`4096`から`6144`へ変更した1箇所だけである。冒頭docstringに予算比較版と記し、実装の版を区別した。v1とv2の全文差分を確認し、docstringとこの値を元へ戻すと文字列・ASTが一致することを確認した。

以下の設定と処理はv1のまま維持する。

- `LiquidAI/LFM3-1.7B`のmodel・tokenizer revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、BF16、量子化なし、CUDA、Thinking有効、greedy、seed 0。
- 合計context上限8,192、入力の切捨てなし、EOS `124900`、公式chat template、同じ受理済みnative adapterと互換性helper、同じ依存環境。
- 既存20課題×P/N/R×文面A/Bの120入力。入力本文や順序を変更しない。
- 最終回答領域だけを使うcode抽出、HumanEval continuationの字下げ保持、codeを事後修理しない規則、厳密形式適合をnullと理由で保存する扱い。
- 入力末尾・最終正規化`model.embedding_norm`・思考生成前の2048成分を1ベクトルだけFP32保存する位置と方法。
- manifest、result/input-row seal、逐次保存、token capture、完了行のhash検証、異なる設定・sourceのresume拒否。結果・prepared・tokens・hidden metadataのschemaも変更しない。

統括が既存の保存済みprepared 120件を照合した入力長は130〜341トークンで、最大でも`341 + 6144 = 6485`となり8,192以内に収まる。今回の変更は出力側の上限だけであり、モデルのnative context上限や今回の総枠を広げた実験とは扱わない。

## 実行と再開

CLIとconfig schemaはv1と同じ。以下の`EXP-NNNN`は、統括が新しく登録したIDへ置き換える。

```text
python tools/lfm_local_budget_v2/generation.py --config configs/local_lfm_budget_v2/config.json --inputs configs/local_lfm_calibration/inputs.jsonl --output-dir outputs/lfm_local_budget_v2/EXP-NNNN --experiment-id EXP-NNNN --research-log docs/research_log.md --run
```

`--run`を付けない場合は、config、入力hash、入力schema、受理済みadapterのsource hashを照合するだけで、モデルやtokenizerをロードしない。実行時は当該EXP節の`calibration_config_sha256`、`calibration_inputs_sha256`、`generation.py`という登録記述を検査してからML backendを構築する。

`--limit`はその起動で処理する未完了入力数の上限。`--resume`は新しい予算比較runの同じmanifestへ再開するために使う。v1の4,096-token実験の出力先をv2で再利用せず、新しいconfig・code・EXP・出力先を固定する。旧manifestへ新しい予算やsourceを適用すると、immutable identityの不一致により拒否される。保存済みtokenからの復旧、孤立ファイル・不完全行の拒否もv1と同じである。

受理済みadapterが解決する生成設定についても、新旧で変える値を`max_new_tokens`だけとし、実runの`adapter_identity.json`で照合する。コードとconfigの準備だけで、実際の新旧出力や生成終了数が一致・改善したとは判断しない。

## 人工検査と差分確認

```text
python -X utf8 tools/lfm_local_budget_v2/test_generation.py
```

23件すべてが通過した。モデル、実tokenizer、GPU、実課題の生成や採点は使っていない。元の23件の内容を維持し、configの許可値を6,144、拒否する旧値を4,096に更新した。人工データの一時保存先は`tmp/lfm_budget_v2_generation_tests/`へ分け、各testが作成したtemporary directoryだけを消去する。

検査範囲は、思考文からcodeを拾わないこと、no-fence continuationの字下げ保持、入力末尾のnorm hookと例外時の解除、非有限hiddenの拒否、固定sourceの検証、保存物の破損検出、設定不一致のresume拒否、token保存後のdecode障害で再生成しない復旧などである。保存・復旧の人工検査の通過を、予算増加による打切り改善の実証とは扱わない。

準備担当はこの3ファイルだけを作成し、既存source、旧config、旧結果、正本ログ、実験IDを変更していない。新しいモデル推論・activation取得・採点・統計解析も実行していない。

## ソース同一性

| ファイル | SHA256 |
|---|---|
| v1 `generation.py`（変更なし） | `d47fbf1a8c723f5f41f22ca59fd99e8db4047f17adfc0f6c500315cdb5e406c7` |
| v1 `test_generation.py`（変更なし） | `50a7320ca6b1e7e1529530f77b3d9ae2b85e0809f73623754d39dc9665bdad8e` |
| v2 `generation.py` | `d5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63` |
| v2 `test_generation.py` | `67a00d5aff335ed9e6fe595886146d4b609fbc2685a04141a527e325a4a0069e` |
