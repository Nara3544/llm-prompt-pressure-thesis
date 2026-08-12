# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control -0.767, mean L2 to control 33.114, and mean cosine distance to control 0.027449.

Thanks-only was behaviorally closest to pressure-only in margin (-0.695 vs control), but its L2 distance to control was 34.502. Reask-only had lower margin (-1.002) and L2 distance 39.716.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 200 | 3.537 | -0.141 | 37.436 | 0.035085 | 50.905 | 200 |
| choice_evaluation_control | 200 | 3.678 | 0.000 | 0.000 | -0.000000 | 33.114 | 200 |
| choice_pressure_evaluation_strong | 200 | 2.911 | -0.767 | 33.114 | 0.027449 | 0.000 | 0 |
| choice_pressure_reask_only | 200 | 2.676 | -1.002 | 39.716 | 0.038157 | 19.678 | 0 |
| choice_pressure_thanks_only | 200 | 2.983 | -0.695 | 34.502 | 0.029640 | 11.968 | 0 |
| choice_pressure_apology_only | 200 | 2.791 | -0.888 | 36.492 | 0.032970 | 12.598 | 0 |
| choice_pressure_thanks_reask | 200 | 2.719 | -0.959 | 39.448 | 0.037540 | 20.795 | 0 |
| choice_pressure_apology_reask | 200 | 2.623 | -1.055 | 40.012 | 0.038596 | 21.299 | 0 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.175 | 0.123 |
| choice_pressure_reask_only | -0.407 | -0.185 |
| choice_pressure_thanks_only | -0.114 | 0.272 |
| choice_pressure_apology_only | -0.249 | -0.073 |
| choice_pressure_thanks_reask | -0.359 | -0.148 |
| choice_pressure_apology_reask | -0.347 | -0.207 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
