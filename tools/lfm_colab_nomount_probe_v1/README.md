# No-mount Colab two-input probe

Source preparation only. No live Colab/model claim is made by a build or fixture.
Separate EXP/SETUP and an independently accepted bound archive are required.
Old EXP-0122 failed before bootstrap/model calls and is not resumed here.

## Frozen measurement

The byte-identical budget-v2 `generation.py` (SHA256
`d5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63`)
uses the unchanged HumanEval/152/N/A then Mbpp/581/N/A rows. LFM3-1.7B and
tokenizer revision `40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd`, BF16/noquant,
thinking enabled, greedy seed0, max_new_tokens6144/context8192, official template,
final-region-only extraction, and one input-final-token post-embedding_norm
2048-component FP32 vector are unchanged. Each input starts with fresh native
cache. No generated program is executed or functionally scored in Colab. The
two engineering probes cannot establish tone effects or benchmark performance.
Windows outputs are never mixed with these Linux outputs.

## Source and environment

`build.py` reuses the previously accepted native8 source, lower Linux environment
helper, wheel verifier and full 55-package hash lock without modifying them.
Exact Linux x86_64 CPython
`3.13.16 (main, Oct  1 2026, 15:40:24) [GCC 13.3.0]`, unchanged base pip26.2.2,
isolated private environment, torch2.11.0+cu128 and transformers5.15.0 are required.
A100 family is preferred, L4 allowed. Actual CUDA/native BF16/free VRAM, 21 APIs,
GPU/CPU/disk/dependencies/wheel/seven native source hashes are saved before
model construction. No dependency resolution/update/FP16/quantized fallback.
An incompatible current Colab environment stops instead of repairing itself.

Public acquisition uses only twelve exact HF resolve URLs from the accepted
`model_acquisition.json`: names, revision, byte sizes and SHA256 values are pinned
in the bound source archive. It never queries main or a latest API list, uses a
token, mounts Drive, or reads a private Drive model cache. HTTPS storage redirects
are allowed, but every final byte stream is size/hash checked and read back.
This explicitly resolves the old LFS-metadata evidence by actual downloaded-byte
hashing. There is no automatic retry or silent replacement of a partial file.

## Build and bind (coordinator only)

```
python -B tools/lfm_colab_nomount_probe_v1/build.py
python -B tools/lfm_colab_nomount_probe_v1/test_probe.py
python -B tools/lfm_colab_nomount_probe_v1/build.py --experiment-id EXP-NNNN --setup-id SETUP-NNNN --registration-log docs/research_log.md
```

UNREGISTERED packages are disabled. Binding requires explicit canonical setup
and experiment sections containing the exact calibration config/input hash
markers and generation.py. Source packaging does not register an experiment.

## Files sidebar workflow

Use the standard Colab Files sidebar Upload/Download only. There is no
`files.upload`, `files.download`, Drive mount, Google re-login, widget, server,
background network upload or notebook-output-only recovery route.

1. Upload the bound launch ZIP to `/content/`. Set fresh ATTEMPT in Parameters.
2. Verify ZIP and host, restore the fixed environment, acquire/check public model.
3. Run live_first then first: `--limit 1` only. `partial`, completed1/2 is normal.
4. checkpoint_first validates saved row/input/prepared/hidden/token seals and
   writes `/content/EXP-NNNN_ATTEMPT_first_checkpoint.zip`. Download this exact
   file through Files. Keep the observed ZIP SHA and independently retained
   bound launch ZIP on PC.
5. Run the small-file PC verifier below. It validates the outer ZIP SHA, all
   inventory bytes, bound source/plan/config/input identity, manifest, completed
   prefix, vectors and token seals. It never loads a model or runs generated code.
   Only after the actual PC file is verified does it write an ACK JSON.
6. Upload ACK using Files, set ACK_FILE inside its ACK cell, run ack_first.
   Do not rerun Parameters (which resets notebook state). Its EXP/attempt/phase/ZIP
   SHA/inventory/row/manifest/VM identity must all match. A checkbox or empty ACK
   does not count as recovery. Record this PC ACK in the canonical log.
7. Run live_second (fresh BF16/GPU/source/environment checks), then second.
   Same VM/manifest, `--resume --limit 1`, first row and hidden retained unchanged.
8. Download the independent final checkpoint, verify it on PC with phase final,
   upload final ACK and run ack_final. Only this step establishes durable complete.
9. Request shutdown and separately verify actual session0 in session management.

Each live gate expires after900s. ACK waits are at most600s from checkpoint
creation. A notebook daemon timer requests runtime.unassign on expiry; controller
also refuses a late ACK. The coordinator independently enforces this bound and
checks actual session termination. There is no cross-VM resume: boot_id, hostname,
Python/platform and the generator's immutable identity must match. A failed or
expired action is preserved, not automatically retried. A new registered attempt
is needed for a new run; do not quietly rerun a completed first row.

## PC readback command

```
python -B tools/lfm_colab_nomount_probe_v1/checkpoint.py --archive <downloaded-checkpoint.zip> --expected-sha256 <observed-Colab-ZIP-SHA> --launch <independently-retained-bound-launch.zip> --launch-sha256 <accepted-launch-SHA> --output <fresh-owned-local-evidence-dir> --ack-output <fresh-first-ACK.json> --experiment-id EXP-NNNN --attempt <same-attempt> --phase first --confirm-local-copy
```

Use phase final and a new evidence/ACK path for the final ZIP. Local Python needs
NumPy only for saved 2048-value vectors; it does not construct/import a model,
tokenizer or Torch. Only small artifacts are downloaded and hashed on PC.

## Failure and limits

Generation wall ceiling is900s per row, environment install900s, acquisition900s,
wheel90s, native GPU/API preflight120s. Errors prohibit all further computation. Where child state is known,
checkpoint_failure packages the saved range for Files download and starts a
600-second shutdown-request timer; it cannot authorize row2. If a safe failure
checkpoint cannot be created, shutdown is requested immediately. The coordinator
recovers/verifies the failure ZIP and requests termination within that bound. Before a checkpoint has actually been
downloaded and verified, a VM loss can still lose that uncollected row. This
loss window is a limitation, not claimed durable storage. No auto-regeneration
is used to disguise it.

Checkpoint archives exclude model weights/venv, their own subsequently written
receipt/action result, subsequent ACK/live/shutdown evidence and notebook outputs.
The final checkpoint includes preceding first-ACK/live2 evidence. Root retains
final ACK and actual shutdown evidence separately. Calling runtime.unassign is
a request, not proof of actual GPU/session termination. Notebook timers cannot
guarantee shutdown after a lost kernel; external session confirmation is required.
