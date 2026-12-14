# EvalPlus scorer v0.4: explicit outer memory

SETUP-0029. Version: `evalplus-scoring-v0.4-full-suite-configured-memory`.

EXP-0109 demonstrated that the fresh disk cache works, then its first MBPP group was killed by a confirmed container OOM under2g. No sealed group or aggregate was produced. Preserve that failure, earlier results and v0.3 unchanged. This revision requires an explicitly registered outer container memory envelope; it makes no scoring/effect claim and does not change the image's per-untrusted-process limit.

## Bounded change

`--container-memory` is required, accepts only `8g` or `12g`, and has no implicit default. The same string is passed through `main → run_docker → docker_command` to Docker `--memory` and through `build_identity` to immutable `resources.memory`. The identity builder independently refuses other strings. There is no automatic retry, memory escalation or runtime adaptation. A different memory setting requires a fresh registered output experiment; an existing manifest refuses the change before any group work.

The coordinator selected8g for the first configuration after a source-only probe, recorded at `outputs/coordination/next_steps_20261103/memory_recovery/memory_probe_evidence.json` (SHA256 `b21d396cb9c5e5ca068b2ea4a4239cc880dbb2e94423504c43fbc97a938676ee`). The probe reports actual pinned-image `eval/__init__.py` SHA256 `76857b678cddca08dcaf54d7927b9a77826715cf657654ca5baf6c2b267f4c34`, the default4GiB untrusted-process memory guard, no `EVALPLUS_MAX_MEMORY_BYTES` override, VM total16617459712bytes/available15452016640bytes at that observation, and no engine/global limit change. This worker read that evidence only. The probe executes no actual reference/completion/model code and does not establish successful MBPP scoring.

This scorer does not set or pass `EVALPLUS_MAX_MEMORY_BYTES`, edit image code, or alter the untrusted-process guard. Increasing the outer envelope gives the evaluator/controller/reference data and their child process room within an explicitly bounded container.12g is available only for a separately registered later configuration if needed; it is not an automatic fallback from8g.

## Preserved contract

Fresh private anonymous disk cache `--mount type=volume,target=/root/.cache,volume-nocopy`, retained `--rm` cleanup, `/tmp:rw,nosuid,size=512m`, read-only rootfs, networknone, CPU2,pids256,parallel1 and `--test-details` are unchanged. The image digest/evidence input, first-fence/verbatim extraction, AST-only syntax check, full base-AND-plus boolean and extra-status-only diagnostic, aggregation, parent/result coverage checks and sealed caches remain unchanged. MBPP runs first, HumanEval second; conditions and within-group task IDs keep fixed lexical order. All14groups must run fresh; no old statuses are imported and no outcome-dependent stopping rule is added.

Original80 baseline SHA256 remains `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3`. v0.3 source snapshots and exact unified diffs against v0.3/original80 are included. Missing historical generation identities are not reconstructed. Input EXP-0101 and a different fresh registered output EXP are required. Old nonempty outputs, changed identities, unsealed-result adoption, `--force` and aggregate overwrites remain refused. Host UTF-8 startup, serial launch ownership, inherited unbounded host wait and coordinator management of its own process/container remain required.

## Artificial checks and review

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v04/test_fixtures.py
```

Fifteen CPU artificial methods cover both8g/12g Docker argv and exact manifest memory, run_docker forwarding, missing/invalid CLI refusal, changed-memory identity refusal through the real main path, the exact bounded AST changes, and all inherited extraction/14group/metric/coverage/output/cache protections. Subprocess execution is blocked except inert artificial mocks; the synthetic main uses56tiny artificial rows and never opens actual parent/source datasets. No worker model/native construction, inference, actual dataset/reference/completion execution, Docker call, statistics, installation, log write or EXP allocation occurs.

The reviewer should verify all artifact hashes, v0.3 snapshot hashes, exact source diff, unchanged scientific/cache/order/isolation code, required memory forwarding and identity protection, and copied artificial fixtures. Fixture success is software evidence only. Root owns canonical registration, capacity/source probe interpretation, actual launch, monitoring and failure/completion capture.

After independent acceptance and fresh EXP registration, the first selected8g command is:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v04/run_scorer.py --input-experiment-id EXP-0101 --output-experiment-id EXP-NNNN --container-memory 8g --image-evidence outputs/coordination/next_steps_20261103/coordinator/image_evidence.json --docker 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
```

`EXP-NNNN` is a placeholder, not an allocated ID or execution authorization. Changing to12g later requires a separate preregistered fresh output, never resuming8g output with changed identity. Matching contrast metadata must identify the new scorer version; descriptive H/S formulas and all endpoints remain unchanged.
