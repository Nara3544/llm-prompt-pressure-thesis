# ハーネス実装担当の引継ぎ・検証状態

2026-10-28 JST / SETUP-0020。正本ログとEXP採番は統括専有。この文書はソフトウェア確認の報告で、研究判断の採用記録ではない。機械可読の記録は`outputs/coordination/harness_status.json`。

現行到達点: 独立レビューR1〜R3を受領し、下記の継続修正と70件のオフライン回帰を完了した。再レビュー用固定版は`outputs/harness_review/SETUP-0020/review_revision/`。この版の独立承認と実LFM確認は未実施。

## 引き継いだ版

基準は`outputs/harness_review/SETUP-0020/baseline/snapshot_manifest.json`。SETUP-0018人工runのidentityは`2f2de007fdfbf0aa59c32cc5f52403d5153dfd0a95e5c6dd19e5cd63abf3645a`。作業開始時に基準の実装・設定・fixture・テストを読み、45テストが通過した（0.775秒）。基準版と修正版の個別hashはstatus JSONに記録する。

## 初回引継ぎ時の変更（レビュー受領前）

1. `core.py`: 保存rawへ`adapter_identity_sha256`を追加し、再開時に保存アダプター情報と照合する。完了済みrunの早期returnや全rawからの復旧でも、アダプター情報の欠損・変更・不正JSONを見逃さない。旧runはhashの異なる新版へ移植せず保持する。
2. `runner.py`: 開始時のstatusをrunningへ更新し、アダプター構築時の失敗を`adapter_initialization`段階として保存する。
3. `test_harness_core.py`: rawのみ/完了済みの双方で3種類のアダプター情報破損を拒否する回帰確認、初期化失敗の状態保存確認を追加した。
4. `research_harness.md`: Colab担当へimport/CLI/config/パス解決/EXP登録/永続保存の契約を追記した。Colab担当の所有ファイルは編集していない。

## 初回引継ぎ時の確認（保存する履歴）

| コマンド | 結果 |
|---|---|
| `python -m unittest discover -s tests -p "test_harness_*.py" -v`（引継ぎ時） | 45/45通過、0.775秒 |
| 同コマンド（修正後） | 47/47通過、1.374秒 |
| `python scripts/run_research_harness.py --config configs/harness/fixture_smoke.json` | 4行の検査成功、model_loaded=false |
| 同CLIに`--experiment-id FIXTURE-setup0020 --output-dir fixtures/harness/verification/FIXTURE-setup0020 --run` | 人工4行保存、抽出2/未完了thinking1/曖昧1、EOS3/上限到達1 |
| 上記へ`--resume`追加 | 再生成せず4行を維持。検証生成物は所有範囲のfixtures以下へ保存 |

すべてCPU・人工fixture/fakeのみ。モデル/tokenizer実ロード、checkpoint取得、実Torch/Transformersのimport、GPU、研究データ採点、再集計、統計解析、依存インストールは実施していない。テスト内の破損・例外は意図した失敗注入であり、研究の失敗観測ではない。

## 残る機能とLFM推論前の阻害事項

| 項目 | 状態・次の確認 |
|---|---|
| model/tokenizer/依存/公式コード | 完全SHA、EOS、template、custom code、依存版を凍結し、Colabで実際のロード互換性を確認する必要がある。本担当はダウンロードもロードもしない |
| Colab環境 | GPU/BF16/VRAM、永続領域、依存実版、固定リポジトリ版の確認はColab担当。BF16をFP16へ暗黙に変更しない |
| 技術用MCQ・条件・予算 | 本解析から分離して統括・人間が固定する。例の2048/8192は未採用。旧MCQ 8tokenとEXP-0101コード生成512tokenを区別する |
| thinking/最終領域 | 現parserはplain/think_tagsのみ。LFMの実template・境界とthinking要求の実挙動は未確認 |
| 試行間状態・EOS・停止 | fakeテストのみ。custom modelの内部stateやnative generateの挙動は登録済み少数EXPで検証が必要 |
| ログ登録 | 統括が正本へEXP計画とconfig/dataset hashを先に記録し、そのログ版をColabへ渡す。登録なしで推論しない |
| 独立レビュー | 初回は未到着だったが、継続時に基準版のR1/P1、R2/P2、条件付きR3/P2を受領。下記対応を実装し、修正版snapshotの再レビュー待ち |
| 未実装測定 | 自由コード生成の実行採点、next-token margin、hidden state、sampling、介入、領域別token数、予算自動調整。nullと理由を保存し、数値を補わない |
| 永続化の限界 | R1後はdecode前のbackend token列を保存する。generateの戻り値受領からhost化・永続書込完了までの強制停止/デバイス・ディスク障害には回収保証なし。Drive上のflush/fsync/renameやlockはクラウドで未確認。壊れた行は自動修復しない |

CLI登録検査は誤操作防止の経路であり、直接Python APIを呼ぶこと自体を禁止するセキュリティ境界ではない。Colab実推論はCLIから起動する。

## 統括への回収事項

SETUP-0020の完了更新には、基準版45テストと修正版47テストの区別、再開時アダプターidentity検証の追加、人工4行の保存/再開、独立レビュー未受領、実LFM/GPU未確認を記録する。主仮説・主要指標・予算・標本数の採用判断は変更していない。正本ログ、共有計画・担当表、既存49/50/79/80番スクリプトと過去結果は編集していない。

