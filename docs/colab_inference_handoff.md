# SETUP-0021: 承認済みsourceとColab環境の引継ぎ

2026-10-29 JST。到達点は **source-only準備bundleの完成**。科学設定・データ・EXP・実行permitは未採用で、推論は無効。モデル/tokenizer/nativeモデルコードのロード、forward/generate、クラウド操作、インストール、研究データの採点・統計は行っていない。正本ログへの完了追記は統括が担当する。

## 固定成果物

作業フォルダは `configs/colab/accepted_handoff/`。旧 `configs/colab/source_bundle.zip` は47テスト版のまま保存し、推論・resumeに使用しない。

| 対象 | SHA256 / 内容 |
|---|---|
| 承認済みsnapshot manifest | `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20` |
| 新archive `lfm_accepted_f95f66be_source_only.zip` | `c7929e36dd2ae21501d3abc51f3ee674ed7c467d9716dbd0ad1b9f42371f11c5`、517115 bytes |
| archive内 `_handoff/bundle_manifest.json` | `c750a9ae21405bd23d43685bac617096f6c0a767d4dcd8b94151f6673e321b3e` |
| 7ソースのcanonical map digest | `1777df259af3fdd38cbdfebc2418e5d39f6d6d90b4935c112e09dcbd03a722c4` |
| 環境identity | `a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28` |

archiveは承認済み16ファイル（7 runtimeソース、5テスト、2設定例、2人工fixture）をそのまま収録する。`quantization.py`を含む7ソースは `source_map.json` と一致する。残り70 memberは `_handoff/` 以下のsnapshot/独立レビュー/回収原本/環境証跡とmanifestで、合計86 member。モデル重みは含まない。回収manifestの61原本と環境レビューのinventoryを再hash照合した。

`bundle_receipt.json` がarchive全体と全memberのhashを持ち、内部manifestは自分自身を除くmemberのhashを持つ。`handoff.py verify` はこれら、固定snapshot、レビューの `revision_review_target` / `colab_handoff`、7ソースmap、環境証跡の参照関係を相互照合する。`--root`指定では実行treeの16ファイルと余分なruntime `.py` の有無も照合する。checksumは誤改変検知であり署名・本人認証ではない。

新規helper、permit/checklist、手順書はSETUP-0021で追加したもので、SETUP-0020独立承認の対象には含まれない。承認済み7ソースの変更はない。archiveに含む設定例のthinking/context/2048 token等は歴史的な例示値で、今回採用していない。`scientific_inputs.template.json` は未採用値をnullとしたチェックリストであり、実行configではない。

## 環境証跡の意味

根拠は `configs/colab/compat_tf5150/final_evidence_review.json` とarchive内の同一bytesの回収原本。実経路は **r1 install → r1 preflight失敗 → package from-import診断21件成功 → 同venvでr2 preflight成功 → r2 acquire成功**。fresh runtimeでr2を一括導入して確認したとは扱わない。

