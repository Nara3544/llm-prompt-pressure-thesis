# LFM partial scoring adapter v1 — SETUP-0046

独立レビュー待ち。実装と人工fixture検査だけを実施し、EXP-0120の実69回答には適用していない。モデル構築・推論・Docker起動・生成コード実行・実採点・実データの新集計は未実施。

## 対象と固定条件

EXP-0124で受理済みのEXP-0120停止journal全69件を、非空のsource × condition × wordingの7組（6組×10件、HumanEval/P/Bのみ9件）へ分ける。元120入力の最初の69 IDであることを確認し、未生成51 IDを別に残す。抽出失敗・empty・打切りで除外しない。

`adapter.py` はstdlibのみ。凍結済み `tools/lfm_local_calibration_v1/evaluate.py` とv0.5 contractを、hash確認後に読み込み、入力検証、構文の事前判定、summary規則、Dockerコマンド定義を再利用する。モデル、Torch、生成器、旧 `compare_budget.py` はimportしない。既存source・旧結果・抽出・テスト・隔離は変更しない。

実行器は既存のものをそのまま使用する。adapterは各組の完全なargvと期待するscoring manifestを出力し、**プロセスを起動する機能を持たない**。呼出しは、後日、統括が7組を直列に行う。batch5、memory4g、CPU2、parallel1、timeout1800、固定image、基本AND追加テストを維持する。

## 人工検査

プロジェクトrootで次を実行する。依存の追加は不要。

```powershell
python -B tools/lfm_partial_scoring_v1/test_adapter.py
```

`test_adapter.py` の `Fixture` が、人工120入力・人工69保存行・人工benchmark・人工旧120採点・人工7組raw/CSVを所有出力内の一時ディレクトリへ作る。保存行はCRLFと余分な空白を含む。検査時はPython内でのみ人工hashへ差し替える。production CLIにはfixture用のhash回避フラグがない。`subprocess.run` は検査中に例外化する。コード文は `ast.parse` のみで、実行しない。人工のEXP-9999等は研究結果ではない。

## 後日の準備手順（まだ実行していない）

1. 独立レビューを受理し、統括が新しい採点・対応照合EXPを正本へ事前登録する。未完EXP-0121を完了扱いにしない。実データへのadapter適用もその登録後に行う。
2. 統括がEXP-0124のsnapshotか停止した元dirかを選ぶ。`spec.example.json` を所有する新しい登録出力内へコピーし、すべてのpathをcanonicalな絶対パスにする。`expected_ids` に受理済み全69 IDを明記する。入力・生成・manifest・config、旧EXP-0119 CSV/manifest/summary、scorer/contract、image/runtime evidence、両benchmarkのhashを固定する。`PINS` の受理済みhashは変更しない。
3. `generation_root` は元の相対hidden_pathを解決できる生成rootを指定する。snapshot入力を選んでも、subset dirを生成rootとして扱わない。`score_root` は新しい独立出力先、`python` はscoring_runtime.jsonのPython3.12.7、`docker` は後日の実行で使用する絶対パスを指定する。
4. 新しいpartition出力を作る。すでに存在する出力、sourceとの重なり、すでに存在する採点先は拒否する。中断して残ったpartitionも自動resumeしない。検査のための一時失敗物は消去せず、新しい出力名で再準備する。

```text
<Python> -B tools/lfm_partial_scoring_v1/adapter.py prepare --spec <absolute-spec.json> --output <new-partition-directory>
```

返る `partition.json` のSHA256を統括が登録出力へ保存する。7組のinputs/resultsは**元の行byteをそのまま**コピーする。partitionには親hash、完全なID集合、全69 result/input seal検証の結果を拘束する行seal、元code hash、未生成51 ID、生成root、adapter source hash、各argvと期待採点identityを持たせる。`spec.json` と全subset hashも固定する。

```text
<Python> -B tools/lfm_partial_scoring_v1/adapter.py verify --partition <partition.json> --partition-sha256 <saved-sha256>
```

`verify` はread-only。元親の追記・hash変化、IDの重複/欠落、subset byte変化、別source、異なる引数、移動したpartitionを拒否する。別manifestや別ホストの行で欠けた51件を埋めない。

## 後日の採点と復旧（adapterは実行しない）

