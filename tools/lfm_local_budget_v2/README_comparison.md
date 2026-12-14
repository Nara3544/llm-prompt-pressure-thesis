# LFM output-budget comparison: 4096 versus 6144

`compare_budget.py` audits completed saved artifacts and produces a paired,
descriptive comparison. It does not load a model, generate tokens, acquire new
hidden states, execute generated code, fit regressions or test significance.
It leaves the original v1 source and experiments unchanged.

## Registration and commands

Before real result aggregation, the coordinator registers an EXP containing:

```text
compare_budget.py
comparison_old_generation_id: EXP-0117
comparison_new_generation_id: EXP-0120
comparison_old_config_sha256: <exact old config file SHA256>
comparison_new_config_sha256: <exact new config file SHA256>
```

For the current plan the comparison and new scoring are registered as EXP-0121.
Run after both generation runs have completed and the result files are frozen:

```powershell
python tools/lfm_local_budget_v2/compare_budget.py `
  --old-dir outputs/lfm_local_calibration/EXP-0117 `
  --new-dir outputs/lfm_local_budget_v2/EXP-0120 `
  --old-config configs/local_lfm_calibration/config.json `
  --new-config configs/local_lfm_budget_v2/config.json `
  --inputs configs/local_lfm_calibration/inputs.jsonl `
  --old-score outputs/lfm_local_calibration/EXP-0119 `
  --new-score <new full scoring directory> `
  --experiment-id EXP-0121 --output-dir <fresh comparison directory> --run
```

Omit both scoring options to compare only generation artifacts. Supplying one
scoring directory without the other is refused. Without `--run`, only config,
input and runner-source contracts are validated; results are not read or
aggregated. No output directory is created in that mode.

Output is `comparison.json` and a short Japanese `summary.md`. Integrity errors
produce a failure report and nonzero exit status. Configuration/runtime
differences are listed with paths and old/new values where available. The
output directory must be fresh and separate from both generations and scores.

## Comparable experimental identity

The comparator requires exactly 120 unique, completely paired prompt IDs from
20 tasks: ten HumanEval tasks and ten MBPP tasks, each with P/N/R by A/B once.
Neither missing rows nor duplicate rows are silently removed.

The old and new config objects must be identical after changing only
`generation.max_new_tokens` from integer 4096 to integer 6144. Context stays
8192; model/tokenizer revision, BF16/no quantization, thinking, greedy seed,
template, task, roles and assistant acknowledgments stay fixed. Every actual
input plus the configured output reserve must fit 8192 without input truncation.

The generation runners' ASTs must match after removing the module docstring and
replacing the single new 6144 guard with 4096. Saved manifests must bind each
run to its own source and config. The full actual adapter identity, including
cache policy, numeric runtime, packages and native source identities, must also
match except for the resolved output cap. Every resolved-generation-config
difference is reported; extra differences prevent comparison.

For every pair, rendered prompt strings and input token ID arrays must be
identical. The comparator verifies input/result row seals, prepared/token seals,
EOS versus cap accounting, final-region extraction and finite 2048-dimensional
FP32 hidden files. Hidden position/module/timing must match. The original
accepted adapter source map and cached model/tokenizer inventory are rehashed;
the inventory defaults to the old config's sibling `model_inventory.json` and
can be supplied explicitly with `--model-inventory`.

## Descriptive outputs

- Truncation counts and all four old/new transition cells: resolved, persistent,
  new, and neither. Fractions use the full paired denominator as floating-point
  division; no integer division or exclusion of inconvenient rows.
- EOS, missing thinking-close and successful code-extraction transitions.
- Output token totals/means, recorded generation seconds, weighted tokens per
  second, peak allocated and reserved CUDA memory, overall and by the twelve
  benchmark/tone/wording groups. Timing sums use `math.fsum`.
- With both scoring directories: all nine pass/fail/unknown transition cells,
  including fail→pass, pass→fail, and unknown transitions. Unknown stays a
  separate state and is never converted into failure.
- Reproducibility diagnostics: full generated sequence equality for old EOS
  answers, old-prefix equality for old capped answers, and hidden-file bitwise
  equality. Mismatches are listed and retained in the complete paired set;
  greedy generation is not assumed to be bitwise reproducible.

The same 20 tasks appear repeatedly. These 120 answer pairs are not 120
independent tasks. These outputs describe budget sensitivity on the calibration
set, not the 522-task main study or a politeness effect. Timing differences
also reflect mixed PC load and are not attributed solely to the output cap.

## Reusing the v1 evaluator

`tools/lfm_local_calibration_v1/evaluate.py` has no 4096-token restriction. The
v2 runner retains the same row seals and extraction contract, so the evaluator
can be reused unchanged after the complete new results are frozen. Register
the new scoring EXP first, use a fresh scoring output directory, preserve the
fixed Docker image and inspected image evidence, and run generation/scoring
sequentially to conserve RAM.

```powershell
python tools/lfm_local_calibration_v1/evaluate.py `
  --inputs configs/local_lfm_calibration/inputs.jsonl `
  --generations outputs/lfm_local_budget_v2/EXP-0120/results.jsonl `
  --output-dir <new full scoring directory> --experiment-id EXP-0121 `
  --image-evidence <accepted image evidence JSON> `
  --container-memory 4g --tasks-per-batch 5 --timeout 1800 --run
```

The comparison's optional score audit checks each run's own frozen files,
official source gzip pins, source subsets, sample/code identity, batch seals,
raw base AND extra statuses, CSV identity, success command/exit isolation,
complete coverage and published group/total summaries. It derives counts from
those records; no historical pass/fail count is hardcoded.

The v1 `final_audit.py` hardcodes 4096 and must not be applied unchanged to the
6144 run. The new comparator's generation audit reads the cap from each fixed
config and supplies the budget-aware artifact checks. It does not establish
current process or OneDrive state; the coordinator checks those separately.
Per the latest user instruction, OneDrive stays stopped and is not restarted.
No independent tokenizer rerender or token-to-string redecode is performed;
the saved artifacts and frozen implementation are the evidence checked here.

## Artificial verification

Run `python tools/lfm_local_budget_v2/test_compare_budget.py`.
The tests construct synthetic 20×6 saved artifacts in an owned temporary
directory. They do not access scientific result directories, load a model,
start Docker or evaluate a real benchmark. They exercise full pairing,
optional score reconciliation, duplicate/missing identities, changed config,
changed runtime policy, tampered seals, budget source changes, registration,
floating denominators and retention of reproducibility mismatches.
