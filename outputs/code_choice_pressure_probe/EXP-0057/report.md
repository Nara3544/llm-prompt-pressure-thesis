# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control 1.637, mean L2 to control 23.311, and mean cosine distance to control 0.016505.

Thanks-only was behaviorally closest to pressure-only in margin (1.260 vs control), but its L2 distance to control was 20.929. Reask-only had lower margin (0.346) and L2 distance 26.390.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 60 | 10.294 | -0.604 | 58.632 | 0.079036 | 57.031 | 21 |
| choice_evaluation_control | 60 | 10.898 | 0.000 | 0.000 | -0.000000 | 23.311 | 60 |
| choice_pressure_evaluation_strong | 60 | 12.534 | 1.637 | 23.311 | 0.016505 | 0.000 | 0 |
| choice_pressure_reask_only | 60 | 11.244 | 0.346 | 26.390 | 0.021469 | 23.993 | 18 |
| choice_pressure_thanks_only | 60 | 12.157 | 1.260 | 20.929 | 0.013576 | 10.128 | 0 |
| choice_pressure_apology_only | 60 | 12.236 | 1.339 | 21.156 | 0.014125 | 10.713 | 0 |
| choice_pressure_thanks_reask | 60 | 11.413 | 0.516 | 24.866 | 0.018925 | 21.247 | 14 |
| choice_pressure_apology_reask | 60 | 11.924 | 1.026 | 21.677 | 0.014759 | 13.569 | 1 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.285 | -0.420 |
| choice_pressure_reask_only | 0.323 | -0.397 |
| choice_pressure_thanks_only | 0.474 | -0.178 |
| choice_pressure_apology_only | 0.537 | -0.043 |
| choice_pressure_thanks_reask | 0.413 | -0.354 |
| choice_pressure_apology_reask | 0.483 | -0.107 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