- Python `3.13.16 (main, Oct  1 2026, 15:40:24) [GCC 13.3.0]`、専用venv `/content/lfm-venv-tf5150`。
- 解決されたモデル依存は54件。`pip-resolution.json`、`requirements.resolved.lock.txt`、`environment_identity.json`を保存。Torch `2.11.0+cu128`、Transformers `5.15.0`。
- bootstrap pip `26.2.2` は別の1件。`pip-bootstrap.lock.txt` と `pip-bootstrap-install-20261029T060717582291Z.json` を保存。pip wheel SHA256 `fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70`。`pip-freeze.txt` の報告は55件。54依存を全installed一覧とは呼ばない。
- L4、native BF16、package API 21件、Drive保存を当時確認。nativeモデルコード自体のimport、tokenizer/model construction、推論は未実施。
- `LiquidAI/LFM3-1.7B` / tokenizer revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd` の12ファイルを当時取得・hash確認。永続snapshotは `/content/drive/MyDrive/lfm_research/models/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`。現在もそのbytesがあるというlive確認ではない。
- `quantization="none"` を要求。BF16/CUDA/EOS `[124900]` は環境候補の契約で、実モデルの挙動確認済みという意味ではない。

## 段階A: source-only準備（このSETUPで完了）

ローカルのproject rootから再検証できる。`pack`は既存archiveがあると拒否し、無言で置換しない。

```powershell
python -B configs/colab/accepted_handoff/handoff.py verify --root .
python -B configs/colab/accepted_handoff/verify_offline.py
```

`verify_offline.py` は一時展開tree・一時ログだけを用いる。人工EXP-9001はテストの文字列で、採番・正本への登録・実験実行ではない。fixtureの4行は合成ソフトウェア入力で、LFMの観測ではない。

確認結果は `offline_verification.json`、`handoff_suite.txt`、`accepted_suite.txt`。追加9テストと固定70テストが通過した。未登録EXP、レビュー未承認/対象差、source差、permit/config/data/plan hash差、immutable resume差を拒否。保存tokenからの復旧ではgenerator constructorを禁止して4行の復旧を確認した。固定70テストにはfake token IDでdecode失敗・中断・token-only再開・uncaptured attempt拒否等の検証も含まれる。実ML importは禁止するimport hookを設定して実行した。

初回追加テストは1件失敗した。dataset変異が固定fixtureのhash照合で先に拒否され、テストが期待したpermit検査位置と異なったため。実装の保護は働いており、テスト専用datasetを別ファイルへコピーして両検査を独立にした。`initial_*`ファイルに初回失敗を保持する。

## 段階B: 統括の科学入力・EXP追加（未実施）

1. 統括が技術用の独立subset、条件、thinking、生成予算、context limit、parser/最終回答領域、目的・仮説・主要出力を確定してログへ記録する。承認済み設定例は変更せず、新しいrepo相対config/dataを追加する。
2. 実行configは承認済みschemaに従い、`model.quantization="none"`、モデル/tokenizer revision固定、local-only/native code、BF16/CUDA、EOSを明示する。`model.package_versions` は内部manifest `environment.package_versions_with_bootstrap` の**54依存+pipの55件**をそのまま使う。この新gateの契約であり、既存環境helperの54件比較と混同しない。
3. 統括が実EXPを採番し、正本ログの初期planned節に目的/仮説/モデル/データ版/全条件/command/保存先と `harness_config_sha256`、`harness_dataset_sha256` を記録する。config hashはJSONを `ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False` でcanonical化したSHA256、dataset hashはファイルbytesのSHA256。planned節は `####` の前をstripした文字列を同じdigest関数でhashする。
4. `permit.template.json` を別名へコピーし、EXP ID、repo相対config path、config/data/初期plan hash、`source_map.json` の全map、acceptance/archive/environment identity、明示resume方針を埋める。統括がaccepted/allowをtrueにして実行担当へ渡す。template自体はfalseのまま保存する。環境が変わる場合、このidentityへ無理に合わせず新しいSETUP/判断・permitを作る。
5. 正本ログの取得時点bytes、確定config/data/permit、実行用helper/receipt/mapをDriveの別handoff領域へ保存する。archiveは置換しない。追加したconfig/data/logは承認済み16ファイルの外に置く。ソース修正が必要なら新snapshot・レビューへ戻す。

初回の実LFMロードも登録済みEXPの範囲で行う。setup smokeとして先にロードしない。

## 段階C: Colabの起動直前確認と明示launch（未実施）

この節は次の実行担当への手順であり、このSETUPで実行したコマンドではない。`handoff.py` に実行機能はなく、gate成功も `inference_executed=false`、`live_environment_verified=false`、`launch_allowed_by_this_program=false` を返す。

1. 正常にmountしたDrive上にarchive/helper/receipt/map/permitを配置する。receipt/helper自身のhashは `outputs/coordination/handoff_status.json` の成果物inventoryと照合する。新しい空のruntime root（例 `/content/lfm_accepted_f95f66be`）へ `handoff.py verify --extract /content/lfm_accepted_f95f66be` で展開する。receiptの隣にarchive/mapを保つ。rawな`extractall`や旧bundleを使わない。
2. 段階Bの新config/dataと正本ログを、同じrepo相対位置へ追加する。helperと証跡は `_handoff/evidence/` の下にあるので、環境r2 helperの相対candidate/contractもそのまま揃っている。
3. 専用venvが消失していれば、既存環境担当の固定lock/bootstrap手順で別途再構築し、導入経路・エラー・identityを永続化する。fresh r2導入を過去に検証済みとは扱わない。再解決やunpin upgrade、FP16/量子化への置換は行わない。
4. 登録済み実行の直前に、専用venvからr2 helperの`preflight`を実行する。例（runtime rootとDrive mountを確認してから）：

```bash
/content/lfm-venv-tf5150/bin/python -B /content/lfm_accepted_f95f66be/_handoff/evidence/configs/colab/compat_tf5150/lfm_setup.py preflight --durable-root /content/drive/MyDrive/lfm_research --root /content/lfm_accepted_f95f66be
```

   現在のGPU/native BF16/VRAM/ディスク/21 APIを再確認する。`importlib.metadata`で55件のinstalled versionを全件照合し、Python、pip bootstrap、lock/report/identityも照合する。preflightはdirect package pinsだけなので、それ単独を全54依存の再確認としない。acquisition原本の12ファイルhashをdurable snapshotとruntime HF cache双方で再計算し、local-onlyロードのcacheを同一revisionへ復元する。モデルコードを実行しないbytes検査である。Drive上でwrite/flush/readbackを確認してその記録を残す。ここでエラーなら停止して証跡を保存する。
