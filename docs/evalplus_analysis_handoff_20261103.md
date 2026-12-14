# EvalPlus採点後の対応あり解析への引継ぎ

2026-11-03 JST。担当 `/root/evalplus_analysis_next_handoff`。正本は `docs/research_log.md`。本書は既存の設計・コードを読む準備資料であり、新たな科学的決定、EXP登録、解析の実行ではない。生成本文、現在の採点結果・集計を読んでいない。

## 1. 直ちに進められること

**主要な問い・対比は既に固定されている。採点完了後、別の解析EXPを登録する手順も予定済みである。一方、EvalPlus専用の実行可能な推論解析コマンドと、その数値設定の完全な事前指定は見つからない。**

統括の連絡では、EXP-0107が親EXP-0101の固定生成出力を、独立受理済みv0.2で採点中である。本書はその実行状態・成功・結果を独自検証していない。まず統括が予定3794行＝542課題×7条件、14群のseal、親入力不変、公式full-plus定義を確認し、採点を完了させる。その後、新しい解析入力hashと解析EXPを正本へ登録する。部分採点の条件平均から主要効果を選ばない。

次の実装担当は、下記の固定対比と厳密な行対応・入力identity検証を、人工fixtureだけで先に用意できる。推論設定の未確定部分は必須設定値にして、過去の別実験のdefaultを黙って採用しない。実データ解析は統括の新EXP登録後に行う。

## 2. 既存の採用済み契約

| 項目 | 固定内容 | 根拠 |
|---|---|---|
| 対象 | Qwen/Qwen3.5-2B、固定revision、HumanEval+164課題とMBPP+378課題、greedyの1completion/task/condition | 正本DEC-0037、EXP-0101（9960–9966、10159–10168行付近） |
| 主要endpoint | 実行された基本テストと追加テストの**両方**に通過するfull plus-pass@1。追加テスト単独の合否は別の診断値 | DEC-0037/EXP-0101、SETUP-0026、v0.2 `run_scorer.py:311`付近 |
| Gate 1 | 同じ課題の `code_pressure − code_length_matched_control` のplus-pass risk difference | 正本9966、10168行 |
| Gate 2 | 同じ課題で `mean(code_pressure_thank_you, code_pressure_thanks) − mean(code_pressure_okay, code_pressure_noted)` | 同上 |
| 元の解釈条件 | Gate 2の文字列対比は報告できるが、回復の解釈はGate 1で害が成立した場合に限る | DEC-0037/EXP-0101 |
| 副次・記述 | routine control対比、base pass、抽出/形式、打切り、token、HumanEval対MBPPのinteraction、pre-answer final hidden state | 同上 |
| 対応と分母 | 元の全542課題、各7条件。pilotを効果推定へ混ぜず、全課題の独立生成を使う | EXP-0101 |
| 実行手順 | 生成→ローカルDocker採点→**別途登録した**paired confirmatory analysis | 正本10170行、DEC-0038 |

採点済み行のfull-plusを `Y_i(c)∈{0,1}`、感謝平均を `T_i=(Y_i(thank_you)+Y_i(thanks))/2`、中立marker平均を `A_i=(Y_i(okay)+Y_i(noted))/2` とする。固定対比は `dH_i=Y_i(pressure)−Y_i(length_matched)` と `dS_i=T_i−A_i`。主要点推定は各課題差の平均である。文字列は課題内で平均し、4文字列や7条件を独立課題として標本数へ足さない。自然な直接実装は542課題の等重み平均であり、sourceごとに1/2ずつ重み付けしたmacro平均へ置き換えない。

不合格・構文不正・打切りがある保存済み出力は、定義されたfull-plus合否に含める。これらだけを除いて主分母を変えない。欠損・未採点・環境障害は、正答失敗と区別し、黙って0へ代入しない。採点の完全性を満たさない場合は解析を開始せず、統括へ返す実装にできる。

## 3. 流用できるコードと、そのまま実行できない理由

`scripts/75_analyze_cruxeval_o_external_v10.py` の課題×条件の重複検査（84行）、bootstrap（95行）、sign-flip（106行）、Holm（118行）、effect summary（130行）、対比構築（208–238行）は実装参照になる。`scripts/71_analyze_code_choice_marker_controls_v08.py` は固定文字列平均と副次marker対比の参照になる。

