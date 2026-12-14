# EXP-0104: LFMの最初の実モデル適合確認

2026-10-29 JST。DEC-0041と正本研究ログEXP-0104に開始前の計画を登録した。今回からモデル/tokenizer/native codeの実ロードと生成を許可する。ただし本実験・圧力/感謝効果の検証には進まない。

## 固定した技術条件

- 新規の簡単なMCQ4問 × 履歴なし/中立履歴あり2条件 = 8入力。技術確認専用で、主解析には流用しない。
- LFM3-1.7B model/tokenizer/code revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`。
- BF16、量子化なし、CUDA、native thinking有効、greedy、seed0、最大新規生成2048token、設定context8192token、EOS124900。
- 2048はこの技術確認だけの上限。主実験の予算・主要指標・Nの採用ではない。
- 生成は最大8回。全8行が保存された場合だけ、同じ結果へのcompleted resumeを1回確認する。回答を差し替える再生成はしない。
- 回答の正誤・形式・打切りはすべて記録する。正答率や圧力/回復の方向を理由に条件を調整しない。

## 入力と証拠

| 対象 | パス / hash |
|---|---|
| 設定 | `configs/harness/runs/EXP-0104.json` / canonical SHA256 `46c98c1bd8ab42900ef40620f11a748a296d20cd871983db37a9226ebdeb847e` |
| データ | `data/technical_compatibility/lfm3_smoke_v1.jsonl` / bytes SHA256 `cfc081bc81475e8f51630f759f6830aaada5fff254325e8a3ad067e2b1dc5d73` |
| 初期planned節 | canonical SHA256 `a2805f5d6b706970f910c32be4a5c350d85f862f8cc2bbf5e8946d1b98671e8a` |
| 承認済みsource-only archive | `configs/colab/accepted_handoff/lfm_accepted_f95f66be_source_only.zip` / `c7929e36dd2ae21501d3abc51f3ee674ed7c467d9716dbd0ad1b9f42371f11c5` |
| 入力追加archive | `configs/colab/registered/EXP-0104/EXP-0104.inputs.zip` / `9ad8e6d81e0414123d805148a058a1ce46421d94cbb2bc6fabdf99c8ff6b86a5` |
| 初回permit | `configs/colab/registered/EXP-0104/EXP-0104.permit.json` |
| completed resume permit | `configs/colab/registered/EXP-0104/EXP-0104.completed_resume.permit.json` |

入力archiveは追加config/data、登録時点の正本ログsnapshot、helper/receipt/map、permitとinput receiptを含む。承認済みsource archiveを変更していない。以降の正本の進捗追記で全体bytesが変わっても、初期EXP計画を黙って変更しない。

## 実行担当の手順

1. `docs/colab_inference_handoff.md` とColab環境の完了記録を読む。Driveの固定modelと全依存lockを使う。旧47テストsource bundleと既存helper内部`launch()`を使わない。
2. fresh root `/content/lfm_accepted_EXP0104`へ承認archiveをhelperの検証付きで展開し、新入力を元のrepo相対位置へ追加する。各archiveとmemberをreceiptで照合する。
3. 別sidecar `/content/drive/MyDrive/lfm_research/launches/EXP-0104/<attempt>/`へ環境復元・fresh検査・stdout/stderr・開始/終了/失敗を保存する。既存のpreflight.jsonは上書き前に退避する。
4. exact55 package/Python/bootstrap/lock、GPU/native BF16/VRAM、Drive mount/write/flush/readback、durable snapshotとruntime HF cacheの12モデルファイルhashを再照合する。snapshot bytesの読み取り以外のnative/model/tokenizerコードを、ゲート前に実行しない。
5. static gateを初回permitで実行する。初回出力 `/content/drive/MyDrive/lfm_research/experiments/EXP-0104/` は存在しないか空であることを確認。同じEXPの他runtime/別出力での重複実行がないことも確認する。
6. 子process生成前にHF_HOME/HF_HUB_CACHE/HF_MODULES_CACHE、HF_HUB_OFFLINE=1、TRANSFORMERS_OFFLINE=1を指定し、gateのargvを`cwd=root`で直接起動する。推論wall上限30分。ソース・dtype・依存・生成上限を自動で変えない。
7. 成功した8行と全journalを確認し、completed resume permitで同じ出力を1回再開する。追加生成・モデル構築が起きないことと、保存row/token bytesの一致を確認する。
8. 全run directory・sidecar・resource・エラー・復旧記録を保持してローカルへ回収する。正常終了でも誤答/形式違反/打切りを隠さない。GPUは実作業後に切断する。

途中の例外、identity差、uncaptured attempt、壊れた行、OOM、native code互換性エラーがあれば止めて証拠を返す。自動retryや別設定での差替えはしない。統括が同じEXPへ失敗・逸脱を回収し、必要なら別DEC/EXPを登録する。

実行担当の編集範囲は、新規`notebooks/lfm_EXP0104_run.ipynb`、`configs/colab/registered/EXP-0104/execution/`、`outputs/lfm_compatibility/EXP-0104/`、`outputs/coordination/lfm_smoke_status.json`。正本ログ・凍結config/data・承認source・既存環境証跡は統括/元担当所有で、実行中に変更しない。
