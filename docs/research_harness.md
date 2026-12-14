# 最小研究ハーネス v0.1

2026-10-28 JST、SETUP-0018。研究ログのDEC-0039に沿ったソフトウェア準備であり、主要指標・本実験の生成上限・標本数を決めた記録ではない。研究判断と実行履歴の正本は引き続き `docs/research_log.md`。

## 何を実装したか

`scripts/run_research_harness.py` を入口とし、設定・データ確認、モデルアダプター、最終回答抽出、永続保存を分けた。旧49/50/79/80番スクリプトと既存実験出力は変更しない。

- MCQのJSONL/CSVを読み、課題×条件の欠損、重複ID、条件間での正解変更を拒否する。選択肢の並べ替えはv0.1の対象外。
- 生成上限を設定ファイルの必須値にし、自動延長しない。入力＋予定生成が設定したコンテキスト上限を超える場合、切り詰めず停止する。
- モデルの公式chat templateを使い、thinkingを明示する。要求したモードと実際のprompt末尾の`<think>`を別々に記録する。
- EOS終了、上限到達、原因不明の早期終了を区別する。上限の最終tokenがEOSならEOS終了とする。長さ上限を理由にEOSを強制しない。
- 思考領域を除いた最終領域だけを採点する。裸の`A`〜`D`は厳密形式、末尾の`Answer: B`/`Final answer: B`は抽出可能だが非厳密形式。それ以外を推測で補わない。
- 不完全な思考境界、無回答、形式違反、複数の回答主張を区別する。抽出できない行も残し、`correct=false`と`extracted_answer_correct=null`で区別する。抽出成功行だけの正答率を全体の正答率として報告しない。
- データ・コード・model/tokenizer revision・生成設定をmanifestへ固定し、resumeで照合する。設定を変えて古い行と混ぜない。
- バックエンドが返した全sequence token IDを、prefix/予算の意味的検査とdecodeより先に保存する。decode済み原文も採点より先に保存する。再開では保存済みtoken/原文を再利用し、同じpromptを再生成しない。

## モデルを使わない動作確認

通常のコマンドは設定・データ形式の検査だけを行い、Torch/Transformersやtokenizerをロードしない。

```powershell
python scripts/run_research_harness.py --config configs/harness/fixture_smoke.json
python -m unittest discover -s tests -p "test_harness_*.py" -v
```

人工出力を使って保存・採点・再開を通す場合は、`FIXTURE-` IDを使う。

```powershell
python scripts/run_research_harness.py --config configs/harness/fixture_smoke.json --experiment-id FIXTURE-smoke --output-dir outputs/harness_fixture/FIXTURE-smoke --run
python scripts/run_research_harness.py --config configs/harness/fixture_smoke.json --experiment-id FIXTURE-smoke --output-dir outputs/harness_fixture/FIXTURE-smoke --run --resume
```

fixtureのtoken数・出力は人工値であり、推論や研究結果ではない。全成果物に`fixture_only=true`を記録する。fixture実行で`EXP-` IDは使用できない。コード変更後に旧fixtureをresumeすると、コードhashの不一致で拒否される。新しい確認用ID/保存先を使う。

## LFMの実行前に残ること

`configs/harness/lfm3_compatibility.example.json` は意図的に実行できない雛形。記載の2048tokenと設定コンテキスト8192tokenは説明用であり、本研究で採用した値ではない。

1. 技術確認用の独立した少数MCQと条件を用意する。本解析へ流用しない。
2. checkpoint/tokenizerの完全なcommit SHA、必要な依存版、EOS ID、公式template、精度、thinking、コンテキスト上限と生成上限を確認して固定する。LFM3のcustom codeが必要な場合は、固定した実装を確認して`trust_remote_code`の設定を明示する。
3. ColabのGPU/BF16/VRAM・依存を確認する。精度や依存を黙って変えない。依存版は少なくともtorch/transformersが必須で、tokenizers等も追加固定できる。モデルの重みや依存をこのハーネスが自動インストールすることはない。
4. 設定検査コマンドが表示する`harness_config_sha256`と`harness_dataset_sha256`を、次のEXPの計画へそのまま記録する。計画のコマンドには`run_research_harness.py`を明記する。
5. 正本ログに計画を記録してから`--run --experiment-id EXP-XXXX`で起動する。既存EXPへの流用、未登録、hash不一致、完了済みEXPはモデルロード前に拒否する。`research.py run`で包むか、統括が終了・失敗を同じログエントリーへ回収する。

Transformersアダプターはコードとfakeによる確認までで、実LFM/GPUでの適合性は未確認。native templateがthinking指定を実際に尊重するか、custom modelが試行間に内部状態を保持しないかも、登録した互換性EXPで確認する。checkpointからの暗黙の生成既定値を避けるため、greedy・penalty・EOS等はfresh GenerationConfigへ明示して記録する。これはメーカー推奨samplingを再現する設定ではなく、技術確認用の明示的な生成契約である。

