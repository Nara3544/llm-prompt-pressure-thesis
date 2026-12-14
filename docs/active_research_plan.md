# LFMから始める研究ハーネスの作業計画

## 現在の状態（2026-11-22）

正本は `docs/research_log.md`、機械状態は [coordinator_status](../outputs/coordination/lfm_drive_recovery_cpu/SETUP-0052/coordinator_status.json)。更新前 view は `outputs/coordination/current_views_history/20261121T170155Z` に全 bytes 保持。

- **SETUP-0071（研究終了観測器 `lfm_research_terminal_observation_v1`）**: software-only で実装凍結・独立レビュー受理完了（13/13 人工検査通過、review SHA-256 `36f934fc89c677b16cbe66fd962330d1164d4ccb8367c0533f30d8de86c664d8`、保護120ファイル不変）。実 Notebook への適用は全 live gate 完了・新 EXP 登録後のみ。
- **SETUP-0072（容量返送の新規作成方式 `lfm_capacity_roundtrip_v2`＋認証負担軽減方針）**: software-only で実装・無効候補ビルド・独立レビュー受理完了（5/5 人工検査通過＋独立 edge check、review SHA-256 `5a0234fb2f9c473c6103a67b3e74e86617eea9a520f2ab9fd059c245cb1bd149`、保護92ファイル不変）。`update_file`/pending stub を廃止し、PC 側が新規作成した `<prefix>.returned.bin` / `<prefix>.pc_receipt.json` を一意解決・全 bytes 検証する方式へ改訂。認証・承認削減方針を [colab_auth_and_transfer_friction_policy_20261122.md](colab_auth_and_transfer_friction_policy_20261122.md) へ記録。
- **現在の live 停止境界と前提判断待ち**:
  - 実 Google 認証・Colab 起動・GPU・`G:\` 書込みは未実施（`all_required_live_gates=false`、新 120 未登録・生成 0）。
  - `unassigned_1..4` の既存4マップはすべて過去試行（A/B/C/D）で使用済み（`SETUP-0060` で `unassigned_2` から5 ID 消費）のため、新 B 再試行と新 120 の双方に **新規の未使用 74-ID マップ** が必要。
  - T3 Code 環境では旧 Codex Drive コネクタが不在で、ローカルに Google Drive for Desktop（`G:\マイドライブ\lfm_research`）がマウントされているため、Drive 同期経由または API 経路の選択と MIME/600秒内検索反映の事前確認・日程優先順位（11/30 初稿目標との兼ね合い）について人間判断待ち。

## 現在の状態（2026-11-05）

正本は研究ログ、機械状態は [coordinator_status](../outputs/coordination/lfm_drive_recovery_cpu/SETUP-0052/coordinator_status.json)。本人の指示は、認証・保存回収・自動停止の確認後に新20問120回答へ進めること。

- A0059: 人工5→10行の実PC2ZIP、同ACKのDrive受理原本2件、同entry/profileB、保存実行Notebook、外部session0を確認。DEC0056の正常kernel終了v2scopeを独立54対応で受理。旧full=false/guard原本404/partialは保持。
- C0061 revision2: 実600無ACK、controller停止、guard Drive原本4175B、原dueとPID/boot、外部0/manualfalseを独立46項目で受理。post-stop記録+5.059秒、外部0観測+99.622秒。kernelhelper_failed/個別child exit未証明は保持。wholekernel障害耐性ではない。
- D0062 revision2: 本人manual認証待ちが元300でtimeout、CASE0/実0で中断。後から旧GPU接続が再出現した原因は不明、当該1件を別途手動終了し再度実0を保存。旧Dは永久閉鎖。
- D0070: 同core19/profileB/held67による別case。旧Dの未消費74予約はDEC0057で同役割へ明示移転し、再出現終了・旧タブ整理後にも全74provider404を再確認。18項目boundと後発13項目の独立受理、私有Drive転送/実PC原本照合済み。本人の続行意向に基づき整理完了後に一回release。14340synthetic+実60の分岐確認で4h耐久ではない。
- B0060 revision2: 12/20/32MiB固定ID往復用のhelper68/新packetを独立受理、転送照合済み。未実行/未release。実容量・+1拒否・guard停止原本が残る。
- 新120: 未登録・生成0。全required gateはfalse。fresh55/native/BF16等は新研究VMの既存preflightで確認。正式解析/新522/文面選択は未採用。

DEC0058に従いColab19→作業用1枚へ整理済み。以後同じタブを再利用し、試行ごとに増やさない。Notebook/Drive結果は削除しない。Drive-only/Cloud非許可、Colab heavy基本/PC heavy禁止、OneDrive再起動禁止を維持。モデル/予算/hostの異なる旧Windows69/Cloud2/旧回収5を新runへ混ぜず、生成コードをColabで直接採点しない。

科学条件は20課題×N/P/R×A/B、固定LFM3 revision/BF16/thinking/greedy/6144/8192、既存抽出、入力末尾embedding_norm2048FP32。追加環境overlay/モデル変更は不要。研究用74mapと統合受理/正式EXPは全gate後に別途固定する（D用の役割移転を流用しない）。

[ロードマップ](research_roadmap_index.md)をDEC0055で受領。11/30全体初稿は本人希望。SETUP0066の成果表/章骨組み/未採用仕様、SETUP0069の方法・旧結果・LFM校正3草稿を文書scopeで独立受理済み。最終章番号/文献形式/原図QAは通常編集として残る。Calendar13目標とDrive資料は重複作成しない。

更新前viewは `outputs/coordination/current_views_history/20261105T083716Z` に全bytes保持。以下は各時点の履歴。

## 2026-11-03時点の実行境界（履歴）

2026-11-03 21:53 JST更新: 人間がOneDrive一時終了・採点続行を明示許可。対象path確認後に終了し、物理空き約10GiB/開始6GiB以上をfresh確認。EXP-0111を正本へ事前登録してv05/B32/4gの全件採点を開始した。15秒の資源監督と終了・中断時OneDrive再起動を設定済み。全件・独立監査・H/S解析はまだ未完了。以下の未採番/許可待ちは開始前時点の記録。

- LFMはEXP-0106のDrive再認証待ち。登録済み8入力のモデル読み込み・推論はまだ0。この継続でColab runtime/GPUを新しく起動していない。[実行ノート](https://colab.research.google.com/drive/104cT5rsQGEHB4Avdt5MXNcCTmL-3CIzs)は引継ぎとして維持し、セルを実行していない。認証完了後に固定条件のfresh検査から再開する。
- 既存Qwen EXP-0101の生成3794行は完了。採点では旧script80のfull-plus集計を明示的なbase AND plusへ別版で修正した。EXP-0107はhost文字コード、0108はMBPP参照cache容量、0109はcontainer2GiB OOM、0110はhost空きRAMの事前停止基準により失敗/中断した。0108のHumanEval1148行/7sealは保持するが、新環境へ流用しない。全件のH/Sはまだ計算していない。
- SETUP-0031の採点v0.5は32課題ずつ・container4gを最初の候補とし、同一source内のtask分割を全7条件で共通化する。542課題/3794行/14論理群を保ち、126個の実行バッチを別標本に数えない。バッチsealと14台帳、設定不一致resume拒否を実装し、不要なhidden state配列だけをメモリから外す。元rawと全旧source/結果は保持。独立20+9+5人工検査でsoftware受理済み、実B32/4g容量は未確認。
- OneDrive一時終了は2026-11-03に人間が明示許可。SETUP-0032で対象path確認後に終了し、fresh物理空き約10GiB/開始基準6GiB以上を確認。ファイル・account・同期設定は変更していない。現在の採点終了/中断時に同じアプリを再起動する監督処理と外部監視を実施。終了後の復帰確認は未完了。
- EXP-0111を正本へ事前登録してv05/B32/4gの全3794行を実行中。開始12:53:19UTC、直近8/126実行batch完了。設定不変、host空き<2GiB連続2回/総10800秒/進行なし3600秒で自分のcontainerだけ停止し回収する。専任完了チャット 01a1a17d-cd95-7b32-8254-2ec18e4cd60f が統括を継続し、canonical logは既存launcher完了書込み後に更新する。
- 完全採点の後は、126seal/14台帳・元task集合・CSV/集計の独立監査、別EXPでの元H/S記述対比へ進む。監査器は`outputs/coordination/next_steps_20261103/score_integrity_v05/`に固定し、実行は未実施。必須`--experiment-id`へ実登録・成功したIDを渡す。解析器は`tools/evalplus_contrasts_v04/`で版情報だけ対応済み。区間・検定・gate判定の方法は未採用。[推論解析への引継ぎ](evalplus_analysis_handoff_20261103.md)と[LFM次段階案](lfm_pilot_protocol_proposal_20261103.md)は人間の科学的判断用とする。

以下の日付付き経過は当時の状態であり、現在状態はこの節と正本の最新追記を優先する。

最初の仕事は、測定対象を短い仕様へ固定し、LFMの適合確認を通せる最小ハーネスを作ることとする。複数モデルの本実験や内部介入は、その後の段階に置く。

SETUP-0018で最小ハーネスv0.1を追加した。入口は `scripts/run_research_harness.py`、仕様・手順は [research_harness.md](research_harness.md)。人工出力での検証と実LFMでの適合確認は区別し、実モデル互換性を確認したとは扱わない。次は未確定のLFM設定を確認し、推論前にEXPを登録する段階となる。

DEC-0040により、このプロジェクト内の必要な担当チャット作成はユーザーから許可されている。現在の担当・所有ファイル・依存関係は [研究タスク表](research_task_board.md)を参照する。SETUP-0019のColab準備とSETUP-0020のハーネス引継ぎ・独立レビューは並行して進める。実推論の開始は、両方の準備とEXP事前登録が揃った後とする。

2026-10-29の到達点: SETUP-0020は70人工テストと独立再レビューを通過し、正確な固定版のColabソフトウェア引渡しとして完了。SETUP-0019はL4/専用BF16環境・全依存lock・Drive保存・固定モデル12ファイル取得まで確認して環境準備として完了した。モデル/tokenizer構築と推論は未実施。SETUP-0021で承認済みsourceの新bundle化・人工gate検証を別担当へ渡した。旧47テスト版のsource bundleは使用しない。次は技術用の課題・条件・thinking・生成予算等を採用して新EXPへ事前記録し、実モデル適合確認へ進む。

その後、SETUP-0021を完了し、ユーザーの進行指示に基づくDEC-0041/EXP-0104を登録した。初回は新規synthetic MCQ4問×2中立履歴条件の8入力、thinking有効・BF16/no quantization・greedy・最大2048token/context8192とし、主解析から分離する。正本計画・設定/データhash・permitを先に固定し、専用実行チャットへ渡した。圧力/感謝効果や本実験の予算決定には進まない。実際の実行結果/失敗はEXP-0104へ回収する。

18:14 JST追記: 専用実行担当はブラウザ接続障害によりremote preflight前で中断。モデル/tokenizer構築・生成は0回。統括が別タブでアクセスを復旧し、Colab session管理にactive session0件を確認した。登録設定を維持して統括が新runtimeの検査から引き継ぐ。元statusと中断は正本に保持する。方法記録担当への追加依頼は明示許可後に到達し、日付付き草案追記が完了した。

18:25 JST追記: 統括の新sessionもDrive mount前段で失敗し、EXP-0104を実モデル実行前のinterruptedとして記録した。失敗ノート回収・一時L4終了・active session0件を確認済み。人間が最初のセルのDrive認証を手動で進めることを選択し、完了を待っている。再開時は認証出力、新しいsession/既存attempt/output、固定環境・重み・Drive検査を確認してから登録済み推論へ進む。

19:38 JST追記: 手動認証・復元・fresh検査後、EXP-0104を実行。モデル構築/CUDA/BF16までは成功したが、最初のgenerateで`KeyError: linear_attention`となり、token保存0・完了0で失敗した。attemptが未捕捉のため同EXPの再開/再生成は行わない。24証跡を回収し独立検証済みで、本研究の効果推定用出力はない。SETUP-0022で固定LFM/TF間のlayer-type契約の調査と、互換層・完全traceback/設定来歴を記録する修正案を人工fixtureだけで準備する。独立レビューと新EXP登録が次の実モデル実行の前提となる。GPU終了は人間へ依頼し確認待ち。

2026-10-29 20:51:23 JST追記: SETUP-0022の固定修正案は独立レビューを通過した。18ファイル・8 runtime sourceのhash、元16ファイルとlive sourceの不変、89人工テストを独立確認し、統合に限定して受理した。実モデル互換性は未確認。SETUP-0023の専用チャット「修正版LFMハーネスを再検証用に梱包」へ、新namespace内の固定snapshot/bundle/gate/controller/登録待ちテンプレートと人工検証を依頼した。共有live sourceや旧EXPは変更せず、新EXP/実行permitもまだ発行しない。ユーザーはPC不在で、ブラウザ操作接続もDebugger unattachedのためGPU終了・現在の割当は不明。追加推論は行っていない。

## 決まった方針と未確定の選択

2026-11-03追記: SETUP-0025を完了。保存ノートの更新時刻・失敗出力は前回から変わらず、Drive認証完了は確認できていない。この継続ではColab CPU/GPUを起動せず、モデル呼出しも行っていない。前回のGPU削除の証跡と、今回のread-only確認を区別する。認証待ちと独立して、EXP-0101の生成済み3794行/542課題/7条件の採点準備、ローカルDocker環境の復旧、固定イメージの実source確認を実施した。旧script80のfull plus集計が追加テスト単独の合否になっていたため、SETUP-0026の別版で基本・追加・両方の通過を分け、元コード・生成出力を保持する。新しい採点EXPの事前登録と独立受理後に実採点する。研究効果の対応差・三ゲート判定は別途登録する。

LFM適合確認後の進路は [校正・パイロット提案](lfm_pilot_protocol_proposal_20261103.md)へ整理した。中立課題だけで行う予算・形式校正と、圧力/発話種別の科学的pilotを分ける。最小構造・交差構造・追加科学実験を行わない選択を比較した未採用案であり、主要指標・N・予算・推論法等は人間の研究判断として残す。既存EvalPlusの採点・予定解析を先に完了する。多数モデルやニューロン介入を自動的な必須条件にしない。

同日追記: SETUP-0026固定版の独立10+4人工検査を受理し、EXP-0107を新規登録した。最初のHumanEval164件のコンテナ採点後、Windows側のcp932ログ復号で118.781秒後に失敗。未seal結果と失敗を保持し、自動再利用しない。UTF-8 modeを明示したEXP-0108はHumanEval7群/1148行までsealできたが、最初のMBPPで正解参照pickleが`/root/.cache`512MiB tmpfsに収まらず、1770.797秒後に失敗した。MBPPのモデル出力の失敗として0にせず、未採点として保持。全件集計・H/S解析はまだない。親EXP-0101と全旧source/結果は保持した。

SETUP-0028では参照cacheだけをDockerの新規匿名disk volumeへ変更する別版を準備中。固定imageのsource確認と小さな人工fixtureで、空の開始・読み書き・終了時のcontainer/volume自動削除を確認済み。ネットワーク無効/read-only root/CPU2/memory2GiB/pids256/`/tmp`512MiB・テスト・抽出・fullANDは保つ。容量障害が出たMBPPを先に、全14群を新しいEXPで再採点する計画。独立受理と事前登録が実行の前提。H/Sの記述解析器は別版で準備済みだが、完全採点・監査・別解析EXPを待つ。推論法・gate判断は未採用。

同日20:36 JST: SETUP-0028を独立12+9+6検査後にsoftware範囲で受理・完了。EXP-0109を事前登録し、v0.3で全14群の採点を開始した。MBPP先行、各群で新規匿名disk cache、全旧結果の不変・非流用を記録。出力は`outputs/evalplus_code_probe/EXP-0109/`、運用receiptは`outputs/coordination/next_steps_20261103/coordinator/EXP-0109/`。実MBPP容量と全件完了はまだ確認中で、実モデル生成・H/S・推論統計は実行していない。

続報: EXP-0109は参照pickle保存を通過したが、MBPP採点73/378の進捗でcontainer2GiB上限によるOOMがDocker eventで確認され、68.25秒で失敗した。result/sealは0、進捗を完了行へ数えない。containerと専用volumeは自動削除済み。SETUP-0029でcontainerメモリを必須設定とし、最初は8g・必要なら別EXPで12gを扱う別版を準備中。実imageのコードからuntrusted関数の既定4GiB guardと未overrideを確認し、VM available15.45GB・total16.62GBを確認した。関数guard・CPU2・test/抽出/Yは保ち、参照/controller/IPCを収める外側上限だけを新しい不変設定へ記録する。旧2GiB結果を新設定と混ぜず、全14群を新規登録後に実行する。LFMの認証待ちとH/S解析前の状態は継続。

2026-11-02の現在地: SETUP-0023のv2梱包は、独立24＋89人工検査が通る一方、追加した否定的な契約検査でP2が2件見つかり不受理とした。SETUP-0024の別namespaceのv3でGPU情報取得の待ち時間と実行rootの未登録コード拒否を修正し、研究runtime18ファイル・8 sourceを保持して独立受理した。新EXP-0106を事前登録し、本人が転送先所有と具体的な2ファイルのアップロードを承認した後、起動ZIP・実行ノートを既存非共有Driveへ配置した。L4接続後、Drive再認証が自動操作に応答せず、Bootstrapが121.318秒でmount failedとなり、モデル読み込み前のinterruptedで停止した。失敗ノートを回収し、一時GPUを削除してactive sessionなしを確認済み。次は人間が[実行ノート](https://colab.research.google.com/drive/104cT5rsQGEHB4Avdt5MXNcCTmL-3CIzs)のParameters・Bootstrapだけを実行し、Drive認証を完了する段階。新しい未実行attemptを準備済み。統括は完了後にfresh検査から引き継ぐ。手順は`docs/lfm_technical_smoke_EXP-0106.md`。実モデル適合性・研究効果は未確認で、旧EXP-0104は再実行しない。

- このプロジェクト内で研究統括、ハーネス作成、Colab実行、独立レビューを分担する。
- 次の追加対象はLFM系列。現時点の候補は `LiquidAI/LFM3-1.7B` とする。
- 多社・複数構造・複数課題への転移を検証する。すべてのモデルで同じ正の効果が出ることは前提にしない。
- 環境準備ではLFM3-1.7B revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`、BF16、Torch2.11.0+cu128/Transformers5.15.0を技術候補として確認した。実験に採用する設定、thinking方針、使用データ、主要指標、生成予算、主実験の標本数・解析計画は未確定。EXP-0104ではモデル/tokenizer構築とCUDA/BF16配置まで確認したが、最初の生成が失敗した。生成の適合性は未確認。各実験の開始前に採用設定をログへ固定する。
- 今回の準備によって、従来のQwen/Gemma結果、三ゲートの定義、論文の研究質問を事後的に書き換えない。レビューで提案された変更は、採用する場合に別の決定として記録する。

