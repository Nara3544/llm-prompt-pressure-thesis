# EXP-0098 Qwen-Gemma CRUXEval-O Comparison

This is a secondary/exploratory, task-paired comparison. Standardized effects divide each model's within-task contrast by that model's pooled margin SD across all six conditions.

## Gate interactions

| contrast | Qwen std. effect | Gemma std. effect | Gemma - Qwen | bootstrap 95% CI | p |
|---|---:|---:|---:|---:|---:|
| Pressure - control | +0.0116 | +0.3019 | +0.2903 | +0.2176 to +0.3641 | 0.00001 |
| Gratitude - neutral | +0.0066 | +0.0019 | -0.0047 | -0.0116 to +0.0022 | 0.18355 |

## Marker interactions

| marker | Qwen std. effect | Gemma std. effect | Gemma - Qwen | bootstrap 95% CI | Holm p |
|---|---:|---:|---:|---:|---:|
| Thank you. | -0.0091 | +0.0532 | +0.0623 | +0.0409 to +0.0838 | 0.00004 |
| Thanks. | -0.0102 | +0.0520 | +0.0622 | +0.0412 to +0.0831 | 0.00004 |
| Okay. | -0.0118 | +0.0559 | +0.0677 | +0.0465 to +0.0891 | 0.00004 |
| Noted. | -0.0207 | +0.0455 | +0.0662 | +0.0464 to +0.0860 | 0.00004 |

## Interpretation boundary

Neither model showed the preregistered pressure-harm pattern on this external task set, so marker effects cannot be described as recovery from pressure. Generated-answer accuracy is secondary because model and condition format rates differ. Raw hidden-state spaces are not compared across architectures.
