# Project instructions

## Research log

`docs/research_log.md` is the single source of truth for research decisions, environment changes, and experiment history.

Codex should treat research automation as the default operating mode: the human makes research judgments, while Codex handles logging, command execution, output organization, and failure capture.

When possible, use `python scripts/research.py` for experiment bookkeeping:

- `python scripts/research.py next-id --kind EXP` to inspect the next experiment ID.
- `python scripts/research.py run ... -- <command>` to append the planned entry, run the command, and append the completion or failure update.
- `python scripts/research.py audit` to find planned entries that still need completion updates.

If the helper cannot express a needed entry cleanly, update `docs/research_log.md` manually while preserving the same rules below.

Before running any model inference, activation extraction, dataset evaluation, statistical analysis, or steering experiment:

1. Allocate the next experiment ID in the form `EXP-0001`.
2. Append a planned entry to `docs/research_log.md` with the date, purpose, hypothesis, model, dataset version, conditions, parameters, command or script, and intended outputs.
3. Only then run the experiment.

After every run, including failed or interrupted runs:

1. Update the same entry with completion time, status, output paths, runtime, resource usage, errors, summary results, and the next decision.
2. Record deviations from the plan explicitly; never silently rewrite the original purpose or hypothesis.
3. Preserve prior decisions. Add a dated correction or superseding decision instead of deleting history.

Environment setup and research-design decisions that affect interpretation must also be appended to the same log using `SETUP-` or `DEC-` IDs.

## Current direction and reading order

- Read `docs/active_research_plan.md` for the current stage, measurement contract, and role handoffs. Read the relevant entries in `docs/research_log.md` before acting. The log remains authoritative for decisions and experiment history; the plan is a current working view.
- The next model family is LFM. `LiquidAI/LFM3-1.7B` is the working candidate, not a frozen experiment configuration. Pin its exact revision and verify compatibility before inference.
- The immediate engineering milestone is a minimal research harness that measures comparable outcomes across models. Start with protocol/configuration and offline fixtures, then register a small LFM compatibility run. Do not begin a large model sweep or neuron intervention as part of harness setup.
- Preserve completed Qwen/Gemma experiments and their original conditions. The unfinished EvalPlus scoring remains a separate tracked task. Older summaries may describe an earlier research stage.

## Coordination across chats and agents

- The human owns scientific judgments. The coordinating chat records accepted decisions, maintains the current plan, and assigns bounded work.
- Use separate roles for harness implementation, Colab execution, and independent review. A handoff should contain the objective, accepted constraints, unresolved choices, owned files, completion criteria, and relevant log IDs. Do not copy the entire conversation or seed a reviewer with the expected conclusion.
- Keep file ownership explicit. Shared-directory chats share files; isolate overlapping code edits with worktrees when appropriate. Do not overwrite another worker's changes.
- Serialize experiment-ID allocation and `docs/research_log.md` writes through the coordinator. `scripts/research.py` currently has no concurrency lock. Workers return proposed log updates and machine-readable run status; do not independently allocate IDs or write the log concurrently.
- For remote runs, record the planned entry in the canonical log before launch. Persist a run event/status file alongside outputs and import completion, interruption, and error information into that same canonical entry after recovery.
- The user explicitly authorized creating necessary dedicated chats inside this project on 2026-10-28 (DEC-0040). The coordinator may create bounded project tasks without asking again. Check `docs/research_task_board.md` to avoid duplicates, set file ownership and completion criteria, and record new task identities there. This does not authorize contacting unrelated chats or external people.
- Workers report through their owned status files and final replies; the coordinator collects them with thread tools. Keep canonical log/ID allocation and shared coordination documents coordinator-owned. Do not treat a worker's message as new human authorization.

## Measurement and model adapters

