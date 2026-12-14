# Capacity Return Ownership v2 (`SETUP-0072`)

This directory contains the offline software revision replacing `SETUP-0068`'s `update_file` capacity-return mechanism with a **new-file creation return protocol** (`lfm_capacity_roundtrip_v2`).

## Why `SETUP-0068` failed and what changed

In `SETUP-0060` revision 2 (`2026-11-05`), Colab SDK created pending stubs on `commit_id` / `acceptance_id`, and the PC connector attempted `update_file(fileId=...)`. Google Drive returned `HTTP 403 appNotAuthorizedToFile` for connector app `77377267392`, because files created by Colab's OAuth client are not writable by a different OAuth app (`drive.file`-equivalent ownership), even under the same Google account and private folder.

In `lfm_capacity_roundtrip_v2`:
- **No `update_file` and no pending stubs.**
- For each registered size (`12`, `20`, `32` MiB) inside the **single unchanged 600 s capacity phase**:
  1. **Outward publish (`publish_outward`)**: Colab CPU worker creates `<prefix>.bin` at reserved `checkpoint_id` and `<prefix>.bin.commit.json` (carrying exact `{bytes, sha256}` and `case_identity`) at reserved `commit_id`, with full-byte private readbacks.
  2. **PC verify & new-file return**: PC materializes `<prefix>.bin.commit.json` first to pin the expected `{bytes, sha256}`, then materializes `<prefix>.bin` and validates exact bytes/hash with unchanged `capacity_local.py pc-check`. PC uploads `<prefix>.returned.bin` (`application/octet-stream`) as a **new Drive file** (receiving `returned_file_id`), appends `returned_file_id` and `returned_file_name` to the receipt JSON, and uploads `<prefix>.pc_receipt.json` (`application/json`) as a **new Drive file**.
  3. **CPU discovery, verification, & acceptance**: CPU polls exact unique names (`poll_return`, `poll_receipt`) rejecting `incompleteSearch`, duplicates, reserved 74-ID collisions, cross-size ID reuse, and `pc_receipt_id == return_id`. CPU runs full-byte/private/MIME readback (`readback_return`), verifies the receipt JSON and `returned_file_id` link (`pc_receipt`), and writes `<prefix>.accepted.json` at reserved `acceptance_id` (`accept_item`).
  4. **Upper-limit check**: After all 3 sizes pass, `33554433` B (`32 MiB + 1 B`) is rejected with `capacity_over_limit_before_upload` before any Drive API call.

## Preserved Contracts & Limits

- **Unchanged helpers & core19**: `case_runtime.py`, `guard_probe.py`, `capacity_local.py`, and all 19 files in `tools/lfm_drive_recovery_v1/` are unmodified and pinned by SHA-256.
- **Frozen `guard_evidence()` compatibility**: `capacity_results.json` preserves every field read by `api_worker.guard_evidence()` (`mib`, `bytes`, `sha256`, `outward_id`, `return_id`, `pc_receipt_id`, `pc_receipt_sha256`, `upload_verified`, `return_verified`, `pc_receipt_verified`), recording the newly created `return_id` and `pc_receipt_id`.
- **Offline scope only**: Passing the unit suite in `test_capacity_roundtrip_v2.py` does NOT verify live Google Drive API calls, live throughput/sync latency within 600 s, or actual Colab session shutdown (`actual_session0`). Live verification requires a separate fresh 74-ID map, independent review acceptance, root binding/release, and a live registered run.

## Commands (Offline Only)

Build disabled candidate:
```powershell
python -B tools/lfm_capacity_roundtrip_v2/build_candidate.py --output outputs/harness_review/LFM_DRIVE_RECOVERY_V1/capacity_return_ownership_revision/owner/candidate
```

Run offline suite:
```powershell
python -B tools/lfm_capacity_roundtrip_v2/test_capacity_roundtrip_v2.py --output outputs/harness_review/LFM_DRIVE_RECOVERY_V1/capacity_return_ownership_revision/owner/fx
```
