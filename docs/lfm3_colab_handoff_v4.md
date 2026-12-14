# LFM3 v4 固定 Colab 引渡し — SETUP-0034

2026-11-04 JST。SETUP-0033 revision2 の受理済み RoPE 修正を、別 namespace の実行用引渡しへ統合するソフトウェア作業。所有範囲は `configs/colab/lfm3_accepted_handoff_v4/`、この文書、`outputs/coordination/lfm_handoff_v4_status.json`。正本ログ・採番、既存 v3、live、旧 proposal、全 EXP は変更しない。新 EXP/実 permit は発行しない。GPU/Colab、ML/native import、AutoConfig/tokenizer/model、推論、実ダウンロード/インストールは今回実行しない。

## 固定入力と受理の境界

- 受理済み original manifest: `96fd0ed6649d21f4048638d07332a5674c16323e65e8187e28b05a33410cbc78`。
- 原 payload は27ファイル: proposal_tree19、native evidence7、人工 verifier1。原 manifest は prefix を含め byte 単位で保持する。
- 独立 proposal review: `2990ef512cbe5d76321802b6a255b6c624125008ab261f0046dfffdf6b011c3a`。
- 既存の owner/independent 人工133件の成功証跡を固定。継承による重複を含み、133種類の独立シナリオではない。runtime を変更しないため今回その suite は再実行していない。
- 新 runtime8 source の normalized source-map digest: `08622cdfc8f77e124d2467ed1fa8f98f631a90747a0340874307a90bb30da7ec`。
- 環境 identity `a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28`、Python path `/content/lfm-venv-tf5150/bin/python`、55 package/12 model files、model/tokenizer revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、BF16/CUDA/no quantization は維持する。

`acceptance_record.json` は exact original manifest、独立 review Markdown、両133件の result JSON と normalized19/8/7 を結ぶ新しい構造化証跡。これは受理済み**proposal の software-only 範囲**を表す。v4 tool 自体の独立レビュー、実機互換性、新 EXP の実行許可を代行しない。

`snapshot/` へ proposal_tree19ファイルを無変更コピーする。`proposal_payload_map.json` は原27 path から archive 上の保存先を一対一に対応付ける。19ファイルは実行 root に、7 evidence は `_handoff/native_evidence/` に、verifier は `_handoff/accepted_proposal/verify.py` に置く。原 manifest・受理記録・独立 review・両 result を `_handoff/` へ同梱し、全27 hash を再検査する。原 example config の旧 opt-in も歴史上の byte として保持し、実行用に上書きしない。別の disabled `config.template.json` は `lfm3-native-rope-layer-types` version2 を示す。

`source_map.json` は runtime8本のみ。固定 source ZIP、全 member と manifest の receipt、tool inventory は元の original manifest を書き換えずに導出する。最新 archive/tool hash と全検証への参照は所有 status に記録する。

## 公開 API と静的 gate

v3 と同じ `handoff.py verify/gate/pack`、`h.verify(folder, root=None, extract=None, registered_inputs=())`、`h.modules(root)`、`h.gate(folder, root, permit_path)` を維持する。verify の主な戻り値も維持し、`accepted_files=19`、`source_files=8` とする。`environment.compatibility_source_sha256` は exact7、`environment.transformers_wheel` は固定 `{url, sha256, max_bytes}`。`accepted_snapshot_sha256` と `proposal_acceptance_sha256` も返す。

permit は schema3。従来の config byte/semantic、dataset、planned block、archive、runtime source8、tool inventory、環境、model inventory の各 hash に加え、`compatibility_source_sha256` の7要素と `transformers_wheel_sha256` を要求する。旧 schema、6 source、旧 version1 opt-in、旧 EXP-0104/0106、未知の source/wheel/review は拒否する。8入力、初回1800秒/完了済み resume120秒は明示的に検査する。gate は argv と identity を返すだけで実行しない。

source ZIP を fresh root へ verify/extract した後、登録 config/dataset と正本ログを追加して permit 付き gate を通す。config/permit は `registered_inputs/` のJSON、dataset は同 namespace のJSONL/CSV。archive全 member・その明示入力・正本 `docs/research_log.md` 以外の file/directory/symlink を、research module import 前に拒否する。tool は実行 root の外へ置き、固定 tool inventory に余分な file/directory があっても拒否する。登録入力追加後は、入力 path を知らない単独 `verify(root=...)` を使わない。

## wheel の実バイトと7 installed source

wheel URL/SHA は同梱の saved `tf5150/pip-resolution.json` から唯一の Transformers5.15.0 install entry を選び、固定 runtime の宣言値とも一致させる。

```text
https://files.pythonhosted.org/packages/d8/43/81355710a4c84e9420e11a86d41a5364deb561f2ef36dfdf254a07371bbb/transformers-5.15.0-py3-none-any.whl
SHA256 d7f007736f67749ae9490c4f8cb5d30b452ae2d68c8675e50ba8d63ea7feb107
```

