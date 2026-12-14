# 研究タスクと担当

## 2026-11-22 現在の作業境界

- **SETUP-0071 完了（software-only）**: `tools/lfm_research_terminal_observation_v1/` を独立レビュー受理（review SHA `36f934fc89c677b16cbe66fd962330d1164d4ccb8367c0533f30d8de86c664d8`、13/13 通過、保護120件不変）。未登録候補のまま保持し、live EXP への適用は全 gate 後。
- **SETUP-0072 完了（software-only）**: `tools/lfm_capacity_roundtrip_v2/`、無効候補（candidate manifest SHA `4ca7ccd24d3d49a7649663302e0dc979b680f76d82fbe36bed4fb9b1bfd02c0f`）、[colab_auth_and_transfer_friction_policy_20261122.md](colab_auth_and_transfer_friction_policy_20261122.md) を独立レビュー受理（review SHA `5a0234fb2f9c473c6103a67b3e74e86617eea9a520f2ab9fd059c245cb1bd149`、5/5 通過、保護92件不変）。
- **起動中の Colab runtime なし / live gate 未解除**: `all_required_live_gates = false`、新 120 未登録・生成 0、PC heavy 禁止、OneDrive 再起動禁止。新 B live 確認・新規 74-ID 予約・T3 Code 環境での PC↔Drive 輸送経路選定・11/30 初稿との優先順位は人間判断待ち。
- 更新前 view は `outputs/coordination/current_views_history/20261121T170155Z` に保持。以下は過去の履歴。

## 2026-11-05 現在の作業境界

| 担当 | 所有と現在の完了条件 |
|---|---|
| root 01a18135-90af-7140-89ea-3499167e01fd | 正本/ID/共有docs、bind/release、PC transfer/ACK/Drive原本/全gate集約。 |
| UI 01a1a759-da90-7c32-bce1-a561b1078992 | タブ整理19→1完了、同1tabで新D0070を一度実行。sole UI actor。新authのmanual画面を即報告、元300/entry14400/PID/guard原本/実0を保存。 |
| harness 01a1a71f-3511-74b2-9160-650a1298033e | helper67/68/実行前checklist完了。source19/55を変えず次依頼待ち。 |
| /root/local_lfm_evaluator | B68/新B bound/C実46/D70 bound18+後発13を限定受理済み。実D/B後の独立点検待ち。 |
| /root/local_lfm_harness | A正常v2独立54対応とSETUP0069の3草稿を受理。次依頼待ち。 |
| /root/model_environment_resolution | SETUP0066文書/未消費予約役割案を限定点検済み、次依頼待ち。 |
| methods 01a181b3-afc3-7f83-8980-3ac6ed690bdf | evidence_outline/とmethods_results/の方法/旧結果/校正3草稿が文書scopeで独立受理済み。 |
| literature 01a1a6fc-f6ae-7710-a999-dc597fb85a1f | protocol_missingness/受理済み。科学方針/CI/欠測/新522/文面選択は人間判断のまま。 |

A正常v2/C600は限定scopeで完了。旧D0062は認証timeoutでCASE0の中断、新D0070へ明示supersede。B容量は未実行。全requiredfalse、新120未登録/生成0。最新root_release/canonical logを優先。

DEC0058によりColabは作業用1tabを再利用。Drive-only/Cloud非許可、PC heavy禁止、OneDrive再起動禁止、DEC0050研究ファイル転送許可を維持。全旧source/manifest/結果は保存し、未回収やfailedを成功へ読み替えない。

更新前viewは `outputs/coordination/current_views_history/20261105T083716Z` に保持。以下は過去の履歴。

## 2026-11-03 現在の作業境界

