# SETUP-0023 fixed handoff independent review

Reviewed 2026-11-02 JST. **Changes requested: two P2 software blockers.** The fixed archive, accepted runtime bytes and provenance match their declared identities; the current controller/gate should be repaired and re-frozen before a fresh EXP is authorized. This review performs no model/native import or construction, inference, dataset evaluation, statistics, installation or Colab/browser action.

## Reviewed identities and scope

| Artifact | SHA256 |
|---|---|
| source-only archive | `574bcf4cbd1849d7e3b38e1870055fa42d93cbe99836b1b501bd7d220a96c9e1` |
| handoff inventory | `886625868917ac6b5202f0b5a177b404b3b711503d950468bb8cd0bb4ca285df` |
| accepted 18-file/eight-source manifest | `76e803d9c583eaf73e7992da7f00bf54acf665771acc68a62f7c398bd922a884` |
| eight-source map semantic digest | `25eac436e9738c66c67a395cccccdba706b2524140965dd506819fbca6c1dd2f` |
| source_map.json byte hash | `6bf2f1af9e75c38340e8a457149138457eeef2e32cf9215c176d4064b8a49064` |
| controller.py | `7da40d046b383c82308a14b5d1de2dd85423f200495e07704d75a90db6b2789a` |
| handoff.py | `adaa6bc883bd725881d868e1ce9f00695e812737ee77f4bab2a950551f3347a6` |
| saved environment identity | `a150c5cdc36d317c322056a26c440b158192766f6bf5ae73d75ee8cf195e5e28` |
| saved 12-file model inventory | `cf6381b75a52f63ec847ddf6986f3b761b2faf3431f0e4522eaf7bfb3d123bc8` |

Read AGENTS.md, the active plan, EXP-0104 and SETUP-0022/0023 log entries, handoff documentation/status, fixed tools and relevant fixed runner/core/adapter code. A separate read-only subreview inspected controller/environment behavior without an expected verdict. Only `outputs/harness_review/SETUP-0023/independent_20261102/` and this report were written. Thirty-four fixed inputs were copied before verification; old transient verification trees were not copied. All 18 copied snapshot files equal the accepted proposal; all 88 protected original files and all copied fixed source inputs still match after review. Fourteen owner artifact references, documentation hash and referenced report hashes match.

## Blocking findings

1. **[P2] Refuse unreviewed modules at the execution root.** `configs/colab/lfm3_accepted_handoff_v2/handoff.py:177-180` checks extra files only in selected source/test/fixture namespaces. An inert additional `ROOT/torch.py` passes the complete static gate. `PathFinder.find_spec('torch', [ROOT])` resolves that file, while the fixed entrypoint explicitly prepends ROOT (`snapshot/scripts/run_research_harness.py:6`) and the adapter dynamically imports Transformers/Torch (`snapshot/research_harness/adapters.py:64,72`). Installed distribution metadata and six-source evidence do not prevent this shadow import. The artificial module was never imported or executed. Reject extra importable executables/packages outside the explicit archive and registered-input allowlist, or enforce an equally strong import boundary. Add negative tests for top-level modules/packages before accepting a new gate identity.

2. **[P2] Bound resource queries during inference.** `configs/colab/lfm3_accepted_handoff_v2/controller.py:56` invokes `nvidia-smi` with no subprocess timeout. The registered wall check at line 54 runs before this blocking call; a hung query prevents the next check and the child termination path at lines 61-68. The independent mocked check confirms the sampler receives `timeout=None`, using no real process or GPU. Bound sampling by remaining registered wall time and ensure query timeout/failure terminates or otherwise bounds the inference child and persists failure evidence. Preserve started markers and the existing refusal to retry.

## Verification and supported behavior

Commands were executed from the project root. Exact absolute argv, timestamps and return codes are in `command_results.json`; all paths below begin with `outputs/harness_review/SETUP-0023/independent_20261102/`.

