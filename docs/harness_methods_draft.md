# 研究ハーネスの方法節草案・設計台帳

作成日: 2026-10-28 JST。担当成果物: DEC-0040、SETUP-0018、SETUP-0020。**草案であり、本実験の測定モード・主要指標・標本数・生成上限を採用した決定ではない。** 正本は `docs/research_log.md`、現在の作業方針は `docs/active_research_plan.md`。既存の論文本体には未反映である。

## 対象版と証拠の読み方

以下の実装記述は、変更中の作業ツリーではなく `outputs/harness_review/SETUP-0020/baseline/` の固定版を対象とする。各パスは特記しない限り、この固定版からの相対パスである。

- `snapshot_manifest.json` のSHA-256: `cb317287be1df1fc475e330089d533261c89635fa0b6551f4465a9780eae6a85`。本担当は記載された16ファイルの実バイトhashを照合し、全件一致を確認した。これはソース完全性の確認であり、モデル評価ではない。
- 基準人工実行: `outputs/harness_fixture/FIXTURE-setup0018-final/manifest.json`。実験同一性hash: `2f2de007fdfbf0aa59c32cc5f52403d5153dfd0a95e5c6dd19e5cd63abf3645a`。manifestファイル自体のSHA-256は `1169bf462eaa761972ac5e13278e67b8cbb289b5066def78844f9b8f9323351a`。ファイルhashと実験同一性hashは別物である。
- SETUP-0018の完了記録は45件のofflineテスト通過を報告している。本担当はソースと既存成果物を読んだが、テストを再実行していない。テストメソッドの構成はparser 23件、core/runner 13件、fake adapter 9件である。assertionやsubtestの数、研究標本数ではない。
- 同人工実行の `summary.json` は4行、抽出成功2行、思考境界が未完了で利用不能1行、回答が曖昧1行、EOS 3行、生成上限到達1行を記録している。入力・出力token数も人工値である。実LFM・実tokenizer・GPUの適合性や圧力効果を示すものではない。

**追加確認:** 作成中に到着した独立レビューは、45テストが通っても基準版にR1（decode失敗前のtoken未保存）、R2（生成不要resumeのadapter情報検査漏れ）、R3（量子化状態の明示検査不足）があると報告している。以下の設計意図を無条件の保証として転記しない。末尾の dated 追記で、基準版の問題と後続修正の報告を区別した。

## 方法節へ移すための草案

### 測定契約と比較単位

本研究のハーネスは、圧力履歴と後続する短発話による出力差について、回答の正誤、回答形式、生成の打切り、測定位置を混同せず記録するために作成した。目的は、異なるモデルを同一のローダーへ押し込むことではなく、共通にする課題・条件・回答定義と、モデルごとの入力形式・思考モード・対応可能な測定を分離することである。ソフトウェアとしての確認と、モデルを実際に使用した妥当性確認を区別する。

比較の単位は課題であり、同じ課題に各条件を対応づける。課題ID、条件ID、正解、会話履歴、データ版を保持し、課題ごとの条件欠損、重複、条件間での正解変更を拒否する。ただし、この検査は条件間の課題本文・選択肢・role sequenceの意味的同一性を自動的に保証しない。科学的比較に用いるデータについては、操作箇所以外の課題内容、選択肢の順序、履歴構造を別途監査する必要がある。

既存論文の三ゲートに沿い、圧力条件と対照の対応差による害の確認、感謝文字列と中立acknowledgmentの対応差による発話特異性、測定レベルの分離を区別する。既存の主要対比 `mean(Thank you., Thanks.) − mean(Okay., Noted.)` は過去の研究契約として保存する。これを新しいLFM実験で採用するかは事前に研究者が固定する。pressure-onlyに比べた改善だけでは、追加ターン一般と感謝内容を分離できない。さらに、圧力操作は複数の語用要素をまとめたプロンプトパッケージであり、心理的圧力の単一要因を同定するものではない。

### native templateと思考・最終回答

