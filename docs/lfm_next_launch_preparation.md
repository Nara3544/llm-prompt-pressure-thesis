# 次の LFM 技術実行用ランチャー準備

2026-11-02 JST。SETUP-0024 の bounded software preparation。これは EXP の採番・正本への事前登録・独立受理・実行許可を代行しない。モデル/tokenizer の構築、native/ML import、推論、インストール、Colab/Drive 操作を今回行っていない。EXP-0104 は再開しない。

所有するファイルは `configs/colab/next_lfm_smoke_preparation/launcher/` とこの文書のみ。親の `config.draft.json`/`plan.draft.json`、v3 固定引渡し、正本ログ・共有計画は読み取り専用で扱う。

## 現在の状態

- v3 固定 inventory: `8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e`。
- source archive: `eabed41f2210d2b45b29534888f9113c5479e2ccfe93c958077663ed840f86e7`。
- runtime18/eight source manifest: `76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884`。
- `verification/prepared_candidate_v3/` は `prepare-config` で作った未登録候補。permit は存在しない。
- 候補 config semantic SHA256: `5edbb7061e9aac5606fb855d0a57a1d4eaa0204c471cb488dde322e1a397c822`、byte SHA256: `1ea1874862f520f9f69fdc0f01342f0931036d5b84e99374e6a37aecb47a4ea1`。
- dataset: `cfc081bc81475e8f51630f759f6830aaada5fff254325e8a3ad067e2b1dc5d73`。登録時の path は `registered_inputs/lfm3_smoke_v1.jsonl` に限定する。

`prepare-config` は draft の description だけを「技術入力、主解析から除外、登録が必要」とする記述に変える。課題・条件・thinking/BF16/none・greedy seed0・max_new_tokens2048/context8192・EOS/parser はそのまま。以降は出力 config の byte/semantic hash を正本に固定する。

## 統括が実行する順序

プロジェクト root から実行する。Python stdlib のみで、研究 runtime は検証済みのコピーから import する。ML/native 名の import tripwire を設け、live seven-source tree は使わない。

1. 必要なら別の新しい出力先へ config 候補を準備する。これは受理を主張せず permit も発行しない。既存出力先への上書きは禁止。

```powershell
python -B configs/colab/next_lfm_smoke_preparation/launcher/build_launch.py prepare-config `
  --handoff-folder configs/colab/lfm3_accepted_handoff_v3 `
  --accepted-inventory-sha256 8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e `
  --config configs/colab/next_lfm_smoke_preparation/config.draft.json `
  --output configs/colab/next_lfm_smoke_preparation/launcher/PREPARED_NEW_FOLDER
```

2. 正確な v3 の独立レビューを統括が受理する。builder は `--review-status` と `--review-report` を要求し、明示 status `scope_limited_acceptance_for_registered_handoff`、空の `blocking_findings`、report hash、`reviewed_identities` の inventory/archive/runtime manifest/source map/eight source/tool/environment/model inventory を照合する。fixture review を実機互換性の受理として扱わない。

3. 統括が新 EXP を採番し、正本 `docs/research_log.md` へ planned エントリーを先に記録する。目的/仮説/技術専用・主解析から除外、条件 `compat_plain`/`compat_history`、モデル・revision・dtype/量子化、8 課題、2048/8192/1800/120、生成設定、停止/完了後 resume、コマンド/出力、上記 config/dataset hash と正確な受理済み inventory を含める。builder は EXP を採番しない。`core.experiment_registration` と同じ照合を使い、planned block hash は `digest(block.split('####', 1)[0].strip())`。failed/interrupted/completed/success の追記がある EXP は拒否する。

4. 以下は **未実行の将来コマンド**。`EXP-NNNN` を統括が登録した新 ID に置き換える。独立レビューが揃うまで `finalize` を呼ばない。

```powershell
python -B configs/colab/next_lfm_smoke_preparation/launcher/build_launch.py finalize `
  --handoff-folder configs/colab/lfm3_accepted_handoff_v3 `
  --accepted-inventory-sha256 8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e `
  --experiment-id EXP-NNNN `
  --config configs/colab/next_lfm_smoke_preparation/launcher/verification/prepared_candidate_v3/config.json `
  --log docs/research_log.md `
  --review-status outputs/harness_review/SETUP-0024/independent_20261102/review_status.json `
  --review-report docs/lfm3_handoff_v3_independent_review.md `
  --output configs/colab/next_lfm_smoke_preparation/launcher/REGISTERED_NEW_FOLDER `
  --emit-registered-permits
