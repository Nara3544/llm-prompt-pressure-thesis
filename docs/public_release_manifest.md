# Public release manifest

## Scope

This release contains the materials needed to inspect the study design,
validate prompt datasets, reproduce aggregate analyses, and trace decisions.
It covers the research history through the two-model CRUXEval-O comparison
completed on 2026-08-08.

## Included

- Dataset-generation and validation scripts
- Inference, scoring, paired-analysis, and visualization scripts
- Prompt datasets and study-generated multiple-choice tasks
- Aggregate CSV/JSON outputs and figures
- Dataset hashes and provenance manifests
- Research plans, analysis memos, manuscript sources, and final PDF/DOCX
- The append-only research decision and experiment log

## Excluded from Git

- Model weights and Hugging Face caches
- Raw hidden-state tensors and activation bundles
- `partial_results.jsonl` generation streams containing per-prompt vectors
- Free-generation `summary.json` files that duplicate complete generated rows
- Runtime logs, stdout/stderr captures, and interrupted-run scratch files
- Local render QA images and LibreOffice profiles
- Temporary snapshots, editor metadata, and machine-specific caches
- Unrelated project and presentation artifacts

The excluded files remain local where needed for audit and further analysis.
Their hashes, experiment IDs, completion status, and aggregate outputs are
recorded in `docs/research_log.md`.

## Main reproducibility anchors

- Internal marker-control analysis: `EXP-0089`
- External Qwen analysis: `EXP-0092`
- External Gemma analysis: `EXP-0097`
- Task-paired Qwen-Gemma comparison: `EXP-0098`
- External dataset manifest:
  `data/external/cruxeval/dataset_manifest_v1.0.json`

## Interpretation boundary

This release supports inspection of the observed model-, task-, metric-, and
string-dependent effects. It does not support a universal claim that gratitude
repairs LLM behavior, nor a claim that the models understand gratitude or
pressure as human emotions.
