# Local LFM calibration: executable-code scoring adapter

This is the new P/N/R × A/B adapter. It does not modify or impersonate the
historical EXP-0101 seven-condition scorer. Generated code is parsed for syntax
on the host and executed only inside the previously established Docker evaluator.

## Frozen evaluation contract

- HumanEval+ v0.1.10, 164-source-task gzip SHA256
  `272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101`.
- MBPP+ v0.2.0, 378-source-task gzip SHA256
  `af43697e8791c4c149bdfd6b489d8b5412507551ac20e28a439f650b8225db63`.
- Image `ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740`.
- Reuses v0.5 `scoring_contract.py` result validation, base **AND** extra pass
  rule, immutable writes, cached-batch validation and result seals. The upstream
  scorer and contract hashes are recorded in each scoring manifest.
- Container settings retain no network, read-only root filesystem, tmpfs `/tmp`
  512MB, fresh anonymous on-disk reference cache with `volume-nocopy`, 256 PIDs,
  two CPUs, one evaluator process and an explicitly chosen memory bound.
- Per-call timeout defaults to 1,800 seconds and is part of the immutable run
  identity. A timed-out or interrupted call stops only the exact container ID
  captured in that call's CID file. No unrelated container or application is stopped.

## Inputs and invocation

Input JSONL: `prompt_id`, `task_id`, `source` (`humaneval`/`mbpp`), `condition`
(`P`/`N`/`R`), `wording` (`A`/`B`), with the remaining input metadata preserved
in the separate generation artifacts. All selected tasks require identical
condition/wording coverage. The adapter accepts at most 20 unique tasks and
120 answers. A complete neutral-only 20-answer input subset is also supported.

Generation JSONL has the same identities and extracted `code`,
`extraction_status` (`extracted`, `empty`, `unavailable`, `invalid_format`).
Its `input_row_sha256` and `result_sha256` are verified with the exact generation
runner's compact canonical JSON format. An incomplete final JSONL line is refused.
`code` is already selected from the final-answer region by the generation
runner. This scorer does not re-extract reasoning, repair code, remove repeated
functions, or convert full functions into HumanEval continuations.

```powershell
python tools/lfm_local_calibration_v1/evaluate.py `
  --inputs <registered-inputs.jsonl> `
  --generations <frozen-generation-results.jsonl> `
  --output-dir <new-scoring-only-directory> `
  --experiment-id <registered-EXP-ID> `
  --image-evidence <inspected-image-evidence.json> `
  --container-memory 4g --tasks-per-batch 5 --timeout 1800 --run
```

Without `--run`, inputs and identity are validated, but no Docker call or output
directory is created. Actual evaluation requires the EXP heading to exist in
the canonical research log. The coordinator records full hypotheses, inputs,
settings and planned outputs before using `--run`.

Freeze the complete generation JSONL first. Appending answers after scoring
changes its hash and is rejected on resume. A different selected subset or
parent result file requires a fresh scoring directory and registered run.
Model/GPU generation and Docker scoring should run sequentially on the 32GB PC.

## Failures, resume and outputs

Empty answers, extraction failures and invalid syntax are failures with separate
categories; they are not executed. Other completions are passed unchanged to
EvalPlus, which prepends the benchmark's source prompt. Only passing both the
base and additional tests is success. Truncation alone does not force failure:
an extracted truncated answer can still pass both suites.

Infrastructure failures, missing result files and unexpected evaluator status
strings remain undetermined (`failure=null`). The run stops, captures errors,
and writes a recoverable snapshot; it does not count them as model failures.
An output lock prevents concurrent scoring. A stale lock is not automatically
removed; the coordinator must first verify that its process has stopped.

Resume uses the exact same command. The top-level manifest binds source data,
input/result/code hashes, subset, image evidence, resource limits and output
path. Each completed Docker batch has a seal binding its inputs and raw result.
Unsealed existing result files are refused pending explicit coordinator recovery.

Outputs include `scoring_manifest.json`, `evaluated_results.csv`,
`evaluation_summary.json`, and `docker_runs/<source>/<condition>/<wording>/`
containing immutable inputs, raw test results, batch seals and attempt logs.
The summary gives counts by source/condition/wording and failure category for
technical calibration. It performs no regression, hidden-state distance
analysis, tone-effect test or significance calculation.

## Software verification

Run `python tools/lfm_local_calibration_v1/test_evaluate.py` for artificial-only
tests. External processes are blocked except an explicitly mocked image lookup;
the tests never load a model, evaluate the real benchmark or start Docker.
Fixtures exercise pass-rule direction, final-extraction categories, syntax,
truncation, identity/coverage checks, pinned-data changes, cached resume,
unsealed results and recoverable infrastructure failures.