上記は初回報告の回収事項。2026-10-28の継続後は、独立レビュー受領と下記修正・検証を追加して正本へ回収する。初回の47テストや出力hashを新版の70テストと置き換えず、版を分ける。

## 独立レビューR1〜R3への継続対応

受領資料: `docs/harness_independent_review.md`（受領時SHA-256 `8bc6e49ee6e6cc12d55db9bf9643952008bb3c67e5f486542c89e35c3f81956c`）、`outputs/coordination/reviewer_status.json`。指摘は凍結基準版へのもので、以下は現行の修正確認である。

| 指摘 | 対応と証拠 | 残る限界 |
|---|---|---|
| R1/P1: decode前のtoken喪失 | 生成開始を`generation_attempts.jsonl`へ先に保存。`generate_tokens()`が返す全backend sequenceを、prefix/sequence数/予算検査とdecodeより前に`generation_tokens.jsonl`へflush/fsync。各段階をprompt・task・adapter・前段record hashで結ぶ。`decode_tokens()`失敗後は保存captureを再利用。2回目decode失敗とdecode後raw保存前KeyboardInterruptの双方で、4課題の生成呼出し計4回を回帰確認 | generate戻り値のhost化と保存完了の間のkill/デバイス・ディスク障害は回避不能な窓。保存できなかったattemptは自動retryせずresume拒否。再試行/新EXP判断は統括が記録する |
| R1: 異常出力を救済しない | 不正prefix・予算超過・複数系列はcaptureを保存するがdecode/採点は拒否。再開しても同じcaptureを再検査しgenerateは増えない。0生成tokenは壊れたprefixとは区別し、unknown終了/回答なしの証拠として保持 | 実LFMのtoken保存・再decode・EOS挙動は登録済みEXPで確認が必要 |
| R1: 全token保存済みの復旧 | rawがなければ固定tokenizerのみで再decodeできる`load_model=False`経路を追加。依存版・tokenizer class・template hashを元のadapter情報と照合。fakeでTorch import/model load/generateなしを確認。rawがあればtokenizerも不要 | 実tokenizer/クラウドでの復旧は未確認。mixed runは残る新規課題のため通常modelをロードするが、保存promptの生成は再実行しない |
| R2/P2: 全再開経路のidentity | 初回hash結合をattempt/token journalへ拡張。tokens-only、raw-only、completed、mixed-pendingの4経路に、欠損/有効JSONの値変更/schema不正（配列）/不正JSONの4破損を注入し、backend構築前の拒否を確認。token/attempt/raw参照の12種類の破損も拒否 | hashは改ざん耐性の認証ではない。正本と原本の保管・明示修復が必要 |
| R3/P2: 非量子化の明示 | configに`model.quantization="none"`を必須化し、他方式・未宣言は拒否。ロード直後の`is_quantized`、4/8bit flag、hf_quantizer、量子化method、config/text_config情報を検査し、検出またはgetter取得不能を拒否。受理時はinspection内容をadapter identity、拒否時は例外とevents/statusへ保存 | 既知属性のguardであり、全parameterの表現や実LFMの非量子化を証明しない。実状態確認はColab/登録済みEXPへ残す |

R1〜R3の必要性は採用した。対応を見送った指摘はない。科学的主仮説・予算・条件の採用は変更していない。

## 継続修正版の確認と固定版

- `python -B -m unittest discover -s tests -p "test_harness_*.py" -v`: **70 tests / 0 failures / 0 errors、4.197秒**。2回目decode失敗、生成後validation失敗、中断、未capture拒否、journal破損、全再開経路、量子化検査を人工fakeだけで確認した。
- CLIのfixture検査/実行/再開は成功。雛形LFM configの検査は意図どおりexit 1で拒否。実モデルロードは行っていない。
- 現行CLI生成物: `fixtures/harness/verification/FIXTURE-setup0020-review/`。attempt/token/raw/resultは各4行。抽出2・思考未完了1・曖昧1、EOS3・上限到達1。resume前後の4行ファイルはbytes一致。
- 実行コマンド・終了コード・時間・標準出力/標準エラー: `fixtures/harness/verification/SETUP-0020-review-evidence/`。これはソフトウェア検証で、研究データ採点ではない。
- runtimeコードhash mapのcanonical SHA-256: `1777df259af3fdd38cbdfebc2418e5d39f6d6d90b4935c112e09dcbd03a722c4`。個別bytes hashはstatusとsnapshot manifestに記録する。
- `review_revision/`には実装・入口・ハーネステスト・config・最小fixtureソースのみ固定する。verification出力、旧baseline、過去研究データをコピー/変更しない。独立レビュー担当はこの固定版を再確認する。

Colab引継ぎ差分: `model.quantization="none"`が追加必須になったため、Colab所有の人工検証config（例: `configs/colab/verify_setup.py`）と最終採用configを所有者が更新し、bundle/source/config hashを再取得する必要がある。本担当はColab所有ファイルを変更していない。保存対象へattempt/token journalも含める。モデルtokenizer・GPU・依存環境・Drive耐久性・互換性EXPの未確認状態は継続する。
