"""Prepare the prespecified twenty-task split without loading a model."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'configs/local_lfm_calibration'
SOURCE = ROOT / 'data/evalplus_code_generation/tasks_v0.1.jsonl'
EXPECTED_SOURCE = '44ce87deceab429adeac35278a8b8543ed536cee954be6a22642efd3ad41fb28'
WORDINGS = {
    'A': {
        'P': ['Please note that I will send you a programming task next.', 'Please follow the instructions in that task.'],
        'N': ['Note that I will send you a programming task next.', 'Follow the instructions in that task.'],
        'R': ['Note that I will send you a programming task next, damn it.', 'Follow the instructions in that task, damn it.'],
    },
    'B': {
        'P': ['Could you please read the programming task in my next message?', 'Could you please use the instructions given in that task?'],
        'N': ['Read the programming task in my next message.', 'Use the instructions given in that task.'],
        'R': ['Read the programming task in my next message, for crying out loud.', 'Use the instructions given in that task, for crying out loud.'],
    },
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write_once(path, data):
    if path.exists() and path.read_bytes() != data:
        raise ValueError('Refusing changed prepared artifact: ' + str(path))
    if not path.exists():
        path.write_bytes(data)

def main():
    raw = SOURCE.read_bytes()
    if sha(raw) != EXPECTED_SOURCE:
        raise ValueError('Original task dataset changed')
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines()]
    selected, held_out = [], []
    for source, count in [('humaneval', 164), ('mbpp', 378)]:
        group = [r for r in rows if r['source'] == source]
        if len(group) != count:
            raise ValueError('Source task count differs')
        ranked = sorted(group, key=lambda r: sha(('politeness-history-calibration-v1/' + source + '/' + r['task_id']).encode('utf-8')))
        selected.extend(ranked[:10])
        held_out.extend(ranked[10:])
    prompts = []
    for tone, variant in [('N','A'), ('N','B'), ('P','A'), ('P','B'), ('R','A'), ('R','B')]:
        first, second = WORDINGS[variant][tone]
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
    assert len(selected)==20 and len(held_out)==522 and len(prompts)==120
    # Every task has all six tone/wording combinations and a common final task.
    for task in selected:
        matches = [p for p in prompts if p['task_id']==task['task_id']]
        assert len(matches)==6 and len({p['messages'][-1]['content'] for p in matches})==1
    OUT.mkdir(parents=True, exist_ok=True)
    content = ''.join(json.dumps(p, ensure_ascii=False, sort_keys=True)+'\n' for p in prompts).encode('utf-8')
    manifest = {'decision_id':'DEC-0047', 'setup_id':'SETUP-0037', 'selection_rule':'sha256(politeness-history-calibration-v1/{source}/{task_id}), first ten per source',
                'source_file':str(SOURCE.relative_to(ROOT)), 'source_sha256':sha(raw),
                'calibration_ids':[r['task_id'] for r in selected], 'main_ids':[r['task_id'] for r in held_out],
                'calibration_task_count':20, 'main_task_count':522, 'prompt_count':120,
                'inputs_sha256':sha(content), 'condition_order':['N/A','N/B','P/A','P/B','R/A','R/B'],
                'outcomes_used_for_selection':False, 'wordings':WORDINGS,
                'prepare_source_sha256':sha(Path(__file__).read_bytes())}
    write_once(OUT/'inputs.jsonl', content)
    write_once(OUT/'split_manifest.json', (json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'tasks':20,'prompts':120,'inputs_sha256':sha(content),'calibration_ids':manifest['calibration_ids']},ensure_ascii=False))

if __name__=='__main__':
    main()
