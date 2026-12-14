# EvalPlus専用ディスクキャッシュ版の独立レビュー

2026-11-03 JST、SETUP-0028。reviewer `/root/evalplus_scoring_readiness`。最終freeze通知後の新scorer v0.3とcontrasts v0.2だけを、前の受理済み版と比較した。編集範囲はこの文書と `outputs/coordination/next_steps_20261103/cache_recovery/review/` のみ。実スコア・生成本文・旧partial結果は読んでいない。

**判定: 固定版の両ツールを、今回の宣言されたcache/order/metadata変更のソフトウェア範囲で受理する。実行前に修正を要する指摘はない。** 実MBPP採点の容量・完了・結果同一性は未確認。統括が新EXPへcache条件と順序を事前記録し、新しいoutputで全14群を採点し直す前提である。

## 正確な対象

| 対象 | SHA-256 |
|---|---|
| scorer v03 `artifact_manifest.json` | `199283aec650485124ec75e967f4b014cad330bffca94813e78021c7c8082505` |
| scorer v03 `run_scorer.py` | `2b2a254a1601da36f79ae067c3bc03051956344b89d874c96f5ccf14239c4d9c` |
| scorer v03 `scoring_contract.py` | `63a7ff5edbfd969a9e56de1011d6321f4d357d62921d587a19466dc518d72581` |
| contrasts v02 `artifact_manifest.json` | `856d889a47c0d90429c329a63a489fb758aa0fd23f33f72966413d024a585574` |
| contrasts v02 `run_contrasts.py` | `ea198f8a5f673c2442e1764a664fcc6421623388621802ea08db8e3eb1e900ae` |
| 統括 `cache_probe_evidence.json` | `e1e5674c111fc84f950fa9b3595b3a649501bd962154fc59524f21025fa9d7d8` |

scorerの12artifactとcontrastsの4artifactをmanifestに対してhash/bytes照合し、review-owned `fixed_inputs/` へ複製した。scorerに保存されたv02 source2本、original80baselineは前の受理済みhashと一致する。旧scorer v02、contrasts v01、前のreview成果物、元script80/source/results/logは変更していない。

## 差分と契約

scorerの実行source全文は、前の受理済みv02へ次の2変更だけを適用したものと一致した。

1. `/root/.cache` の `--tmpfs /root/.cache:rw,nosuid,size=512m` を `--mount type=volume,target=/root/.cache,volume-nocopy` に置換する。
2. 全7MBPP群→全7HumanEval群、各source内はconditionの辞書順で処理する。課題順、群の所属、全14群完了の条件、行・summary出力順は変わらない。

helper全ASTは、VERSIONとidentity内のresource/execution_orderだけを除いて前版と一致する。新VERSIONは `evalplus-scoring-v0.3-full-suite-disk-cache`。manifestは、`/tmp`の512m rw/nosuidと、anonymous disk cache・nocopy・fresh per container・`--rm` cleanup・明示quotaなしを分けて記録する。旧`tmpfs_each`のまま誤記しない。固定MBPP-first/condition/task順もimmutable identityへ含まれる。

両sourceのDocker argvを人工比較し、cacheの引数対以外は前版と一致した。cacheにsource/name/host pathはなく、追加されたhost bindはない。`--rm`、固定image digest、network none、read-only root、`/tmp512m`、memory2g、CPU2、pids256、worker1、test-details、群専用`/work` bindを保持する。新cacheは旧tmpfsの512m容量やnosuid mount optionを持つものではないこともREADMEに明記されている。

抽出、syntax用AST parse、base AND extraのfull plus、extra単独の診断値、集計、親入力・manifest・seal・coverage検査と上書き拒否は前版と同じ。新outputでは全入力から全14群が必要で、旧HE statusをimportするoptionはない。旧failureやsealは保持し、新旧条件で同じ結果になるとは仮定しない。MBPP先行は容量障害を先に検出する固定の運用順序で、outcomeに応じた選別・停止ルールを追加しない。

contrastsのcoreは前の受理済みv01に対して、自身のVERSIONと要求SCORING_VERSIONの**2つの文字列byte置換だけ**。fixtureは要求scoring version1箇所だけが変わった。H/S式、課題対応、542/164/378×7のcoverage、課題等重み、source別表示、入力snapshot/hash、no-overwrite、no-inferenceの実装はbyteレベルで同じである。

## 独立に観測した検査

project rootで次を実行した。

```powershell
python -X utf8 -B outputs/coordination/next_steps_20261103/cache_recovery/review/run_guarded_review.py scorer
python -X utf8 -B outputs/coordination/next_steps_20261103/cache_recovery/review/run_guarded_review.py contrasts
python -X utf8 -B outputs/coordination/next_steps_20261103/cache_recovery/review/run_guarded_review.py independent
```

- 複製scorer fixture: 12/12 methods成功、unittest0.936秒、command wall2.167秒。人工56行/8課題/14群で、MBPP全7条件→HE全7条件の正確なcall順も確認した。
- 複製contrasts fixture: 9/9 methods成功、unittest0.591秒、command wall1.793秒。既知H/S、full/extra区別、課題等重み、入力・output保護を確認した。
- reviewerのbounded差分検査: 6項目成功、command wall0.883秒。scorer全文の2変更限定、helper AST、immutable resource/order、両source argv、contrasts byte置換限定、統括probe hashとlifecycle証拠を独立確認した。

3runはML/EvalPlus import、process/network、canonical data/score/text/元sourceのテスト中アクセスを拒否するguard下で実行し、禁止イベント0。reviewerによるDocker・実データ評価・model/tokenizer/native構築・生成コード実行・研究統計・採番・正本更新は0回。人工検査用ラベルは研究EXPの採番ではない。

## cache lifecycleの証拠と限界

統括のexact-image source-only probeをread-onlyで検査した。image内`data/utils.py`のhashは `15dc36203f078cdf6c213b5ff55469e23e166e4fe898d46e7287fa4a0e100fbc`、default CACHE_DIRは`/root/.cache/evalplus`。新しい匿名volumeの初期entry0、4,400byte人工payloadのwrite/read/delete成功、最後entry0、containerと固有volumeの自動除去が記録されている。研究入力mountとreference/model callは0。probeはmemory512m/CPU1のmetadata確認であり、採点のmemory2g/CPU2による実行成功の証明ではない。

cacheにsource名を与えず`volume-nocopy`と`--rm`を併用する仕様は、実装担当・統括が確認した[Docker公式volume文書](https://docs.docker.com/engine/storage/volumes/)と対応する。このreviewerはnetwork閲覧やDocker操作を再実行していない。cleanupはそのcontainerの終了・除去時に働くもので、host親processだけの停止と同義ではない。統括は起動した自分のcontainerを管理する。

probeのDocker filesystem空き約1.021TBはvirtual側の値で、統括報告のhost物理空き約185GBと同一ではない。明示volume quotaもない。小さな人工書込みに成功したことから、実MBPP reference pickleの容量・memory・採点完了までは推論しない。actual capacity/successは新たに登録した本採点で確かめる。

実行前に統括が、受理hash、probe hash、cache条件とMBPP-first順序、入力identity、全14群のfresh output、UTF-8、resources、process所有と資源・容量監視を新EXPへ固定する。既存のouter host timeout/child cleanup制約は残り、no-overwrite/unsealed結果の扱いも維持する。対応アダプターによる実H/S集計は、その採点完了確認と別の解析EXP登録後に限る。

機械可読証拠は `cache_recovery/review/` の `snapshot_verification.json`、3つの`*_guard_status.json`、`independent_diff_status.json`、`review_report.json`、`status.json` に保存した。
