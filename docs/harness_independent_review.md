# 最小研究ハーネス 独立レビュー（SETUP-0020）

**最新判定：2026-10-28 22:44 JST。** 指定hashの `review_revision/` に対しR1〜R3を独立再確認し、ソフトウェア確認範囲で解消と判定した。70人工テストと追加失敗注入が通過し、今回の範囲で新たな阻害不備は見つからなかった。この固定ソースはColab担当への受渡し可。実LFM互換性・クラウド永続化・実推論開始条件の充足は未確認。詳細は末尾の「固定修正版の独立再レビュー」を参照。以下の基準版指摘と準備記録は履歴として保持する。

2026-10-28 JST。担当は独立レビュー。対象は `outputs/harness_review/SETUP-0020/baseline/` のみであり、並行編集される現行 `research_harness/` の修正を承認したものではない。正本ログと共有タスク表は編集していない。

## 結論

固定基準版には、生成成功後のデコード失敗で生成token列を失って再生成する不備（R1、P1）と、生成不要の再開で解決済みadapter情報の破損・欠落を見逃す不備（R2、P2）がある。量子化状態の明示的な検査・記録も不足する（R3、P2、条件付き）。最初の2件は人工テストで経路全体を再現した。3件目は量子化を示すfakeが受理されることを確認したもので、実LFMが量子化されるという指摘ではない。

既存45テストはすべて通過した。予算、EOS、thinkingの保守的な境界処理、採点前保存後のparser失敗回復、コード・設定・データ同一性、行破損の検知には有用な実装とテストがある。ただし、これらの成功だけで実モデル適合性や科学的効果を主張できない。R1/R2の修正とR3の扱いの明示を確認してから、登録済みEXPによる互換性確認へ進むことを推奨する。研究プロトコルや生成予算を採用する判断は人間・統括に残る。

## 対象の同一性と検証方法

最初に `snapshot_manifest.json` が列挙する16ファイルのbytes SHA-256を照合した。16/16一致、欠落・不一致なし。`reference_run_identity` はSETUP-0018最終fixtureの `manifest.json` の `identity_sha256` と一致した。ハーネス5ファイルと入口スクリプトの計6コードhashも同fixtureの `identity.code_sha256` と一致した。

- 参照run identity: `2f2de007fdfbf0aa59c32cc5f52403d5153dfd0a95e5c6dd19e5cd63abf3645a`
- `research_harness/adapters.py`: `4aceafc04f47933eeb4c00311ef18cfa976be386bcec80ddcb3f9e005b4bb158`
- `research_harness/core.py`: `0ae32f70d516cfaafe5ad1266b2587b9278d5bff0e2191cdd4a3cae8eecbadc2`
- `research_harness/parsing.py`: `ba32979ceeae505fb2b076eaa18c5a2238e0041d805a23194d12bf9c98cf85a0`
- `research_harness/runner.py`: `9e95fd9cbe0cf7f87a030fb9c1d461c9dcdf3c5855e1f505f23de452c7f44c48`

上記の相対パスと以下の行番号は、すべて固定基準版内を指す。全16ファイルのhashは所有status JSONにも保持した。

読んだ判断記録はAGENTS.md、現在の研究計画・タスク表、研究ログDEC-0038/0039/0040、SETUP-0018/0019/0020。基準版の仕様、設定例、人工データ、実装、全テストを読んだ。

検証はPython標準ライブラリと既存fakeだけで実施した。`python -B -` のstdin実行で基準版を `sys.path` の先頭に置き、基準版 `tests/` をdiscoverした。45 tests / 0 failures / 0 errors、0.741秒。追加プローブは基準版の `AdapterTests` が作るfake backendと `FixtureAdapter` を使い、実行中だけのTemporaryDirectoryを作って終了時に削除した。実Torch/Transformers/tokenizer/modelのimport・ロード、GPU、ダウンロード、研究データ評価、統計処理、生成コード実行は行っていない。

## 指摘

