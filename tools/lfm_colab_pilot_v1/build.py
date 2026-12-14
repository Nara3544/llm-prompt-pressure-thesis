"""Offline candidate builder. Binding is a separate coordinator operation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile
import common as k

ROOT = k.ROOT
HERE = k.HERE
OUT = ROOT / 'configs/colab/lfm_colab_pilot_v1'
CANONICAL_LOG = ROOT / 'docs/research_log.md'


def sha(raw): return hashlib.sha256(raw).hexdigest()
def data(v): return (json.dumps(v, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
def require(ok, why):
    if not ok: raise ValueError(why)


def source_identity():
    return {p.name: sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.suffix in ('.py', '.md', '.json')}


def assemble(experiment_id=None, setup_id=None, registration_log=None, review=None, chunk_size=None, chunk_wall_seconds=None):
    # Verify every shared dependency BEFORE importing its code. assemble() is
    # inert: old generation.py already exists and must not be materialized.
    for rel, pin in k.PINS.items():
        require(sha((ROOT / rel).read_bytes()) == pin, 'Frozen reference changed: ' + rel)
    old = k.load('build')
    previous, config, _ = old.assemble()
    payload = {name: raw for name, raw in previous.items() if name.startswith(('accepted/', 'accepted_v4_tools/', 'environment/'))}
    for name in ('controller', 'public_model', 'checkpoint', 'build'):
        rel = k.PREFIX + name + '.py'
        payload[rel] = (ROOT / rel).read_bytes()
    raw_inputs = (ROOT / 'configs/local_lfm_calibration/inputs.jsonl').read_bytes()
    require(sha(raw_inputs) == k.INPUT_SHA, 'Original input bytes differ')
    rows = [json.loads(line) for line in raw_inputs.decode().splitlines()]
    require(len(rows) == 120 and len({r['prompt_id'] for r in rows}) == 120 and len({r['task_id'] for r in rows}) == 20, '120 unique inputs/20 tasks required')
    for task in {r['task_id'] for r in rows}:
        require({(r['condition'], r['wording']) for r in rows if r['task_id'] == task} == {(c,w) for c in ('N','P','R') for w in ('A','B')}, 'Six fixed wordings per task required')
    config.update(expected_tasks=20, expected_prompts=120, inputs_sha256=k.INPUT_SHA,
                  adapter_source_root=k.RUNTIME.as_posix() + '/accepted',
                  adapter_source_manifest=k.RUNTIME.as_posix() + '/accepted_v4_tools/source_map.json')
    payload[k.CONFIG] = data(config); payload[k.INPUTS] = raw_inputs
    require(sha((HERE / 'generation.py').read_bytes()) == k.GEN_SHA, 'Generator changed')
    for path in sorted(HERE.iterdir()):
        if path.is_file() and path.suffix in ('.py', '.md', '.json'):
            payload['tools/lfm_colab_pilot_v1/' + path.name] = path.read_bytes()
    enabled = experiment_id is not None
    registration = b'# UNREGISTERED. Software candidate only; no execution.\n'
    policy = {'candidate_chunk_size': 5, 'chunk_size': None, 'chunk_wall_seconds': None,
              'ack_wait_seconds': 600, 'live_gate_seconds': 900}
    acceptance = None
    if enabled:
        require(re.fullmatch(r'EXP-\d{4}', experiment_id or '') and int(experiment_id[4:]) > 124, 'New experiment required; old EXP cannot be reused')
        require(re.fullmatch(r'SETUP-\d{4}', setup_id or ''), 'Canonical SETUP required')
        require(type(chunk_size) is int and 1 <= chunk_size <= 120 and type(chunk_wall_seconds) is int and chunk_wall_seconds > 0, 'Freeze chunk and wall ceiling in future EXP')
        require(review is not None, 'Independent review required before binding')
        acceptance = json.loads(Path(review).read_text(encoding='utf-8'))
        require(acceptance.get('protocol_id') == k.PROTOCOL and acceptance.get('accepted') is True
                and acceptance.get('independent') is True and acceptance.get('source_hashes') == source_identity(), 'Independent source acceptance differs')
        require(registration_log is not None and Path(registration_log).resolve()==CANONICAL_LOG.resolve(), 'Only coordinator canonical log can bind a launch')
        text = Path(registration_log).read_text(encoding='utf-8')
        setup, exp = k.validate_registration(text, experiment_id, setup_id,
            config_sha256=sha(payload[k.CONFIG]), inputs_sha256=k.INPUT_SHA,
            review_sha256=sha(data(acceptance)), chunk_size=chunk_size,
            chunk_wall_seconds=chunk_wall_seconds)
        registration = (setup + '\n' + exp).encode()
        policy.update(chunk_size=chunk_size, chunk_wall_seconds=chunk_wall_seconds)
    else:
        require(all(v is None for v in (setup_id, registration_log, review, chunk_size, chunk_wall_seconds)), 'UNREGISTERED build cannot adopt execution options')
    payload['docs/research_log.md'] = registration
    payload['independent_acceptance.json'] = data(acceptance)
    contract = json.loads(previous['probe_contract.json']); contract.update(protocol_id=k.PROTOCOL, prompt_ids=[r['prompt_id'] for r in rows])
    payload['probe_contract.json'] = data(contract)
    plan = {'schema_version': 1, 'protocol_id': k.PROTOCOL, 'execution_enabled': enabled, 'experiment_id': experiment_id,
            'setup_id': setup_id, 'runtime_root': k.RUNTIME.as_posix(), 'max_inputs':120, 'prompt_ids':[r['prompt_id'] for r in rows],
            'config_sha256':sha(payload[k.CONFIG]), 'inputs_sha256':k.INPUT_SHA, 'registration_sha256':sha(registration),
            'independent_review_sha256':sha(payload['independent_acceptance.json']), 'policy':policy,
            'checkpoint_policy':'cumulative-files-download-pc-verified-exact-json-ack', 'cross_vm_resume':False}
    payload['registered_plan.json'] = data(plan)
    payload['bundle_manifest.json'] = data({'schema_version':1, 'protocol_id':k.PROTOCOL, 'execution_enabled':enabled,
        'members':{n:{'sha256':sha(raw),'bytes':len(raw)} for n,raw in sorted(payload.items())}})
    return payload, config, plan


def build(**options):
    from notebook_template import notebook
    payload, _, plan = assemble(**options)
    OUT.mkdir(parents=True, exist_ok=True)
    label = plan['experiment_id'] or 'UNREGISTERED'
    target = OUT / (label + '_launch.zip')
    note = ROOT / 'notebooks/lfm_colab_pilot_v1.ipynb'
    if note.exists():
        require(json.loads(note.read_text(encoding='utf-8'))['metadata'].get('execution_enabled') is not True, 'Bound notebook already exists; preserve immutable launch artifacts')
    if plan['execution_enabled']:
        require(not target.exists() and not (OUT/(label+'_build_receipt.json')).exists(), 'Bound launch already exists; no overwrite')
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name,raw in sorted(payload.items()):
            info=zipfile.ZipInfo(name,(2026,11,5,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; info.create_system=3; info.external_attr=0o100644<<16
            z.writestr(info,raw)
    note.write_bytes(data(notebook(target.name,sha(target.read_bytes()),plan)))
    for name in (k.CONFIG,k.INPUTS,'registered_plan.json'):
        (OUT/Path(name).name).write_bytes(payload[name])
    receipt={'archive':str(target.relative_to(ROOT)), 'archive_sha256':sha(target.read_bytes()),'archive_bytes':target.stat().st_size,
             'notebook_sha256':sha(note.read_bytes()),'source_hashes':source_identity(),'plan':plan,'member_count':len(payload)}
    (OUT/(label+'_build_receipt.json')).write_bytes(data(receipt))
    (OUT/'source_hashes.json').write_bytes(data(source_identity()))
    print(json.dumps(receipt,indent=2)); return receipt


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('experiment-id','setup-id'): p.add_argument('--'+name)
    for name in ('registration-log','review'): p.add_argument('--'+name,type=Path)
    for name in ('chunk-size','chunk-wall-seconds'): p.add_argument('--'+name,type=int)
    build(**vars(p.parse_args()))