```text
python -B review_driver.py
python -B run_checks.py
  -> python -B stdlib_entry.py fixed_inputs/handoff.py verify
  -> python -B stdlib_entry.py fixed_inputs/verify_offline.py
python -B stdlib_entry.py challenge_checks.py
python -B stdlib_entry.py provenance_audit.py
```

The displayed commands abbreviate the owned path; the capture file preserves the exact executable and absolute paths. The independent wrapper installs a no-ML/native import tripwire before loading tools. The isolated regression verifier installs its original tripwire as well.

| Check | Result |
|---|---|
| input copy/inventory/proposal/protected originals | match; no changed protected files |
| copied archive verifier | exit 0; 18 accepted files, eight runtime sources |
| copied complete offline invocation | exit 0; all 24 handoff/controller tests and 89 isolated regressions passed in the same invocation |
| complete invocation elapsed / isolated regression | 72.329 s / 6.285 s |
| independent additional contract checks | two tests, two failures, zero errors; both findings above reproduced |
| actual forbidden modules loaded / denied attempts | zero / zero |
| model/tokenizer/native construction, inference, GPU/browser actions, installs | zero |

The challenge capture script returns after recording its unittest result; its process exit 0 does **not** indicate those two contracts passed. `challenge_results.json` and `challenge_suite.txt` explicitly preserve both failures. One initial read-only PowerShell command used unsupported brace syntax and failed before reading files; the corrected command completed. No new I/O failure occurred in this review.

The supplied 24 tests cover missing/old/EXP-0104 permits; immutable config/data/source/tool/environment/model/registration hashes; disabled templates; opt-in and setting drift; archive duplicates/traversal/symlink/tampering; attempt/token/raw/result chains; uncaptured-attempt refusal; immutable resume; orphan output; failure traceback/start-marker/no-retry behavior; deterministic rebuilding and recovery member readback. Static inspection confirms `RunStore.__init__` used by read-only inspection performs no I/O; completed rows are checked against raw records by `_read_records`. The fixed 89 tests cover accepted harness behavior and compatibility proposal guards using fake objects.

The prior owner evidence is represented honestly as a successful 24-test portion of one full invocation plus an explicit successful 89-test recheck. Its full-invocation report remains `success=false`; this review does not relabel it. The earlier fsync error and OneDrive `WinError 5` histories remain present. The independent single-invocation success is additional software evidence and does not establish Drive/FUSE reliability.

## Conditions before a fresh EXP

Repair both blockers in a new owned handoff namespace, preserve all accepted 18/eight runtime bytes and old artifacts, freeze new tool/archive/inventory identities, and independently rerun relevant positive and new negative checks. Canonical EXP allocation, scientific adoption, planned log hashes and distinct initial/resume permits remain coordinator-owned. The unregistered templates retain disabled authorization; no scientific/model settings were silently changed by this review.

Only after software acceptance and a fresh canonical EXP may the operator perform fresh exact-55-package/Python, installed six-source equality, 12 model-file, native-BF16/GPU, durable storage and ownership checks. Actual LFM config/model/cache behavior, prefill/continuation, token/raw/result persistence, final-region parsing and completed resume remain unverified. Fixed-tag Transformers source equality to the installed wheel must be checked without relaxing hashes. Current GPU cleanup/allocation remains unknown.

Collection verifies individual member bytes but does not establish a coherent snapshot of concurrently changing journals. Collect from a quiescent writer and inspect the recovered immutable journal chain before using it for recovery. Forced process termination and durable I/O failure can prevent final traceback/status writes; the started markers and existing artifacts must be preserved.

**EXP-0104 remains failed with one uncaptured attempt, zero captured tokens and zero completed rows. It must never be resumed, regenerated or replaced.** No research effect or actual installed/native compatibility is accepted by this review.

Machine-readable outcome: `outputs/harness_review/SETUP-0023/independent_20261102/review_status.json`. Detailed inputs and preserved test/provenance evidence are in that same owned directory.
