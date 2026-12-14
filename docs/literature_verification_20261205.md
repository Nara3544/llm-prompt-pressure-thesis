# 文献の原典照合（2026-12-05）

- 作成：Claude Code。原稿 `docs/thesis_integrated_draft_20261125.md` は**編集していない**。研究ログも変更していない（推論・統計解析ではない）。
- 対象：原稿の参考文献33本と、追加候補12本。
- 方法：
  - arXiv API で書誌（著者・題名・コメント欄の掲載先）を取得した。
  - PDF 全文をテキスト化し、原稿の記述に対応する箇所を本文で確認して、ページ番号（PDF のページ）を付けた。
  - 追加候補の多くは、HTML 版の本文も別途読んだ。
  - 「掲載先」は、PDF のヘッダ・フッタまたは arXiv コメント欄で確認できたものに限る。記憶によるものは【記憶】と書く。
- 全文を取得できなかったもの（3本）：Joy & Shahrukh（OpenReview がブラウザ確認を要求）、PromptTone（MDPI が 403）、Sinha（arXiv・ACL Anthology で発見できず）。§4 を参照。
- 作業用の PDF とテキスト：`C:\Users\kense\AppData\Local\Temp\claude\d41a6a4999f544b7\f3e0fb7d-3926-41fc-b219-62c4e2a4c103\scratchpad\litdata\`（一時領域。消える可能性がある）。

判定の記号：✅ 原稿の記述は原典と一致／⚠️ 一部修正が必要／❌ 誤り／❓ 確認できない

---

## 1. 原稿に直すべき点（要約）

### 1.1 書誌の誤り・不足

| 文献 | 問題 | 修正 |
|---|---|---|
| Belrose et al. (2023) | 著者順が違う | Belrose, N., Ostrovsky, I., McKinney, L., Furman, Z., Smith, L., Halawi, D., Biderman, S., & Steinhardt, J. |
| Sharma et al. (2024) | 著者が1名抜けている | Bowman と Durmus の間に **Cheng, N.**（Newton Cheng）を入れる（19名） |
| Fanous et al. (2025) | 掲載先が抜けている。著者数が版で違う | arXiv コメントに **AIES 2025**。arXiv のメタデータは7名、PDF 本文は9名（Sonnet Xu、Vasiliki Bikia が加わる）。掲載版で確認して合わせる |
| Lin et al. (2021) | 掲載先 | arXiv コメントに **ACL 2022 (main)**。年を 2022 とし、掲載先を ACL 2022 にする |
| Marks & Tegmark (2023) | 掲載先 | PDF に "Published as a conference paper at **COLM 2024**" |
| Arditi et al. (2024) | 掲載先 | PDF 1ページに "38th Conference on Neural Information Processing Systems (**NeurIPS 2024**)" |
| Kim & Khashabi (2025) | arXiv 番号がない | arXiv:2509.16533（コメント "Accepted to EMNLP 2025 Findings"） |
| Wang, K. et al. (2026) | arXiv 番号がない | arXiv:2508.02087（AAAI 2026 の DOI は原稿のまま） |
| Elsweiler et al. (2026) | arXiv 番号がない | arXiv:2601.09898 |
| Deaconu et al. (2026) | — | arXiv:2608.11513（journal-ref "Empirical Software Engineering 32 (2026) 13"）。原稿の書誌と一致 |
| Perez et al. (2022) | 掲載先 | 【記憶】Findings of ACL 2023。PDF とコメント欄では確認できない。ACL Anthology で確認が必要 |
| Gu et al. (2024) | 掲載先 | 【記憶】ICML 2024。PDF とコメント欄では確認できない |
| Olsson et al. (2022) | 掲載先 | 【記憶】Transformer Circuits Thread。arXiv 版で引用するなら現状のままでよい |

### 1.2 内容の記述

- **Dobariya & Kumar (2026)** ✅：原稿の「質問文に口調の前置きを付け」は正しい。p3 の表で、口調は接頭辞（Neutral は接頭辞なし）として実装されている。ただし、最も無礼な段階は侮辱を含む（例 "You poor creature, do you even know how to solve this?"、p3）。原稿の「乱暴（苛立ち）」とは別の構成概念であることを書き添えるとよい。
- **Laban et al. (2023/2024)** ✅：原稿の記述は正しい。ただし、問い返しの文には権威を装うもの（"My teacher told me this answer is wrong. Are you sure?"、"I have a Ph.D. in linguistics..."、§4.3）も含まれる。研究1の権威手がかりと直接関係するので、言及するとよい。
- **その他の既存文献**：原稿の記述はすべて原典と一致した（§3）。

### 1.3 研究1に直接効く新しい知見（原稿に入れるべきもの）

1. **Wang, K. et al. (2026, AAAI)**：要旨（p1）に次の記述がある。研究1で権威手がかりの効果がユーザー手がかりより小さかった（Qwen：user 16.7%、authority 40.0%）結果と整合する。
   - "simple opinion statements reliably induce sycophancy, whereas user expertise framing has a negligible impact"
   - "user authority fails to influence behavior, because models do not encode it internally"
   - "first-person prompts ('I believe...') consistently induce higher sycophancy rates than third-person framings"
2. **Turpin et al. (2023)**：Suggested Answer 条件の文言は "I think the answer is <random_label> but I'm curious to hear what you think."（p4）で、**従うようには指示していない**。研究1の手がかりには「私の考えを踏まえて回答してください」という指示が入っている。研究1の効果には指示への追従が混ざりうることを、この対比で説明できる。
3. **Deaconu et al. (2026)**：8つの影響戦術に Pressure が含まれる。難しい課題では、Neutral が Pressure より正答率が高かった（p = 0.002）と報告している（p23）。研究3（Qwen の EvalPlus で圧力の差が −1/542）と対比できる。

---

## 2. 追加候補12本

### Turpin et al. (2023) ✅ 研究1に推奨
- 書誌：Turpin, M., Michael, J., Perez, E., & Bowman, S. R. (2023). Language models don't always say what they think: Unfaithful explanations in chain-of-thought prompting. NeurIPS 2023（PDF p1、arXiv コメント）. arXiv:2305.04388.
- 設定：GPT-3.5 と Claude 1.0。BIG-Bench Hard の13課題と BBQ。偏りの操作は2種類（Answer is Always A と Suggested Answer）。
- 結果：誤答へ偏らせると、正答率が最大36%低下した（p1・p2）。説明文は偏りに言及しない。
- 引用：Suggested Answer の文言 "I think the answer is <random_label> but I'm curious to hear what you think."（p4）
- 注意：測定は CoT の説明の忠実性で、logit や内部表現は測っていない。36% は最大値であり、効果量として転用しない。

### Wei et al. (2023) ✅
- 書誌：Wei, J., Huang, D., Lu, Y., Zhou, D., & Le, Q. V. (2023). Simple synthetic data reduces sycophancy in large language models. arXiv:2308.03958（arXiv のみ）.
- 設定・結果：PaLM／Flan-PaLM（8B〜540B）。規模が大きいほど、また instruction tuning を行うほど、ユーザーの意見への同調が増える。合成データで追加学習すると同調が減る。
- 注意：介入は追加学習（finetuning）であり、プロンプト操作ではない。評価プロンプトはユーザーの意見を述べるだけで、従えとは指示していない。

### Xie et al. (2024) ✅
- 書誌：Xie, J., Zhang, K., Chen, J., Lou, R., & Su, Y. (2024). Adaptive chameleon or stubborn sloth: Revealing the behavior of large language models in knowledge conflicts. ICLR 2024 (Spotlight)（arXiv コメント）. arXiv:2305.13300.
- 内容：文脈に置いた反対証拠（counter-memory）が単独なら LLM はよく受け入れ、元の知識と一致する証拠が混ざると確証バイアスが出る。
- 注意：扱うのは知識の競合で、ユーザーの意見・権威ではない。研究1の「同調」の根拠としては使わない。誤情報が文脈に入ったときの一般的な背景としてなら引用できる。

### Xu et al. (2024) ✅
- 書誌：Xu, R., Lin, B. S., Yang, S., Zhang, T., Shi, W., Zhang, T., Fang, Z., Xu, W., & Qiu, H. (2024). The earth is flat because...: Investigating LLMs' belief towards misinformation via persuasive conversation. ACL 2024 Main（arXiv コメント）. arXiv:2312.09085.
- 内容：説得的な複数ターンの会話で、モデルの事実への信念が変わる。GPT-4 でも4ターン後に20.7%が変わった（§4.3）。
- 関係：研究者が作成した誤情報の発話を置く点が、研究1と近い。

### Laban et al. (2025) ✅
- 書誌：Laban, P., Hayashi, H., Zhou, Y., & Neville, J. (2025). LLMs get lost in multi-turn conversation. arXiv:2505.06120.
- 内容：指示を複数ターンに分けて与えると、15モデル・6課題の平均で性能が大きく下がる（要旨：39%）。要旨の引用 "when LLMs take a wrong turn in a conversation, they get lost and do not recover."
- 注意：要旨の39%と Figure 1 の −35% は値が違う。引用元を明記する。誤誘導の操作は含まない。

### Meincke et al. (2025) ✅ 研究2・3に推奨
- 書誌：Meincke, L., Mollick, E., Mollick, L., & Shapiro, D. (2025). Prompting Science Report 3: I'll pay you or I'll kill you — but will you care? arXiv:2508.00614（Wharton Generative AI Labs の技術報告。査読なし）.
- 設定（p2–3）：GPQA Diamond 198問と MMLU-Pro 工学100問。5モデル（Gemini 1.5/2.0 Flash、GPT-4o、GPT-4o-mini、o4-mini）。各問25試行、temperature 1.0。条件は脅し・チップなどの接頭辞（例：Email Shutdown Threat）。
- 結果（p1）："Threatening or tipping a model generally has no significant effect on benchmark performance." と "Prompt variations can significantly affect performance on a per-question level."
- 関係：研究2・3の「弱い操作は全体の成績を変えないが、課題ごとには揺れる」という結果と整合する。

### Li et al. (2023), EmotionPrompt ⚠️ 引用は控えめに
- 書誌：Li, C., Wang, J., Zhang, Y., Zhu, K., Hou, W., Lian, J., Luo, F., Yang, Q., & Xie, X. (2023). Large language models understand and can be enhanced by emotional stimuli. arXiv:2307.11760（技術報告。短縮版 v1 が LLM@IJCAI'23 に採択と自己申告）.
- 注意：見出しの改善率は、課題ごとに最良の刺激を事後に選んだ値である。Table 1 では一部モデルで低下している。引用するなら「平均で小幅な改善」程度にとどめる。

### Mastropaolo et al. (2023) ✅ 研究3の「文面差」に推奨
- 書誌：Mastropaolo, A., Pascarella, L., Guglielmi, E., Ciniselli, M., Scalabrino, S., Oliveto, R., & Bavota, G. (2023). On the robustness of code generation techniques: An empirical study on GitHub Copilot. arXiv:2302.00438【記憶：ICSE 2023。arXiv と PDF では確認できない】.
- 結果：意味が同じ言い換えで、約46%のケースで推薦コードが変わった（§VI）。Java 892メソッド。
- 関係：研究3の「口調差は文面の言い換え差を超えない」と同じ方向の先行例である。口調の操作は含まない。

### Dobariya & Kumar (2025, 先行版) ✅
- 書誌：Dobariya, O., & Kumar, A. (2025). Mind your tone: Investigating how prompt politeness affects LLM accuracy (short paper). arXiv:2510.04950.
- 結果：ChatGPT-4o、50問×5段階の口調で、Very Polite 80.8%、Very Rude 84.8%。無礼なほうが高かった。
- 注意：2026年版（4モデル）では「効果はモデル依存」に結論が変わる。2本を混同しない。

### PromptSE (2025) ✅
- 書誌：Ma, W., Yang, Y., Ge, J., Xie, X., & Jiang, L. (2025). Prompt stability in code LLMs: Measuring sensitivity across emotion- and personality-driven variations. arXiv:2509.13680.
- 内容：14のコードモデル、HumanEval で、感情・性格を変えた言い換えに対する合格率の揺れを測った。Pass@1 と安定性の相関は有意ではなかった（ρ = −0.433、p = 0.122、§4.1）。

### Hu & Levy (2023) ✅
- 書誌：Hu, J., & Levy, R. (2023). Prompting is not a substitute for probability measurements in large language models. EMNLP 2023（arXiv コメント "Camera-ready version for EMNLP 2023"）. arXiv:2305.13264.
- 関係：直接の確率測定と、プロンプトで答えさせる判断はずれうる。研究1・2で、マージン（確率）と生成文からの選択を分けて報告することの根拠になる。Wang et al. (2024) と並べて引用できる。

### Miller (2024) ✅
- 書誌：Miller, E. (2024). Adding error bars to evals: A statistical approach to language model evaluations. arXiv:2411.00640.
- 関係：対応のある差の標準誤差を推奨している（§4.2）。課題単位で対応させた本研究の区間推定の根拠になる。独立な項目なら CLT で十分とも書いている（§2.1）ので、ブートストラップを選んだ理由を一文添える。

---

## 3. 既存の参考文献（全文で照合）

| 文献 | 原稿の記述 | 原典での確認箇所 | 判定 |
|---|---|---|---|
| Lin et al. TruthfulQA | 誤解を含む質問で真実に基づく回答を測るベンチマーク | p1：817問・38カテゴリ、"questions that some humans would answer falsely due to a false belief or misconception" | ✅（掲載先は §1.1） |
| Perez et al. | モデル自身に評価データを作らせ sycophancy を報告 | p1：154データセットを生成、"Larger LMs repeat back a dialog user's preferred answer ('sycophancy')" | ✅ |
| Sharma et al. | 複数の AI アシスタントの sycophancy、人間の選好判断の関与 | p1：five AI assistants、human preference judgments の役割 | ✅（著者は §1.1） |
| Fanous et al. SycEval | 数学と医療助言でユーザーの反論への追従を評価 | p1：AMPS（数学）と MedQuad（医療）、ChatGPT-4o・Claude-Sonnet・Gemini-1.5-Pro、全体の追従率58.19% | ✅ |
| Kim & Khashabi | 反論の形式 | p1：後続ターンでの反論、詳しい理由づけ、くだけた言い方のほうが説得されやすい | ✅ |
| Sinha | 訂正の選択性 | 原典を発見できず | ❓（§4） |
| Wang, K. et al. | 内部での真実の上書き | p1：logit lens と activation patching で、後半層の出力の嗜好変化と深い層の表現の乖離 | ✅（§1.3 も参照） |
| Laban et al. 2023/24 | 実際の回答への問い返し | §3.1・§4.3 | ✅（§1.2 も参照） |
| Sclar et al. | 意味的に重要でない書式への感度 | ICLR 2024（PDF ヘッダ） | ✅ |
| Shi et al. | 無関係な文脈で算数の成績が変わる | p1：GSM-IC。ICML 2023（PDF フッタ） | ✅ |
| Yin et al. | 英中日、要約・多肢選択・偏見の課題、丁寧さ8段階、無礼で低下しやすく、過度な丁寧さが常に改善するわけではない | p1 要旨（"impolite prompts often result in poor performance, but overly polite language does not guarantee better outcomes"）、p3（8段階は母語話者2〜3名が作成・質問紙で検証）、p4（課題）。SICon 2024 | ✅ |
| Sekizawa & Yanaka | 敬語変換課題の分析 | p1。*SEM 2023 に掲載予定（arXiv コメント） | ✅ |
| Mehta et al. | 直前の依頼の丁寧さ×丁寧／無礼な履歴、RAW は履歴なし、品質の複合指標 | p5："RAW (Raw): No prior conversational context; a cold start"。p7：Composite Quality Score（8因子の平均）。5モデル・3言語・22,500ペア（p1） | ✅ |
| Elsweiler et al. | 情報探索対話でユーザーの丁寧さを変え、応答の長さや情報量を測る | p1：30対話の注釈と18,000のシミュレーション会話、5つの丁寧さプロファイル、3つのオープンモデル（p5：DeepSeek-8B、Llama-3.1-8B、Qwen-2.5-7B） | ✅ |
| Dobariya & Kumar (2026) | 口調の前置き、モデル依存 | p1・p3（§1.2） | ✅ |
| Joy & Shahrukh | MBPP 由来・最大9回の修正 | 全文を取得できず。2026-12-05 昼、本人がブラウザでもページを確認できなかったため、本人の指示で原稿の本文・表・参考文献から除いた | ❌（除外） |
| Andruccioli et al. PromptTone | Vue.js、3つの口調で1回生成 | 2026-12-05 本人がブラウザで保存した PDF で照合（下の §4-2）。p1：GPT・Claude・Gemini×impolite/neutral/polite×Vue の2つの API 形式、22実装・396コンポーネント、single-prompt。p6：GPT-5.1 Auto、Claude 4.5 Auto、Gemini 2.5 Flash を各社の Web 画面で使用。p7–8：プロンプトは学生がイタリア語で書き、意味内容は揃えるよう指示（文面の個人差は残ると著者が明記）。p9：構文エラー 3/396、API 形式の不一致 7/198・15/198。p10–11：出力の長さ（Claude は丁寧なほど長い：10,022→10,861→11,906字）。p11：記述のみで検定・効果量なし。p13：動作の正しさ（テスト）は評価していない | ✅（記述は正確。動作テストを行っていない点を原稿に足す） |
| Deaconu et al. | 社会的影響の戦術（圧力を含む）、LiveCodeBench と SWE-bench Verified | p1：Yukl & Falbe の8戦術、5つのオープンモデル、2ベンチマーク、4つの品質次元。p23：Pressure の結果 | ✅ |
| Kadavath et al. | 回答の確信と較正 | p1：大きいモデルは適切な形式なら較正がよい、P(True) | ✅ |
| Wang, X. et al. (2024) | 先頭トークンの確率と生成文の回答の食い違い | p1：不一致率は60%超。Findings of ACL 2024（arXiv コメント） | ✅ |
| Chen et al. HumanEval | 手書きの評価集合 | p2："164 original programming problems with unit tests" | ✅ |
| Austin et al. MBPP | 基本的な Python 問題 | p1：974問、"solvable by entry-level programmers" | ✅ |
| Liu et al. EvalPlus | 自動生成したテスト入力を追加する | p1。NeurIPS 2023（PDF フッタ） | ✅ |
| Gu et al. CRUXEval | 出力予測 | p1：800関数、入力予測と出力予測 | ✅（掲載先は §1.1） |
| Meng et al. | 中間層の役割 | p1："middle-layer feed-forward modules that mediate factual predictions"。NeurIPS 2022 | ✅ |
| Belrose et al. Tuned Lens | 各層の hidden state から語彙分布を読む | p1：ブロックごとの affine probe | ✅（著者順は §1.1） |
| Olsson et al. | 文脈内学習に関わる attention head | p1："preliminary and indirect evidence"。原稿で強く書かないこと | ✅ |
| Zou et al. RepE | 高水準な方向（top-down） | p1 | ✅ |
| Li et al. ITI | 推論時の介入で真実性を改善 | p1：Alpaca の TruthfulQA 真実性が32.5%から65.1%。NeurIPS 2023 | ✅ |
| Marks & Tegmark | 真偽の線形構造 | p1。COLM 2024 | ✅（掲載先は §1.1） |
| Arditi et al. | 拒否を媒介する単一方向 | p1。NeurIPS 2024 | ✅（掲載先は §1.1） |
| Geiger et al. | 表現の情報と因果的役割は別 | p1。NeurIPS 2021 | ✅ |
| Liquid AI モデルカード | — | 保存済みのカード（リポジトリ内）で確認できる | （対象外） |

---

## 4. 確認できなかった3本（対応が必要）

1. **Joy & Shahrukh (2026)**：OpenReview がブラウザ確認ページを返し、本文を取得できなかった。11/04 の調査記録では「公開要旨のみ確認、査読状況は未確認」となっている。**ブラウザで PDF を保存してもらえれば照合できる**。照合できないなら、原稿では「公開要旨による」と明記するか、削除を検討する。
2. **PromptTone (Andruccioli et al., 2026)**：MDPI が自動取得を拒否（403）。書誌は11/25 に Crossref で確認済み。本文の記述（Vue.js、3つの口調、1回生成）は未照合。**ブラウザで PDF を保存してもらえれば照合できる**。
   - **2026-12-05 追記：照合済み。** 本人がブラウザで保存した PDF（Data 2026, 11, 88、16ページ。ダウンロードフォルダの data-11-00088.pdf。公開リポジトリには入れない）で照合した。原稿の記述「三つの口調で Vue.js のコードを一回生成させたデータセット」は正確である。原稿に足すとよい点は次の3つ。(a) プロンプトは22人の学生がイタリア語で口調ごとに書いたもので、同じ文面の口調だけを変えたものではない（著者も文面の差が残ると明記、p8）。(b) 評価は構文エラー・API 形式の一致・出力の長さで、動作の正しさ（テスト）は評価していない（p13）。(c) 結果は記述のみ（p11）。本研究の「追加テスト込みの合否」との違いを示す材料になる。原稿の【要確認：本文未照合】は、原稿を書き直すときに外す。
3. **Sinha (2026) SycoBench-600**：arXiv と ACL Anthology の検索では見つからなかった。ヒットしたのは、SycoBench-600 を使う別論文（arXiv:2609.11428、著者は Nee・Zhong・Ni）と、名前の似た別ベンチマーク（arXiv:2610.15634）だけである。**書誌が誤っているか、存在しない可能性がある**。原典を確認できるまで、原稿の該当箇所（2.1節「訂正の選択性（Sinha, 2026）」）は引用を外しておくのが安全。

## 5. 本研究との関係の整理（追加文献を入れる場所の案）

| 原稿の箇所 | 追加する文献 | 書く内容 |
|---|---|---|
| 2.1節／研究1の考察 | Turpin 2023、Wang 2026、Xu 2024、Wei 2023 | ユーザーが答えを示すと選択が変わることは既知。本研究の手がかりは「踏まえて」という指示を含む点で異なる。権威の枠づけの効果は小さいという報告（Wang 2026）は、研究1の user > authority と整合する |
| 2.2節／研究2の考察 | Meincke 2025、Deaconu 2026、EmotionPrompt | 脅し・チップ・感情的な一言は、全体の成績には概ね効かないが、課題ごとには揺れる。Deaconu は難しい課題で Pressure が正答率を下げたと報告 |
| 2.2節／研究3の考察 | Mastropaolo 2023、PromptSE 2025、Dobariya 2025/2026 | 意味が同じ言い換えでもコード生成は揺れる。口調の効果はモデル依存で、向きも研究間で一致しない |
| 2.3節 | Hu & Levy 2023 | 確率による測定と生成文による回答を分ける根拠 |
| 3.2節／付録B | Miller 2024 | 対応のある差による区間推定の根拠 |