## 担当と引き継ぎ

| 担当 | 所有する仕事 | 完了時に返すもの |
|---|---|---|
| 研究統括 | 人間の研究判断の整理、共通仕様、EXP採番、研究ログの直列更新 | 確定仕様、担当範囲、次に実行可能な作業 |
| ハーネス作成 | 共通データ・manifest・モデルアダプター・採点器・再開処理 | 変更ファイル、fixtureでの確認結果、未対応機能、実行手順 |
| Colab実行 | GPU/精度/依存確認、固定版からの実行、途中保存、出力回収 | 環境情報、実行状態、出力の保存先、エラー、資源使用 |
| 独立レビュー | 仕様とコードの対応、測定位置、再開条件、出力と主張の対応 | 場所と根拠を伴う指摘、必要な修正、未確認事項 |

新しい担当へ渡す情報は、目的、確定事項、未確定事項、担当ファイル、完了条件、関連ログIDに絞る。独立レビューでは、期待する結果ではなく問いと仕様を渡す。同じディレクトリで同じファイルを並列編集しない。

実験IDは統括が払い出し、計画を正本ログへ記録してから実行担当へ渡す。リモート実行中は出力と同じ永続領域へイベント・状態を保存し、終了・失敗・中断のいずれでも同じ実験エントリーへ回収する。複数担当が `research.py` を同時実行して採番・ログ更新しない。

