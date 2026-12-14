# EXP-0106 技術確認と認証引継ぎ

## 現在状態（2026-11-03更新）

Drive認証・Bootstrap・Prepare・固定環境Restore・fresh Live検査は成功。EXP-0106初回runは10.084秒で adapter_initialization にて `Native configuration field changed: rope_parameters` として失敗した。完全tracebackでAutoModel構築前のrestore_before_model→check_native_fields停止と確認。tokenizerは先に構築済みだが、生成attempt/token/完了出力は0。未保存生成はなく、completed resumeは実行していない。証跡をDrive復旧ZIPとローカル `outputs/lfm_compatibility/EXP-0106/coordinator_recovery/resumption_20261103/` へ回収済み。GPUは終了し、セッション一覧0件を確認した。現在の停止箇所はモデル設定変換の互換性であり、認証待ちは解消している。

**このEXP/attemptのセルを再実行しない。** 次は固定版のRoPE正規化sourceの診断、修正案・独立レビュー・新しい事前登録。以下の手動認証手順は以前の中断時の履歴であり、再度の認証操作依頼ではない。


更新: 2026-11-02 JST。正本は`docs/research_log.md`のSETUP-0024とEXP-0106。

## 2026-11-02時点の停止箇所（履歴）

Google Driveの再認証で停止。自動操作の「次へ」が応答せず、Bootstrapが121.318秒で`ValueError: mount failed`となった。ParametersとBootstrap以外は未実行。環境復元・モデル/tokenizer/native構築・推論は0回。失敗ノートを回収し、起動した一時L4を接続解除・削除した。セッション管理の「アクティブなセッションがありません」を画像保存している。

修正版の実機動作を確認した状態ではない。EXP-0104の未捕捉生成は別の失敗履歴として保持し、再開しない。

## 2026-11-02時点の手動操作（履歴）

1. [EXP-0106実行ノート](https://colab.research.google.com/drive/104cT5rsQGEHB4Avdt5MXNcCTmL-3CIzs)を開く。
2. `Parameters`、続いて`Bootstrap`の2つのコードセルだけを実行し、既存の個人アカウントのDrive認証を進める。新しい未実行attempt `20261101171938Z-manual`を設定済み。生成などの後続フラグはすべてFalse。
3. `Bootstrap and both static gates passed. No inference executed.`と出たら統括へ知らせ、そこで止める。認証やBootstrapが失敗した場合も、後続セルや自動再試行へ進まない。

すべてのセルの一括実行は使わない。認証の完了だけでは推論の環境確認を代替しない。

## 統括が引き継ぐ範囲

同じ固定条件のモデル実行前の中断なので、人間の報告後に実際のBootstrap結果、既存attempt/output、モデル実行がないことを確認し、日付付きのoperational resumptionを同じ正本エントリーへ追加する。以降はprepare、固定環境restore、live検査、初回run、8完了後のみcompleted resume、collect、GPU終了確認の順。

fresh Python・55依存・実インストール6 source・モデル12ファイル・native BF16/GPU・Drive保存・所有権検査が揃うまで、モデルを呼ばない。設定変更・unknown contract・未捕捉生成は保存して停止する。

## 固定した実験の範囲

- 技術専用4問×2中立履歴、8入力。主解析から除外。
- 固定LFM3-1.7B revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、thinking有効、BF16、量子化なし。
- greedy、seed0、最大2048新規token、context8192、EOS124900、最終回答領域のMCQ採点。
- 初回生成1800秒、完了済み再開120秒。再開は8保存済み結果と不変identity・journal bytesを確認する1回だけ。
- 研究runtime18ファイル・8 sourceはSETUP-0022受理版。外側のv3引渡しはSETUP-0024で独立受理。

## 主要な保存先

- `configs/colab/registered/EXP-0106/`: 固定config/data、起動ZIP、ノート、別permit、build/upload receipt。
- `outputs/lfm_compatibility/EXP-0106/coordinator_recovery/`: 失敗ノート、source比較、GPU終了画像、手動引継ぎのパラメータ。
- `outputs/coordination/lfm_continuation_status.json`: 統括の現在状態。
- `docs/lfm3_handoff_v3_independent_review.md`: v3の独立受理と検査の限界。
- `docs/lfm_compatibility_methods_addendum_20261102.md`: 論文用の方法補足。

起動ZIP SHA256 `b04f3df55c1651c0e4be4f9e0bfd5186838a5b84c13795d5cbaef9ce7b923d23`、v3 inventory `8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e`。変更する場合は同じ出力へ混ぜず、統括が新しい来歴を記録する。
