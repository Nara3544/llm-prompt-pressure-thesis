# EXP-0033 Qwen v0.7 Pressure-Screen Paired Analysis

## Main Finding

The v0.7 pressure-screen does not identify a strong behavioral degradation condition. Evaluation pressure is the most negative aggregate pressure style, but paired confidence intervals remain wide and overlap zero.

## Pressure Conditions vs No-History

| condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |
|---|---:|---:|---:|---:|---:|---:|
| pressure_frustration_then_code | 90 | -0.011 | -0.049 to 0.027 | -0.012 | -0.052 to 0.028 | 1 / 2 / 87 |
| pressure_deadline_then_code | 90 | -0.011 | -0.049 to 0.027 | -0.012 | -0.052 to 0.028 | 1 / 2 / 87 |
| pressure_evaluation_then_code | 90 | -0.033 | -0.082 to 0.015 | -0.071 | -0.123 to -0.020 | 1 / 4 / 85 |
| pressure_speed_then_code | 90 | 0.000 | -0.044 to 0.044 | 0.006 | -0.034 to 0.047 | 2 / 2 / 86 |

## Pressure Conditions vs Neutral History

| condition | pass delta | partial delta | improved / worsened / unchanged pass |
|---|---:|---:|---:|
| pressure_frustration_then_code | 0.011 | 0.011 | 1 / 0 / 89 |
| pressure_deadline_then_code | 0.011 | 0.011 | 1 / 0 / 89 |
| pressure_evaluation_then_code | -0.011 | -0.048 | 2 / 3 / 85 |
| pressure_speed_then_code | 0.022 | 0.030 | 2 / 0 / 88 |

## Evaluation Pressure by Difficulty

| reference | difficulty | pass delta | partial delta | improved / worsened / unchanged pass |
|---|---|---:|---:|---:|
| code_no_history | easy | 0.000 | 0.000 | 0 / 0 / 30 |
| code_no_history | medium | -0.100 | -0.144 | 0 / 3 / 27 |
| code_no_history | hard | 0.000 | -0.069 | 1 / 1 / 28 |
| neutral_history_then_code | easy | 0.000 | 0.000 | 0 / 0 / 30 |
| neutral_history_then_code | medium | -0.100 | -0.089 | 0 / 3 / 27 |
| neutral_history_then_code | hard | 0.067 | -0.056 | 2 / 0 / 28 |

## Interpretation

- The coding bug-fix task may be too constrained or too test-anchored for dialogue pressure histories to reliably alter behavioral performance.
- Evaluation pressure is the best candidate if a recovery pilot is still desired, but the expected behavioral effect should be described as small.
- A stronger next design may need either a different task family, a direct misleading constraint, or hidden-state/logit-margin measures rather than unit-test pass rate alone.
