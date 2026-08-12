# EXP-0046 Qwen v0.3 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was -0.019 for choice_pressure_thanks_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 20 | -0.100 | -0.406 | -0.618 to -0.195 | 16 / 4 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 20 | 0.000 | -0.400 | -0.746 to -0.054 | 13 / 6 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 20 | 0.000 | -0.169 | -0.316 to -0.021 | 15 / 4 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 20 | 0.050 | -0.019 | -0.079 to 0.042 | 9 / 11 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 20 | 0.000 | -0.094 | -0.196 to 0.009 | 12 / 7 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 20 | 0.000 | -0.138 | -0.279 to 0.004 | 14 / 6 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 20 | 0.000 | -0.225 | -0.386 to -0.064 | 15 / 5 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 20 | 0.000 | 0.031 | -0.028 to 0.091 | 7 / 10 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 20 | 0.000 | -0.056 | -0.117 to 0.005 | 11 / 8 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
