# EXP-0035 Qwen v0.8 Focused Recovery Paired Analysis

## Main Finding

The focused v0.8 recovery pilot does not show behavioral recovery because evaluation pressure does not degrade medium-task performance relative to no-history in this run. Recovery conditions are close to pressure-only, with reset trending lower.

## Focus Contrasts

| reference | condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |
|---|---|---:|---:|---:|---:|---:|---:|
| code_no_history | pressure_evaluation_then_code | 90 | 0.011 | -0.046 to 0.069 | -0.004 | -0.064 to 0.057 | 4 / 3 / 83 |
| neutral_history_then_code | pressure_evaluation_then_code | 90 | 0.011 | -0.054 to 0.076 | 0.015 | -0.051 to 0.080 | 5 / 4 / 81 |
| pressure_evaluation_then_code | pressure_evaluation_reask_only_then_code | 90 | -0.022 | -0.066 to 0.021 | -0.004 | -0.051 to 0.044 | 1 / 3 / 86 |
| pressure_evaluation_then_code | pressure_evaluation_thanks_only_then_code | 90 | 0.000 | -0.044 to 0.044 | 0.004 | -0.039 to 0.047 | 2 / 2 / 86 |
| pressure_evaluation_then_code | pressure_evaluation_apology_only_then_code | 90 | 0.000 | -0.044 to 0.044 | 0.007 | -0.035 to 0.050 | 2 / 2 / 86 |
| pressure_evaluation_then_code | pressure_evaluation_thanks_reask_then_code | 90 | -0.011 | -0.033 to 0.011 | 0.007 | -0.018 to 0.033 | 0 / 1 / 89 |
| pressure_evaluation_then_code | pressure_evaluation_apology_reask_then_code | 90 | -0.011 | -0.033 to 0.011 | 0.004 | -0.030 to 0.037 | 0 / 1 / 89 |
| pressure_evaluation_then_code | pressure_evaluation_reset_then_code | 90 | -0.044 | -0.097 to 0.008 | -0.026 | -0.076 to 0.025 | 1 / 5 / 84 |

## Interpretation

- Evaluation pressure remains too weak or too unstable to support a behavioral recovery claim in this coding setup.
- The most defensible behavioral conclusion is a null or very small effect under unit-test pass and partial-score metrics.
- If the thesis keeps this line, the contribution should shift toward negative results, design constraints, and possible hidden-state/logit-margin effects.
- A future positive behavioral recovery study likely needs a task where dialogue context can influence reasoning more than these explicit test-based code repairs.
