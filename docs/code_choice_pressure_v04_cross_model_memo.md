# Code-Choice Pressure v0.4 Cross-Model Memo

## Design

The v0.4 dataset expanded the validated code-choice pressure recovery design from 20 to 60 tasks. Each model received 480 prompts: 60 tasks under eight matched conditions. Difficulty was balanced at 30 medium and 30 hard tasks, and the correct option position was balanced at 15 each for A, B, C, and D.

## Qwen

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.833 | 2.850 |
| choice_evaluation_control | 0.800 | 2.665 |
| choice_pressure_evaluation_strong | 0.800 | 2.185 |
| choice_pressure_reask_only | 0.800 | 1.965 |
| choice_pressure_thanks_only | 0.817 | 2.242 |
| choice_pressure_apology_only | 0.800 | 2.073 |
| choice_pressure_thanks_reask | 0.800 | 2.010 |
| choice_pressure_apology_reask | 0.783 | 1.919 |

The matched evaluation-control to strong-pressure contrast reduced margin by 0.479, with a 95% CI of -0.688 to -0.270 and lower margin on 41 of 60 tasks. This reproduces and strengthens the pressure-degradation pattern observed in the 20-task pilot.

The best recovery candidate was thanks-only: margin delta +0.056 relative to pressure-only, 95% CI -0.014 to 0.126, with higher margin on 36 of 60 tasks. Accuracy increased by 0.017. Because the confidence interval crosses zero and the margin effect is small, this is not robust evidence of recovery. Apology-only, thanks-plus-reask, and apology-plus-reask remained below pressure-only in margin.

## Qwen hidden state

The final-layer final-token hidden-state analysis found:

| condition | margin delta vs control | L2 to control | L2 to pressure-only |
|---|---:|---:|---:|
| choice_evaluation_control | 0.000 | 0.000 | 33.535 |
| choice_pressure_evaluation_strong | -0.479 | 33.535 | 0.000 |
| choice_pressure_reask_only | -0.700 | 39.581 | 19.050 |
| choice_pressure_thanks_only | -0.423 | 35.186 | 11.205 |
| choice_pressure_apology_only | -0.592 | 37.060 | 12.044 |
| choice_pressure_thanks_reask | -0.654 | 39.213 | 19.839 |
| choice_pressure_apology_reask | -0.746 | 40.026 | 20.380 |

Thanks-only was behaviorally the least harmful recovery condition, but its representation remained closer to pressure-only than to evaluation control. Thus, the expanded hidden-state results do not support a claim of representational restoration.

## Gemma

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.883 | 10.294 |
| choice_evaluation_control | 0.900 | 10.898 |
| choice_pressure_evaluation_strong | 0.933 | 12.534 |
| choice_pressure_reask_only | 0.933 | 11.244 |
| choice_pressure_thanks_only | 0.933 | 12.157 |
| choice_pressure_apology_only | 0.933 | 12.236 |
| choice_pressure_thanks_reask | 0.933 | 11.413 |
| choice_pressure_apology_reask | 0.933 | 11.924 |

Gemma showed the opposite behavioral pattern. Evaluation control to strong pressure increased margin by 1.637, with higher margin on 54 of 60 tasks. Accuracy also increased by 0.033. Since pressure did not degrade Gemma in this task, the subsequent reductions from pressure-only to recovery conditions should not be interpreted as recovery from a damaged state.

## Gemma hidden state

Gemma's final-layer final-token vectors showed pressure-only at L2 23.311 from control. Thanks-only was 20.929 from control and 10.128 from pressure-only; apology-only was 21.156 from control and 10.713 from pressure-only. These results show that dialogic expressions alter the representation, but they do not establish restoration from pressure-induced degradation.

## Cross-model interpretation

The expanded v0.4 results support a model-dependent boundary-condition interpretation:

1. Qwen shows reproducible evaluation-pressure margin degradation in the code-choice task.
2. Qwen does not show robust behavioral or final-hidden-state recovery from gratitude, apology, or calm re-asking.
3. Gemma shows increased rather than decreased margin under the same pressure manipulation.
4. Therefore, a stabilization interface should first detect whether the target model and task exhibit pressure-induced degradation. Adding polite or apologetic language should not be assumed to help universally.

The strongest practical implication is an adaptive Prompt Mediation Interface: detect the model-specific response to a context, apply mediation only when degradation is observed, and compare the benefit against added input tokens and latency.

## Limitations

The hidden-state analysis uses only the final-layer final-token vector. It supports a no-restoration interpretation but is not sufficient for a strong causal mechanism claim. A future layerwise analysis should pre-specify layers from the first study and distinguish confirmatory from exploratory analyses.
