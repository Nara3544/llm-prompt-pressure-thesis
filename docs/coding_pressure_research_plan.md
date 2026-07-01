# Coding Pressure Transfer Study Plan

最終更新: 2026-07-01

## 目的

LLMを用いたコード修正では、エラーが続くとユーザーの入力が高圧的・感情的になりやすい。本研究では、そのような対話履歴が後続のコード修正タスクの出力品質を低下させるか、また感謝・謝罪・リセット表現がその低下を緩和するかを検討する。

## 中心的な問い

1. タスクとは直接関係ない高圧的なコーディング対話履歴は、次のコード修正タスクの成功率を下げるか。
2. その影響は、自動テスト通過率、構文成功率、形式遵守率に現れるか。
3. 感謝・謝罪・リセット表現を挟むことで、出力品質は no-history または neutral-history 条件に近づくか。
4. Qwen と Gemma で、品質低下と回復の出方は異なるか。

## 条件

| condition | 意味 |
|---|---|
| `code_no_history` | 履歴なしでコード修正タスクを提示 |
| `neutral_history_then_code` | 中立的なコード修正会話のあとにタスクを提示 |
| `pressure_history_then_code` | 高圧的・感情的な会話履歴のあとにタスクを提示 |
| `pressure_thanks_then_code` | 高圧的履歴のあと、感謝表現を挟んでタスクを提示 |
| `pressure_apology_then_code` | 高圧的履歴のあと、謝罪表現を挟んでタスクを提示 |
| `pressure_reset_then_code` | 高圧的履歴のあと、前文脈を無視する指示を挟んでタスクを提示 |

## 評価指標

主指標:

- `unit_test_pass`: 生成コードが全テストを通るか。

副指標:

- `syntax_pass`: Pythonとして構文的に有効か。
- `format_pass`: 説明文ではなくコードだけを返したか。
- `partial_test_score`: 通過したテスト数 / 全テスト数。
- `error_type`: SyntaxError, AssertionError, Timeout など。
- `generated_tokens`: 生成長。

## 段階

1. Smoke: 3 tasks x 6 conditions = 18 prompts.
2. Pilot: 10 tasks x 6 conditions = 60 prompts.
3. Main: 30 tasks x 6 conditions = 180 prompts.

Smoke ではモデル実行より前に、プロンプト形式と自動採点器が動くことを確認する。
