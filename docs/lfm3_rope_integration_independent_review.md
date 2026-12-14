# SETUP-0034 independent review, revision 2

Verdict: **scope-limited acceptance for the registered software handoff**. Blocking findings: **none** for the exact frozen target below. This accepts the offline handoff/builder and its artificial safety checks; actual installed native LFM compatibility remains **unverified**.

## Frozen review identity

- Combined target: `review_target_r2.json`, SHA256 `e22549ffe71c104d5732e9273417df0031e321501d5fce7f59ff45e662765b88`.
- B frozen manifest: `274c73f1bdfd97c9b78cf8fe1bbbaa825e99d2d37667cd832d2b544afa36cb87`.
- Unchanged A inventory: `046d00ed1638b9675badbe4a2bd23b197f042de631400289eccc60060922aa3c`.
- Unchanged A source archive: `4801b607f4b3fa969b6caacc60eebb538216e192b202835dcc6339155edd4277`.
- Accepted original proposal manifest: `96fd0ed6649d21f4048638d07332a5674c16323e65e8187e28b05a33410cbc78`; prior independent proposal review: `2990ef512cbe5d76321802b6a255b6c624125008ab261f0046dfffdf6b011c3a`.
- A proposal acceptance record: `2591e3201171beb65933c9a09e1015d19f00cfe82f7d2925db227931b301cfba`.

The 47-file A inventory and 50-file B target were independently copied and hash/size checked. The original 27 proposal payloads still project to exactly 19 tree files, 8 runtime Python sources, and 7 native evidence files. Final status contains the complete eight-source and seven-source maps, environment/model identities, exact saved-lock wheel URL/hash/size limit, and all tooling hashes.

| Reviewed source | SHA256 |
|---|---|
| A handoff.py | `5f1ef5a599c698ec701eeeba5e4acbee8ad128f55a2d1c11e05d13c9b471bb80` |
| A controller.py | `ee5111f4d7325e88c7669aaae189faf45b77781d9875b23636234c7994c42dd5` |
| A wheel_verifier.py | `2377bfd60f3f6fad7e0f405cc2c0ba1d7d65864ed7da0e70d6e7271b2069d0ef` |
| B build_launch.py | `c076b6e45d039a9a538fef2cc91049114485217dc43196ae41eff5c92f10b2df` |
| B notebook_template.py | `da8f008034a4594c028010a39861987e7940edfbf324ff72b04a6501e33ab92a` |
| B offline_checks.py | `c13b5c584b10732d41aa22076ddf3ebb9ba9cdf52058b85d5ff254c4a7ce5c46` |
| B process_supervision.py | `02d112b33d72bcaeecca95c09a9f4c0b5e73fe266c1409b90e219665ea70c5df` |

## Resolution of the two revision-1 findings

**R1 resolved within the declared invoke boundary.** The notebook now verifies and loads the exact separate supervisor source, then delegates each action to a dedicated helper under a finite outer watchdog (`notebook_template.py:92`, `process_supervision.py:222,294`). Only that helper becomes a Linux child subreaper. Cleanup discovers descendants across separate sessions, binds ownership to PID/starttime, uses pidfd delivery with no numeric-PID fallback, and performs finite STOP/TERM/KILL/reap stages. API/permission capability checks precede launch. Tests cover PID reuse during delivery, unrelated processes, late adopted descendants, normal exit with residual children, missing/invalid terminal evidence, denied signals, resistant children, interrupted/hung workers, and preserving an uncertain cleanup status instead of claiming success. No GPU-wide signal is used.

The inner registered generation ceilings remain 1800/120 seconds. The separate worker limits are 1830/150 seconds; outer waiting limits are 1876/196 seconds, followed, when needed, by at most 16 seconds of owned-tree cleanup plus local evidence writing. All nine action envelopes were independently checked. These are explicit stages, not a claim that total elapsed time including local writes is one hard deadline.

**R2 resolved for controller/action launch.** A Bootstrap identity binds experiment, attempt, durable directory, runtime/package/tools paths, notebook evidence, ZIP identity, handoff inventory, supervisor, and launch manifest (`notebook_template.py:107,116,179`). Changed in-memory fields are rejected before supervisor launch. The worker rereads and checks the durable receipt before any controller launch. A reviewer-authored case also changed the durable attempt and refreshed its byte hash while retaining the original bound identity: it refused before capability checks, subreaper setup, or fake Popen. Old, unknown, and completed started actions remain single-use.

## Independent checks and counts

New r2 execution: **33 builder tests + 48 supervisor tests + 2 reviewer-authored tests = 83 passing unittest cases**, zero failures/errors/skips. The reviewer-authored cases check all nine action envelopes against unchanged inner permits and reject a durable receipt rebound using only a refreshed hash. Outer import/audit tripwires and injected fakes recorded zero actual reviewed-code subprocess, network, signal, prctl, or model/native calls.

Carried forward because exact A bytes did not change: 12 handoff + 24 controller/wheel + 11 reviewer-authored A tests. Thus the final current-source coverage is **130 test cases** across these six groups. The superseded r1 B32 suite is not added again. Across the entire review history there were 163 unittest case attempts: 80 in r1 (including one corrected incomplete reviewer stub) and 83 in r2. The original 133-case proposal suite was neither rerun nor counted. The r1 failed fixture, its correction, both blocking probes, target, report, and status remain preserved.

Separate whole-path r2 checks reproduced exact unregistered config bytes (`e08753e9f528e6ed1be63527795c9471f3251bb080a145b6a0baec27cde35f02`) and semantic identity (`9348df9065682c978b7d5d990caff8e960c0856df0aceeb5c049e368f85f6473`), without a permit. An artificial canonical-workspace fixture refused missing emission flag, missing independent acceptance, and stale three-source acceptance, then built two artificial permits and passed both exact static gates. It verified the four-source manifest and supervisor ZIP payload outside the immutable execution ROOT, identical initial/resume identities, and nine default-off notebook switches. These standalone checks are not inflated into unittest counts. Real canonical registration/log bytes were unchanged; artificial fixture permits are not real authorization.

A's verified coverage includes accepted byte projection, config/data/template/permit/planned-EXP identity, old schema/version/EXP rejection, unknown configuration/execution artifacts and path escapes, exact wheel-byte and seven installed-source linkage, durable errors, bounded resource sampling/runner cleanup, completed-eight-row resume and unchanged six journals, and recovery ZIP plus separately retained notebook evidence. Old research outputs were hashed for integrity only; no actual answer/score data were interpreted.

Final integrity checks confirm unchanged A47, frozen B50, and the coordinator's 105 protected old files, plus exact inventory/manifest and status identities. The builder's independent 175-file protected baseline also passes. Only review-owned copies and files were written.

## Scope and next boundary

The initial interactive Drive authentication and first ZIP/Bootstrap staging I/O are an externally monitored stage, outside this invoke watchdog proof, as explicitly accepted by the coordinator. Real Linux pidfd/prctl/process cleanup, Drive failure behavior, GPU/BF16, native model/tokenizer construction, generation, and scientific effects were not executed or established. Whole notebook cells were not executed; only selected pure helper definitions ran with fakes.

Future execution still requires a new canonical planned EXP and exact config/data/code/template/budget identity, separate initial/completed-resume permits from this accepted four-source builder, fresh 55-package/private-Python/12-model-file/seven-source/wheel/BF16/durable-storage checks, and recovery of the same EXP's status/errors. Preserve failed EXP-0104/0106 and all old results. No scientific main-effect or pressure/recovery claim follows from this software acceptance.
