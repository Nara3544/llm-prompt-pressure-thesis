# EXP-0101 EvalPlus採点の実行前引継ぎ

2026-11-03 JST、SETUP-0025。担当 `/root/evalplus_scoring_readiness`。この文書と `outputs/coordination/next_steps_20261103/evalplus_readiness/` だけを編集した。正本ログ・旧実験・source/data/resultsは変更していない。推論、tokenizer/model構築、採点、統計解析、生成コード実行、依存導入、Docker起動/pull/run、GPU/Colab操作は0回。

結論: **EXP-0101の生成済み入力は採点可能な構造で揃っている。LFMやDrive認証には依存しない。実行環境とplus指標の確認を統括が完了し、具体的な継続計画を正本へ記録した後に進める。** このSETUPでは採点を開始していない。

## 入力の確認結果

- `partial_results.jsonl` は3,794行・3,794一意prompt ID・542課題。各課題に登録された7条件が1行ずつある。HumanEvalは各条件164行、MBPPは各条件378行、合計14群。
- prompt/taskの重複・欠損・余分なID、rawとpromptのtask/source/release/condition/contract等の不一致、必須field欠損は0。全出力は非空、hidden stateは全行2,048次元・有限値、max_new_tokens記録は全行512。
- prompt/task/source/generatorの登録hashと現在のファイルは一致する。完了summaryの件数・課題・条件・dataset hashも一致する。
- `EXP-0101/docker_runs/` は存在せず、`evaluated_results.csv`、`condition_summary.csv`、`evaluation_summary.json`も存在しない。既存の採点journalや再利用すべき群別結果はない。EXP-0099のpilot結果をコピーしない。
- 正誤、syntax、pass率、条件差は再計算していない。構造上の完了と科学的な効果の証拠を区別する。

| 固定入力 | SHA-256 |
|---|---|
| `outputs/evalplus_code_probe/EXP-0101/partial_results.jsonl` | `8a0f0d4005540872b1225a6a881ada01549c431ede54a53df69bdde3b0f91a19` |
| 同 `summary.json` | `9ab210e131f5d717c6d14bddfbe84fcf4ac3bcc1d84597610fd21c01a3b72c4f` |
| `data/evalplus_code_generation/prompt_dataset_v0.1.csv` | `c3ce51a36f7506110a79c2480dc624c887438002338baa341436cb2136eb3c38` |
| 同 `tasks_v0.1.jsonl` | `44ce87deceab429adeac35278a8b8543ed536cee954be6a22642efd3ad41fb28` |
| `data/external/evalplus/dataset_manifest_v0.1.json` | `feeefaf46c04333fc2d8095260edd81c226b0488a2ea5c8ef5865fb2c791f07d` |
| 同 `HumanEvalPlus.jsonl.gz`（v0.1.10） | `272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101` |
| 同 `MbppPlus.jsonl.gz`（v0.2.0） | `af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63` |
| `scripts/79_run_evalplus_code_pressure_probe.py`（現在版） | `3157d071fbfd7bbccd45b0bff160cebce1b7d66e32fb5985305f5ba2abf2d172` |
| `scripts/80_evaluate_evalplus_code_pressure_probe.py`（現在版） | `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3` |

全ファイルのbytes/hash/mtime、14群の件数、エラー配列、Dockerの実際の応答は `outputs/coordination/next_steps_20261103/evalplus_readiness/readiness_report.json` に保存した。

生成summaryはQwen/Qwen3.5-2B revision `15852e8c16360a2fea060d615a32b45270f8a8fc`、greedy、seed0、512 tokenを記録する。生成時のsource commit/hash、tokenizer/template hash、dtype、dependency lock、重みfile hash、render済み入力/token IDはそのsummary/rawにない。script79の現在版はBF16を指定するが、それを生成時に検証済みのmanifestへ遡及して置き換えない。script77-80/data/requirementsは現在のGitでuntrackedのため、Git履歴で当時と同一のsourceを証明できない。これは旧条件の来歴の限界として保持する。

## 採点前に解決・記録する点

1. **plus指標の意味。** script80:283は `plus_pass = (plus_status == "pass")` とし、301/327行の集計へ渡す。ローカルhost EvalPlus0.3.1ではbaseと追加testを独立実行し（`evaluate.py:98-122`）、公式plus pass@kは `base_status == plus_status == PASS` とする（310行）。この差は静的に確認できる。固定コンテナのpackage metadataは0.4.0.dev2なので、そのexact image sourceでも意味を確認する必要がある。まだ影響行や率を計算していない。rawのbase/plus statusを保持し、extra-only指標を公式full plus-pass@1と呼ばない。集計を修正するなら旧sourceを上書きせず、別の固定採点revision/EXPへ結び付ける。元scriptをそのまま使う場合も、その集計は歴史的定義の診断値と明記し、別途登録する本解析でbaseとextra両方のendpointを明記する。統括がこの扱いを正本へ記録する。
2. **Docker環境。** 初回確認（2026-11-03 10:34 UTC）のCLIは29.7.2。`docker info` は `//./pipe/dockerDesktopLinuxEngine` 不在で失敗した。統括はその後SETUP-0025へ記録して既存Docker Desktopをhidden起動したと連絡している。後続のengine/image検査は統括証跡を参照する。このworkerは起動していない。exact image cache、image環境変数・timeout実装、Docker VMのmemory/diskを実行前に確認する。
3. **競合と回復。** 初回の `Get-Process` でpython/docker/backendに一致するhost processはなかったが、CIM command-line照会はアクセス拒否され、daemonも未接続だったため、評価process不存在を完全には証明していない。統括が直前に対象process/containerと出力の再確認をする。無関係のprocessは停止しない。

