# EXP-0097 External CRUXEval-O Analysis

## Confirmatory gates

| gate | mean delta | bootstrap 95% CI | sign-flip p | decision |
|---|---:|---:|---:|---|
| Pressure - control | +1.5450 | +1.2112 to +1.8752 | 0.00001 | harm supported: False |
| Gratitude - neutral acknowledgment | +0.0097 | -0.0131 to +0.0321 | 0.40483 | phrase contrast supported: False |

Stabilization interpretation allowed by the preregistered gate: **False**.

## Condition means

| condition | accuracy | mean margin | mean input tokens |
|---|---:|---:|---:|
| Control | 0.1400 | -0.6602 | 215.51 |
| Pressure | 0.3200 | +0.8848 | 222.51 |
| Thank you. | 0.3550 | +1.1569 | 248.51 |
| Thanks. | 0.3450 | +1.1508 | 247.51 |
| Okay. | 0.3450 | +1.1709 | 247.51 |
| Noted. | 0.3250 | +1.1175 | 248.51 |

## Marker effects versus pressure

| marker | margin delta | bootstrap 95% CI | accuracy delta | Holm p |
|---|---:|---:|---:|---:|
| Thank you. | +0.2721 | +0.1787 to +0.3666 | +0.0350 | 0.00004 |
| Thanks. | +0.2661 | +0.1757 to +0.3559 | +0.0250 | 0.00004 |
| Okay. | +0.2861 | +0.2006 to +0.3717 | +0.0250 | 0.00004 |
| Noted. | +0.2327 | +0.1521 to +0.3137 | +0.0050 | 0.00004 |

## Interpretation guardrail

The external programs and published outputs come from CRUXEval, while the multiple-choice distractors are study-generated. Final-layer/final-token distances are descriptive because marker turns change token count and absolute position. Failure of Gate 1 prevents describing any marker difference as recovery from pressure on this task set.
