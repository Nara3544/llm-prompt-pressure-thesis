# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control -0.608, mean L2 to control 33.325, and mean cosine distance to control 0.027780.

Thanks-only was behaviorally closest to pressure-only in margin (-0.535 vs control), but its L2 distance to control was 34.745. Reask-only had lower margin (-0.853) and L2 distance 39.659.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 100 | 3.182 | 0.022 | 36.736 | 0.033584 | 50.673 | 100 |
| choice_evaluation_control | 100 | 3.160 | 0.000 | 0.000 | -0.000000 | 33.325 | 100 |
| choice_pressure_evaluation_strong | 100 | 2.553 | -0.608 | 33.325 | 0.027780 | 0.000 | 0 |
| choice_pressure_reask_only | 100 | 2.307 | -0.853 | 39.659 | 0.038096 | 19.628 | 0 |
| choice_pressure_thanks_only | 100 | 2.625 | -0.535 | 34.745 | 0.030056 | 11.511 | 0 |
| choice_pressure_apology_only | 100 | 2.444 | -0.716 | 36.675 | 0.033284 | 12.285 | 0 |
| choice_pressure_thanks_reask | 100 | 2.361 | -0.799 | 39.375 | 0.037452 | 20.639 | 0 |
| choice_pressure_apology_reask | 100 | 2.255 | -0.905 | 40.093 | 0.038787 | 21.257 | 0 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.148 | 0.228 |
| choice_pressure_reask_only | -0.385 | -0.294 |
| choice_pressure_thanks_only | -0.084 | 0.272 |
| choice_pressure_apology_only | -0.213 | -0.129 |
| choice_pressure_thanks_reask | -0.346 | -0.238 |
| choice_pressure_apology_reask | -0.354 | -0.318 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
