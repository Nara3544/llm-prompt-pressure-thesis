"""Offline, create-only caller observation for NEW unexecuted research Notebooks."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import textwrap

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = ROOT / 'tools/lfm_drive_recovery_v1/notebook_template.py'
REFERENCE_SHA = 'b9c2297167b0e7c2c70f2c7107140b484fe647a383df99c799cd94a7d67acd40'
PROTOCOL = 'lfm_research_terminal_observation_v1'
RUNTIME_OBSERVER = '/content/lfm_research_terminal_observer_v1.py'


def raw(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def parse(blob):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, 'duplicate_json_key')
            value[key] = item
        return value
    def invalid(unused):
        raise ValueError('nonfinite_json')
    return json.loads(blob, object_pairs_hook=pairs, parse_constant=invalid)


def base_candidate():
    """Only compile the accepted pure Notebook factory, not its runtime cells."""
    blob = REFERENCE.read_bytes()
    require(sha(blob) == REFERENCE_SHA, 'core_notebook_reference_changed')
    node = next(x for x in ast.parse(blob).body if isinstance(x, ast.FunctionDef) and x.name == 'notebook')
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<accepted-pure-notebook-factory>', 'exec'), namespace)
    return namespace['notebook']('UNREGISTERED_launch.zip', '0' * 64,
        {'experiment_id': None, 'mode': 'research', 'execution_enabled': False})


def _source(cell):
    return ''.join(cell['source'])


def _find(note, prefix):
    cells = [c for c in note['cells'] if c['cell_type'] == 'code' and _source(c).startswith(prefix)]
    require(len(cells) == 1, 'Notebook_cell_identity_differs')
    return cells[0]


def apply_notebook(base_blob, *, expected_base_sha256, expected_observer_sha256):
    require(sha(base_blob) == expected_base_sha256, 'base_notebook_pin_differs')
    observer_blob = (HERE / 'observer.py').read_bytes()
    require(sha(observer_blob) == expected_observer_sha256, 'observer_source_pin_differs')
    note = parse(base_blob)
    require(note.get('nbformat') == 4 and note.get('metadata', {}).get('mode') == 'research', 'research_only')
    require('research_terminal_observation' not in note['metadata'], 'already_applied')
    for cell in note['cells']:
        if cell['cell_type'] != 'code':
            continue
        require(cell.get('execution_count') is None and cell.get('outputs') == []
                and 'executionInfo' not in cell.get('metadata', {}), 'executed_Notebook_refused')
        for node in ast.walk(ast.parse(_source(cell))):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith('DO_') for t in node.targets):
                require(isinstance(node.value, ast.Constant) and node.value.value is False, 'enabled_DO_refused')
    params = _find(note, 'from pathlib import Path, PurePosixPath')
    modes = [ast.literal_eval(x.value) for x in ast.parse(_source(params)).body if isinstance(x, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == 'MODE' for t in x.targets)]
    require(modes == ['research'], 'research_mode_constant_differs')
    run = _find(note, 'DO_RUN=False')
    original_run = _source(_find(base_candidate(), 'DO_RUN=False'))
    require(_source(run) == original_run, 'original_DO_RUN_not_exact')
    configuration = {'protocol_id': PROTOCOL, 'base_notebook_sha256': expected_base_sha256,
        'observer_sha256': expected_observer_sha256, 'runtime_observer_path': RUNTIME_OBSERVER,
        'core_notebook_template_sha256': REFERENCE_SHA, 'max_file_bytes': 16384, 'max_envelope_bytes': 65536}
    binding_sha = sha(raw(configuration))
    extra = ('\nTERMINAL_OBSERVER_FILE=Path(' + repr(RUNTIME_OBSERVER) + ')\n'
        + 'TERMINAL_OBSERVER_SHA=' + repr(expected_observer_sha256) + '\n'
        + 'TERMINAL_OBSERVER_BASE_NOTEBOOK_SHA=' + repr(expected_base_sha256) + '\n'
        + 'TERMINAL_OBSERVER_BINDING_SHA=' + repr(binding_sha) + '\n')
    params['source'] = (_source(params) + extra).splitlines(True)
    source = original_run.replace('    try:\n        assert AUTH_READY',
        '    _rto_module=None;_rto_attempt=None;_rto_returncode=None;_rto_wait_returned=False;_rto_error_class=None\n'
        '    try:\n        assert AUTH_READY', 1)
    loader = """        _rto_attempt=auth_plan['attempt']
        try:
            assert not TERMINAL_OBSERVER_FILE.is_symlink() and TERMINAL_OBSERVER_FILE.is_file()
            assert file_sha(TERMINAL_OBSERVER_FILE)==TERMINAL_OBSERVER_SHA
            _rto_spec=importlib.util.spec_from_file_location('lfm_research_terminal_observation_v1',TERMINAL_OBSERVER_FILE)
            _rto_loaded=importlib.util.module_from_spec(_rto_spec);_rto_spec.loader.exec_module(_rto_loaded)
            assert _rto_loaded.PROTOCOL=='lfm_research_terminal_observation_v1'
            _rto_module=_rto_loaded
        except BaseException as _rto_error:
            _rto_name=type(_rto_error).__name__
            _rto_error_class=_rto_name if len(_rto_name)<=80 and _rto_name.isascii() and _rto_name.isidentifier() else 'OtherError'
            raise RuntimeError('RESEARCH_TERMINAL_OBSERVER_PREFLIGHT_FAILED') from None
