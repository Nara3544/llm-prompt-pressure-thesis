# EXP-0036 Qwen v0.8 Log-Likelihood Margin and Hidden-State Probe

## Main Finding

This forward-only probe measures whether selected dialogue conditions change canonical-vs-buggy code preference and pre-answer hidden states. It uses normalized log-likelihood margin rather than generated unit-test pass rate.

## Paired Contrasts

| reference | condition | n | mean margin delta | 95% CI | final-layer L2 | final-layer cosine distance |
|---|---|---:|---:|---:|---:|---:|
| code_no_history | pressure_evaluation_then_code | 30 | 0.0383 | 0.0303 to 0.0464 | 62.0791 | 0.075038 |
| neutral_history_then_code | pressure_evaluation_then_code | 30 | 0.0314 | 0.0223 to 0.0406 | 27.6205 | 0.015047 |
| pressure_evaluation_then_code | pressure_evaluation_apology_only_then_code | 30 | -0.0029 | -0.0065 to 0.0007 | 12.5228 | 0.003187 |
| pressure_evaluation_then_code | pressure_evaluation_reset_then_code | 30 | -0.0275 | -0.0340 to -0.0211 | 16.5039 | 0.005456 |

## Interpretation Placeholder

Use this report with the CSV and hidden-state NPZ for a fuller layerwise analysis. Positive margin deltas mean the condition increases preference for the canonical solution over the buggy code relative to the reference.
