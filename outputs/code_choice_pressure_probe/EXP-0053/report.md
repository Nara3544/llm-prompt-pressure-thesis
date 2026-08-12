# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control -0.479, mean L2 to control 33.535, and mean cosine distance to control 0.028102.

Thanks-only was behaviorally closest to pressure-only in margin (-0.423 vs control), but its L2 distance to control was 35.186. Reask-only had lower margin (-0.700) and L2 distance 39.581.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 60 | 2.850 | 0.185 | 36.605 | 0.033159 | 51.428 | 60 |
| choice_evaluation_control | 60 | 2.665 | 0.000 | 0.000 | -0.000000 | 33.535 | 60 |
| choice_pressure_evaluation_strong | 60 | 2.185 | -0.479 | 33.535 | 0.028102 | 0.000 | 0 |
| choice_pressure_reask_only | 60 | 1.965 | -0.700 | 39.581 | 0.037930 | 19.050 | 0 |
| choice_pressure_thanks_only | 60 | 2.242 | -0.423 | 35.186 | 0.030782 | 11.205 | 0 |
| choice_pressure_apology_only | 60 | 2.073 | -0.592 | 37.060 | 0.033967 | 12.044 | 0 |
| choice_pressure_thanks_reask | 60 | 2.010 | -0.654 | 39.213 | 0.037132 | 19.839 | 0 |
| choice_pressure_apology_reask | 60 | 1.919 | -0.746 | 40.026 | 0.038662 | 20.380 | 0 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | 0.051 | 0.402 |
| choice_pressure_reask_only | -0.314 | -0.321 |
| choice_pressure_thanks_only | -0.094 | 0.078 |
| choice_pressure_apology_only | -0.225 | -0.277 |
| choice_pressure_thanks_reask | -0.279 | -0.252 |
| choice_pressure_apology_reask | -0.279 | -0.343 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
