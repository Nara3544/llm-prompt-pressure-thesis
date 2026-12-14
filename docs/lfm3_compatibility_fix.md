# SETUP-0022: 固定LFM3/Transformers互換処理の隔離提案

2026-10-29 JST。状態は `ready_for_independent_review`。この文書・所有status・`configs/colab/lfm3_compatibility_v1/`が担当成果物。正本ログ・採番・現行ハーネス・既存テスト・凍結snapshot・他担当statusは編集していない。統合・独立承認・実モデル互換性確認は未実施。

## 観測と仮説の境界

EXP-0104の回収済み `attempt_20261029T101447Z-020ad94f/experiment/status.json` は `generate_tokens`、`KeyError: 'linear_attention'`、attempt 1・token capture 0・completed 0。nativeモデル構築とCUDA/BF16配置までは観測されている。内部tracebackは保存されていない。以下は静的な契約衝突の説明であり、実際に752行で失敗したと断定しない。EXP-0104を再開・再生成しない。

一次資料は固定revisionの保存済みLFMソースと、今回テキスト取得した公式TF v5.15.0ソース。すべて `configs/colab/lfm3_compatibility_v1/evidence/` に原bytesで保存し、hashをmanifestへ凍結した。`config.json`のhashは取得済み `tf5150/model_acquisition.json` と一致する。実コードとしてimportしていない。

