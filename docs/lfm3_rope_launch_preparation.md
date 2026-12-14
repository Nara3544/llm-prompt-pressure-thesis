# LFM RoPE v2用の登録ランチャー準備

SETUP-0034（2026-11-04 JST）。正本は`docs/research_log.md`。この作業はオフラインのソフトウェア準備であり、実モデル互換性・研究効果の確認ではない。

現在はrevision 2。初回固定版r1は独立レビューで、Notebook側の有限deadline/所有する子孫cleanup不足と、Bootstrap後のattempt/storage identity変更を拒否しない点を指摘され、不受理となった。旧15ファイル（当時のsnapshot・対象13ファイル・doc/statusを含む）は`revisions/r1/tree/`と`preserved_manifest.json`へhash付きで保存している。

## 所有範囲と不変条件

この担当は`configs/colab/next_lfm_rope_smoke_preparation/`、この文書、`outputs/coordination/lfm_rope_launch_preparation_status.json`だけを編集する。v4 handoff、正本ログ、採番、登録済み実験、共有live sourceは別所有。

旧builder・v3 handoff・EXP-0106登録物・RoPE v2提案・live harness・元データの175ファイルを、作業開始時の`protected_before.json`で保護する。builderと検査器は全hashを再確認し、変化した原本を上書きして続けない。

使用する提案snapshotは`96fd0ed6649d21f4048638d07332a5674c16323e65e8187e28b05a33410cbc78`。v4は19 runtime treeファイル・8 Python source、互換契約は`lfm3-native-rope-layer-types` version 2、実装7 sourceと保存lock由来Transformers wheelを固定する。wheel SHA256は`d7f007736f67749ae9490c4f8cb5d30b452ae2d68c8675e50ba8d63ea7feb107`、第7 source `modeling_rope_utils.py`は`a8bf3f6a53760366fb5fa51cecc06a8707d3cded36fd8f3ac51e140c0718af21`。

## 二段階のbuilder

入口は`configs/colab/next_lfm_rope_smoke_preparation/launcher/build_launch.py`。両モードとも標準ライブラリだけを使い、ML import、process起動、network要求をtripwireで拒否する。作成先は毎回新しいパスに限り、既存buildを上書きしない。

`prepare-config`は、元EXP-0106 configの正確なbytes（SHA256 `1ea1874862f520f9f69fdc0f01342f0931036d5b84e99374e6a37aecb47a4ea1`）から候補を作る。変更は`description`、`protocol_id`、`model.compatibility`の3箇所のみ。新protocol候補は`lfm3_technical_compat_native_rope_v3`。このモードはconfig・同一dataset・build receiptを作るだけで、EXPを採番・登録せず、permit・実行Notebook・upload ZIPを発行しない。

科学条件は維持する。LFM3-1.7B revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、技術4問×中立2条件の8入力、thinking有効、BF16・量子化なし、exact55依存、greedy・seed0、max new token2048、context8192、EOS124900、think-tags最終回答領域。初回1800秒、8完了後の再開1回120秒。dataset SHA256は`cfc081bc81475e8f51630f759f6830aaada5fff254325e8a3ad067e2b1dc5d73`。

`finalize`には、次のすべてが必要。

- 統括が選んだ新しいEXP番号（EXP-0106以前を拒否）。builderは採番しない。
- 正本`docs/research_log.md`の事前登録。failed/interrupted/completed等の使用済みentryを拒否。
- 正確なv4 inventory pin、独立レビューstatus/reportと、ブロッカーなしの明示的受理。
- 統括による`--emit-registered-permits`の明示指定。

この段階で初めて別々のschema 3 initial/completed-resume permit、決定的ZIP、全action無効のNotebookを作る。実行・upload・Drive接続は行わない。本SETUPのowner fixtureは`finalize`による実permit発行を行わない。

## 正本ログの必要部分だけを梱包する

builderは正本全体をread-onlyで検証し、対象EXPの先頭から最初の`####`直前までのplanned blockだけを`payload/docs/research_log.md`へ梱包する。fullfileと抜粋を同じ受理済み`core.experiment_registration`で読み直し、planned digestが一致することを要求する。

launch manifestとbuild receiptの`canonical_log_provenance`に、元relative path・正本全体のSHA256/bytes・planned block digest・payload抜粋のSHA256/bytesを保存する。他の実験や過去の失敗履歴は転送しない。統括はplanned block直後に`####`の運用追記境界を置く。

planned blockには既存のconfig/dataset hashに加え、次の行を正確な値で含める。

```text
accepted_snapshot_sha256: <96fd…cbc78>
handoff_inventory_sha256: <exact accepted v4 inventory>
archive_sha256: <exact accepted v4 source archive>
transformers_wheel_sha256: <d7f0…b107>
compatibility_source_map_sha256: <canonical digest of exact seven-source map>
```

protocol名、互換契約名、technical、2条件名、2048/8192/1800/120の範囲もplanned blockへ明記する。実permitは7-source map自体とwheel SHA256を束縛する。

## 独立受理statusの契約

