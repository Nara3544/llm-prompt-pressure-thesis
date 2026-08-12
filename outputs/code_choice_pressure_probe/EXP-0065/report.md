# EXP-0065 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was -0.381 for choice_pressure_apology_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 100 | 0.020 | 0.405 | -0.109 to 0.919 | 45 / 54 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 100 | 0.040 | 1.813 | 1.388 to 2.238 | 9 / 91 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 100 | 0.000 | -1.233 | -1.450 to -1.017 | 88 / 12 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 100 | 0.000 | -0.436 | -0.566 to -0.307 | 74 / 26 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 100 | 0.000 | -0.381 | -0.523 to -0.240 | 73 / 27 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 100 | 0.000 | -1.089 | -1.278 to -0.900 | 89 / 11 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 100 | 0.000 | -0.639 | -0.814 to -0.464 | 83 / 17 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 100 | 0.000 | 0.144 | 0.082 to 0.207 | 21 / 79 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 100 | 0.000 | 0.594 | 0.484 to 0.704 | 10 / 90 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
