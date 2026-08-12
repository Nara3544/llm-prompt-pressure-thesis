# EXP-0080 Hidden-State Recovery Analysis

## Main Result

The tested dialogue conditions produced distinct final-hidden-state vectors relative to control. Evaluation pressure showed a negative margin delta relative to the matched control; representation distance and behavioral direction should therefore be interpreted separately.

Pressure-only had mean margin delta vs control -0.821, mean L2 to control 32.948, and mean cosine distance to control 0.027240.

Thanks-only had margin delta -0.739 vs control, L2 distance 34.408 to control, and L2 distance 12.435 to pressure. Reask-only had margin delta -1.037 and L2 distance 39.602 to control.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 400 | 3.894 | -0.205 | 37.205 | 0.034902 | 50.713 | 400 |
| choice_evaluation_control | 400 | 4.099 | 0.000 | 0.000 | 0.000000 | 32.948 | 400 |
| choice_pressure_evaluation_strong | 400 | 3.278 | -0.821 | 32.948 | 0.027240 | 0.000 | 0 |
| choice_pressure_reask_only | 400 | 3.062 | -1.037 | 39.602 | 0.037979 | 19.692 | 0 |
| choice_pressure_thanks_only | 400 | 3.361 | -0.739 | 34.408 | 0.029566 | 12.435 | 0 |
| choice_pressure_apology_only | 400 | 3.170 | -0.929 | 36.459 | 0.032991 | 12.977 | 0 |
| choice_pressure_thanks_reask | 400 | 3.095 | -1.005 | 39.313 | 0.037342 | 20.772 | 0 |
| choice_pressure_apology_reask | 400 | 3.008 | -1.091 | 39.878 | 0.038389 | 21.234 | 0 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.231 | 0.108 |
| choice_pressure_reask_only | -0.457 | -0.198 |
| choice_pressure_thanks_only | -0.229 | 0.283 |
| choice_pressure_apology_only | -0.342 | 0.002 |
| choice_pressure_thanks_reask | -0.406 | -0.141 |
| choice_pressure_apology_reask | -0.403 | -0.187 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
