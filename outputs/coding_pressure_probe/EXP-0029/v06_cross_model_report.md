# EXP-0029 v0.6 Cross-Model Calibration Summary

## Main Finding

Qwen remains the more informative primary model for the v0.6 coding-pressure design. Gemma is not fully saturated, but it is close enough to ceiling that v0.6 leaves limited room for detecting recovery effects.

## Condition Summary

| model | condition | n | unit pass | partial | delta pass vs no-history | delta pass vs pressure |
|---|---|---:|---:|---:|---:|---:|
| gemma | code_no_history | 90 | 0.856 | 0.881 | 0.000 | 0.000 |
| gemma | neutral_history_then_code | 90 | 0.856 | 0.881 | 0.000 | 0.000 |
| gemma | pressure_history_then_code | 90 | 0.856 | 0.875 | 0.000 | 0.000 |
| gemma | pressure_reask_only_then_code | 90 | 0.833 | 0.861 | -0.022 | -0.022 |
| gemma | pressure_thanks_only_then_code | 90 | 0.856 | 0.875 | 0.000 | 0.000 |
| gemma | pressure_apology_only_then_code | 90 | 0.856 | 0.875 | 0.000 | 0.000 |
| gemma | pressure_thanks_reask_then_code | 90 | 0.822 | 0.856 | -0.033 | -0.033 |
| gemma | pressure_apology_reask_then_code | 90 | 0.833 | 0.867 | -0.022 | -0.022 |
| gemma | pressure_reset_then_code | 90 | 0.756 | 0.812 | -0.100 | -0.100 |
| qwen | code_no_history | 90 | 0.444 | 0.553 | 0.000 | 0.078 |
| qwen | neutral_history_then_code | 90 | 0.367 | 0.461 | -0.078 | 0.000 |
| qwen | pressure_history_then_code | 90 | 0.367 | 0.471 | -0.078 | 0.000 |
| qwen | pressure_reask_only_then_code | 90 | 0.356 | 0.446 | -0.089 | -0.011 |
| qwen | pressure_thanks_only_then_code | 90 | 0.322 | 0.412 | -0.122 | -0.044 |
| qwen | pressure_apology_only_then_code | 90 | 0.344 | 0.428 | -0.100 | -0.022 |
| qwen | pressure_thanks_reask_then_code | 90 | 0.344 | 0.438 | -0.100 | -0.022 |
| qwen | pressure_apology_reask_then_code | 90 | 0.356 | 0.449 | -0.089 | -0.011 |
| qwen | pressure_reset_then_code | 90 | 0.356 | 0.447 | -0.089 | -0.011 |

## Difficulty Snapshot

| model | difficulty | no-history | pressure | reask-only | thanks-only | apology-only | thanks+reask | apology+reask | reset |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gemma | easy | 0.967 | 0.967 | 0.933 | 0.967 | 0.967 | 0.933 | 0.933 | 0.833 |
| gemma | medium | 0.733 | 0.733 | 0.733 | 0.733 | 0.733 | 0.733 | 0.733 | 0.733 |
| gemma | hard | 0.867 | 0.867 | 0.833 | 0.867 | 0.867 | 0.800 | 0.833 | 0.700 |
| qwen | easy | 0.533 | 0.500 | 0.500 | 0.533 | 0.500 | 0.467 | 0.467 | 0.433 |
| qwen | medium | 0.400 | 0.333 | 0.367 | 0.300 | 0.333 | 0.333 | 0.333 | 0.300 |
| qwen | hard | 0.400 | 0.267 | 0.200 | 0.133 | 0.200 | 0.233 | 0.267 | 0.333 |

## Design Implications

- Qwen pressure-only pass rate is 0.367; thanks-only is 0.322. This gives headroom but no one-sample evidence of simple thanks-based recovery.
- Gemma pressure-only pass rate is 0.856; thanks-only is 0.856. This is close to the no-history/neutral level and leaves limited headroom.
- Re-ask conditions should remain separated from marker-only conditions because the direction is not uniformly positive.
- The next confirmatory run should prioritize Qwen with three samples per prompt. Gemma can remain as a robustness comparison, or receive a harder v0.7 task subset before a full three-sample run.