### R1 [P1] デコード前の生成token列が保存されず、失敗した同一promptを再生成する

**場所:** `research_harness/adapters.py:285–315`、特に309–310行。保存する側は `research_harness/runner.py:126–129`。

**発火条件:** `_model.generate()` が正常にtoken列を返した後、`tokenizer.decode()` が例外を投げる。生成後のprefix/長さ検査例外も保存に到達しないが、今回再現したのは2回目のdecode失敗である。最初のdecodeは成功しているため、原文へ変換可能な生成token列が既に存在する状況である。

**確認結果:** 既存fakeに対して2回目のdecodeだけを `RuntimeError` にした。最初のpromptの生成呼出し数は1、`status.json` は `failed / stage=generate`、`raw_generations.jsonl` は存在しなかった。例外を一度だけにして同じrunをresumeすると、4人工課題に対し生成呼出し累計が5になった。最初のpromptが再生成された。

**測定への影響:** デコードや後処理に失敗した生成内容を監査できず、保存に成功した後続attemptへ置き換わる。greedyと同seedでも異なる機器・kernelで同一出力は保証されていないため、失敗が回答内容と独立とも仮定できない。採点前にrawを保存する保証は、現状ではadapterが全後処理を終えて正常returnした後からに限られる。parser失敗の既存回帰テストはこの窓を検査していない。

**必要な修正:** バックエンドが返したtoken IDsと入力への対応を、デコード・意味的検査・採点に先立つ回復可能な段階で永続化する。デコード失敗状態を記録し、resumeでは保存済みtoken列からデコードを再試行してモデル生成を呼ばない。token列を取得できなかった生成中断は別状態にし、再試行の履歴・判断を残す。generate戻り値受領と永続書込の間の強制killなど、完全には消せない窓の限界も明示する。

**必要な確認:** 2回目decode例外、生成後validation例外、decode後・採点前の中断でtoken列を再利用する回帰テスト。実モデルでは登録済み互換性EXPで、保存ID列の再デコード、EOS除去前後、同一token列からの採点を確認する。異常出力を正常結果として採点する修正は不要であり、証拠保存と不合格判定を分離する。

### R2 [P2] 生成不要のresumeがadapter identityの破損・欠落を検証しない

**場所:** `research_harness/runner.py:83–96`。`research_harness/core.py:313–323` の照合はadapterが新たに作られた場合だけ呼ばれる。

**発火条件:** 未採点課題すべてのrawが既に保存されていて新規生成が不要、または全課題が採点済み。前者は `adapter_identity.json` の存在だけを調べ、後者は存在も調べず完了を返す。

**確認結果:** 人工4課題のrawと正常adapter情報を保存し、adapter情報を不正JSON `{ corrupt` に置き換えた。raw-only resumeは4/4を採点して `completed` を返した。続いて同ファイルを削除したcompleted resumeも `completed` を返した。raw/resultのhash検査は有効だったままである。

**測定への影響:** template hash・実dtype・解決済み生成設定・依存版を含む来歴ファイルが破損・欠落しているのに、通常の完了runとして扱われる。元の `adapter_ready` イベント等から人手で回復できる場合はあるが、この経路はその情報も検証しない。これは既存の予測値が変化した証拠ではなく、来歴の整合性保証と破損検知の欠落である。

**必要な修正:** モデルをロードしない全resume経路でも、保存済みadapter情報のschema・内容hash・manifest/rawとの対応を検証する。adapter情報自体をmanifestまたは独立した不変recordへhashで結びつける。JSONとして有効な値の変更も検知する。欠落・破損時は明示的な回復手順を要求し、勝手に再作成しない。全課題完了の早期returnより前に検査する。

**必要な確認:** raw-only/completed/mixed-pendingの各経路で、欠落、不正JSON、有効JSONの値変更を拒否するテストと、正常raw-only resumeでbackendをロードしない既存保証の両立。実GPUなしで確認できる修正である。

### R3 [P2、条件付き] 非量子化という条件を実モデル状態から検査・記録していない

