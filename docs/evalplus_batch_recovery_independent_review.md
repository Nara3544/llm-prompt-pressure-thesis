# EvalPlus固定課題分割版の独立レビュー

2026-11-03 JST、SETUP-0031。reviewer `/root/evalplus_scoring_readiness`。scorer v0.5とcontrasts v0.4の最終freeze後、前の受理済み版との差分・人工fixture・追加確認を検査した。編集範囲はこの文書と `outputs/coordination/next_steps_20261103/batch_recovery/review/` のみ。実データ・スコア・生成本文・旧partial結果は読んでいない。

**判定: この固定版を、課題分割と省メモリ読み込みを宣言したソフトウェアの範囲で受理する。実行前に修正を要する指摘はない。** B32/4gでの実採点完了や旧条件との結果同一性は未確認。統括が容量を確認し、固定B・memory・監視条件を新EXPへ事前登録して全行を新たに採点する必要がある。

## 固定対象

| 対象 | SHA-256 |
|---|---|
| scorer v05 `artifact_manifest.json` | `fd061c32667c83e3142e23f2d697823cc401f1adfb7a9cfb32c662f7924eae14` |
| scorer v05 `run_scorer.py` | `d4e58a56a7f451a95ea3ec439bd2f8fd42329f1e0dbab0443e431e92153db4fc` |
| scorer v05 `scoring_contract.py` | `30af2cf0ffef1feb789ddafac0bf80aa623cbf0398bb7c2b7f5d45c538e7edb1` |
| contrasts v04 `artifact_manifest.json` | `9b2697d42526f42d98869eb98fbf2dd3ee6001f8c56bfabb3c681bd0916449bb` |
| contrasts v04 `run_contrasts.py` | `d33562e8bb39903de6b619fb3c5e3404424d031715ed8ad0f957fe198d279d94` |

scorer12artifactとcontrasts4artifactのbytes/hashを照合し、review-owned `fixed_inputs/` へ複製した。保存されたv04 source2本とoriginal80baselineは受理済みhashと一致する。旧source/results/log、前のreview成果物は変更していない。

## 対応・分母・実行条件

`--tasks-per-batch`は必須、整数1..64、defaultなし。`--container-memory`は必須の4g/8g/12gでdefaultなし。B・memory・分割policy・directory policy・固定順序がimmutable manifestへ入り、Bまたはmemoryの変更による再開を拒否する。自動適応・OOM retry・結果を見た課題選択は実装していない。

sourceごとの課題IDを辞書順に並べ、連続した最大B課題へ分割する。このsource partitionを一度作り、7条件で共通使用する。各logical groupの課題集合と連結partitionが同一であることも確認する。sourceはMBPP→HumanEval、conditionとgroup内課題は固定辞書順のまま。

B32ではHumanEval164課題を6分割、MBPP378課題を12分割し、7条件で126実行batchとなる。**科学的な課題数は542、採点行は3,794、logical source-condition groupは14のまま**。評価lookupは各prompt1件、重複を拒否し、全promptと14完成ledgerの確認後にだけaggregateを書く。condition summaryも14行、分母はsourceの164/378課題。126は独立sample数ではない。

各batchは選択した元source recordの全内容と対応completionだけを渡す。testの削減・書換えはなく、image、関数別既定4GiB guard、CPU2、pids256、parallel1、network none、read-only root、`/tmp512m rw/nosuid`、fresh匿名disk cache/nocopy/`--rm`、test-detailsを維持する。両source・4g/8g/12gのDocker argvはv04と同一。抽出・syntax用AST parse・full AND・extra診断値・CSV列・既存coverage検証のcoreも保持される。

## shard sealとlogical group台帳

各 `source/condition/batch_NNNN/` にdataset/sample/resultの3file hashと正確なtask IDを持つ既存のbatch sealを置く。`group_manifest.json`はsource/condition/B、全task ID、batch ID列、各batch seal hashを記録する。台帳作成時に全batchの結果coverageとsealを検査し、欠損・重複・余分なdirectory・hash変更を拒否する。