5. 次のstatic gateを実行し、正本登録・permit・source/config/dataの一致を確認する。例のpermit pathは実際の統括発行ファイルへ置き換える。

```bash
/content/lfm-venv-tf5150/bin/python -B /content/drive/MyDrive/lfm_research/handoff/SETUP-0021/handoff.py gate --root /content/lfm_accepted_f95f66be --permit /content/drive/MyDrive/lfm_research/handoff/REGISTERED.permit.json
```

6. 統括から実行handoffを受けた実行担当が、全live確認とgateを通った同じtree/config/permitでのみ、gateが返すargvを`subprocess.run(..., cwd=root)`へ明示的に渡す。`HF_HOME=/content/lfm_hf_tf5150`、`HF_HUB_CACHE=/content/lfm_hf_tf5150/hub`、`HF_MODULES_CACHE=/content/lfm_hf_tf5150/modules`、`HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`を設定する。生成コードの実行はしない。stdout/stderr、開始/終了/例外/終了code/経過時間を下記sidecarへ逐次保存し、切断後に正本の同じEXPへ回収する。コマンドを自動で実行するcellやtrueの既定flagは、この準備物にはない。

**既存launcher関数を直接呼ばない。** r2 helper CLIは`install/preflight/acquire`のみ公開し、内部`launch()`はCLI到達不能の残存コードである。その関数は `experiments/EXP.../setup_evidence` とeventをmanifest作成前に書くため、初回RunStoreが `Orphan files without manifest` で拒否する。人工fixtureでこの保存順序を再現した。既存helperの修正は所有範囲外なので行っていない。新手順では以下のsidecarを用い、初回実験出力を空に保つ。このSETUPは新しいend-to-end launcherの検証完了を主張しない。

## 永続化と復旧契約

runtime-localだけを唯一のコピーにしない。次の2領域をDrive等の永続領域へ置く。

| 永続領域 | 内容 |
|---|---|
| `lfm_research/experiments/EXP-NNNN/` | **ハーネス専有**。`manifest.json`、`adapter_identity.json`、`generation_attempts.jsonl`、`generation_tokens.jsonl`、`raw_generations.jsonl`、`partial_results.jsonl`、`events.jsonl`、`status.json`、`summary.json`、実行中の`.writer.lock` |
| `lfm_research/launches/EXP-NNNN/<attempt>/` | launcher専有。archive/receipt/source map/helper/config/data/permit/正本ログsnapshot、環境review/identity/lock/report/bootstrap/pip-freeze、fresh preflight、モデル取得と12ファイル再確認、stdout/stderr、launch開始/終了/例外/復旧状態 |

初回はハーネス出力を存在しないか空のディレクトリにする。環境証跡やlaunch eventを先にここへ作らない。sidecarは別領域なのでハーネスのmanifest同一性やorphan検査を壊さない。初回前・再開前に同じEXPが別ディレクトリや他runtimeで動いていないことを担当が確認する。同一出力内のlockは、異なる出力への二重起動までは防がない。

復旧では出力ディレクトリを**丸ごと**保持し、切断状態・全hash・行末破損・重複・adapter identity参照・attempt→token→raw→resultの鎖を確認する。manifest/config/data/code/registration identityが同一の場合だけ同じpathへ`--resume`する。

- 完了resultは再生成しない。rawだけ残っていればrawからparserを再実行する。
- 保存tokenがあれば同じtokenをdecodeし直す。全pending行がtoken/rawを持つ場合はモデルをロードせず復旧できる（実backendではtokenizerのロードとidentity照合は必要）。一部pending行が未生成なら残りのためのモデルロードはあり得るが、保存token行を再生成しない。
- attemptがあるのにtoken captureがない場合、自動retryを拒否する。generate returnからhost保存/fsyncまでの消失窓は未解消で、成功/失敗不明を新しい答えで置換しない。統括の記録済み判断を待つ。
- torn JSONL、重複、hash違い、adapter欠損/変更、immutable identity差を修復済みと装って削除しない。原本を保ち統括へ返す。writer lockは旧process停止を確認するまで自動削除しない。

ローカル人工テストはDrive/FUSEのfsync/replace/lockが切断後も同じ耐久性を持つことを証明しない。実復旧・nativeモデル/tokenizer・EOS/thinking/template/メモリ使用・実数値の量子化状態・主予算は次の登録済みEXPで確認する。成功しても圧力/回復効果や構造全体の因果効果の証拠にはしない。