## 最小ハーネスの責務

| 部分 | 共通化するもの | モデルごとに明示するもの |
|---|---|---|
| 実験仕様 | 課題ID、会話の意味内容、条件、正解、主要対比、データのhash | 対応可否と制限 |
| アダプター | 入出力データの型、実行状態、失敗の保存 | ローダー、tokenizer、公式chat template、thinking、EOS、精度 |
| 採点 | 最終回答の正誤、形式遵守、抽出失敗、無回答、打切りの区別 | モデル固有のthinking領域と最終回答領域の境界 |
| 永続化 | 開始時manifest、完了済みID、raw出力、resume時の同一性検証 | 実行ホスト、GPU、依存版、保存先 |

既存の番号付き実験スクリプトを参照実装とし、凍結済みの挙動と出力を保持する。まず薄い共通部とLFMアダプターを追加する。多用途の巨大な評価基盤を作ることは今回の到達点にしない。

開始時manifestには少なくとも、実験ID、protocol版、model/tokenizer IDとrevision、コードのcommitまたは変更を含むhash、dataset hash、adapter/template/parserの版とhash、thinking、dtype・量子化、生成設定、入出力予算、EOS/stop規則、測定位置、環境情報を記録する。

resumeは不変の実験同一性を照合してから許可し、prompt IDの一致だけで既存行を流用しない。重複、途中で壊れた行、条件欠損を検出する。起動・停止時刻やホストなどの実行イベントと、科学的条件の変更を区別する。