未完成groupは既に有効なsealed batchを再利用して残りを続行できる。完成ledgerがあれば、処理前にも期待される全seal・partitionとの一致を検査する。最終aggregate直前には14群すべてへ `require_existing=True` の検査を行う。結果だけがあるunsealed batchの自動採用、古いnamespaceからのstatus import、既存aggregateの上書きは引き続き拒否する。

## メモリ上のraw projectionと集計adapter

raw JSONLは行ごとにdecodeし、収集前にtop-levelの`final_hidden_state`だけをmemory上から除く。raw fileは書かず、その全byte hashをmanifestへ記録する。人工確認では、出力本文にある同名文字列、nested field、課題・condition・token・runtime等の全他fieldを保持し、元fileのbyte/hashも不変だった。元のhidden stateは保存済みraw fileに残り、今回の正誤採点には使わない。

contrasts v04はv03から自身VERSIONと要求scoring VERSIONの2つの文字列byte置換だけ。fixtureは1箇所だけ。Y/H/S式、542/164/378×7のcoverage、課題等重み、source表示、no-inferenceは同一。追加batch metadataは入力snapshot hashへ含まれるが、adapter自身は126seal/14ledgerを監査しない。統括の採点完了監査を先に行う。

## 観測した人工検査

```powershell
python -X utf8 -B outputs/coordination/next_steps_20261103/batch_recovery/review/run_guarded_review.py scorer
python -X utf8 -B outputs/coordination/next_steps_20261103/batch_recovery/review/run_guarded_review.py contrasts
python -X utf8 -B outputs/coordination/next_steps_20261103/batch_recovery/review/run_guarded_review.py independent
```

- scorer: 20/20 methods成功、unittest10.274秒。人工542課題/3,794行のfull mainを実行し、126 mock calls・14ledger・同一条件間partition・4g固定・542分母を確認した。単なる126の算術確認ではない。途中batch再開、B/memory変更拒否、raw projectionと親byte不変も含む。
- contrasts: 9/9 methods成功、unittest0.704秒、command wall1.782秒。元の手計算H/Sと等重み、入力/status/boolean/metadata/output保護を確認した。
- reviewer追加: 5項目成功、command wall1.479秒。独立の辞書順slice、126件とbounds、部分/完成ledger、seal byte改変・重複ledger batch・missing result拒否、B/memory identity、v04 argv、raw他field/file不変、core AST/contrast byte変更限定を確認した。

3runともML/EvalPlus import、process/network、canonical data/score/text/元sourceへのテスト中アクセスを禁止するguard下で実行し、禁止イベント0。reviewerによる実採点・研究統計・生成コード実行・model/tokenizer/native構築・Docker/network・ID採番・正本更新は0回。人工labelsは研究EXP採番ではない。

## 残る統括側の実行条件

ソフトウェア上のlaunch blockerはない。実行は新しい登録済みoutputへ全3,794行を採点し直し、旧HE/statusを流用しない。統括のfirst candidateはB32/4gで、host free>=6GiB等の事前容量条件と、2回連続free<2GiBでの既存host-pressure停止条件を実行前に記録・管理する。今回のreviewは、その資源が現在確保されたことや実MBPP完了を証明しない。

新EXPはaccepted code、B/memory、分割policy、raw projection、固定image/cache/order/resources、入力hash、UTF-8、event/status保存を固定する。後のB/memory変更は別のfresh登録とし、結果に応じた課題選別や条件別設定変更を行わない。分割は実行環境の変更であり、以前の採点条件との同等性は仮定しない。

統括が126seal・14ledger・正確な元task集合・親入力不変・3,794行の完了を確認してから、別の記述解析EXPへ3入力hashを固定する。既存のhost外側timeout・child管理・単独所有・unsealed/partial output回復の制約も保持する。

証拠: `batch_recovery/review/` の `snapshot_verification.json`、3つの`*_guard_status.json`、`independent_diff_status.json`、`review_report.json`、`status.json`。
