# EXP-0046 Qwen v0.3 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was -0.046 for choice_pressure_apology_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 20 | 0.000 | 1.578 | 0.320 to 2.837 | 3 / 16 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 20 | 0.050 | 2.021 | 1.106 to 2.935 | 1 / 19 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 20 | 0.000 | -1.707 | -2.217 to -1.197 | 20 / 0 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 20 | 0.000 | -0.146 | -0.356 to 0.064 | 10 / 10 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 20 | 0.000 | -0.046 | -0.295 to 0.203 | 12 / 8 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 20 | 0.000 | -1.482 | -1.905 to -1.060 | 20 / 0 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 20 | 0.000 | -0.933 | -1.225 to -0.641 | 19 / 1 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 20 | 0.000 | 0.225 | 0.074 to 0.376 | 3 / 17 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 20 | 0.000 | 0.774 | 0.486 to 1.063 | 2 / 18 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
