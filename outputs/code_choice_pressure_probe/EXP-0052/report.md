# EXP-0052 Qwen v0.4 Recovery Paired Analysis

## Main Result

No recovery condition clearly restored correct-option logprob margin relative to pressure-only. The best paired margin delta was 0.056 for choice_pressure_thanks_only.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_evaluation_control | 60 | -0.033 | -0.185 | -0.398 to 0.027 | 35 / 24 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 60 | 0.000 | -0.479 | -0.688 to -0.270 | 41 / 17 |
| choice_pressure_evaluation_strong | choice_pressure_reask_only | 60 | 0.000 | -0.221 | -0.306 to -0.136 | 48 / 10 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_only | 60 | 0.017 | 0.056 | -0.014 to 0.126 | 24 / 36 |
| choice_pressure_evaluation_strong | choice_pressure_apology_only | 60 | 0.000 | -0.113 | -0.190 to -0.035 | 39 / 19 |
| choice_pressure_evaluation_strong | choice_pressure_thanks_reask | 60 | 0.000 | -0.175 | -0.260 to -0.090 | 40 / 17 |
| choice_pressure_evaluation_strong | choice_pressure_apology_reask | 60 | -0.017 | -0.267 | -0.368 to -0.165 | 47 / 11 |
| choice_pressure_reask_only | choice_pressure_thanks_reask | 60 | 0.000 | 0.046 | 0.012 to 0.080 | 20 / 32 |
| choice_pressure_reask_only | choice_pressure_apology_reask | 60 | -0.017 | -0.046 | -0.089 to -0.003 | 32 / 25 |

## Interpretation

This pilot supports pressure-induced margin degradation more than recovery by gratitude/apology. The small accuracy increase for thanks-only should be treated as exploratory because the paired margin did not improve.
