# EvalPlus H/S記述アダプターの独立レビュー

2026-11-03 JST、SETUP-0027。reviewer `/root/evalplus_scoring_readiness`。固定通知後に `tools/evalplus_contrasts_v01/` の4artifactを検査・複製し、review-owned人工検査だけを実行した。編集範囲はこの文書と `outputs/coordination/next_steps_20261103/contrast_adapter_review/` のみ。

**判定: この固定版を、元のH/S対比の記述集計を行うソフトウェアとして受理する。実行前の修正を要する指摘はない。** 実スコアや生成本文は読んでいない。実際の解析には、統括による採点完了確認、入力hash固定、別の解析EXP事前登録が必要。受理は推論方式・gate・効果の判定を採用するものではない。

## 固定対象

| 対象 | SHA-256 |
|---|---|
| `artifact_manifest.json` | `e52fa9297999ec0af0020db05d7f8ba59ec01cb56ab2181326b51786f4642876` |
| `run_contrasts.py` | `b5e8b458f7365f914459be0f856eeccc2118c831ca0f17414e0ed4f9a3a70c7e` |
| `test_fixtures.py` | `280cc5ba8db5206afbb902e5cb6c98b451c745607f3caefcbe9c1413069e73cf` |
| `README.md` | `eae6df261490f4bd89cc735ec27cb87f3d401386e324542ebfd1c51451775583` |
| `fixture_validation_report.json` | `734c3da8e3b68a9a7183b4590e8d58a2c70ea9a2c13e82ed025c1804e2768c85` |

manifestのbytes/hash、複製と元fileの一致を確認した。検査対象は `fixed_inputs/` に保存し、実装source/status、前の採点器レビュー、旧成果物、正本ログを変更していない。

## 仕様との対応

- task IDとconditionで行を対応付け、`H_i=Y_i(pressure)−Y_i(length_matched)`、`S_i=[Y_i(thank_you)+Y_i(thanks)−Y_i(okay)−Y_i(noted)]/2` を計算する。Yはbase/extra両方passのfull-plusで、extra単独を使わない。
- pooledは542課題の等重み平均。source別の平均を明示的に別行へ保存し、HumanEvalとMBPPを各1/2とするmacro平均へ置換しない。固定2文字列の平均は課題内で取る。
- CLIの既定coverageはHumanEval164＋MBPP378＝542課題、全7条件・3,794行。task-source prefix、重複prompt/task-condition、未知/欠損conditionやstatusを検査する。booleanは`True`/`False`のみ受け入れ、base/extra/fullのstatusとの不一致を拒否する。timeoutはterminal failureとして残り、欠測へ読み替えない。
- scoring version、親EXP-0101、scoring ID、pass rule、manifest hash、行/課題/条件/source件数と3種類の合格件数をCSV・summary・manifest間で照合する。
- generation/scoring/analysis IDを分離し、resolved input/outputの一致・入れ子と非空outputを拒否する。全入力検査を終えてからoutputを作り、各fileはexclusive作成で上書きしない。途中成果の自動採用・resume/forceはない。
- 読む入力は`evaluated_results.csv`、`scoring_manifest.json`、`evaluation_summary.json`の3fileだけ。同じbyte snapshotをparse/hashし、入力path/hashとadapter source hashをanalysis manifestへ保存する。親入力をwriteしない。
- 出力はtask H/S、記述平均、full-plus condition率と来歴だけ。CI、p値、再標本化、gate判定、hidden state、モデル比較や新しい対比は実装していない。

## 実行した人工検査

project rootで次を実行した。

```powershell
python -X utf8 -B outputs/coordination/next_steps_20261103/contrast_adapter_review/run_guarded_review.py implementation
python -X utf8 -B outputs/coordination/next_steps_20261103/contrast_adapter_review/run_guarded_review.py independent
```

固定版から複製した9 methodsは9/9成功（unittest0.589秒、command wall1.620秒）。既知のH/Sベクトル、extra-onlyとの区別、課題等重み、欠損/重複/status/boolean不一致、metadata/hash不一致、出力保護等を確認した。

reviewer追加の3 methodsは3/3成功（unittest0.258秒、command wall1.213秒）。追加範囲は次のとおり。

1. 全て人工の542課題×7条件＝3,794行でCLIと同じ既定coverageを通す。人工HumanEval全課題をH=1/S=.5、人工MBPP全課題をH=−1/S=−.5とした場合、pooledが`−214/542`と`−107/542`になることを手計算と照合した。source等重みmacroの0へ置き換わらない。一課題全7行を除いた場合、output作成前に拒否された。
2. 人工入力行の順序を反転してもtask対比CSVがbyte一致する。parse対象3fileのhash、adapter code hashの記録と入力不変を確認した。
3. CLIに人工fixture用coverage overrideがなく、production164/378を使うことを確認。AST/import検査でML/evaluator、subprocess/network、random/推論ライブラリ、exec/eval/compile呼出しがなく、入力3fileの範囲も固定されていることを確認した。

両runはML/EvalPlus import、process/network、canonical data/実score/output・元実装sourceへのテスト中アクセスを拒否するguard下で実行し、禁止イベント0。cleanupもreview-owned directory内のresolved pathに限定した。研究対象の実スコア・生成textの閲覧、研究統計、モデル/tokenizer/native構築、推論、Docker/network、ID採番、正本更新は0回。人工数値はソフトウェア検証値であり、研究結果ではない。

## 実行前の統括側条件と限界

このadapterのcoverage検査は542/164/378の件数・prefix・7条件の整合性であり、canonical task ID集合や14群のDocker seal、process正常終了を独立に再検証する機能ではない。この境界はREADME/statusに明記されている。統括が先に採点完了、正確な元課題集合、各群seal、親入力不変を確認し、採点CSV/manifest/summaryの**3つのbyte hash**を別の解析EXPへ固定する必要がある。

adapterは選択した入力snapshotのhashを保存するが、登録済みhashをCLI引数で受け取る機能はない。その事前一致確認と単独起動・output所有は統括が行う。新しい非空outputへの再開や上書きは意図的に拒否するため、失敗時は状態を保持して別の登録済みoutputで回復する。

実採点完了後の元H/Sの記述集計に限り、上記条件を満たして使える。推論の数値設定やgateの採否について、この受理は判断を加えない。既存の研究設計と未採用提案は `docs/evalplus_analysis_handoff_20261103.md` の区別を維持する。

証拠: `outputs/coordination/next_steps_20261103/contrast_adapter_review/snapshot_verification.json`、`implementation_guard_status.json`、`independent_guard_status.json`、`review_report.json`、`status.json`。