- LFM: EXP-0106の本人Drive認証待ち。新しいGPU/runtime・推論は起動していない。手動認証後の固定8入力のfresh検査は統括が担当する。
- EvalPlus: 人間のOneDrive一時終了許可後、EXP-0111を事前登録してv05/B32/4g全3794行採点を実行中。126batch/14群、直近8batch完了。完了統括は専任チャット 01a1a17d-cd95-7b32-8254-2ec18e4cd60f。完了後のOneDrive復帰、126seal/14台帳監査、元H/S記述解析の別EXP登録・実行、正本更新まで担当。推論統計・新モデル・Colabは範囲外。
- 実装・独立レビュー・監査コード準備の今回分は完了。`/root/scoring_output_integrity`の新専有`outputs/coordination/next_steps_20261103/score_integrity_v05/`はB32/4g用の126batch/14ledger監査をsourceだけで固定済み（manifest0906e133d5b49201367f0ce2f522cfb4892fe66e6f6158379ffe3c079f066ee8）。監査は未実行。必須の数値experiment IDは統括が実登録後に渡す。workerは実結果・生成本文・研究統計・Docker・正本を実行/編集していない。
- 下記の古い日付付き状態は履歴。現在の正確な実行/許可境界はこの節、`docs/active_research_plan.md`、正本の最新追記を読む。

## 担当と依存関係

| 担当 | 最初の成果物 | 専有する編集範囲 | 開始条件 |
|---|---|---|---|
| ハーネス実装 | v0.1引継ぎ、既知の不備の修正、検証と未対応一覧 | `research_harness/`、`scripts/run_research_harness.py`、`configs/harness/`、`fixtures/harness/`、`tests/test_harness_*.py`、`docs/research_harness.md`、`docs/harness_implementation_status.md`、`outputs/coordination/harness_status.json` | 即時。SETUP-0020に記録済み |
| 独立レビュー | 凍結ソースに対する根拠付き指摘、実モデル確認の必須項目 | `docs/harness_independent_review.md`、`outputs/coordination/reviewer_status.json`のみ | 即時。凍結スナップショットを読むので実装変更と競合しない |
| Colab/LFM環境 | 固定環境、モデル取得、永続保存、起動直前までのノートブック | `notebooks/lfm_colab_setup.ipynb`、`configs/colab/`、`docs/colab_lfm_setup.md`、`outputs/coordination/colab_status.json` | 即時。SETUP-0019に記録済み。推論は別のEXP待ち |
| 論文用方法・予算設計 | ハーネスの目的・研究固有設計・証拠・限界の詳細、生成予算確認案 | `docs/harness_methods_draft.md`、`docs/generation_budget_protocol_proposal.md`、`outputs/coordination/methods_status.json` | 即時。実装と確認結果を根拠にし、将来機能や提案を採用済みとしない |
| 承認版のColab引渡し | 承認sourceの新bundle、環境identityとの対応、人工gate/復旧検証 | `configs/colab/accepted_handoff/`、`docs/colab_inference_handoff.md`、`outputs/coordination/handoff_status.json` | SETUP-0021。承認source/環境準備の完了後、推論は行わない |
| LFM少数適合確認 | 登録済み8入力のColab実行、証跡回収、completed resume確認 | `notebooks/lfm_EXP0104_run.ipynb`、`configs/colab/registered/EXP-0104/execution/`、`outputs/lfm_compatibility/EXP-0104/`、`outputs/coordination/lfm_smoke_status.json` | DEC-0041/EXP-0104に登録済み。live検査後のみ起動 |

統括が `AGENTS.md`、この表、`docs/active_research_plan.md`、正本研究ログを所有する。各担当は割当済みSETUPの終了・失敗・変更内容を所有するstatusファイルと最終応答へ返す。統括が正本ログへ回収する。担当は正本ログを同時編集したり、独自にEXP IDを採番しない。

## チャットIDとdispatch状態

4担当とも現在の「卒論２」ローカルプロジェクトに作成済み。初回進捗確認では全担当が作業中で、作業完了や実モデル適合確認が済んだ状態ではない。

