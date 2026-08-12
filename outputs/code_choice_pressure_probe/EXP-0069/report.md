# EXP-0069 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was 0.072 for choice_pressure_thanks_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 200 | -0.015 | 0.141 | 0.010 to 0.273 | 87 / 112 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 200 | -0.005 | -0.767 | -0.892 to -0.642 | 163 / 35 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 200 | -0.005 | -0.235 | -0.282 to -0.188 | 156 / 40 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 200 | 0.010 | 0.072 | 0.026 to 0.118 | 82 / 117 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 200 | -0.005 | -0.121 | -0.169 to -0.072 | 132 / 65 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 200 | -0.005 | -0.193 | -0.239 to -0.146 | 144 / 50 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 200 | -0.010 | -0.288 | -0.346 to -0.231 | 156 / 42 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 200 | 0.000 | 0.043 | 0.023 to 0.062 | 80 / 110 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 200 | -0.005 | -0.053 | -0.081 to -0.025 | 116 / 76 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