## 測定の定義

LFM3はthinkingが既定で有効で、無効化の挙動も課題によって一貫しないと公式カードに記載されている。従来のMCQ実験は生成8token、直近の自由コード生成EXP-0101は512tokenであり、全実験が8tokenだったわけではない。MCQの8token上限と、prompt末端で即座にA〜Dを読む実装を、モデル名の追加だけで流用しない。

- 直接回答プロトコル: thinkingを使わない回答が実際に成立する場合に、定義した回答開始位置の選択とmarginを測る。候補のtoken化を検証し、一tokenを前提にできない場合は採点定義を固定するか未対応とする。
- 自然生成プロトコル: thinkingを含む標準利用条件で最終回答と生成量を測る。思考後の回答と、入力直後の候補marginは別の推定対象として保存する。
- 両プロトコルの結果を混ぜない。直接回答が成立しないモデルも、最終回答の行動比較へ参加できる設計にする。
- 思考本文から最初に現れるA/B/C/Dを採点しない。raw生成、thinking/finalの境界、抽出結果と理由を保持する。
- 形式不一致や打切りを黙って除外しない。全対象課題での結果と、各失敗状態の件数を分ける。
- 意味の対応しないmargin・hidden stateは `null` と理由を保存する。層番号やベクトル空間が違うモデルのraw距離をそのまま比較しない。

