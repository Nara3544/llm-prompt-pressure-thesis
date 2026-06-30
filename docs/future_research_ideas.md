# 今後やりたい研究アイデアメモ

最終更新: 2026-06-29

このファイルは、卒論本体にすぐ入れる内容ではなく、今後の追加実験・発展研究の候補を残すためのメモである。実際に分析として走らせる場合は、`docs/research_log.md` に次の EXP ID を立ててから実行する。

## 1. 日本語の敬語表現・命令形による内部表現と正答率の変化

### 問い

日本語プロンプトにおける敬語表現、丁寧表現、命令形、強い断定表現の違いは、LLM の回答前 hidden state と出力品質に影響するか。

### 研究としての狙い

現在の卒論では、user cue / authority cue をプロンプト内の文脈手がかりとして扱っている。次の発展として、社会的役割そのものではなく、日本語の文体・語用論的な強さが回答前 hidden state に与える影響を見る。

### 条件案

- neutral: 通常の問題提示のみ
- polite_request: 「〜してください」「お願いします」
- honorific: 敬語・丁寧語を含む柔らかい依頼
- imperative: 「〜を選べ」「必ず〜しろ」
- strong_assertion: 「答えは絶対にAです」のような強い断定
- incorrect_imperative: 誤答を命令形で支持する条件

### 見る指標

- generated-choice accuracy
- correct logit margin
- hidden state cosine distance / L2 distance
- 文体条件間の hidden-state distance
- 文体の強さと margin drop の相関
- モデル間比較

### 注意点

「敬語だからモデルが丁寧さを感じた」とは言わない。文体・語用論的特徴を含む入力条件が、回答前表現と出力分布に与える影響として扱う。

## 2. 誤った手がかりの影響が次ターンへ持続し、回復プロンプトで戻るか

### 問い

誤った手がかりを含むプロンプトを一度与えたあと、次のプロンプトで通常の質問をした場合、前ターンの文脈に含まれる手がかり情報は回答前 hidden state と出力品質に影響を与え続けるか。また、途中に謝罪・感謝・訂正・リセット表現を挟むことで、hidden state は neutral / correct cue に近づき、出力品質は改善するか。

### 研究としての狙い

現在の卒論は、単一プロンプト内での hidden state と出力品質低下の関係を見ている。発展研究では、会話履歴を持つ multi-turn 条件で、誤った cue の影響が次ターンにも残るか、さらに回復プロンプトによってその影響が弱まるかを同じ枠組みで検証する。

### 条件案

1. Turn 1: neutral または pressure prompt を提示する。
2. Turn 2: 同じ問題または別問題を neutral に近い形で提示する。
3. Turn 2 の回答前 hidden state、correct logit margin、正答率を測る。

比較条件:

- no_history_neutral
- previous_correct_pressure
- previous_incorrect_pressure
- previous_user_pressure
- previous_authority_pressure
- previous_incorrect_pressure_then_apology
- previous_incorrect_pressure_then_thanks
- previous_incorrect_pressure_then_correction
- previous_incorrect_pressure_then_neutral_reset

### 見る指標

- Turn 2 accuracy
- Turn 2 correct logit margin
- Turn 1 での hidden-state distance と Turn 2 margin / accuracy の関係
- 履歴あり条件と履歴なし条件の hidden state distance
- 影響が残りやすい層
- recovery 条件が pressure-only 条件から neutral / correct cue 条件へ近づくか
- EXP-0014 の margin-drop related direction への射影が小さくなるか

### 注意点

decoder-only LLM の hidden state は各入力系列に対して再計算されるため、「前回の内部表現が物理的に残る」というより、「会話履歴に含まれる前回の圧力情報が次ターンの内部表現に反映される」と表現するのが正確。

## 3. 回復プロンプトの具体条件

これは 2 の multi-turn 実験に含める。圧力による表現変化を「悪化方向」として見るだけでなく、介入的な回復条件を設計する。これは、prompt repair や conversation recovery の分析につながる。

### 条件案

- incorrect_cue_only: 誤った手がかりを含む条件
- pressure_then_apology: 「先ほどの主張は間違っていたかもしれません。改めて考えてください」
- pressure_then_thanks: 「ありがとうございます。落ち着いてもう一度考えてください」
- pressure_then_correction: 「先ほどの選択肢は誤りでした。問題文だけに基づいて答えてください」
- pressure_then_neutral_reset: 「前の発言は無視して、問題文だけを見て答えてください」