## 出力と再開

| ファイル | 内容 |
|---|---|
| `manifest.json` | 不変の設定、コード・データhash、順序付き課題、実験ID |
| `adapter_identity.json` | 実際のtemplate hash、依存版、精度、解決後の生成設定 |
| `generation_attempts.jsonl` | 生成呼出し前のprompt・試行開始。token未保存の試行を検出する |
| `generation_tokens.jsonl` | decode/意味的検査前の完全なbackend token列、promptとattemptのhash対応。fixtureでは人工payload |
| `raw_generations.jsonl` | prompt/token IDと生成原文。採点前に保存し、既存原文を上書きしない |
| `partial_results.jsonl` | 原文との対応hash、最終回答、形式、正誤、終了状態、長さ |
| `events.jsonl` | 開始・失敗・中断・再開とホスト/GPU情報 |
| `status.json` / `summary.json` | 現在の実行状態と技術的な件数。圧力・回復効果の検定は含まない |

各行をflush/fsyncし、同時writerをlockで拒否する。GPU名などは実行イベントとして残し、ソフトウェア・精度・template等の同一性を照合する。ただし、異なるGPUの数値結果がbitwiseで一致するとは保証しない。切断したColabの一時ディスクだけへ保存せず、これらの出力をDrive等へ永続化する。

SETUP-0020の追加修正では、各raw行に`adapter_identity_sha256`を保存する。rawのみの復旧と完了済みrunの再開も、保存された`adapter_identity.json`の存在・JSON形式・hashを検査してから進む。欠損や変更を新しいアダプター情報で補完しない。この変更以前の実装で作った人工出力は、そのコードhashのまま保管し、新版へ移植してresumeしない。実行開始時は`status.json`を`running`へ更新し、アダプター初期化の例外には`adapter_initialization`段階を記録する。強制終了時に`running`が残ることはあり、正常終了を意味しない。

独立レビューR1後の修正では、`generation_attempts → generation_tokens → raw_generations → partial_results`をappend-onlyのhash参照で結ぶ。全sequence（入力prefixを含む）を先に保存し、その後にsequence数・prefix・token上限を検査してdecodeする。異常sequenceは証拠として残すが、正常回答として採点しない。decode失敗は`stage=decode_tokens`と`generation_evidence_state=token_capture_saved`、parser失敗は`decoded_raw_saved`として区別する。

保存tokenのみの復旧では、固定tokenizerと依存版・templateを照合して再decodeする。すべての生成tokenが既にある場合、モデルとTorch/GPUをロードせずに復旧できる経路を設けた（実LFMでは未確認）。rawがあればtokenizerすらロードしない。新規生成が必要なmixed runでは通常アダプターをロードするが、保存済みpromptにはgenerateを呼ばない。token未保存のgeneration attemptがあるrunは自動再試行しない。`generation_attempt_without_capture`として保存し、resumeを拒否する。原本を保ったまま統括が再試行/新EXPの判断を正本ログへ記録する必要がある。自動retryオプションはない。

完全には除けない窓として、model.generateの戻り値受領からhost token列への変換・永続書込完了までの強制終了/デバイスエラー/ディスク障害が残る。この場合のtoken回収は保証しない。書込の不完全行を切り捨てたり、未確認のattemptを成功と扱ったりしない。保存中断とdecode失敗の区別を維持する。

R3に対応して`model.quantization="none"`を必須とした。ロード直後・`.to()`前に既知のruntime flag、quantizer、model/text configの量子化情報を検査し、検出または属性取得不能なら拒否する。成功時の検査内容は`adapter_identity.json`、拒否時の検査内容は初期化例外とevents/statusへ保存する。これは既知属性の検査であり、全重みの表現を証明する機能ではない。

破損した末尾行、重複行、未知ID、hash不一致は停止する。自動削除や末尾切捨てはしない。原本を保存し、研究ログへ修復・除外・再実行の判断を記録する。強制終了後にlockが残った場合も、旧プロセスの停止を確認してから明示的に扱う。

## 今回の範囲と次の判断

まずMCQの自然生成を扱う。自由コード生成の実行採点、次token margin、hidden-state抽出、sampling、層介入、予算の自動調整は未対応。margin/hidden stateは`null`相当と理由を保存する。思考領域・最終領域の文字列は保存するが、領域別のtoken数はnative境界の適合確認まで未対応とし、総生成token数と混同しない。

旧MCQは8token、直近の自由コード生成EXP-0101は512tokenだった。8token設定を全実験の共通値として引き継がない。一方、上限を増やした新しい結果を過去結果へ無記録で置き換えない。

