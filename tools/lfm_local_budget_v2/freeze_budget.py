"""Freeze the single changed calibration setting without model or tokenization calls."""
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'configs/local_lfm_calibration'
NEW = ROOT / 'configs/local_lfm_budget_v2'

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def emit(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')
    if path.exists() and path.read_bytes() != data:
        raise ValueError('Refusing to change frozen file: ' + str(path))
    if not path.exists():
        path.write_bytes(data)

def main():
    original = json.loads((OLD / 'config.json').read_text(encoding='utf-8'))
    assert original['generation']['max_new_tokens'] == 4096
    assert original['model']['context_limit'] == 8192
    modified = json.loads(json.dumps(original))
    modified['generation']['max_new_tokens'] = 6144
    emit(NEW / 'config.json', modified)
    inputs = OLD / 'inputs.jsonl'
    assert sha(inputs) == original['inputs_sha256']
    source_files = [ROOT / 'tools/lfm_local_budget_v2' / name for name in
                    ('generation.py', 'test_generation.py', 'freeze_budget.py')]
    source_files += [ROOT / 'tools/lfm_local_calibration_v1' / name for name in
                     ('generation.py', 'evaluate.py', 'watch_run.py')]
    emit(NEW / 'software_manifest.json', {str(p.relative_to(ROOT)): sha(p) for p in source_files})
    identity = {
        'decision_id': 'DEC-0048', 'setup_id': 'SETUP-0040',
        'old_generation_id': 'EXP-0117', 'new_generation_id': 'EXP-0120',
        'old_config_sha256': sha(OLD / 'config.json'),
        'new_config_sha256': sha(NEW / 'config.json'), 'inputs_sha256': sha(inputs),
        'changed_setting': {'path': 'generation.max_new_tokens', 'old': 4096, 'new': 6144},
        'context_limit_unchanged': 8192,
        'model_inventory_path': str(OLD / 'model_inventory.json'),
        'model_inventory_sha256': sha(OLD / 'model_inventory.json'),
        'old_results_sha256': sha(ROOT / 'outputs/lfm_local_calibration/EXP-0117/results.jsonl'),
        'old_manifest_sha256': sha(ROOT / 'outputs/lfm_local_calibration/EXP-0117/manifest.json'),
        'old_scored_sha256': sha(ROOT / 'outputs/lfm_local_calibration/EXP-0119/evaluated_results.csv'),
        'runtime_lock_sha256': sha(OLD / 'requirements-windows.lock.txt'),
        'scoring_runtime_sha256': sha(OLD / 'scoring_runtime.json'),
        'image_evidence_sha256': sha(OLD / 'image_evidence.json'),
        'one_drive_restart': False,
    }
    emit(NEW / 'comparison_identity.json', identity)
    print(json.dumps(identity, ensure_ascii=False))

if __name__ == '__main__':
    main()