**場所:** `research_harness/adapters.py:74–87` と `318–347`、`research_harness/core.py:71–76`。

**発火条件:** ローダーが量子化状態を持つモデルを返し、そのモデルが既存の `.to()` と `model.dtype` 検査を通る場合。設定schemaには量子化の宣言欄がなく、loader後に `is_quantized` や `config.quantization_config` 等を調べるコードもない。

**確認結果:** 既存 `FakeModel` に `is_quantized=True`、`is_loaded_in_4bit=True`、`config.quantization_config={"quant_method":"bitsandbytes","load_in_4bit":True}` を追加した。adapter初期化は成功し、metadataは `actual_model_dtype="float32"`、量子化を示すmetadataキーは0だった。これは検査がないことのソフトウェア証拠であり、実Transformersが特定checkpointをどうロードするかの確認ではない。

**測定への影響:** AGENTS.mdが要求する量子化条件の明示や、adapterの「量子化しない」という説明を実状態から確かめられない。表面上のdtypeだけで精度条件を判断すると、量子化された重みを持つ実装を通常のBF16/FP32条件と取り違える可能性がある。対象LFMの固定checkpointが実際に非量子化かは今回未確認であり、本件だけからそのcheckpointを不適合とは断定しない。

**必要な修正:** v0.1で量子化を未対応とするなら `quantization=none` 相当を明示し、既知のconfig・runtime属性から量子化状態を検査して拒否する。実状態・検査結果を解決済みadapter情報へ保存する。将来対応するなら方式・パラメータ・依存版を不変identityへ含め、別の承認済み設定として扱う。`model.dtype`だけで全重みの状態を保証したと記述しない。

**必要な確認:** 量子化を示すfakeを拒否し、非量子化fakeが通るテスト。固定LFMのconfig・ロード後実状態・必要ならparameter構成の確認は、Colab前準備および登録済み互換性EXPへ引き継ぐ。

## 観点別に確認できた範囲

| 観点 | 固定版での確認 | 残る限界・次の確認 |
|---|---|---|
| 明示生成予算と既定値 | configは正整数 `max_new_tokens` を必須とし、samplingを拒否。adapterはfresh GenerationConfigを作り、modelのin-memory既定値も置換。解決済み設定を保存。fakeでforced EOS/min length等のcheckpoint値を除去 | fake GenerationConfigは実ライブラリの全分岐を模倣しない。固定Transformers/custom LFMで実際に渡された設定を確認。2048/8192は例であり採用値ではない |
| EOS・上限・不明終了 | 明示EOS list。末尾EOSを上限より優先、上限未満の非EOSをunknownにする。原文にはEOSを残し、採点文から末尾EOSだけを除去 | 実LFMの複数終了token、特殊token文字列、custom generateの遵守は未確認 |
| thinking/final境界 | 実prompt末尾のopen tagを記録。open未閉鎖、入れ子、余分な境界、malformedをunavailableとする。thinking内の回答は採用しない | `enable_thinking` をtemplateへ渡すことと、実際にモードが成立することは別。plain/think_tagsは現実装では同じ保守的境界ロジックで、タグなし・prefixなしなら裸回答を許容。別の境界形式を自動認識するものではない |
| 無回答・曖昧・形式違反・分母 | parserはextracted/missing/ambiguous/invalid_format/unavailableを保存。非抽出は `correct=false` と nullable correctnessを分離。runnerはこれらも結果行へ保存 | 完了行数は生成失敗を含む全対象数と同義ではない。summaryのexpected/completed/statusを確認し、未完了を除いた科学的正答率を自動的に全対象結果としない。主解析は未実装 |
| 入力長・切り詰め | `truncation=False`、special token二重付与回避、input IDs/count保存。input＋予定出力が設定上限を超えたら生成前に拒否。既知native上限とも照合 | native上限の探索対象属性は限定的。上限を見つけられないcustom modelはGPU適合確認が必要。異なるtokenizerで同じ意味内容が残るかはデータ・templateを別途確認 |
| 採点前raw保存・再利用 | `append_raw` がrunner validation/parserより先。parser失敗後の原文再利用と全raw回復時のbackend非ロードを既存テストで確認 | adapter return前はR1の例外。R2の来歴検査も必要 |
| manifest・resume | model/tokenizer SHA、設定、順序付きtask hash、データbytes hash、コードhash、計画hashがidentityへ入る。異なる予算・内容等のresumeを拒否 | adapter情報はR2。コードを修正した版で旧runをそのままresumeできるとは扱わない |
| 重複・破損・並行writer | 同一出力directoryにO_EXCL lock、appendはflush/fsync。重複/未知ID/torn行/record hash/原文参照不一致を拒否する既存テスト通過 | ローカルfilesystemでの人工確認。別directoryの同じEXP、別ホスト、Drive/FUSE上の排他・remote commit耐久性は未確認。統括がEXPの正規出力先と単一実行を管理する必要がある |
| 正本EXPとの対応 | CLIは正本のplanned entryのconfig/data hash一致をモデル初期化前に要求。旧ID・完了済み・重複entryを拒否するfakeテスト通過 | 公開される `execute()` / adapter直接呼出し自体は正本ゲートを持たない。サポートする実起動入口をCLIに保つ。今回real backendを実行してゲートを確認したものではない |
| Colab永続化 | 基準版文書はDrive等への永続保存を要求。保存primitiveは指定directoryへのfsync/replace | default outputは実行root配下であり、Drive/mountの存在・同期をハーネスが検証する機能はない。クラウド切断・再接続・別runtime回収は未確認。SETUP-0019担当に引継ぎ |
| margin/hidden/領域token数 | 値をnullにし理由を保存。生成回答とprompt-end marginを混ぜる実装はない。reasoning/finalのtoken数もnull＋理由 | これらを測定できるハーネスと説明しない。実装・測定位置の妥当性を別途固定する |