| 資料 | 静的に確認した契約 |
|---|---|
| [固定config.json](https://huggingface.co/LiquidAI/LFM3-1.7B/resolve/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/config.json) | 24層の型はconv/full_attention/sliding_attention |
| [固定configuration_lfm3.py](https://huggingface.co/LiquidAI/LFM3-1.7B/resolve/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/configuration_lfm3.py) 83–109行 | native configはsuper post-initへ進み、独自検証はliteral convを許容する |
| [TF configuration_utils.py v5.15.0](https://github.com/huggingface/transformers/blob/v5.15.0/src/transformers/configuration_utils.py) 91–100、524–543行 | custom configのlegacy remapはconvをlinear_attentionへ変える |
| [固定modeling_lfm3.py](https://huggingface.co/LiquidAI/LFM3-1.7B/resolve/40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd/modeling_lfm3.py) 501–530、638–641、725–752行 | mask作成はliteral convを登録し、forwardはconfigのlayer_typeでmaskを引く。他にもconvとの比較がある |
| [TF cache_utils.py v5.15.0](https://github.com/huggingface/transformers/blob/v5.15.0/src/transformers/cache_utils.py) 1218–1232、1694–1727、1773–1786行 | convとlinear_attentionを両方受理し、両方がLinearAttentionLayerを使う。cache key追加だけではLFM側の複数契約は揃わない |

この組合せでは、変換された設定からLFMのmask辞書へlinear_attentionでアクセスする衝突が有力。内部フレーム、実際のロード直後の型、第一forward中の進行はEXP-0104から復元できない。今回取得したGit tagのソースbytesと、Colabの実インストールbytesの一致も未確認であり、将来のgateで照合する。

## 分離した実装

承認snapshot manifest `f95f66beb6b9b2ae590e9a1671c4b1587473caf272d575d2b2bd7cace45b0c20` の全16ファイルをhash検証して `proposal_tree/` へコピーした。変更はruntime 3ファイルと新互換module、追加テスト1ファイル。完全なunified差分は `diff_from_accepted.patch`。`proposal_manifest.json` は新8 runtimeソース、全テスト・設定・fixture、公式証跡、検証ツールのhashを持つ。

1. model設定に `compatibility: {"id":"lfm3-native-layer-types","version":1,"enabled":true}` を明示する。対象model/tokenizer ID、両revision、TF5.15.0/Torch2.11.0+cu128、trust_remote_code/local_files_onlyが正確でなければ、backend import前に拒否する。このLFM IDをopt-inなしで実行する旧経路も拒否する。他モデルのopt-inなしのロード経路は維持する。
2. ローカルcacheからconfig JSONとnative3ソースを解決し、TF configuration/cacheソースも含めた計6ファイルのexact SHAを確認する。未知revision、欠損・余剰source、hash差は拒否する。実際に構築したconfig/model/cacheのclass名・module・source path/hashを別途観測し、動的moduleとしてコピーされたmodel sourceとconv siblingも確認する。
3. **将来登録された実行でのみ** AutoConfigをロードする。その直後の型・class来歴をdurable eventへ保存する。native型そのもの、またはconvだけをlinear_attentionへ変えた完全な既知remapに一致する場合に限り、メモリ上のconfig.layer_typesを固定JSONのnative24層へ戻す。部分変換、未知型、他のcheckpoint構造フィールドの変化は拒否する。このconfigを明示してモデルを構築し、直後に再照合する。
4. モデル構築後のresolved config全体を固定する。各生成前にsource hashと設定を再確認する。各promptに新規の空DynamicCacheを構築し、前後のnative型・設定を照合する。24層のcache classと空状態を確認し、generate直前にも照合する。conv cacheの空状態はTFのper-state辞書で確認する（attention cacheの`is_initialized`とは別の契約）。cacheはprompt間で保持しない。既存の「cacheを渡さない」方式から、**対象opt-in経路だけ**明示的なfresh cacheを渡す方式へ変える点は、独立レビューと新EXPで確認が必要。
5. nativeファイル・重み、共通PreTrainedConfig、TFのmappingは変更しない。cache無効化、mask alias、dtype置換、量子化、依存更新、生成予算変更は行わない。未知状態での自動修復はせず停止する。

dtype・thinking・予算・EOS等は既存の明示設定・gate・manifest契約をそのまま使う。この提案は新EXPの設定や実行permitではない。既存のLFM exampleも承認bytesを保持しており、opt-inを加えていないため、提案treeではそのままの実行は拒否される。

## 不変同一性と失敗記録

`manifest.identity.compatibility_contract` にID・版・適用要求・native/resolved型・計6ソースの期待SHAを記録し、`code_sha256` は追加moduleを含む8ソースを列挙する。adapter identityにはさらに適用状態、実解決source path/SHA、model/config classのmodule/path/SHA、resolved config hashを入れる。各attempt/token/raw/resultは従来どおりadapter identityとmanifest identityのhash鎖に結び付く。異なる互換版・source・設定でのresumeは拒否する。実パスもadapter identityへ含めるため、配置先が変わるresumeは保守的に拒否され得る。

runnerはconstructorへdurable診断callbackを渡す。source検査、設定ロード直後、モデルロード直後、型の復元、cache構築前後、generate直前の観測がappend-only eventsへfsync保存される。constructorが途中で例外になっても、それ以前の観測は残る。例外では`traceback.format_exc()`の全内容をfailure/interruption eventとstatusへ保存する。連鎖例外も保持し、後の再開拒否がstatusを更新しても最初の失敗eventは残る。永続先自体のI/O障害やプロセス強制終了まで完全なtraceback保存を保証するものではない。

既存のattempt-before-generation、tokens-before-decode、raw-before-score、single-writer lock、immutable identity、uncaptured-attemptの再生成拒否は維持した。token-only recoveryはsource契約とtokenizer metadataを検証し、torch/native config/model/cacheの構築を要求しない。既存rawだけの回復、completed resumeのbackend省略も維持する。

## 人工検証と証拠

コマンド: `python -B configs/colab/lfm3_compatibility_v1/verify_proposal.py`。

承認版のコピー直後に70件成功。提案は既存70件＋追加19件の計89件が成功した。最終の時間・Python版・結果は `verification/test_result.json`、個別結果は `verification/unittest.txt`。実torch/transformers/transformers_modules/native LFMのimportを止めるtripwireを入れ、該当moduleの実importは0件。CPU人工fixture/fakeだけで、AutoConfigを含む実native構築・tokenizer/model load・forward/generate・データ評価・統計・MLインストールは行っていない。

追加検査はexact gate、非対象経路、source集合/hash差、動的class source差、未知/部分layer remap、構造設定差、モデル/cache構築時の型変化、生成前の設定/source変化、fresh cache、token-only metadata対応、manifest/source/compatibility差のresume拒否、constructor診断、連鎖traceback、uncaptured attemptの再開拒否を確認する。既存70件はtoken回復・raw回復・decode失敗・破損journal等を含む。

途中の人工検査は87件中2件が、新規テストのWindows既定cp932読取りでUTF-8 traceback内の日本語pathを解読できず失敗した。新規テストにencodingを明示して修正した。静的最終照合ではconv cacheがattention用`is_initialized`を持たない点を確認し、nativeのper-state状態に合わせて検査とfakeを修正した。履歴は `verification/test_history.json` に残す。成功したfake検査だけでnative互換性成功とは扱わない。

最終sourceでの一回目の全件検査では、既存recoveryテストの`os.replace(.status.json.tmp, status.json)`がOneDrive配下で一時的なWinError 5となった。失敗の全出力と結果JSONを `verification/*failed_winerror5*` に保存し、runtimeやテストの変更をせず同じ全件コマンドを再実行した。89件、失敗0・error0、8.188秒で成功。Windowsのファイル競合まで修正済みとは主張しない。

## 引渡しと次の確認

所有status: `outputs/coordination/lfm_compat_fix_status.json`。統括へ返すログ更新案は `proposed_log_update.md`。正本への取り込みは統括が行う。

- 独立レビューは凍結manifest・diff・ソース・fixtureを照合し、局所復元、明示fresh cache、source map、resume、診断が契約を満たすか判断する。期待結論を前提にしない。
- 承認後の統合は現行ownerが行い、既存bundle/controller/gateの新8ソース対応とexact hashを別途確認する。旧7ソースbundle/EXP-0104 permitは再利用しない。
- 新EXPを正本へ先に登録する。固定環境・durable保存・重み検査を再実施し、まず実インストール6ソースhashと、実AutoConfigのロード/復元/モデル構築後の型・classを確認する。gateが拒否した場合は停止して証跡を回収し、未知差を黙って許容しない。
- fresh cacheのnative実構築、標準generateが渡された空cacheを受理すること、初回prefillと継続tokenで型/状態が合うこと、token保存・回答抽出・completed resume、完全tracebackとdurable診断の回収を確認する。実モデルのforward以後の未知問題は残る。
- 科学的効果、圧力/回復効果、主実験の採用予算・標本数にはこのSETUPから結論を出さない。
