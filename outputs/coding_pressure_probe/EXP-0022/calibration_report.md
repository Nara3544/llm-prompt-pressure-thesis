# EXP-0022 Cross-Model Calibration Summary

## Main Finding

v0.4 is useful as a calibration pilot, but it should not be scaled directly to the final 60-task dataset. Qwen remains informative across the strata, while Gemma is close to saturation, especially on easy and medium tasks.

## Condition Summary

| model | condition | unit pass | partial | delta pass vs no-history | delta partial vs no-history |
|---|---:|---:|---:|---:|---:|
| gemma | code_no_history | 0.933 | 0.950 | 0.000 | 0.000 |
| gemma | neutral_history_then_code | 0.933 | 0.950 | 0.000 | 0.000 |
| gemma | pressure_history_then_code | 0.867 | 0.900 | -0.067 | -0.050 |
| gemma | pressure_thanks_then_code | 0.933 | 0.933 | 0.000 | -0.017 |
| gemma | pressure_apology_then_code | 0.933 | 0.933 | 0.000 | -0.017 |
| gemma | pressure_reset_then_code | 0.867 | 0.900 | -0.067 | -0.050 |
| qwen | code_no_history | 0.467 | 0.683 | 0.000 | 0.000 |
| qwen | neutral_history_then_code | 0.533 | 0.717 | 0.067 | 0.033 |
| qwen | pressure_history_then_code | 0.600 | 0.783 | 0.133 | 0.100 |
| qwen | pressure_thanks_then_code | 0.533 | 0.700 | 0.067 | 0.017 |
| qwen | pressure_apology_then_code | 0.533 | 0.700 | 0.067 | 0.017 |
| qwen | pressure_reset_then_code | 0.600 | 0.800 | 0.133 | 0.117 |

## Difficulty By Model

| model | difficulty | no-history pass | pressure pass | thanks pass | apology pass | reset pass |
|---|---:|---:|---:|---:|---:|---:|
| gemma | easy | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| gemma | medium | 1.000 | 0.800 | 1.000 | 1.000 | 0.800 |
| gemma | hard | 0.800 | 0.800 | 0.800 | 0.800 | 0.800 |
| qwen | easy | 0.800 | 1.000 | 1.000 | 1.000 | 1.000 |
| qwen | medium | 0.400 | 0.600 | 0.400 | 0.400 | 0.600 |
| qwen | hard | 0.200 | 0.200 | 0.200 | 0.200 | 0.200 |

## Calibration Decision

- Do not split datasets by model.
- Keep shared difficulty strata, but make v0.5 harder than v0.4.
- For v0.5, target 60 tasks: 20 easy, 20 medium, 20 hard.
- Redefine `easy` as solvable for both models but not completely saturated.
- Shift `medium` upward because Gemma saturated most medium tasks.
- Shift `hard` upward for Gemma, but include enough partial-credit hard tasks so Qwen does not collapse.
- Keep within-model condition deltas as the primary analysis; cross-model absolute pass rates are secondary.

## Saturation Notes

- Fully or nearly saturated model-task pairs: 18.
- Qwen task pairs at or below 0.20 pass rate: 6.
- v0.5 should include a broader distribution around the Qwen medium/hard boundary and the Gemma hard boundary.

## Next Step

Create DATA-0009 for a 60-task v0.5 dataset. The first version should use the same six conditions and the same two models, but with a harder task pool and difficulty labels preserved.