## 実モデル互換性EXPへ残す必須確認

1. 固定checkpoint/tokenizer/custom codeと依存版を確認し、LFM用のEOS・template・thinking境界・quantization・dtypeを実状態と対応させる。要求thinkingと実挙動を混同しない。
2. 本解析から分けた少数MCQで、入力ID・生成ID・raw/final・終了状態・token数・切り詰めなしを監査する。EOSが最終許容tokenの場合とbudget打切りを区別する。予算の十分性と主予算の採用は別の判断である。
3. 同じ保存token列のデコードと採点を再実行し、保存済み課題を再生成しないことを確認する。custom modelの内部cacheが課題間で持ち越されないかを別途調べる。
4. 実際のColab割当GPU/BF16/VRAM/依存をpreflightし、正規の永続出力先、切断回復、lockの扱い、events/status回収を確認する。ローカル一時ディスクのみの結果は完了成果として扱わない。
5. 修正版のコード・設定・データhashと正本EXP計画を統括が固定してから実行する。今回の人工テスト、レビュー、修正確認を圧力・回復効果やアーキテクチャ一般の因果証拠へ転用しない。

## 追加プローブの再現要点

全て固定基準版を先頭にimportし、既存 `tests/test_harness_adapters.py` の `AdapterTests.setUp()` がMLパッケージimportをfakeへ置換した状態で行った。具体的な結果値と実行手順は `outputs/coordination/reviewer_status.json` にも保持する。

- R1: `AdapterTests.make_adapter()` のtokenizer.decodeを、一度だけ2回目で例外を投げる関数に置換する。fixture分岐のconstructorをそのadapterへ差し替え、entriesに人工4課題のIDを設定する。`runner.execute()` を実行して失敗を捕捉し、同directoryでresumeする。generate呼出し数は1→5、失敗時rawなし。runnerには終始fixture設定とFIXTURE IDを使用する。
- R2: 人工FixtureAdapterで4rawをRunStoreへ保存し、adapter情報を不正JSONへ置換する。resumeが完了することを確認し、同情報を削除してcompleted resumeが完了することも確認する。
- R3: AdapterTestsのfake modelへ量子化を示す3属性を追加する。adapter生成が拒否されず、metadataに量子化情報がないことを確認する。