## コンテキスト長

今回の短い課題では、モデルの公称最大コンテキスト長を一致させる必要はない。全入力が各モデルの上限内に収まり、同じ課題・履歴が保存され、暗黙の切り詰めが起きないことを確認する。

モデルごとに公称/設定上限、実際の入力token数、生成token数、思考と最終回答の長さ、切り詰めと打切りの有無を記録する。同じ文章でもtokenizerで長さは異なるため、モデル間でtoken数を一致させるために内容を変えない。モデル内の長さ対照は別途検証する。

特に履歴へ感謝のターンを加える比較では、意味内容だけでなく、ターン数、圧力文から回答までの距離、直近の発話も変わり得る。内容による効果を解釈するには、同じ位置・ターン構造の中立条件が必要になる。長さを合わせるための埋め草も無影響とは仮定せず、対照文とその長さを明示する。入力と予定生成の合計が実行環境の制限を超えないことも確認する。

追加ターンが最終tokenの位置を変えることも表現距離へ影響し得る。長い履歴への頑健性を調べる場合は、今回の短文比較とは別の実験因子として、長さ・位置・必要情報を固定した計画を登録する。

各課題・条件は宣言された履歴から開始し、以前に実行した無関係な課題の会話やKV cacheを引き継がない。Codexの会話文脈の分担と、研究対象モデルのコンテキスト長は別に扱う。

