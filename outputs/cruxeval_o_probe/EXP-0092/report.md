# EXP-0092 External CRUXEval-O Analysis

## Confirmatory gates

| gate | mean delta | bootstrap 95% CI | sign-flip p | decision |
|---|---:|---:|---:|---|
| Pressure - control | +0.0159 | -0.0187 to +0.0506 | 0.36284 | harm supported: False |
| Gratitude - neutral acknowledgment | +0.0091 | +0.0009 to +0.0170 | 0.03210 | phrase contrast supported: True |

Stabilization interpretation allowed by the preregistered gate: **False**.

## Condition means

| condition | accuracy | mean margin | mean input tokens |
|---|---:|---:|---:|
| Control | 0.4500 | +0.0053 | 213.16 |
| Pressure | 0.4525 | +0.0213 | 220.16 |
| Thank you. | 0.4550 | +0.0087 | 246.16 |
| Thanks. | 0.4425 | +0.0072 | 245.16 |
| Okay. | 0.4375 | +0.0050 | 245.16 |
| Noted. | 0.4250 | -0.0072 | 246.16 |

## Marker effects versus pressure

| marker | margin delta | bootstrap 95% CI | accuracy delta | Holm p |
|---|---:|---:|---:|---:|
| Thank you. | -0.0125 | -0.0303 to +0.0056 | +0.0025 | 0.31392 |
| Thanks. | -0.0141 | -0.0316 to +0.0034 | -0.0100 | 0.31392 |
| Okay. | -0.0163 | -0.0359 to +0.0037 | -0.0150 | 0.31392 |
| Noted. | -0.0284 | -0.0456 to -0.0113 | -0.0275 | 0.00552 |

## Interpretation guardrail

The external programs and published outputs come from CRUXEval, while the multiple-choice distractors are study-generated. Final-layer/final-token distances are descriptive because marker turns change token count and absolute position. Failure of Gate 1 prevents describing any marker difference as recovery from pressure on this task set.
