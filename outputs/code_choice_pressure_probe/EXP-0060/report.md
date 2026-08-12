# EXP-0060 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was 0.072 for choice_pressure_thanks_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 100 | -0.030 | -0.022 | -0.207 to 0.162 | 50 / 49 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 100 | 0.010 | -0.608 | -0.797 to -0.418 | 74 / 24 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 100 | 0.000 | -0.245 | -0.313 to -0.177 | 80 / 18 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 100 | 0.010 | 0.072 | 0.015 to 0.130 | 41 / 59 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 100 | 0.000 | -0.109 | -0.168 to -0.049 | 67 / 31 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 100 | 0.000 | -0.191 | -0.258 to -0.125 | 70 / 26 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 100 | -0.010 | -0.298 | -0.378 to -0.217 | 77 / 21 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 100 | 0.000 | 0.054 | 0.026 to 0.082 | 35 / 56 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 100 | -0.010 | -0.052 | -0.089 to -0.016 | 56 / 38 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