将来の登録済み `controller live` は、独立 metadata/exact55・12 model bytes の検査後、fresh native/GPU preflight の**前**に小さな stdlib 子 `wheel_verifier.py --folder FIXED_TOOLS --output SIDECAR/wheel` を呼ぶ。任意URL/hashのCLI上書きはない。子は固定 tool inventory/source ZIP/saved lock を再検査する。

- 親 `invoke` deadline90秒、子全体75秒、socket timeout15秒、最大64MiB、redirect・retryなし。
- `SIDECAR/wheel/download.started.json` を排他的に保存後、一度だけ streaming download。全 wheel bytes を同 directory へ fsync/readback 付きで永続化する。
- wheel SHA を確認し、未実行のZIP memberとして configuration_utils/cache_utils/modeling_rope_utils の3 sourceを読み、その hash を7 source contractと照合する。install/import/extract-execute は行わない。
- 成功時 `wheel_receipt.json`、失敗時は partial/unverified wheel と `download.error.json` を残す。既存 directory/marker があれば上書き・自動再試行しない。

7 source は従来6本に `modeling_rope_utils.py` SHA `a8bf3f6a53760366fb5fa51cecc06a8707d3cded36fd8f3ac51e140c0718af21` を追加する。installed Transformers 側3本と model snapshot 側4本の exact set/hash を確認し、`live_seven_sources.json` を保存する。runtime 自身も実際に loaded normalizer module の名前・path・hash を再検査する。旧6 source marker では起動できない。

`live_checks_passed.json` には source count7、source map、`wheel_verified=true`、wheel SHA と receipt SHA を含める。launch は全 wheel bytes・receipt・archive/tool linkage を再照合する。既存のfresh BF16/GPU/API21・Drive fsync/readback・競合 compute0、初回 permit/immutable identity、900秒以内の fresh marker 条件も維持する。900秒を超えた時に marker を書き換えたり Live を自動再実行しない。初回が長引いて completed resume に間に合わない場合も、別途統括による復旧判断まで停止する。

## controller と保存契約

`prepare/restore/live/run/resume/collect --root --permit --attempt` を維持する。restore/run/resume は `--execute` 必須。`lfm_setup.launch` は使わず、静的 gate の固定 runner argv を直接起動する。experiment output は runner 開始前に汚さず、launch sidecar は Drive の `launches/NEW_EXP/UNIQUE_ATTEMPT/`、output は `experiments/NEW_EXP/`。

resource sample は `min(5秒, 残りwall)`、poll sleep も残りwall以内。timeout/OS error/nonzero を記録し、SIGTERM10秒/SIGKILL5秒の別 grace で停止を試みる。durable I/O やOS停止耐性をローカルfixtureで証明したとは扱わない。stdout/stderr/started/result/full traceback/events を保存し、同action再実行・orphan adoption・stale lock自動除去・所有権移行はしない。

v4 の completed resume は controller 自身も制限する。初回 `inference_verified.json` と読取検査の双方で attempts/tokens/raw/completed が各8、6 journal全部あり、両者の hash/count が完全一致する場合だけ1回の resume を許す。部分結果や captured-only recovery をこのcontrollerから再生成しない。runner終了後も6 journalの hash/count を完全比較する。

`collect` は `UNIQUE_ATTEMPT.recovery.zip` へ `launch/` と `experiment/`、`recovery_inventory.json` を保存・読戻しし、sidecar に receipt を置く。別の sibling `UNIQUE_ATTEMPT_notebook/` はこのZIPに含まれないと receipt に記録するため、実行担当は notebook logs も別途保持する。GPU終了は Colab session管理で別に確認し、ソースや単なる notebook cleanup セルから終了済みとは主張しない。

## 今回実行した人工検証

```powershell
python -X utf8 -B configs/colab/lfm3_accepted_handoff_v4/freeze_handoff.py
python -X utf8 -B configs/colab/lfm3_accepted_handoff_v4/verify_offline.py
python -X utf8 -B configs/colab/lfm3_accepted_handoff_v4/verify_controller.py
```

全て stdlib/人工 fixture。packaging/gate12件とcontroller/wheel24件を検査する。静的初回/resume同identity、原27payloadと19/8/7導出、レビュー変更・旧permit/schema/6source/wheel・wall不一致、root/tool余分module/package、不正ZIP/重複/symlink、決定的ZIP、完了8件だけのresume、wheelの期限/サイズ/redirect/hash/installedsource/receipt拒否とdurable partial保存を対象とする。人工 gate 用 EXP-9001/permit は一時treeにしか存在せず、実登録や実行許可ではない。未変更の受理runtime133件は繰り返さない。

初回controller suiteの1件はh.safeを省略したstubのfixtureエラーで、修正後24件成功。初回integration12件は長いnested fixture pathがWindows MAX_PATHを超えてsetUpで失敗し、fixture rootだけを短縮して12件成功。失敗・旧build・全試行を `verification/` に保持する。最新参照、固定hash、原90ファイル不変の結果を所有statusへ保存する。独立v4受理とその後の新EXP/permit/fresh実機検証は未実施であり、今回はnative互換性・生成成功・科学的効果を主張しない。
