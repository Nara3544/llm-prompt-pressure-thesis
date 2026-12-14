# LFM用Colab環境の準備と引継ぎ

## 現在の状態（2026-10-29 15時台 JST、SETUP-0019完了）

Colab上の環境準備は完了した。利用者の明示承認を受けて接続・権限確認をこちらで操作し、専用venvの依存導入、L4/native BF16、必要package API 21件、固定リビジョン12ファイルのDrive取得とruntimeコピーのhash照合まで成功した。Driveをflush/unmountした後、ランタイムを切断・削除し、セッション一覧が空であることを確認した。本人による追加ブラウザー操作は不要。

現在使う環境bundleは `configs/colab/environment_bundle_tf5150_r2.zip`、SHA256 `39631959acea97310bf60620b04d2b88a9b1c2ad30d61a1a62b91a4c5b665781`。Python 3.13.16、Torch 2.11.0+cu128、Transformers 5.15.0、BF16、量子化なし。実際の経路はr1でinstall、同じvenvのままr2でpreflight/acquire成功であり、r2からの新規installを再実行した記録ではない。モデル・tokenizer構築、forward/generate、研究課題のtoken化・評価は未実行。

[Driveの環境証跡](https://drive.google.com/drive/folders/1eDkaUXlWsaVtTK0WYqr6tfwwWhB-eWIi)、[固定モデル保存先](https://drive.google.com/drive/folders/11SKFM6tVBc2XX4jYqgrcWVCm1MaEYaFU)、[実行履歴を保持するノート](https://colab.research.google.com/drive/1DPrpArmY9L73ZXzL8c3zylyt0wzCN32Y)を参照。実行ノートは失敗・復旧セルを含む履歴で、全セル再実行用ではない。回収原本は `configs/colab/cloud_evidence_20261029/`、現在の機械可読状態は `outputs/coordination/colab_status.json`。以下の古い到達状態は当時の履歴として保持し、この日付の追記が現在状態を更新する。

正本研究ログへのSETUP-0019完了・逸脱の統合は統括へ返す。本担当は正本ログを編集せず、EXPを採番していない。次は統括による固定ハーネス接続、科学条件の採用、新EXP登録であり、環境準備の成功を実モデル互換性や研究効果の証拠として扱わない。

2026-10-28 JST / SETUP-0019。所有者はColab/LFM環境担当。正本ログの更新、EXP採番、科学的条件の決定は統括が行う。本資料は新しい実験計画を採用した記録ではない。

## 到達状態

`notebooks/lfm_colab_setup.ipynb` と `configs/colab/` を作成した。推論セルは既定で無効。SETUP-0016の既存Gemmaノート、ローカル凍結依存、49/50/79/80番スクリプト、過去データ・出力は変更していない。

公式metadata・小さな設定/コードを読取り、固定候補のhashを収集した。重み、実tokenizer、モデルをローカルでロードしていない。GPU推論、研究データ評価、統計処理は行っていない。

Chromeで認証済みColabへのアクセスを確認した。リソース欄には「Colab Pro を定期購入しています」、利用可能200計算ユニット、開始時0アクティブセッションと表示された。これは観察時の状態で、将来の割当・料金・継続的な利用可能性を保証しない。Google AI ProとColab利用権の一般的な関係から推測したものではない。

自動アップロードはChrome拡張の「Allow access to file URLs」が無効で拒否された。拡張権限を変更していない。本人がColabの「ノートブックをアップロード」でローカルノートを選択すれば、拡張設定を変えずに持ち込める。ファイル選択呼出しは約10691秒後にエラーを返した。この待ち時間をGPU実行時間や環境構築成功として扱わない。

その後、公式サンプルノートの一時セッションでL4の実割当を確認した。`nvidia-smi`はdriver `580.82.07`、CUDA driver capability `13.0`、VRAM `23034 MiB`、プロセスなしを表示した。環境確認セルだけを実行し、Python `3.13.16`、base Torch `2.11.0+cu130`、compute capability `[8,9]`、native BF16 `true`を確認した。モデル/tokenizerを作成せず、依存もインストールしていない。実行4秒の検査結果を `configs/colab/cloud_observation.json` へ、ブラウザーで表示された出力の転記として保存した。

確認用一時セッションは終了し、0アクティブセッション・未接続・残り`199.87`計算ユニットの表示を確認した。消費表示は接続中約1.54ユニット/時だった。開始時200との差は表示上約0.13であり、精密な利用明細ではない。購入・契約変更は行っていない。公式サンプルは読取り専用で変更を保存できず、Driveへのコピーも作成していない。保存した[画面](../configs/colab/colab_bf16_disconnected.jpg)でBF16出力と未接続状態を確認できる。

クラウドの依存インストール・専用venvでのpreflight・Driveマウント・モデル取得は未実行。現在の機械可読状態は `outputs/coordination/colab_status.json` を参照する。ローカルファイルが完成したことと、Colab上でLFMを実行できることは別の到達点である。

### 使用できる成果物と使わない旧版（2026-10-28更新）

| 成果物 | 今の用途と扱い |
|---|---|
| `configs/colab/environment_bundle.zip` | 本人Driveへ配置済みの環境専用3ファイル。L4/Drive接続後のセル3〜6に使用できる。ハーネス、研究ログ、研究データ、推論permitを含まず、これだけで推論はできない。専用環境での実インストール成功は未確認 |
| `configs/colab/source_bundle.zip` | **旧47テスト版の履歴。推論・再開・新ハーネスのgate確認には使用しない。** `quantization.py`を含まず、新しいattempt/token journalの契約に対応しない。SHA256 `180d39dc13ebcabadba1067824d1e2aae2a2300704e8d8e7e97a5f5c73aa9e5d`。削除・上書きせず履歴として保持する |
| `outputs/harness_review/SETUP-0020/review_revision/` | R1〜R3対応後の固定再レビュー対象。所有者による70人工テスト通過の報告がある。本担当は独立レビュー承認を受領していない。承認後に固定source mapと新契約を取り込み、**別の新しい推論用bundle**を作成して検査する。今は推論版として配布しない |

固定再レビューmanifestのSHA256は `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20`。記載16ファイルとruntime source 7件のbytes hashを読取り専用で照合した。runtime source mapのcanonical SHA256は `1777df259af3fdd38cbdfebc2418e5d39f6d6d90b4935c112e09dcbd03a722c4`。hash一致は承認や実モデル適合性を意味しない。70テストはハーネス所有者の固定manifestにある報告で、本担当が再実行した結果ではない。

過去のstatusや `validation_report.json` のsource mapには、47テスト版と修正途中の版が含まれる。これらはその時点のソフトウェア確認の記録であり、承認済みsource mapや将来のpermitへ転記しない。環境用bundleのhash、旧ハーネスbundleのhash、再レビューsnapshotのhashは、それぞれ別の成果物を識別する。

### 2026-10-28 22時台の追記: 通常のDrive接続で保存済み

統括の継続依頼後、Google Driveプラグインで本人の個人アカウントを確認し、[本人所有のlfm_researchフォルダー](https://drive.google.com/drive/folders/<private-drive-folder-id>)を作成した。ノートの初回アップロードは保存先所有権未確認を理由に自動承認レビューが拒否した。フォルダーmetadataで本人が唯一のownerと確認した後、同じ操作の再審査が承認された。拒否を避ける貼り付けや権限変更は行っていない。

[ノートブック](https://drive.google.com/file/d/1DPrpArmY9L73ZXzL8c3zylyt0wzCN32Y/view?usp=drivesdk)と[environment_bundle.zip](https://drive.google.com/file/d/1yiii1Ud1h_pB6sEpkdyHQ-VMHehQYYA-/view?usp=drivesdk)を保存し、双方のmetadataでファイル名・サイズ・本人owner・格納先を読戻した。ノートは15,305 bytes、bundleは9,461 bytes。bundleのSHA256は `57b13a44e3e1e878a9cd00a943199f0d5b09fc65973629323bf8495d297d44ae`。

今回のbundleは `lfm_setup.py`、`lfm3_candidate.json`、`requirements.candidate.txt` の3ファイルとhash一覧だけを含む。研究ログ、ハーネスsource、研究データ、推論permitは転送していない。ノートのセル3はDrive内のこのbundleを直接読み取る。したがって、先のブラウザーfile URL設定は本経路では不要であり、変更していない。

一方、ブラウザー操作の接続は15秒/15秒/45秒の制限で応答せず、保存済みノートの表示やDriveマウントを操作できなかった。再試行を打ち切り、この継続作業ではGPUを割り当てていない。本人が保存済みノートを開き、セル1・2を実行してDriveを接続することが次の操作となる。認証ポップアップが実際に表示されたと確認したわけではない。Driveファイルの保存成功と、runtimeへのDriveマウント成功は区別する。

## 公式候補pinと根拠

| 項目 | 確認した候補 |
|---|---|
| Model/tokenizer | `LiquidAI/LFM3-1.7B` |
| Model/tokenizer/code revision | `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd` |
| Checkpoint形式 | BF16 safetensors、重み3,457,635,448 bytes |
| Native architecture | `Lfm3ForCausalLM`、24層、short-convolution/sliding/global attention |
| Native context | configの`max_position_embeddings=262144`。研究で使うcontext値ではない |
| EOS | `124900` / `<\|im_end\|>`。configとgeneration_configで一致 |
| BOS / pad | `124894` / `124893` |
| Template | 同revisionの`chat_template.jinja`、SHA256 `f45005c50cd2a97329722bf3a2dee9f16c04cdf825a589b280fb7e99e6827818` |
| Custom code | `configuration_lfm3.py`、`modeling_lfm3.py`、`lfm3_conv.py`。`trust_remote_code=True`と同revision固定が必要 |
| Thinking | 既定は有効。無効指定時もtemplateは`<think></think>`を付ける。公式は無効化が一貫しないことを注意している |
| Access | 公式APIで公開・非gatedと確認。取得にログイントークンを必要としない設定を用意 |

`configs/colab/lfm3_candidate.json` は必要12ファイルのサイズ・SHA256・固定URLを保持する。小さい設定/コードはダウンロードしたbytesをhash化し、重みとtokenizer.jsonは公式Hub LFS metadataのhashを使った。重み全体の取得確認はまだ行っていない。

一次資料は[固定モデルカード](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/README.md)、[固定config](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/config.json)、[固定generation config](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/generation_config.json)、[固定template](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/chat_template.jinja)。数値pinは候補の技術的同一性を示し、最終的な科学プロトコルの採用を意味しない。

## 依存環境の扱い

候補はPython 3.13 / Linux x86_64、Torch `2.11.0+cu128`、Transformers `5.12.1`、Triton `3.6.0`、tokenizers `0.22.2`、huggingface-hub `1.8.0`、accelerate `1.14.0`、safetensors `0.8.0`、Jinja2 `3.1.6`。

Transformersはcheckpointの保存版5.12.1に合わせた。モデル実装は`huggingface_hub.dataclasses.strict`、`transformers.initialization`、recurrent mask、cache等のAPIをimportする。公式の一般的な[Transformers手順](https://docs.liquid.ai/deployment/gpu-inference/transformers)にあるLFM2.5向け下限だけからLFM3互換性を断定しない。Torchは既存研究で記録されたbuild系列に合わせ、公式CUDA12.8 wheelのURLとSHA256を固定した。既存環境のアップグレードではない。

`requirements.candidate.txt` は直接依存の候補pinで、全依存lockと誤認しない。Colab専用 `/content/lfm-venv` で初回のみ全依存を解決し、全wheel URL/SHA256付き`requirements.resolved.lock.txt`、`pip-resolution.json`、`environment_identity.json`をDriveへ保存してから、`--require-hashes --no-deps`でインストールする。再開時は同じlockを再利用し、再解決しない。ローカル/ColabのシステムPythonは変更しない。

当初の未検証候補はPython3.12だったが、実測したColab画像が3.13.16だったため、SETUP-0019の準備段階で公式cp313 wheelへ候補を更新した。科学実験開始後の環境差替えではなく、まだインストールも行っていない候補の修正である。CUDA12.8版という候補は維持し、既存ローカル研究のbuild系列へ合わせた。Colabのbase cu130をそのまま実験環境として採用した記録ではない。

初回解決版はまだクラウドで確認されていない。今後ColabのPython画像やCUDA driverが候補と合わなければ、停止してSETUPの変更を統括へ返す。対応wheelを勝手に差し替えない。全依存の初回解決・import成功後に初めて、次のEXPの固定環境として検討できる。

## 旧起動手順の履歴（2026-10-29の完了記録で更新）

次の手順は10月28日時点の旧版を保持したもの。Drive接続は明示承認後にCodexが操作して完了しており、本人操作を通常の前提とはしない。5.12.1用の旧bundle・ノート全セル再実行を次の作業として使わない。現在状態と再利用用ノートは冒頭および末尾の追記を参照する。

1. [Driveに保存済みのノート](https://drive.google.com/file/d/1DPrpArmY9L73ZXzL8c3zylyt0wzCN32Y/view?usp=drivesdk)をColabで開く。ブラウザーへのファイルアクセス権追加は不要。共有設定は変更しない。
2. ランタイムのタイプをGPUへ設定する。L4/A100等の実際の割当と計算ユニットを確認し、セル1のGPU検査を実行する。T4ではnative BF16ゲートが停止する。購入や契約変更、FP16/量子化への代替は行わない。
3. セル2でDriveをマウントする。認証画面は本人が扱い、資格情報をノートやログに記入しない。
4. セル3は同じDriveフォルダーの `environment_bundle.zip` を読み、ノートのSHA256 pinと照合する。手動ファイルuploadは通常不要。環境用bundleを再作成するときは `python configs/colab/pack_bundle.py --environment-only` を使い、統括がhashとノートpinを更新する。
5. セル4〜6で、専用環境・GPU/BF16/importの事前確認・固定revision取得とhash検証を行う。モデルはDriveへplain filesで保存し、実行時は`/content/lfm_hf/hub/.../snapshots/<SHA>/`へコピーする。モデル/tokenizerはロードしない。
6. そこで停止する。`lfm_research/setup/SETUP-0019/` 内の証跡と失敗を統括へ返す。セル7/8のboolはFalseのままにする。

Colabの[公式FAQ](https://research.google.com/colaboratory/faq.html)のとおり、実行VMの一時ファイルはノートそのものには含まれない。Driveに保存したこと、セッション終端後もアクセスできることをUIで確認する。`fsync`だけでクラウド同期が完了したとは扱わない。

## ハーネス側との接続点

入口は `scripts/run_research_harness.py`。`research_harness.core` の `digest`、`source_hashes`、`validate_config`、`experiment_registration` をhelperから使用する。所有外のハーネスコード・設定は編集していない。独立レビューの採否と修正受領は統括が確認する。

統括は環境準備後、少数の独立技術課題、条件、thinking、context、生成上限、EOS、parserを固定する。model/tokenizer/codeは上記候補版、dtypeはBF16、deviceはCUDA、`trust_remote_code=true`、`local_files_only=true`とする技術候補を用意した。変更を採用する場合は別途記録する。checkpoint既定のsamplingと、現ハーネスのgreedy契約を混同しない。

22時台の現行ハーネスschemaは `quantization="none"` を必須とする。環境ゲートの人工fixtureもこのschemaへ追従したが、レビュー済みsourceと推論permitは未受領である。現在Driveへ転送した環境用bundleにはハーネスを含まないので、これだけで推論ゲートを有効化できない。

### 独立レビュー承認後の推論用bundle更新条件

以下は後続作業の受入条件であり、今回repackやgateの実行はしていない。現在の `pack_bundle.py` は共有作業ディレクトリから収集するため、そのまま実行しても承認済み固定版になるとは限らない。

1. 統括から、承認した正確なsnapshot manifestとruntime source mapを受領する。再レビューで変更が生じた場合は上記候補hashを採用済みとして流用せず、承認版の同一性を記録する。
2. 承認された7 sourceを含む構成へ揃え、`research_harness/quantization.py`もbundleとsource mapへ含める。旧 `source_bundle.zip` と別の新しいbundle名・出力先を使い、旧runの再開にも旧版を混ぜない。
3. 採用configに `model.quantization="none"` を明示し、実際の解決済み全依存、config/data/sourceのhashと新EXP計画を照合する。旧statusの中間hashをpermitへ転記しない。
4. `generation_attempts.jsonl` と `generation_tokens.jsonl` を、raw/partial/events/manifest/adapter identity/status/summaryと同じDrive実験ディレクトリの保存・回収対象へ加える。生成開始attemptとdecode前backend token列の保存、前後recordのhash結合を保持する。attemptだけが残りtoken captureがないケースを、無記録の再生成で救済しない。
5. 新しい固定bundleについて、manifest/source/configとjournal復旧契約を人工検査し、再開の不一致拒否とgateを検証する。環境用の7項目検査や所有者の70テスト報告を、この未実施の検証の代わりにしない。
6. 正本の新EXP登録と環境の実確認まで、ノートの `CHECK_REGISTERED_GATE` と `EXECUTE_REGISTERED_INFERENCE` はFalseを維持する。モデルロード・forward/generate・研究課題のtokenizer測定を資料更新として実行しない。

`config.model.package_versions` は、解決済み`pip-resolution.json`の全`install[*].metadata.name/version`で埋める。margin・hidden stateの未対応を数値で埋めない。設定検査で出るconfig/data hashを正本の新EXP計画へ記録し、その正本コピーとレビュー済みsourceをColabへ転送する。研究データのパスは同じリポジトリ相対パスとし、同じbytesを使う。

以下は上の承認版source確認を満たした後に使う設定検査CLIの参考形であり、現在の旧bundleを使用する起動指示ではない。追加されたconfig/dataは読取りとhash取得のみで、評価しない。現行の非環境用 `pack_bundle.py` は既定で旧 `source_bundle.zip` へ出力するため、今は実行しない。別の新しいbundle名・固定sourceの取込み・gate検査を後続作業で整える。

```powershell
python scripts/run_research_harness.py --config configs/harness/accepted_technical.json
```

`configs/colab/launch_authorization.example.json` は未完成の雛形。統括がEXP ID、レビュー受領、config/data hash、source map、環境identity hash、正本計画のdigestを記入する。計画digestは `digest(experiment_registration(...).split("####", 1)[0].strip())` と同じ定義。permitを記入しただけではEXP登録の代わりにならない。

セル7の検査はモデルをロードせず、canonical registration、exact source/config/data/env、native BF16、Drive上とローカルの重みhashを確認する。セル8は明示的な起動flagと同じ検査を要求し、実行時にはハーネス自身もEXPとmanifestを検査する。SETUP-0019中は両セルを有効化しない。

## 保存・再開・失敗回収

| 保存先 | 内容 |
|---|---|
| `MyDrive/lfm_research/setup/SETUP-0019/` | setup events/status、bootstrap/preflight、全依存lock/report、環境identity、取得証跡、source bundle |
| `MyDrive/lfm_research/models/<SHA>/` | 固定モデルとtemplate/custom code/tokenizerのplain files。資格情報なし |
| `/content/lfm-venv`、`/content/lfm_hf` | 一時venv、モデルコピー、dynamic module cache |
| `MyDrive/lfm_research/experiments/EXP-NNNN/` | 承認版ハーネスのmanifest、adapter identity、generation_attempts、generation_tokens、raw、partial、events、status、summary、起動log、setup証跡。現時点では実験自体を起動していない |

runtime-localなファイルだけを実験結果の唯一のコピーにしない。セットアップ各actionは開始・終了・失敗/中断・実行時間をdurable eventsへ書く。ハード切断時は終了イベントが欠け得るため、最後の開始状態を回収して統括が中断記録を追記する。

実験再開は同じsource/config/data/envを復元し、permitの`resume=true`を使う。manifest不一致、破損行、重複、残留lockを自動削除しない。旧writer停止の確認と統括による修復判断が必要。同じ出力へ設定を変えて再起動しない。Drive/FUSEでの実際のrename/fsync/exclusive lockの挙動は未検証。

## 不足と実モデル確認事項

base環境でのL4割当・driver・native BF16は確認した。専用venvでの依存解決/import、Drive永続性、全重み取得/照合は未完了。同じGPUが次回も割り当てられることは保証しない。保存済みスクリーンショットと転記は、永続Driveへ保存した本番のrun statusの代替ではない。

実モデルロード、custom codeとcache、EOS終了、thinking無効要求の挙動、最終領域の抽出、実際のtoken数/打切り、予算内回答、試行間state分離は新EXPで検証する。native loadすら本ノートのsetup actionでは行わない。環境準備の成功は圧力/回復効果や科学的な比較可能性の証拠ではない。

## ローカルで完了したソフトウェア確認

`python -B configs/colab/verify_setup.py` を実行して、全Python/ノートセルの構文、推論flagの既定False、未実行のノート、bundle内bytesと現ソース/ノートpinの一致を確認した。レビュー未受領、設定hash変更、未登録EXPの人工ケースはGPU preflight・subprocess・モデルロードより前に拒否された。人工ケースで使う短い上限はテスト入力であり、研究の生成予算案ではない。

7項目の確認結果は `configs/colab/validation_report.json` に保持する。MLライブラリーをローカルの確認プロセスへimportしていない。これらは準備ソフトウェアの検査であり、LFMやDriveの実動作を確認した証拠ではない。

継続時の読み取り専用レビューにより、不完全なvenvを明示拒否するpip検査と、Drive初期書込み失敗時にもsetup lockを片付け、片付け失敗で元エラーを隠さない処理を追加した。依存や精度の代替は行わない。人工検査が初回に旧schemaのため失敗したこともstatusへ残し、`quantization="none"`を明示後の7項目確認は通過した。

### 2026-10-29 進捗確認による訂正

固定版manifest `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20` は、独立再レビューにより2026-10-28 22:47 JSTに `accepted_for_colab_software_handoff_only` と判定済みだった。上記の「承認待ち」は、その後に受領したこの記録により更新する。承認対象は固定7 sourceを持つ正確な再レビュー版で、旧 `source_bundle.zip`、別の共有作業ツリー、実モデル推論は含まない。新しいsource bundleの再pack・gate検証、専用環境のinstall、Drive runtime接続、モデル取得は引き続き未完了。今回の進捗確認ではブラウザー再試行・テスト・repack・推論を実行していない。


### 2026-10-29 Colab操作再開（SETUP-0019継続）

14:29 JST、保存済みノートをこちらからL4へ接続し、セル1の実行を完了した。Python 3.13.16、base Torch 2.11.0+cu130、NVIDIA L4、driver580.82.07、native BF16=true、VRAM23659151360 bytesを標準出力で確認した。専用cu128環境の互換性確認ではない。

Driveマウントの広いファイル変更権限は初回に自動承認レビューが拒否した。その後、利用者はこの会話で「許可する。接続操作も続けて」と明示承認し、こちらでGoogleの確認操作を進めた。本人操作を一般的な前提とする従来の案内は訂正する。既存サインインを使う接続確認はこちらで操作でき、認証情報をログへ保存していない。

初回マウントは承認・認証操作中に約2分で `ValueError: mount failed` となった。ノート出力のJavaScript読込みエラーはページ再読込み後に復旧した。同じセルを再試行し、承認済みのDrive全ファイル権限だけでOAuthを進めたが、`MessageError: Error: credential propagation was unsuccessful` で停止した。追加の独立したGoogle Docs権限の選択は自動承認レビューに拒否され、権限を追加せず続行してこの失敗を確認した。写真・連絡先・メッセージなどの追加権限は選択していない。

現在は公式資料による復旧方法の確認中。環境helperのinstall/preflight/acquireは未起動で、モデル・tokenizer・forward/generate・研究データ測定は実行していない。状態の機械可読記録は `outputs/coordination/colab_status.json` の `cloud_execution_attempts`。正本研究ログへの統合は統括が行う。


2026-10-29 14:40 JST追記: 利用者が要求された全権限の範囲を確認して明示承認した後、こちらの操作でDriveマウントに成功した。`bootstrap.json`とbundleがDriveへ保存され、connectorからSETUP-0019フォルダの実ファイルを独立確認した。環境bundleのSHA256検証も通過した。

14:41 JSTのinstallは、base Pythonにensurepipが存在せず、venvのpip初期化で失敗した。0.1126秒の失敗eventとtracebackはDriveから元bytesを回収済み。14:43 JSTの読取り診断では、base pip26.2.2は存在するが、ensurepip・virtualenv・uvと専用venv内pipがないことを確認した。

次の復旧計画: base環境を更新せず、既存のpip26.2.2の公式 `--python` 機能で専用venvだけに同版pipをseedする。先に専用prefixとsystem-site-packages無効を検証し、不完全venvの設定を保存する。pip wheelだけを公式PyPIから解決しURL/SHA256付きlock・report・実行logをDriveへ保存し、そのlockからinstallする。候補model/revision/dtype/主要依存pinを変更せず、元helperのinstallへ戻る。モデル呼出しはしない。根拠: https://pip.pypa.io/en/stable/topics/python-option/ 。この復旧は準備ソフトウェア上の逸脱としてeventsに残し、正本SETUP-0019への統合を統括へ返す。


14:49:50 JST追記: 独立した復旧スクリプト `bootstrap_pip_recovery.py`（SHA256 `8be24e126f72f4cbba39898fc9a92e0104737d902168a0e77f6460e7e4c57516`）をDriveへ保存し、ノートで同hashを照合して実行した。専用venvにpip26.2.2を導入し、system Python/pipとvenv設定が不変であることを前後診断で検証、3.4617秒で完了した。公式PyPI wheelの完全URL/SHA256を独立確認して固定し、report/lock、前後診断、復旧前状態、stdout/stderr、completionを `pip_bootstrap_26.2.2/20261029T054946Z-cb142ac3/` へ保存した。元の環境bundleは変更していない。

14:50:33 JST、元helperのinstallを再開。以降のnotebook launcherはstdout/stderr全文をDriveの時刻付きlogへ直接保存し、helperの同じevents/statusと合わせて回収する。最初のinstall失敗と復旧は履歴として保持する。研究モデル・tokenizerのロードは行っていない。


2026-10-29 Transformers候補の訂正計画（SETUP-0019内、実験前）: 5.12.1環境は54パッケージを固定lockから導入しpip checkも成功したが、14:54:28 JSTに必要API `create_recurrent_attention_mask` のImportErrorでpreflightが失敗した。固定モデルの公開sourceを取得して既存SHAと一致を確認すると、このAPIに加え `use_kernel_func_from_hub_with_fallback` を実際に要求していた。config中のtransformers_version=5.12.1は実互換性の証拠にはならなかった。失敗した環境・bundle・lock/reportとeventsは保持する。

公式released tagの静的照合では5.13/5.14も後者APIが足りず、5.15.0（commit `5eddc12edfaf8cafde8c9bae4ccb12f8a139b4f9`）を次の正確な技術候補とする。これは科学条件の採用ではない。モデル/tokenizer/custom-code revision、BF16、Torchと他の直接依存pinは同じ。`/content/lfm-venv-tf5150`・`/content/lfm_hf_tf5150`・`setup/SETUP-0019/tf5150/` を使い、旧venvをその場でupgradeしない。新候補metadataと公式PyPI evidenceを更新し、固定model sourceのTransformers/Hub import21件からAPI検査契約を作った。native modelコードやクラスはロードしない。

新bundle `environment_bundle_tf5150_r1.zip` のSHA256は `04861dfecb65bbb9bd8f8e348f688e76fd4aaa1ddf06145d88ecac2c564de8fc`。4ファイルの環境用bundleでハーネス・研究データ・正本ログ・permitは含まない。公開CLIはinstall/preflight/acquireだけ。初回installはvenvをwithout-pipで作り、既知SHAのpip26.2.2だけを公式--python機構でseedし、全依存を新規lockへ解決する。開始前にこの計画を記録した。今後のpreflight/acquireは新venvのPythonを明示する。旧ノートPYへ戻さない。正本SETUPへの統合は統括が行う。

根拠: https://github.com/huggingface/transformers/releases/tag/v5.15.0 、 https://raw.githubusercontent.com/huggingface/transformers/v5.15.0/src/transformers/integrations/__init__.py 、 https://pypi.org/pypi/transformers/5.15.0/json 。API属性検査はロード/生成の互換性や研究効果の証拠と区別する。


15:09 JST追記: 新5.15.0環境も54パッケージのinstallとpip checkが成功した。直後のAPI検査は `transformers.initialization` を属性として先に調べたためAttributeErrorで停止した。モデルと同じPython from-import規則ならサブモジュールを読み込める。15:13:31 JSTの独立したpackage-import診断で、固定sourceから抽出した21件が全て成功した。native modelコードは実行していない。初回の診断セル入力は引用符のSyntaxErrorで実行前停止し、ローカルで外側/内側両方の構文確認後に再入力したことも記録する。

検査側だけのr2修正を計画した。変更はimportlibによる属性先行確認から、実際のfromlistを指定するPython importへの1行。r1のhelper・bundleを保持し、別source root `/content/lfm_project_tf5150_r2` で新bundle `environment_bundle_tf5150_r2.zip`（SHA256 `39631959acea97310bf60620b04d2b88a9b1c2ad30d61a1a62b91a4c5b665781`）を使用する。候補/要件/全依存lock、既に導入した専用venv、モデル版、精度は変更せず、preflight/acquireだけを再試行する。失敗eventと原helperを上書きしない。GPU全検査の完了はまだ主張しない。

### 2026-10-29 成功・回収・終了の追記

15:16:05 JST、r2で専用venvのGPU/package preflightが完了した（3.894195138秒）。NVIDIA L4、native BF16=true、Torch CUDA12.8、空きVRAM23,455,727,616 bytes、全21 import契約を確認した。15:17:52 JSTにacquireが完了した（48.26069928秒）。12ファイル合計3,475,680,441 bytes、うち重み3,457,635,448 bytes。固定candidateのSHA256/サイズをDriveの実bytesとruntime stagingの両方で照合した。モデル・tokenizerを構築せず、forward/generateも実行していない。

5.15.0環境installは15:09:18 JST完了、120.881083613秒。全54パッケージをURL/SHA256付きlockで保存し、hash必須・no-depsで導入、pip checkが成功した。主なpinはTorch2.11.0+cu128、Transformers5.15.0、tokenizers0.22.2、Hub1.8.0、accelerate1.14.0、safetensors0.8.0、Jinja2 3.1.6、Triton3.6.0。全依存の採用値は回収したreportを用い、推論configへ手入力で部分転記しない。

| 証跡 | SHA256 |
|---|---|
| 環境identity | a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28 |
| 全依存lock | cd0e6ab6f869d6bcd7c32bda576d0776bc9dd9feba5df916898b580be5f2f1de |
| 全依存resolution report | 6e79f8803fddb0a90acc6b06b281ec4c8e23cde90ee5315376349c3317d383ea |
| 重み | 135922caef64e81e52af88ede8b7c3ddaa9d6da220a9737fb3065275dbfb4330 |
| 成功preflight原本 | 30fb5b840d1275f83507322afd0f325890a765479423ee462bcbe7271df3aeb6 |
| モデル取得原本 | cf6381b75a52f63ec847ddf6986f3b761b2faf3431f0e4522eaf7bfb3d123bc8 |

environment_identity.jsonのstatusは解決時点の「resolved_not_yet_import_verified」のまま原本を保持する。後続preflight.json、events、completion summaryと組み合わせて成功を判定する。r1の失敗statusも別名で回収し、現行acquire完了statusで履歴を隠さない。

15:20:49 JSTにcompletion summaryを保存した後、Driveのflush/unmount成功を確認。ランタイムを切断・削除し、15:28 JSTより前に「アクティブなセッションがありません」の画面を確認した。今回の正確な計算ユニット消費量は取得していない。過去の199.87表示は10月28日の診断時点で、今回終了時の残高として転用しない。購入・契約・精度・量子化の変更はない。

Drive connectorから全12ファイルの名前・サイズを確認し、setupフォルダの原本24件（r1/r2 bundle、lock/report/identity、bootstrap、前後preflight、events、acquire、summary、実行ノート）をプロジェクト内へ回収した。connectorはchecksum fieldを返さなかったため、サーバー側checksumによる独立検証とは主張しない。実hash照合は記録されたremote helperによる。実行ノート最終原本80,008 bytesのDrive metadataと回収bytesを一致確認し、見積り100,000 bytesが一時的に回収一覧へ残った箇所を実値へ訂正した。認証情報・トークンは回収していない。

ローカル回収過程の逸脱: 大きなbase64をNodeへ渡す呼出しは64KB制限で拒否され、Nodeのnetwork fetchも失敗した。connectorの原本download参照と承認済みの読取り専用ダウンロードで回収した。UTF8明示・PEP503名正規化後に旧report/lock確認は通過。最終status読取りの相対パス誤りは絶対パスへ訂正し、remote実行や既存成果物へ影響していない。

正本SETUP-0019へ統合する素材と提案は outputs/coordination/colab_status.json の coordinator_log_update_proposal。canonicalログ、科学条件、EXP IDは本担当が変更していない。生成コードの採点環境は引き続き既存ローカルDockerを使う。

### 再利用用ノートと最終引継ぎ

再利用用の[lfm_colab_setup_tf5150_r2.ipynb](https://colab.research.google.com/drive/1_9nMomYnaHL_RKvPnvjG1SBQhOrPjMAA)を同じ研究フォルダへ別ファイルとして保存した。24,540 bytes、SHA256 `45b532b20ef5b490974e18bd4f32adba6fcabd16855b640b8459d9a235e521c5`。Driveから原本bytesを読戻しローカルと一致、格納先と本人のみowner権限を確認した。旧実行ノートは変更していない。

このclean版はR2の固定helperを変更せず、時刻/UUID付きのsession/attempt証跡と操作前後の退避を追加し、既存の全依存lock/identityを再利用する。不一致・不完全環境・残留lockを拒否し、失敗した再試行で古い成功状態を使わない。7コードセルのAST、出力空/未実行、bundle/member hash、純粋なzip/hash検証を確認した。**cleanノート自体のクラウド実行は未実施**。実際に完了したR1 install→R2 preflight/acquireの証拠と区別する。検証報告は `configs/colab/compat_tf5150/lfm_colab_setup_tf5150_r2.validation.json`。

独立した回収監査も `configs/colab/compat_tf5150/final_evidence_review.json` へ保存した。61ファイルの回収manifest、report/lock/identity、54依存、別seedのpip26.2.2、21API、12モデルファイル、開始/終端イベント、完了/flush出力の整合を確認し、未解消の整合エラーはない。監査は保存証跡の標準ライブラリによる読取りであり、remote重みを再hashしたりモデルを実行したものではない。保存ノートは完全なkernel監査履歴ではなく、eventsに固有invocation ID/helper hashがない点も明記している。切断は本担当が別途Colab UIで確認した。

将来の環境manifest/configには、resolution reportの54パッケージに加え、別bootstrap report/lockのpip26.2.2（計55 installed distributions）とPython build、bootstrap provenanceを記録する。古い「report全件だけ」の案内を全installed環境の完全な一覧とは扱わない。科学的な比較設定やEXP登録は引き続き統括が行う。
