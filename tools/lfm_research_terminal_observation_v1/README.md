# 研究Notebookの終了観測器（SETUP-0071）

この追加は、controller終了後・元のkernel終了helperを呼ぶ前に、小さい終了証拠をNotebook出力へ残すためのものです。モデル、生成、採点、ACK、時計、guardの条件は変更しません。既存core19や既存Notebookへの書き込みは行いません。

## 読む対象と記録

`observer.py` は標準ライブラリだけを使い、固定ROOT `/content/lfm_drive_recovery`、固定state root `/content/lfm_drive_recovery_state`、pin済みのEXP/attemptに属する次の2ファイルだけを読みます。

- `gate.json`
- `completed.json`

各ファイルは通常file・最大16,384 bytesです。symlink/reparse、非通常file、欠損、上限超過、読取中の変更、読取例外を別の unavailable 理由として残します。原本bytesのSHA-256・Base64と、実際の `worker.wait()` が返した終了コードを独立に記録します。raw JSONを解釈して成功判定を作ることはありません。認証出力や資格情報、任意のpath、モデルdata、一般logは読みません。

Notebook出力は `RESEARCH_TERMINAL_OBSERVATION ` に続く最大65,536 bytesのJSONです。観測器が例外を出しても元のkernel cleanupへ進み、worker側の元の例外や非0終了コードを成功へ置換しません。出力経路自体が壊れた場合は出力を保証できませんが、cleanupは試みます。元のkernel helperの分類と外部からの実session0確認は別証拠です。

## 新しいNotebookへの適用（root専用）

`apply_notebook.py` は、未実行・全DO flagがFalseのresearch Notebookを別ファイルへ作成します。受理済みtemplateのDO_RUNと完全一致するcallerだけを対象とし、元のPopen引数・wait呼出し・kernel helper呼出しを保ちます。変更点はParametersのpinと、DO_RUNの観測用load/記録/finallyです。既存の入力ファイルへの上書きや、既存出力・異なるbindingでのresumeは拒否します。

rootが新EXP packetをbindした後、その未実行base NotebookのSHAと独立受理したobserver SHAを指定します。

```powershell
python -B tools/lfm_research_terminal_observation_v1/apply_notebook.py --input <new_base.ipynb> --output <new_observed.ipynb> --binding <new_binding.json> --base-sha256 <base_SHA> --observer-sha256 <accepted_observer_SHA>
```

rootのpersistent packet manifestには、base Notebook、observer、applier、新Notebook、binding JSONのSHAを固定します。`validate_binding()` は各入力と厳密に再構成したapplier出力を照合します。既存bindingを照合する場合は `--existing-binding <pinned_binding.json>` を追加し、異なるidentityを拒否します。core19のrun manifestへこの新fieldを黙って追加する設計ではありません。root側で固定したmanifest自体を変更しないことが前提です。

外部helperは、受理した `observer.py` とbyte同一のファイルを **`/content/lfm_research_terminal_observer_v1.py`** というflat basenameで置きます。各chunkの追加操作は不要です。NotebookはPopen前にこのpathの通常file/SHA/protocolを確認し、不一致ならworkerを開始せず元のcleanupへ進みます。転送・新EXP packetへの適用・releaseはrootだけが行います。

`owner/candidate/` のUNREGISTERED候補は構文・差分確認用で、実行承認ではありません。base候補は受理済みpure Notebook factoryだけをofflineで呼んで作成しています。

## 確認範囲と限界

新しい限定人工fixtureだけを実行します。

```powershell
python -B tools/lfm_research_terminal_observation_v1/test_offline.py --output outputs/harness_review/LFM_DRIVE_RECOVERY_V1/research_terminal_observation_revision/owner/independent_fixture_run
```

実process起動、SDK、認証、Colab、モデル呼出し、既存53/13 fixtureの再実行はありません。fake Popen/wait/helperだけでcallerを検査します。初回のfake hash stubにWindows path比較の誤りがあり、初回記録を保持したうえでfixtureだけを訂正しています。

Notebookのprintは、それだけでは永続回収の完了ではありません。private保存された実行Notebookから出力原本をPCへ回収し、bytes/SHA/EXP/attemptを照合する必要があります。guardが先にVMを解放した場合、kernel自体が応答しない場合、出力保存前にVMを失った場合は観測できない可能性があります。ファイルを読めたことは、全120回答の合格、最後のACK受理、実session0、科学的効果を保証しません。既存4 live gateや研究結果の受理条件を減らしません。