builderはstatusの次の値をすべて要求し、テストが通ったことやログ中の言及を受理の代わりにしない。

```json
{
  "setup_id": "SETUP-0034",
  "status": "scope_limited_acceptance_for_registered_handoff",
  "blocking_findings": [],
  "fixture_only": true,
  "inference_calls": 0,
  "actual_installed_native_compatibility_accepted": false,
  "report_sha256": "<SHA256 of exact independent report bytes>",
  "reviewed_identities": {}
}
```

`reviewed_identities`は次の正確な対象を一致させる。`handoff_inventory_sha256`、`archive_sha256`、`manifest_sha256`、`source_map_semantic_sha256`、8ファイルの`source_hashes`、`controller_sha256`、`handoff_sha256`、`environment_identity_sha256`、`model_inventory_sha256`、`compatibility_source_sha256`（7要素map）、`transformers_wheel`（URL/hash/max_bytes object）、`proposal_acceptance_sha256`、`launcher_source_hashes`（build_launch.py/notebook_template.py/offline_checks.py/process_supervision.pyの4つ）。独立レビューは最終固定版の値を出す。変更後に古い受理statusを流用しない。

## Notebookの段階操作

Parametersにはidentityとfresh attemptだけを置き、action boolをまとめて置かない。Drive認証・Bootstrap・Prepare・Restore・Live・Run・Completed resume・Collect・cleanup記録の9セルが、それぞれ先頭に自身の`DO_… = False`を持つ。opt-inしたスイッチはaction前にFalseへ消費し、ほかのセルを有効化しない。出荷時NotebookをRun allしても認証・setup・推論を実行しないことをASTで検査する。

認証セルはDrive mountだけ。人間へその操作だけを依頼する場合はそこで止める。Bootstrapは認証済みDriveを前提にZIPの全member/hash/pathを確認し、source抽出・両static gateだけを行う。その後の段階は個別のopt-inと成功した前段resultを要求する。既存started markerがあるactionは、resultが不明・失敗・成功のどれでも再実行しない。

Bootstrap後は`bootstrap_identity.json`を永続領域へ作成し、そのbytesのSHA256とmemory上の同じidentityを保持する。EXP、ATTEMPT、Drive root、Notebook証跡先、ROOT/PACKAGE/TOOLS、元ZIPのpath/name/hash、inventory、source archive、launch manifest、supervisor source hashを束縛する。全action直前のmemory照合と、専用workerでのreceipt hash/content再照合が揃うまでcontrollerを起動しない。単にログ先AのままATTEMPTをBへ変えた起動も拒否する。

## invoke以降の有限監督

`process_supervision.py`をZIPの`supervisor/`へ入れ、PACKAGEへ展開する。実行ROOTの外に置くため、Aの未登録extra-file拒否を緩めない。Notebookはsourceの実bytesをhash照合してから、そのbytesだけからstdlibの定義を読み込む。古いpycを読み替えに使わない。

Notebookは専用helperを新sessionで起動して有限watchdogで監督し、helperはcontrollerを別の新sessionで起動する。child-subreaper設定はこの専用helperだけで行い、Notebook kernelやOS全体を変更しない。Notebook側とworker側の両方で、自分のpidfd open・signal0・closeの能力/権限を事前確認し、非対応ならcontroller前に失敗させる。

cleanupは`/proc`のPID/PPID/starttimeで所有する子孫だけを追い、別sessionへ移った子・孫・adopted orphanも対象にする。signalはpidfdを開いた後にもstarttimeを照合し、数値PIDへのkillにfallbackしない。helperを先に止めた状態で子孫へTERM/CONT、その後必要なKILLを行い、子孫消滅を二度確認してからhelperを最後に終了する。残存、所有の欠落、静穏確認不足、pidfd非対応ではerrorと未解決identityを記録し、成功やGPU終了を宣言しない。reap/waitも所有が分かるPIDだけに限る。

actionのcontroller待機上限は次の通り。

| action | worker内の待機上限（秒） | Notebook watcher待機上限（秒） |
|---|---:|---:|
| extract | 180 | 226 |
| gate_initial / gate_completed_resume | 120 | 166 |
| prepare | 120 | 166 |
| restore | 960 | 1006 |
| live | 600 | 646 |
| run | 1830 | 1876 |
| completed resume | 150 | 196 |
| collect | 300 | 346 |

watcher値はaction待機にdiscovery1秒・TERM10秒・KILL5秒・result/Drive I/O猶予30秒を加えた値。watcher自体の超過後に、さらに最大16秒の所有tree cleanup graceが別途ある。したがってrunは待機1876秒＋cleanup最大16秒、resumeは196秒＋16秒であり、runtime-local証跡の保存を含む全処理の実測時間と同一視しない。A controller内の登録済み生成1800秒・completed resume120秒は変更しない。

invoke以降のDrive読込・started/resultの永続化・controller出力保存をhelper内へ移し、Driveで詰まっても外側watchdogが観測できるようにする。error時はPACKAGE内`supervisor_runs/<attempt>/<action>/`のlocal terminal evidenceも保持し、Driveへ保存できなければその事実を明記して止める。