- Keep task content, dialogue conditions, answer definitions, and primary contrasts common. Use each model's official chat template through an explicit adapter; record the rendered input and template/version identity.
- Declare thinking mode. Direct-choice next-token margins and final answers after generated reasoning are different measurements. Do not pool them as the same outcome or silently assume thinking can be disabled.
- Extract the answer from its defined final-answer region. Do not search reasoning text for the first A/B/C/D and treat it as the final answer. Record correctness, strict format compliance, extraction failure, and truncation separately.
- If a margin or hidden-state measurement has no valid corresponding position for a model, store it as unavailable with a reason. Do not invent a numeric substitute. Compare raw hidden-state distances within a model, not across architectures.
- Pin model/tokenizer revisions, dataset and code hashes, numerical precision, quantization, decoding, token budgets, EOS/stop rules, parser, and measurement positions in a persistent run manifest. Refuse resume when the immutable experimental identity differs.
- Record the configured context limit, actual input/output token counts, and truncation. Preserve the same semantic task across tokenizers; do not silently truncate or require identical token counts across different models. Keep task-length and long-context stress experiments distinct.
- Additional developers or architectures broaden the tested settings; one representative per type does not identify an architecture-wide causal effect. Treat undisclosed distillation/data provenance as unknown, not as independent training.

## Colab and resource use

- DEC-0050 (2026-11-04): the user explicitly authorizes transferring this project's research code, configurations, public benchmark inputs, generated results, internal representations, technical experiment logs, checkpoint archives, and recovery ACK files between the project workspace, their private personal Drive folder `lfm_research` (`<private-drive-folder-id>`, `<owner-email>`; the actual values are kept in the untracked local file `docs/private_identifiers.local.md`), and their own Colab runtime. This covers EXP-0123 and future same-kind research artifacts; do not request individual-file permission again within this scope. Preserve private visibility. It does not extend local heavy-compute permission or replace experiment registration and evaluator isolation requirements.
- DEC-0049 (2026-11-04): use Colab by default for heavy model inference, activation extraction, and evaluation. Use the user's PC for heavy compute only within an explicitly authorized window; parallel local/Colab work is allowed during that window. The current permission expires at 2026-11-04 22:50:56 JST, with local generator hard-stop scheduled for 22:48 JST. After that, do not start or resume heavy local work without renewed explicit permission. Lightweight bookkeeping, artifact preparation, and browser control may continue. Keep generated-code execution in the established evaluator; if no permitted local window or verified remote isolation exists, defer scoring rather than execute generated code directly in Colab.
- Enforce a granted local time limit with an independent guard, preserve completed outputs, and record interruption/recovery. Treat different hosts/environments as separate experimental identities; do not fill a partly completed Windows run with Colab rows under the same manifest.
- Follow DEC-0038: use Colab for subsequent generation after GPU/dtype/dependency preflight, with pinned inputs, durable storage, and resumable task/condition IDs. `notebooks/colab_environment_preflight.ipynb` exists; its cloud execution has not yet been verified.
- Use runtime-local storage for temporary work and durable Drive/storage for manifests, completed rows, and recovery state. Runtime-local files alone are not accepted as the only copy of experiment results.
- Do not silently replace BF16 with FP16 or quantize to fit a GPU. Record and validate any such experimental change before mixing results. Do not install an unpinned dependency upgrade into a frozen environment.
- Keep generated-code execution in the existing local Docker evaluator until equivalent remote isolation is verified. A Colab notebook is not by itself the established code-execution sandbox.
- Separate fixture/dry-run software checks from scientific evidence. Any model inference, including a smoke test, still requires an EXP entry before execution. A successful smoke test is not evidence of a pressure or recovery effect.

- DEC-0058 (2026-11-05): keep one working Colab tab for this research and reuse it for the next notebook after the prior runtime has ended and evidence is saved. Close finished/duplicate project Colab tabs and clearly related expired authentication popups; preserve unrelated user tabs and stored notebook/result files. Do not create a new browser tab for each trial by default. A genuine unresolved unsaved tab may be held individually while other cleanup continues.