| チャット名 | thread ID | 初回確認 |
|---|---|---|
| 研究ハーネスの実装を引き継ぐ | `01a181b2-eb93-7953-8247-6b94bc5cd3ca` | 45テストの再確認後、保存・再開と失敗記録を点検中 |
| 研究ハーネスを独立レビュー | `01a181b3-1d7a-7331-8da0-36037604f31e` | 固定16ファイルのhash照合を完了し、生成後の失敗時の証拠保存を確認中 |
| ColabでLFM実行環境を準備 | `01a181b3-674e-75e2-b092-542e806c3644` | 公式情報からthinking/custom codeと固定環境・起動ゲートを検討中 |
| 論文用にハーネスの方法を記録 | `01a181b3-afc3-7f83-8980-3ac6ed690bdf` | 固定ソースとログを確認し、方法節草案・設計台帳・予算案を作成中 |

アプリ側host指定は`local`。この初期状態はdispatch確認時の記録であり、その後の状態は各担当の所有するstatus JSONとチャットの最新応答で確認する。

## 初回成果物回収後の状態

2026-10-28 JST、統括が4担当のstatusと成果物を回収した。

| 担当 | 回収した到達点 | 現在の残作業 |
|---|---|---|
| ハーネス実装 | 再開時adapter情報検証を追加。担当報告47テスト、人工4行の保存・再開が通過 | レビューR1のdecode前token保存、R3の量子化契約を修正し、新しい固定版を用意する継続依頼済み |
| 独立レビュー | 固定45テスト版のR1/P1、R2/P2、条件付きR3/P2を報告 | R2は現行実装で対処された可能性あり。新版はまだ独立承認していない。修正版snapshotを待って再確認 |
| Colab/LFM環境 | ノート・helper・候補pinを作成。認証済みColabでL4割当・base BF16確認、診断sessionは切断済み | isolated依存環境、Drive保存、モデル取得、起動確認が未完了。自動upload経路の制約を受け、通常の別経路で継続依頼済み。実推論は未実施 |
| 論文用方法・予算設計 | 方法節草案、13項目の設計・証拠・限界台帳、生成予算案を完成 | 最終予算・主要指標等は未採用。実装修正や実モデル確認の証拠は後日追記する |

根拠は各所有status JSONと正本ログのSETUP-0019/0020およびDEC-0040の進捗追記。ハーネス完成、Colab専用環境完成、LFM実推論直前という状態にはまだ達していない。

## 修正版・Drive配置後の状態