最初のDrive認証とZIP初回照合・Bootstrap前段の直接I/Oは、この同じharddeadlineの対象ではない。実モデル呼出し前の別stageとして統括が外部監視し、認証/前段失敗なら自身のGPU runtimeを終了する。初回前段まで有限watchdogで確認済みとは主張しない。

Runはfresh live gateと登録initial permitを必要とする。Completed resumeは保存済みattempt/token/raw/completedが各8であるinitial verificationと、別permitを必要とする。controller側の同じ検査・6 journal byte一致も必須で、Notebookのboolを信頼境界にしない。

Collectは失敗時も実行できるが生成を再試行しない。recovery ZIPだけでなく、ZIP作成後の`recovery_receipt.json`、sibling Notebook証跡、保存Notebook、GPU終了確認も別々に回収する。cleanupセルは人間が観測した終了時刻の記録だけで、GPU停止を自動実行・断定しない。

## オフライン検証と未確認事項

`python -B configs/colab/next_lfm_rope_smoke_preparation/launcher/offline_checks.py`でbuilder/identity側の人工検査を実行する。33テストに科学設定・source/wheel/レビューidentityの改変拒否、正本抜粋の同hash、各セルOFF、無条件action挿入・関数default引数経由の迂回拒否、Bootstrap identity各fieldの起動前拒否、原本175 hash不変とr1保存15ファイル不変を含む。Notebook cell全体は実行せず、一部helperのAST関数定義だけをfake processと一時領域で検証する。

`launcher/verification_support/test_process_supervision.py`は別担当によるsupervisorの人工検査。proc/clock/pidfd/prctl/process/signalを全てfakeにし、PID再利用競合・別session・TERM耐性・遅延orphan・正常/失敗/timeout・deadline境界・durable receipt改変などを検査する。初期のfixture不備と実際に見つかった失敗を含め、timestamp付き全レポートを保持する。最終件数・source/test SHAは担当statusの固定receiptを参照する。

v4固定版の公開前にはcandidate build確認1件をskipとして記録する。v4確定後に`prepare-config`を新規出力先で実行し、skipを解消する。履歴付きverification JSONを残し、失敗を削除しない。テスト結果・固定hash・未実行事項の現在状態は担当statusを参照する。

この受渡しは生成の互換性、RoPE復元の実機成功、回答抽出やtoken予算の適合を証明しない。新EXPの事前登録・最終permit・限定されたuploadのレビュー・fresh実機gate・実行後の独立回収が次段階。

## 初回固定状態（r1・独立レビュー不受理）

v4 handoffのinventory `046d00ed1638b9675badbe4a2bd23b197f042de631400289eccc60060922aa3c`、source archive `4801b607f4b3fa969b6caacc60eebb538216e192b202835dcc6339155edd4277`を入力として、未登録候補を`launcher/verification/prepared_candidate/`へ作成した。実permit・本番Notebook・upload ZIPは作成していない。

- 候補config semantic SHA256: `9348df9065682c978b7d5d990caff8e960c0856df0aceeb5c049e368f85f6473`
- 候補config byte SHA256: `e08753e9f528e6ed1be63527795c9471f3251bb080a145b6a0baec27cde35f02`
- 7-source map semantic SHA256: `33a7ccf0a60f0899493c506ce282cf5ec4aec46d3548d6633610bc14bfe4dfe8`
- v4 proposal acceptance SHA256: `2591e3201171beb65933c9a09e1015d19f00cfe82f7d2925db227931b301cfba`

r1の32検査は全pass・skip0だったが、その成功を上記2件の独立指摘に優先させない。旧snapshot `9f75325f722026ee76d0bd74427fee4f1976f01b11668c5964b147ff8379a2c3`と全対象はr1保存treeを参照する。r2は`prepared_candidate_r2_final/`の未登録候補と別のr2 snapshotへ固定し、独立再レビューが必要。config/datasetの科学条件・bytesは同一で、追加は外側監督・identity拒否とその証跡契約である。

## r2の固定・検証状態

r2はbuilder/identity側33件と、別担当のsupervisor側48件がすべて成功、skip0。検査過程で再現されたnumeric PID再利用競合、証跡なしhelper終了時のcleanup欠落、helper早期終了による遅延orphanの漏れを修正した。失敗した試行のレポートとr1全対象を保持する。最終supervisor証跡は`launcher/verification/supervisor_tests_20261103T155417640025Z.json`。

新candidateのconfig semantic/byte hashとdatasetはr1から変わらない。accepted v4 source/archive/inventory、7 source/wheel、モデル・科学条件・初回1800秒・再開120秒も変更しない。4 sourceと文書・候補・検査履歴を`frozen_snapshot_r2.json`へ固定し、担当statusがその正確なSHA256を示す。

これは人工ソフトウェア検証だけであり、実Linuxのpidfd/prctl/子孫cleanup、ColabでのDrive障害、LFM互換性を実機で確認した結果ではない。実permit・新EXP・upload・GPU・モデル呼出しは0。正式な独立再レビューと統括による新EXP事前登録の後にだけ、次の実機段階へ進む。
