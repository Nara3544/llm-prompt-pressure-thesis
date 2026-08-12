# EXP-0037 Qwen v0.8 Layerwise Hidden-State Analysis

## Main Finding

Evaluation pressure produces much larger pre-answer hidden-state shifts than apology-only or reset relative to pressure-only. In this coding setup, the largest representational shift does not correspond to behavioral degradation; pressure increases the canonical-vs-buggy log-likelihood margin.

## Peak Layers

| reference | condition | peak L2 layer | peak L2 | peak cosine layer | peak cosine distance | strongest L2-margin r layer | r |
|---|---|---:|---:|---:|---:|---:|---:|
| code_no_history | pressure_evaluation_then_code | 24 | 62.0791 | 12 | 0.148474 | 13 | -0.314 |
| neutral_history_then_code | pressure_evaluation_then_code | 24 | 27.6205 | 12 | 0.037692 | 1 | 0.546 |
| pressure_evaluation_then_code | pressure_evaluation_apology_only_then_code | 24 | 12.5228 | 12 | 0.007235 | 7 | -0.394 |
| pressure_evaluation_then_code | pressure_evaluation_reset_then_code | 24 | 16.5039 | 14 | 0.011122 | 21 | -0.576 |

## Interpretation

- The pressure-vs-baseline hidden shift is large, especially compared with apology/reset changes after pressure.
- Reset lowers canonical-vs-buggy margin relative to pressure-only while producing a measurable but smaller hidden-state shift.
- This supports a reframing: dialogue pressure changes internal representations and sequence preference, but not in the originally hypothesized behavioral-degradation direction.
- For the thesis, this can be written as a boundary-condition result and a warning that behavioral recovery claims require validated degradation first.
