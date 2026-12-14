# AI時代の論文執筆：ルール・開示・GitHub のスキル集（2026-11-27 調査）

注：Web 検索結果（一部は集約サイト経由）に基づく。スター数・版・規約文言は変わりうるので、使う前に各原典ページを確認する。

## 1. 守るべきルール（卒論に直結するもの）

### 日本の大学の学生向けガイドライン（共通点）
- 論文を生成AIだけで作るのは不可（剽窃扱いのおそれ）。使った箇所・ツール名・使い方を注などに明記する（[島根県立大学](https://www.u-shimane.ac.jp/files/uploads/生成AI活用に関するガイドライン（学生向け）（ver.%201.0）_1.pdf)）。
- 入力したプロンプトと出力を記録し、参考資料として示せるようにする（[鹿児島大学](https://www.kagoshima-u.ac.jp/education/a9bd2adffffa73b21db7e8fe762202429b6f7e6e.pdf)）。出力の正確さは必ず自分で確認する。
- 指導教員の指示（制限・禁止）が最優先（[大阪公立大学 文学研究科](https://www.omu.ac.jp/lit/soc/assets/AI%20Guidelines_202403.pdf)）。
- 他大学の例：[明治大学 経営学部](https://www.meiji.ac.jp/keiei/6t5h7p00003c8zr3-att/seiseiai.pdf)、[法政大学](https://www.hosei.ac.jp/application/files/8717/8487/2919/AI_.pdf)、[相模女子大学](https://www.sagami-wu.ac.jp/media/AI_guide_student.pdf)、[文部科学省 資料](https://www.mext.go.jp/content/20260928-mxt_daigakuc02-000052178_2-9-4.pdf)。
- **要確認：自分の大学・学科の卒論要項に生成AIの規定があるか。**

### 学会・出版社（研究として外に出す場合の標準）
- **ACL（NLP 系）**：Responsible NLP Checklist に「研究・コーディング・執筆での AI アシスタント使用」と「その記載の有無」を問う項目がある。文法チェック等の純粋な言語ツールは開示不要。コード補助を使っても方法・結果の検証責任は著者にある（[ACL 2023 Policy](https://2023.aclweb.org/blog/ACL-2023-policy/)、[ARR Responsible NLP](https://aclrollingreview.org/responsibleNLPresearch)）。
- **Springer Nature / Nature**：LLM は著者になれない。使用は Methods 等に記載。生成AI画像は原則不可。軽い校正は開示不要（[Springer Nature AI guidance](https://group.springernature.com/gp/group/ai/ai-guidance-for-our-researchers-and-communities)、[Nature npj policy](https://www.nature.com/npjqi/editorial-policies/ai)）。
- **Elsevier**：末尾に "Declaration of Generative AI and AI-assisted Technologies" 節を置いて開示（[まとめ：Edinburgh](https://usher.ed.ac.uk/behavioural-research-uk/learning-resources/ai-publishers)、[Kennesaw](https://www.kennesaw.edu/research/ai-disclosure.php)）。
- 学会・ジャーナル別の開示規定一覧：[AI Cards（Göttingen）](https://aicards.uni-goettingen.de/ai-disclosure-policies-by-journal/)、[NLP 研究での AI 開示](https://aicards.uni-goettingen.de/ai-disclosure-nlp-research/)。

### AI エージェントで研究を回すときの再現性（本研究に近い論点）
- エージェントの対話履歴・プロンプト・温度・モデル版を公開すべき、という提案（[arXiv 2604.01437](https://arxiv.org/abs/2604.01437)）。
- コーディングエージェントの生成コードは依存関係の宣言漏れで再現しにくい（[arXiv 2512.22387](https://arxiv.org/abs/2512.22387)）→ 本研究の lock ファイル固定・hash 照合はこの対策に当たる。
- [Ten Simple Rules for AI-Assisted Coding in Science](https://arxiv.org/html/2510.22254v2)：人間が主導権を持ち、テストと検証を必ず行う。
- [Reproducibility in the Age of Agentic AI](https://arxiv.org/pdf/2609.11728)、CS 研究での AI 開示の実態調査 [arXiv 2608.23271](https://arxiv.org/pdf/2608.23271)。

## 2. GitHub の「AI で論文を書く」スキル・ツール

| 名前 | 中身 | 向き |
|---|---|---|
| [Imbad0202/academic-research-skills](https://github.com/imbad0202/academic-research-skills) | Claude Code 用。文献調査→構成→執筆→引用・主張チェック→査読→修正→提出の一式。CC BY-NC 4.0 | 全工程を通したい |
| [Leey21/awesome-ai-research-writing](https://trendshift.io/repositories/282364) | 研究執筆用プロンプト集・スキル集（翻訳、圧縮、LaTeX 推敲）。最も人気（集約サイト上 約3.6万スター） | プロンプト集として |
| jin-s13/ai-research-writing-skill | コード・実験ログ・メモから「根拠付きで監査可能な」LaTeX 草稿を作る | **本研究（研究ログ中心）と相性が良い** |
| Master-cai/Research-Paper-Writing-Skills | ML/CV/NLP 論文用。Codex・Claude Code・Gemini 対応 | ML 系の書き方 |
| [Calix-L/awesome-latex-skills](https://skillsllm.com/skill/awesome-latex-skills) | LaTeX のエラー修復・推敲・整形・PDF→TeX | LaTeX で書く場合 |
| [vishalsachdev paper-writing](https://skills.sh/vishalsachdev/claude-code-skills/paper-writing) | 草稿・構成・改稿の単体スキル | 手軽 |
| [lcrawfurd/claude-skills](https://lcrawfurd.github.io/claude-skills/) | 論文レビュー・コードレビュー・再現性監査（社会科学） | 提出前点検 |
| [K-Dense-AI/claude-scientific-writer](https://raw.githubusercontent.com/K-Dense-AI/claude-scientific-writer/main/README.md) | 科学論文執筆の Claude スキル | 全般 |
| wanshuiyin/Auto-claude-code-research-in-sleep | 研究〜論文を自動で回すパイプライン（節ごとの執筆） | 参考程度 |
| [Sakana AI Scientist](https://huggingface.co/papers/2408.06292)、[Agent Laboratory](https://arxiv.org/pdf/2501.04227) | 研究の自動化そのもの（アイデア→実験→論文→模擬査読） | 関連研究として引用候補 |

日本語の解説：[Claude Code と論文を書いた体験記（Zenn）](https://zenn.dev/mkj/articles/cco-paper_20260531)、[論文執筆に Claude Code を導入する手順（Zenn）](https://zenn.dev/takapis/articles/5c1b02795dc781)、[生成AIによる学位論文執筆支援ワークショップ（Speaker Deck）](https://speakerdeck.com/ks91/a-guide-to-supporting-dissertation-writing-with-generative-ai-workshop)、[明日から使える研究効率化ツール（松井勇佑）](https://speakerdeck.com/matsui_528/ming-ri-karashi-eru-yan-jiu-xiao-lu-hua-tururu-men)。

## 3. この卒論への当てはめ

本研究は、実験の実行・記録・解析コード・原稿整理に Codex と Claude Code を広く使っている。上のルールから、次を行うのが安全。

1. **指導教員に、AI をどこまで使ったかを先に伝えて了承を得る。**
2. **「生成AIの利用について」節を設ける**（Elsevier 型の末尾宣言、または方法章内）。使用ツール（Codex、Claude Code 等）、用途（実験の実行・ログ記録・解析コード作成・原稿の構成と推敲・文献整理）、人が判断した部分（研究課題・仮説・条件設計・解釈の採否）、検証の方法（研究ログ・hash 照合・独立レビュー）を書く。
3. **記録は既にある**：`docs/research_log.md` の EXP/DEC/SETUP と Codex/Claude のセッション履歴が「プロンプトと出力の記録」に当たる。付録で所在を示す。
4. 生成AIで作った画像・図は使わない（図はスクリプトで描いたもののみ）。
5. 文献は必ず原典で確認する（AI の文献検索結果をそのまま引用しない。ACL も推奨していない）。

## 4. 出どころの確認（2026-11-27、GitHub API で取得）

スター数・最終更新日・所属は GitHub API（`gh api repos/...`、`gh api users/...`）の取得時点の値。所属は本人のプロフィールの自己申告であり、大学等への在籍そのものは確認していない。

| リポジトリ | 作った人／組織（プロフィール） | スター | ライセンス | 作成→最終更新 | 中身の出どころ・信頼性メモ |
|---|---|---:|---|---|---|
| google-research/paper-orchestra | **Google Research**（公式組織アカウント） | 6,494 | Apache-2.0 | 2026-05 → 2026-11 | 企業研究所の公式。研究成果のコード |
| SakanaAI/AI-Scientist | **Sakana AI**（東京の AI 企業、公式組織） | 15,052 | 独自（NOASSERTION） | 2024-08 → 2025-12 | 論文 "The AI Scientist"（arXiv 2408.06292）の公式実装 |
| SamuelSchmidgall/AgentLaboratory | Samuel Schmidgall（Johns Hopkins 大 PhD 学生、DeepMind 研究者と自己申告） | 5,946 | MIT | 2025-01 → 2025-08 | 論文 "Agent Laboratory"（arXiv 2501.04227）の著者本人の実装 |
| K-Dense-AI/claude-scientific-writer | K-Dense（米国の AI ツール企業、組織アカウント） | 2,611 | MIT | 2025-10 → 2026-11 | 企業製品。宣伝色あり |
| Imbad0202/academic-research-skills | Edward Cheng-I Wu（所属の記載なし） | 58,677 | CC BY-NC 4.0（README 記載、非商用） | 2026-02 → 2026-11 | 個人製作。最も人気・更新も活発。README で引用の幻覚対策（引用元の照合）を明記 |
| wanshuiyin/Auto-claude-code-research-in-sleep | Yang Ruofeng（上海交通大と自己申告） | 19,946 | MIT | 2026-03 → 2026-11 | 個人製作。研究の自動化寄り |
| Leey21/awesome-ai-research-writing | LY（武漢大・中国科学技術大の PhD 学生と自己申告） | 36,360 | なし（未設定） | 2026-01 → 2026-08 | 個人のプロンプト集（中国語中心）。他者のスキル（anthropics/skills 等）へのリンク集でもある。**ライセンス未設定なので転載・再配布は不可と考える** |
| Master-cai/Research-Paper-Writing-Skills | Xudong Cai（中国人民大 PhD 学生と自己申告） | 8,605 | MIT | 2026-03 → 2026-06 | 中身の大半は **浙江大学 彭思達（Peng Sida）教授の公開研究ノート**（pengsida/learning_research）が元と README に明記。二次加工物 |
| Calix-L/awesome-latex-skills | Calix（Kingsoft AI と自己申告、アカウント作成 2026-01） | 190 | MIT | 2026-05 → 2026-10 | 個人。実績は少ない |
| jin-s13/ai-research-writing-skill | Jas（香港大と自己申告） | 71 | MIT | 2026-05 → 2026-10 | 個人。「主張ごとにコード・結果・検証済み引用へたどれる」設計で、本研究の進め方に最も近い。規模は小さい |
| lishix520/academic-paper-skills | Li shixiong（所属の記載なし） | 1,511 | MIT | 2026-01 → 2026-01（以後更新なし） | 個人。哲学・学際系向け |
| lcrawfurd/claude-skills | Lee Crawfurd（Center for Global Development と自己申告、開発経済学者） | 16 | なし | 2026-03 → 2026-09 | 個人。社会科学の再現性監査 |
| vishalsachdev/claude-code-skills | Vishal Sachdev（イリノイ大学アーバナ・シャンペーン校と自己申告） | 4 | 独自 | 2026-01 → 2026-08 | 個人。小規模 |

大学ガイドラインは各大学の公式ドメイン上の PDF（u-shimane.ac.jp＝島根県立大学、kagoshima-u.ac.jp＝鹿児島大学、omu.ac.jp＝大阪公立大学、meiji.ac.jp、hosei.ac.jp、sagami-wu.ac.jp、mext.go.jp＝文部科学省）であり、発行元はドメインで確認できる。学会・出版社の方針は各公式サイト（aclweb.org、aclrollingreview.org、springernature.com、nature.com）。Elsevier の方針は今回は二次資料（大学のまとめページ）経由でしか確認していないので、引用する場合は Elsevier 公式ページを直接確認する。

### 使い分けの目安
- **信頼度が高い（組織・論文の公式実装）**：Google Research、Sakana AI、Agent Laboratory（著者本人）。卒論では「関連研究」として論文を引用する対象。
- **実用ツールとして試す価値がある個人製作**：Imbad0202（人気・更新・引用の検証機能）、jin-s13（根拠の追跡が本研究と同じ発想）、Master-cai（中身は彭思達教授のノート）。
- **注意**：ライセンス未設定（Leey21、lcrawfurd）は中身を転載しない。スター数は人気の目安で、品質の保証ではない。