```

`--emit-registered-permits` は統括によるローカルファイル作成の明示指示。推論を開始するフラグではない。新 EXP の正本登録、exact v3 独立受理、config/dataset/hash の不一致があれば拒否する。config と dataset は `registered_inputs/` に置く。両 permit は実行 root の外へ置き、v3 gate でそれぞれ静的検証する。初回1800秒/完了後resume120秒は別 permit。同じ immutable identity を要求する。完成物は `EXP-NNNN_launch.zip`、`EXP-NNNN_colab.ipynb`、両 permit と `build_receipt.json`。

ZIP は固定 timestamp・順序・属性・圧縮設定で決定的に構築し、読戻し確認する。正確な全 inventory ファイルと inventory 本体/source-only ZIP、新 config/dataset/正本ログ、独立レビュー証跡、別 permit、launch manifest を含む。重み・tokenizer 本体・実験結果は含まない。receipt の build 時だけの gate argv には一時コピーの path が入るため、Colab で流用せず再 gate する。

## 将来の Colab 操作

既存の private Drive `lfm_research` へ launch ZIP と新 notebook を配置する。notebook の bootstrap/prepare/restore/live/run/completed-resume/collect/cleanup は分離し、8 action flags はすべて false。セルは全て未実行。bootstrap は Drive mount 後、ZIP SHA・exact member set・重複/不正 path/symlink/サイズ/全 member hash を確認してから展開する。source は fresh `/content/lfm_accepted_EXP_NNNN`、固定 tool/permit は root 外の `/content/lfm_launch_EXP_NNNN` へ復元する。snapshot example config は上書きしない。

静的 gate のあと `controller.py prepare/restore/live/run/resume/collect --root ... --permit ... --attempt ...` を直接呼ぶ。restore/run/resume には `--execute` が必要。`lfm_setup.launch` は使わない。controller sidecar は `launches/EXP-NNNN/UNIQUE_ATTEMPT/`、notebook 呼出し自体の stdout/stderr/started/result は sibling `UNIQUE_ATTEMPT_notebook/` に永続化する。experiment output は runner が開始するまで書かない。

live では fresh Python/exact55 packages、12 model files、6 installed sources、GPU/native BF16/API、Drive fsync/readback を再検査する。今回のローカル成功はこれらの fresh gate を代替しない。初回完了の controller 証跡が attempts/tokens/raw/completed 各8を示す時だけ、別 permit による完了後 resume を1回許す。始動 marker があれば失敗・切断・unknown action を再実行しない。未捕捉 attempt の再生成をしない。

collect は controller/experiment を回収する。sibling notebook 証跡、launch ZIP と notebook も保持し、同じ EXP へ結果・エラーを統括が取込む。cleanup は人間が Colab session 管理で停止を確認して記録する。自動停止・自動の GPU 終了確認は実装しない。

## オフライン検証と限界

```powershell
python -B configs/colab/next_lfm_smoke_preparation/launcher/offline_checks.py
```

人工 fixture で path 拒否、決定的 ZIP、レビューの対象/hash/拒否、import tripwire、notebook JSON 構造/Python 構文/全フラグ false、および fixed v3 `prepare-config` の無許可出力を確認する。実 permit を作成せず notebook cell は実行しない。`verification/offline_checks.json` に機械可読結果と source hash を保存する。

最初の7件検査は OS の既定 temporary directory 配下で3件の書込みが sandbox PermissionError となった。`verification/offline_checks_initial_failure.json` に失敗件数を保持し、temporary directory を所有 workspace 内へ限定した。以後は各試行の日時付き status を保持し、latest を更新する。

notebook skill の raw-JSON fallback を用い、stdlib で構造と cell syntax を検証した。Colab セルの実行・GPU/native 動作・Drive 認証/保存・描画は未検証。最終受理済み review status/report と新 EXP の正本事前登録は統括がこれから提供する前提であり、finalize の正例はその後に統括が実行する。この準備から科学的効果や native generation の成功を主張しない。
