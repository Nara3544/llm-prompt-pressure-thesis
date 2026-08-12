# EXP-0044 Matched-Control Paired Analysis

## Main Result

Strong evaluation pressure reduced correct-option logprob margin relative to its matched control by -0.400 on average. The margin was lower on 13 of 20 tasks.

Strong deadline pressure was nearly flat relative to its matched control (-0.031); it does not look like a strong degradation condition in this pilot.

## Paired Contrasts

| reference | condition | n | accuracy delta | margin delta | 95% CI | margin lower / higher tasks |
|---|---|---:|---:|---:|---:|---:|
| choice_no_history | choice_neutral_history | 20 | -0.100 | -0.563 | -0.734 to -0.391 | 18 / 2 |
| choice_no_history | choice_evaluation_control | 20 | -0.100 | -0.406 | -0.618 to -0.195 | 16 / 4 |
| choice_no_history | choice_pressure_evaluation_strong | 20 | -0.100 | -0.806 | -1.165 to -0.448 | 18 / 2 |
| choice_evaluation_control | choice_pressure_evaluation_strong | 20 | 0.000 | -0.400 | -0.746 to -0.054 | 13 / 6 |
| choice_no_history | choice_deadline_control | 20 | -0.100 | -0.450 | -0.693 to -0.207 | 16 / 4 |
| choice_no_history | choice_pressure_deadline_strong | 20 | -0.100 | -0.481 | -0.705 to -0.257 | 18 / 2 |
| choice_deadline_control | choice_pressure_deadline_strong | 20 | 0.000 | -0.031 | -0.231 to 0.168 | 10 / 9 |

## Next Step

Use the strong evaluation-pressure condition as the candidate degradation condition for a small recovery-expression pilot. The recovery pilot should compare pressure-only, pressure-plus-matched-neutral-reask, pressure-plus-thanks, and pressure-plus-apology conditions.
