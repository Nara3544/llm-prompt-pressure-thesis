# SETUP-0024 fixed v3 handoff independent review

Reviewed 2026-11-02 JST. **Scope-limited acceptance for a newly registered technical handoff; no concrete P1/P2 blocker remains in the changed contract.** Both v2 findings are corrected. This accepts the specified offline software bytes and preparation for a fresh EXP. Actual installed/native/model compatibility and scientific settings adoption are outside this acceptance.

## Exact target

| Artifact | SHA256 |
|---|---|
| v3 source-only archive | `eabed41f2210d2b45b29534888f9113c5479e2ccfe93c958077663ed840f86e7` |
| v3 handoff inventory | `8cdc962770d4d43c39fcb79ced1461fa75195eda533b03368ac68c25cce24c2e` |
| handoff.py | `f0aa3afc2157a3fe6376290849b7902f3fb3060534a5139fe090f549fb9e7c7d` |
| controller.py | `23ffa33b08349129839b301d048b8930c09cf99cec246aae5f02e023ba89335d` |
| environment_contract.py | `96c704b3d139467c5a1855bd904703ca2160cb56de871bf3f2c19b0d89dbab4a` |
| unchanged accepted 18-file/eight-source manifest | `76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884` |
| unchanged eight-source semantic digest | `25eac436e9738c66c67a395cccccdba706b2524140965dd506819fbca6c1dd2f` |
| owner handoff status | `a0bda885c6ad2b394d2d01deb2d4b4848fd269c7ea3e6925d00cee5db7c8b2e4` |

Read AGENTS.md, the active plan, relevant EXP-0104/SETUP-0022/0023/0024 log history, v3 documentation/status, exact tool changes and fixtures. Wrote only `outputs/harness_review/SETUP-0024/independent_20261102/` and this document. The v2 review and its status remain unchanged.

## Corrections verified

`handoff.py:159-167` enumerates all execution-root files/directories and refuses symlinks and unlisted entries. `gate():223-235` explicitly allows only archive members, the registered config/dataset, the selected in-root permit if present, and `docs/research_log.md`, before importing harness modules. Extra modules, bytecode, extensions, archives, empty package directories and unregistered JSON are refused. The independent negative test confirms `ROOT/torch.py` is refused **before** `modules()` is called. Positive controls accept a nested registered config and a separately frozen artificial CSV dataset; the focused suite also accepts the selected registered JSON permit.

`controller.py:73-90` bounds each resource query by `min(5 seconds, remaining wall)` and recomputes remaining wall before sleeping. Timeout, missing executable and nonzero sampling results are persisted as resource events. The generation deadline is unchanged by these observations. `stop_child():47-60` bounds SIGTERM and SIGKILL waits to separate 10/5-second cleanup graces and preserves the primary failure when cleanup times out or raises an OS error. Mocked tests verify deadline exhaustion, fractional remaining time, capped sleep, failure traceback/status, cleanup events, successful monitoring and same-action retry refusal. No real subprocess/GPU was used for these checks.

## Evidence and honest test history

Thirty-nine fixed inputs were copied before testing; one additional hash-pinned historical inventory was copied for the old-permit fixture. All inventory hashes and all 18 snapshot files match. All 157 protected originals, v2 artifacts, research runtime bytes, config template and environment tool remain unchanged. Independent deterministic rebuilding produces the exact target archive. Comparing both archives shows identical member names and exactly three changed members: `_handoff/bundle_manifest.json`, `_handoff/tools/handoff.py` and `_handoff/tools/controller.py`. Saved environment/model/scientific evidence is unchanged.

| Independent check | Outcome |
|---|---|
| archive verify | passed; exit 0 |
| first copied 32-contract invocation | 31 passed, one reviewer setup error; exit 1; 67.422 s |
| corrected focused eight contracts, including the previously errored old-v2-permit test | all eight passed; exit 0; 12.625 s |
| independent four additional contracts | all four passed; exit 0; 6.453 s |
| deterministic rebuild and provenance audit | passed |
| actual forbidden ML/native imports or attempts | zero |

The first error was an omitted copy of excluded `provenance/baseline/handoff_inventory.json`, not a tool failure. Its exact baseline hash `886625868917ac6b5202f0b5a177b404b3b711503d950468bb8cd0bb4ca285df` was checked before the focused recheck. The first focused invocation stopped while extracting its old fixture at a 261-character Windows path. The recheck used the Windows extended-length representation of the same owned path without editing any frozen source. Both initial failures, their return codes and transcripts remain present. A read-only documentation lookup initially used the wrong directory and was corrected. No independent single-invocation 32-pass result is claimed. No new I/O failure remained after those review setup corrections.

Exact absolute argv, executable, cwd, times and return codes are in `command_results.json` and `recheck_command_results.json`. Commands from the project root were:

```text
python -B outputs/harness_review/SETUP-0024/independent_20261102/review_driver.py
python -B outputs/harness_review/SETUP-0024/independent_20261102/run_checks.py
python -B outputs/harness_review/SETUP-0024/independent_20261102/prepare_recheck.py
python -B outputs/harness_review/SETUP-0024/independent_20261102/run_rechecks.py
python -B outputs/harness_review/SETUP-0024/independent_20261102/stdlib_entry.py outputs/harness_review/SETUP-0024/independent_20261102/provenance_audit.py
```

The runners execute byte-identical copied tools under an independent no-ML/native tripwire. The unchanged 89-test research-runtime regression was not repeated: its exact 18 input files match the prior independent v2 same-invocation 24+89 result, SHA256 `4a20d0933ec5928f57417470a6266b75df88a36cfb7bce49999cd2a608194749`. Owner v3 32/8 reports and their hashes were checked separately; earlier owner fixture failures remain preserved. Software checks and synthetic registration schemas are not research results or actual execution permits.

## Before native execution

The coordinator must register a fresh EXP with adopted technical config/dataset/budgets, canonical planned-block hash, this exact accepted tool/archive/inventory identity and distinct initial/resume permits. Tool files stay outside the execution root; only the selected registered inputs belong inside it. Prior v2 permits do not authorize v3. The reviewer issued no EXP or execution permit and changed no scientific/model settings.

Fresh Python/exact-55-package, installed six-source equality, 12 model-file, native-BF16/GPU, durable storage, ownership and live-marker checks remain mandatory. Actual native config/model/cache, prefill/continuation, token/raw/result persistence, final-region parser and completed resume must be tested within that new EXP. Do not relax fixed-tag versus installed-wheel source hashes if they disagree. The coordinator separately recorded no active Colab sessions; this reviewer performed no browser, runtime or GPU action.

Cleanup graces are separate from generation wall time. OS process creation, uninterruptible OS/I/O failure, and Drive/FUSE durability are not proven by these mocks. Recovery collection requires a quiescent writer and subsequent immutable journal-chain inspection. Existing started-marker/no-retry and uncaptured-attempt refusal remain in force.

**EXP-0104 remains failed with one uncaptured attempt. Never resume, regenerate or replace it.** This acceptance establishes no pressure/recovery effect, scientific setting adoption or actual installed/native compatibility.

Machine-readable outcome and detailed transcripts: `outputs/harness_review/SETUP-0024/independent_20261102/review_status.json` and its linked evidence.