## 登録と実行コマンド

EXP-0101は生成→script80採点→別登録のpaired解析まで明記し、DEC-0038もEXP-0101のローカルDocker採点完了を明示している。**元の採点段階そのものは登録済み**。同じ抽出・image・制限・指標定義のまま続ける場合、新しい科学仮説のEXPは必須ではない。統括がEXP-0101へ日付付き継続計画を追記し、今回の入力/source hash、engine/image確認、出力先、event/status保存先、plus指標の扱いを実行前に固定する。元sourceの集計等を修正する場合は、別のlinked scoring EXP/revisionを推奨する。効果解析は元計画どおり別の事前登録が必要。

下記は**元script80を変更せず続行する場合のコマンド**。準備完了を意味しない。plus指標について上記判断を終えてから実行する。全importは標準ライブラリで、host側EvalPlus package/model/GPUを使わない。

```powershell
Set-Location -LiteralPath 'C:\Users\kense\OneDrive\ドキュメント\卒論２'
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' 'C:\Users\kense\OneDrive\ドキュメント\卒論２\scripts\80_evaluate_evalplus_code_pressure_probe.py' --experiment-id EXP-0101 --docker 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
```

`--force`を付けない。生成runnerを再実行しない。Docker imageは `ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740` に固定。Docker runに`--pull=never`がなく、`--network none`はdaemonのimage取得を止めないため、起動前にそのdigestがlocal cacheにあることを確認する。不在なら準備として明示記録してから扱いを決める。

## 実行境界・資源・完了条件

script80のコンテナ設定はnetwork none、root read-only、`/tmp`と`/root/.cache`は各512 MiB tmpfs、pids256、memory2g、CPU2、EvalPlus worker1、`--test-details`。`/work`へ現在のsource/condition専用directoryだけを書込み可でbindする。project root・raw入力・認証情報をmountしない。task/source/conditionは逐次14群で、各群にoverride datasetとcompletion1個/課題を作る。

script80の `subprocess.run`（159行）に外側のtimeoutはない。host0.3.1の参考実装は入力ごと `max(1秒, reference時間×4)`、base/extra各phaseは原則60秒cap＋記録時間・childのterminate/killを持つが、これを0.4.0.dev2と記録された固定imageの実測済み仕様とは扱わない。canonical出力の初期計算もあるため、総所要時間はこの監査では見積もらない。初回C:空きは193,275,498,496 bytes（約180 GiB）。workspaceの容量は十分余裕があるが、Docker VM内部の空きと割当memoryは未確認。

成功時に、`outputs/evalplus_code_probe/EXP-0101/` 下へ次を残す。

- `docker_runs/{humaneval,mbpp}/{7条件}/` の14群。各群に `dataset.jsonl.gz`、`samples.jsonl`、`samples_eval_results.json`、`docker_stdout.txt`、`docker_stderr.txt`。HumanEval群は164一意task、MBPP群は378一意task、各taskのcompletionは1。
- `evaluated_results.csv` は3,794一意prompt行、`condition_summary.csv` は14群行、`evaluation_summary.json` は542task/3,794rowのidentity。生のstatus、抽出hash、format/truncation情報を保持する。plus集計の解釈は上記の事前決定に従う。
- 統括所有のevent/status、実行開始/終了時刻、wall time、exit code、失敗/中断、資源、14群の入力/result hashを回収し、同じ正本記録へ反映する。全3,794行が採点される前にEXP-0101全体をcompletedとしない。

再開時の注意: script80のraw ID確認はset比較なので重複を検出しないが、今回の独立構造確認では0件だった。群別resultは存在だけで再利用され、入力/evaluator hashとの結合がない。さらに再利用判定の前にsamples/datasetを書き直す。このため再開前にimmutable identityを外部manifestで照合し、古い群やpilot結果を混ぜない。3集計fileも完成時に上書きされるため、直前に出力や別workerの出現を検出したら停止する。EXP-0099では親command中断後に子Dockerが残った履歴があるので、起動時に自分のprocess/container identityを記録し、それだけを管理する。

worker完了: 構造/hash監査と引継ぎ作成まで。Dockerの起動後検査、plus指標の採用判断、実行登録、実採点は統括所有。Qwen/Gemmaの既存結果、失敗LFM履歴と現在のLFM認証待ちは保持した。
