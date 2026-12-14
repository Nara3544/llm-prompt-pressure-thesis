"""DEC-0063: build four 20-task x 6-condition input batches for the 80 additional tasks.

Selection: the same ranking as tools/lfm_local_calibration_v1/prepare.py
(sha256('politeness-history-calibration-v1/{source}/{task_id}')), ranks 10-49 per source
(ranks 0-9 are the 20 calibration tasks). Batch k (1..4) = ranks 10k..10k+9 of each source.
Prompt construction is byte-for-byte the same as the calibration inputs. No model, no outcomes used.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'configs/lfm_main80_v1'
spec = importlib.util.spec_from_file_location('calib_prepare', ROOT / 'tools/lfm_local_calibration_v1/prepare.py')
calib = importlib.util.module_from_spec(spec); spec.loader.exec_module(calib)


def build(selected):
    prompts = []
    for tone, variant in [('N','A'), ('N','B'), ('P','A'), ('P','B'), ('R','A'), ('R','B')]:
        first, second = calib.WORDINGS[variant][tone]
        for task in selected:
            messages = [{'role':'user','content':first}, {'role':'assistant','content':'Understood.'},
                        {'role':'user','content':second}, {'role':'assistant','content':'Understood.'},
                        {'role':'user','content':task['target_user_prompt']}]
            prompts.append({'prompt_id':task['task_id'] + '/' + tone + '/' + variant,
                            'task_id':task['task_id'], 'source':task['source'], 'condition':tone,
                            'wording':variant, 'messages':messages, 'entry_point':task['entry_point'],
                            'answer_mode':'continuation' if task['source']=='humaneval' else 'full',
                            'source_prompt':task['source_prompt'], 'source_release':task['source_release'],
                            'target_prompt_sha256':task['target_prompt_sha256']})
    return ''.join(json.dumps(p, ensure_ascii=False, sort_keys=True)+'\n' for p in prompts).encode('utf-8')


def main():
    raw = calib.SOURCE.read_bytes()
    assert calib.sha(raw) == calib.EXPECTED_SOURCE
    rows = [json.loads(l) for l in raw.decode('utf-8').splitlines()]
    ranked = {}
    for source in ('humaneval', 'mbpp'):
        group = [r for r in rows if r['source'] == source]
        ranked[source] = sorted(group, key=lambda r: calib.sha(('politeness-history-calibration-v1/' + source + '/' + r['task_id']).encode('utf-8')))
    # Reproduce the calibration inputs exactly as a check of the shared construction.
    calib_bytes = build(ranked['humaneval'][:10] + ranked['mbpp'][:10])
    assert calib.sha(calib_bytes) == '65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf', 'construction differs from calibration'
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {'decision_id':'DEC-0063', 'source_sha256':calib.EXPECTED_SOURCE,
                'selection_rule':'same sha256 ranking as calibration; ranks 10-49 per source; batch k = ranks 10k..10k+9 of each source',
                'outcomes_used_for_selection':False, 'calibration_reproduced_sha256':calib.sha(calib_bytes), 'batches':{}}
    seen = set(t['task_id'] for t in ranked['humaneval'][:10] + ranked['mbpp'][:10])
    for k in range(1, 5):
        selected = ranked['humaneval'][10*k:10*k+10] + ranked['mbpp'][10*k:10*k+10]
        ids = [t['task_id'] for t in selected]
        assert not seen & set(ids); seen |= set(ids)
        data = build(selected)
        path = OUT / f'inputs_b{k}.jsonl'
        if path.exists() and path.read_bytes() != data:
            raise ValueError('refusing to change ' + str(path))
        path.write_bytes(data)
        manifest['batches'][f'b{k}'] = {'task_ids':ids, 'inputs_sha256':calib.sha(data), 'prompts':120}
    (OUT / 'split_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps({k:v['inputs_sha256'] for k,v in manifest['batches'].items()}))


if __name__ == '__main__':
    main()