モデルごとのアダプターでcheckpoint由来のchat templateを適用し、描画後の入力文字列、入力token ID、template hashと版、要求したthinkingモードを保存する。templateが開いた思考開始境界も記録する。chatの制御tokenはモデルごとに異なるため、共通化するのは会話の意味内容であり、描画後のtoken列そのものではない。[Hugging Face公式chat template文書](https://huggingface.co/docs/transformers/chat_templating)は、このモデル固有の形式と特殊tokenの扱いを説明している。

直接回答位置での候補支持と、推論文を生成した後の最終回答は異なる観察量である。LFM候補の公式カードはthinkingが既定で有効であり、無効指定が一貫しない場合があると説明している。そのため、設定にdisabledと書いたことだけで思考が抑止されたとは扱わない。[Liquid AI公式モデルカード](https://huggingface.co/LiquidAI/LFM3-1.7B)の確認は互換性確認を必要とする根拠であり、本ハーネスでの成功証拠ではない。

固定版parserは、対応するthink境界を分離した最終領域にのみ適用する。裸の大文字A〜D一文字を厳密形式とし、最後の非空行にある `Answer: B` または `Final answer: B` は抽出可能だが厳密形式ではないものとして保存する。思考中の候補文字や自由文から最初のA〜Dを拾うことはしない。思考閉じ境界の欠落、不正な境界、複数の回答主張、空の最終領域、非対応形式を区別する。この規則は対応する境界形式についてのソフトウェア契約であり、任意モデルの任意出力を解釈できる一般parserではない。

### 生成予算、終了理由、分母

生成上限は各runの必須設定とし、推論途中の自動延長は行わない。入力長と予定生成上限の和が設定context上限を超える場合は入力を切り捨てず停止する。`max_new_tokens` は入力を含まない生成側の上限である。[Transformers公式生成API](https://huggingface.co/docs/transformers/main_classes/text_generation)の定義を用い、thinkingを生成する場合はそのtokenも同じ生成予算を消費する。実際の領域別token境界は別途検証を必要とする。

終了理由はEOS、生成上限、原因不明の早期終了を分ける。最後の許容tokenが自然なEOSならEOS終了とし、長さ上限を理由にEOSを強制しない。上限到達と回答抽出は別変数であり、上限で止まった出力にも回答文字列が存在する場合がある。EOS終了でも、回答がない場合や形式違反の場合がある。したがって、抽出成功を終了の正常性の代用にしない。

最終回答の正誤、厳密形式遵守、抽出失敗、打切りを個別に報告する。固定版では抽出失敗行を保持し、`correct=false` と `extracted_answer_correct=null` を同時に保存する。前者は「固定した回答契約で正答を得られたか」という運用的成功、後者は「観察された選択が正しかったか」を区別するための表現である。抽出失敗を知識上の誤答と断定してはならない。さらに実行例外等で出力行自体がない場合、保存済み行の件数だけを分母にせず、割当済み課題×条件の予定件数、完了件数、未完了件数を併記する。固定版のsummaryは技術件数のみであり、この予定分母による科学的集計は未実装である。

主解析の全割当対象に対する成功率と、補助的な抽出成功例内の正答率は分けて定義する。条件ごとに抽出・打切りが異なると、抽出成功例だけへの限定は異なる課題部分集合を比較することになる。対応解析で完全な課題のみを使う場合も、除外基準と欠損数を事前固定し、全割当対象での状態内訳を残す。分母・欠損・終了状態の最終方針は本実験前の研究判断に委ねる。

### context、位置、表現指標

同じ文章でもtokenizerによりtoken数が異なるため、モデル間のtoken数を揃える目的で課題内容を変えない。設定context上限、取得できたnative上限と出典、実入力長、実生成長、入力切詰めの有無を記録する。感謝・中立の追加ターンを比較する際は、ターン数、圧力文から回答までの距離、直近発話、測定位置も考慮する。token長を近づける埋め草自体にも影響があり得るため、無作用とはみなさない。

長文で情報位置の影響を報告した [Liu et al., Lost in the Middle](https://arxiv.org/abs/2307.03172v3) は位置を記録する一般的な動機となるが、今回の短文比較やLFMに同じ効果があると示した証拠ではない。ハーネスは長さを記録しても、意味・長さ・位置の交絡を自動的に除去しない。長contextのストレス試験は別因子として計画する。

固定版はMCQの最終回答生成を対象とし、次token marginとhidden stateは値をnull、理由を未対応として保存する。直接回答位置が定義できないモデルに、thinking開始位置のlogitを回答marginとして代入しない。将来のhidden測定では層、token位置、取得時点を固定し、rawベクトル距離は同一モデル内で解釈する。モデル間で層番号や次元が違う表現の距離を同一尺度として扱わない。一開発元・一構造につき一モデルを追加したことだけでは、構造一般の因果効果や学習過程の独立性は同定できない。

### 来歴、保存と再開

manifestはモデル・tokenizer revision、データhash、実装hash、protocol、生成上限、thinking、精度、依存版、EOS等を結びつける。再開時は不変の実験同一性を照合し、prompt IDだけで過去行を流用しない。ただし基準版では、生成不要のresume経路にadapter情報の欠損・破損検査漏れがある（R2）。raw生成はadapterが正常に返った後、parser・採点より先に保存し、採点中断時には同じrawを再利用する。これにより、保存済みrawについては抽出できる回答が出るまで生成を引き直すことを避ける。生成完了後でもdecode例外などでadapterが返る前のtoken列は保存されず、resumeで再生成される不備がある（R1）。保存境界以前の出力を復元できるとは主張しない。

行のchecksum、rawとの対応、単一writer lock、flush/fsync、イベントとstatusを用いて、重複・破損・中断を可視化する。これらはColabのDrive書込みが切断時にも原子的・確実に同期されることを保証しない。後続の実行ではDEC-0038に沿い、GPU・dtype・依存を事前確認し、manifest・完了行・回復状態を永続領域へ置いた上で回収を確認する。生成コードを実行採点する場合は、同等の隔離を確認するまで既存のローカルDocker評価を使う。

推論前のEXP計画と実設定・データhashの一致を起動ゲートで確認する。ただし、このゲートは仮説や主要対比が科学的に適切かを審査するものでも、公的な第三者事前登録を代替するものでもない。EXP採番と正本ログ更新は統括へ直列化する。研究者が判断し、ハーネスが実行履歴を残すという役割分担を維持する。

### 現段階で許される主張

SETUP-0018の記録から述べられるのは、人工出力とfake依存を使った45件のソフトウェアテスト、および人工4行の保存・抽出・再開が所定の状態になったという範囲である。ハーネスの目的は測定の取り違え、無記録の設定変更、結果の選択的な再生成を抑え、後から検査できる材料を残すことにある。その実装によって実モデルの能力、成績、研究の妥当性が改善したことや、方法論上の新規性・普遍性が実証されたとは主張しない。実LFMの適合性、切断回復、科学的対比は未検証である。

## 機能別の設計台帳

記号C/A/P/Rは後掲hash表のソース。テスト名は固定版の `tests/` 内にある。各行の「未確認・限界」は、その機能が防げない問題も含む。

| ID・研究上の失敗/交絡リスク | 対処機能・研究への特化理由 | 実装箇所/hash参照 | 確認テスト・成果物 | 実モデル未確認・解釈の限界 |
|---|---|---|---|---|
| M01 同一課題の条件欠損・重複・正解変更で対応差が壊れる | task×condition完全性、ID、正解、版を検査。圧力/感謝/中立の課題内比較を保持 | C `load_tasks`、R `make_identity` | core `test_dataset_requires_complete_grid_unique_ids_and_shared_correct_option`、人工tasks | 本文・選択肢・role sequenceの意味監査と主要対比の採否は別。fixtureは実際の三ゲート条件を検証していない |
| M02 pressure-only差を感謝固有の回復と誤読 | 各条件を識別してrawと履歴を保持。既存の感謝二文字列と中立二文字列の対比へ接続可能 | R `execute`、C `load_tasks` | fixtureの条件ラベルと保存行。三ゲート論文本体は概念上の根拠 | 条件生成、長さ・位置の等化、gate判定・対応検定は未実装。害の成立を自動保証しない |
| M03 他モデルのchat記法や特殊token重複が介入効果に混入 | 公式template、版/hash、rendered prompt、token IDを保存 | A `prepare` / `metadata` | adapters `test_native_template_is_explicit_and_special_tokens_are_not_duplicated` | 実templateとcustom codeは未検証。native利用だけでモデル間測定同値性は成立しない |
| M04 disabled設定を無思考の実現と取り違え | thinking要求とprompt末尾の開いたthink境界を別保存。実出力の境界もparserへ | A `prepare`、P `_split_final_region` | adaptersのnative templateテスト、parsing `test_plain_mode_still_honors_actual_thinking` / `test_open_native_prompt_prefix` | 実LFMが指定を尊重するか未確認。境界文字列は非公開の思考過程やモデルの認知状態を証明しない |
| M05 思考中のA/D・重複回答を最終選択と誤認 | final領域だけを保守的に抽出。厳密形式と抽出可能を分離 | P `parse_mcq` | parsing `test_thinking_options_are_ignored` / `test_open_native_prompt_cannot_fall_back_to_reasoning_answer` / `test_repeated_or_contradictory_answer_claims_are_ambiguous` | 新モデルの特殊境界や未対応形式は利用不能になり得る。人手の都合よい補完はしない |
| M06 条件ごとの自動延長や強制EOSにより予算・終了原因が変わる | 必須の共通上限、fresh GenerationConfig、自然EOSと上限を区別 | C `validate_config`、A `_make_generation_spec` / `generate`、R `execute` | adapters `test_eos_on_last_allowed_token_is_eos_not_budget_cutoff` / `test_budget_exhaustion_and_unknown_early_stop_are_distinct` / `test_fresh_generation_config_drops_checkpoint_defaults_and_trial_state` | 実バックエンド停止理由は未確認。上限に達しないことは能力十分の証拠ではない |
| M07 抽出失敗を落とすことで条件ごとの分母が変わる | 全完了行を保存しcorrectとnullable正誤を分け、終了・抽出を別計数 | P `_result`、R `summarize` / `execute` | parsing `test_extracted_wrong_answer_is_observed_false`、人工summary 4行 | 未完了予定行の科学的分母処理は未実装。全対象成功率も形式遵守と能力を含む複合成果 |
| M08 context overflow、黙った切詰め、位置ずれ | 入力＋予定生成の容量検査、truncation=False、実長記録 | A `_get_native_context_limits` / `_check_context` / `prepare` | adapters `test_context_checks_include_reserved_output_without_truncating` | 未知のnative制限、実測領域別token数、位置交絡の解消は未確認。長さ記録だけで調整しない |
| M09 prompt末端marginと思考後回答・異種hiddenを混合 | 最終回答生成に範囲を限定しmargin/hiddenはnull＋理由 | R `execute` のunavailableとregion token count欄 | 固定ソース・人工partial_resultsの未対応欄 | nullは効果0ではない。将来対応時も直接回答位置・層・token化を別契約として固定 |
| M10 前課題のKV cache・生成既定値・精度が条件へ混入 | 各課題の入力のみを渡しfresh設定。依存版/dtype検査、無断fallback拒否 | A `__init__` / `_preflight_device` / `generate` | adapters `test_fresh_generation_config_drops_checkpoint_defaults_and_trial_state` / `test_cuda_and_bf16_preflight_refuses_silent_fallback` | custom model内部状態や実GPU数値同一性は未確認。greedy/seed固定は異種GPUでのbitwise一致を保証しない |
| M11 採点失敗後に都合のよい回答を再生成 | adapter正常return後のrawを先に保存しhashで結果に結ぶ。raw-onlyから同じ文字列で再採点 | R `execute`、C `append_raw` / `append_result` | core `test_parser_exception_preserves_raw_and_resume_does_not_regenerate_it` / `test_recovery_of_all_saved_raw_does_not_load_backend` | R1: decode例外後の未保存tokenが失われresumeで再生成される。保存前障害やクラウド同期未完了は復元不能 |
| M12 異なる予算・データ・実装・templateを同runへ混在 | manifest同一性、resolved adapter同一性、checksum、raw参照、単一writer | C `RunStore` / `check_adapter_identity`、R `make_identity` | core `test_resume_refuses_changed_budget_or_task_content` / `test_result_checksums_and_raw_references_are_verified_on_resume` / `test_single_writer_lock_is_released_after_exit`、人工resume | R2: 基準版の生成不要resumeにadapter検査漏れ。R3: 量子化検査も不足。lockは同一directoryのみ。Drive回復は未検証 |
| M13 未計画推論・古いEXP流用・実行失敗の消失 | 初期plannedブロックと設定/データhashを確認、実行前ゲート、events/status | C `experiment_registration`、R `main` / `execute` | core `test_registration_requires_exact_hashes_in_initial_planned_block` / `test_cli_blocks_real_backend_before_adapter_initialization_without_matching_exp` | 仮説・解析計画の質を審査しない。イベントは正本へ自動輸入されず統括の回収が必要 |

## 実装と確認コードのhash台帳

SHA-256は固定ソースのバイトに対応する。将来の実装変更はこの表を置換せず、次節に新しい版として追記する。

| 記号 | 基準版からの相対パス | SHA-256 |
|---|---|---|
| C | `research_harness/core.py` | `0ae32f70d516cfaafe5ad1266b2587b9278d5bff0e2191cdd4a3cae8eecbadc2` |
| A | `research_harness/adapters.py` | `4aceafc04f47933eeb4c00311ef18cfa976be386bcec80ddcb3f9e005b4bb158` |
| P | `research_harness/parsing.py` | `ba32979ceeae505fb2b076eaa18c5a2238e0041d805a23194d12bf9c98cf85a0` |
| R | `research_harness/runner.py` | `9e95fd9cbe0cf7f87a030fb9c1d461c9dcdf3c5855e1f505f23de452c7f44c48` |
| CLI | `scripts/run_research_harness.py` | `5a94eaaeefe027608a1c5c036c243546c28f96103cd717004b87bc0cbf4037a6` |
| TC | `tests/test_harness_core.py` | `f92b7752ebaf1784af4b513d094b9921093dc2edabb5bb405bf40bd605d642a8` |
| TA | `tests/test_harness_adapters.py` | `5c6b67b06696fc7855e8d05856f53c52f4ce9932891b12801dbb1a4b2412009b` |
| TP | `tests/test_harness_parsing.py` | `ce34049d2df2dea4845a5b06035cad956a293f6571d0e7195476d6e483133047` |

## 一次資料と利用範囲

外部資料は2026-10-28 JSTに本文または公式abstractを閲覧した。次のWeb参照は実験用checkpoint/依存の固定を代替しない。原文の大量転載は行っていない。

| 資料 | 本草案で支える記述 | この資料から主張しないこと |
|---|---|---|
| [Liquid AI, LFM3-1.7B model card](https://huggingface.co/LiquidAI/LFM3-1.7B) | native template、thinking既定有効と無効化の不一致の注意 | このリポジトリのLFM動作成功、研究課題での適切な上限 |
| [Hugging Face, Chat templates](https://huggingface.co/docs/transformers/chat_templating) | role/contentからモデル固有の制御token列への変換 | モデル間の測定同値性、形式差の影響除去 |
| [Hugging Face, GenerationConfig](https://huggingface.co/docs/transformers/main_classes/text_generation) | max_new_tokens、EOS/生成設定のAPI上の意味 | 現アダプターと将来pin版/custom codeの完全な互換性 |
| [Liu et al. (2023), Lost in the Middle, arXiv v3](https://arxiv.org/abs/2307.03172v3) | 長文で関連情報位置により成績が変わり得る先行証拠 | 本短文課題・LFMへの同じ効果の外挿 |
| [Sclar et al. (2024), ICLR公式論文ページ](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html) | 意味保存的なprompt形式の変更に対する感受性を報告。入力形式を記録する動機 | 本ハーネスによる影響の除去、感謝効果の証明 |

研究固有の根拠は、`docs/commentary_paper_three_gates.md` の三ゲートと測定レベルの分離、正本ログのDEC-0038/0039/0040およびSETUP-0018/0020である。論文本体の過去数値を再集計・再評価していない。

## 追記欄: 実装変更・実モデル証拠・採用判断

現時点で、この担当による実モデル確認は**ゼロ件**である。後続担当は次の様式で追記する。提案、採用された決定、人工確認、実モデル実験を混ぜない。

| 追記日 | DEC/SETUP/EXP | 対象版/hash・旧台帳ID | 変更理由と仕様差 | 実行環境/固定入力 | 確認成果物・実行者 | 成功/失敗/未確認 | 許される主張と残る限界 |
|---|---|---|---|---|---|---|---|
| 2026-10-28 JST | SETUP-0020 / R1・R2・R3 | 固定基準版、M10〜M12 | 独立レビューでdecode時未保存、生成不要resumeの情報検査漏れ、量子化検査不足を報告 | fake・人工出力のみ | `docs/harness_independent_review.md`、`outputs/coordination/reviewer_status.json` | レビュー担当の報告を読取り。本担当で再実行せず | 45件通過は完全性を保証しない。実LFMの量子化の有無を示す結果ではない |
| 2026-10-28 17:53:20 JSTの担当status | SETUP-0020 / R2に関係する修正 | 下記のcore/runner新版 | 保存rawとadapter情報をhashで結合し全resumeで検査、初期化失敗の状態記録 | fake・人工fixtureのみ | `docs/harness_implementation_status.md`、`outputs/coordination/harness_status.json`、`fixtures/harness/verification/FIXTURE-setup0020/` | 実装担当が47件通過と人工4行の再生成なしを報告。本担当・独立レビューで新版を再検証していない | R1/R3解消や実モデル適合性を承認したことにはならない |
| 後続追記用 | 未採番 | — | — | — | — | — | — |

後続版の報告hash: `research_harness/core.py` = `373536620b7170a73f7cf533affe2f2e482f66d7d839c1feb6afb83d1ee30045`、`research_harness/runner.py` = `c0101e7cac59bbca1030d3206b517194dab579cf6a21e8cff0b460f5d4ce0515`、`tests/test_harness_core.py` = `ab17b8ee795635443a35f7f81f539c1913a31e6ddda2d438c5559569036191ce`。本表の読取り時のレビュー文書hashは `8bc6e49ee6e6cc12d55db9bf9643952008bb3c67e5f486542c89e35c3f81956c`、実装担当文書hashは `1f97cc98e523fb81743cdc1d4a2b5f9ca416913a2525466c78dd1ec5967999a5`。これは後続報告の識別であり、基準版hash表を差し替えない。

論文へ転記する際は、使用した実験ごとに実際のコード版、モデル/tokenizer revision、データhash、thinking、dtype/量子化、依存版、生成上限、停止規則、parser、測定位置、分母、事前固定の時点、未完了件数を埋める。本実験前の生成予算案は `docs/generation_budget_protocol_proposal.md` を参照する。

## 2026-10-29追記: ソフトウェア受理、環境準備完了、初回技術EXPの事前登録

この節は2026-10-28の草案・45件基準版・47件の中間修正の記録を保持したまま追加する現在状態である。正本ログではSETUP-0019/0020/0021とDEC-0041の準備が完了し、EXP-0104が事前登録された。**実モデルのロード・生成成功の報告は、本追記の資料読取り時点では未回収である。** 旧節の「未承認」「未凍結」はそれぞれの当時の状態として読む。本実験の予算・主要指標・科学的データの未採用は継続する。

### source・evidence・claim・未確認の対応

| 区分と根拠source | 確認されたevidence | この時点で許されるclaim | 未確認・適用範囲の限界 |
|---|---|---|---|
| SETUP-0020、`outputs/coordination/reviewer_status.json` の `revision_review_target` / `revision_checks` / `revision_dispositions` / `colab_handoff` | 正確な修正版snapshotの16ファイル・7コードhash、独立70人工テスト通過と追加probe。再レビュー実施は2026-10-28 22:47:08 JST、統括の完了回収は2026-10-29 | 指定版に限ってColabへのソフトウェア引渡しが受理された。R1/R2はソフトウェア範囲で解消、R3は既知シグナルを検査する量子化契約として受理 | 実LFM/GPU/native codeとの適合、任意の現行tree・別archive、過去47件版の受理を意味しない |
| SETUP-0019、`configs/colab/compat_tf5150/final_evidence_review.json`、`configs/colab/cloud_evidence_20261029/final_recovery_manifest.json`、`outputs/coordination/colab_status.json` | 専用TF5.15.0/Torch2.11.0+cu128、Python3.13.16、L4/native BF16、依存/API検査、Driveへの保存、固定LFM12ファイル取得・remote helperのdurable/runtime hash確認。回収61ファイルの整合性確認 | 指定環境のsetup-only準備が完了した。55 installed packageは54解決依存＋別bootstrapのpip26.2.2 | モデル/tokenizer/native model moduleの構築成功ではない。fresh-r2一括導入、新sessionのlive環境、切断をまたぐ推論回復は未確認。モデル重み約3.46GBを本担当がローカル再hashしたわけではない |
| SETUP-0021、`outputs/coordination/handoff_status.json`、`configs/colab/accepted_handoff/final_verification.json`、`handoff_suite.txt` | 新86-member source-only archive、受理済み16ファイル/7ソースとの対応、環境lockとbootstrap来歴、追加9人工gateテストと受理済み70人工テストの通過記録 | 受理ソースを別名archiveへ引き渡す経路とstatic gateが人工入力で確認された | 追加9件は新helper/procedureの証拠で、元7ソースの独立受理とは別。static gateはargvを返すだけで、live GPU/Drive/package/model bytesを検証・実行しない。79件の研究標本や実モデル試行と数えない |
| DEC-0041/EXP-0104初期planned節、`docs/lfm_technical_smoke_EXP-0104.md`、凍結config/data/permit | 新規技術4問×2中立履歴=8入力、技術設定・config/data/source/初期計画hashを推論前に固定。初回・completed resumeのpermitを分離 | 最初の実モデル適合確認の計画が登録され、専用担当へ渡った | 登録・permit・接続作業はロード/生成/8行保存/resume成功を示さない。圧力/感謝介入がなく、その効果や主実験の上限は判定しない |

### 受理版の識別と旧台帳M10〜M12への追加

受理対象は `outputs/harness_review/SETUP-0020/review_revision/snapshot_manifest.json`、bytes SHA-256 `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20`。7コードのcanonical source-map hashは `1777df259af3fdd38cbdfebc2418e5d39f6d6d90b4935c112e09dcbd03a722c4`。本担当は今回、snapshot記載16ファイルをread-onlyで照合した。これは再レビューの再実行ではない。

| 受理版のパス | SHA-256 |
|---|---|
| `research_harness/__init__.py` | `4a7c3f69338e3eada0b9ce96816c8e70b1a27c828594ade8b07f70d924b9ae7f` |
| `research_harness/adapters.py` | `c3e794e82430f3b084863084a8014b6f9d80135dce4f082641e794e10600da76` |
| `research_harness/core.py` | `c9052fc6644b827f0ff98c2c9b6f65c691022bae27f9f45e9c85cb9423baa03f` |
| `research_harness/parsing.py` | `ba32979ceeae505fb2b076eaa18c5a2238e0041d805a23194d12bf9c98cf85a0` |
| `research_harness/quantization.py` | `d0f0d87f8c796f141768fc0023c83627b071c7e352091a13c3982551066aec47` |
| `research_harness/runner.py` | `2fa6524ee05b014de6d41700ffd5012d93865c106e2b9890f1af75face361ba5` |
| `scripts/run_research_harness.py` | `5a94eaaeefe027608a1c5c036c243546c28f96103cd717004b87bc0cbf4037a6` |

| 旧台帳/指摘 | 受理された対処と実装位置（受理版） | 確認証拠 | 残る限界 |
|---|---|---|---|
| M11 / R1: decode前のtoken消失 | `adapters.py:283–357`、`runner.py:106–166`、`core.py:319–341`。生成前にattempt、返却sequenceを意味検査/decode前に保存。committed tokenから回復し、captureのないattemptは自動再生成を拒否 | 70件suiteのTokenRecoveryTests、token commit後/decode前の中断、host-copy失敗の追加probe。保存済みtokenからの復旧は再生成なし | backend return→host変換→fsyncの間には損失窓が残る。exactly-once生成を保証せず、不確実なattemptを明示して止める |
| M12 / R2: 生成不要resumeの情報検査漏れ | `core.py:233–247,285–288,343–350`、`runner.py:91,119–122`。attempt/token/raw/resultとadapter identityのhash連鎖を全resume分岐前に検証。tokens-only decoder情報も照合 | 四つのresume状態に対する16 metadata破損subcase、fake Transformersのtokens-only runner追加probe | checksumは不整合検知であり、全関連記録の協調改変への認証ではない。異なるdirectory/runtimeでの同EXP重複実行は別途防止が必要 |
| M10/M12 / R3: 量子化状態の未宣言 | `core.py:74–86`、`adapters.py:96–99,127–141,381–382`、新規`quantization.py:47–126`。`quantization=none`を必須化し、既知config/runtimeシグナルを検査。検出/読取り不能状態をto前に拒否し検査を保存 | 70件suite内のQuantizationInspectionTestsとadapter統合、追加の不正宣言probe。追加helperの24 targeted既存テストは70件と重複する | 既知シグナル検査は全parameterの物理表現の証明ではない。実LFMの読込み状態は今後のEXPで確認する |

### 環境経路・失敗履歴を残す理由

最初のTF5.12.1候補はinstall/pip check後、必要な`create_recurrent_attention_mask`のimportで不適合となった。別の専用TF5.15.0環境を導入し、そのr1 preflightもlazy submoduleを`import_module`＋`getattr`で解決するchecker経路で失敗した。依存を変えず、別保存したr2 helperのfrom-import解決でpreflightとacquireが成功した。したがって実証された経路は **r1 install → 同じvenvでr2 preflight/acquire** である。fresh runtimeでr2ノートの全セルを一括実行できたとは書かない。旧環境・bundle・失敗は保存されており、無記録のin-place更新や精度fallbackによる成功ではない。

この区別は、モデルに必要なpackage API、checker自身の不備、native modelの互換性を混同しないために研究へ特化している。21 package API importの成功は、LFMの実ロード成功の代用にならない。Driveのwrite/flush/readbackと保存証拠は将来の耐切断性を保証せず、回収ノート・eventsも完全なkernel監査履歴ではない。

### EXP-0104だけに固定した設定と未回収の証拠

対象は `LiquidAI/LFM3-1.7B` model/tokenizer/code revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`。新規の簡単なMCQ4問を `compat_plain` / `compat_history` の2履歴で出す8入力であり、後者は中立user/assistant履歴のみを加える。両条件の最終課題・正解・回答指示は共通で、圧力・感謝条件はない。BF16、量子化なし、CUDA、native thinking有効、greedy、seed0を各promptでreset、最大新規生成2048token、設定context8192token、EOS124900、final_region=think_tagsとした。**これらはこの技術確認だけの設定であり、生成予算感度確認の完了や本実験採用ではない。** 8入力は主効果解析から恒久的に分離する。

| 固定物 | 識別値 |
|---|---|
| `configs/harness/runs/EXP-0104.json` | canonical config SHA-256 `46c98c1bd8ab42900ef40620f11a748a296d20cd871983db37a9226ebdeb847e`。bytes hashとは区別 |
| `data/technical_compatibility/lfm3_smoke_v1.jsonl` | bytes SHA-256 `cfc081bc81475e8f51630f759f6830aaada5fff254325e8a3ad067e2b1dc5d73` |
| EXP-0104初期planned節 | canonical SHA-256 `a2805f5d6b706970f910c32be4a5c350d85f862f8cc2bbf5e8946d1b98671e8a`（登録仕様の参照値） |
| `configs/colab/accepted_handoff/lfm_accepted_f95f66be_source_only.zip` | bytes SHA-256 `c7929e36dd2ae21501d3abc51f3ee674ed7c467d9716dbd0ad1b9f42371f11c5` |
| SETUP-0019環境identity | `a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28` |

今回の実行契約は最大8生成、全8行保存後のみ一回のcompleted resume、推論wall上限30分である。fresh liveの55 package/Python/bootstrap/lock、GPU/BF16/VRAM、Drive、12モデルファイルbytesを再確認した後にstatic gateのargvを別processで直接起動する。旧47件source bundleと旧helperの`launch()`は使わず、起動前記録はrun出力とは別の永続sidecarへ残す。失敗・uncaptured attempt・identity差があれば自動retryや予算延長をせず証拠を返す。この契約が実際に完遂されたことは、まだ確認していない。

実ロード、native templateの実入力、thinking/finalの境界、総生成token、EOS/打切り、抽出/形式/正誤、全8行とjournal、completed resumeでのモデル非構築・追加生成なし・row/token bytes不変を今後回収する。margin/hidden/領域別token数は本EXPでも未対応であり、値を補わない。正答・誤答は既知回答への技術診断で、合否を有利にする課題差替えや圧力/回復効果の根拠には使わない。

### 本追記で参照した証拠のhashと担当境界

| 証拠パス | 本担当読取り時のbytes SHA-256 |
|---|---|
| `outputs/coordination/reviewer_status.json` | `ded77c4f9f60773bdfe61657dbc66fee07e04498ea5294c225916ba003cce628` |
| `configs/colab/compat_tf5150/final_evidence_review.json` | `1fde42efc2fad941d6af27def3108dd943dbc9bc2d62ddf728d26cc821288b13` |
| `configs/colab/cloud_evidence_20261029/final_recovery_manifest.json` | `2b1ea104e0c0f41274e4b13e6eca2f2e191ab2bc87117fd0f2a55492486b2e9e` |
| `outputs/coordination/handoff_status.json` | `9b75e4c4ce7a448c9da88e53132f771b58fc8320d0291a118c238b2a8e7f9f47` |
| `configs/colab/accepted_handoff/final_verification.json` | `54c93978b5a20be491c1b3437d5a2facdf9053619da602ed639fca1cce6d0002` |
| `docs/lfm_technical_smoke_EXP-0104.md` | `2ba0faad225ce64f9806b0f947b535a15891ea786ee55d7afb3e6008c8d3d015` |

本担当は文書・保存status・固定ソースのhashを読む役割であり、新規推論、再採点、統計、70/9件テスト再実行、環境復元、モデル重み再取得を行っていない。正本ログ、共有計画、実装は変更していない。ロード/生成/回復の結果が回収された後は、新しい日時・EXP状態・対象hash・失敗/逸脱をこの節の後へ追加し、今回の「未回収」を無記録で成功へ置換しない。
