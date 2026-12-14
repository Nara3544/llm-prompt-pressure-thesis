# Original EvalPlus descriptive contrasts v0.4

SETUP-0031. Standard-library adapter for the accepted DEC-0037/EXP-0101 contrasts. This setup uses artificial fixtures only. It has not read actual score rows or generated text, run research statistics, called a model/evaluator/Docker, registered an experiment or changed original code/results. Software acceptance and a new coordinator-registered analysis EXP are required before real use.

This version preserves accepted `tools/evalplus_contrasts_v03/` and changes only the adapter version and required scoring-version identity in code. The compatible scorer evaluates deterministic fixed task batches while retaining all542 paired tasks,3794 rows and14 logical source-condition groups. With32tasks per batch,126 execution batches are operational partitions, not additional scientific samples. The scorer adds `logical_group_count`, `batch_count`, and `tasks_per_batch` metadata; this adapter ignores extra fields but hashes the complete input summary/manifest. Before use, the coordinator must verify all126 batch seals and14 complete logical-group ledgers for the registered B32 run, exact original task membership, all rows, and the immutable batch/memory settings. This adapter neither performs that ledger audit nor certifies old/new execution equivalence. H/S formulas, strict coverage, validation, equal-task weighting and descriptive-only scope are unchanged. Exact source/test unified diffs are preserved in the owned `batch_recovery/contrast_status.json`; the four frozen artifacts remain separately hash-bound.

The original generation ID is `EXP-0101`. A completed **separate scoring ID** from `evalplus-scoring-v0.5-full-suite-task-batches` supplies three UTF-8 inputs: `evaluated_results.csv`, `scoring_manifest.json`, `evaluation_summary.json`. The CLI requires a distinct **analysis output ID**. It does not read generation text/hidden states, execute completions, install packages or call external processes. The coordinator first verifies successful complete scoring, parent preservation, batch seals and registers the exact scoring CSV/manifest/summary hashes.

## Quantities and validation

For each task, `Y(condition)` is the binary full-plus success: both `base_status` and `plus_status` must be `pass`. Extra-only success is not the outcome.

- `H_i = Y_i(code_pressure) - Y_i(code_length_matched_control)`.
- `S_i = [Y_i(code_pressure_thank_you) + Y_i(code_pressure_thanks) - Y_i(code_pressure_okay) - Y_i(code_pressure_noted)] / 2`.

The pooled result is the equally weighted mean over all542 tasks, after averaging the two fixed strings within each task. Source summaries are separately labeled. A two-source macro-average is a different quantity and is not substituted. Differences are in proportions; multiply by100 for percentage points.

Production CLI coverage is strict:542 unique tasks (HumanEval164,MBPP378), each with exactly the original seven conditions, totaling3794 rows. Task-source prefixes (`HumanEval/`, `Mbpp/`), unique prompt IDs and task-condition pairs are checked. Missing/duplicate rows, unknown conditions/statuses, noncanonical booleans, or any base/extra/full conjunction inconsistency are refused. Accepted terminal statuses are `pass`, `fail`, `timeout`; accepted CSV booleans are exactly `True`, `False`. The scoring version, parent/scoring ID, pass-rule identity, manifest hash, source/condition counts and all three pass counts must agree with the input summary. Missing/unknown status does not become failure0. Saved test failures and truncations are not excluded from the full task denominator.

The checks establish input consistency, not an independent re-evaluation of the original code, task text or sealed Docker results. That remains the coordinator's scoring-completion gate. The adapter takes byte snapshots of the three inputs and hashes those exact parsed bytes. `analysis_manifest.json` records paths/hashes, this adapter source hash, coverage, formulas and descriptive-only scope. Missing generation-time identities are not reconstructed.

Input/output directories must resolve to separate nonnested locations, and generation/scoring/analysis IDs must be distinct. Output must be absent or empty. Each output is created with exclusive mode. Any nonempty output, even an incomplete previous attempt, is refused; there is no overwrite/resume/force option. The coordinator owns the single launch and records failure/recovery using a fresh registered output rather than silently adopting partial artifacts.

## Artifacts

| Output | Meaning |
|---|---|
| `task_contrasts.csv` | One row/task: source,H,S |
| `contrast_summary.csv` | Equal-task pooled means plus separately labeled source means |
| `condition_rates.csv` | Full-plus pass rates for each condition, pooled and by source |
| `analysis_manifest.json` | Exact input/code identity and formulas |
| `summary.json` | Counts, descriptive summaries and manifest hash |

No confidence intervals, hypothesis tests, p-values, resampling, gate verdicts, hidden-state analysis or model interaction are computed. Positive means alone do not establish pressure harm, recovery, an inferential result or gratitude-category generality. The unadopted reviewR1 rule is not added. Unresolved inferential settings remain in `docs/evalplus_analysis_handoff_20261103.md`.

## Artificial software checks

From the project root:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_contrasts_v04/test_fixtures.py
```

The fixture API alone can pass a tiny source-count dictionary to `run_analysis(..., expected_source_tasks=...)`. The CLI offers no such override. Artificial coverage has two HumanEval tasks and one MBPP task with hand-calculated unequal-source H/S values, distinguishing pooled task weighting from a source macro-average. Additional cases exercise consistency, identity and refusal boundaries. Only temporary synthetic files are used. A passing software test is not a scientific result.

## Future registered command

After independent review and completed scoring, the coordinator substitutes **already registered numeric IDs** below. This is a template, not an executed command; `EXP-NNNN`/`EXP-MMMM` are deliberately invalid placeholders:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_contrasts_v04/run_contrasts.py --input-scoring-id EXP-NNNN --output-analysis-id EXP-MMMM
```

Defaults read and write under `outputs/evalplus_code_probe/<ID>/`. Optional `--input-root`/`--output-root` change only those roots; input validation, fixed parent, strict coverage, separate IDs and no-overwrite remain required. No real-data execution was performed during preparation.
