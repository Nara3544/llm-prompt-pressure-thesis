"""Fixture-only source packaging; binding requires coordinator-owned log entries.

No network, installation, model import, GPU request, or cloud transfer occurs.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / 'tools/lfm_colab_nomount_probe_v1'
OUT = ROOT / 'configs/colab/lfm_nomount_probe_v1'
RUNTIME = '/content/lfm_nomount_probe'
V4 = ROOT / 'configs/colab/lfm3_accepted_handoff_v4'
REVISION = '40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd'
PROMPTS = ['HumanEval/152/N/A', 'Mbpp/581/N/A']
CONFIG = 'configs/colab/lfm_nomount_probe_v1/config.json'
INPUTS = 'configs/colab/lfm_nomount_probe_v1/inputs.jsonl'
GEN_SHA = 'd5789e325a89fac23ddb50983d157ffe5d2f18486ff0c7dd812a42cd9df0ba63'
V4_SHA = '4801b607f4b3fa969b6caacc60eebb538216e192b202835dcc6339155edd4277'
SOURCE_INPUT_SHA = '65c9390817c399aa99f046a03c57f3eeed1e6be778c0ed8e3c8ed01b86684aaf'


def require(ok, text):
    if not ok: raise ValueError(text)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def data(value): return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def json_read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def source_inputs():
    raw = (ROOT / 'configs/local_lfm_calibration/inputs.jsonl').read_bytes()
    require(sha(raw) == SOURCE_INPUT_SHA, 'Original120 inputs changed')
    rows = [json.loads(line) for line in raw.decode().splitlines()]
    selected = [[r for r in rows if r['prompt_id'] == pid] for pid in PROMPTS]
    require(all(len(items) == 1 for items in selected), 'Missing/duplicate fixed probe prompt')
    return [items[0] for items in selected]


def log_section(text, entry_id):
    match = re.search(r'(?m)^### ' + re.escape(entry_id) + r'\b[^\n]*\n', text)
    require(match is not None, 'Canonical entry missing: ' + entry_id)
    tail = text[match.end():]; next_entry = re.search(r'(?m)^### (?:EXP|SETUP|DEC|DATA)-\d{4}\b', tail)
    return text[match.start():match.end()] + (tail[:next_entry.start()] if next_entry else tail)


def notebook(archive_name, archive_sha, experiment_id=None):
    from notebook_template import notebook as make
    return make(archive_name, archive_sha, experiment_id)


def assemble(experiment_id=None, setup_id=None, registration_log=None):
    raw_gen = (ROOT / 'tools/lfm_local_budget_v2/generation.py').read_bytes()
    require(sha(raw_gen) == GEN_SHA, 'Accepted budget-v2 generation source changed')
    generation_path = TOOLS / 'generation.py'
    if generation_path.exists(): require(generation_path.read_bytes() == raw_gen, 'Probe generation source differs')
    else: generation_path.write_bytes(raw_gen)
    raw_inputs = b''.join((json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n').encode() for row in source_inputs())
    old = json_read(ROOT / 'configs/colab/registered/EXP-0113/lfm3_technical_config.json')
    config = {'schema_version': 1, 'model': copy.deepcopy(old['model']), 'generation': {'do_sample': False, 'seed': 0, 'max_new_tokens': 6144},
              'adapter_source_root': RUNTIME + '/accepted', 'adapter_source_manifest': RUNTIME + '/accepted_v4_tools/source_map.json',
              'adapter_source_manifest_sha256': sha((V4 / 'source_map.json').read_bytes()), 'inputs_sha256': sha(raw_inputs), 'expected_tasks': 2, 'expected_prompts': 2}
    require(len(config['model']['package_versions']) == 55, 'Expected accepted Linux55 pins')
    raw_config = data(config)
    payload = {'tools/lfm_colab_nomount_probe_v1/generation.py': raw_gen, CONFIG: raw_config, INPUTS: raw_inputs}
    for filename in ('controller.py', 'artifact_readback.py', 'build.py', 'notebook_template.py', 'public_model.py', 'checkpoint.py', 'README.md'):
        payload['tools/lfm_colab_nomount_probe_v1/' + filename] = (TOOLS / filename).read_bytes()
    inventory = json_read(V4 / 'handoff_inventory.json')
    for filename, pin in inventory['files'].items():
        raw = (V4 / filename).read_bytes(); require(sha(raw) == pin, 'Accepted v4 inventory changed: ' + filename)
        payload['accepted_v4_tools/' + filename] = raw
    payload['accepted_v4_tools/handoff_inventory.json'] = (V4 / 'handoff_inventory.json').read_bytes()
    archive = V4 / 'lfm3_accepted_96fd0ed6_source_only.zip'
    require(sha(archive.read_bytes()) == V4_SHA, 'Accepted source archive changed')
    with zipfile.ZipFile(archive) as z:
        source_map = json_read(V4 / 'source_map.json')
        for filename, pin in source_map.items():
            raw = z.read(filename); require(sha(raw) == pin, 'Accepted runtime source changed')
            payload['accepted/' + filename] = raw
        prefix = '_handoff/evidence/configs/colab/'
        for name in ('lfm_setup.py', 'lfm3_candidate.json', 'requirements.candidate.txt', 'native_import_contract.json'):
            payload['environment/helper/' + name] = z.read(prefix + 'compat_tf5150/' + name)
        for name in ('environment_identity.json', 'requirements.resolved.lock.txt', 'pip-resolution.json', 'pip-bootstrap.lock.txt', 'model_acquisition.json'):
            payload['environment/frozen/' + name] = z.read(prefix + 'cloud_evidence_20261029/tf5150/' + name)
    native_sources = json_read(V4 / 'acceptance_record.json')['native_evidence_sha256']
    payload['probe_contract.json'] = data({'protocol_id': 'lfm_colab_nomount_probe_v1', 'allowed_gpu': ['A100 family', 'L4'],
               'native_sources': native_sources, 'generation_source_sha256': GEN_SHA, 'accepted_source_count': 8,
               'linux_package_count': 55, 'prompt_ids': PROMPTS, 'local_result_reuse': False, 'generated_code_execution': False})
    registration = '# UNREGISTERED preparation. No environment action or inference authorized.\n'
    enabled = experiment_id is not None
    if enabled:
        require(re.fullmatch(r'EXP-\d{4}', experiment_id) and setup_id and re.fullmatch(r'SETUP-\d{4}', setup_id), 'Explicit new EXP and SETUP required')
        require(experiment_id not in {'EXP-0113', 'EXP-0117', 'EXP-0120', 'EXP-0122'}, 'Old experiment cannot be reused')
        text = Path(registration_log).read_text(encoding='utf-8')
        exp = log_section(text, experiment_id); setup = log_section(text, setup_id)
        for marker in ('calibration_config_sha256: ' + sha(raw_config), 'calibration_inputs_sha256: ' + sha(raw_inputs), 'generation.py'):
            require(marker in exp, 'Canonical planned entry missing marker: ' + marker)
        registration = setup + '\n' + exp
    payload['docs/research_log.md'] = registration.encode()
    plan = {'schema_version': 1, 'protocol_id': 'lfm_colab_nomount_probe_v1', 'execution_enabled': enabled,
            'experiment_id': experiment_id, 'setup_id': setup_id, 'runtime_root': RUNTIME,
            'checkpoint_policy': 'files-sidebar-download-verified-pc-ack-before-next-row',
            'config_sha256': sha(raw_config), 'inputs_sha256': sha(raw_inputs), 'registration_sha256': sha(payload['docs/research_log.md']),
            'max_inputs': 2, 'prompt_ids': PROMPTS}
    payload['registered_plan.json'] = data(plan)
    manifest = {'schema_version': 1, 'protocol_id': 'lfm_colab_nomount_probe_v1', 'execution_enabled': enabled,
                'members': {name: {'sha256': sha(raw), 'bytes': len(raw)} for name, raw in sorted(payload.items())}}
    payload['bundle_manifest.json'] = data(manifest)
    return payload, config, plan


def build(experiment_id=None, setup_id=None, registration_log=None):
    payload, config, plan = assemble(experiment_id, setup_id, registration_log)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'config.json').write_bytes(payload[CONFIG]); (OUT / 'inputs.jsonl').write_bytes(payload[INPUTS])
    label = experiment_id or 'UNREGISTERED'
    target = OUT / (label + '_launch.zip')
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(payload.items()):
            part = PurePosixPath(name); require(not part.is_absolute() and '..' not in part.parts, 'Unsafe payload path')
            info = zipfile.ZipInfo(name, (2026, 11, 4, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3; info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    raw_zip = target.read_bytes(); note = notebook(target.name, sha(raw_zip), experiment_id)
    nbpath = ROOT / 'notebooks/lfm_nomount_probe_v1.ipynb'
    nbpath.write_bytes(data(note))
    receipt = {'archive': target.name, 'archive_sha256': sha(raw_zip), 'archive_bytes': len(raw_zip),
               'notebook_sha256': sha(nbpath.read_bytes()), 'notebook': nbpath.relative_to(ROOT).as_posix(),
               'config_sha256': sha(payload[CONFIG]), 'inputs_sha256': sha(payload[INPUTS]),
               'generation_source_sha256': GEN_SHA, 'member_count': len(payload), 'plan': plan}
    (OUT / (label + '_build_receipt.json')).write_bytes(data(receipt))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment-id'); parser.add_argument('--setup-id'); parser.add_argument('--registration-log', type=Path)
    a = parser.parse_args()
    build(a.experiment_id, a.setup_id, a.registration_log)
