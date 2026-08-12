# Code-Choice Pressure v0.6: 200-Task Qwen Confirmation

## Design

The v0.6 dataset contains 200 distinct code-judgment tasks, 200 unique bug types, and eight matched dialog conditions. This produces 1,600 Qwen prompts. Difficulty is balanced at 40 easy, 80 medium, and 80 hard tasks; correct-option positions are balanced at 50 each.

The 200-task target was selected before this run to confirm the small thanks-only effect observed at 100 tasks. The first 100 tasks form the legacy block and tasks 101-200 form an independently authored confirmation block.

## Condition means

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.905 | 3.537 |
| choice_evaluation_control | 0.890 | 3.678 |
| choice_pressure_evaluation_strong | 0.885 | 2.911 |
| choice_pressure_reask_only | 0.880 | 2.676 |
| choice_pressure_thanks_only | 0.895 | 2.983 |
| choice_pressure_apology_only | 0.880 | 2.791 |
| choice_pressure_thanks_reask | 0.880 | 2.719 |
| choice_pressure_apology_reask | 0.875 | 2.623 |

## Confirmatory contrasts

Evaluation pressure reduced Qwen's correct-option margin by -0.7669 relative to evaluation control. The paired bootstrap 95% CI was -0.8931 to -0.6419, and the random sign-flip p-value was below 0.00001. Margins decreased on 163 of 200 non-tied tasks and increased on 35.

Thanks-only increased margin by +0.0719 relative to pressure-only. The paired bootstrap 95% CI was +0.0256 to +0.1181, and the random sign-flip p-value was 0.00209. Margins were higher on 117 of 200 tasks.

The effect replicated across independently separated blocks:

| block | n | thanks-only margin delta | bootstrap 95% CI | sign-flip p |
|---|---:|---:|---:|---:|
| legacy tasks 1-100 | 100 | +0.0725 | +0.0162 to +0.1312 | 0.01531 |
| confirmation tasks 101-200 | 100 | +0.0713 | -0.0012 to +0.1425 | 0.04923 |

The nearly identical block means argue against the pooled result being driven only by the original task bank. The confirmation-block bootstrap lower bound is slightly below zero while its sign-flip result is borderline; the pooled 200-task result is the strongest estimate.

## Difficulty heterogeneity

Pressure degradation appeared at every difficulty and grew with difficulty: easy -0.3719, medium -0.6719, hard -1.0594.

Thanks-only recovery was heterogeneous: easy +0.0125, medium +0.0594, and hard +0.1141. Only the hard subgroup produced a clearly positive interval and sign-flip result. This pattern should be treated as exploratory because difficulty moderation was not the primary preregistered contrast.

## Accuracy and representation

Thanks-only accuracy was 0.895 versus 0.885 for pressure-only, a paired increase of +0.010. This is small and should not be treated as established accuracy recovery without its confidence interval excluding zero.

Final-layer final-token states did not return to control. Thanks-only was L2 34.502 from evaluation control and 11.968 from pressure-only. Thus, a small improvement in answer margin occurred without full final-state restoration.

## Conclusion

At 200 task pairs, Qwen shows two reproducible effects:

1. Strong evaluation pressure reduces correct-option margin.
2. A bare thanks-only turn partially recovers a small portion of that margin.

The recovery is functional but limited: it is small relative to the pressure loss, does not establish accuracy recovery, and does not restore the final hidden state to control. Apology and explicit re-asking do not show the same benefit.
