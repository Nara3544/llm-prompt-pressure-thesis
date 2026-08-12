# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control -0.400, mean L2 to control 35.297, and mean cosine distance to control 0.030260.

Thanks-only was behaviorally closest to pressure-only in margin (-0.419 vs control), but its L2 distance to control was 37.409. Reask-only had lower margin (-0.569) and L2 distance 39.206.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 20 | 2.313 | 0.406 | 35.236 | 0.029156 | 52.414 | 20 |
| choice_evaluation_control | 20 | 1.906 | 0.000 | 0.000 | 0.000000 | 35.297 | 20 |
| choice_pressure_evaluation_strong | 20 | 1.506 | -0.400 | 35.297 | 0.030260 | 0.000 | 0 |
| choice_pressure_reask_only | 20 | 1.338 | -0.569 | 39.206 | 0.036625 | 16.549 | 0 |
| choice_pressure_thanks_only | 20 | 1.488 | -0.419 | 37.409 | 0.033826 | 10.081 | 0 |
| choice_pressure_apology_only | 20 | 1.412 | -0.494 | 38.833 | 0.036360 | 11.227 | 0 |
| choice_pressure_thanks_reask | 20 | 1.369 | -0.538 | 38.854 | 0.035879 | 16.973 | 0 |
| choice_pressure_apology_reask | 20 | 1.281 | -0.625 | 39.766 | 0.037675 | 17.449 | 0 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.144 | 0.446 |
| choice_pressure_reask_only | -0.141 | 0.102 |
| choice_pressure_thanks_only | 0.010 | -0.140 |
| choice_pressure_apology_only | -0.127 | -0.180 |
| choice_pressure_thanks_reask | -0.082 | 0.053 |
| choice_pressure_apology_reask | -0.015 | -0.051 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
