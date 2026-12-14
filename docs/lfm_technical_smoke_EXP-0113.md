# EXP-0113 LFM技術確認の実行手順

## 完了（2026-11-04 02:17:26 JST）

2026-11-04 02:17:26 JST: EXP-0113完了。固定LFMで8入力の生成・保存、完了済み再開の新生成0/主要6files不変、回収/7native+2dynamic実source/GPU終了0sessionを独立16項目で受理。初回160.935秒/再開5.038秒。測定上はstrict/extracted2of8（2件とも正解）、内容正誤未観測6、2048budget打切1、入力打切0。native運行の技術到達点は確認したが、このMCQ設定の回答形式/予算の研究用適合は未達。次は実際の対象課題に沿う中立校正案を人間が判断し、採用するなら別の版・DEC・EXPへ固定する。追加生成/効果推定/事後parser変更は実行しない。結果 docs/lfm_compatibility_EXP-0113_report.md。

この実験の初回・再開・回収は使用済み。下記の手動認証/再開手順は履歴であり、同じattemptやpermitで再実行しない。



## 現在の再開手順（2026-11-04 01:44:04 JST）

2026-11-04 01:44:04 JST: SETUP-0034のハーネス/起動成果物・独立監査・明示許可後のDrive配置/読み戻しは完了。SETUP-0035で認証待機300000msだけを独立受理したが、新attemptも301.493秒でmount failed。下流9セル未実行・モデル呼出し0、GPU削除とsession0を確認。自動再試行を終了し、新しい未実行attempt manualready_20261103T164316256Z を準備した。本人が操作可能な時にノートのParameters→Drive authentication onlyを続けて実行し、新しく開くGoogle画面を完了する。実際のMounted/完了表示後に統括が再開する。Cookie等の原因は未確定、設定変更なし。以下の時刻付き記録は履歴。

[今回のノート](https://colab.research.google.com/drive/1CbXhn2avZsTbY8BzXg4kXogLiCUba5--)を開き、次の順に本人が操作する。

1. Parametersを実行する。
2. Drive authentication onlyを実行する。
3. その実行で新しく開いたGoogle画面だけを進める。古い認証画面は使用しない。
4. ノートに `Mounted at /content/drive` と `Drive authentication only completed. Bootstrap and all later actions remain disabled.` が出たことを確認する。
5. ほかのセルを実行せず統括へ知らせる。エラーなら繰り返さず、GPUを終了してエラー内容を伝える。

認証待機の引数は300000msだが、内部複数段階へ適用され得るため総5分の強制停止とは扱わない。接続したGPUを放置しない。以下は経過記録。


2026-11-04 01:21:47 JST 続報: 手動操作完了の連絡後も、実際の認証セルは121.382秒で `ValueError: mount failed`。ノート側の成功出力はない。2番目のGPUも削除・active session0を確認済み。認証の再試行より先にColab表示/ログインを切り分ける。下記のmanualauth attemptは失敗として保持し、再使用しない。


2026-11-04。正本は `research_log.md` のEXP-0113。SETUP-0034のsoftware受理後、新しい実験として登録した。旧EXP-0104/0106は再実行しない。

現状は固定ファイルの独立監査・明示許可後のDrive配置・読み戻し一致確認まで完了。L4でParametersと認証専用セルを開始したが、Google再認証の「次へ」が自動操作へ応答せず中断した。モデル呼出し0。GPUは削除し、セッション0件を確認済み。最初の転送拒否は本人の具体的な2ファイル許可後に解消している。

[今回の実行ノート](https://colab.research.google.com/drive/1CbXhn2avZsTbY8BzXg4kXogLiCUba5--)で、ParametersとDrive authentication onlyの2セルだけを手動実行して認証を進める。新しい未実行attempt `manualauth_20261103T161455486Z` を準備済み。下流セルを実行せず統括へ知らせる。旧attempt `colab_20261103T161058124Z` は中断として保存した。

## 固定ファイル

- `configs/colab/registered/EXP-0113/execution/EXP-0113_launch.zip`: 802658 bytes、SHA256 `0cdea5dd50473a0de4100eae854308c1c787159d1e34d0c2261476c6bbd4827d`
- `configs/colab/registered/EXP-0113/execution/EXP-0113_colab.ipynb`: 27791 bytes、SHA256 `c8da6bb639db14cc0a93e3cad56da383be383dfad53e34593bf8ecde0551a559`
- 保存先は本人の非共有Drive `lfm_research`（folder ID `<private-drive-folder-id>`）。旧ファイルを上書きしない。
- 8入力、BF16/量子化なし、thinking有効、greedy/seed0、最大生成2048token/context8192。圧力・感謝・回復効果の本実験に使わない。

## 実行順

1. 最終ファイルの独立監査と転送許可を確認し、新規配置して内容の同一性を確認する。
2. 新しいノートをColabで開く。L4等のnative BF16対応GPUを使用し、精度・量子化・依存版を変更しない。
3. Parametersへ新しい未使用ATTEMPTを一度だけ記入して実行する。認証専用セルの `DO_AUTHENTICATE` だけをTrueへ変え、実行する。本人の操作が必要なら **ParametersとDrive authentication onlyだけ** を依頼する。旧ノートの「ParametersとBootstrap」手順は使わない。
4. Offline helper definitionsを実行する。Bootstrap、Prepare、Restore、Fresh live gatesを各一回だけ有効にして、各完了を確認してから次へ進む。source/wheel/GPU/依存版検査が不一致なら停止する。
5. Initial runで8入力を実行する。8入力すべての永続完了と失敗・孤立attemptなしを確認する。完了済み再開は別permitのCompleted-output resumeから一度だけ実行し、生成0/既存journal不変を確認する。
6. 失敗時もCollectで証跡を保存する。成功・失敗・不明を問わず使用済みactionは再実行しない。途中状態を上書きしない。
7. GPUを接続解除して削除し、セッション一覧の読込完了後に該当sessionなしを確認する。認証や初期ZIP検査で止まった場合もGPUを残さない。
8. 回収ZIP、別保存のノート側記録、実行後ノート、GPU終了証跡をローカルへ回収する。独立監査で実source/config補正前後・8入力journal・再開時不変を確認し、正本の同じEXPへ完了/失敗を記録する。

## 監督と解釈

モデル処理の内側上限は初回1800秒・完了済み再開120秒。ノートからcontrollerへの監督は別にあり、run/resumeの最大1892/212秒にruntime-local証跡書込みが加わる。認証と初期ZIP確認はこの監督の外なので、統括が別途進行を監視する。GPUの自動終了機能はない。

人工検査の受理は実Linux/Colab/native互換性の実証ではない。成功しても、この8入力では圧力・感謝・回復効果、モデル一般化、本実験の予算妥当性は判定しない。正誤、厳密形式、抽出失敗、打切りを分けて記録する。
