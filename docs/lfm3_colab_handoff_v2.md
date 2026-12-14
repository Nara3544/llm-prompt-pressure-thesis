# LFM3 v2固定Colab引渡し — SETUP-0023

2026-10-29 JST。ソフトウェア準備のみ。研究ログのSETUP-0023が事前登録であり、この文書・テンプレートは新EXPや実行permitを発行しない。正本ログ、共有計画、liveハーネス、旧snapshot/bundle、EXP-0104を変更していない。

## 固定入力と受理範囲

- SETUP-0022 proposal manifest SHA256: `76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884`
- 18ファイル・8 runtime source。source map digest: `25eac436e9738c66c67a395cccccdba706b2524140965dd506819fbca6c1dd2f`
- 独立review status SHA256: `2c92babf8de4e9c3bd2a3cb3411f97e6519327e205a8cfa8839e4ed48d65b317`
- 独立report SHA256: `8b9626955721e3315823cba5a8584bcab13699251a2c54f473d8f0b60ebe77b4`
- 環境identity: `a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28`

`configs/colab/lfm3_accepted_handoff_v2/snapshot/`はproposal_treeをbyte単位でコピーしたもの。`snapshot_manifest.json`も元proposal manifestと同一で、元の`ready_for_independent_review`という履歴上のstatusを改変していない。受理範囲は同梱review status/reportが示す「統合用ソフトウェア受理」。実モデル互換性は未確認。

EXP-0104は最初のgenerate_tokensで`KeyError: linear_attention`となり、attempt1、token capture0、completed0。内部フレームが保存されていないため、元の障害原因を確定したとは扱わない。同EXPの再開・再生成・結果置換は禁止。旧7-source/16-file handoffと旧permitはこの8-source版を認可しない。

## 成果物とidentity

専有namespaceは`configs/colab/lfm3_accepted_handoff_v2/`、この文書、`outputs/coordination/lfm_handoff_v2_status.json`。

| ファイル | 用途 |
|---|---|
| `snapshot/`、`snapshot_manifest.json` | 無改変の18ファイル・8 source |
| `lfm3_accepted_76e803d9_source_only.zip` | 固定timestamp、順序、属性で作る決定的source-only bundle |
| `bundle_receipt.json`、`source_map.json` | 全archive member、bundle manifest、8 sourceのhash |
| `handoff.py` | pack/verify/static gate。argvを返すだけで実行しない |
| `environment_contract.py` | 旧固定saved evidenceの照合関数を無改変で再利用 |
| `controller.py` | 将来の新登録用prepare/restore/live/run/resume/collect。import時は無動作 |
| `handoff_inventory.json` | 固定tool、snapshot、bundle、テンプレート、検証scriptのhash。自己参照を避けinventory自身と可変検証出力を除外 |
| `config.template.json`、`permit.template.json`、`registration.template.json` | 未登録・登録待ち。旧configにないcompatibility opt-inを明記 |
| `colab.template.ipynb` | code cellは必ずUNREGISTERED例外を投げる。全cell未実行 |
| `verification/` | 各検証試行、正常/失敗の履歴、89-test隔離コピー、最新receipt |
| `protected_before.json` | 元proposal/旧accepted/旧EXP/live等88ファイルの作業前hash |

bundleにはモデル重み・tokenizer本体・新しい科学データ・実験出力を含めない。旧source-only archiveの固定環境証跡、lock、55 packageの対応、モデル12-file取得inventory、review、6 native/TF sourceの不活性なテキスト証跡を含む。環境証跡は過去の観測であり、新runtimeの状態ではない。Transformersの2ファイルは固定tag sourceなので、実インストールのbyte一致は次回必須である。

`handoff.py verify`はarchiveのhash、全member、重複、不正path、symlink、追加ファイル、review、18/8契約、環境とモデルinventory、実行treeの全archive memberを照合する。実行treeではresearch_harness/scripts/tests/configs/harness/fixtures/harness/_handoffの余分ファイルも拒否する。新登録config/datasetは`registered_inputs/`へ置き、snapshot内のexampleを上書きしない。

gateは新しい登録permit、EXP-0104より後のEXP、planned entry/hash、configのsemantic hashとbyte hash、dataset hash、archive/source/tool/environment/model inventory identityを照合する。モデル/Tokenizerは固定revision、BF16/no quantization/CUDA、exact55 package、公式EOS、thinking enabled、明示opt-inを必須とする。permitごとの課題数とwall budgetも照合する。旧permit、未登録、hash差、path traversalは拒否。登録やschemaの確認はソフトウェア検査であり、課題の科学的採点ではない。

## 今回実行できるCPU検査

