"""Audit saved calibration artifacts; no inference, code execution or effect analysis."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    spec=importlib.util.spec_from_file_location('local_generation_offline_audit',ROOT/'tools/lfm_local_calibration_v1/generation.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    inputs=module.read_jsonl(ROOT/'configs/local_lfm_calibration/inputs.jsonl')
    directory=ROOT/'outputs/lfm_local_calibration/EXP-0117'
    rows=module.verify_completed(directory,inputs)
    for row in rows.values():
        vector=np.load(directory/row['hidden_path'],allow_pickle=False)
        if vector.shape!=(2048,) or str(vector.dtype)!='float32' or not np.isfinite(vector).all():
            raise ValueError('Stored vector shape/dtype/finiteness failed')
        item=directory/'prompts'/module.prompt_stem(row)
        for name in ['prepared.json','hidden.json','tokens.json']:
            if not (item/name).is_file():
                raise ValueError('Missing recovery artifact: '+name)
    expected=json.loads((ROOT/'configs/local_lfm_calibration/software_manifest.json').read_text(encoding='utf-8'))
    for name,digest in expected.items():
        if sha(ROOT/'tools/lfm_local_calibration_v1'/name)!=digest:
            raise ValueError('Frozen software differs: '+name)
    report={'experiment_id':'EXP-0117','saved_rows':len(rows),'expected_prompts':len(inputs),
            'unique_tasks':len({r['task_id'] for r in rows.values()}),
            'row_and_input_seals':'verified','hidden_sha256_and_2048_float32_finite':'verified',
            'frozen_software':'unchanged','new_model_calls':0,
            'completed_prompt_ids':list(rows),
            'results_sha256':sha(directory/'results.jsonl')}
    target=ROOT/'outputs/coordination/lfm_local_calibration/saved_artifact_audit.json'
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':
    main()