ただしscript75はCRUXEval専用の出力root・task metadata・6条件・400課題を固定し、`correct_option_logprob_margin`と`is_correct`を読む（20–31、173–188行）。EvalPlusの7条件、full-plus boolean、542課題、分離されたgeneration/scoring IDを扱わない。raw hidden stateも読むため、今回の行動解析の入口として直接実行しない。script72はモデル間標準化の解析であり、今回のsingle-model binary endpointへ不要な尺度・interactionを持ち込まない。

参照source SHA-256:

- script75: `45fac08da2eb5442f564173fc6f9357e44e3d38a95ee7c5baa9d14114e04d203`
- script71: `e4bbdeec6c00e393dc8d5859759443baf4a2da06fcce9c1c36f46cd7437b2973`
- script72: `5ef4e400fd6befef21a210d1d06b30ddce5debab7fcb53755164d1cea1f27f69`
- 採点v0.2 source: `6e1ce13fa2cf32583dc7146a5f38c4e961eda79826482589df343bc0e292f8e2`

現時点で示せる実データ解析の実行コマンドはない。新しい薄いadapterを作り、入力scoring ID・parent generation ID・output analysis ID・採用済み解析設定を分離する。既存script75へIDだけ差し替える操作は不可。

## 4. 次の登録時に明示すべき点

DEC-0037とEXP-0101は主要対比を固定しているが、以下の数値・推論仕様をEvalPlusへ明示的に固定してはいない。過去のCRUXEval EXP-0092では50,000 task bootstrap、100,000 two-sided sign-flip、seed20260803、95% percentile CI、4 marker対比のHolm補正が指定されている（正本9315行、script75:46–48、95–127、219–235行）。**これは流用候補の既存実装であり、EvalPlusの事前指定済み設定という証拠にはならない。**

| 具体化する項目 | 既存方針を保つ際の注意 |
|---|---|
| 推論対象 | 固定542課題での記述と、同様の課題作成/抽出手続きへの推論を区別する。固定checkpoint・固定4文字列の範囲を保つ |
| 区間/検定と判定 | CI方式・水準、gateの数値閾値、検定の有無・方向・仮定、再標本化回数/seedを新しい解析登録で明示する。seed選択は実装上の具体化でも、旧設定の継承済みとは表現しない |
| sourceの扱い | 等重みtask平均を保持し、bootstrapをpoolするかsource内で層化するか、その対象を明示する。source interactionは副次のまま。二つのsourceを多数の独立benchmarkと扱わない |
| 多重性 | primary二対比の扱いと、副次marker/source/base等を推論する範囲を限定する。旧CRUXEvalのHolm4比較をあらゆる新比較へ自動適用しない |
| 欠測/停止 | 完全な3794行・full-plus採点が前提。欠損や未確定statusを検知して停止し、採用済みルールがなければ可用例のみの主要解析をしない |

統括はこれらを、既存判断の具体化として記録できる事項と、新たな人間の研究判断が必要な事項に分ける。未確定だから対比・保存・入力検証のソフトウェア準備まで止める必要はない。結果を見てから都合のよい方式を選ばず、選択時点と既に閲覧済みの情報を記録する。「仮説と主要対比は生成前に固定」「解析の数値的詳細は後続EXPで固定」を区別して報告する。

## 5. 未採用提案と完成条件

二周目レビューR1は、害と感謝対中立差に加えて `gratitude−pressure` の改善も回復の必要条件へ加えることを提案している（`docs/research_review_round2_20261028.md:33–41`）。これは未採用であり、元のゲートを置き換えない。追加対比を記述的に示すことと、主要な合否条件を追加することは別である。R7のsign-flip対称性・交換可能性とtask bootstrap推論範囲の注意（85–91行）を無視し、p値を無条件に厳密なものと呼ばない。

最初の解析成果物は、入力manifest/hash、542課題の対応差、固定2主要対比と明示した不確実性、原基準での判定、各失敗状態/全分母、副次の明示、再現設定、限定した文章が揃えばよい。hidden-state解析、モデル比較、新ゲート、LFM追加をその完了条件へ混ぜない。effectが正・null・負のどれでも同じ仕様で報告する。

実装担当への完了条件: 人工データの手計算対応差、文字列課題内平均、7条件の重複/欠損拒否、base/extra/fullの混同拒否、immutable入力・別出力・上書き拒否、設定/出力の保存を確認し、独立レビューへ固定版を渡す。実際の研究統計は統括の別EXP事前登録後にだけ実行する。

本書の独立な読取り補助担当は、EvalPlus固有の推論設定継承が見つからない点と旧ゲート/未採用R1の区別を別途確認した。両担当とも実スコア・生成本文の閲覧、研究計算、モデル/Docker起動、採番、正本更新は行っていない。
