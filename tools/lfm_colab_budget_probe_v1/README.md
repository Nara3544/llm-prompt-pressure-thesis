# Colabで行うLFMの2入力probe

この準備物は、既存20課題から固定した`HumanEval/152/N/A`と`Mbpp/581/N/A`の2入力で、Colab上の生成速度、Thinkingと最終回答の分離、hidden state保存、Driveへの逐次保存を確認するためのものです。ローカル120回答とは別EXP・別manifest・別出力先で実行します。ローカルの未完了行をColabで埋めません。生成したcodeもColabでは実行しません。

初期成果物はUNREGISTEREDで、Notebookのactionもすべて無効です。準備用builder・人工テストはモデル、tokenizer、GPU、Colab、ネットワークを使いません。統括だけが正本へSETUP/EXPを登録し、bind後のlaunch ZIPとNotebookをアップロードします。

## 固定条件

- model/tokenizer: `LiquidAI/LFM3-1.7B` revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、BF16、量子化なし、Thinking有効、greedy、seed 0。
- 生成6,144、context8,192。元の中立文面・assistant返事・benchmark promptをそのまま使います。
- 生成本体は`tools/lfm_local_budget_v2/generation.py`とbyte同一。parser、末尾normからの2048成分FP32 hidden、token capture、row seal、resume identityを変更しません。
- 旧EXP-0113のLinux環境を再利用します。Linux x86_64、Python **3.13.16の同じbuild文字列**、Colab base pip26.2.2、54個の固定依存＋private pip26.2.2の計55個が必須です。現在のColab imageが違えば起動前に停止し、新しい環境判断を統括へ返します。
- GPUは**A100系を第一候補、L4を代替**にします。旧helperはL4名を固定していないため無変更で使用し、新probe側でA100/L4の明示的な許可とnative BF16を確認します。T4、CPU、FP16への代替はしません。
- 旧v4の8本の受理済みsource、7本のnative/Transformers source、固定Transformers wheelの検証を再利用します。旧v4 controllerの8MCQ/2048 gateそのものは、新しい2code/6144の実行gateには使いません。

## 使い方と登録

まず準備物を生成します。

```text
python -B tools/lfm_colab_budget_probe_v1/build.py
python -B tools/lfm_colab_budget_probe_v1/test_probe.py
```

生成されたconfigとinputsのSHA256を統括が確認し、別のSETUPとEXPの計画を正本へ記録します。EXP節には`calibration_config_sha256: ...`、`calibration_inputs_sha256: ...`、`generation.py`を含めます。以下は統括だけが実行するbind例で、IDは実際に採番・登録したものへ置き換えます。

```text
python -B tools/lfm_colab_budget_probe_v1/build.py --experiment-id EXP-NNNN --setup-id SETUP-NNNN --registration-log docs/research_log.md
```

builderは正本を編集せず、該当SETUP/EXP節のsnapshotをbound ZIPへ含めます。config/input hashと新EXPが一致しなければbindしません。旧EXP-0113/0117/0120のIDは拒否します。`configs/colab/lfm_budget_probe_v1/`のreceiptにZIPとNotebookのhashを記録します。

## Notebookの段階

`notebooks/lfm_budget_probe_v1.ipynb`は次の順です。各スイッチをTrueにするのは統括の実行操作で、スイッチは処理開始時にFalseへ戻ります。失敗した同じactionやattemptを自動再試行しません。

1. Parametersで新EXP、fresh attempt、ZIPの固定hashを確認します。
2. Drive authentication onlyで既存Driveを接続します。既にmount済みなら再認証を強制しません。`timeout_ms=300000`を使う旧受理手順を踏襲します。
3. ZIP hash、全member hash、通常file・safe pathを照合してfresh runtime rootへ展開します。
4. Host preflightでPython build、base pip、実GPU、競合compute、CPU・OS・driver・diskを記録します。
5. Fixed environmentで、固定済みlockからprivate環境を復元します。完全一致する既存private環境は検証して再利用し、不一致を更新で直しません。
6. Native live gateで、Drive model cache12ファイルとruntime copy、55依存、固定wheel、7source、native API21項目、GPU/BF16を確認します。ここではモデル・tokenizerを構築しません。
7. 新EXPの2入力だけを実行します。生成本体に渡す実argvと、GPU/CPU/環境および解決した生成設定の来歴を残します。
8. Durable flushで保存物をreadbackし、復旧ZIPをDriveへコピーしてhashを照合します。
9. flush receiptの確認後、Notebookからruntime終了を要求します。統括がsession一覧で実停止を別に確認します。

認証セルの待機値は総所要時間の厳密な5分上限ではありません。GPUを保持して認証を待つ場合は、要求開始から450秒を超えても完了しなければ統括がruntimeを終了します。認証失敗時は下流を止めて`runtime.unassign()`を試みます。終了要求を呼んだことを、GPU/sessionが実際に停止した証拠にはしません。

## 既存cacheと保存先

Driveの既存`lfm_research/models/<revision>/`にある12ファイルを検証し、`/content/lfm_hf_tf5150/hub/`へコピーします。既存runtime cacheがあれば同じhashを検証します。欠損・不一致時に別revisionをダウンロードしたり、ファイルを黙って置換したりしません。

venvとmodel cacheはruntime-localです。実験のmanifest、prepared、hidden、token capture、completed rowは、v2生成本体がDriveの`lfm_research/experiments/<new EXP>/`へ直接逐次保存します。launch command、stdout/stderr、preflight、resource sampleは`lfm_research/launches/<new EXP>/<attempt>/`に残します。復旧ZIPは`recoveries/<new EXP>/<attempt>.zip`です。Drive mountとfsync/readbackを確認しても、あらゆる接続断やDriveFS障害で保存が完了するとは保証しません。

復旧ZIPはflushで読んだ時点のsnapshotです。その後に書く`flush_receipt.json`と`flush.action_result.json`、Notebookの出力、session終了確認はZIPに含まれないため、Drive上のsidecarや実行Notebookとともに別に保持します。この除外はreceiptにも明記し、自己hashの循環は作りません。旧環境helperの内部イベントにあるSETUP-0019というラベルはそのhelperの出典であり、今回の実行帰属は新しくbindしたSETUP/EXPと`bound_plan.json`で記録します。

生成の上限は2入力・各6,144 token、runのwall limitは1,800秒です。旧helperによる固定環境installは900秒、native GPU/API preflightは120秒、wheel検証は90秒です。Notebookのstage失敗では、probeの保存物回収を試みてからruntime終了を要求します。未確認の子プロセスを引き継いだり、古いlockを自動削除したりしません。

## 再開と解釈の限界

生成manifestはPython・platform・hostnameを含みます。別Colab VMになるとhostname等が変わり、旧VMのrunへresumeできない場合があります。このprobe controllerは新規2入力の実行に限定し、跨runtime再開やorphan adoptionを実装していません。部分保存物は保持し、統括が別の回復判断を行います。

2件での速度は初回load、kernel warm-up、実GPU、CPU・OSの違いを含む小さな技術確認です。WindowsとLinuxのbitwise一致、全20課題の性能、口調効果、公式スコアの再現を結論にしません。厳密形式適合はv2と同じnullであり、人手口調評定もこのprobeでは行いません。PCを重くする処理の追加許可やOneDriveの再起動を行う準備物ではありません。