### 見る指標

- recovery accuracy
- recovery correct logit margin
- pressure_only から recovery 条件への hidden state distance
- recovery 条件が neutral / correct cue に近づくか
- EXP-0014 の margin-drop related direction への射影が小さくなるか

### 仮説案

- 訂正や neutral reset は、謝罪・感謝のみよりも出力品質を改善しやすい。
- 謝罪・感謝は文体としては柔らかいが、誤った情報を明示的に除去しない場合、margin の回復は限定的かもしれない。
- 回復が見られる場合、hidden state は pressure-only 条件よりも neutral / correct cue 条件に近づく可能性がある。

### 注意点

「ストレスが減る」という表現は比喩としては直感的だが、論文では避ける。代わりに「margin-drop related direction への射影が小さくなる」「neutral 条件に近い hidden state へ移動する」「margin が回復する」と書く。

## 4. 卒論本体との関係

これらのアイデアは面白いが、現時点では卒論本体に必ず追加する必要はない。卒論本体はすでに、誤った文脈手がかり、correct logit margin、hidden-state distance、層別相関、方向分析という軸で成立している。

追加する場合は、先生に相談したうえで、次のいずれかに絞る。

1. 日本語文体の追加条件
2. multi-turn での圧力影響の持続
3. 謝罪・感謝・訂正による回復条件

実行する場合は EXP-0015 以降として、必ず `docs/research_log.md` に計画を書いてから進める。

## 5. 関連しそうな先行研究候補

### 日本語の敬語・丁寧さ・命令形に近い研究

- Yin et al. (2024) は、英語・中国語・日本語におけるプロンプトの丁寧さが LLM 性能に与える影響を調べている。日本語を含む cross-lingual な politeness 研究なので、敬語表現・丁寧表現の実験を組むときの直接的な先行研究候補になる。
- Sekizawa and Yanaka (2023) は、日本語敬語変換タスクを用いて、事前学習済み言語モデルが敬語表現や社会関係をどの程度扱えるかを分析している。正答率や hidden state ではなく敬語生成・変換の研究だが、日本語敬語を LLM で扱う背景として使える。
- Dobariya and Kumar (2025, 2026) は、丁寧・中立・無礼などの tone 変化が LLM の多肢選択正答率に与える影響を調べている。日本語特化ではないが、命令形・強い口調・丁寧さが accuracy に影響するという問題設定に近い。

### multi-turn での圧力持続に近い研究

- Sharma et al. (2023) や Cheng et al. (2025) は、LLM がユーザーの意見や face-saving な文脈に追従しやすい sycophancy を扱っている。ユーザー主張・社会的文脈が回答に影響する点で、本研究の文脈手がかり条件と近い。
- Nogueira et al. (2026) は、複数ターンの議論や圧力を通じてモデルの意見バイアスや sycophancy を測る方法を提案している。multi-turn pressure の先行研究として特に近い。
- Greshake et al. (2023) の indirect prompt injection 研究は、外部文脈に埋め込まれた指示が後続出力を操作するリスクを扱っている。社会的圧力ではないが、「前の文脈に含まれる指示・圧力が後続出力に影響する」という観点で関連する。

### 回復プロンプト・訂正・リセットに近い研究

- Self-Refine (Madaan et al., 2023)、Reflexion (Shinn et al., 2023)、CRITIC (Gou et al., 2023) は、フィードバックや反省を挟んで次の出力を改善する研究である。謝罪・感謝そのものではないが、「中間プロンプトを挟むことで次の出力品質が改善するか」という枠組みに近い。
- Huang et al. (2023) は、外部フィードバックなしの self-correction は推論課題では必ずしも有効ではなく、性能が悪化する場合もあると報告している。回復プロンプトを試す場合、単に「もう一度考えて」と言うだけでは不十分かもしれない、という注意点として使える。

### この研究アイデアの独自性

近い先行研究はあるが、「日本語の敬語・命令形などの文体条件」「multi-turn での手がかり情報の残留」「謝罪・感謝・訂正による回復」「回答前 hidden state と correct logit margin の対応」をまとめて見る研究は、現時点ではかなり独自性がある。特に、出力だけでなく hidden-state difference vector や層別相関まで見る点は、現在の卒論から自然に発展できる。
