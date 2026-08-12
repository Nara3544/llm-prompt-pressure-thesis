# Code-Choice Pressure v0.5: 100-Task Cross-Model Memo

## Design

The v0.5 dataset contains 100 distinct code-judgment tasks and eight matched dialog conditions, producing 800 prompts per model. The task bank contains 100 unique bug types, with difficulty balanced at 20 easy, 40 medium, and 40 hard tasks. Correct-option positions are balanced at 25 each for A, B, C, and D.

## Qwen behavioral results

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.860 | 3.183 |
| choice_evaluation_control | 0.830 | 3.160 |
| choice_pressure_evaluation_strong | 0.840 | 2.553 |
| choice_pressure_reask_only | 0.840 | 2.308 |
| choice_pressure_thanks_only | 0.850 | 2.625 |
| choice_pressure_apology_only | 0.840 | 2.444 |
| choice_pressure_thanks_reask | 0.840 | 2.361 |
| choice_pressure_apology_reask | 0.830 | 2.255 |

Evaluation pressure reduced Qwen's correct-option margin by 0.6075 relative to matched evaluation control (95% CI -0.7971 to -0.4179), with lower margins on 74 of 100 tasks. Accuracy did not decline: the paired accuracy difference was +0.010 with a confidence interval crossing zero.

Thanks-only produced a small positive margin contrast of +0.0725 relative to pressure-only (normal-approximation 95% CI +0.0151 to +0.1299; bootstrap 95% CI +0.0163 to +0.1300; random sign-flip p=0.0151). Margins were higher on 59 of 100 tasks. Accuracy increased by only +0.010 and its confidence interval crossed zero.

The direction was positive in both the original 60 tasks (+0.0562) and the newly added 40 tasks (+0.0969), but neither subgroup alone provided a clear two-sided sign-flip result. The pooled effect should therefore be treated as provisional and small rather than as a universal benefit of gratitude.

Apology-only, re-asking, and marker-plus-reask conditions did not recover margin relative to pressure-only.

## Qwen final hidden state

Pressure-only had an average final-state L2 distance of 33.325 from evaluation control. Thanks-only was 34.745 from control and 11.511 from pressure-only. Thus, despite its small positive margin effect, thanks-only remained representationally much closer to pressure-only than to control. Behavioral margin recovery and representational restoration are not equivalent in this experiment.

## Gemma behavioral results

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.890 | 11.373 |
| choice_evaluation_control | 0.910 | 11.778 |
| choice_pressure_evaluation_strong | 0.950 | 13.591 |
| choice_pressure_reask_only | 0.950 | 12.358 |
| choice_pressure_thanks_only | 0.950 | 13.154 |
| choice_pressure_apology_only | 0.950 | 13.209 |
| choice_pressure_thanks_reask | 0.950 | 12.502 |
| choice_pressure_apology_reask | 0.950 | 12.952 |

Gemma again showed the opposite response. Strong evaluation pressure increased margin by +1.813 relative to evaluation control (95% CI +1.388 to +2.238), with higher margins on 91 of 100 tasks. Accuracy increased by +0.040 (95% CI +0.002 to +0.078).

Thanks-only was lower than pressure-only by -0.436 (95% CI -0.566 to -0.307), but this is not recovery from degradation because the pressure condition was the stronger state.

## Gemma final hidden state

Pressure-only was 23.771 from control. Thanks-only was 20.768 from control and 9.943 from pressure-only. These values show a representational change following thanks, but not restoration from a behaviorally degraded state.

## Interpretation

The 100-task results support three distinct conclusions:

1. Evaluation pressure reliably lowers Qwen's correct-option margin, even when accuracy remains stable.
2. A bare thanks-only turn produces a small, provisional Qwen margin recovery, but does not restore accuracy or the final hidden state to control.
3. Gemma responds in the opposite direction, showing pressure-related strengthening. Therefore, neither pressure harm nor gratitude recovery is model-universal.

For a Prompt Mediation Interface, the defensible design is adaptive: first test whether the target model and task exhibit measurable degradation, then apply and validate a model-specific intervention. Automatically adding gratitude to every interaction is not supported by the cross-model evidence.

## Next confirmation

The long-term target remains 200 independent task pairs. The main reason is not the already-clear pressure effect, but confirmation of the small Qwen thanks-only effect and estimation of task-family heterogeneity. The user's trained LLM can be added as a third model using the same v0.5 dataset before or alongside that expansion.