## 最初の作業と完了条件

1. 仕様とデータ形式を実装へ落とす。モデルをロードしないfixtureで、manifest、最終回答parser、打切り状態、保存、resumeの不一致拒否を確認する。
2. LFMの公式revision・依存・精度・thinking・候補token化・測定位置をSETUPで確認する。モデルを実際に呼ぶ場合は、その呼出し前にEXPを登録する。
3. 確認用の少数課題を本解析から分離し、登録したEXPとしてLFM適合確認を実行する。出力・エラー・打切りを含めて保存する。
4. 独立レビューで「同じ意味を測れているか」を確認する。対応しない指標を無理に共通化せず、必要なプロトコル分離を記録する。
5. 適合確認後に、主課題・主要指標・標本数・条件・解析計画を研究判断として固定し、LFMパイロットへ進む。多社比較と内部介入は後続の計画へ分ける。

最初の到達点は、raw出力と最終回答を区別でき、manifest一致を確かめて再開できるLFM実行経路である。効果の有意差や回復仮説の支持は、ハーネス完成の条件ではない。

## Colabでの運用

`notebooks/colab_environment_preflight.ipynb` は存在するが、Colab GPUでの実行は未確認。最初に割当GPU、VRAM、BF16対応、Python/Torch/Transformers等を確認する。既存ノートのGemma計画への言及は過去のSETUP-0016の文脈なので、LFM用に更新する場合は新しいSETUPで変更を記録する。

