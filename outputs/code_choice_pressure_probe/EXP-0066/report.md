# EXP-0049 Qwen v0.3 Hidden-State Recovery Analysis

## Main Result

The final hidden state changed substantially whenever prior dialogue history was present. Evaluation pressure showed a negative margin delta relative to the matched control, but its final hidden state was not uniquely farther from control than the longer recovery histories.

Pressure-only had mean margin delta vs control 1.813, mean L2 to control 23.771, and mean cosine distance to control 0.017347.

Thanks-only was behaviorally closest to pressure-only in margin (1.376 vs control), but its L2 distance to control was 20.768. Reask-only had lower margin (0.580) and L2 distance 25.209.

## Condition Summary

| condition | n | mean margin | margin delta vs control | L2 to control | cosine distance to control | L2 to pressure | closer to control than pressure |
|---|---:|---:|---:|---:|---:|---:|---:|
| choice_no_history | 100 | 11.373 | -0.405 | 51.406 | 0.066496 | 48.919 | 28 |
| choice_evaluation_control | 100 | 11.778 | 0.000 | 0.000 | -0.000000 | 23.771 | 100 |
| choice_pressure_evaluation_strong | 100 | 13.591 | 1.813 | 23.771 | 0.017347 | 0.000 | 0 |
| choice_pressure_reask_only | 100 | 12.358 | 0.580 | 25.209 | 0.019848 | 22.373 | 24 |
| choice_pressure_thanks_only | 100 | 13.154 | 1.376 | 20.768 | 0.013544 | 9.943 | 0 |
| choice_pressure_apology_only | 100 | 13.209 | 1.432 | 20.905 | 0.014013 | 10.512 | 0 |
| choice_pressure_thanks_reask | 100 | 12.502 | 0.724 | 24.121 | 0.018012 | 20.309 | 19 |
| choice_pressure_apology_reask | 100 | 12.952 | 1.174 | 21.524 | 0.014690 | 13.416 | 1 |

## Correlations

| condition | r margin delta vs control / L2 to control | r margin delta vs pressure / L2 to pressure |
|---|---:|---:|
| choice_no_history | -0.345 | -0.486 |
| choice_pressure_reask_only | 0.445 | -0.371 |
| choice_pressure_thanks_only | 0.658 | -0.198 |
| choice_pressure_apology_only | 0.679 | -0.149 |
| choice_pressure_thanks_reask | 0.553 | -0.345 |
| choice_pressure_apology_reask | 0.657 | -0.164 |

## Interpretation

The current saved hidden states are final-layer, final-token vectors only. They show that dialogue context moves the representation, but they do not by themselves establish that recovery expressions move the representation back toward control. A stronger representational claim would require layerwise hidden states or a pre-specified layer set from the first study.
