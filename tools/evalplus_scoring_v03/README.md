# EvalPlus scorer v0.3: private disk reference cache

SETUP-0028. Version: `evalplus-scoring-v0.3-full-suite-disk-cache`.

The v0.2 run in EXP-0108 finished and sealed seven HumanEval groups but failed while writing the MBPP trusted-reference pickle into the512MiB `/root/.cache` tmpfs, before evaluating MBPP completions. That failure and all old source/results remain unchanged. This separate revision changes cache storage and operational source order; it makes no correctness/effect claim. The coordinator will register a fresh output experiment and rerun all14groups. Old sealed statuses are not imported.

## Exact runtime change

In `run_scorer.py`, one difference from accepted v0.2 is this argument pair:

```text
OLD: --tmpfs /root/.cache:rw,nosuid,size=512m
NEW: --mount type=volume,target=/root/.cache,volume-nocopy
```

No source/name/host directory is supplied for the cache volume. Each container receives a fresh anonymous Docker-managed disk volume. `volume-nocopy` prevents image contents from seeding it; retained `--rm` removes the anonymous volume when that container is removed. These semantics follow the [official Docker volume documentation](https://docs.docker.com/engine/storage/volumes/) (named/anonymous volumes and mount options, viewed2026-11-03). `cache_storage_evidence.json` stores short paraphrased metadata, not a repository/page copy. This worker has not performed Docker lifecycle or capacity probes. The coordinator's SETUP-0028 evidence at `outputs/coordination/next_steps_20261103/cache_recovery/cache_probe_evidence.json` records exact-image cache path `/root/.cache/evalplus`, an initially empty anonymous volume,4400byte artificial write/read/delete success and automatic removal of both probe container and volume. This tiny operational probe does not execute actual MBPP reference/completion code or establish actual scoring capacity/success.

The new cache uses available Docker data disk capacity without an explicit per-volume quota; it is no longer a512MiB tmpfs or a mount carrying the old tmpfs `nosuid` option. `/tmp` remains `rw,nosuid,size=512m`. Rootfs remains read-only; networknone,CPU2,memory2g,pids256,parallel1 and `--test-details` remain unchanged. Only the current group directory is bind-mounted at `/work`. The pinned image digest and evidence input are unchanged. No cache is named, automatically shared, or carried across source/condition containers.

The other scorer difference is one loop sort key: all seven MBPP groups run first, then all seven HumanEval groups; conditions within each source remain in fixed lexical order, as do task IDs within a group. This exposes another MBPP capacity failure before spending time on HumanEval again. It changes neither group membership nor the requirement to finish all14fresh groups, and introduces no outcome-dependent stopping rule. Row/summary output ordering and endpoints are unchanged. This planned source order is recorded in immutable `execution_order` metadata.

`scoring_contract.py` changes only VERSION and `build_identity` resource/execution-order metadata: it removes the inaccurate `tmpfs_each` field and explicitly records `/tmp`, anonymous disk-cache target/mount/freshness/nocopy/cleanup/no explicit quota, unchanged budgets and the fixed source/condition/task order. Exact v0.2 source snapshots and unified diffs are included. Tests compare the complete scorer AST after substituting exactly the declared argument pair and source-order key, and compare all helper AST except VERSION/resource/execution-order metadata.

## Preserved outcome and input/output contract

The first-fence/verbatim extraction and AST-only syntax check, full `base_status AND plus_status` pass boolean, extra-status-only diagnostic, group/overall aggregation, original two sources × seven conditions, strict parent/prompt/summary/result coverage checks, immutable identity and sealed group caches are unchanged. `script80_baseline.py` retains original SHA256 `ed9894decc54bd32d9fbe5c3a72647d1659530ca73c0eb27fee454f44f126fe3`. Missing historical generation identities are not reconstructed.

Input remains EXP-0101. The separate scoring output ID must be freshly registered. Input/output overlap, `--force`, nonempty old outputs without a matching manifest, changed identities, unsealed result adoption and aggregate overwrite remain refused. No old result or partial experiment directory is copied/reused. Host subprocess timeout/cleanup behavior is inherited; the coordinator owns serial launch/recovery and process/container observation. Keep host UTF-8 enabled at process start (`-X utf8`) after the separate EXP-0107 transport failure.

## Artificial checks and handoff

From the project root:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v03/test_fixtures.py
```

Twelve CPU artificial test methods cover the inherited v0.2 contract, all four status combinations and synthetic14-group aggregation in the exact MBPP-first/lexical-condition order, exact Docker argv with only the cache substitution, unchanged AST except both declared edits, explicit resource/order identity, immutable manifest/cache refusal, duplicate/invalid coverage and input/output protection. Every subprocess is blocked except an artificial baseline mock. No real dataset/model/generated code/Docker call occurs. The independent reviewer must verify artifact hashes, exact v0.2/original80 diffs, preserved AST/metrics/cache safeguards and copied fixtures. Fixture success is not runtime capacity/outcome evidence.

After independent acceptance, successful coordinator probes and canonical preregistration of the new output EXP, the future command is:

```powershell
& 'C:\Users\kense\AppData\Local\Programs\Python\Python312\python.exe' -X utf8 -B tools/evalplus_scoring_v03/run_scorer.py --input-experiment-id EXP-0101 --output-experiment-id EXP-NNNN --image-evidence outputs/coordination/next_steps_20261103/coordinator/image_evidence.json --docker 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
```

`EXP-NNNN` is a placeholder, not an allocated ID or execution authorization. All14groups run into the fresh output; the scorer has no old-status import option. Parent/data/old tools/old outputs/canonical log are outside this worker's owned scope. Coordinator status and runtime/probe evidence belong under `outputs/coordination/next_steps_20261103/cache_recovery/`; this worker owns only `scorer_status.json` there.