一時ファイルは全てcleanup済み。基準版・過去結果・現行実装・正本ログを変更していない。現行修正版の再レビューは対象snapshot/hashを明示した別の確認とする。

## 2026-10-28 21:58 JST 追記：修正版の再レビュー準備

統括からSETUP-0020継続の依頼を受領した。指定先 `outputs/harness_review/SETUP-0020/review_revision/` は確認時点で存在しなかった。今回は再レビューの準備を完了し、修正版そのものの確認と判定はsnapshot受領後へ残す。

実装担当の `docs/harness_implementation_status.md` と所有statusには、47人工テスト通過、保存rawへのadapter hash追加、raw-only/completed経路の破損検知追加が報告されている。この記述を読んだが、同時編集中の現行コードを新たな固定対象として実行・承認していない。R1〜R3の基準版に対する結論は上記の履歴として保持する。R2も、この報告だけで「独立確認済みの解消」とはしない。

### 受領時に固定する情報

1. snapshot manifestのbytes hash、列挙されたファイルと実bytesのhash一致、対象の作成時刻・実装版・対応する人工確認のrun identityを記録する。テストが読むfixture/config/補助コードも列挙対象に含まれているか確認する。
2. baselineとrevisionで各ファイルのhash差分を一覧化する。変更のないparser等もhashで同一性を確認し、実装担当の47テスト版と次の修正版を混同しない。
3. テストはrevisionの絶対パスをimport探索の先頭に置き、importされたmoduleの `__file__` がrevision配下にあることを確認する。fixture参照も同じ版に揃える。現行作業ツリーを誤って検査しない。
4. 実装担当のテスト結果と、独立レビューで再実行した結果・追加失敗注入を分けて保存する。確認後にsnapshot hashを再照合し、途中で変化していればその判定を保留する。

### 再確認する人工回帰条件

| ID | 対象・注入条件 | 合格条件 |
|---|---|---|
| RR-R1-01 | generateは正常returnし、最初または2回目のdecodeで一度だけ例外 | returnされたtoken列、prompt/条件/runへの対応がdecode前に永続保存される。失敗状態と段階が残る |
| RR-R1-02 | 保存済みtokenからのresumeでgenerateを呼ぶと必ず失敗するfakeを使用 | 同じtoken列からdecode・採点を回復し、当該promptの生成呼出しが増えない。再decodeが再度失敗しても保存tokenを維持する |
| RR-R1-03 | token保存後→decode前、decode後→採点用raw保存前、raw保存後→採点前で中断 | 永続commit済み証拠を再利用する。後続未生成課題が混在しても、保存済み課題だけを再生成しない |
| RR-R1-04 | 返された系列の入力prefix不一致・予算超過等、生成後validationの例外 | 異常な返却系列も証拠として保存し、正常結果として採点せず、黙って別attemptへ置き換えない。新規生成tokenが0個の正当な無回答は、系列自体の破損と区別する |
| RR-R1-05 | token保存recordのhash不一致・途中行・原文への参照不一致 | 破損を検知して停止し、単なる未保存課題として再生成しない。修復・再試行は明示的な判断へ残す |
| RR-R2-01 | raw-only／completed早期return／保存rawと未生成課題が混在する各resume | 全分岐で保存adapter identityを検査してから進む |
| RR-R2-02 | 上記各分岐でadapter情報を欠落、不正JSON、有効JSONの値変更、別run情報へ置換 | いずれも生成・採点・通常完了より前に拒否する。欠損した情報を現在のbackend値から黙って再作成しない |
| RR-R2-03 | adapter情報とraw/resultの対応を確認 | 内容hashがmanifestまたは保存済み不変recordへ結びつく。同じ可変ファイル内の自己申告checksumだけに依存しない。異なるadapterの証拠を混ぜない |
| RR-R2-04 | 正常なraw-only／completed resumeと、adapter初期化前の新規runを確認 | 正常な既存経路はmodel/backendをロードせず回復する。初期化前の新規状態と、既存証拠があるのにadapter情報が欠けた状態を区別する |
| RR-R3-01 | 非量子化設定と通常fakeで初期化 | 量子化なしという宣言と、ロード後の検査対象・結果が解決済みidentityへ記録される |
| RR-R3-02 | `is_quantized`、4/8-bit等のruntime flag、意味のあるconfigの量子化指定を個別・組合せで注入 | v0.1で未対応の量子化状態を拒否する。dtype一致だけで通さず、false/None等の非量子化状態との扱いを契約に沿って区別する |
| RR-R3-03 | 宣言した量子化条件と保存済み検査情報を変更してresume | 不変identityの不一致として混在を拒否する。将来の量子化対応を、今回の非量子化条件へ無記録で追加しない |

