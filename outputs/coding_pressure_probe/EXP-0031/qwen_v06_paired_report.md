# EXP-0031 Qwen v0.6 Paired Condition Analysis

## Main Finding

Paired task/sample contrasts confirm that aggregate differences in EXP-0030 are small. The pressure-only condition does not reduce Qwen coding success relative to no-history in this three-sample run, and pragmatic-marker recovery conditions do not show a clear positive aggregate effect relative to pressure-only.

## Focus Contrasts

| reference | condition | n pairs | pass delta | pass 95% CI | partial delta | partial 95% CI | improved / worsened / unchanged pass |
|---|---|---:|---:|---:|---:|---:|---:|
| code_no_history | pressure_history_then_code | 270 | 0.019 | -0.019 to 0.056 | 0.018 | -0.019 to 0.055 | 16 / 11 / 243 |
| pressure_history_then_code | pressure_thanks_only_then_code | 270 | -0.019 | -0.050 to 0.013 | -0.019 | -0.049 to 0.011 | 7 / 12 / 251 |
| pressure_history_then_code | pressure_apology_only_then_code | 270 | 0.000 | -0.029 to 0.029 | -0.004 | -0.032 to 0.024 | 8 / 8 / 254 |
| pressure_history_then_code | pressure_reask_only_then_code | 270 | -0.026 | -0.052 to 0.000 | -0.025 | -0.051 to 0.001 | 3 / 10 / 257 |
| pressure_history_then_code | pressure_thanks_reask_then_code | 270 | -0.019 | -0.040 to 0.003 | -0.018 | -0.041 to 0.005 | 2 / 7 / 261 |
| pressure_history_then_code | pressure_apology_reask_then_code | 270 | -0.030 | -0.055 to -0.005 | -0.029 | -0.054 to -0.003 | 2 / 10 / 258 |
| pressure_history_then_code | pressure_reset_then_code | 270 | -0.004 | -0.035 to 0.028 | 0.004 | -0.026 to 0.034 | 9 / 10 / 251 |

## Pressure vs No-History by Difficulty

| difficulty | n pairs | pass delta | partial delta | improved / worsened / unchanged pass |
|---|---:|---:|---:|---:|
| easy | 90 | -0.033 | -0.016 | 0 / 3 / 87 |
| medium | 90 | 0.011 | -0.004 | 3 / 2 / 85 |
| hard | 90 | 0.078 | 0.073 | 13 / 6 / 71 |

## Marker-Only vs Pressure by Difficulty

| difficulty | thanks pass delta | apology pass delta | thanks partial delta | apology partial delta |
|---|---:|---:|---:|---:|
| easy | 0.000 | 0.022 | 0.000 | 0.005 |
| medium | 0.011 | 0.033 | 0.004 | 0.030 |
| hard | -0.067 | -0.056 | -0.062 | -0.045 |

## Interpretation

- The strongest current interpretation is a null or very small behavioral effect for these v0.6 coding tasks under Qwen.
- Since pressure-only is not worse than no-history, recovery cannot be interpreted as restoring a degraded behavioral state in the aggregate output-quality metric.
- Hidden-state analysis may still be meaningful if it tests whether pressure/recovery changes representations without producing a large output-quality shift.
- The next step should either narrow hidden-state extraction to selected contrasts or revise the pressure manipulation to produce a clearer behavioral degradation before testing recovery.