プロジェクトrootから、ローカルPythonのstdlibのみで実行する。

```powershell
python -B configs/colab/lfm3_accepted_handoff_v2/handoff.py verify
python -B configs/colab/lfm3_accepted_handoff_v2/verify_offline.py
```

未登録gateの拒否確認には、隔離抽出先を指定する。liveの7-source treeを`--root .`として使用しない。

```powershell
python -B configs/colab/lfm3_accepted_handoff_v2/handoff.py verify --extract configs/colab/lfm3_accepted_handoff_v2/verification/manual-extracted
python -B configs/colab/lfm3_accepted_handoff_v2/handoff.py gate --root configs/colab/lfm3_accepted_handoff_v2/verification/manual-extracted --permit configs/colab/lfm3_accepted_handoff_v2/permit.template.json
```

最後のコマンドはexit1の未登録拒否が正常。検証scriptは一時抽出先にだけ人工EXP-9001登録・config・journalを作る。これは正本の採番・事前登録ではなく、実行可能な研究permitも残さない。controllerのproduction journal markerを模擬するテスト内容も全て人工データと明記する。NoML tripwireはtorch/transformers/transformers_modules/configuration_lfm3/modeling_lfm3/lfm3_convと追加ML packageを拒否する。既存70+新19の回帰は元verifier・tests・runtimeを無改変で再コピーした別processで実行する。

`verification/latest.json`から最終集約結果とtranscriptを辿れる。個々の全suite試行は日付付きdirectoryと`latest_full_suite.json`に保持する。失敗を修正後の成功で削除しない。89人工回帰とhandoff/controller検査の結果は、実モデルの生成や効果の証拠として扱わない。

今回の最終検証は、同一の最終固定tool/bundleに対してhandoff/controller **24件成功**、別processの固定回帰 **89件成功**（70+19、8.880秒）。24件は105.679秒。両検証でforbidden actual ML/native imports0、保護した元88ファイルのhash差0。正常static gate、各immutable identityの拒否、旧permit/未登録拒否、archive改変/余分member/重複/path traversal/symlink拒否、実行source/evidence改変、明示opt-in、未捕捉attempt拒否、token/raw/result chain、復旧zip、起動前失敗tracebackと再試行拒否、決定的archive再生成を検査した。

初回は24件中collectionの1件でWindowsのread-only descriptorに対するfsyncが`OSError Errno9`となった。controllerで完成zipを`r+b`で開き、byteを書き換えずfsyncするよう修正。初回bundle/receipt/inventoryと失敗を`verification/20261029T115952135879Z/initial_bundle/`へ保持した。初回89件は成功。2回目は24件成功、89件中1件で人工エラーをstatusへ保存する`os.replace`にOneDrive `WinError 5`が発生。固定runtime/verifierを変更せず別コピーで明示再確認し89件成功した。再確認scriptは`verification/rerun_regression.py`。自動retry loopはない。この再成功はOneDriveの断続的な保存制限が解消した証明ではない。

| 最終identity | SHA256 |
|---|---|
| source-only archive | `574bcf4cbd1849d7e3b38e1870055fa42d93cbe99836b1b501bd7d220a96c9e1` |
| handoff inventory | `886625868917ac6b5202f0b5a177b404b3b711503d950468bb8cd0bb4ca285df` |
| handoff.py | `adaa6bc883bd725881d868e1ce9f00695e812737ee77f4bab2a950551f3347a6` |
| controller.py | `7da40d046b383c82308a14b5d1de2dd85423f200495e07704d75a90db6b2789a` |
| environment_contract.py | `96c704b3d139467c5a1855bd904703ca2160cb56de871bf3f2c19b0d89dbab4a` |
| saved model12-file inventory | `cf6381b75a52f63ec847ddf6986f3b761b2faf3431f0e4522eaf7bfb3d123bc8` |

各templateとsnapshot18ファイルの個別hashは`handoff_inventory.json`、全出力hashとコマンド/失敗履歴は所有statusを参照。次の独立した引渡しレビューは統括の仕事であり、今回その受理を代行していない。

## 次回、統括が登録するもの

人間の科学的判断と統括の正本ログ更新が先。今回は以下を採用・登録していない。

1. 新EXP、目的/仮説、技術用task/condition/dataset versionとhash、主解析との分離。
2. configの全byte/semantic hash、protocol、adapter/parser/template、測定位置、thinking、EOS/stop、greedy/seed、context、入力/出力/総課題数/wall budget。
3. この18/8 snapshot、bundle receipt、source map、handoff inventory、および新EXP planned blockのhash。initial/resume permitは別の新規ファイルとして発行する。
4. 固定model/tokenizer revision、BF16/no quantization、Torch2.11.0+cu128/Transformers5.15.0、固定environment identity、exact55 package、12-file model inventory、実インストール6 source。
5. Drive永続保存先、失敗・token/raw復旧・completed resume・GPU終了確認の担当と停止規則。