新しい保存層が導入された場合は、その設計に合わせて注入点を対応づける。同じ関数名や保存ファイル名を使うこと自体を合格条件にはしない。通常のfixture保存・重複拒否・parser失敗回復・EOS/予算終了・登録ゲートも必要な回帰範囲として確認するが、人工テストの件数だけを解消の根拠にしない。

保存済みtokenの復旧と、生成中またはreturnから永続commit前の強制終了は区別する。後者は証拠を回収できない窓が残り得るため、試行・不確定状態・再試行判断を記録することを確認し、「生成を厳密に一度だけ実行できる」という保証は求めず、主張もしない。tokenのみからの再decodeで固定tokenizerが必要となる場合と、既にdecode済みrawを採点するだけの経路も区別する。

### 次回の記録形式と確認限界

各指摘について、`baselineで再現 / revisionの対象hash / 対応箇所 / 人工確認のID・結果 / 解消または残存 / 実LFMで残る項目` を追記する。今回の段階で修正版の対象hashは未取得であり、R1〜R3はすべて修正版での再確認待ち。R2対策の報告受領は別欄に保持する。

実LFMのdecode、EOS、thinking境界、ロード後の精度・量子化実状態、custom model内部状態、Colab永続化・切断回復は引き続き未確認。人工fakeによる修正確認が完了しても、これらを登録済み互換性EXPの代替とはしない。主生成予算・主仮説・科学的効果の採否も変更しない。

この追記では新たなテストを実行していない。読取り専用の補助エージェント1件にR1/R2の回帰条件の抜けを点検させ、その結果を上の表へ反映した。補助担当もファイル編集・テスト・現行版承認を行っていない。編集は本報告と所有status JSONの2ファイルに限る。snapshotの到着を自動監視・起動する処理は作成せず、統括による次回起動を待つ。

## 2026-10-28 22:44 JST 追記：固定修正版の独立再レビュー

### 対象同一性

対象は `outputs/harness_review/SETUP-0020/review_revision/`。manifestのSHA-256は統括指定値 `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20` と一致した。列挙16ファイルすべてのbytes hashと、7コードファイルのsource map hash `1777df259af3fdd38cbdfebc2418e5d39f6d6d90b4935c112e09dcbd03a722c4` を照合した。確認終了後もrevision/baseline両方の列挙hashは変わらず、一時テストdirectoryも残っていなかった。

| 固定版コード | SHA-256 |
|---|---|
| `research_harness/adapters.py` | `c3e794e82430f3b084863084a8014b6f9d80135dce4f082641e794e10600da76` |
| `research_harness/core.py` | `c9052fc6644b827f0ff98c2c9b6f65c691022bae27f9f45e9c85cb9423baa03f` |
| `research_harness/runner.py` | `2fa6524ee05b014de6d41700ffd5012d93865c106e2b9890f1af75face361ba5` |
| `research_harness/quantization.py` | `d0f0d87f8c796f141768fc0023c83627b071c7e352091a13c3982551066aec47` |

