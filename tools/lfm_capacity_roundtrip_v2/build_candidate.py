"""Offline create-only candidate builder for SETUP-0072 (new-file capacity return v2)."""
import argparse
import ast
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE_DIR = ROOT / 'tools/lfm_drive_recovery_v1'
PREP_DIR = ROOT / 'outputs/coordination/lfm_drive_recovery_cpu/SETUP-0052/preparation'

UNTOUCHED_HELPERS = {
    'case_runtime.py': '31e816dd859429f22d8e2dc090e1ae0e3e1e003d21b21f21b545401c52fe8577',
    'guard_probe.py': 'c9a14905ea9335a4378981979b061c53ce9ceb32e17946303642e97f70b193eb',
    'capacity_local.py': '8d201e150df99c82068017d02c824b14c80bd4c9f64e0b72e3a05d0f364a07d1',
}
BUILD_NOTEBOOKS_SHA = 'a6346b353b5d767954c47d2d9f0e26c930ff6a5ed48f0c5bf7ee5953c3821ae8'
CORE19_PINS = {
    'README.md': '297325d85577402cdf42dcffe337778934c5311491d8397e91ad0a09b21934e6',
    'api.py': 'd5cf5c6df59842bef24f49ce2986a621fbf42cf9316c5dd53629e4e172b2074e',
    'api_worker.py': 'ae0eda41b3739e14fab15c947c4adc039ce6095b288fc244ef309ade1ed914be',
    'build.py': 'dabc7054a9deecee87eb0cfcd8ae728cc884c5c97d1c95cedebd6726dfd04b72',
    'child.py': 'abf9f357727762cc8f2af7194997477486f5fa6a536fc884c9da7bb3db12be30',
    'common.py': '24d421c3ce413c9a5902722e5aea0a785e78fafd114a8333a83e1d677b5488f8',
    'controller.py': '94f6f0b12d5c94685ca545ffbf81b8a0ce578737818aec939ad96b7d95766963',
    'frozen.py': '6c5a65fe2b135de4e3197457388815f62dfcc91a31a8780d8d2a146fbfdcded3',
    'frozen_reference.json': 'c5c389d1303232ff1bcb3a72d9708d0caad5118627f173e9212bf44fcd515225',
    'guard.py': '3ff373a1e6cd9bc0f7f42f8cc3cba2f0a301d9a74cd0bb1ec6d589c0d7559a28',
    'host.py': '257ceaba5ee93f1ea7f8b4a5647f2c2955d2783f6597d5591b656dc83cedbada',
    'kernel_shutdown.py': '868b811a3682d11e844fd0898d74edbb1782d1371687cbafd49821e013f1ecef',
    'notebook_auth.py': '9b26792b975a931a1ff99ed8069642e9b3a95c31747396b7a30d857927af1109',
    'notebook_template.py': 'b9c2297167b0e7c2c70f2c7107140b484fe647a383df99c799cd94a7d67acd40',
    'processes.py': '9da177c268aa673c782c834ffbe5c8a1b50a6489d702a86e21cd5d8a926f6358',
    'state.py': '5444b9ac694aff53b469c593d45214060a0de793de28f978028690641a394a23',
    'test_recovery.py': 'f72ec4740c11a5dd1a13649fb500f3dc5cc7f1d0edd9352c2b21adc7fab63930',
    'unassign.py': '29a1e96128e0a785785c68d0134253aad1902b401114cdcb5440872793d03fb5',
    'verify.py': '0c877be23e46b11e258699c0ec270b5577f3aa59684647a09da7eb9361e26a16',
}


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')


def pretty_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def require(ok, code):
    if not ok:
        raise ValueError(code)


def _deterministic_zip_sha(payload):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, raw in sorted(payload.items()):
            info = zipfile.ZipInfo(name, (2026, 11, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw)
    return sha(buf.getvalue())


def _assert_notebook_disabled(note):
    require(note.get('nbformat') == 4, 'invalid_nbformat')
    require(note.get('metadata', {}).get('execution_enabled') is False, 'enabled_notebook_refused')
    for cell in note.get('cells', []):
        if cell.get('cell_type') != 'code':
            continue
        require(
            cell.get('execution_count') is None
            and cell.get('outputs') == []
            and 'executionInfo' not in cell.get('metadata', {}),
            'executed_notebook_refused',
        )
        source = ''.join(cell['source'])
        compile(source, '<candidate-notebook-cell>', 'exec')
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith('DO_') for t in node.targets):
                require(isinstance(node.value, ast.Constant) and node.value.value is False, 'enabled_DO_refused')


