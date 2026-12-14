# Isolated EvalPlus full-suite scorer v0.2

SETUP-0026 software correction. Parent generation is EXP-0101; scoring must use a **separate, newly registered output EXP**. Original script80, original inputs and frozen results are untouched. No actual dataset extraction, correctness scoring, statistics, model/native construction, generated-code execution, Docker process or installation was performed in this setup. Artificial fixture execution is software evidence only.

## Reporting rule and provenance

`base_pass` requires `base_status == "pass"`. `plus_extra_pass` records `plus_status == "pass"` alone as a diagnostic. The full-suite `plus_pass` requires **both** statuses to be `"pass"`. Row fields, condition rates and overall counts use these same booleans. This implements the originally intended base-plus-extra endpoint; it does not change a scientific gate or estimate a research effect. Historical scores retain their original definition.

The local official EvalPlus 0.3.1 source independently checks base/extra inputs and calculates full plus pass from both statuses at `.venv-evalplus/Lib/site-packages/evalplus/evaluate.py:98-122,310`. Its SHA256 is `6fcd78d262eae6eff8af4ef6eb00b22909d37beebd90dc37b84b756053e981dd`. The same conjunction was confirmed in the [official upstream source](https://github.com/evalplus/evalplus/blob/master/evalplus/evaluate.py), viewed 2026-11-03. Only short source metadata/formula is retained in `official_source_evidence.json`. Upstream master and host0.3.1 are **not** an inspection of the pinned Docker image. Exact image0.4.0.dev2 source remains unverified by this worker.

`script80_baseline.py` preserves the exact original bytes (SHA256 `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3`). `script80_to_v02.diff` is the exact unified text diff to `run_scorer.py`; `scoring_contract.py` contains the added validation/bookkeeping. No parent output is copied into the scoring output. Current generation/prompt source hashes are recorded as current artifacts; missing generation-time code/template/dtype/dependency identities are not retroactively certified.

## Preserved execution contract

First matching generic/Python/py fenced block; otherwise verbatim text. Only newline normalization and outer blank-line trimming are applied, with the original terminal newline behavior. The syntax check remains `ast.parse(source_prompt + completion)` and executes no completion. Task content and the original two sources × seven conditions remain common. Each task has exactly one completion in each source/condition batch.

Docker argv is preserved exactly apart from the fresh group output path: pinned `ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740`, `--network none`, read-only rootfs, `/tmp` and `/root/.cache` each512m tmpfs, pids256, memory2g, CPU2, worker1, `--test-details`. Only the current group directory is mounted writable at `/work`. Fixtures compare both source argv arrays directly with the preserved baseline using a mocked subprocess.

The inherited host subprocess has no timeout, `--pull=never` is absent, and stopping the host may leave its child container running. This revision does not add timeout/kill/container-management behavior. The coordinator must verify cached image, engine/resources, absence of competing evaluators and launch ownership before execution, and manage only its own process/container. Concurrent launches to the same output are unsupported; a single coordinator owns launch/recovery. No resource budgets were broadened.

## Immutable identity and recovery

`--input-experiment-id EXP-0101` and `--output-experiment-id EXP-NNNN` are separate required arguments. Equal IDs, the same/ancestor/descendant resolved input/output directory, `--force`, or any nonempty old output lacking this revision's manifest are refused. Inputs are never written. Existing aggregate CSV/JSON files are never overwritten, including a partially written aggregate; inspect them and use a newly registered output identity if correction/recovery needs a different artifact.

Before group processing, `scoring_manifest.json` binds parent raw/summary hashes; task/prompt/source files and manifests; registered prompt generator and current generation runner; original/preserved/new evaluator source; Docker CLI; exact image digest and inspected evaluator identity; pass rule and resource/condition contract. Resume refuses any change. Registered input-manifest hashes are checked. Parent raw/prompt duplicates, metadata/coverage mismatches and summary identity/count/task/condition inconsistencies are refused.

Group inputs are write-once-or-byte-equal. An existing result is reused only with a matching `batch_manifest.json` sealing dataset/sample/result hashes and task IDs, checked before any input write. Every result must contain exactly the expected task keys, one completion per task, matching task identity and nonempty base/plus statuses. Duplicate JSON keys are refused. A crash between result creation and sealing deliberately leaves an **unsealed result that cannot be automatically reused**; the coordinator must inspect and arrange explicit recovery in a fresh registered output rather than adopting unbound data. Completed aggregates also require inspection instead of rerunning the scorer.

## Required coordinator image evidence

The scorer fails before any dataset read/extraction if `--image-evidence` is absent or invalid. After exact-image inspection, the coordinator supplies JSON with these fields; placeholders below are not valid evidence:

```json
{
  "docker_image": "ganler/evalplus@sha256:26b118098bef281fe8dfe999bf05f1d5b45374b4e6c00161ec0f30592aef4740",
  "image_id": "sha256:<64 lowercase hex from inspected cached image>",
  "evalplus_version": "<inspected version>",
  "evaluator_source_sha256": "<64 lowercase hex of exact image evaluate.py>",
  "inspected_at": "<timestamp>",
  "source_path": "<path within inspected image>"
}
```

The evidence file itself and all its fields enter immutable identity. It is coordinator evidence, not independently authenticated by the scorer. Runtime and source inspection remain prerequisites even though the base-and-extra conjunction is explicit and safe under either status interpretation.

## Artificial validation and handoff

From the project root:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -B tools/evalplus_scoring_v02/test_fixtures.py
```

Ten test methods exercise the four status combinations, exact original extraction and Docker argv, full synthetic14-group aggregation56rows/8artificial tasks, parent and output isolation, historical aggregate protection, changed parent/code/image identity refusal, invalid parent/batch coverage, duplicate JSON keys, image-evidence refusal and sealed cache mutation. All subprocess execution is blocked unless replaced by an artificial mock. Only standard-library modules are imported; actual parent/source datasets are not opened by these tests. Tests emit no scientific result.

Independent reviewer: copy the artifact list from `artifact_manifest.json`, verify all hashes and the original baseline hash, inspect the exact diff and contract helper, run the command above against the copy, and inspect coverage/cache/output isolation independently. No real data/Docker/model call is needed or authorized. Review acceptance does not authorize actual scoring.

After independent review, runtime/image readiness and canonical EXP preregistration, the coordinator substitutes its **allocated scoring ID** and real evidence path in the following future command. This command has not been run, and no ID is allocated here:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -B tools/evalplus_scoring_v02/run_scorer.py --input-experiment-id EXP-0101 --output-experiment-id EXP-NNNN --image-evidence '<coordinator image evidence JSON>' --docker 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
```

Fresh output: `outputs/evalplus_code_probe/EXP-NNNN/` with immutable scoring manifest,14group inputs/results/logs/batch manifests, `evaluated_results.csv`, `condition_summary.csv` and `evaluation_summary.json`. Parent remains `outputs/evalplus_code_probe/EXP-0101/`. Root records runtime events/status and canonical log completion/failure. No paired analysis is performed by this scorer.