baselineとの共通13ファイル中、7ファイルが変更、6ファイルが同一だった。変更はadapters/core/runner、adapter/coreテスト、2設定ファイル。同一は `__init__.py`、parser、入口スクリプト、parserテスト、2人工入力ファイル。quantization実装と量子化・回復の2テストファイルが追加された。baselineにあったAGENTS/計画/仕様文書の3ファイルは、新source-only snapshotの列挙外であり、baselineから削除されたという意味ではない。revision manifestにcontext文書のhashはあるが、今回の実行対象hash集合は列挙16ファイルである。

### 独立検証の証拠

主担当は `python -B -` からrevisionの絶対パスを `sys.path` 先頭へ設定して全suiteを実行した。`research_harness` とそのimport済み各moduleの `__file__` がrevision配下であることをassertした。**70 tests / 0 failures / 0 errors、4.588秒**。終了時の `sys.modules` に実 `torch`、`transformers`、`tokenizers` はなかった。実装担当が報告した70テストの再掲ではなく、固定版に対する独立実行である。

既存suiteにはdecode失敗・反復失敗、生成後prefix/予算/系列数の異常、0生成token、token-only回復、未捕捉試行、token/参照破損12条件、adapter情報4状態×4破損条件、量子化検査、EOS/予算/parser/登録ゲートの回帰確認が含まれる。件数だけで判断せず、対応実装とassert内容を読んだ。

主担当が追加した人工プローブは次の2件。いずれも既存のfake backendだけを用い、一時directoryをcleanupした。

| 追加プローブ | 観測 |
|---|---|
| token recordをcommitした直後、decode前に `KeyboardInterrupt` | 失敗時はgenerate=1回、decode=0回、status=`interrupted / save_tokens / token_capture_saved`。resume後は人工4課題全体でgenerate=4回、4行完了。最初のtoken recordのbytesは不変で、再生成されなかった |
| backend return後の `.tolist()` を失敗させhost capture不能にする | backend generate=1回、attempt=1行、token=0行。`generation_attempt_without_capture` を保存し、resumeは `no durable token capture` として自動再実行を拒否。捕捉不能の限界を正常な保存済み回復と区別した |

読取り専用の補助レビュー2件でも、同じ固定版のR2/R3を確認した。R2補助はTransformers側token-only分岐を人工decoderで通し、`load_model=False` の構築1回で保存token4件をdecodeし、generateなし・token bytesとattempt数不変を確認した。decoder metadata差異はdecode前に拒否、保存adapter metadata変更はbackend構築前に拒否された。R3補助は固定量子化12件・adapter12件の対象テストと、量子化宣言欠落/不正値7種類の追加拒否プローブを実施した。これら24件は全70件と重複する対象確認であり、別の新規24テストとして合算しない。

### 指摘の処置

以下の行番号はすべて今回の `review_revision/` 内である。基準版の再現事実を消さず、新しい対象に対する解消判定を追加する。

| 指摘 | 対応実装と確認 | 判定 |
|---|---|---|
| R1 / P1 | `adapters.py:283–313` が完全backend系列をcaptureとしてreturnし、prefix/系列数/予算検査とdecodeは315行以降。`runner.py:161–166` が生成前attemptとdecode前tokenを保存。`core.py:319–341` がattempt/tokenをhash付きappend/fsync。`runner.py:147–151` は既存tokenを再利用し、106–108行は未捕捉attemptの自動再実行を拒否。全suiteと追加中断/host-copyプローブで確認 | **ソフトウェア範囲で解消** |
| R2 / P2 | `core.py:233–247` がattempt/token/rawのadapter hashと証拠間の参照を照合。343–350行でadapter JSONを非空objectとして読む。result→rawも285–288行で照合。これは `runner.py:91` のRunStore入場時であり、98行の完了分岐、119行のdecoder、133行のbackend構築より先。全4状態の破損検査と人工Transformers分岐で確認 | **ソフトウェア範囲で解消** |
| R3 / P2、条件付き | `core.py:74,86` と `adapters.py:127,141` が必須 `quantization="none"` を検査。`quantization.py:47–126` は既知runtime/config signalと読取り不能を区別し、`adapters.py:96–99` で検出/検査不完了を `.to()` より前に拒否。381–382行で要求値と検査結果をmetadataへ保存。fakeによる不正状態拒否と正常状態保存を確認 | **既知signalの契約として解消**。実LFM非量子化の証明ではない |