def build_candidate_payload():
    core_actual = {
        p.name: sha(p.read_bytes())
        for p in sorted(CORE_DIR.iterdir())
        if p.is_file() and p.suffix in ('.py', '.json', '.md')
    }
    require(core_actual == CORE19_PINS, 'core19_pin_differs')
    require(sha((PREP_DIR / 'build_notebooks.py').read_bytes()) == BUILD_NOTEBOOKS_SHA, 'build_notebooks_pin_differs')

    helper_blobs = {}
    for name, expected_sha in UNTOUCHED_HELPERS.items():
        blob = (PREP_DIR / name).read_bytes()
        require(sha(blob) == expected_sha, 'untouched_helper_pin_differs:' + name)
        helper_blobs[name] = blob
    for name in ('capacity_driver.py', 'capacity_worker.py'):
        helper_blobs[name] = (HERE / name).read_bytes()
    helper_hashes = {name: sha(blob) for name, blob in sorted(helper_blobs.items())}

    added_paths = [str(CORE_DIR), str(PREP_DIR)]
    saved_modules = {k: sys.modules.get(k) for k in ('common', 'build', 'notebook_template', 'case_runtime', 'build_notebooks')}
    for path_str in added_paths:
        if path_str not in sys.path:
            sys.path.insert(0, path_str)
    try:
        import build
        from notebook_template import notebook
        import build_notebooks

        require(build.source_identity() == CORE19_PINS, 'build_source_identity_differs')
        payload, plan = build.assemble(mode='cpu_fixture')
        archive_sha = _deterministic_zip_sha(payload)
        base = notebook('UNREGISTERED_cpu_gate_launch.zip', archive_sha, plan)
        note = copy.deepcopy(build_notebooks.case_notebook(base, 'capacity', helper_hashes))
    finally:
        for path_str in added_paths:
            if path_str in sys.path:
                sys.path.remove(path_str)
        for key, prev in saved_modules.items():
            if prev is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = prev

    note['metadata']['capacity_return_ownership_revision'] = 'SETUP-0072'
    note['metadata']['capacity_protocol_id'] = 'lfm_capacity_roundtrip_v2'
    _assert_notebook_disabled(note)

    release = {
        'attempt': 'UNREGISTERED',
        'case_kind': 'capacity',
        'case_registered': False,
        'case_setup_id': 'UNREGISTERED',
        'control_profile_sha256': None,
        'expected_gpu_attached_storage_only': False,
        'file_map_sha256': None,
        'helper_hashes': helper_hashes,
        'helpers_review_accepted': False,
        'launch': '/content/UNREGISTERED_cpu_gate_launch.zip',
        'launch_sha256': archive_sha,
        'parent_setup_id': 'SETUP-0065',
        'preparation_revision_setup_id': 'SETUP-0072',
        'protocol_id': 'lfm_capacity_roundtrip_v2',
        'root': '/content/lfm_drive_recovery',
        'root_released': False,
        'source_hashes': CORE19_PINS,
        'source_review_accepted': False,
    }

    files = {
        'UNREGISTERED_capacity.ipynb': canonical_bytes(note),
        'UNREGISTERED_capacity_release.json': pretty_bytes(release),
    }
    for name, blob in sorted(helper_blobs.items()):
        files['helpers/' + name] = blob

    manifest = {
        'schema_version': 1,
        'setup_id': 'SETUP-0072',
        'protocol_id': 'lfm_capacity_roundtrip_v2',
        'parent_setup_id': 'SETUP-0065',
        'execution_authorized': False,
        'helper_hashes': helper_hashes,
        'core_source_hashes': CORE19_PINS,
        'members': {rel: {'bytes': len(blob), 'sha256': sha(blob)} for rel, blob in sorted(files.items())},
    }
    files['manifest.json'] = pretty_bytes(manifest)
    return files, manifest


def write_candidate(output_dir):
    out = Path(output_dir)
    require(not out.exists() and not out.is_symlink(), 'fresh_candidate_output_required')
    files, manifest = build_candidate_payload()
    for rel, blob in sorted(files.items()):
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(blob)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--output',
        type=Path,
        default=ROOT / 'outputs/harness_review/LFM_DRIVE_RECOVERY_V1/capacity_return_ownership_revision/owner/candidate',
    )
    args = parser.parse_args()
    receipt = write_candidate(args.output)
    print(json.dumps({'manifest_sha256': sha((args.output / 'manifest.json').read_bytes()), 'execution_authorized': False, 'helpers': receipt['helper_hashes']}, sort_keys=True))