`config.template.json`のthinking enabled/context8192/max_new_tokens2048/greedy/seed0は次回の技術案。課題数とwall budgetは未設定。revision/BF16/no quantization/依存identityは今回維持する固定制約。新EXPで採用する技術入力・予算・条件を統括が明記するまで実行用configにしない。テンプレートのallow_inference=false/registration_state=unregisteredを変更するだけでは足りない。独立した引渡しレビュー後、統括が正本へ新EXPを事前登録して、全hashを満たす新permitと別実行ノートを作る。

## 次回の操作順と停止境界

以下は未実行の手順仕様。ブラウザ接続、runtime接続、インストール、ML/native importを今回行っていない。現在のGPU停止は未確認。

1. 新EXP事前登録と専用execution handoffを先に行う。bundleのverify/extractで新runtimeの固定rootを作り、新config/dataset/logを`registered_inputs/`と`docs/research_log.md`へ追加する。tool folderには固定3 tool、receipt/source_map/inventory/templateとbundleをbyte単位で復元する。`handoff_inventory.json`に列挙した固定ファイルも全て復元する。
2. 静的gateを実行する。gateはargv・出力directory・run identityを返すだけ。`lfm_setup.launch`は呼ばない。
3. `controller.py prepare --root ROOT --permit NEW_INITIAL_PERMIT --attempt UNIQUE`。Drive mount、空のexperiment output、所有lockを検査し、別の`launches/NEW_EXP/UNIQUE/`へ固定identity・stdout/stderr用記録を作る。experiment outputに先行setupファイルを置かない。
4. 新EXPの範囲で固定環境の復元が必要なら、`restore`に同じ引数と`--execute`を付ける。既存private venvの上書き・依存再解決・未固定upgradeは拒否。今のSETUPでは実行しない。
5. `live`を明示実行する。fresh Python隔離/exact55 package、durable/cache12 file、実インストール6 source hash、API21項目、GPU/nativeBF16、Drive fsync/readback、競合GPU process0を確認する。6 sourceはconfig.json、configuration_lfm3.py、modeling_lfm3.py、lfm3_conv.py、installed configuration_utils.py/cache_utils.py。固定tagとwheelが異なる場合も停止し、hashを緩和しない。fresh markerはinitial permit/run identityに結び付く。
6. `run`に同じ引数と`--execute`。live markerが15分以内、全identity一致、output空、単一所有で初めてgate argvを直接subprocessへ渡す。開始markerをfsyncしてからlaunchし、stdout/stderr、完全controller traceback、returncode、wall時間、resource sampleを別sidecarに保存する。登録wallは最大1800秒。開始markerが残ればresult未保存でも同actionは再実行しない。
7. `resume`は別のnew resume permitが必要。同じimmutable run identity、所有sidecar、fresh marker、writer lockなしを確認し、journal checksum・adapter・attempt→token→raw→result chainを読取検査する。未捕捉attemptは再生成しない。captured token/rawからの復旧は固定runnerが担当し、完了済みresumeは6 journal bytesを比較する。resume actionも1回限りで、自動retryはない。
8. `collect`はlaunchとexperimentを別prefixでarchive化して全member hash/readback receiptを保存する。エラー/中断も同じ新EXPへ統括が回収する。終了時のGPU停止は別途実際に確認する。

このcontrollerは自動的なstale lock除去、runtime間所有権移行、15分経過後のlive marker書換え、失敗actionの上書き再試行を行わない。長時間後・切断後の復旧では、統括が既存process停止と全durable artifactを確認し、別途レビューした復旧handoffを定義する。固定runnerのtoken/raw/result recovery経路は無改変で維持している。旧EXP-0104はこの手順の対象外。

プロセス強制終了、durable I/O失敗、gate拒否やprepare前の障害について、Pythonのfinally実行や完全tracebackを保証できない。開始marker・sidecarと既存journalを保存して停止する。ローカルCPUのfsync/atomic replace成功はDrive/FUSE切断耐性の実証ではない。絶対source pathのidentityにより移設resumeが保守的に拒否される場合もある。

実機ではnative configの修正前後、class/source/config identity、fresh cache、prefill/continuation、token/raw/result保存、最終領域parser、completed resumeを新EXP内で初めて確認する。本SETUPから、モデル動作成功、圧力/回復効果、本実験の予算、architecture-wide causal effectを主張しない。
