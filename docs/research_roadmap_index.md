# 卒業研究・情報の入口 — 卒論２／LFM／会話の口調

project_key: `sotsuron2_lfm_politeness_history`  
作成：2026-11-05 JST。検索語：**卒業研究 情報の入口 / 卒論２ / LFM ロードマップ / 会話の口調 コード課題**。

## まず知っておくこと

統括受領更新（2026-11-05、DEC-0055）: 今後のroadmap/index運用は研究統括へ一本化。提出目標と科学的採用を区別する。最新技術はDEC-0054/SETUP-0065（本番と同じL4付属hostでモデル無しの人工CPU処理を確認）を優先する。Drive上は15:28時点等のsnapshotであり、このlocal更新の自動同期ではない。受領と担当は `outputs/coordination/roadmap_design_20261105/handoff/coordinator_receipt.md`。

同じLFMに丁寧・中立・乱暴な先行会話を与え、その後の同じ中立コード課題の失敗率と、生成前の内部表現を比べる研究。現在は20問×6条件＝120回答の新Colab校正に向けた保存・回収・停止の技術確認中。本比較候補は残り522問×6＝3,132回答で、未実施。

**本人の希望は11月30日に全体初稿、12月初旬に修正。** 作業計画では12月4日を修正版の目標とする。大学の正式な提出期限は未定。11/13に本比較の実施範囲、11/20に新規生成の区切りを判断する提案。日付の到来は実行許可や作業完了を意味しない。

## 読む順番

