"""New bounded artificial fixtures only. No actual worker, SDK or Colab call."""
import argparse
import ast
import base64
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import observer as o
import apply_notebook as a

OUT = None


class Fixtures(unittest.TestCase):
    def setUp(self):
        parent = OUT / 'f'
        parent.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='x', dir=parent)
        self.path = Path(self.tmp.name)
        self.assertTrue(self.path.resolve().is_relative_to(OUT.resolve()))
        self.state = self.path / 's'
        self.side = self.state / 'EXP-0999' / 'launches' / 'fx'
        self.side.mkdir(parents=True)
        self.state_patch = patch.object(o, 'STATE', self.state)
        self.state_patch.start()
        self.base = a.raw(a.base_candidate())
        self.helper = (HERE / 'observer.py').read_bytes()
        self.applied, self.binding = a.apply_notebook(self.base,
            expected_base_sha256=a.sha(self.base), expected_observer_sha256=a.sha(self.helper))

    def tearDown(self):
        self.state_patch.stop()
        self.assertTrue(self.path.resolve().is_relative_to(OUT.resolve()))
        self.tmp.cleanup()

    def observe(self, **changes):
        args = dict(root=o.RUNTIME, experiment_id='EXP-0999', attempt='fx',
            worker_wait_returned=True, worker_returncode=0)
        args.update(changes)
        return o.observe(**args)

    def put(self, gate=b'{"phase":"completed"}\n', completed=b'{"pc_verified_rows":120}\n'):
        (self.side / 'gate.json').write_bytes(gate)
        (self.side / 'completed.json').write_bytes(completed)

    def test_raw_and_returncodes_are_independent(self):
        gate = b'not even JSON; no interpretation\x00\xff'
        self.put(gate=gate)
        for rc in (0, 7, -9):
            with self.subTest(rc=rc):
                result = self.observe(worker_returncode=rc)
                self.assertEqual(result['worker_returncode'], rc)
                self.assertTrue(result['worker_returncode_observed'])
                f = result['files']['gate.json']
                self.assertEqual(base64.b64decode(f['base64']), gate)
                self.assertEqual(f['sha256'], hashlib.sha256(gate).hexdigest())
                self.assertNotIn('success', result)
                self.assertFalse(result['actual_session_shutdown_verified'])

    def test_fixed_identity_and_wait_contract(self):
        for changes in ({'root':'/tmp/other'}, {'attempt':'../fx'}, {'experiment_id':'EXP-0999/x'},
                        {'attempt':'auth_result.json'}, {'worker_returncode':True},
                        {'worker_wait_returned':False, 'worker_returncode':0}):
            with self.subTest(changes=changes), patch.object(o, '_read_one') as reader:
                value = self.observe(**changes)
                self.assertEqual(value['observation_status'], 'unavailable')
                reader.assert_not_called()
        self.put()
        value = self.observe(worker_wait_returned=False, worker_returncode=None)
        self.assertFalse(value['worker_returncode_observed'])
        self.assertIsNone(value['worker_returncode'])

    def test_missing_and_exact_size_ceiling(self):
        self.assertEqual(self.observe()['files']['gate.json']['reason'], 'missing')
        self.put(gate=b'x'*16384, completed=b'x'*16385)
        result = self.observe()['files']
        self.assertEqual(result['gate.json']['bytes'],16384)
        self.assertEqual(result['completed.json']['reason'],'oversize')
        self.assertFalse(self.observe()['all_requested_files_captured'])

    def test_symlink_and_nonregular_rejected_before_open(self):
        self.put()
        real_lstat = o.os.lstat
        gate_path = self.side / 'gate.json'
        for mode, attrs, expected in ((stat.S_IFLNK,0,'symlink_or_reparse'),
                                      (stat.S_IFREG,0x400,'symlink_or_reparse'),
                                      (stat.S_IFIFO,0,'not_regular_file')):
            def fake(path, mode=mode, attrs=attrs):
                if Path(path)==gate_path:
                    return SimpleNamespace(st_mode=mode,st_file_attributes=attrs,st_size=1)
                return real_lstat(path)
            with self.subTest(mode=mode,attrs=attrs), patch.object(o.os,'lstat',side_effect=fake), patch.object(o.os,'open') as opened:
                self.assertEqual(o._read_one(self.side,'gate.json')['reason'],expected)
                opened.assert_not_called()

    def test_read_errors_and_observer_exception_are_safe(self):
        self.put()
        with patch.object(o.os,'open',side_effect=PermissionError('SECRET_CANARY')):
            result = self.observe()
            self.assertEqual(result['files']['gate.json']['exception_class'],'PermissionError')
            self.assertNotIn('SECRET_CANARY',json.dumps(result))
        with patch.object(o,'_read_one',side_effect=RuntimeError('SECRET_CANARY')):
            result = self.observe()
            self.assertEqual(result['reason'],'observer_exception')
            self.assertEqual(result['exception_class'],'RuntimeError')
            self.assertNotIn('SECRET_CANARY',json.dumps(result))

    def test_applier_keeps_popen_and_wait_meaning_and_all_false(self):
        original = a._source(a._find(a.parse(self.base),'DO_RUN=False'))
        new = a._source(a._find(a.parse(self.applied),'DO_RUN=False'))
        def calls(source, attr):
            return [ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(source))
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr==attr]
        self.assertEqual(calls(original,'Popen'),calls(new,'Popen'))
        self.assertEqual(calls(original,'wait'),calls(new,'wait'))
        self.assertEqual(len(calls(new,'request_unassign')),1)
        for cell in a.parse(self.applied)['cells']:
            if cell['cell_type']!='code':continue
            self.assertIsNone(cell['execution_count']);self.assertEqual(cell['outputs'],[])
            for n in ast.walk(ast.parse(a._source(cell))):
                if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id.startswith('DO_') for t in n.targets):
                    self.assertIs(n.value.value,False)
        self.assertTrue(a.validate_binding(self.binding,base_blob=self.base,applied_blob=self.applied,observer_blob=self.helper))

    def test_executed_changed_enabled_and_reapplied_refused(self):
        for kind in ('executed','enabled','edited','reapplied'):
            note = a.parse(self.base)
            run = a._find(note,'DO_RUN=False')
            if kind=='executed':run['execution_count']=1
            if kind=='enabled':run['source']=a._source(run).replace('DO_RUN=False','DO_RUN=True',1).splitlines(True)
            if kind=='edited':run['source'].append('# caller changed\n')
            blob = self.applied if kind=='reapplied' else a.raw(note)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                a.apply_notebook(blob,expected_base_sha256=a.sha(blob),expected_observer_sha256=a.sha(self.helper))
        for pins in (("0"*64,a.sha(self.helper)),(a.sha(self.base),"0"*64)):
            with self.assertRaises(ValueError):
                a.apply_notebook(self.base,expected_base_sha256=pins[0],expected_observer_sha256=pins[1])

    def test_binding_refuses_mutated_or_resealed_caller(self):
        for kind in ('helper','notebook','binding','resealed'):
            helper,blob,binding = self.helper,self.applied,copy.deepcopy(self.binding)
            if kind=='helper':helper+=b'\n'
            if kind=='notebook':blob+=b'\n'
            if kind=='binding':binding['configuration']['max_file_bytes']=32768
            if kind=='resealed':
                note=a.parse(blob);note['cells'][0]['source'].append('changed\n');blob=a.raw(note)
                binding['applied_notebook_sha256']=a.sha(blob);binding['applied_notebook_bytes']=len(blob)
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                a.validate_binding(binding,base_blob=self.base,applied_blob=blob,observer_blob=helper)

    def test_create_only_and_changed_resume_binding_refused(self):
        input_path=self.path/'b.ipynb';input_path.write_bytes(self.base)
        kwargs=dict(base_sha256=a.sha(self.base),observer_sha256=a.sha(self.helper))
        output=self.path/'n.ipynb';binding=self.path/'binding.json'
        a.write_new(input_path,output,binding,**kwargs)
        with self.assertRaisesRegex(ValueError,'fresh_output_required'):
            a.write_new(input_path,output,binding,**kwargs)
        old=a.parse(binding.read_bytes());old['configuration']['observer_sha256']='0'*64
        changed=self.path/'changed.json';changed.write_bytes(a.raw(old))
        with self.assertRaisesRegex(ValueError,'resume_refused'):
            a.write_new(input_path,self.path/'n2.ipynb',self.path/'b2.json',existing_binding=changed,**kwargs)
        self.assertFalse((self.path/'n2.ipynb').exists())

    def execute_fake_caller(self,rc=0,wait_error=False,observer_error=False,print_error=False,bad_pin=False,big=False):
        """Execute just the adapted caller with all process/helper APIs replaced."""
        run=a._source(a._find(a.parse(self.applied),'DO_RUN=False')).replace('DO_RUN=False','DO_RUN=True',1)
        launch=self.path/'launch.zip'
        with zipfile.ZipFile(launch,'w') as z:
            z.writestr('bundle_manifest.json',json.dumps({'members':{
                'tools/lfm_drive_recovery_v1/kernel_shutdown.py':{'sha256':'kernel_pin'}}}))
        seen={'popen':0,'wait':0,'cleanup':0,'observer':0,'lines':[]}
        def cleanup():seen['cleanup']+=1;return {'classification':'fake_helper_returned'}
        def observe(**kwargs):
            seen['observer']+=1;seen['observer_args']=kwargs
            if observer_error:raise RuntimeError('SECRET_CANARY')
            return {'observation_status':'recorded','dummy':'x'*70000 if big else 'fixture_only'}
        class Worker:
            def wait(self):
                seen['wait']+=1
                if wait_error:raise RuntimeError('ORIGINAL_WAIT_ERROR')
                return rc
        def popen(*args,**kwargs):seen['popen']+=1;return Worker()
        def loader(module):
            if module._fixture_name=='lfm_kernel_shutdown':module.request_unassign=cleanup
            else:module.PROTOCOL=o.PROTOCOL;module.observe=observe
        def spec(name,path):return SimpleNamespace(name=name,loader=SimpleNamespace(exec_module=loader))
        def module(s):return SimpleNamespace(_fixture_name=s.name)
        def file_sha(path):
            if Path(path)==Path(a.RUNTIME_OBSERVER):return 'wrong' if bad_pin else a.sha(self.helper)
            return 'launch_pin' if Path(path)==launch else 'kernel_pin'
        def safe_print(*args,**kwargs):
            line=' '.join(map(str,args))
            if print_error and line.startswith('RESEARCH_TERMINAL_OBSERVATION '):raise OSError('SECRET_CANARY')
            seen['lines'].append(line)
        namespace={'ROOT':Path(o.RUNTIME),'LAUNCH':launch,'LAUNCH_SHA':'launch_pin','EXPERIMENT_ID':'EXP-0999',
            'AUTH_READY':True,'ENTRY_CLOCK_PATH':Path('/fixed/entry_clock.json'),'ENTRY_CLOCK_SHA':'entry_pin',
            'notebook_auth':SimpleNamespace(validate_entry_clock=lambda *args:None),'auth_plan':{'attempt':'fx'},
            'TERMINAL_OBSERVER_FILE':Path(a.RUNTIME_OBSERVER),'TERMINAL_OBSERVER_SHA':a.sha(self.helper),
            'TERMINAL_OBSERVER_BASE_NOTEBOOK_SHA':a.sha(self.base),'TERMINAL_OBSERVER_BINDING_SHA':self.binding['binding_sha256'],
            'file_sha':file_sha,'zipfile':zipfile,'json':json,'sys':sys,'print':safe_print,
            'subprocess':SimpleNamespace(DEVNULL=-3,Popen=popen)}
        with patch.object(importlib.util,'spec_from_file_location',side_effect=spec),\
             patch.object(importlib.util,'module_from_spec',side_effect=module),\
             patch.object(Path,'is_file',return_value=True),patch.object(Path,'is_symlink',return_value=False):
            try:exec(compile(run,'<artificial-caller-only>','exec'),namespace)
            except BaseException as error:seen['error']=error
        return seen

    def test_fake_caller_actual_zero_nonzero_wait_rc(self):
        for rc in (0,7,-9):
            with self.subTest(rc=rc):
                seen=self.execute_fake_caller(rc=rc)
                self.assertEqual((seen['popen'],seen['wait'],seen['cleanup']),(1,1,1))
                self.assertNotIn('error',seen)
                payload=json.loads(next(x.split(' ',1)[1] for x in seen['lines'] if x.startswith('RESEARCH_TERMINAL_OBSERVATION ')))
                self.assertEqual(payload['worker_returncode'],rc)
                self.assertTrue(payload['worker_wait_returned'])
                self.assertFalse(payload['actual_session_shutdown_verified'])

    def test_fake_observer_and_output_failures_still_cleanup(self):
        for kwargs in ({'observer_error':True},{'print_error':True},{'big':True}):
            with self.subTest(kwargs=kwargs):
                seen=self.execute_fake_caller(rc=5,**kwargs)
                self.assertEqual(seen['cleanup'],1);self.assertNotIn('error',seen)
                self.assertNotIn('SECRET_CANARY',''.join(seen['lines']))
                if not kwargs.get('print_error'):
                    payload=json.loads(next(x.split(' ',1)[1] for x in seen['lines'] if x.startswith('RESEARCH_TERMINAL_OBSERVATION ')))
                    self.assertEqual(payload['worker_returncode'],5)
                    self.assertEqual(payload['observation']['observation_status'],'unavailable')

    def test_fake_wait_failure_preserves_original_error_and_cleanup(self):
        seen=self.execute_fake_caller(wait_error=True,observer_error=True)
        self.assertEqual((seen['popen'],seen['wait'],seen['cleanup']),(1,1,1))
        self.assertEqual(str(seen['error']),'ORIGINAL_WAIT_ERROR')
        payload=json.loads(next(x.split(' ',1)[1] for x in seen['lines'] if x.startswith('RESEARCH_TERMINAL_OBSERVATION ')))
        self.assertIsNone(payload['worker_returncode']);self.assertFalse(payload['worker_wait_returned'])

    def test_fake_helper_pin_failure_prevents_worker_but_cleans_up(self):
        seen=self.execute_fake_caller(bad_pin=True)
        self.assertEqual((seen['popen'],seen['wait'],seen['cleanup']),(0,0,1))
        self.assertEqual(str(seen['error']),'RESEARCH_TERMINAL_OBSERVER_PREFLIGHT_FAILED')
        self.assertEqual(seen['observer'],0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True)
    workspace=HERE.parents[1].resolve()
    if not OUT.is_relative_to(workspace/'outputs/harness_review/LFM_DRIVE_RECOVERY_V1/research_terminal_observation_revision/owner'):
        raise ValueError('owned_output_required')
    stream=io.StringIO();start=time.monotonic()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Fixtures))
    report={'schema_version':1,'scope':'new artificial fixtures only','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'seconds':time.monotonic()-start,
        'actual_process_calls':0,'SDK_calls':0,'model_calls':0,'old_suite_runs':0,'successful':result.wasSuccessful()}
    (OUT/'test_output.txt').write_text(stream.getvalue(),encoding='utf-8')
    (OUT/'test_result.json').write_bytes(a.raw(report))
    print(json.dumps(report));sys.exit(0 if result.wasSuccessful() else 1)
