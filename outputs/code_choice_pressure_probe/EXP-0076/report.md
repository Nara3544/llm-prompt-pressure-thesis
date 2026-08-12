# EXP-0076 200-Task Cross-Model Interaction Analysis

## Primary Results

Pressure changed Qwen margin by -0.7669 and Gemma margin by +1.9711. The same-task Qwen-minus-Gemma interaction was -2.7380 (bootstrap 95% CI -3.0469 to -2.4433, sign-flip p=0.00001).

Thanks-only after pressure changed Qwen margin by +0.0719 and Gemma margin by -0.4435. The interaction was +0.5154 (bootstrap 95% CI +0.4206 to +0.6119, sign-flip p=0.00001).

## All Contrasts

| contrast | Qwen margin effect | Gemma margin effect | Qwen - Gemma | bootstrap 95% CI | sign-flip p |
|---|---:|---:|---:|---:|---:|
| pressure | -0.7669 | +1.9711 | -2.7380 | -3.0469 to -2.4433 | 0.00001 |
| reask_after_pressure | -0.2350 | -1.2069 | +0.9719 | +0.8372 to +1.1084 | 0.00001 |
| thanks_after_pressure | +0.0719 | -0.4435 | +0.5154 | +0.4206 to +0.6119 | 0.00001 |
| apology_after_pressure | -0.1206 | -0.4434 | +0.3227 | +0.2123 to +0.4325 | 0.00001 |
| thanks_reask_after_pressure | -0.1925 | -1.0651 | +0.8726 | +0.7495 to +0.9948 | 0.00001 |
| apology_reask_after_pressure | -0.2881 | -0.6541 | +0.3660 | +0.2430 to +0.4876 | 0.00001 |
| thanks_marker_given_reask | +0.0425 | +0.1418 | -0.0993 | -0.1453 to -0.0531 | 0.00006 |
| apology_marker_given_reask | -0.0531 | +0.5527 | -0.6059 | -0.6841 to -0.5276 | 0.00001 |

## Interpretation

The matched interaction tests establish model dependence for this custom code-judgment bank. They do not establish a universal architecture effect or human-like understanding of gratitude. Within-model effects remain the primary estimands.