1. [詳細な分岐ロードマップ](https://drive.google.com/file/d/1HW_ceEIzLKmQPTsCpuNyskEl4Mx-lHnx/view?usp=drivesdk)：6ルート、12ゲート、41の障害/結果分岐、担当、日程、章と図表。ローカルは `docs/research_roadmap_20261105.md`。
2. `docs/research_log.md`：研究決定・実験・環境の**正本**。関連する同一IDの完了・訂正・後続追記まで読む。
3. `docs/active_research_plan.md` と `docs/research_task_board.md`：現在の作業と所有。古い日付の節も残っているため正本を優先。
4. `docs/politeness_history_protocol_proposal_20261104.md`：文面、指標、主回帰と補助回帰、採用待ちの選択。
5. `outputs/coordination/lfm_drive_recovery_cpu/SETUP-0052/coordinator_status.json`：最新の保存/停止作業。ロードマップの作成時より進んでいる可能性がある。

## 結果を取り違えないための早見表

| 系列 | 確認済みの到達点 | まだ言えないこと |
|---|---|---|
| Qwen/Gemmaの旧四択研究 | 指標・モデル・課題で差の方向が一様ではない。限定的な設問/抽出監査済み | 新しい口調実験の結果ではない |
| Qwen旧コード研究 | EXP-0111採点・0112記述解析完了。542課題、H=−1/542、S=0 | 同等性、全課題不変、正式な推論統計 |
| LFM Windows4096 | EXP-0117/0119：120回答、表現120本、採点120件、81合格 | 校正で口調効果が証明されたわけではない |
| LFM Windows6144 | EXP-0120/0124：69回答保存、未採点 | 残りをColabで穴埋めしない |
| LFM Colab6144 | EXP-0123中立2入力、旧0125回収5回答を別々に保持 | 新120完走ではない。環境別に扱う |
| 新本比較 | 522問候補、未実施 | 結果を予測で埋めない |

旧H/Sは圧力・感謝の合格率比較。新βPは丁寧−中立の**失敗率差**。負なら丁寧条件の失敗が少ない。両方のP記号を混用しない。内部表現との関連は因果機構の証明ではない。

## 進み方の選択肢

- A：既存Qwen/Gemma成果で卒論を完成。
- B：AにLFMの校正・測定方法を追加。
- C：新口調のLFM行動比較まで完成。
- D：Cに内部表現との補助的関連を追加。目指す上限の第一候補。
- E：別モデル・別文面で追試。余力と別判断がある場合。
- F：内部介入。独立した研究として原則12月以降。

改善・悪化・差が不明確のどれも報告対象。技術失敗は仮説の不支持とは違う。LFMが止まっても旧成果の執筆は進める。

## 次のAI・担当への注意

- 科学判断は本人/教員、正本・ID・共有計画の更新は既存統括が所有。本計画は提案を含み、採用済みDECの代用にしない。
- 研究推論・採点・新しい統計解析はEXP事前登録。人工fixtureと科学結果を区別する。
- PC heavyの既存許可は期限切れ。Colabが原則。生成コードの採点は許可された既存Dockerか検証済み同等隔離のみ。
- 同じ課題の6条件を独立6問と数えない。thinking/最終回答、抽出/形式/正誤/cap/infra欠測を分ける。
- 新しい担当や実験を重複起動する前にtask boardとstatusを読む。原稿の旧6月版は最新の提出稿ではない。
- Driveのファイルは取得時点のスナップショット。自動同期・自動実験・自動進捗更新は設定していない。ローカル正本が読めないときは最終確認時刻を添え、現在までの進展を推測しない。

## 保存先

ローカルworkspace：`C:/Users/kense/OneDrive/ドキュメント/卒論２`。  
個人非公開Drive：[lfm_research](https://drive.google.com/drive/folders/<private-drive-folder-id>)。  
Drive上のファイル名：`卒業研究_情報の入口_README.md`、`卒業研究_分岐ロードマップ_2026-11-05.md`、`卒業研究_状態と日程_2026-11-05.json`、日付付きの根拠資料と研究ログのコピー。

## Driveから直接読む

- [分岐ロードマップ全文](https://drive.google.com/file/d/1HW_ceEIzLKmQPTsCpuNyskEl4Mx-lHnx/view?usp=drivesdk)
- [機械可読の状態・ルート・予定JSON](https://drive.google.com/file/d/1Y-nSiBGbbhKHyJSAGeMBdz4k9oB9ZNss/view?usp=drivesdk)
- [研究ログの取得時点コピー](https://drive.google.com/file/d/1wld-jCNExxAWdIr6xNw8z9tQ3mnlYXFO/view?usp=drivesdk)：正本の複製。現在の正本を自動追跡しない。
- [計画・担当・結果・仕様・運用statusの根拠資料集](https://drive.google.com/file/d/1S7jGCQKkH_AHEXHO5MU8rWdAAkFiTrMZ/view?usp=drivesdk)：原文と原path、各hashを収録。
- [根拠資料のhashと取得時刻](https://drive.google.com/file/d/1GRuKDmNIr8tQbHjRvIJuzQBeC4W4GCnz/view?usp=drivesdk)

根拠コピーの取得時刻：2026-11-05 15:28:40 JST。詳細計画の技術現在地は同日15時台の読取りによる。各資料の古い節と後続の訂正・完了追記を区別する。

## カレンダー登録

個人アカウント `<owner-email>` の主カレンダーへ、11/6〜12/4の**13件**を短い予定名の終日目標として登録し、再読取りで確認した。すべて非公開・予定ありの時間を占有しない設定。実験を自動起動する予約ではない。

11/6 問いと文面確認、11/8 保存・停止確認、11/10 LFM校正判定、11/12 本比較仕様固定、11/13 実験ルート決定、11/16 生成進捗確認、11/20 新規生成の区切り、11/23 採点監査、11/24 解析・図表確定、11/27 全章点検、11/30 全体初稿、12/2 独立レビュー、12/4 修正版完成。

個々のevent ID・リンク・日付は状態JSONに収録。既存予定は変更していない。正式提出期限や計算資源が決まったら、この計画と該当予定を一緒に改訂する。

## 参照を頼まれたAIの最初の動作

「卒業研究の情報を参照して」と言われたら、Google Driveで **`卒業研究_情報の入口_README`** を検索する。対象はproject_key `sotsuron2_lfm_politeness_history`、個人Drive `lfm_research`。まずこの入口と状態JSONを読み、質問に必要な節だけ詳細計画・根拠資料・研究ログへ進む。更新が必要なら既存ファイルIDを維持し、別名の「最新版」を無数に作らない。保存時刻より後の作業が必要なら、正本を読める担当から最新状態を確認する。

今回の計画は科学・技術・執筆の3担当の提案を統合し、別担当の独立点検で必須の未解消指摘0件を確認した。人間の査読や実験再現ではない。計画作成中に研究推論・採点・実データ統計は行っていない。正本へ取り込む文案は `outputs/coordination/roadmap_design_20261105/proposed_log_update.md` に保存する。
