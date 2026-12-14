# EvalPlus scorer v0.5: fixed task batches

SETUP-0031. Version: `evalplus-scoring-v0.5-full-suite-task-batches`.

The earlier whole-source8g attempt was stopped by the coordinator's host-RAM guard. Preserve v0.4 and all earlier attempts/results. This revision bounds the reference working set by task batching and discards one unused in-memory vector field. It does not change tasks, conditions, extraction, test content, pass definitions or the scientific sample count; runtime equivalence or actual scoring success is not established by artificial checks.

## Required fixed configuration

`--tasks-per-batch` is required, integer1..64 with no default. `--container-memory` remains required, now with choices4g/8g/12g and no default. Both values enter immutable identity; changing either on resume is refused. The first coordinator-selected configuration is32tasks/4g, usable only after independent acceptance, fresh EXP registration and the coordinator's host-free>=6GiB readiness gate. The external guard of two consecutive host-free<2GiB observations remains coordinator-owned. There is no automatic size/memory fallback or outcome-dependent task selection.

For each source, canonical task IDs are sorted lexicographically once and split into contiguous chunks. The same partition is used in every one of its seven conditions, verified explicitly. MBPP runs first, then HumanEval; conditions keep lexical order, batches use increasing one-based IDs, and tasks keep the original lexical order within each batch.32tasks gives12MBPP+6HumanEval batches per condition,126containers total. These are **execution batches, not126scientific groups or extra samples**. Final outputs still have542tasks,3,794prompt rows and14source-condition rates on the original complete parent. Batching/grouping is an explicitly changed execution environment, not assumed equivalent to the interrupted whole-source runs.

## Durable artifacts and recovery

Each logical group lives at `docker_runs/{source}/{condition}/`. A batch lives beneath it as `batch_0001`, `batch_0002`, etc. Each batch retains the unchanged `dataset.jsonl.gz`, `samples.jsonl`, `samples_eval_results.json`, stdout/stderr and immutable `batch_manifest.json` sealing the three file hashes and exact task IDs. Result coverage/duplicate checks and unsealed-result refusal are unchanged.

After all expected batches of a logical group are sealed, `group_manifest.json` records source/condition, batch size, exact sorted task coverage, each batch ID/task list and each batch-seal hash. `partition_task_ids` defines canonical chunks. `verify_group_ledger`, `group_ledger_payload` and `seal_group_ledger` check directory/partition coverage, all underlying sealed batches and ledger identity. Unexpected batch directories, missing seals/results, duplicate/unexpected tasks and altered ledger/seal contents are refused. All14completed ledgers are checked again before aggregate writes.

An interrupted group may have verified sealed batches and no completed group ledger; a same-identity resume checks existing seals and only executes remaining batches, then seals the group. `require_existing=True` is the completion-audit mode and refuses a missing group ledger. A crash result without its batch seal is never automatically adopted. Existing aggregate files remain protected from overwrite. No previous EXP directory/status is imported or copied. `batch_count` reports the fixed total partition count, including reused same-identity batches, not the number of new subprocess calls during a resume.

The immutable scoring manifest adds `task_batching` size/partition/directory/logical-group policy and retains exact parent raw/summary, code, task/prompt/source/evaluator/image hashes, required memory, resources and order. Summary JSON adds only `logical_group_count`, `batch_count`, `tasks_per_batch`, `partition_policy`; original CSV columns, full-AND outcomes,14condition rates and overall row/task denominators remain unchanged.

## Narrow host-memory change

`read_jsonl` decodes one raw JSONL line, removes only unused `final_hidden_state` from that in-memory dictionary, then retains the rest. Every other field remains identical. Raw parent file bytes are never changed, and the manifest hashes the original complete parent file. The correctness pipeline has never used that vector; prepared rows no longer retain it. This is not a hidden-state measurement or a change to output extraction/correctness. A dedicated artificial2048value-vector test checks the projection and unchanged raw bytes.

## Preserved isolation and measurements

The exact image, fresh anonymous disk cache/nocopy/`--rm`, `/tmp:rw,nosuid,size=512m`, read-only rootfs, networknone,CPU2,pids256,parallel1 and `--test-details` are unchanged. The existing image's default4GiB untrusted-process guard remains untouched; `EVALPLUS_MAX_MEMORY_BYTES` is never set or passed. The coordinator's earlier source-only evidence remains `memory_recovery/memory_probe_evidence.json`. Each batch container gets its own empty cache; only its batch directory is mounted at `/work`.

First-fence/verbatim extraction, AST-only syntax check, `base_pass`, extra-status-only `plus_extra_pass`, full base-AND-plus `plus_pass`, original task/condition pairing and all aggregate formulas are unchanged. Original80 baseline SHA256 remains `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3`. v0.4 source snapshots and exact diffs against v0.4/original80 are included. Parent-input/output isolation, source/hash checks, no `--force`, immutable resume and aggregate no-overwrite remain enforced. Host UTF-8 startup and serial coordinator process/container ownership remain required; host wait/cleanup behavior is inherited.

## Artificial validation and review

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v05/test_fixtures.py
```

Twenty CPU artificial methods include a **full fake main run**, not partition-only arithmetic:542artificial tasks/3,794rows atB32 produce126mock container calls, identical partition assignments across all7conditions,14group ledgers and unchanged row/task counts. Other tests cover small multi-batch aggregation, interrupted-batch resume without resealing changes, invalid/missing batch CLI, all memory choices, changed B/memory identity refusal, missing/duplicate/tampered batch/group artifacts, raw-vector projection and parent byte preservation, inherited coverage/no-overwrite and exact AST equality of extraction, resource command builder, pass definitions, pairing and aggregate sections. All subprocesses are blocked except inert mocks. Fixtures use no actual parent/source data, generated-code execution, model/native calls, Docker or statistics.

Independent review should verify artifact/snapshot hashes, bounded v0.4 diff, partition/ledger integration, missing/tampered/recovery behavior and copied full-main fixtures. Root owns canonical registration, actual capacity/runtime checks, all real task execution, failure/completion capture and the upstream ledger audit before any matching descriptive tool. Fixture success is software evidence only; batch count must never enter the scientific denominator.

After independent acceptance, host-capacity readiness and fresh EXP registration, the first selected command is:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v05/run_scorer.py --input-experiment-id EXP-0101 --output-experiment-id EXP-NNNN --tasks-per-batch 32 --container-memory 4g --image-evidence outputs/coordination/next_steps_20261103/coordinator/image_evidence.json --docker 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
```

`EXP-NNNN` is a placeholder, not an allocated ID or permission to execute. A later B/memory configuration requires a separately registered fresh output; no adaptive escalation or import of old rows occurs.
