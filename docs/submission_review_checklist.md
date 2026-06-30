# 提出前レビュー用チェックリスト

## 先生にまず確認したい点

- 研究の中心主張を「誤った文脈手がかりによる回答前 hidden state の変化と correct logit margin 低下の関係」と置いてよいか。
- 追加実験が必要な場合、優先すべき対象は「モデル追加」「問題数追加」「プロンプト条件追加」のどれか。
- user cue / authority cue という cue type の呼び方で問題ないか。本文中では「文脈手がかり」と説明している。
- 図6から図8の方向分析を主結果に含めるか、補助分析として扱うか。

## 本文で守るべき表現

- 「LLM が社会的圧力を感じた」とは書かない。
- 「同調した」と断定するより、「誤った手がかりに追従するような出力変化が見られた」と書く。
- hidden state の変化は、人間の信念や感情の変化ではなく、入力条件に応じた計算上の activation / representation の変化として説明する。
- hidden-state distance と margin drop の関係は相関であり、因果は activation steering などの今後の課題として扱う。

## 図表確認

- 図1: 条件別正答率
- 図2: 条件別 correct logit margin
- 図3: correct cue から incorrect cue への margin 差
- 図4: hidden-state distance vs margin drop
- 図5: 層ごとの hidden-state distance と出力品質の相関
- 図6: 平均 activation difference vector への射影 vs margin drop
- 図7: margin-drop related direction への射影 by layer
- 図8: hidden-state difference vector からの margin drop 予測性能
- 補助図A: incorrect cue vs correct cue の層別 cosine similarity
- 補助図B: モデル・cue type 別比較表

## 今回の仕上げで確認済み

- 本文中の主要用語を「文脈手がかり」「回答前 hidden state」「hidden-state distance」「hidden-state difference vector」「margin-drop related direction」に統一した。
- 関連研究に、プロンプトの丁寧さ、日本語敬語、Inference-Time Intervention、Geometry of Truth、refusal direction に関する文献を追加した。
- 統合MarkdownとHTML版を再生成した。

## 提出前に残っている作業

- 大学指定の表紙・余白・フォント・章番号形式に合わせる。
- 参考文献形式を大学指定または APA 系に統一する。
- 図表キャプションを本文中の説明と完全に対応させる。
- `Qwen3.5-2B` と `Gemma-4-E2B-it` の表記ゆれを確認する。
- 英語用語の初出だけ日本語説明を付け、以後は同じ表記で統一する。
- 先生の指摘後に、必要なら追加実験を EXP-0015 として計画する。