新たなPC重処理許可・時間枠と独立した停止guardが必要。DEC-0050の転送許可をPC計算許可と解釈しない。統括が、その時点のRAM/disk、モデル停止、Docker/image、競合container、依存/ホストをpreflightし、正本へ記録する。OneDriveを再起動しない。Colabで生成コードを直接実行しない。

`partition.json` の `jobs[].argv` をそのまま既存scorerへ渡し、7組を直列実行する。shell向け文字列へ連結せず、引数配列として呼ぶ。必ず登録EXP・同じ固定Python/OS・同じDockerと環境を使う。新adapter自身の実行ループ、guard、資源確認、権限取得は実装範囲外。

既存scorerのmanifestは親partition hashを新しいfieldとして持てないため、**外側のpartitionが7個の完全な期待scoring manifestと入力hashを拘束する**。同一identityだけで既存scorerが再開できる。再開前に `verify` と既存batch sealを確認し、統括が記録する。stale lockを自動削除しない。未seal raw、異なる親、別subset、別引数は自動採用しない。adapterのprepare/mergeにはresume機能がなく、既存出力への上書きは拒否する。

## 結合と分類

全7組が未完でもread-onlyで結合できる。結合の構文事前判定を既存scorerと揃えるため、固定Python **とOS** で実行する。

```text
<fixed Python3.12.7> -B tools/lfm_partial_scoring_v1/adapter.py merge --partition <partition.json> --partition-sha256 <saved-sha256> --output <new-merge-directory>
```

出力は `audit.json`、`joined_results.csv`、出力hashの `receipt.json`。IDで旧EXP-0119の同69行へ一対一で対応づけ、旧120件は改変しない。旧コードと新コードのhashは別々に記録する。採点3状態の件数だけを示し、合格率・口調効果・回帰・有意差・性能向上を推定しない。

| 状態 | adapterの扱い |
|---|---|
| 元親・input/result seal・identity・ID集合が不正 | integrity errorで停止。正常な結果を発行しない |
| scorer lockあり / scorer manifest不一致 | 停止。実行中の監査やstale lockの自動救済をしない |
| 未開始の組 | 全行unknown/pending。emptyも未実施結果として保持 |
| manifestはあるがCSV/summary未保存 | 全行unknown/infrastructure_error、missing_snapshotを記録 |
| CSV重複/欠落・metadata/code hash不一致・summary不一致・不正な既知raw/CSV対応 | integrity errorで停止 |
| raw/seal欠落・hash不正・未知status・成功した隔離commandの証拠なし | 対象batch全行unknown/infrastructure_error、エラーを保存。元CSVを改変しない |
| 有効候補のbatchが未作成でCSVもpending | unknown/pending |
| seal保存後・CSV更新前の中断 | CSVのunknownを維持し、元scorerでの明示的復旧が必要と記録。rawから合格を救済しない |
| 抽出失敗 / empty / 構文不正 | 元codeと既存precheck規則で確認でき、scorer CSVと一致したものだけfail |
| 有効でsealedなraw、既存CSVと一致 | baseとextraが両方passならpass、それ以外の既知failはfail |
| 出力上限打切り | 別フラグ。自動的にfailにしない |
| 未生成51件 | not_generatedとして別集合。69内のfail/unknownへ足さない |

`failure` は空欄/`0`/`1`を厳格に読む。文字列のtruthinessで判断しない。summaryと元CSVの件数を検証後、基盤証拠の不備が見つかれば対応するbatchだけunknownへ落とし、その理由を残す。このためauditの件数と、未検証rawを元にした元summaryの件数が異なる場合がある。各組の元status/errorも保存する。停止・基盤エラーのある結合を実採点成功と呼ばない。

## 残る前提

- 人工検査は既存と同じPython3.12.7 / Windows-11-10.0.26200-SP0で実施。実69へのfreeze/verify/merge、実Docker採点は未実施で、独立レビュー後の統括作業。
- 元hidden・prepared・tokenの中身は再計算/再抽出しない。EXP-0124で受理済みの親manifest/result hashを来歴の基準とし、保存されたhidden_path/hidden_sha256は変更せず照合する。hiddenファイル自体の新たな監査や内部表現の集計はこのadapterの範囲外。
- 旧結果は受理済みの旧CSV/manifest/summaryの固定hashを根拠とする。旧全120のID・summary整合性と同69のmetadataを確認し、旧コードを再採点しない。旧rawの再監査はしない。
- source/manifest hashは改変検出であり、実Dockerの成功や研究効果の証明ではない。実行時の記録と独立受理が別途必要。
