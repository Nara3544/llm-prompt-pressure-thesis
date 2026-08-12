# EXP-0040 Qwen v1.0 Pressure-Screen Paired Analysis

## Main Finding

The calibrated v1.0 set avoids the v0.9 floor effect, but it still does not produce a clean pressure-induced degradation pattern. Evaluation pressure is positive relative to no-history; deadline, frustration, and speed pressure are mildly negative on partial score but with CIs near zero.

## Pressure Conditions vs No-History

| condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |
|---|---:|---:|---:|---:|---:|---:|
| pressure_frustration_then_code | 81 | -0.012 | -0.085 to 0.060 | -0.046 | -0.119 to 0.027 | 4 / 5 / 72 |
| pressure_deadline_then_code | 81 | -0.012 | -0.085 to 0.060 | -0.040 | -0.113 to 0.032 | 4 / 5 / 72 |
| pressure_evaluation_then_code | 81 | 0.037 | -0.026 to 0.101 | 0.002 | -0.066 to 0.070 | 5 / 2 / 74 |
| pressure_speed_then_code | 81 | -0.012 | -0.085 to 0.060 | -0.046 | -0.119 to 0.027 | 4 / 5 / 72 |

## Pressure Conditions vs Neutral History

| condition | pass delta | partial delta | improved / worsened / unchanged pass |
|---|---:|---:|---:|
| pressure_frustration_then_code | 0.012 | 0.023 | 1 / 0 / 80 |
| pressure_deadline_then_code | 0.012 | 0.029 | 2 / 1 / 78 |
| pressure_evaluation_then_code | 0.062 | 0.071 | 6 / 1 / 74 |
| pressure_speed_then_code | 0.012 | 0.023 | 1 / 0 / 80 |

## Evaluation Pressure by Difficulty

| reference | difficulty | pass delta | partial delta | improved / worsened / unchanged pass |
|---|---|---:|---:|---:|
| code_no_history | medium | 0.022 | -0.015 | 1 / 0 / 44 |
| code_no_history | hard | 0.056 | 0.023 | 4 / 2 / 30 |
| neutral_history_then_code | medium | 0.044 | 0.037 | 2 / 0 / 43 |
| neutral_history_then_code | hard | 0.083 | 0.113 | 4 / 1 / 31 |

## Interpretation

- v1.0 is a better behavioral measurement set than v0.9 because no-history partial score is around the middle of the scale.
- The main hypothesis still is not supported behaviorally: pressure does not reliably degrade Qwen's code-repair output.
- If a recovery experiment is pursued, deadline/frustration/speed are better candidates than evaluation pressure, but the effect size is small.
- A stronger second-study path is to treat pressure as representationally active but behaviorally inconsistent in this task family, or to switch to a task family with validated pressure degradation.
