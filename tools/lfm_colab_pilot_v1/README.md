# LFM Colab pilot v1 — SETUP-0047 software candidate

This prepares control/recovery for a **new, unregistered** 20-task × 6-wording
(120-answer) technical calibration. It does not run an experiment. The notebook
and candidate ZIP are UNREGISTERED; environment actions and inference are refused.
No model, tokenizer, Torch, GPU, Docker, generated program, real output analysis,
Google/Colab transfer, new EXP allocation or canonical-log write was performed.
OneDrive remains untouched. Local heavy-compute permission has expired.

The historical basis is EXP-0123 (two-input engineering check, independently
accepted 37 checks including first/final PC ACK and actual session0), SETUP-0047,
DEC-0048/0049/0050/0051. The coordinator owns decisions, IDs, canonical records,
future execution, independent-review assignment and actual-session confirmation.

## Minimal reuse choice

No general orchestration framework or second source tree is introduced. The
old package is read only. `common.py` reads exact pins in `reference_pins.json`
before importing an inert old helper by an isolated module name. Only needed
shared files are included once in the new launch ZIP. `build.py` uses the old
inert assembler to obtain its accepted environment/runtime payload, then keeps
only the accepted8 runtime, environment and v4 helper payloads. It copies no
old experiment results or old notebook. Its old build/readback/notebook helper
sources are present only because the old assembler verifies/packages them;
the pilot runtime does not execute their old first/second workflow.

The pilot's registration-field validator also lives in `common.py`: the builder
and runtime call the same parser against their actual configuration/review/policy
values. No ambiguous registration parser is copied between those entry points.

| Part | Reuse/change |
|---|---|
| `generation.py` | One required byte-identical copy; SHA256 `d5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63` |
| public model acquisition | Fixed old `public_model.py`; exact 12-file URL/size/SHA inventory |
| environment/process helpers | Fixed old controller helpers for host, private Linux55 env, subprocess deadlines and resource capture; only subprocess cwd adapts to new namespace |
| runtime/native sources | Accepted8 adapter and native7 identities unchanged; BF16/API21 preflight repeated each chunk |
| artifact readback | Old saved-vector/token checks adapted to a 120-row prefix; adds exact prompt layout, complete ordered journal, template and orphan rejection |
| control/checkpoint/notebook | Small separate implementation for numbered cumulative chunks, one shared wheel object and exact PC ACK JSON input |

Old source/config/notebook hashes captured before work are in
`outputs/harness_review/LFM_COLAB_PILOT_V1/protected_before.json`; final
verification reports whether they remain unchanged. The full old kit is not
copied into the new tools directory. `reference_pins.json` contains only the
old assembler's dependencies and the original calibration input/generator.

## Measurement candidate kept fixed

The **entire original input bytes and order**, SHA256
`65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf`, are used as
the candidate. There are 20 task IDs, each with N/P/R × A/B. Model and tokenizer
are `LiquidAI/LFM3-1.7B`, revision
`40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`, BF16/no quantization, thinking enabled,
greedy/seed0, output budget6144/context8192. Official rendered chat template and
its identity, final-region-only extraction and one input-end postnorm
`model.embedding_norm` vector of2048 FP32 components are retained. Each prompt
uses fresh native cache. Hidden states are supplementary observations; this
preparation establishes neither a mechanism nor correctness.

**HumanEval format calibration remains unresolved:** continuation instructions
received a full function in EXP-0123. Do not change task text, parser, or repair
answers here. Code extraction does not establish strict format compliance or
test success. There is no new strict-format metric or scoring in this package.
Keep this point in the future EXP and execution handoff.

The 2-input Colab results and Windows69 results remain separate, immutable
experimental identities. No completed rows from them are adopted. This package
does not implement522 tasks, multiple-model sweeps, interventions, cross-VM
recovery or generated-code evaluation. Scoring remains a separately registered
task in the established isolated evaluator and needs permitted resources.

## Build and verify locally (software only)

```powershell
python -B tools/lfm_colab_pilot_v1/verify.py
python -B tools/lfm_colab_pilot_v1/build.py
```

Outputs: candidate config and byte-identical `inputs.jsonl`, `registered_plan.json`,
`UNREGISTERED_launch.zip`, build receipt/source hashes under
`configs/colab/lfm_colab_pilot_v1/`, and an unexecuted
`notebooks/lfm_colab_pilot_v1.ipynb`. UNIX runtime paths are serialized with forward
slashes even when the builder runs on Windows. Every action switch is initially
False. A build is not registration, independent acceptance or live compatibility.

