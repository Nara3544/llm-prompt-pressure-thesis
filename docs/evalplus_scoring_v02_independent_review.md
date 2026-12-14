# EvalPlus採点v0.2の独立レビュー

2026-11-03 JST、SETUP-0026。reviewer `/root/evalplus_scoring_readiness`。編集範囲はこの文書と `outputs/coordination/next_steps_20261103/scorer_v02_review/` だけ。実装担当の2026-11-03 10:46:22 UTC固定通知後にレビューを開始した。

**判定: 固定版を、人工データで確認したソフトウェアの範囲に限って受理する。実採点前に修正を要する指摘はない。** 正本への別の採点EXP事前登録、実行直前の入力・資源・process/output所有確認は統括が行う。これは実データでのend-to-end採点成功、正誤率、研究効果の確認ではない。

## 正確な対象

| 対象 | SHA-256 |
|---|---|
| `tools/evalplus_scoring_v02/artifact_manifest.json` | `87baf93287729f465d5bb84e0a720382ff56aa40c3d0ada0b588281d7990afd8` |
| 同 `run_scorer.py` | `6e1ce13fa2cf32583dc7146a5f38c4e961eda79826482589df343bc0e292f8e2` |
| 同 `scoring_contract.py` | `926b1346bc81c539502362f4260f1e4c53194520bc9f826f2d4f392fbdf9f37b` |
| 同 `script80_baseline.py`／元 `scripts/80_evaluate_evalplus_code_pressure_probe.py` | `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3` |
| 同 `test_fixtures.py` | `c51db36639391bcc00472b4bab290df513a9d50a84dc7261c010c9782cf03f2a` |
| 同 `script80_to_v02.diff` | `41ffc5c9977cbac16d8c97c6782f4830fd29ec2a4e612ef33875c060997ff536` |

manifestの全8artifactのbytes/hash、元script80のhashを独立照合し、review-owned `fixed_inputs/` に複製した。実装側source・status・旧結果・研究ログは編集していない。実行したのは複製とreviewer自身の人工検査だけ。

## 確認した実装契約

- `base_pass`、`plus_extra_pass`、full-suite `plus_pass` を区別し、full plusはbase/extra両方のpassを要求する。行、条件別rate、全体countで同じ定義を用いる。
- 抽出・outer blank-line処理・syntax用AST parseの3関数は元script80とASTが同一。baselineに対する人工比較でもPython/generic fence、verbatim、改行等の結果が一致する。completionをhostでexec/eval/importする経路は見つからない。
- 両sourceのDocker argvは元script80と同一。固定digest、network none、read-only root、tmpfs各512m、pids256、memory2g、CPU2、worker1、test-details、群ごとのwriteable bindを維持する。実Dockerを呼ばずmockでargvを比較した。
- 明示した親EXP-0101と別のoutput EXPを要求する。同一ID・同一/祖先/子孫directory、非空の旧output、既存aggregateの上書きを拒否する。親raw/summaryをwriteしない。
- parent/prompt/source/current-code/image evidence/Docker CLI等のhashをmanifestへ結び、再開時のidentity変更を拒否する。元script80 baselineのhashも照合する。生成時に記録されなかった来歴を復元済みとは扱わない。
- 親promptの重複・欠損・metadata不一致・7条件の欠損、結果task集合の不一致・複数completion・task ID不一致・status欠損・重複JSON keyを拒否する。
- 群cacheはdataset/sample/resultのhashとtask集合をsealする。再利用前にsealを確認し、入力を再生成した際もbyte一致を要求する。結果だけが残るunsealed状態の自動採用を拒否する。

## 観測した人工検査

実行コマンド（project root、Python3.12.7、`-B`でbytecode書込みなし）:

```powershell
python -B outputs/coordination/next_steps_20261103/scorer_v02_review/run_guarded_review.py implementation
python -B outputs/coordination/next_steps_20261103/scorer_v02_review/run_guarded_review.py independent
```

1つ目は固定版から複製した10 test methodsを実行し、10/10成功（unittest 0.924秒、command wall 2.368秒）。2つ目はreviewer追加の4 methodsで4/4成功（unittest 0.831秒、command wall 2.041秒）。内容は抽出関数AST一致、pass/fail/timeoutの9組、実image証拠schemaとsourceのfull-plus式、人工mainの途中再開と集計である。

独立main検査は人工6課題×7条件=42行・14群を使用した。第3群の結果作成前に人工中断し、先行2群のsealを保存。親summaryが変わった場合はcacheアクセス前に拒否され、元へ戻した後は2群を再実行せず残り12群を完了した。条件ごとに異なる人工status配置で、行のfull/extraフラグ、各群rate、全体countが別々に期待値と一致した。保存済みcacheと親ファイルはbyte不変だった。syntaxだけを読む人工応答には、もし実行されれば例外になる文を含め、hostでは実行されなかった。

guardはML/EvalPlus import、subprocess/network起動、canonical data/旧output/実装sourceへのテスト中アクセスを拒否する。両runとも禁止イベント0。標準ライブラリとreview-ownedコードのみ使用。実データ採点・model/tokenizer/native構築・生成コード実行・Docker/start/pull/run・推論・研究統計解析・採番・正本更新は0回。

## 固定imageの別証拠との照合

統括が供給した `coordinator/image_evidence.json` と `pinned_image_evaluate.py` をread-onlyで複製した。imageは登録digest、EvalPlus0.4.0.dev2、image内evaluate.pyのhashは `6fcd78d262eae6eff8af4ef6eb00b22909d37beebd90dc37b84b756053e981dd`。sourceの310行はbaseとplus status両方を使う公式full-plus式で、v0.2の修正と対応する。reviewerはimage moduleをimportせずAST/textだけを検査した。Docker操作は統括の別証拠であり、このreviewerの実行ではない。

回収したsource fileはCRLF・12,762bytes・raw hash `2e11dce883cbbbdfbf765167175dcb3479f6c74e126213471b59e12b5a1e2e23`。最初の厳密byte hash assertionはこの改行差で失敗した。LFへ正規化した12,399bytesはimage内hashに完全一致した。元の証拠fileは変更していない。representationの違いを隠さず、`snapshot_verification.json`へ両hashを記録した。

## 実行に残る条件と範囲の限界

実装上のlaunch blockerはない。統括が、EXP-0101の生成を親とする**新しい採点EXP**を登録し、この受理済みhash、親入力hash、正確なimage evidence、出力先、実行event/status保存先を固定してから開始する。input/output IDは混同しない。Docker復旧とexact-image source検査は統括から完了の連絡を受けているが、実採点のコンテナ実行成功はまだない。

既存の制約はREADMEどおり残る。hostの外側timeout/自動child cleanup/同一outputへの同時起動lockはなく、`--pull=never`もない。実行前にcached imageと資源、競合process/outputの不存在を確認し、統括が単独で起動し自分のprocess/containerだけを管理する。unsealed結果や部分aggregateの回収は自動再利用せず、明示的な確認・新しい登録済み出力が必要。これらを今回の科学的条件へ黙って変更しない。

原script80、旧Qwen/Gemma結果、失敗LFM履歴、前のreadiness成果物を保持した。review結果はソフトウェアの受理であり、研究上の効果・仮説・gateを採用/変更する判断ではない。

証拠一覧: `outputs/coordination/next_steps_20261103/scorer_v02_review/snapshot_verification.json`、`implementation_guard_status.json`、`independent_guard_status.json`、`review_report.json`、`status.json`。
