# Project instructions

## Research log

`docs/research_log.md` is the single source of truth for research decisions, environment changes, and experiment history.

Codex should treat research automation as the default operating mode: the human makes research judgments, while Codex handles logging, command execution, output organization, and failure capture.

When possible, use `python scripts/research.py` for experiment bookkeeping:

- `python scripts/research.py next-id --kind EXP` to inspect the next experiment ID.
- `python scripts/research.py run ... -- <command>` to append the planned entry, run the command, and append the completion or failure update.
- `python scripts/research.py audit` to find planned entries that still need completion updates.

If the helper cannot express a needed entry cleanly, update `docs/research_log.md` manually while preserving the same rules below.

Before running any model inference, activation extraction, dataset evaluation, statistical analysis, or steering experiment:

1. Allocate the next experiment ID in the form `EXP-0001`.
2. Append a planned entry to `docs/research_log.md` with the date, purpose, hypothesis, model, dataset version, conditions, parameters, command or script, and intended outputs.
3. Only then run the experiment.

After every run, including failed or interrupted runs:

1. Update the same entry with completion time, status, output paths, runtime, resource usage, errors, summary results, and the next decision.
2. Record deviations from the plan explicitly; never silently rewrite the original purpose or hypothesis.
3. Preserve prior decisions. Add a dated correction or superseding decision instead of deleting history.

Environment setup and research-design decisions that affect interpretation must also be appended to the same log using `SETUP-` or `DEC-` IDs.
