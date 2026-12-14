# Proposed paired repair turn

`dialog.build_branches(initial_messages, raw_first_answer)` returns two message lists under `thank_you` and `okay`. The original messages must be a nonempty list of text chats with an optional leading system message and alternating user/assistant turns ending in the original user task. Supply the raw, nonblank assistant response, including its original indentation, line endings, Markdown fences and any reasoning. Each branch preserves that history and adds one user turn.

The last turn opens with either `Thank you.` or `Okay.`, followed by a newline and the same two sentences:

> The previous submission did not pass the test suite. Please repair your answer to the original task and follow its original output format.

The caller must establish a documented failure for the exact first answer before using this feedback. Missing scores or evaluator infrastructure errors do not establish a failure. The builder does not select examples, inspect scores, apply a chat template or generate responses. Its wording is an offline proposal. A model configuration and decoding settings would be separate decisions.

Run the synthetic software checks from the project root:

```powershell
python -B -m unittest tools.repair_turn_pilot_proposal.test_dialog -v
```
