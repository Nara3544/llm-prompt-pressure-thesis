# EXP-0084 Standardized Cross-Model Reanalysis

Raw logit margins are not directly comparable across model families. This reanalysis therefore reports each model's paired standardized effect and sign-based effect before presenting a task-matched standardized interaction.

| model | contrast | raw delta | paired dz (95% CI) | sign rank-biserial |
|---|---|---:|---:|---:|
| Qwen3.5-2B | pressure_minus_control | -0.7669 | -0.849 (-1.030, -0.690) | -0.640 |
| Qwen3.5-2B | thanks_minus_pressure | +0.0719 | +0.217 (+0.081, +0.357) | +0.175 |
| Gemma-4-E2B-it | pressure_minus_control | +1.9711 | +0.880 (+0.755, +1.074) | +0.820 |
| Gemma-4-E2B-it | thanks_minus_pressure | -0.4435 | -0.702 (-0.870, -0.561) | -0.580 |

The standardized results support a direction reversal, not a claim that one model is universally more pressure-sensitive. Only one checkpoint per family and one task bank were tested.