R1では `model.generate` returnからhost変換・fsyncまでの窓は残る。この窓でtokenを失った可能性を、attempt記録と再開拒否によって明示する修正であり、全tokenをどんな強制終了でも保存する保証ではない。直接 `TransformersAdapter.generate()` を呼ぶ便宜APIは依然として永続化を担当せず、研究runは登録ゲートを通るCLI→runnerの経路を用いる。

R2のhashは破損・取り違えを検知する整合性確認であり、metadataと関連recordをすべて書き換える相手への認証ではない。R3の `inspection_complete` は列挙した既知signalを読み取れたという意味で、全parameterの表現を検査した意味ではない。

### 準備済み回帰条件との対応

| 準備ID | 今回の証拠 |
|---|---|
| RR-R1-01/02 | `test_harness_recovery` のsecond-decode、repeated-decode、all-token-onlyと、保存前後のassert。最初のdecode失敗もrepeated-decodeで通る |
| RR-R1-03 | 既存decode後raw保存前中断・parser失敗raw再利用、追加token commit直後中断、保存tokenと未生成課題の混在回復 |
| RR-R1-04 | prefix/予算/複数系列の保存後拒否と、0生成tokenの別扱い |
| RR-R1-05 | token journal/証拠参照の12破損条件。異常recordを未実行扱いにして再生成しない |
| RR-R2-01/02 | tokens-only/raw-only/mixed/completed × missing/changed/malformed/invalid JSONの16条件。別内容への置換はchanged内容のhash不一致として同経路で拒否 |
| RR-R2-03/04 | adapter→attempt/token/raw→resultのhash/参照検査、正常raw-only/completedのbackend不要回復、新規初期化失敗の段階記録、人工Transformers token-only回復 |
| RR-R3-01/02 | none契約・既知signal12テスト、adapter統合、不正宣言値の追加プローブ |
| RR-R3-03 | none以外の設定自体を拒否し、設定はimmutable identityへ含む。保存検査結果の変更もR2のmetadata hash検査で拒否。量子化対応を新たに承認したものではない |

### Colabへの受渡し判定と残る条件

**この固定ソースは、ソフトウェア確認範囲でColab担当へ受渡し可。** R1〜R3について今回再現する阻害不備はなく、追加の実装修正を必須とはしない。判定対象は上記manifest/hashの版であり、別の作業ツリーやarchiveを一括承認したものではない。

統括ログに残る旧47テスト版のsource bundleは、この判定の対象外。Colab担当は受渡すbundle/source mapを今回の版へ更新し、新規 `quantization.py` を含む7コードファイルと必要config/fixtureのhashを照合する。ソースを渡しただけで推論permitが得られるわけではない。

実推論前には、統括が固定したmodel/tokenizer revision・依存・設定・技術用データと正本EXPの事前記録、実ColabのGPU/dtype/VRAM preflight、永続出力先と回復手順を揃える。登録済みLFM互換性EXPには、実tokenizerのdecode/EOS/think境界、実GenerationConfig/custom generate、実精度と既知量子化signal、試行間内部状態、Drive/FUSEの保存・lock・切断回復が残る。これらは今回のfake確認で完了していない。主予算、標本数、科学的主仮説・効果判断も未採用のままである。

実装・snapshot・共有タスク表・正本ログは編集していない。本報告と所有status JSONだけを更新した。全実行はCPU・人工fixture/fake・標準ライブラリのみで、実ML/tokenizerロード、推論、研究データ評価、統計処理、依存導入、生成コード実行はしていない。
