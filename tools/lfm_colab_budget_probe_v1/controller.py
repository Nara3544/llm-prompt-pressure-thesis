"""Bounded, explicitly registered Linux Colab probe; import performs no action.

The byte-identical budget-v2 generator writes its journals directly to Drive.
No generated program is executed here. Windows results are never resumed here.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
import zipfile

RUNTIME_ROOT = Path('/content/lfm_budget_probe')
PYTHON = Path('/content/lfm-venv-tf5150/bin/python')
CACHE = Path('/content/lfm_hf_tf5150')
REVISION = '40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd'
CONFIG = 'configs/colab/lfm_budget_probe_v1/config.json'
INPUTS = 'configs/colab/lfm_budget_probe_v1/inputs.jsonl'
PROMPTS = ['HumanEval/152/N/A', 'Mbpp/581/N/A']


def require(ok, message):
    if not ok: raise ValueError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): result.update(block)
    return result.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def now(): return datetime.now(timezone.utc).isoformat()


def save(path, value, *, replace=False):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    data = value if isinstance(value, bytes) else (canonical(value) + '\n').encode()
    if not replace: require(not path.exists(), 'Existing artifact; no automatic retry: ' + str(path))
    temporary = path.with_name(path.name + '.write-' + str(os.getpid()))
    require(not temporary.exists(), 'Orphan temporary evidence; stop')
    with temporary.open('xb') as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    if not replace: require(not path.exists(), 'Destination appeared during write')
    os.replace(temporary, path)
    require(path.read_bytes() == data, 'Durable write/readback differs: ' + str(path))


def safe_relative(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name, 'Unsafe bundle path')
    part = PurePosixPath(name)
    require(not part.is_absolute() and all(x not in ('', '.', '..') for x in name.split('/')), 'Unsafe bundle path')
    return part


def verify_bundle(root):
    root = Path(root).resolve(); manifest = read(root / 'bundle_manifest.json')
    for name, info in manifest['members'].items():
        safe_relative(name); path = root / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == info['bytes'] and sha(path) == info['sha256'], 'Bundle member differs: ' + name)
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    require(actual == set(manifest['members']) | {'bundle_manifest.json'}, 'Unregistered file in runtime source root')
    expected_dirs = {str(parent) for name in actual for parent in PurePosixPath(name).parents if str(parent) != '.'}
    require({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_dir()} == expected_dirs, 'Unregistered directory in runtime source root')
    require(not any(p.is_symlink() for p in root.rglob('*')), 'Symlink in source tree')
    return manifest


def validate_plan(root, experiment_id):
    manifest = verify_bundle(root); plan = read(Path(root) / 'registered_plan.json')
    require(plan['execution_enabled'] is True and re.fullmatch(r'EXP-\d{4}', experiment_id or ''), 'UNREGISTERED preparation; execution is disabled')
    require(plan['experiment_id'] == experiment_id and plan['protocol_id'] == 'lfm_colab_budget_probe_v1', 'Wrong probe identity')
    require(re.fullmatch(r'SETUP-\d{4}', plan.get('setup_id') or ''), 'Registered environment setup required')
    config = read(Path(root) / CONFIG)
    require(config['expected_tasks'] == config['expected_prompts'] == 2 and config['generation'] == {'do_sample': False, 'seed': 0, 'max_new_tokens': 6144}, 'Probe cardinality/budget changed')
    require(config['model']['context_limit'] == 8192 and config['model']['revision'] == config['model']['tokenizer_revision'] == REVISION and config['model']['dtype'] == 'bfloat16' and config['model']['quantization'] == 'none' and config['model']['thinking'] == 'enabled', 'Fixed model contract changed')
    rows = [json.loads(x) for x in (Path(root) / INPUTS).read_text(encoding='utf-8').splitlines()]
    require([x['prompt_id'] for x in rows] == PROMPTS and all(x['condition'] == 'N' and x['wording'] == 'A' for x in rows), 'Probe must contain only the two fixed neutral prompts')
    require(plan['config_sha256'] == sha(Path(root) / CONFIG) and plan['inputs_sha256'] == config['inputs_sha256'] == sha(Path(root) / INPUTS), 'Plan/input/config hashes differ')
    text = (Path(root) / 'docs/research_log.md').read_text(encoding='utf-8')
    require(sha(Path(root) / 'docs/research_log.md') == plan['registration_sha256'], 'Registration snapshot differs')
    require('### ' + plan['setup_id'] in text, 'Registered setup snapshot absent')
    require('### ' + experiment_id in text and 'calibration_config_sha256: ' + plan['config_sha256'] in text and 'calibration_inputs_sha256: ' + plan['inputs_sha256'] in text and 'generation.py' in text, 'Canonical registration markers absent')
    require(plan['runtime_root'] == RUNTIME_ROOT.as_posix(), 'Runtime root differs')
    return plan, config, manifest


def gpu_allowed(name):
    return bool(re.fullmatch(r'(?:NVIDIA\s+)?(?:A100(?:[- ].*)?|L4)', name.strip()))


def envvars():
    return {**os.environ, 'HF_HOME': str(CACHE), 'HF_HUB_CACHE': str(CACHE / 'hub'),
            'HF_MODULES_CACHE': str(CACHE / 'modules'), 'HF_HUB_OFFLINE': '1',
            'TRANSFORMERS_OFFLINE': '1', 'PYTHONDONTWRITEBYTECODE': '1',
            'TOKENIZERS_PARALLELISM': 'false', 'PYTHONUTF8': '1'}


def invoke(side, label, argv, timeout, *, gpu_samples=False):
    save(side / (label + '.started.json'), {'at': now(), 'argv': [str(x) for x in argv], 'timeout_seconds': timeout})
    child = None; started = time.monotonic(); error = None
    try:
        with (side / (label + '.stdout.txt')).open('x', encoding='utf-8') as out, (side / (label + '.stderr.txt')).open('x', encoding='utf-8') as err:
            try:
                child = subprocess.Popen([str(x) for x in argv], cwd=RUNTIME_ROOT, env=envvars(), stdout=out, stderr=err, start_new_session=True)
                while child.poll() is None:
                    if time.monotonic() - started > timeout: raise TimeoutError('Stage wall limit exceeded')
                    if gpu_samples:
                        try:
                            sample = subprocess.run(['nvidia-smi', '--query-gpu=timestamp,name,memory.used,memory.free,utilization.gpu', '--format=csv,noheader'], text=True, capture_output=True, timeout=5)
                            record = {'at': now(), 'returncode': sample.returncode, 'stdout': sample.stdout, 'stderr': sample.stderr}
                        except (OSError, subprocess.TimeoutExpired) as exc:
                            record = {'at': now(), 'sample_error': repr(exc)}
                        with (side / 'resource_samples.jsonl').open('a', encoding='utf-8') as stream:
                            stream.write(canonical(record) + '\n'); stream.flush(); os.fsync(stream.fileno())
                    time.sleep(2)
                require(child.returncode == 0, 'Child failed: ' + label)
            finally:
                out.flush(); os.fsync(out.fileno()); err.flush(); os.fsync(err.fileno())
    except BaseException as exc:
        error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        if child is not None and child.poll() is None:
            for sig, grace in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
                if child.poll() is not None: break
                try: os.killpg(child.pid, sig); child.wait(timeout=grace)
                except (OSError, subprocess.TimeoutExpired): pass
        raise
    finally:
        save(side / (label + '.result.json'), {'at': now(), 'returncode': child.poll() if child else None,
              'runtime_seconds': time.monotonic() - started, 'error': error,
              'child_still_running': child is not None and child.poll() is None})


def ensure_context(args):
    require(Path(args.root).resolve() == RUNTIME_ROOT and platform.system() == 'Linux' and platform.machine() == 'x86_64', 'Only fixed Linux Colab runtime is allowed')
    plan, config, manifest = validate_plan(args.root, args.experiment_id)
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}', args.attempt) and not args.attempt.startswith('REPLACE'), 'Set one fresh attempt label')
    drive = Path(args.drive_root).resolve()
    require(Path('/content/drive').is_mount() and drive.is_relative_to(Path('/content/drive/MyDrive')) and drive.is_dir(), 'Authenticated existing MyDrive root required')
    require(drive == Path(plan['durable_root']).resolve(), 'Bound Drive destination differs')
    base = drive / 'launches' / args.experiment_id
    side = base / args.attempt
    output = drive / 'experiments' / args.experiment_id
    if args.action == 'preflight':
        require(not side.exists() and not output.exists(), 'Fresh attempt and experiment output required')
        base.mkdir(parents=True, exist_ok=True)
        lock = base / '.execution.lock'
        with lock.open('x', encoding='utf-8') as stream:
            stream.write(canonical({'attempt': args.attempt, 'experiment_id': args.experiment_id, 'at': now()})); stream.flush(); os.fsync(stream.fileno())
        side.mkdir()
        save(side / 'bound_plan.json', plan)
    else:
        require(side.is_dir() and read(base / '.execution.lock')['attempt'] == args.attempt and read(side / 'bound_plan.json') == plan, 'No matching prepared attempt; no orphan adoption')
    return plan, config, side, output


def host_preflight(root, side, config):
    expected = read(root / 'environment/frozen/environment_identity.json')
    require(sys.version == expected['python'], 'Colab Python build differs from accepted Linux wheel lock')
    import importlib.metadata as metadata
    require(sys.prefix == sys.base_prefix and metadata.version('pip') == '26.2.2', 'Unchanged Colab base Python/pip26.2.2 required')
    sample = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.free,memory.total,driver_version', '--format=csv,noheader,nounits'], text=True, capture_output=True, timeout=15)
    require(sample.returncode == 0 and len(sample.stdout.strip().splitlines()) == 1, 'Exactly one NVIDIA GPU required')
    name = sample.stdout.split(',', 1)[0].strip(); require(gpu_allowed(name), 'Only A100 family or L4 is adopted')
    compute = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader'], text=True, capture_output=True, timeout=15)
    require(compute.returncode == 0 and not compute.stdout.strip(), 'Existing compute process; stop')
    free = shutil.disk_usage('/content').free
    require(free >= 15 * 1024**3, 'Less than 15GiB runtime disk before environment/model staging')
    save(side / 'host_preflight.json', {'at': now(), 'python': sys.version, 'platform': platform.platform(),
         'cpu': platform.processor(), 'logical_cpu_count': os.cpu_count(), 'gpu_query': sample.stdout,
         'gpu_allowed': ['A100 family', 'L4'], 'disk_free_bytes': free, 'model_or_tokenizer_loaded': False})


def packages(py):
    code = "import importlib.metadata as m,json,re,sys;print(json.dumps({'python':sys.version,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'transformers_path':str(m.distribution('transformers').locate_file('transformers')),'packages':{re.sub('[-_.]+','-',d.metadata['Name']).lower():d.version for d in m.distributions()}}))"
    return json.loads(subprocess.check_output([str(py), '-I', '-B', '-c', code], text=True, timeout=30, env=envvars()))


def verify_packages(state, config, expected_python):
    expected = {re.sub('[-_.]+', '-', k).lower(): v for k, v in config['model']['package_versions'].items()}
    require(len(expected) == 55 and state['packages'] == expected and state['python'] == expected_python,
            'Exact accepted Linux55 package set/Python differs')
    require(state['prefix'] == str(PYTHON.parent.parent) and state['prefix'] != state['base_prefix'], 'Private interpreter isolation differs')


def environment(root, side, config):
    require((side / 'host_preflight.json').is_file(), 'Run host preflight first')
    env = side / 'environment'; env.mkdir(exist_ok=False)
    for path in (root / 'environment/frozen').iterdir():
        if path.is_file(): save(env / path.name, path.read_bytes())
    if not PYTHON.exists():
        require(not PYTHON.parent.parent.exists(), 'Partial private environment exists; no overwrite/retry')
        helper = root / 'environment/helper/lfm_setup.py'
        code = 'import runpy;from pathlib import Path;m=runpy.run_path(' + repr(str(helper)) + ');m["install"](Path(' + repr(str(env)) + '))'
        invoke(side, 'fixed_environment_install', [sys.executable, '-B', '-c', code], 900)
    state = packages(PYTHON)
    verify_packages(state, config, read(env / 'environment_identity.json')['python'])
    require('include-system-site-packages = false' in (PYTHON.parent.parent / 'pyvenv.cfg').read_text(), 'System packages exposed')
    save(side / 'environment_verified.json', {'at': now(), 'state': state, 'existing_or_restored': True})


def copy_models(root, drive, side):
    acquisition = read(root / 'environment/frozen/model_acquisition.json')
    require(acquisition['revision'] == REVISION and len(acquisition['verified_files']) == 12, 'Accepted model inventory differs')
    durable = drive / 'models' / REVISION
    local = CACHE / 'hub/models--LiquidAI--LFM3-1.7B/snapshots' / REVISION
    local.mkdir(parents=True, exist_ok=True); records = {}
    for name, info in acquisition['verified_files'].items():
        safe_relative(name); src, dst = durable / name, local / name
        require(src.is_file() and src.stat().st_size == info['size'] and sha(src) == info['sha256'], 'Existing Drive model cache differs/missing: ' + name)
        if not dst.exists():
            shutil.copy2(src, dst)
        require(dst.is_file() and dst.stat().st_size == info['size'] and sha(dst) == info['sha256'], 'Runtime cache differs; no automatic replacement: ' + name)
        records[name] = {'durable': str(src), 'cached': str(dst), 'bytes': info['size'], 'sha256': info['sha256']}
    save(side / 'model_copy_verified.json', records)
    return local


def live_preflight(root, drive, side, config):
    require((side / 'environment_verified.json').is_file(), 'Verify fixed environment first')
    state = packages(PYTHON)
    verify_packages(state, config, read(root / 'environment/frozen/environment_identity.json')['python'])
    model = copy_models(root, drive, side)
    invoke(side, 'fixed_wheel_verification', [sys.executable, '-B', root / 'accepted_v4_tools/wheel_verifier.py',
           '--folder', root / 'accepted_v4_tools', '--output', side / 'wheel'], 90)
    expected = read(root / 'probe_contract.json')['native_sources']; observed = {}
    require(len(expected) == 7, 'Seven native sources required')
    for name, pin in expected.items():
        path = Path(state['transformers_path']) / name if name in {'cache_utils.py', 'configuration_utils.py', 'modeling_rope_utils.py'} else model / name
        require(sha(path) == pin, 'Installed native source differs: ' + name)
        observed[name] = {'path': str(path), 'sha256': pin}
    save(side / 'live_seven_sources.json', observed)
    helper = root / 'environment/helper/lfm_setup.py'
    code = 'import runpy;from pathlib import Path;m=runpy.run_path(' + repr(str(helper)) + ');m["preflight"](Path(' + repr(str(side / 'environment')) + '))'
    invoke(side, 'native_gpu_preflight', [PYTHON, '-B', '-c', code], 120)
    check = read(side / 'environment/preflight.json')
    require(check['native_bf16_supported'] is True and check['native_import_contract_entries_verified'] == 21 and gpu_allowed(check['gpu']), 'Fresh native BF16/API/GPU contract differs')
    compute = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader'], text=True, capture_output=True, timeout=15)
    require(compute.returncode == 0 and not compute.stdout.strip(), 'Compute process still present after preflight; stop')
    save(side / 'gpu_processes_before_probe.txt', compute.stdout.encode())
    save(side / 'live_verified.json', {'at': now(), 'epoch': time.time(), 'gpu': check['gpu'], 'native_bf16': True,
         'config_sha256': sha(root / CONFIG), 'input_sha256': sha(root / INPUTS), 'packages': 55, 'model_files': 12,
         'native_sources': 7, 'inference_executed': False})


def probe(root, side, output, config, plan):
    live = read(side / 'live_verified.json')
    require(0 <= time.time() - live['epoch'] <= 900, 'Fresh live gate expired; stop, no automatic rerun')
    require(not output.exists(), 'Probe output exists; no automatic adoption or cross-runtime resume')
    require(live['config_sha256'] == sha(root / CONFIG) and live['input_sha256'] == sha(root / INPUTS), 'Live identity changed')
    argv = [PYTHON, '-B', '-X', 'utf8', root / 'tools/lfm_colab_budget_probe_v1/generation.py',
            '--config', root / CONFIG, '--inputs', root / INPUTS, '--output-dir', output,
            '--experiment-id', plan['experiment_id'], '--research-log', root / 'docs/research_log.md', '--run']
    invoke(side, 'probe', argv, 1800, gpu_samples=True)
    require(read(output / 'status.json')['status'] == 'completed', 'Probe did not complete')


def flush(root, side, output, drive, plan):
    require((side / 'probe.result.json').is_file() and not read(side / 'probe.result.json')['child_still_running'], 'Probe child state not safely ended')
    status = read(output / 'status.json') if (output / 'status.json').is_file() else {'status': 'not_started'}
    # Reading saved NPY files in a private interpreter is not model inference.
    if status.get('status') == 'completed':
        invoke(side, 'saved_artifact_readback', [PYTHON, '-B', root / 'tools/lfm_colab_budget_probe_v1/artifact_readback.py',
               '--output', output, '--inputs', root / INPUTS], 90)
    inventory = {}
    for base, label in ((output, 'experiment'), (side, 'launch')):
        if not base.exists(): continue
        for path in sorted(base.rglob('*')):
            require(not path.is_symlink(), 'Recovery symlink refused')
            if path.is_file():
                name = label + '/' + path.relative_to(base).as_posix()
                inventory[name] = {'sha256': sha(path), 'bytes': path.stat().st_size, 'path': str(path)}
    recovery = drive / 'recoveries' / plan['experiment_id'] / (side.name + '.zip')
    require(not recovery.exists(), 'Recovery archive exists; no overwrite')
    recovery.parent.mkdir(parents=True, exist_ok=True)
    local = Path('/content') / ('probe-recovery-' + plan['experiment_id'] + '-' + side.name + '.zip')
    require(not local.exists(), 'Local recovery archive already exists')
    with zipfile.ZipFile(local, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, info in inventory.items(): archive.write(info['path'], name)
        archive.writestr('recovery_inventory.json', canonical(inventory))
    temporary = recovery.with_suffix('.zip.pending')
    require(not temporary.exists(), 'Orphan recovery copy exists')
    with local.open('rb') as src, temporary.open('xb') as dst:
        shutil.copyfileobj(src, dst); dst.flush(); os.fsync(dst.fileno())
    require(sha(temporary) == sha(local), 'Drive recovery readback differs')
    os.replace(temporary, recovery)
    save(side / 'flush_receipt.json', {'at': now(), 'experiment_status': status.get('status'),
         'technical_probe_complete': status.get('status') == 'completed', 'file_count': len(inventory),
         'archive': str(recovery), 'sha256': sha(recovery), 'archive_bytes': recovery.stat().st_size,
         'recovery_inventory_sha256': digest(inventory), 'gpu_shutdown_verified': False,
         'excluded_from_archive': ['launch/flush_receipt.json', 'launch/flush.action_result.json', 'Notebook output and session shutdown confirmation']})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['preflight', 'environment', 'live', 'probe', 'flush'])
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--drive-root', type=Path, required=True)
    parser.add_argument('--experiment-id', required=True)
    parser.add_argument('--attempt', required=True)
    args = parser.parse_args()
    side = None
    try:
        plan, config, side, output = ensure_context(args)
        root = Path(args.root)
        save(side / (args.action + '.action_started.json'), {'at': now(), 'action': args.action})
        if args.action == 'preflight': host_preflight(root, side, config)
        elif args.action == 'environment': environment(root, side, config)
        elif args.action == 'live': live_preflight(root, Path(args.drive_root), side, config)
        elif args.action == 'probe': probe(root, side, output, config, plan)
        else: flush(root, side, output, Path(args.drive_root), plan)
        save(side / (args.action + '.action_result.json'), {'at': now(), 'status': 'completed'})
        print(canonical({'action': args.action, 'status': 'completed', 'sidecar': str(side), 'output': str(output)}))
    except BaseException as exc:
        if side is not None:
            save(side / (args.action + '.action_error.json'), {'at': now(), 'type': type(exc).__name__, 'error': str(exc), 'traceback': traceback.format_exc()})
        raise


if __name__ == '__main__': main()
