# EvalPlus明示メモリ設定版の独立レビュー

2026-11-03 JST、SETUP-0029。reviewer `/root/evalplus_scoring_readiness`。最終freeze通知後にscorer v0.4とcontrasts v0.3を複製し、前の受理済み版との差分と人工検査を確認した。編集範囲はこの文書と `outputs/coordination/next_steps_20261103/memory_recovery/review/` のみ。実スコア、生成本文、旧partial結果は読んでいない。

**判定: 明示メモリ設定と対応metadataの固定ソフトウェア版を受理する。実行前に修正を要するソフトウェア指摘はない。** 実MBPPの完了・ピークメモリ・容量は未確認であり、統括の新しい事前登録と監視が必要。元の失敗や既存結果を上書き・再解釈しない。

## 正確な固定対象

| 対象 | SHA-256 |
|---|---|
| scorer v04 `artifact_manifest.json` | `72f7f67dbaefa70d0fdb28277e82908193eb43dfb55bb7ca3a56e1fee95b0556` |
| scorer v04 `run_scorer.py` | `5fd19039e0fe74d9ed2ee10cd147202fb5476f17bccf8b06e936244ed13b4e5b` |
| scorer v04 `scoring_contract.py` | `01645e6b0bc21e00f2e453b156e8cb2a5a1330fe8b618da540c61aa3a3efa064` |
| contrasts v03 `artifact_manifest.json` | `4493b3d8b2e3c81f798c3f78b5a49888669d8c46e24e3fb52338d3dca943c481` |
| contrasts v03 `run_contrasts.py` | `e4555eb8d882f69db9a19b406c5ec28f9cd7004d4358b78a9963577522013635` |
| 統括 `memory_probe_evidence.json` | `b21d396cb9c5e5ca068b2ea4a4239cc880dbb2e94423504c43fbc97a938676ee` |

manifestのscorer12artifactとcontrasts4artifactのbytes/hashを照合し、review-owned `fixed_inputs/` へ複製した。v03 source2本とoriginal80baselineは受理済みhashと一致する。旧v03/v02、元80、旧成果物、前のreview、正本ログは変更していない。

## 変更の確認

`--container-memory` は必須で、許可値は文字列`8g`と`12g`だけ、暗黙defaultはない。同じ値をCLI→main→run_docker→docker_commandへ渡し、Dockerの`--memory`とimmutable manifestの`resources.memory`へ保存する。identity builderも独立に他の値を拒否する。helperのmemory引数にもdefaultはない。

人工mainの全14群が指定した8gで呼ばれ、同じoutputの設定を12gへ変えると、群処理前にimmutable identity不一致として拒否された。run_dockerと両sourceのargvは8g/12g双方を確認した。コードにOOM時の自動retry・上限引上げ・動的なfallbackはない。新VERSIONは `evalplus-scoring-v0.4-full-suite-configured-memory`。

v03との差分は、必要な引数・forwarding・memory identityとVERSIONに限定される。引数処理等の変更対象4関数を除くscorer全関数、identity builderを除くhelper全関数は前版とAST一致する。実装fixtureでは変更を宣言した箇所だけ適用した全source ASTの一致も確認した。両source・両memory値のDocker argvは、前版の`--memory 2g`値を置換したものと完全一致する。

fresh anonymous disk cache/nocopy/`--rm`、MBPP-first・condition/task辞書順、CPU2、pids256、parallel1、network none、read-only root、`/tmp512m rw/nosuid`、test-details、image、抽出、AST-only syntax、full base-AND-plus、extra診断値、coverage、seal、入力・output保護は維持される。`EVALPLUS_MAX_MEMORY_BYTES`を設定・Dockerへ渡す変更や、image内guardの変更はない。

contrasts coreは受理済みv02の自身VERSIONと要求scoring VERSIONを置換した**2つの文字列byte変更だけ**。fixtureはscoring VERSION1箇所だけ。Y/H/S、542/164/378×7、課題等重み、source表示、入力hash、no-overwrite、no-inferenceコードは同一である。

## 観測した人工検査

```powershell
python -X utf8 -B outputs/coordination/next_steps_20261103/memory_recovery/review/run_guarded_review.py scorer
python -X utf8 -B outputs/coordination/next_steps_20261103/memory_recovery/review/run_guarded_review.py contrasts
python -X utf8 -B outputs/coordination/next_steps_20261103/memory_recovery/review/run_guarded_review.py independent
```

- scorer: 15/15 methods成功、unittest1.047秒、command wall2.308秒。必須/不正CLI、両memory argv・manifest・forwarding、設定変更拒否と既存の抽出/14群/metric/cache/output保護を確認。
- contrasts: 9/9 methods成功、unittest0.638秒、command wall1.816秒。元H/S、full/extra、課題等重み、入力・output拒否境界を確認。
- reviewerの独立focused確認: 5項目成功、command wall0.941秒。変更対象外AST、CLI/default/signature、両sourceのmemoryだけのargv/identity差、contrasts byte変更限定、統括source-only証拠との対応を確認。

3runともML/EvalPlus import、process/network、canonical data/score/text/元sourceへのテスト中アクセスを拒否するguard下で実行し、禁止イベント0。reviewerの実データ評価・研究統計・生成コード実行・model/tokenizer/native構築・Docker/network・採番・正本更新は0回。

## source・容量の別証拠と残る実行条件

統括のsource-only probeは、固定imageの `eval/__init__.py` hash `76857b678cddca08dcaf54d7927b9a77826715cf657654ca5baf6c2b267f4c34` と、`query_maximum_memory_bytes`の既定4 GiB（利用可能な物理総量とのmin）、環境overrideなしを記録している。実moduleを実行せずsourceを検査した証拠であり、このreviewerも受領JSON/ASTだけを確認した。コンテナ全体の8g上限と、生成関数ごとの4 GiB既定guardを区別する。

probe時のVM total16,617,459,712bytes、available15,452,016,640bytesは8g＋VM側余裕を示す。一方、host free physicalは6,230,752KiB（約5.94GiB）であり、hostに8GiBの空きがあるという証拠ではない。8gは上限で予約量ではないため、この差だけで実行失敗とは判断しないが、実際のpeak・host pressureは統括が監視する。source/fixture/probeの成功は、8gでのMBPP完了や旧条件との結果同一性を証明しない。

統括はfirst configurationとして8gを固定し、新しい採点EXPへaccepted code、memory probe、8g、既存cache/order/resources、入力hash、UTF-8、fresh outputとevent/statusを事前記録する。全14群を新しく採点し、旧HE/statusをimportしない。12gは容量不足が確認された場合の**別途登録したfresh EXP**だけに用い、同じ実験の途中で変更したりH/Sを見て選ばない。engine/global memory設定とuntrusted guardは変えない。

既存のhost外側timeout・child cleanup・single coordinator所有・unsealed/partial output回復の制約は残る。実H/S集計は、新採点の完了・canonical task集合/14 seal/親入力不変の統括確認と、別解析EXPの3入力hash固定後に限る。

証拠は `memory_recovery/review/` の `snapshot_verification.json`、3つの`*_guard_status.json`、`independent_diff_status.json`、`review_report.json`、`status.json` に保存した。
