# LLM Prompt Pressure and Dialogic Stabilization Study

This repository contains research materials for a graduation thesis project on how contextual cues in prompts affect open-weight LLM output quality and pre-answer hidden states.

## Current Study

The first study analyzes whether incorrect contextual cues reduce generated-choice accuracy and correct logit margin, and whether those changes are associated with hidden-state distance between correct-cue and incorrect-cue conditions.

The second planned study extends this direction to multi-turn dialogic stabilization: whether thanks, apology, correction, polite re-request, or neutral reset expressions can mitigate or recover output-quality degradation caused by incorrect cues or high-pressure phrasing.

## Repository Layout

- `docs/`: research plans, logs, thesis drafts, summaries, and setup notes.
- `scripts/`: dataset generation, model probing, validation, analysis, and visualization scripts.
- `data/`: small CSV datasets used to generate prompts.
- `outputs/`: selected analysis summaries, CSV tables, and figures.

Raw hidden-state tensors and large activation bundles are intentionally excluded from Git. They should remain in local experiment output folders or a separate artifact store.

## Research Log Rule

`docs/research_log.md` is the source of truth for research decisions, environment changes, and experiment history.

Before running any model inference, activation extraction, dataset evaluation, statistical analysis, or steering experiment:

1. Allocate the next `EXP-` ID.
2. Append a planned entry to `docs/research_log.md`.
3. Run the experiment only after the planned entry exists.
4. Update the same entry after completion, failure, or interruption.

Environment setup and research-design decisions are recorded as `SETUP-` or `DEC-` entries.

## GitHub Setup Status

GitHub connector access is available for account `Nara3544`.

As of 2026-06-30, local `git` and `gh` commands were not available in the current PowerShell environment. Install Git for Windows and optionally GitHub Desktop or GitHub CLI before the first commit/push workflow.

