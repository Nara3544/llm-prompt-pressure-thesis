"""Small-file checkpoint archive and local readback/ACK; never executes output code.

The PC verifier requires the coordinator's independently retained launch ZIP,
its SHA256, and the checkpoint SHA256 observed before download. The uploaded
ACK attests actual local byte and saved-vector verification, not a button click.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import zipfile

MAX_ARCHIVE = 64 * 1024 * 1024


def canonical(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
def digest(value): return hashlib.sha256(canonical(value).encode()).hexdigest()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def members(archive):
    names = archive.namelist()
    if len(names) != len(set(names)): raise ValueError('Duplicate archive member')
    if sum(i.file_size for i in archive.infolist()) > MAX_ARCHIVE: raise ValueError('Checkpoint expanded-size limit exceeded')
    for name in names:
        path = PurePosixPath(name); info = archive.getinfo(name)
        if path.is_absolute() or '\\' in name or ':' in name or any(p in ('', '.', '..') for p in name.split('/')) or info.is_dir() or (info.external_attr >> 16) & 0o170000 not in (0, 0o100000):
            raise ValueError('Unsafe archive member')
    return names


def bound_launch(path, expected_sha):
    if sha(path) != expected_sha: raise ValueError('Independently retained launch SHA differs')
    with zipfile.ZipFile(path) as archive:
        names = members(archive); bundle = json.loads(archive.read('bundle_manifest.json'))
        if set(names) != set(bundle['members']) | {'bundle_manifest.json'}: raise ValueError('Launch inventory differs')
        for name, pin in bundle['members'].items():
            raw = archive.read(name)
            if len(raw) != pin['bytes'] or hashlib.sha256(raw).hexdigest() != pin['sha256']: raise ValueError('Launch member differs')
        plan = json.loads(archive.read('registered_plan.json'))
        if plan.get('execution_enabled') is not True or plan.get('protocol_id') != 'lfm_colab_nomount_probe_v1': raise ValueError('Unregistered/wrong launch')
        return plan, bundle, {key: archive.read(key) for key in (
            'registered_plan.json', 'configs/colab/lfm_nomount_probe_v1/config.json',
            'configs/colab/lfm_nomount_probe_v1/inputs.jsonl')}


def make_archive(output, side, destination, *, plan, phase, vm, source_root):
    count = {'first': 1, 'final': 2, 'failure': None}[phase]
    output, side, source_root, destination = map(Path, (output, side, source_root, destination))
    if destination.exists(): raise ValueError('Checkpoint exists; no overwrite')
    manifest = read(output / 'manifest.json') if (output / 'manifest.json').exists() else None
    rows = [json.loads(x) for x in (output / 'results.jsonl').read_text(encoding='utf-8').splitlines()] if (output / 'results.jsonl').exists() else []
    if count is not None and len(rows) != count: raise ValueError('Checkpoint completed-prefix cardinality differs')
    checkpoint = {'schema_version': 1, 'protocol_id': plan['protocol_id'], 'experiment_id': plan['experiment_id'],
         'attempt': side.name, 'phase': phase, 'completed_rows': len(rows), 'vm': vm,
         'config_sha256': plan['config_sha256'], 'inputs_sha256': plan['inputs_sha256'],
         'experiment_manifest_sha256': sha(output / 'manifest.json') if manifest else None,
         'row_seals': {r['prompt_id']: r['result_sha256'] for r in rows},
         'bound_plan_sha256': sha(source_root / 'registered_plan.json'),
         'bundle_manifest_sha256': sha(source_root / 'bundle_manifest.json'),
         'at': datetime.now(timezone.utc).isoformat(), 'durable_copy_confirmed': False,
         'excluded': ['model weights', 'venv', 'this archive receipt', 'later ACK/live/shutdown evidence', 'Notebook outputs']}
    inventory = {}; files = {}
    for base, label in ((output, 'experiment'), (side, 'launch')):
        if not base.exists(): continue
        for path in sorted(base.rglob('*')):
            if path.is_symlink(): raise ValueError('Checkpoint symlink refused')
            if path.is_file(): files[label + '/' + path.relative_to(base).as_posix()] = path.read_bytes()
    for name in ('registered_plan.json', 'configs/colab/lfm_nomount_probe_v1/config.json', 'configs/colab/lfm_nomount_probe_v1/inputs.jsonl'):
        files['bound/' + name] = (source_root / name).read_bytes()
    files['checkpoint_manifest.json'] = (canonical(checkpoint) + '\n').encode()
    if sum(map(len, files.values())) > MAX_ARCHIVE: raise ValueError('Checkpoint artifact-size limit exceeded')
    for name, raw in files.items(): inventory[name] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    files['checkpoint_inventory.json'] = (canonical(inventory) + '\n').encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as stream:
        with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
            for name, raw in sorted(files.items()):
                info = zipfile.ZipInfo(name, (2026, 11, 4, 0, 0, 0)); info.create_system = 3; info.external_attr = 0o100644 << 16; info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, raw)
        stream.flush(); os.fsync(stream.fileno())
    return {'archive': str(destination), 'sha256': sha(destination), 'bytes': destination.stat().st_size,
            'checkpoint': checkpoint, 'inventory_sha256': digest(inventory), 'pc_copy_verified': False}


def verify_local(archive_path, expected_sha, launch_path, launch_sha, dest, experiment_id, attempt, phase):
    if phase not in ('first', 'final'): raise ValueError('Failure archives cannot authorize further generation')
    if sha(archive_path) != expected_sha: raise ValueError('Downloaded checkpoint SHA differs')
    plan, bundle, bound = bound_launch(launch_path, launch_sha)
    if experiment_id != plan['experiment_id']: raise ValueError('Wrong registered experiment')
    dest = Path(dest)
    if dest.exists(): raise ValueError('Local verification destination exists; preserve prior evidence')
    with zipfile.ZipFile(archive_path) as archive:
        names = members(archive); inventory = json.loads(archive.read('checkpoint_inventory.json'))
        if set(names) != set(inventory) | {'checkpoint_inventory.json'}: raise ValueError('Checkpoint inventory set differs')
        for name, pin in inventory.items():
            raw = archive.read(name)
            if len(raw) != pin['bytes'] or hashlib.sha256(raw).hexdigest() != pin['sha256']: raise ValueError('Checkpoint member differs')
        checkpoint = json.loads(archive.read('checkpoint_manifest.json'))
        for name, raw in bound.items():
            if archive.read('bound/' + name) != raw: raise ValueError('Checkpoint differs from independently retained bound launch')
        if checkpoint['bundle_manifest_sha256'] != hashlib.sha256((canonical(bundle) + '\n').encode()).hexdigest():
            # Bundle serialization is pretty-printed by build.py; compare original bytes.
            with zipfile.ZipFile(launch_path) as launch:
                if checkpoint['bundle_manifest_sha256'] != hashlib.sha256(launch.read('bundle_manifest.json')).hexdigest(): raise ValueError('Bound source manifest hash differs')
        if checkpoint['experiment_id'] != experiment_id or checkpoint['attempt'] != attempt or checkpoint['phase'] != phase or checkpoint['completed_rows'] != (1 if phase == 'first' else 2): raise ValueError('Checkpoint identity/phase/cardinality differs')
        if checkpoint['config_sha256'] != plan['config_sha256'] or checkpoint['inputs_sha256'] != plan['inputs_sha256'] or checkpoint['bound_plan_sha256'] != hashlib.sha256(bound['registered_plan.json']).hexdigest(): raise ValueError('Checkpoint plan pins differ')
        dest.mkdir(parents=True)
        for name in names:
            target = dest / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(archive.read(name))
    import artifact_readback
    count = 1 if phase == 'first' else 2
    verification = artifact_readback.validate(dest / 'experiment', dest / 'bound/configs/colab/lfm_nomount_probe_v1/inputs.jsonl', count)
    manifest = read(dest / 'experiment/manifest.json')
    config = json.loads(bound['configs/colab/lfm_nomount_probe_v1/config.json'])
    inputs = [json.loads(x) for x in bound['configs/colab/lfm_nomount_probe_v1/inputs.jsonl'].decode().splitlines()]
    source_pin = bundle['members']['tools/lfm_colab_nomount_probe_v1/generation.py']['sha256']
    if manifest['experiment_id'] != experiment_id or manifest['config'] != config or manifest['input_rows_sha256'] != digest(inputs) or manifest['generation_source_sha256'] != source_pin or sha(dest / 'experiment/manifest.json') != checkpoint['experiment_manifest_sha256']: raise ValueError('Experiment manifest differs from bound pins')
    rows = [json.loads(x) for x in (dest / 'experiment/results.jsonl').read_text(encoding='utf-8').splitlines()]
    if {r['prompt_id']: r['result_sha256'] for r in rows} != checkpoint['row_seals']: raise ValueError('Checkpoint/result row seals differ')
    return {'schema_version': 1, 'protocol_id': plan['protocol_id'], 'experiment_id': experiment_id, 'attempt': attempt,
            'phase': phase, 'checkpoint_sha256': expected_sha, 'local_archive_sha256': sha(archive_path),
            'checkpoint_manifest_sha256': digest(checkpoint), 'inventory_sha256': digest(inventory),
            'experiment_manifest_sha256': checkpoint['experiment_manifest_sha256'], 'row_seals': checkpoint['row_seals'],
            'vm': checkpoint['vm'], 'verification': 'pc_local_archive_bound_launch_and_saved_row_hidden_token_seals_verified',
            'verified_at': datetime.now(timezone.utc).isoformat(), 'local_archive': str(Path(archive_path).resolve()),
            'local_evidence': str(dest.resolve()), 'saved_artifact_readback': verification, 'model_calls': 0,
            'generated_code_execution': False, 'gpu_shutdown_verified': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'launch', 'output', 'ack-output'): p.add_argument('--' + name, required=True, type=Path)
    for name in ('expected-sha256', 'launch-sha256', 'experiment-id', 'attempt'): p.add_argument('--' + name, required=True)
    p.add_argument('--phase', required=True, choices=['first', 'final'])
    p.add_argument('--confirm-local-copy', action='store_true', required=True)
    a = p.parse_args()
    if a.ack_output.exists(): raise ValueError('ACK output exists; preserve prior evidence')
    result = verify_local(a.archive, a.expected_sha256, a.launch, a.launch_sha256, a.output, a.experiment_id, a.attempt, a.phase)
    a.ack_output.parent.mkdir(parents=True, exist_ok=True)
    with a.ack_output.open('x', encoding='utf-8') as f:
        f.write(canonical(result) + '\n'); f.flush(); os.fsync(f.fileno())
    print(canonical(result))
