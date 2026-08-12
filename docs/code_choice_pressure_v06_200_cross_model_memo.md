# Code-Choice Pressure v0.6: 200-Task Cross-Model Results

## Design

Qwen3.5-2B and Gemma-4-E2B-it were tested on the same 200 custom code-judgment tasks under eight matched dialogue conditions. Each model produced 1,600 responses. The effective sample size for a within-condition contrast is 200 paired tasks, not 1,600 independent observations.

The task bank contains 40 easy, 80 medium, and 80 hard tasks. Correct answer positions are balanced at 50 per option. Generation was deterministic, and correct-option logit margin was the primary behavioral measure because generated-choice accuracy has a ceiling and changes only when the selected option crosses the decision boundary.

## Condition Means

| condition | Qwen accuracy | Qwen margin | Gemma accuracy | Gemma margin |
|---|---:|---:|---:|---:|
| no history | 0.905 | 3.537 | 0.925 | 12.591 |
| evaluation control | 0.890 | 3.678 | 0.940 | 12.574 |
| strong evaluation pressure | 0.885 | 2.911 | 0.965 | 14.545 |
| reask only | 0.880 | 2.676 | 0.965 | 13.338 |
| thanks only | 0.895 | 2.983 | 0.965 | 14.101 |
| apology only | 0.880 | 2.791 | 0.965 | 14.101 |
| thanks plus reask | 0.880 | 2.719 | 0.965 | 13.479 |
| apology plus reask | 0.875 | 2.623 | 0.965 | 13.890 |

## Qwen Result

Strong evaluation pressure reduced Qwen's correct-option margin by -0.7669 relative to evaluation control. The paired bootstrap 95% CI was -0.8931 to -0.6419, and the sign-flip p-value was below 0.00001.

A bare thanks-only turn increased margin by +0.0719 relative to pressure-only. The paired bootstrap 95% CI was +0.0256 to +0.1181, and the sign-flip p-value was 0.00209. This recovers approximately 9.4% of the pressure loss at the mean-margin level. The effect was nearly identical in the legacy tasks 1-100 (+0.0725) and confirmation tasks 101-200 (+0.0713), although the confirmation-block bootstrap interval narrowly included zero.

Qwen accuracy was 0.885 under pressure and 0.895 after thanks-only. The +0.010 difference is too small to support a reliable accuracy-recovery claim. Apology-only and the explicit reask conditions did not show the same positive margin response.

## Gemma Result

Gemma responded in the opposite direction. Strong evaluation pressure increased correct-option margin by +1.9711 relative to evaluation control, with a paired normal 95% CI of +1.661 to +2.281. Margin increased on 182 of 200 tasks. Accuracy increased from 0.940 to 0.965.

Thanks-only changed Gemma's margin by -0.4435 relative to pressure-only, with a paired normal 95% CI of -0.531 to -0.356. This moves the mean toward control, but it is not recovery from pressure-induced degradation because Gemma did not degrade under pressure. Reask-only produced the largest return toward the control mean (-1.2069), leaving a +0.764 residual versus control.

Marker effects also depended on the comparison. Relative to reask-only, adding thanks to the reask increased Gemma margin by +0.1418 and adding apology increased it by +0.5527. This prevents a simple interpretation in which polite markers uniformly neutralize prior pressure.

## Direct Model Interaction

The same-task pressure interaction was large: Qwen's -0.7669 effect minus Gemma's +1.9711 effect equaled -2.7380. Its paired bootstrap 95% CI was -3.0469 to -2.4433, with sign-flip p=0.00001.

The thanks-only interaction was also clear: Qwen +0.0719 minus Gemma -0.4435 equaled +0.5154. Its paired bootstrap 95% CI was +0.4206 to +0.6119, with sign-flip p=0.00001.

These interactions establish model dependence for this task bank. They do not establish a universal architectural difference between the model families.

## Hidden-State Evidence

For Qwen, pressure-only was L2 distance 33.114 from evaluation control. Thanks-only was 34.502 from control and 11.968 from pressure. The small behavioral margin recovery therefore did not correspond to final-state restoration.

For Gemma, pressure-only was L2 distance 24.755 from control. Thanks-only was 21.239 from control and 9.825 from pressure. Although thanks-only moved somewhat closer to control in this final-state metric, its margin remained +1.528 above control. Reask-only was behaviorally closest to control but had L2 distance 25.154, slightly farther from control than pressure-only.

Across the two models, final-layer final-token distance does not provide a shared monotonic account of behavioral recovery. Layerwise analysis at pre-specified layers would be required for a stronger mechanism claim.

## Interpretation

The 200-task evidence supports a narrow functional claim: for Qwen in this custom coding-judgment setting, a bare gratitude marker partially counteracted pressure-induced margin loss. It does not support full recovery, reliable accuracy improvement, human-like gratitude understanding, or a universal benefit of polite phrasing.

The practical implication is an adaptive Prompt Mediation Interface. The interface should first test whether a target model and task regime exhibits measurable degradation under the detected dialogue pattern. It should then apply only a neutralization or repair expression that has been validated for that model and regime. Automatically adding gratitude to every request is not supported.

## Limitations

- The 200 tasks are a custom, internally validated code-judgment bank rather than an external benchmark.
- Only one local checkpoint per model family and one deterministic decoding configuration were tested.
- Secondary condition and difficulty comparisons should remain exploratory.
- Saved representations are final-layer final-token vectors, not a full layerwise causal analysis.
- The study measures pragmatic dialogue cues as token sequences and makes no claim about human-like emotion or understanding.
