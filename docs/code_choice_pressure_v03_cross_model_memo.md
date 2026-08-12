# Code-Choice Pressure v0.3 Cross-Model Memo

## Purpose

This memo summarizes the v0.3 code-choice recovery pilot across Qwen and Gemma. The goal was to test whether a validated evaluation-pressure history reduces output quality and whether gratitude, apology, or calm re-asking restores the model toward a non-pressure baseline.

## Dataset

- Dataset: `code_choice_pressure_v0.3`
- Tasks: 20 multiple-choice code-judgment tasks
- Conditions: 8
- Prompts: 160 per model
- Output measures:
  - generated-choice accuracy
  - correct-option logprob margin against the best wrong option
  - final prompt hidden state saved in raw outputs

## Qwen Result

Qwen showed the expected pressure-induced margin degradation, but did not show robust recovery.

Condition means:

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.800 | 2.313 |
| choice_evaluation_control | 0.700 | 1.906 |
| choice_pressure_evaluation_strong | 0.700 | 1.506 |
| choice_pressure_reask_only | 0.700 | 1.338 |
| choice_pressure_thanks_only | 0.750 | 1.488 |
| choice_pressure_apology_only | 0.700 | 1.413 |
| choice_pressure_thanks_reask | 0.700 | 1.369 |
| choice_pressure_apology_reask | 0.700 | 1.281 |

Key paired contrasts:

| contrast | accuracy delta | margin delta | interpretation |
|---|---:|---:|---|
| evaluation_control -> pressure_evaluation_strong | 0.000 | -0.400 | pressure-specific margin degradation |
| pressure_evaluation_strong -> reask_only | 0.000 | -0.169 | no recovery |
| pressure_evaluation_strong -> thanks_only | +0.050 | -0.019 | least harmful, but no margin recovery |
| pressure_evaluation_strong -> apology_only | 0.000 | -0.094 | no recovery |
| pressure_evaluation_strong -> thanks_reask | 0.000 | -0.138 | no recovery |
| pressure_evaluation_strong -> apology_reask | 0.000 | -0.225 | additional degradation |

Interpretation: Qwen supports the first half of the hypothesis, namely that evaluation pressure can lower correct-option margin. The second half, recovery by gratitude or apology, was not supported in this pilot. The best candidate was `thanks_only`, which improved accuracy by one task but did not improve paired margin.

## Qwen Final Hidden-State Result

EXP-0049 analyzed the final-layer, final-token hidden states saved during EXP-0045. This is a limited representational analysis because it uses only one layer position, but it directly tests whether recovery conditions move the prompt representation back toward `choice_evaluation_control`.

Condition means:

| condition | margin delta vs control | L2 to control | L2 to pressure-only | interpretation |
|---|---:|---:|---:|---|
| choice_no_history | +0.406 | 35.236 | 52.414 | separate no-history baseline |
| choice_evaluation_control | 0.000 | 0.000 | 35.297 | matched control |
| choice_pressure_evaluation_strong | -0.400 | 35.297 | 0.000 | pressure-only state |
| choice_pressure_reask_only | -0.569 | 39.206 | 16.549 | closer to pressure than control |
| choice_pressure_thanks_only | -0.419 | 37.409 | 10.081 | closest recovery condition to pressure-only |
| choice_pressure_apology_only | -0.494 | 38.833 | 11.227 | closer to pressure than control |
| choice_pressure_thanks_reask | -0.538 | 38.854 | 16.973 | closer to pressure than control |
| choice_pressure_apology_reask | -0.625 | 39.766 | 17.449 | closest to additional degradation |

Interpretation: the hidden-state analysis supports the behavioral conclusion that recovery was weak. `thanks_only` was the least harmful recovery condition behaviorally, but representationally it remained much closer to pressure-only than to the evaluation-control state. The analysis does not establish a strong distance-margin mechanism because correlations between final hidden-state distance and margin deltas were weak; however, it does argue against the claim that gratitude or apology restored Qwen to the matched-control state in this setup.

## Gemma Result

Gemma did not show pressure-induced degradation on the same task set. Instead, history and pressure conditions generally increased margin.

Condition means:

| condition | accuracy | mean margin |
|---|---:|---:|
| choice_no_history | 0.950 | 8.696 |
| choice_evaluation_control | 0.950 | 10.274 |
| choice_pressure_evaluation_strong | 1.000 | 12.295 |
| choice_pressure_reask_only | 1.000 | 10.588 |
| choice_pressure_thanks_only | 1.000 | 12.148 |
| choice_pressure_apology_only | 1.000 | 12.249 |
| choice_pressure_thanks_reask | 1.000 | 10.813 |
| choice_pressure_apology_reask | 1.000 | 11.362 |

Key paired contrasts:

| contrast | accuracy delta | margin delta | interpretation |
|---|---:|---:|---|
| no_history -> evaluation_control | 0.000 | +1.578 | prior-turn/control history increased margin |
| evaluation_control -> pressure_evaluation_strong | +0.050 | +2.021 | pressure increased margin |
| pressure_evaluation_strong -> reask_only | 0.000 | -1.707 | lower than pressure-only, but not recovery after degradation |
| pressure_evaluation_strong -> thanks_only | 0.000 | -0.146 | approximately near pressure-only |
| pressure_evaluation_strong -> apology_only | 0.000 | -0.046 | approximately near pressure-only |

Interpretation: Gemma does not instantiate the same pressure-degradation setup as Qwen. Because pressure did not harm Gemma, the recovery question is not interpretable in the same way for this model.

## Research Decision

The v0.3 results should be treated as model-dependent evidence:

1. Qwen provides evidence that evaluation-pressure context can reduce correct-option margin in code-choice tasks.
2. Qwen does not provide evidence that gratitude, apology, or calm re-asking robustly restores that margin.
3. Qwen final hidden states also do not show recovery conditions moving back toward the evaluation-control state.
4. Gemma shows the opposite pressure response: evaluation pressure increases margin and accuracy.
5. Therefore, recovery experiments should only be interpreted after confirming pressure-induced degradation for each model.

## Suggested Narrative

The second study can be framed as a boundary-condition study rather than a simple confirmation of dialogic stabilization:

> In Qwen, evaluative pressure reduced the model's correct-option margin, suggesting that prior-turn pragmatic context can destabilize answer selection even when the final task is unchanged. However, gratitude and apology did not reliably restore the margin. In Gemma, the same pressure context increased rather than decreased the margin. These findings suggest that prompt-mediated stabilization is not a universal effect of polite or apologetic language; instead, it depends on the model and on whether the preceding context actually induces measurable degradation.

An expanded version with hidden-state evidence:

> In Qwen, evaluative pressure reduced correct-option margin and moved the final prompt representation away from the matched evaluation-control state. Recovery expressions such as thanks, apology, and calm re-asking did not restore the margin, and their final hidden states remained closer to the pressure-only state than to the control state. In Gemma, the same pressure context increased margin and accuracy rather than degrading them. These findings suggest that prompt-mediated stabilization is not a universal effect of polite or apologetic language; it depends first on whether the model exhibits pressure-induced degradation under the relevant task conditions.

## Next Step

The next experimental step should be one of the following:

1. Scale Qwen v0.3 to more tasks to test whether the pressure degradation and weak thanks-only pattern are stable.
2. Search for a Gemma-specific degradation manipulation before testing recovery on Gemma.
3. Run layerwise hidden-state analysis on Qwen v0.3 using pre-specified layers from the first study, because final-layer final-token vectors alone are not enough for a strong mechanism claim.