- ハーネス担当がR1-R3を修正し、現行・固定修正版で70件の人工テスト通過を報告。統括は16ファイルのhash一致を確認し、`outputs/harness_review/SETUP-0020/review_revision/`を独立再レビューへ渡した。新版の独立承認はまだ。
- Colab用ノートと環境専用bundleはユーザーのDriveへ配置済み。次は[ノート](https://drive.google.com/file/d/1DPrpArmY9L73ZXzL8c3zylyt0wzCN32Y/view?usp=drivesdk)をColabで開き、L4選択とセル1-2を実行し、必要な場合に本人がDrive認証する。ブラウザ接続が応答せず、専用依存環境・runtime上のDrive保存・モデル取得は未実施。推論flagはFalseを維持する。
- 環境専用`environment_bundle.zip`はハーネスを含まないため環境準備を先行できる。旧`source_bundle.zip`は47テスト版のため推論へ使わず、修正版の独立承認後に更新・検証する。
- 実LFMのロード・推論は引き続き未実施。最終技術仕様・予算・データ・EXP事前記録は未確定であり、人工テストの成功を実モデル適合確認としない。

## 2026-10-29 確認済みの到達点

| 工程 | 状態と根拠 | 次の作業 |
|---|---|---|
| ハーネス・独立レビュー | SETUP-0020完了。固定16ファイルを照合、独立70人工テストと追加復旧検査。R1/R2はソフトウェア範囲で解消、R3は既知量子化シグナル契約として受理 | 正確な承認7ソースを新bundleへ引き渡す。実モデル適合性は未確認 |
| Colab環境 | SETUP-0019完了。L4/専用Torch2.11.0+cu128/Transformers5.15.0、54依存＋pip26.2.2、21API、Drive保存、固定LFM12ファイル取得を確認。Drive認証待ちは解消済み | GPUは切断済み。新sessionでは保存lockから復元し、推論前に再preflight |
| 推論用引渡し | SETUP-0021を事前記録し、新チャット「承認済みハーネスをColab用に梱包」`01a186b8-17d5-7ce0-8737-97025fc2a512`へdispatch | 旧source_bundleを使わず、新名archive/member/source/環境hashとgate/復旧を人工確認 |
| 科学的な技術確認 | モデル/tokenizer構築・forward/generate・研究課題評価は未実施 | 技術用の課題・条件・thinking・予算等を採用し、正本へEXPを事前記録 |

承認対象manifestは `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20`。環境の成功経路はr1 installから同じvenvでr2 preflight/acquireへ進んだもの。clean再利用ノートのfresh runtime一括実行は未確認。過去の未完了記載は当時の履歴として保持し、この節を現在状態として読む。

## EXP-0104への進行

SETUP-0021のsource-only引渡しは完了。新archiveと登録gateを再照合し、DEC-0041/EXP-0104に技術確認専用4問×2中立履歴条件を登録した。thinking有効、greedy、最大2048新規token/context8192は今回だけの技術設定で、主実験の採用値ではない。凍結入力と手順は `docs/lfm_technical_smoke_EXP-0104.md`。

実行チャット「LFMの少数適合確認を実行」は `01a186d2-97c3-7b23-af98-a8a4c8168004`。設定/データ/正本ログは統括所有で、実行担当は割り当てられた新しいlauncher・出力・statusだけを編集する。17:53:55 JSTにDrive mount操作のブラウザ接続障害でremote preflight前に中断した。モデル/tokenizer構築・生成・completed resumeは未実施。統括は別タブからアクセスを復旧し、18:14 JST時点でsession管理にactive sessionが0件であることを確認した。実行担当がidleの間、統括が変更なしの登録済み手順を引き継ぎ、追加の復旧証拠を`outputs/lfm_compatibility/EXP-0104/coordinator_recovery/`と`outputs/coordination/lfm_smoke_recovery_status.json`へ保存する。元の担当statusは保持する。

方法記録担当への追加依頼は人間が明示許可し、到達・完了を確認済み。70人工テスト受理、別9テストの引渡し、Colab準備の限定的な完了とEXP-0104の技術専用設定を日付付き追記した。実モデル成功は未回収として区別している。

18:25 JST追記: 統括の復旧でも最初のDrive mountセルが121.608秒後に`ValueError: mount failed`で終了した。`prepare/restore/live/run/resume`は未実施、モデル/tokenizerも未構築。失敗ノートをローカル回収し、起動した一時L4を終了、session管理の「アクティブなセッションがありません」を画像保存した。EXP-0104にinterruptedの更新を追加。人間はDrive認証を手動で進めることを選択し、最初のセルだけを実行して引き継ぐ段階。認証完了・新session状態は未確認で、18:22のcleanup確認と区別する。元の実験条件は変更していない。

19:38 JST追記: 人間の手動認証後、固定環境復元155秒・fresh検査を通過し、EXP-0104のモデル/tokenizer構築とCUDA/BF16配置まで実施した。最初の`generate_tokens`で`KeyError: linear_attention`となり、attempt1件、token capture0件、completed0件で失敗。24件のDrive証跡を回収・独立照合済み。内部tracebackが保存されておらず発生フレームは未確定。EXP-0104の再開・再生成はしない。表示/操作障害によりGPU終了を人間へ依頼し、確認待ち。

SETUP-0022で、原因調査・局所的互換処理・完全な失敗traceback/設定来歴の追加を、別の専用担当へ渡す準備を登録した。新担当の所有範囲は`configs/colab/lfm3_compatibility_v1/`、`docs/lfm3_compatibility_fix.md`、`outputs/coordination/lfm_compat_fix_status.json`のみ。変更案を独立したコピー内へ置き、現在の`research_harness/`や凍結sourceには書き込まない。新sourceの独立レビュー後、統括が統合と新EXP登録を判断する。実モデルをこのSETUPで再実行しない。

SETUP-0022実装チャット「LFM3の生成互換性を修正」は`01a1873f-d7df-7ce0-9d4b-6497073a07ae`、host localに作成・dispatch済み。上記3範囲だけを専有し、隔離proposal内のfake検証と新source freezeを担当する。旧実装担当のライブsourceを変更せず、実モデル再実行や独自採番を行わない。

20:43 JST追記: 修正担当がmanifest`76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884`と89人工テスト通過を報告。統括は固定案を新しい独立reviewerへ渡した。レビューの専有範囲は`outputs/harness_review/SETUP-0022/independent/`と`docs/lfm3_compatibility_independent_review.md`のみ。統合・実モデル確認は未実施。ユーザーはPC不在でGPU終了を操作できず、統括の再接続もDebugger unattachedで状態確認/停止に至っていない。GPU停止済みとは記録しない。

2026-10-29 20:51:23 JST追記: SETUP-0022の独立レビューを回収し、統合に限定して完了した。固定manifest76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884、18ファイル/8 runtime source、89人工テストを独立確認。重大な阻害指摘なし。実モデル互換性・旧EXPの原因フレームは未確認。

SETUP-0023を事前記録し、専用チャット「修正版LFMハーネスを再検証用に梱包」(`01a1877f-0099-7ba2-9f63-423eeaecb6c0`、host local)を作成・dispatchした。専有範囲は`configs/colab/lfm3_accepted_handoff_v2/`、`docs/lfm3_colab_handoff_v2.md`、`outputs/coordination/lfm_handoff_v2_status.json`のみ。この新namespaceは従前のColab担当の広い範囲から分離し、旧担当は編集しない。元proposal/accepted/liveは保持し、8-source固定snapshot/bundle、fail-closed gate/controller、未登録時実行拒否のテンプレート、人工検証とhashを返す。新EXP/permitの発行・ブラウザ/GPU操作・native構築や推論は担当範囲外。統括が成果を独立確認してから後続を登録する。

GPU状態は現在不明。ユーザーはPC不在、再接続でもDebugger unattached。statusのgpu_allocated/gpu_disconnectedをnullへ明確化し、過去の割当観測と18:22の旧cleanup証跡を別に保持した。追加推論・新runtime接続はない。

## 独立レビューの基準版

2026-11-02再開時の担当: 内部reviewer `/root/handoff_v2_independent`は`outputs/harness_review/SETUP-0023/independent_20261102/`と`docs/lfm3_handoff_v2_independent_review.md`だけを所有する。旧梱包担当の固定成果をコピーして確認し、元ファイルへ書き込まない。具体的なP2を受けたSETUP-0024の修正担当 `/root/handoff_controller_repair`は`configs/colab/lfm3_accepted_handoff_v3/`、`docs/lfm3_colab_handoff_v3.md`、`outputs/coordination/lfm_handoff_v3_status.json`だけを所有する。v2/proposal/live/旧EXPと研究runtime18ファイルは保持し、監視timeout・実行rootのimport整合性だけを最小修正する。統括が新toolの独立再確認と後続EXP登録を管理する。実行はまだ開始していない。次回技術plan/configの登録待ち案は統括所有の`configs/colab/next_lfm_smoke_preparation/`。

SETUP-0018の最終人工確認 `outputs/harness_fixture/FIXTURE-setup0018-final/manifest.json` が実装ソースのhashを保持している。SETUP-0020の読取り専用基準版は `outputs/harness_review/SETUP-0020/baseline/`、一覧はその `snapshot_manifest.json`。レビューはこの固定版を対象とし、現在の実装への追加確認は対象hashを別に示す。

## 実行開始の条件

Colab環境構築はハーネス完成を待たず進める。実推論は、固定したハーネス・設定・データ、環境事前確認、必要なレビュー修正、正本ログへの新EXP計画が揃ってから開始する。実行途中で上限や精度を変え、同じ出力へ混ぜない。

論文用には、機能が測定のどの問題へ対処するか、対応実装、ソフトウェアで確認した証拠、実モデルで未確認の点を対応づける。ハーネスによりモデルの能力や科学的結論が改善したとは、人工fixtureの成功だけから主張しない。

2026-11-02 01:51:25 JST: 登録後の起動準備を内部担当`/root/colab_launch_preparation`へ並行分担。専有範囲は`configs/colab/next_lfm_smoke_preparation/launcher/`、`docs/lfm_next_launch_preparation.md`のみ。rootが受理済みv3と正本新EXPを固定した後に呼べるbuilder/未実行ノートを準備し、現時点ではpermit発行・採番・Drive/Colab操作・推論をしない。

## 2026-11-02 02:21:50 JST 現在の到達点と停止境界

- SETUP-0023: v2は独立検査24＋89成功でも追加P2の2件を再現し、実行用には不受理。元成果・失敗を保持。
- SETUP-0024: 別v3で両指摘を修正、研究18ファイル/eight source不変。所有32チェックと独立重点8＋追加4等の証拠でsoftware handoff受理。実モデル適合性は未確認。
- 統括がEXP-0106を事前登録し、構造化review照合と両static gateを確認して固定起動ZIP/ノート/permitを作成。候補0105は未登録・未使用。本人の具体的な転送先所有/2ファイル承認後に既存非共有Driveへ配置。
- 実行はParameters/Bootstrapのみ。Google再認証が不応答となりmount failed、モデル前interrupted。復元・live・推論・再開・回収セルは未実行、生成0。保存ノートのsource/実行countを照合し、起動一時GPU削除とactive sessionなしを確認。
- 次の担当は人間のDrive認証だけ。`docs/lfm_technical_smoke_EXP-0106.md`と保存ノートに未実行manual attemptを用意済み。ParametersとBootstrapのみ成功の報告後、統括が同一設定でfresh検査から引き継ぐ。各内部実装・review・launcher担当の完了出力は保存済み。canonical log/ID/本実行は引き続き統括所有。

## 2026-11-03 19:34:20 JST 次の作業の分担

SETUP-0025。GPU/CPU runtimeを起動せず、Drive認証待ちとは独立した作業を進める。`/root/evalplus_scoring_readiness`は`docs/evalplus_scoring_handoff_20261103.md`と`outputs/coordination/next_steps_20261103/evalplus_readiness/`だけを所有し、EXP-0101生成済み出力の採点前read-only準備を担当。`/root/lfm_pilot_next_protocol`は`docs/lfm_pilot_protocol_proposal_20261103.md`と`outputs/coordination/lfm_pilot_proposal_status.json`だけを所有し、未採用の次段階案を担当。統括が実採点の登録と実行可否を判断する。旧source/data/output/shared logは担当が変更しない。

同日追記: 両担当の準備を回収してSETUP-0025完了。統括がローカルDocker起動を妨げたruntime endpointだけを可逆的に退避し、Linux engine・cached固定image・実sourceのfull plus定義を確認した。実データ採点はこのSETUPで行っていない。LFMのDrive認証待ちは継続し、この日Colab runtimeを起動していない。

SETUP-0026の実装担当`/root/evalplus_fullsuite_scorer`は`tools/evalplus_scoring_v02/`と`outputs/coordination/next_steps_20261103/scorer_v02_status.json`のみを所有。元script80を保持して差分・固定manifest・人工10テストを返した。独立レビュー担当`/root/evalplus_scoring_readiness`の追加所有範囲は`outputs/coordination/next_steps_20261103/scorer_v02_review/`と`docs/evalplus_scoring_v02_independent_review.md`だけ。新実装をコピーして確認し、元成果・正本・実データを編集/実行しない。統括は受理後の新採点EXP登録、実行、資源監視、完了/失敗回収を所有する。

SETUP-0026をsoftware範囲で受理・完了し、19:51 JSTにEXP-0107を統括が事前登録して実採点開始。統括の新出力は`outputs/evalplus_code_probe/EXP-0107/`、運用receiptは`outputs/coordination/next_steps_20261103/coordinator/EXP-0107/`。親EXP-0101はread-only。採点中の次工程準備は内部担当`/root/evalplus_analysis_next_handoff`へ分担し、専有は`docs/evalplus_analysis_handoff_20261103.md`と`outputs/coordination/next_steps_20261103/analysis_handoff_status.json`のみ。元の登録済み解析と未採用レビュー案を区別した引継ぎを作り、実データ統計・採点結果閲覧・独自研究判断・正本編集は行わない。

EXP-0107はfirst群のコンテナ結果後にhost cp932ログ復号で失敗。統括が未seal出力・console・receiptとcontainer終了を回収し、UTF8起動だけを変えた新EXP-0108で全14群を再実行している。親・凍結sourceは保持。解析引継ぎは完成し、H/S対比は固定済みだがEvalPlus専用の区間/検定/再標本化等は未指定と確認した。SETUP-0027では同じ内部担当の新専有を`tools/evalplus_contrasts_v01/`と`outputs/coordination/next_steps_20261103/contrast_adapter_status.json`に限定し、元のH/S記述対比だけを人工データで実装する。実スコア読込み・研究統計・推論法やgate判断は担当範囲外。

SETUP-0027の固定4artifactは独立9+3人工検査を通過し、`/root/evalplus_scoring_readiness`がsoftware範囲で受理。追加review専有は`outputs/coordination/next_steps_20261103/contrast_adapter_review/`と`docs/evalplus_contrast_adapter_independent_review.md`のみ。統括はEXP-0108完了後の実データ使用前に正本へ回収し、新しい記述解析EXPを登録する。

EXP-0108の独立完了監査準備は`/root/scoring_output_integrity`へ分担。専有は`outputs/coordination/next_steps_20261103/score_integrity/`のみ。現在の実結果を先に読まず、既定の親hash・3794行/542課題/7条件・14群seal・元結果とCSV/summaryの一致を確認する監査scriptを用意する。統括がdriver完了後に登録済み採点の出力検証として実行する。H/S、推論統計、code実行、独自採番・正本更新は行わない。

20:25 JSTのEXP-0108はHumanEval7群1148行をseal後、MBPP正解参照pickleの512MiB tmpfs容量不足で失敗。完了監査・記述解析は起動していない。旧監査準備はEXP-0108専用として保持する。SETUP-0027は人工9+3検査のsoftware受理として完了。

SETUP-0028の実装は`/root/evalplus_fullsuite_scorer`が`tools/evalplus_scoring_v03/`と`outputs/coordination/next_steps_20261103/cache_recovery/scorer_status.json`のみを所有。`/root/evalplus_analysis_next_handoff`は`tools/evalplus_contrasts_v02/`と同`contrast_status.json`のみで版情報の対応を担当。`/root/evalplus_scoring_readiness`は同`review/`と`docs/evalplus_cache_recovery_independent_review.md`だけで両別版を独立確認。統括はcache lifecycle/source-only probeを確認済みで、正本・新EXP・本実行を所有する。rootcacheだけ新規匿名disk volumeへ変え、MBPP先行・全14群再実行とする。旧source/旧7sealは保持し、新しいrunへ黙って流用しない。

20:36 JST: 独立12+9+6検査と固定16artifactを受理しSETUP-0028完了。統括がEXP-0109を登録し、v03の全14群を起動した。`/root/scoring_output_integrity`の新専有は`outputs/coordination/next_steps_20261103/score_integrity_v03/`のみ。旧108専用監査は未実行の固定履歴として残し、新109専用にsource/version/resource/order/probeの対応を準備する。実結果は完了前に読まず、統括がdriver成功後にのみ監査を実行する。

EXP-0109はdisk cache保存後にMBPP73/378進捗で2GiB cgroup OOMとなり失敗。0seal、container/volume終了確認済み。109専用監査も未実行の固定準備として保持する。

SETUP-0029: `/root/evalplus_fullsuite_scorer`は`tools/evalplus_scoring_v04/`と`outputs/coordination/next_steps_20261103/memory_recovery/scorer_status.json`のみ、`/root/evalplus_analysis_next_handoff`は`tools/evalplus_contrasts_v03/`と同`contrast_status.json`のみ、`/root/evalplus_scoring_readiness`は同`review/`と`docs/evalplus_memory_recovery_independent_review.md`のみを所有する。rootは実imageの関数guard4GiB・VMavailable容量をsource-onlyで確認し、最初の外側container設定8gを選定。必須CLIの8g/12gをDocker/manifestへ同じ値で渡し、変更resumeを拒否する。12gは新しい登録後の容量fallbackだけで、動的に増やさない。モデル・科学的対比・関数guard・CPU2は変更しない。

## EXP-0111完了統括の専任引継ぎ（2026-11-03）

- チャット「EvalPlus採点を完了し結果を監査」: `01a1a17d-cd95-7b32-8254-2ec18e4cd60f`、host `local`、同じ卒論２プロジェクト。DEC-0040の明示的作成許可に基づく。重複した採点driverは起動しない。
- 引継ぎ: `outputs/coordination/next_steps_20261103/coordinator/scoring_completion_handoff.md`、ready JSONで担当移譲を確定。旧統括は移譲後の共有文書編集を止める。既存research.pyのrun_status terminal/PID終了後に、新統括だけがID・正本書込みを再開する。
- 所有範囲: 完了後の正本/current plan/task board/coordinator status更新、新しい監査・記述解析receipt。元raw/旧結果/frozen codeはread-only。内部workersは人工実装・独立レビューだけで正本を編集しない。
- 完了条件: 3794行/542課題/126seal/14台帳の監査受理、別登録の元H/S記述集計、OneDrive復帰の確認と記録。または実際の停止理由・部分出力・cleanup/復帰を明示して報告。新CI/pvalue/gate採用・LFM認証操作は行わない。

## SETUP-0034 新しいLFM実機引渡しの準備（2026-11-04）

- 旧完了統括の返却receiptを確認し、元統括 `01a18135-90af-7140-89ea-3499167e01fd` がID・正本・共有計画を再所有。旧完了チャットは以後書き込まない。
- 内部実装 `/root/colab_launch_preparation`: `configs/colab/lfm3_accepted_handoff_v4/`、専用doc/status。7source＋固定wheel live検査、承認済runtimeの正確な別梱包、deadline/durable/recovery契約維持。
- 内部builder `/root/colab_research_workflow`: `configs/colab/next_lfm_rope_smoke_preparation/`、専用doc/status。未登録時permit0、事前登録＋独立受理後のみfinalize、8入力条件不変。
- 独立reviewは別内部担当へ固定snapshotを渡し、`outputs/harness_review/SETUP-0034/`と専用reviewdocのみ所有させる。ID/logへのworker同時書込は禁止。
- 完了基準: offline人工検査と独立受理、旧版不変、source/tool/data/config/permitの来歴と再開拒否を確認。本段階で実モデル/GPU/remote実行はしない。受理後の新EXP登録・本実行は統括所有。