次はLFM互換性確認で打切り・回答形式・長さを調べ、効果の方向を見て都合よく調整することなく、本実験の予算と測定モードを固定する。同一モデルの条件間では同じ上限を用いる。既存MCQの予算感度を調べる場合も、入力を固定して予算変更を事前記録した別EXPとする。

公式参照: [LFM3モデルカード](https://huggingface.co/LiquidAI/LFM3-1.7B)、[Transformers生成API](https://huggingface.co/docs/transformers/main_classes/text_generation)、[chat template](https://huggingface.co/docs/transformers/chat_templating)。実際の実行時には採用revision/依存版を固定する。

## 確認記録

SETUP-0018で、parser・fakeアダプター・保存/再開/登録ゲートの45テストを実行して通過した。CLIの人工出力4件は、抽出成功2件、思考未完了1件、回答曖昧1件という意図した状態になり、再開しても4件のままで再生成しなかった。最終コードでの成果物は `outputs/harness_fixture/FIXTURE-setup0018-final/`。実モデル、実tokenizer、GPU、研究データ評価、統計解析は実行していない。

SETUP-0020の引継ぎと追加確認は[実装状態](harness_implementation_status.md)を参照する。初回は47件の人工fixture/fakeテストと4行のCLI再生・再開。その後、独立レビューR1〜R3に対応する修正と回帰を追加した。正確な現行hashと確認結果はstatus JSONに保持する。独立レビューの対象である凍結基準版と現在の修正版は区別する。

## Colab担当向けのimport・CLI・config契約

- プロジェクトの固定コピーをColabランタイムへ置き、そのルートからCLIを起動する。標準ライブラリだけの`import research_harness`、`import research_harness.runner`、`import research_harness.adapters`はcheckpointをロードしない。`TransformersAdapter(...)`の構築は既定でロードを行うので、事前確認用importと混同しない。`load_model=False`はtoken復旧用でtokenizerだけをロードし、生成は拒否する。
- 実行入口は`python scripts/run_research_harness.py --config <configの絶対パス> --experiment-id EXP-NNNN --output-dir <永続領域の絶対パス> --run`。再開は同じコマンドに`--resume`を付ける。設定内のdataset/fixture相対パスはconfigの所在ではなくリポジトリルート基準。`--output-dir`の相対パスはシェルの作業ディレクトリ基準のため、Colabでは絶対パスを指定する。
- `--run`なしはschema・データ検査とhash表示だけで、GPUや依存の互換性を検証しない。返却コードは成功0、検査拒否・通常の捕捉可能な失敗1。割込みや捕捉対象外の例外は別の非0終了となり得る。起動前拒否では出力ディレクトリやstatusが存在しない場合があるため、Colabの起動ラッパー側でも終了コード・標準出力・標準エラーを保存する。
- Config schema v1は`configs/harness/lfm3_compatibility.example.json`のフィールドを過不足なく使う。R3修正版では`model.quantization="none"`が必須で、他方式は未対応。`model.package_versions`は実際の環境版との完全一致、model/tokenizer revisionは小文字40桁SHA、EOSは重複のない非負整数リスト。現時点はgreedyのみで、独自の生成設定キー・device_map等は追加できない。例の未確定値は実行を拒否する。Colab側の人工config・bundleもこの追加契約に合わせ、hashを再取得する。
- データはJSONL、または`messages_json`を持つCSV。必須項目は`prompt_id, task_id, dataset_version, condition, correct_option, messages`（CSVでは`messages_json`）。messagesはrole/contentのみの辞書配列で、最後はuser。全taskについて`expected_conditions`の完全な組合せ、全行で同じdataset_version、task内で同じ正解ラベルを要求する。意味内容や対照の妥当性は研究者の確認を要する。
- 正本ログは固定コピーの`docs/research_log.md`から読む。統括が初期planned節へ`harness_config_sha256: ...`と`harness_dataset_sha256: ...`、CLI名を記録した版をColabにも渡す。Colabから正本ログへ並行書込みしない。`execute()`やアダプターを直接呼ぶとCLI登録ゲートを通らないため、実推論には使わない。
- Drive等へmanifest/attempts/tokens/raw/results/adapter identity/events/status/summaryをまとめて保存する。`local_files_only=true`は既に固定版をcacheへ取得済みであることが前提で、ハーネスは取得・インストール・Drive mountを行わない。破損行や残存lockは自動修復しない。
- モデルが`<think>`/`</think>`以外の境界を使う場合、現在のparserの対応を実行前に再確認する。thinking要求と実promptの末尾、EOS、生成budget、試行間state独立性を登録済みEXPで確認するまでは、実LFMの互換性確認済みとは扱わない。
