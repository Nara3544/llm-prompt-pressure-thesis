# EXP-0075 Hidden-State Recovery Analysis

## Main Result

The tested dialogue conditions produced distinct final-hidden-state vectors relative to control. Evaluation pressure showed a positive margin delta relative to the matched control; representation distance and behavioral direction should therefore be interpreted separately.

Pressure-only had mean margin delta vs control 1.971, mean L2 to control 24.755, and mean cosine distance to control 0.018221.

Thanks-only had margin delta 1.528 vs control, L2 distance 21.239 to control, and L2 distance 9.825 to pressure. Reask-only had margin delta 0.764 and L2 distance 25.154 to control.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 200 | 12.591 | 0.017 | 45.017 | 0.054122 | 41.367 | 48 |
| choice_evaluation_control | 200 | 12.574 | 0.000 | 0.000 | -0.000000 | 24.755 | 200 |
| choice_pressure_evaluation_strong | 200 | 14.545 | 1.971 | 24.755 | 0.018221 | 0.000 | 0 |
| choice_pressure_reask_only | 200 | 13.338 | 0.764 | 25.154 | 0.019016 | 21.374 | 36 |
| choice_pressure_thanks_only | 200 | 14.101 | 1.528 | 21.239 | 0.013640 | 9.825 | 0 |
| choice_pressure_apology_only | 200 | 14.101 | 1.528 | 21.377 | 0.013921 | 10.451 | 0 |
| choice_pressure_thanks_reask | 200 | 13.479 | 0.906 | 24.301 | 0.017621 | 19.732 | 30 |
| choice_pressure_apology_reask | 200 | 13.890 | 1.317 | 22.117 | 0.014822 | 13.433 | 2 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.298 | -0.465 |
| choice_pressure_reask_only | 0.443 | -0.334 |
| choice_pressure_thanks_only | 0.677 | -0.240 |
| choice_pressure_apology_only | 0.658 | -0.344 |
| choice_pressure_thanks_reask | 0.539 | -0.320 |
| choice_pressure_apology_reask | 0.625 | -0.327 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