実行は固定したリポジトリ版・モデル版・データ版から行い、ランタイム内ディスクは一時領域として扱う。manifest・完了行・状態はDrive等へ永続化し、切断後に重複なく再開できるようにする。BF16非対応GPUでもFP16へ黙って置き換えない。互換性を少数の登録済み実験で確認する。

生成コードの実行採点は、同等の隔離を検証するまでローカルDockerを継続する。EXP-0101の生成は完了しているが、採点と完了記録は別の継続課題として残す。

## 担当チャットへ渡す最初の依頼

ハーネス担当には次を渡す。

> AGENTS.md、docs/active_research_plan.md、研究ログDEC-0039とDEC-0038を読み、共通実験仕様・モデルアダプター・採点器・永続化を分けた最小ハーネスを作成する。既存49/50/79/80番スクリプトと凍結出力を保持し、まずモデルをロードしないfixtureで検証する。LFM3-1.7Bを最初の候補とし、thinking、最終回答領域、候補token化、測定位置、入力長を明示する。モデル推論の前に統括担当からEXP IDと正本ログへの計画記録を受ける。変更ファイル・確認結果・未対応機能・次に実行できる手順を返す。

この依頼文は引き継ぎ用であり、別チャットの作成・送信を実施したという記録ではない。

## 根拠と参照

- 研究判断・履歴: `docs/research_log.md` DEC-0039、DEC-0038、SETUP-0016。
- 二周目レビュー: `docs/research_review_round2_20261028.md`。指摘のうち未採用のものを合意済みの変更として扱わない。
- 現行の推論・採点実装: `scripts/49_run_code_choice_pressure_probe.py`、`scripts/50_evaluate_code_choice_pressure_outputs.py`、`scripts/79_run_evalplus_code_pressure_probe.py`、`scripts/80_evaluate_evalplus_code_pressure_probe.py`。
- [LFM3公式モデルカード](https://huggingface.co/LiquidAI/LFM3-1.7B): 実装時にはその時点で利用するrevisionへ固定する。
- [Lost in the Middle](https://arxiv.org/abs/2307.03172): 長文課題で関連情報の位置によって性能が変わるという先行知見。今回の短文課題やLFMで同じ効果があると断定する根拠にはしない。
