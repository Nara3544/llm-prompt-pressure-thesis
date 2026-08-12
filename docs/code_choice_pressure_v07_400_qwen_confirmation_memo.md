# Code-Choice Pressure v0.7: 400-Task Qwen Confirmation

## Design

Qwen3.5-2B was tested on 400 distinct custom code-judgment tasks under eight matched dialogue conditions, producing 3,200 deterministic responses. The effective sample size for each paired condition contrast is 400 tasks.

Tasks 1-200 form the established block used in the prior confirmation. Tasks 201-400 form a newly authored expansion block. The complete bank contains 80 easy, 160 medium, and 160 hard tasks. Correct answer positions are balanced at 100 per option. All 400 task IDs, bug-type labels, and normalized question texts are unique.

## Condition Means

| condition | accuracy | mean margin |
|---|---:|---:|
| no history | 0.9250 | 3.8941 |
| evaluation control | 0.9150 | 4.0994 |
| strong evaluation pressure | 0.9150 | 3.2781 |
| reask only | 0.9050 | 3.0622 |
| thanks only | 0.9175 | 3.3606 |
| apology only | 0.9075 | 3.1703 |
| thanks plus reask | 0.9075 | 3.0947 |
| apology plus reask | 0.9000 | 3.0081 |

## Primary Effects

Strong evaluation pressure reduced correct-option margin by -0.8213 relative to evaluation control. The paired bootstrap 95% CI was -0.9100 to -0.7316, and the random sign-flip p-value was 0.00001. Margin decreased on 326 of 400 tasks and increased on 72.

A bare thanks-only turn increased margin by +0.0825 relative to pressure-only. The paired bootstrap 95% CI was +0.0513 to +0.1138, and the sign-flip p-value was 0.00001. Margin increased on 230 tasks and decreased on 161.

At the mean-margin level, thanks-only recovered approximately 10.0% of the pressure-induced loss. It did not restore the margin to evaluation control: the residual difference was -0.7388.

Accuracy was 0.9150 under both evaluation control and pressure, then 0.9175 after thanks-only. The +0.0025 post-pressure change is too small to support an accuracy-recovery claim.

## Independent Block Replication

| contrast | established tasks 1-200 | expansion tasks 201-400 |
|---|---:|---:|
| pressure effect | -0.7669 | -0.8756 |
| bootstrap 95% CI | -0.8925 to -0.6413 | -0.9994 to -0.7494 |
| sign-flip p | 0.00001 | 0.00001 |
| thanks-only effect | +0.0719 | +0.0931 |
| bootstrap 95% CI | +0.0269 to +0.1181 | +0.0506 to +0.1363 |
| sign-flip p | 0.00218 | 0.00004 |

The new expansion block independently preserves both directions. The thanks-only estimate is slightly larger in the new block, but the two block intervals overlap substantially. This is stronger evidence than increasing the pooled count alone because the effect is not confined to the original task set.

The two 100-task halves of the expansion were also positive: +0.0688 for tasks 201-300 and +0.1175 for tasks 301-400.

## Difficulty Pattern

Pressure degradation appeared at every difficulty:

| difficulty | n | pressure effect | bootstrap 95% CI |
|---|---:|---:|---:|
| easy | 80 | -0.3313 | -0.5328 to -0.1250 |
| medium | 160 | -0.7578 | -0.8852 to -0.6297 |
| hard | 160 | -1.1297 | -1.2594 to -0.9977 |

Thanks-only recovery increased with difficulty:

| difficulty | n | thanks-only effect | bootstrap 95% CI |
|---|---:|---:|---:|
| easy | 80 | +0.0359 | -0.0219 to +0.0938 |
| medium | 160 | +0.0703 | +0.0203 to +0.1203 |
| hard | 160 | +0.1180 | +0.0664 to +0.1703 |

Difficulty moderation remains exploratory because it was not the primary contrast, but the pattern is consistent with greater room for both harm and partial recovery on harder tasks.

## Marker and Reask Separation

The thanks-only condition was the only post-pressure condition with a positive margin shift relative to pressure-only:

| condition versus pressure | margin delta |
|---|---:|
| reask only | -0.2159 |
| thanks only | +0.0825 |
| apology only | -0.1078 |
| thanks plus reask | -0.1834 |
| apology plus reask | -0.2700 |

Relative to reask-only, adding thanks improved margin by +0.0325. This supports separating the pragmatic marker from the generic instruction to try again. It does not show that longer or more polite prompts are uniformly beneficial.

## Hidden-State Evidence

Pressure-only had mean final-state L2 distance 32.948 from evaluation control. Thanks-only was 34.408 from control and 12.435 from pressure-only. Thus, the small behavioral margin recovery again occurred without final-layer final-token restoration to baseline.

The current representation measure is one vector from the final layer and final token. It cannot establish where or how the behavioral effect is produced. A stronger mechanism analysis would require pre-specified layerwise states or a causal intervention.

## Conclusion

At 400 paired tasks, Qwen shows a reproducible two-part result:

1. Strong evaluation pressure reliably reduces correct-option margin.
2. A bare gratitude marker partially recovers about one tenth of that margin loss.

The gratitude marker is therefore not behaving as arbitrary extra tokens in this specific model and task regime. Its effect is functional but small, does not reliably change selected-answer accuracy, and does not return the final hidden state to control.

The result supports an adaptive Prompt Mediation Interface that first detects a degradation-prone model/task regime and then applies an empirically validated intervention. It does not support inserting gratitude universally, especially because Gemma showed the opposite pressure response in the matched 200-task cross-model experiment.

## Limitations

- The 400 tasks are internally authored and structurally validated rather than drawn from an external benchmark.
- Only one Qwen checkpoint and one deterministic decoding configuration were used in the 400-task expansion.
- The primary evidence concerns correct-option logit margin; generated-choice accuracy was near ceiling.
- Secondary subgroup comparisons are exploratory.
- Pragmatic markers are treated as token-sequence cues, without claims about emotion or human-like understanding.
