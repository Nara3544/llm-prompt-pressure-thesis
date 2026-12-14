# LFM3 v3固定Colab引渡し — SETUP-0024

2026-11-02 JST。独立レビューで確認されたv2の2件のP2を、別namespaceのtoolだけで修正する。ソフトウェア準備であり、新EXP・実行permit・研究設定の採用は含まない。実インストール、モデル/tokenizer/native互換性、生成の成功は未確認。

固定入力はv2 archive `574bcf4cbd1849d7e3b38e1870055fa42d93cbe99836b1b501bd7d220a96c9e1`、inventory `886625868917ac6b5202f0b5a177b404b3b711503d950468bb8cd0bb4ca285df`。v2 inventoryの32固定ファイルとinventory本体だけをコピーし、巨大な検証履歴treeはコピーしていない。v2、proposal、live、過去EXPと元の失敗履歴は保存する。元18ファイル・8 runtime sourceとmanifest `76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884`をbyte単位で保持する。

`controller.invoke()`ではnvidia-smiの監視sampleが無期限に停止すると、登録wall ceilingの確認まで戻れなかった。v3は各sampleのtimeoutを`min(5秒, 残りwall)`に固定し、timeout・OSエラー・nonzero終了を明示したresource eventに保存する。その後も同じdeadlineを確認し、sleepも残りwall以内に制限する。異常時の子process停止はSIGTERM後10秒、SIGKILL後5秒までの別graceとし、cleanupのtimeout/OSエラーを記録して元の例外tracebackを保持する。開始marker、同action再実行禁止、stdout/stderr、per-run identityと復旧journal契約を維持する。停止graceとdurable I/Oは生成wall以外の時間を要する。OSによるprocess起動やI/O自体の停止耐性をローカルfixtureで実証したとは扱わない。

固定entrypointが実行rootをsys.path先頭に加える一方、v2はroot直下のtorch.py等を検査しなかった。v3は研究moduleをimportする前に、実行root全体のfile・directory・symlinkを検査する。許可するのはarchive全member、明示登録したconfig/dataset、root内に置いた場合のpermit、および正本`docs/research_log.md`だけ。config/permitは`registered_inputs/`以下のJSON、datasetも同namespaceの対応形式を使う。余分なroot module、bytecode、拡張module、zip、空のpackage directory、未登録JSONを拒否する。tool folderは実行rootの外へ置く。固定runtimeを変更してこの制約を実現していない。

`handoff.py`/`controller.py`のCLIはv2と同じ。初めに新しいrootへverify/extractし、次に登録入力と正本ログを追加してgateする。追加後のrootは登録入力を知らない単独verifyへ渡さず、permitを持つgateで検査する。

```powershell
python -B configs/colab/lfm3_accepted_handoff_v3/handoff.py verify
python -B configs/colab/lfm3_accepted_handoff_v3/focused_reproductions.py
python -B configs/colab/lfm3_accepted_handoff_v3/verify_offline.py
```

これらはstdlibと人工fixtureのみ。NoML tripwireはtorch/transformers/native module等の実importを拒否する。旧失敗の再現も不活性torch.pyに対するPathFinderの解決先確認とmock subprocessで行い、そのmoduleを実行しない。人工EXP-9001の一時schema検査は実験事前登録や実行permitではない。

決定的bundle/receipt/source map、無効template、tool inventory、`provenance/v2_to_v3.patch`と`change_manifest.json`を同梱する。新archive/tool inventory identityによりv2 permitは拒否される。`provenance/baseline/`には変更対象のv2原本と元archive/receipt/inventoryを保存する。`protected_before.json`と検証後hashで元157ファイルを保護する。初期fixtureの失敗を含む全試行は`verification/`へ保持し、`latest_focused.json`と`latest.json`から最新結果を辿れる。

最終版はfocused 8件（旧v2の2件再現を含む）と全handoff/controller 32件が成功。全suiteは64.552秒、集計込み65.515秒。ML/native実import0、保護157ファイルのhash差0。最初の人工再現で無効templateのUNSET protocolを残したため停止し、その後Windowsのos.killpg不在によりfixtureで停止した。初回全suiteも同じfixture設定の4エラーを記録した。人工protocolを設定し、Linuxのprocess-group操作とSIGKILLをmockへ明示した後に上記が成功した。これらの失敗と修正前bundle/inventoryは削除していない。

| 固定identity | SHA256 |
| --- | --- |
| v3 source-only archive | `eabed41f2210d2b45b29534888f9113c5479e2ccfe93c958077663ed840f86e7` |
| v3 handoff inventory | `8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e` |
| reviewed source map digest | `25eac436e9738c66c67a395cccccdba706b2524140965dd506819fbca6c1dd2f` |

最終hash・件数・検証結果は`outputs/coordination/lfm_handoff_v3_status.json`と`verification/final_verification.json`に固定する。独立レビューの受理は統括が別途判断する。変更していない18ファイルのhashと既存の独立89-test証跡を照合し、この変更のために同じ研究回帰を再実行しない。

次の実機操作は、独立したv3引渡しレビュー、新EXPの正本事前登録と新permit、fresh固定環境・実インストール6 source・exact55 package・model12-file・BF16/GPU・Drive検査が揃った後に限る。詳しいprepare/restore/live/run/resume/collect手順と停止境界はv2文書を引き継ぎ、root inventoryと監視制限について本v3文書が優先する。EXP-0104は未捕捉attemptのまま失敗として保持し、再開・再生成しない。
