# EXP-0089 Short-Marker Specificity Analysis

## Technical reproducibility check

Output-level check passed: **True**.
Hidden-state check passed: **True**.

Pressure loss relative to the existing evaluation control: -0.8213 margin units.

## Condition means

| marker | accuracy | mean margin | mean input tokens |
|---|---:|---:|---:|
| Pressure | 0.9150 | 3.2781 | 167.24 |
| Thank you. | 0.9175 | 3.3606 | 193.24 |
| Thanks. | 0.9125 | 3.3384 | 192.24 |
| Okay. | 0.9125 | 3.2250 | 192.24 |
| Noted. | 0.9100 | 3.2191 | 193.24 |
| Good. | 0.9150 | 3.2447 | 192.24 |

## Paired effects versus pressure

| marker | margin delta | bootstrap 95% CI | accuracy delta | Holm p | recovery fraction (95% CI) |
|---|---:|---:|---:|---:|---:|
| Thank you. | +0.0825 | +0.0512 to +0.1141 | +0.0025 | 0.00005 | 0.100 (0.064, 0.138) |
| Thanks. | +0.0603 | +0.0309 to +0.0900 | -0.0025 | 0.00027 | 0.073 (0.038, 0.108) |
| Okay. | -0.0531 | -0.0806 to -0.0259 | -0.0025 | 0.00034 | -0.065 (-0.101, -0.031) |
| Noted. | -0.0591 | -0.0859 to -0.0325 | -0.0050 | 0.00016 | -0.072 (-0.109, -0.038) |
| Good. | -0.0334 | -0.0606 to -0.0059 | +0.0000 | 0.01731 | -0.041 (-0.077, -0.007) |

## Prespecified primary phrase contrast

| contrast | mean difference | bootstrap 95% CI | sign-flip p |
|---|---:|---:|---:|
| mean(Thank you., Thanks.) minus mean(Okay., Noted.) | +0.1275 | +0.1150 to +0.1403 | 0.00001 |

## Secondary diagnostic phrase contrasts

| contrast | mean difference | bootstrap 95% CI | sign-flip p |
|---|---:|---:|---:|
| gratitude_mean_minus_good | +0.1048 | +0.0923 to +0.1177 | 0.00001 |
| thanks_minus_thank_you | -0.0222 | -0.0331 to -0.0113 | 0.00007 |
| okay_minus_noted | +0.0059 | -0.0075 to +0.0191 | 0.39074 |

## Interpretation guardrail

The final-layer/final-token distance change is descriptive. Marker conditions add tokens and shift absolute positions, so L2 differences include length, position, and chat-template effects. Both the margin change and distance change also share the pressure condition as a reference, which can mechanically couple their task-level correlation. These results neither establish a causal mechanism nor exclude changes in other layers or representations.
