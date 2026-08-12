# Third-Party Notices

## CRUXEval

The external validation dataset derives from CRUXEval:

- Repository: https://github.com/facebookresearch/cruxeval
- Fixed source commit: `190faf16d175b5847b0af05d937872b1fb395942`
- Source file SHA-256: `8368b81047dc5014e4caf5a2f97604eff7644e0ecd7415e3ceeb184bbc2e0c96`
- Original license: MIT
- License text: `THIRD_PARTY_LICENSES.md`

The original CRUXEval records provide programs, inputs, and correct outputs.
This study selected 400 CRUXEval-O records deterministically and created the
multiple-choice distractors and dialogue conditions locally. The complete
selection and mutation rules are recorded in
`data/external/cruxeval/dataset_manifest_v1.0.json` and
`scripts/73_generate_cruxeval_o_mcq_v10.py`.

Users of the derived dataset should cite the CRUXEval paper and comply with
the original repository license.

## Model Weights

Model weights are not distributed in this repository. Qwen and Gemma model
artifacts remain subject to the licenses and access terms published by their
respective providers.

## Research References

The manuscript bibliography identifies the papers and benchmarks discussed
in the research. Copyright in those works remains with their respective
authors and publishers.
