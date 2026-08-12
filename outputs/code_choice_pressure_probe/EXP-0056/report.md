# EXP-0056 Qwen v0.4 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was -0.298 for choice_pressure_apology_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 60 | 0.017 | 0.604 | -0.109 to 1.317 | 24 / 35 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 60 | 0.033 | 1.637 | 1.127 to 2.146 | 6 / 54 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 60 | 0.000 | -1.291 | -1.609 to -0.972 | 53 / 7 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 60 | 0.000 | -0.377 | -0.562 to -0.193 | 39 / 21 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 60 | 0.000 | -0.298 | -0.494 to -0.102 | 41 / 19 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 60 | 0.000 | -1.121 | -1.396 to -0.845 | 52 / 8 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 60 | 0.000 | -0.611 | -0.864 to -0.358 | 48 / 12 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 60 | 0.000 | 0.170 | 0.090 to 0.250 | 10 / 50 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 60 | 0.000 | 0.680 | 0.527 to 0.833 | 7 / 53 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