The fixtures use artificial vectors/token sequences/wheel bytes and fixture-only
registration/review files in a temporary owned directory. Public input bytes are
used for identity tests, not submitted to a model. Fake wheel hashes/native pins
are patched only inside tests. No adapter is applied and no generated program
is executed. The test verifier records failures as well as subsequent passes.

## Future coordinator bind prerequisites (not executed here)

Freeze source first, obtain an independent review JSON containing `protocol_id`,
`accepted: true`, `independent: true`, and the exact `source_hashes` from the
candidate source identity. Then allocate/register a **new** EXP in the canonical
`docs/research_log.md`; EXP0123 and all IDs≤0124 are refused. A review JSON is a
coordinator-retained attestation, not a cryptographic signature or a new source
of human authorization. The canonical planned EXP section must include:

```
calibration_config_sha256: <candidate config SHA>
calibration_inputs_sha256: 65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf
generation.py
pilot_protocol: lfm_colab_pilot_v1
chunk_size: <accepted positive integer 1..120>
chunk_wall_seconds: <accepted positive per-chunk generation wall ceiling>
independent_review_sha256: <SHA of build.data(review JSON)>
```

Each of the six dedicated fields must appear exactly once on its own physical
line with its complete value. Canonical syntax is `name: value`; indentation and
a Markdown `- ` bullet are allowed, but value suffixes/comments, same-value or
conflicting duplicates, inline prose and multiple fields on one line are refused.
Exact EXP and SETUP headings must each occur once. `generation.py` is a separate
non-field presence marker. Runtime validation repeats the same exact field check
against the bound plan, not merely the snapshot SHA. Source acceptance has not
been issued for this repaired candidate; independent re-review is pending.

`candidate_chunk_size=5` is **not adopted**. `chunk_size` and
`chunk_wall_seconds` remain null until the future registration. Existing fixed
limits remain: ACK600s, livegate900s, env/acquisition900s, wheel90s, native/API120s.
No EOS/code-extraction success threshold is imposed. Source changes after review
invalidate source acceptance. Bind requires the actual canonical-log path, not
an arbitrary registration file; artificial tests explicitly patch that path.

Prospective coordinator command:

```
python -B tools/lfm_colab_pilot_v1/build.py --experiment-id EXP-NNNN --setup-id SETUP-NNNN --registration-log docs/research_log.md --review <independent-acceptance.json> --chunk-size <frozen-size> --chunk-wall-seconds <frozen-wall>
```

Retain the bound launch ZIP and accepted SHA independently on PC before transfer.
Runtime actions check the launch SHA, original source inventory, registration,
review, exact config/input hashes, same VM and complete action journal. A mismatch
or prior action failure prohibits continuation. Bind/execution/transfer and new
experimental IDs were not performed in SETUP-0047 by this worker.

## Future normal-notebook flow

1. Upload only the bound launch ZIP through Colab Files; verify/extract it.
2. Host check → exact private environment restore/verification → public12files.
3. Run **one** next-chunk cell. It performs fresh livegate (Linux55/native7/API21,
   actual allowed GPU/native BF16, exact model/wheel hashes) immediately before
   generation, calls the unchanged generator with the frozen `--limit`, validates
   the exact completed prefix, then writes a cumulative checkpoint.
4. Download that exact ZIP through Files to the PC. Observe its SHA independently
   of download; run the PC command below against the retained bound launch.
5. Copy the verifier-created one-line ACK JSON **unchanged** into the normal
   notebook's `input()` field; paste the PC `ACK_SHA256` into its second field.
   The cell restores the final LF byte and verifies the same bytes. The values
   are data passed as base64 CLI arguments with no shell, eval or code editing.
   There is no parallel ACK Filechooser/upload route, checkbox or self-report.
6. Only accepted PC ACK permits a fresh livegate and the next chunk with
   `--resume`. The last chunk can be smaller than the frozen chunk size.
7. Final120-row PC ACK requests shutdown. The coordinator separately observes
   actual session0 and preserves evidence; a shutdown request is not that proof.

PC command (lightweight saved-file validation; NumPy only, no ML imports):