"""
    source = source.replace('        worker=subprocess.Popen', loader + '        worker=subprocess.Popen', 1)
    source = source.replace('        worker.wait()', '        _rto_returncode=worker.wait()\n        _rto_wait_returned=True', 1)
    cleanup = ("        kernel_shutdown_result=kernel_shutdown.request_unassign()\n"
               "        print('Kernel shutdown classification:',kernel_shutdown_result)")
    observation = """        try:
            _rto_observation={'observation_status':'unavailable','reason':'observer_not_loaded',
                'exception_class':_rto_error_class,'actual_session_shutdown_verified':False}
            if _rto_module is not None:
                try:
                    _rto_observation=_rto_module.observe(root=str(ROOT),experiment_id=EXPERIMENT_ID,
                        attempt=_rto_attempt,worker_wait_returned=_rto_wait_returned,worker_returncode=_rto_returncode)
                except BaseException as _rto_error:
                    _rto_name=type(_rto_error).__name__
                    _rto_observation={'observation_status':'unavailable','reason':'observer_call_failed',
                        'exception_class':_rto_name if len(_rto_name)<=80 and _rto_name.isascii() and _rto_name.isidentifier() else 'OtherError',
                        'actual_session_shutdown_verified':False}
            _rto_envelope={'schema_version':1,'protocol_id':'lfm_research_terminal_observation_v1',
                'binding_sha256':TERMINAL_OBSERVER_BINDING_SHA,'observer_source_sha256':TERMINAL_OBSERVER_SHA,
                'base_notebook_sha256':TERMINAL_OBSERVER_BASE_NOTEBOOK_SHA,
                'worker_wait_returned':_rto_wait_returned,'worker_returncode':_rto_returncode,
                'observation':_rto_observation,'actual_session_shutdown_verified':False}
            try:
                _rto_payload=json.dumps(_rto_envelope,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
                if len(_rto_payload.encode('utf-8'))>65536:raise ValueError('observation_ceiling')
            except BaseException:
                _rto_envelope['observation']={'observation_status':'unavailable','reason':'observer_payload_invalid_or_ceiling'}
                _rto_payload=json.dumps(_rto_envelope,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
            print('RESEARCH_TERMINAL_OBSERVATION '+_rto_payload,flush=True)
        except BaseException:
            # An unavailable output channel must not prevent original cleanup
            # or replace a pending exception from the original worker path.
            pass
        finally:
"""
    require(source.count(cleanup) == 1, 'original_cleanup_not_exact')
    source = source.replace(cleanup, observation + textwrap.indent(cleanup, '    '), 1)
    compile(source, '<new-unexecuted-research-caller>', 'exec')
    run['source'] = source.splitlines(True)
    note['metadata']['research_terminal_observation'] = {'configuration': configuration, 'binding_sha256': binding_sha}
    applied_blob = raw(note)
    receipt = {'schema_version': 1, 'protocol_id': PROTOCOL, 'configuration': configuration,
        'binding_sha256': binding_sha, 'applied_notebook_sha256': sha(applied_blob),
        'applied_notebook_bytes': len(applied_blob), 'observer_runtime_path': RUNTIME_OBSERVER,
        'applier_sha256': sha(Path(__file__).read_bytes()), 'execution_authorized_by_applier': False}
    return applied_blob, receipt


def validate_binding(binding, *, base_blob, applied_blob, observer_blob):
    """Root manifest hook: changed caller/helper identity cannot be resumed."""
    require(binding.get('protocol_id') == PROTOCOL and binding.get('schema_version') == 1, 'binding_schema')
    c = binding.get('configuration', {})
    require(c.get('base_notebook_sha256') == sha(base_blob) and c.get('observer_sha256') == sha(observer_blob)
            and c.get('core_notebook_template_sha256') == REFERENCE_SHA
            and c.get('runtime_observer_path') == RUNTIME_OBSERVER, 'binding_source_identity_differs')
    require(binding.get('binding_sha256') == sha(raw(c)) and binding.get('applied_notebook_sha256') == sha(applied_blob)
            and binding.get('applied_notebook_bytes') == len(applied_blob), 'binding_notebook_identity_differs')
    require(binding.get('applier_sha256') == sha(Path(__file__).read_bytes()), 'binding_applier_identity_differs')
    metadata = parse(applied_blob)['metadata'].get('research_terminal_observation', {})
    require(metadata.get('configuration') == c and metadata.get('binding_sha256') == binding['binding_sha256'], 'binding_metadata_differs')
    expected_blob, expected_binding = apply_notebook(base_blob,
        expected_base_sha256=sha(base_blob), expected_observer_sha256=sha(observer_blob))
    require(expected_blob == applied_blob and expected_binding == binding, 'binding_not_exact_applier_output')
    return True


def write_new(input_path, output_path, binding_path, *, base_sha256, observer_sha256, existing_binding=None):
    input_path, output_path, binding_path = map(Path, (input_path, output_path, binding_path))
    require(input_path.resolve() != output_path.resolve(), 'input_output_must_differ')
    require(output_path.resolve() != binding_path.resolve(), 'output_binding_must_differ')
    require(not output_path.exists() and not output_path.is_symlink()
            and not binding_path.exists() and not binding_path.is_symlink(), 'fresh_output_required')
    base_blob = input_path.read_bytes()
    blob, binding = apply_notebook(base_blob, expected_base_sha256=base_sha256, expected_observer_sha256=observer_sha256)
    if existing_binding is not None:
        old = parse(Path(existing_binding).read_bytes())
        require(old == binding, 'existing_binding_differs_resume_refused')
    validate_binding(binding, base_blob=base_blob, applied_blob=blob, observer_blob=(HERE / 'observer.py').read_bytes())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    binding_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('xb') as stream:
        stream.write(blob)
    with binding_path.open('xb') as stream:
        stream.write(raw(binding))
    return binding


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--binding', type=Path, required=True)
    parser.add_argument('--base-sha256', required=True)
    parser.add_argument('--observer-sha256', required=True)
    parser.add_argument('--existing-binding', type=Path)
    args = parser.parse_args()
    receipt = write_new(args.input, args.output, args.binding, base_sha256=args.base_sha256,
        observer_sha256=args.observer_sha256, existing_binding=args.existing_binding)
    print(json.dumps({'applied_notebook_sha256': receipt['applied_notebook_sha256'],
        'binding_sha256': receipt['binding_sha256'], 'execution_authorized': False}))