```
python -B tools/lfm_colab_pilot_v1/checkpoint.py --archive <actual-PC-checkpoint.zip> --expected-sha256 <observed-checkpoint-SHA> --launch <independently-retained-bound-launch.zip> --launch-sha256 <accepted-launch-SHA> --output <fresh-PC-evidence-dir> --ack-output <fresh-PC-ACK.json> --experiment-id EXP-NNNN --attempt <same-attempt> --phase chunk_001 --confirm-local-copy
```

Use the actual chunk phase each time. The PC verifier validates actual ZIP bytes,
all inventory members, bound launch/source/config/input/manifest, VM, row seals,
complete result/journal prefix, template, token captures and saved2048FP32 finite
vectors before creating an ACK. It records its actual local archive/evidence
paths. An uncollected notebook display never becomes recovered data through ACK.
The remote controller rechecks accepted launch/plan/VM/manifest/row/inventory/SHA
identity, submitted JSON bytes and the600s deadline. It preserves submitted bytes
and records rejection/expiry; it does not extend time to finish a transfer.

## Wheel evidence and cumulative integrity

Each live stage still fetches and verifies actual wheel bytes and native source
members using the unchanged accepted verifier. Checkpoints keep **one**
`objects/<wheel-SHA>.whl`. `deduplicated_members.json` maps every original stage
wheel path to that object, original bytes and SHA. Original stage receipts,
download evidence, seven-source path/hash mappings and preflight outputs remain
in inventory. PC verification rehashes the actual object, checks every receipt
against fixed URL/wheel/source/archive/handoff pins and reads the actual three
Transformers source members in that wheel. No wheel evidence is replaced by an
unverified label. PC evidence retains the object and mapping without re-inflating
24 copies. A cumulative archive has a256MiB expanded ceiling; no model/venv enters.

Before resume, all immutable files from the preceding recovered snapshot must
remain identical; results/events must preserve their byte prefixes. The previous
manifest is immutable. Exact prompt directories/four saved files, ordered
start/completion journal and one result per original prefix are required. Orphan
hidden files, unknown/temp files, writer locks, missing metadata, incomplete JSONL,
incomplete controller actions or another VM stop the workflow. No auto-repair,
adoption of partial prompts, regeneration of completed rows or cross-VM filling.

## Failure and scope of evidence

Errors prohibit computation. Where child termination and artifact state are safe,
`checkpoint_failure` preserves available evidence and starts a600s shutdown timer;
it can never issue an ACK for continuation. If malformed/partial evidence cannot
be validated, its raw bytes and explicit validation errors are kept in a failure
archive without claiming a verified completed-row count. Unsafe paths or an
unknown child state still prevent packaging and request immediate shutdown; original runtime files
remain, and the coordinator records the unrecovered range. Subprocess timeouts
kill the known process group; an unknown live-child state blocks snapshotting.
ACK expiry, including expiry before a transfer completes, is written to the
sidecar on a best-effort basis. Sidecar I/O failure cannot prevent a shutdown
attempt: terminal paths use `finally`, and notebook audit failures are reported
as `AUDIT EVENT NOT SAVED` to stderr/stdout with an explicit memory-only
`AUDIT_WRITE_FAILURES` record. Failed console writes also cannot block the runtime
request. Those fallbacks are not durable audit proof. A failed stage still tries
the bounded failure checkpoint and re-raises its error; missing audit or failed
capture requests shutdown rather than permitting more generation. Receipt-read
or timer setup failure also requests shutdown. Final ACK and ACK-expiry shutdown
attempts do not depend on event-file writes succeeding.
Notebook timers require a live kernel; external
deadline enforcement and actual session inspection remain coordinator obligations.

The checkpoint necessarily excludes its subsequently written receipt/action result,
later ACK/shutdown evidence and notebook outputs. A later cumulative ZIP contains
earlier ACK evidence. Final ACK/session evidence must be collected separately by
the coordinator. Before a PC archive is verified, VM loss can lose that chunk;
the package does not claim zero data loss or guaranteed shutdown after kernel loss.

Completion means120 unique result rows/hidden vectors, all20 tasks ×6 wordings,
all seals, final PC ACK and actual session shutdown evidence. Truncation and
extraction failure are retained as outcomes. Software fixtures establish no live
120-answer completion, correctness, speed comparison, tone effect or mechanism.
