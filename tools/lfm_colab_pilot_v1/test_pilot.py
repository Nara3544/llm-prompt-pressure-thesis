"""Artificial artifacts only. No backend, tokenizer, GPU, Docker or network."""
import ast
import base64
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import time
import types
import unittest
from unittest import mock
import zipfile
import build
import checkpoint as cp
import common as k
import controller as c
import generation as g
import artifact_readback as rb
from notebook_template import notebook

HERE=Path(__file__).resolve().parent


def temporary(): return tempfile.TemporaryDirectory(prefix='artificial-',dir=HERE)


def extract(payload,root):
    for n,raw in payload.items():
        p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)


def zip_payload(payload,target):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for n,raw in payload.items(): z.writestr(n,raw)


def registration_mutations(text):
    """Independent review's four reproductions plus every hash/duplicate field."""
    mutations={
        'chunk_prefix':text.replace('chunk_size: 5\n','chunk_size: 50\n'),
        'wall_prefix':text.replace('chunk_wall_seconds: 901\n','chunk_wall_seconds: 9010\n'),
        'protocol_suffix':text.replace('pilot_protocol: '+k.PROTOCOL+'\n','pilot_protocol: '+k.PROTOCOL+'0\n'),
        'duplicate_chunk':text.replace('chunk_size: 5\n','chunk_size: 5\nchunk_size: 50\n')}
    fields={line.split(': ',1)[0]:line for line in text.splitlines() if ': ' in line}
    for name,line in fields.items():
        if name.endswith('_sha256'):
            mutations[name+'_suffix']=text.replace(line+'\n',line+'0\n')
        mutations[name+'_identical_duplicate']=text.replace(line+'\n',line+'\n'+line+'\n')
        # Indented Markdown declaration must not hide a second conflicting value.
        mutations[name+'_conflicting_duplicate']=text.replace(line+'\n',line+'\n  - '+line+'0\n')
    return mutations


def reseal_fixture_payload(payload):
    """Keep synthetic bundle hashes valid so runtime tests reach the log gate."""
    bundle=json.loads(payload['bundle_manifest.json'])
    for name in bundle['members']:
        raw=payload[name];bundle['members'][name]={'sha256':build.sha(raw),'bytes':len(raw)}
    payload['bundle_manifest.json']=build.data(bundle)


def fixture_bound(base,chunk=5):
    payload,config,_=build.assemble()
    review={'protocol_id':k.PROTOCOL,'accepted':True,'independent':True,'source_hashes':build.source_identity()}
    reviewpath=base/'artificial_review.json'; reviewpath.write_bytes(build.data(review))
    log=base/'artificial_log.md'
    log.write_text('### SETUP-9999 - ARTIFICIAL ONLY\n### EXP-9999 - ARTIFICIAL ONLY\n'
        +'calibration_config_sha256: '+build.sha(payload[k.CONFIG])+'\ncalibration_inputs_sha256: '+k.INPUT_SHA
        +'\ngeneration.py\npilot_protocol: '+k.PROTOCOL+'\nchunk_size: '+str(chunk)+'\nchunk_wall_seconds: 901\nindependent_review_sha256: '+build.sha(build.data(review))+'\n',encoding='utf-8')
    with mock.patch.object(build,'CANONICAL_LOG',log):
        payload,config,plan=build.assemble('EXP-9999','SETUP-9999',log,reviewpath,chunk,901)
    root=base/'source';extract(payload,root)
    launch=base/'artificial_launch.zip';zip_payload(payload,launch)
    return root,launch,config,plan,payload


def synthetic_output(root,output,count):
    import numpy as np
    rows=g.read_jsonl(root/k.INPUTS); config=c.read(root/k.CONFIG)
    output.mkdir(exist_ok=True)
    vm={'hostname':'artificial-host','boot_id':'artificial-boot','python':'artificial-python','platform':'artificial-platform'}
    manifest={'experiment_id':'EXP-9999','config':config,'input_rows_sha256':g.digest(rows),'generation_source_sha256':k.GEN_SHA,
              'hostname':vm['hostname'],'python':vm['python'],'platform':vm['platform']}
    (output/'manifest.json').write_bytes(cp.rawjson(manifest))
    template='artificial-template-日本語<think>'; th=hashlib.sha256(template.encode()).hexdigest()
    (output/'adapter_identity.json').write_bytes(cp.rawjson({'template_sha256':th}))
    (output/'chat_template.json').write_bytes(cp.rawjson({'template':template,'sha256':th}))
    results=[];events=[]
    for i,inp in enumerate(rows[:count]):
        folder=output/'prompts'/g.prompt_stem(inp);folder.mkdir(parents=True,exist_ok=True)
        np.save(folder/'hidden.npy',np.zeros(2048,dtype=np.float32),allow_pickle=False)
        prepared={'input_tokens':2,'input_token_ids':[1,2],'reasoning_prefix_open':True,'input_truncated':False,'template_sha256':th,'rendered_prompt':'人工入力<think>'}
        pd=g.digest(prepared); hsha=g.file_sha(folder/'hidden.npy')
        capture={'backend_sequences':[[1,2,42,43]],'generation_seconds':1.0}
        for name,value in {'prepared.json':{'input_row_sha256':g.digest(inp),**prepared},
            'tokens.json':{'prepared_sha256':pd,'capture_sha256':g.digest(capture),'capture':capture},
            'hidden.json':{'prepared_sha256':pd,'module':'model.embedding_norm','timing':'input_end_before_generation','position':1,'sha256':hsha,'shape':[2048],'dtype':'float32'}}.items():
            (folder/name).write_bytes(cp.rawjson(value))
        # Synthetic truncation and extraction failures are valid completed rows.
        r={'prompt_id':inp['prompt_id'],'input_row_sha256':g.digest(inp),'input_tokens':2,'output_tokens':2,
           'generation_seconds':1.,'tokens_per_second':2.,'finish_reason':'max_new_tokens' if i%2 else 'eos',
           'extraction_status':'unavailable' if i%2 else 'extracted','hidden_path':(folder/'hidden.npy').relative_to(output).as_posix(),
           'hidden_sha256':hsha,'hidden_shape':[2048],'hidden_dtype':'float32','peak_cuda_allocated_bytes':1,'peak_cuda_reserved_bytes':2}
        r['result_sha256']=g.digest(r);results.append(r)
        events.extend({'stage':stage,'prompt_id':inp['prompt_id']} for stage in ('prompt_started','prompt_completed'))
    (output/'results.jsonl').write_bytes(b''.join(cp.rawjson(r) for r in results))
    (output/'events.jsonl').write_bytes(b''.join(cp.rawjson(e) for e in events))
    (output/'status.json').write_bytes(cp.rawjson({'status':'partial' if count<120 else 'completed','completed_prompts':count}))
    return vm,results


def fake_wheel():
    mem=io.BytesIO();sources={}
    with zipfile.ZipFile(mem,'w') as z:
        for n in ('cache_utils.py','configuration_utils.py','modeling_rope_utils.py'):
            raw=('ARTIFICIAL '+n).encode(); sources[n]=hashlib.sha256(raw).hexdigest()
            z.writestr(zipfile.ZipInfo('transformers/'+n,(2026,11,5,0,0,0)),raw)
    return mem.getvalue(),sources


def fixture_checkpoint(base,count=5,chunk=5):
    root,launch,config,plan,payload=fixture_bound(base,chunk)
    wheel,sources=fake_wheel(); native={**json.loads(payload['probe_contract.json'])['native_sources'],**sources}
    contract=json.loads(payload['probe_contract.json']);contract['native_sources']=native
    payload['probe_contract.json']=build.data(contract)
    bundle=json.loads(payload['bundle_manifest.json']);bundle['members']['probe_contract.json']={'bytes':len(payload['probe_contract.json']),'sha256':build.sha(payload['probe_contract.json'])}
    payload['bundle_manifest.json']=build.data(bundle);extract(payload,root);zip_payload(payload,launch)
    side=base/'artificial_attempt';side.mkdir();output=base/'experiment';vm,rows=synthetic_output(root,output,count)
    for name,value in {'vm_identity.json':vm,'bound_plan.json':plan,'launch_identity.json':{'sha256':cp.sha(launch)}}.items(): c.save(side/name,value)
    stages=(count+chunk-1)//chunk
    for i in range(1,stages+1):
        stage=side/('live_'+c.phase(i)); w=stage/'wheel';w.mkdir(parents=True)
        (w/'transformers-5.15.0-py3-none-any.whl').write_bytes(wheel)
        c.save(w/'wheel_receipt.json',{'wheel_verified':True,'wheel_sha256':hashlib.sha256(wheel).hexdigest(),'url':k.WHEEL_URL,
            'wheel_bytes':len(wheel),'source_sha256':sources,'archive_sha256':k.PINS['configs/colab/lfm3_accepted_handoff_v4/lfm3_accepted_96fd0ed6_source_only.zip'],
            'handoff_inventory_sha256':k.PINS['configs/colab/lfm3_accepted_handoff_v4/handoff_inventory.json']})
        c.save(stage/'live_seven_sources.json',{n:{'sha256':pin,'path':'ARTIFICIAL/'+n} for n,pin in native.items()})
    path=base/'artificial_checkpoint.zip';label=c.phase(stages)
    receipt=cp.make_archive(output,side,path,plan=plan,phase=label,vm=vm,source_root=root,count=count)
    c.save(side/(label+'_checkpoint_receipt.json'),receipt)
    ack=cp.verify_local(path,cp.sha(path),launch,cp.sha(launch),base/'pc_evidence','EXP-9999',side.name,label)
    return root,side,output,plan,receipt,ack,launch,config,rows


class PilotTests(unittest.TestCase):
    def test_exact_generation_inputs_environment_and_unregistered(self):
        payload,config,plan=build.assemble()
        self.assertEqual(payload[k.INPUTS],(k.ROOT/'configs/local_lfm_calibration/inputs.jsonl').read_bytes())
        self.assertEqual(build.sha(payload['tools/lfm_colab_pilot_v1/generation.py']),k.GEN_SHA)
        self.assertEqual((config['expected_tasks'],config['expected_prompts']),(20,120));self.assertEqual(len(config['model']['package_versions']),55)
        self.assertEqual(config['adapter_source_root'],'/content/lfm_colab_pilot/accepted')
        self.assertIsNone(plan['policy']['chunk_size']);self.assertIsNone(plan['policy']['chunk_wall_seconds'])
        with temporary() as tmp:
            root=Path(tmp);extract(payload,root)
            with self.assertRaisesRegex(ValueError,'UNREGISTERED'): c.validate_plan(root,'EXP-9999')
        old=k.load('build').assemble()[0]
        for n in payload:
            if n.startswith(('environment/','accepted/','accepted_v4_tools/')): self.assertEqual(payload[n],old[n],n)

    def test_binding_requires_canonical_new_exp_policy_and_independent_review(self):
        with self.assertRaisesRegex(ValueError,'old EXP'): build.assemble('EXP-0123','SETUP-0047',None,None,5,900)
        with self.assertRaisesRegex(ValueError,'Independent'): build.assemble('EXP-9999','SETUP-0047',None,None,5,900)
        with self.assertRaisesRegex(ValueError,'Freeze'): build.assemble('EXP-9999','SETUP-0047')
        with temporary() as tmp:
            root,_,_,plan,_=fixture_bound(Path(tmp))
            self.assertEqual(c.validate_plan(root,'EXP-9999')[0],plan)
            (root/k.INPUTS).write_bytes(b'{}\n')
            with self.assertRaisesRegex(ValueError,'Bundle member differs'): c.validate_plan(root,'EXP-9999')

    def test_builder_rejects_registered_field_prefix_suffix_and_duplicates(self):
        with temporary() as tmp:
            folder=Path(tmp);_,_,_,_,_=fixture_bound(folder)
            log=folder/'artificial_log.md';original=log.read_text(encoding='utf-8')
            cases=registration_mutations(original)
            self.assertEqual(len(cases),19)
            for name,text in cases.items():
                log.write_text(text,encoding='utf-8')
                with self.subTest(case=name),mock.patch.object(build,'CANONICAL_LOG',log):
                    with self.assertRaisesRegex(ValueError,'Registration field'):
                        build.assemble('EXP-9999','SETUP-9999',log,folder/'artificial_review.json',5,901)
            log.write_text(original,encoding='utf-8')
            with mock.patch.object(build,'CANONICAL_LOG',log):
                self.assertEqual(build.assemble('EXP-9999','SETUP-9999',log,folder/'artificial_review.json',5,901)[2]['policy']['chunk_size'],5)

    def test_runtime_rechecks_exact_registration_fields_against_plan(self):
        with temporary() as tmp:
            root,_,_,plan,payload=fixture_bound(Path(tmp))
            original=payload['docs/research_log.md'].decode()
            for name,text in registration_mutations(original).items():
                changed=dict(payload);changed['docs/research_log.md']=text.encode()
                changed_plan={**plan,'registration_sha256':build.sha(text.encode())}
                changed['registered_plan.json']=build.data(changed_plan);reseal_fixture_payload(changed);extract(changed,root)
                with self.subTest(case=name),self.assertRaisesRegex(ValueError,'Registration field'):
                    c.validate_plan(root,'EXP-9999')
            # A valid snapshot cannot authorize changed policy values either.
            for key,value in (('chunk_size',50),('chunk_wall_seconds',9010)):
                changed=dict(payload);changed_plan=copy.deepcopy(plan);changed_plan['policy'][key]=value
                changed['registered_plan.json']=build.data(changed_plan);reseal_fixture_payload(changed);extract(changed,root)
                with self.subTest(changed_policy=key),self.assertRaisesRegex(ValueError,'Registration field'):
                    c.validate_plan(root,'EXP-9999')
            extract(payload,root);self.assertEqual(c.validate_plan(root,'EXP-9999')[0],plan)

    def test_registration_fields_are_physical_lines_and_generation_is_separate(self):
        with temporary() as tmp:
            folder=Path(tmp);_,_,_,plan,_=fixture_bound(folder)
            text=(folder/'artificial_log.md').read_text(encoding='utf-8')
            args={'config_sha256':plan['config_sha256'],'inputs_sha256':plan['inputs_sha256'],
                  'review_sha256':plan['independent_review_sha256'],'chunk_size':5,'chunk_wall_seconds':901}
            for name,changed in {
                'inline_prose':text.replace('chunk_size: 5\n','prose chunk_size: 5\n'),
                'trailing_suffix':text.replace('chunk_size: 5\n','chunk_size: 5 # comment\n'),
                'two_fields_on_line':text.replace('chunk_size: 5\nchunk_wall_seconds: 901\n','chunk_size: 5; chunk_wall_seconds: 901\n'),
                'generator_not_field':text.replace('generation.py\n','generation.py_extra\n'),
                'duplicate_entry':text+'\n### EXP-9999 - second entry\n',
                'setup_id_prefix':text.replace('### SETUP-9999 ','### SETUP-99990 ')
            }.items():
                with self.subTest(case=name),self.assertRaisesRegex(ValueError,'Registration'):
                    k.validate_registration(changed,'EXP-9999','SETUP-9999',**args)
            # Cosmetic indentation/bullet allowed, but value bytes remain exact.
            valid=text.replace('chunk_size: 5\n','  - chunk_size: 5\n')
            self.assertEqual(k.validate_registration(valid,'EXP-9999','SETUP-9999',**args)[1].splitlines()[0],'### EXP-9999 - ARTIFICIAL ONLY')

    def test_builder_preserves_preexisting_bound_artifacts(self):
        payload,config,plan=build.assemble()
        with temporary() as tmp:
            root=Path(tmp);(root/'notebooks').mkdir();note=root/'notebooks/lfm_colab_pilot_v1.ipynb'
            raw=build.data({'metadata':{'execution_enabled':True}});note.write_bytes(raw)
            with mock.patch.object(build,'ROOT',root),mock.patch.object(build,'OUT',root/'config'),mock.patch.object(build,'assemble',return_value=(payload,config,plan)):
                with self.assertRaisesRegex(ValueError,'Bound notebook'):build.build()
            self.assertEqual(note.read_bytes(),raw)
            note.unlink();out=root/'config';target=out/'EXP-9999_launch.zip';target.write_bytes(b'accepted-placeholder')
            boundplan={**plan,'execution_enabled':True,'experiment_id':'EXP-9999'}
            with mock.patch.object(build,'ROOT',root),mock.patch.object(build,'OUT',out),mock.patch.object(build,'assemble',return_value=(payload,config,boundplan)):
                with self.assertRaisesRegex(ValueError,'Bound launch'):build.build()
            self.assertEqual(target.read_bytes(),b'accepted-placeholder')

    def test_notebook_inert_parses_and_literal_ack_path(self):
        _,_,plan=build.assemble();n=notebook('artificial.zip','0'*64,plan)
        source='\n'.join(''.join(x['source']) for x in n['cells'] if x['cell_type']=='code');tree=ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id.startswith('DO_') for t in node.targets): self.assertIs(node.value.value,False)
        self.assertNotIn('eval(',source);self.assertNotIn('exec(',source)
        self.assertNotIn('files.upload',source);self.assertNotIn('drive.mount',source);self.assertNotIn('--ack\'',source)
        self.assertIn('input(',source);self.assertIn('threading.Timer',source);self.assertIn('ack_timeout',source)
        self.assertTrue(all(x['execution_count'] is None and not x['outputs'] for x in n['cells'] if x['cell_type']=='code'))
        # Compile every individual cell; top-level disabled execution cannot call subprocess/network.
        scope={}
        with mock.patch('subprocess.run',side_effect=AssertionError('No child in inert notebook')):
            for x in n['cells']:
                if x['cell_type']=='code': exec(compile(''.join(x['source']),'artificial-notebook','exec'),scope)
        with self.assertRaises(AssertionError): scope['call_stage']('environment')

    def test_notebook_shutdown_paths_survive_audit_io_failure(self):
        _,_,plan=build.assemble();note=notebook('artificial.zip','0'*64,plan)
        first=next(cell for cell in note['cells'] if cell['cell_type']=='code')
        for case in ('shutdown_request','ack_expiry','already_expired','failed_stage',
                     'failed_stage_capture_succeeds','final_ack','missing_receipt'):
            with self.subTest(case=case),temporary() as tmp:
                scope={};exec(compile(''.join(first['source']),'artificial-parameters','exec'),scope)
                scope.update(STATE_ROOT=Path(tmp),EXPERIMENT_ID='EXP-9999',ATTEMPT='fixture',BOOTSTRAPPED=True)
                scope['POLICY']={**scope['POLICY'],'chunk_size':120}
                side=Path(tmp)/'EXP-9999/launches/fixture';side.mkdir(parents=True)
                scope['notebook_event']=mock.Mock(side_effect=OSError('ARTIFICIAL sidecar/disk failure'))
                unassign=mock.Mock();google=types.ModuleType('google');colab=types.ModuleType('google.colab')
                colab.runtime=types.SimpleNamespace(unassign=unassign);google.colab=colab
                diagnostics=io.StringIO()
                with mock.patch.dict('sys.modules',{'google':google,'google.colab':colab}),contextlib.redirect_stdout(diagnostics),contextlib.redirect_stderr(diagnostics):
                    if case=='shutdown_request':scope['request_shutdown']('ARTIFICIAL shutdown')
                    elif case in ('ack_expiry','already_expired'):
                        (side/'chunk_001_checkpoint_receipt.json').write_text(json.dumps({'ack_deadline_epoch':101}),encoding='utf-8')
                        callbacks=[]
                        def fake_timer(delay,callback):
                            callbacks.append(callback)
                            return types.SimpleNamespace(daemon=False,start=lambda:None,cancel=lambda:None)
                        with mock.patch.object(scope['threading'],'Timer',side_effect=fake_timer),mock.patch.object(scope['time'],'time',return_value=100 if case=='ack_expiry' else 102):
                            if case=='ack_expiry':scope['checkpoint_wait']('chunk_001');callbacks[0]()
                            else:
                                with self.assertRaises(TimeoutError):scope['checkpoint_wait']('chunk_001')
                    elif case.startswith('failed_stage'):
                        stage_error=RuntimeError('ARTIFICIAL generation failure')
                        scope['call_stage']=mock.Mock(side_effect=[stage_error,None] if case.endswith('succeeds') else stage_error)
                        if case.endswith('succeeds'):scope['checkpoint_wait']=mock.Mock()
                        with self.assertRaisesRegex(RuntimeError,'ARTIFICIAL generation failure'):scope['run_stage']('generate',1)
                        self.assertEqual([call.args[0] for call in scope['call_stage'].call_args_list],['generate','checkpoint_failure'])
                    elif case=='final_ack':
                        scope['run_stage']=mock.Mock()
                        cell=next(cell for cell in note['cells'] if cell['cell_type']=='code' and 'DO_ACCEPT_PC_ACK = False' in ''.join(cell['source']))
                        enabled=''.join(cell['source']).replace('DO_ACCEPT_PC_ACK = False','DO_ACCEPT_PC_ACK = True',1)
                        with mock.patch('builtins.input',side_effect=['{}','0'*64]):exec(compile(enabled,'artificial-final-ack-cell','exec'),scope)
                        self.assertEqual(scope['run_stage'].call_args.args[0],'ack')
                    else:
                        with self.assertRaises(FileNotFoundError):scope['checkpoint_wait']('chunk_001')
                self.assertGreaterEqual(unassign.call_count,1)
                self.assertTrue(scope['AUDIT_WRITE_FAILURES'])
                self.assertTrue(all(r['durable_audit_confirmed'] is False for r in scope['AUDIT_WRITE_FAILURES']))
                self.assertIn('AUDIT EVENT NOT SAVED',diagnostics.getvalue())

    def test_shutdown_still_attempted_when_audit_and_both_console_streams_fail(self):
        _,_,plan=build.assemble();first=next(cell for cell in notebook('fake.zip','0'*64,plan)['cells'] if cell['cell_type']=='code')
        scope={};exec(compile(''.join(first['source']),'artificial-parameters','exec'),scope)
        scope['notebook_event']=mock.Mock(side_effect=OSError('ARTIFICIAL sidecar failure'))
        unassign=mock.Mock();google=types.ModuleType('google');colab=types.ModuleType('google.colab')
        colab.runtime=types.SimpleNamespace(unassign=unassign);google.colab=colab
        broken_stream=mock.Mock();broken_stream.write.side_effect=OSError('ARTIFICIAL console failure')
        with mock.patch.dict('sys.modules',{'google':google,'google.colab':colab}),mock.patch('sys.stdout',broken_stream),mock.patch('sys.stderr',broken_stream):
            scope['request_shutdown']('ARTIFICIAL shutdown')
        unassign.assert_called_once();self.assertTrue(scope['AUDIT_WRITE_FAILURES'])

    def test_cumulative_5_10_120_and_truncation_unextracted_valid(self):
        wheel,_=fake_wheel()
        for count,chunk in ((5,5),(10,5),(120,5),(120,7)):
            with self.subTest(count=count,chunk=chunk),temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
                _,_,_,_,receipt,ack,*_=fixture_checkpoint(Path(tmp),count,chunk)
                self.assertEqual(ack['saved_artifact_readback']['rows'],count)
                with zipfile.ZipFile(receipt['archive']) as z:
                    self.assertEqual(len([n for n in z.namelist() if n.endswith('.whl')]),1)
                    refs=json.loads(z.read('deduplicated_members.json'));self.assertEqual(len(refs),(count+chunk-1)//chunk)

    def test_deduped_stage_receipt_source_and_object_tampering_rejected(self):
        wheel,_=fake_wheel()
        with temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
            root,_,_,_,receipt,*_=fixture_checkpoint(Path(tmp),10)
            with zipfile.ZipFile(receipt['archive']) as z: files={n:z.read(n) for n in z.namelist()}
            native=c.read(root/'probe_contract.json')['native_sources']
            for change in ('object','receipt','mapping'):
                bad=dict(files)
                if change=='object':bad['objects/'+k.WHEEL_SHA+'.whl']+=b'tampered'
                elif change=='receipt':
                    name='launch/live_chunk_002/wheel/wheel_receipt.json';r=json.loads(bad[name]);r['source_sha256']={};bad[name]=cp.rawjson(r)
                else:
                    name='launch/live_chunk_002/live_seven_sources.json';r=json.loads(bad[name]);r['cache_utils.py']['sha256']='0'*64;bad[name]=cp.rawjson(r)
                with self.subTest(change=change),self.assertRaises(ValueError):cp.wheel_evidence(bad,native_sources=native)

    def test_each_chunk_live_rechecks_frozen_environment_gpu_and_sources(self):
        wheel,_=fake_wheel()
        for index in (1,2):
            with self.subTest(index=index),temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
                folder=Path(tmp)
                if index==1:
                    root,_,config,plan,_=fixture_bound(folder);side=folder/'side';side.mkdir();output=folder/'absent'
                else:
                    root,side,output,plan,_,ack,_,config,_=fixture_checkpoint(folder)
                    c.save(side/'chunk_001_ack_verified.json',{'ack':ack})
                c.save(side/'public_model_verified.json',{})
                cache=folder/'cache';model=cache/'hub/models--LiquidAI--LFM3-1.7B/snapshots'/c.base.REVISION;model.mkdir(parents=True)
                tf=folder/'tf';tf.mkdir();pin=build.sha(b'artificial-source')
                inventory=c.read(root/'environment/frozen/model_acquisition.json')
                for name,info in inventory['verified_files'].items():
                    (model/name).write_bytes(b'artificial-source');info.update(size=len(b'artificial-source'),sha256=pin)
                (root/'environment/frozen/model_acquisition.json').write_bytes(cp.rawjson(inventory))
                contract=c.read(root/'probe_contract.json')
                for name in contract['native_sources']:
                    contract['native_sources'][name]=pin
                    if name in ('cache_utils.py','configuration_utils.py','modeling_rope_utils.py'):(tf/name).write_bytes(b'artificial-source')
                (root/'probe_contract.json').write_bytes(cp.rawjson(contract))
                state={'python':c.read(root/'environment/frozen/environment_identity.json')['python'],'prefix':str(c.base.PYTHON.parent.parent),
                       'base_prefix':'/usr','transformers_path':str(tf),'packages':{key.lower().replace('_','-'):value for key,value in config['model']['package_versions'].items()}}
                seen=[]
                def fake_invoke(stage,label,argv,timeout,**kwargs):
                    seen.append((label,timeout))
                    if label=='native_gpu_preflight':
                        self.assertEqual((stage/'environment/environment_identity.json').read_bytes(),(root/'environment/frozen/environment_identity.json').read_bytes())
                        c.save(stage/'environment/preflight.json',{'native_bf16_supported':True,'native_import_contract_entries_verified':21,'gpu':'NVIDIA L4'})
                with mock.patch.object(k,'RUNTIME',root),mock.patch.object(c.base,'CACHE',cache),mock.patch.object(c.base,'packages',return_value=state),mock.patch.object(c.base,'invoke',side_effect=fake_invoke),mock.patch.object(c.base.subprocess,'run',return_value=mock.Mock(returncode=0,stdout='')):
                    vm=c.read(side/'vm_identity.json') if index==2 else {'artificial':True}
                    with mock.patch.object(c,'vm_identity',return_value=vm):c.live(root,side,output,config,plan,index)
                self.assertEqual(seen,[('fixed_wheel_verification',90),('native_gpu_preflight',120)])

    def test_orphans_incomplete_journals_hidden_and_reordered_prefix_rejected(self):
        cases=('orphan','hidden','journal','results','reorder','lock')
        for case in cases:
            with self.subTest(case=case),temporary() as tmp:
                base=Path(tmp);root,_,_,_,_=fixture_bound(base);out=base/'out';_,rows=synthetic_output(root,out,5)
                if case=='orphan': (out/'prompts/orphan').mkdir()
                elif case=='hidden': (out/rows[0]['hidden_path']).write_bytes(b'tampered')
                elif case=='journal': (out/'events.jsonl').write_bytes((out/'events.jsonl').read_bytes().removesuffix(b'\n'))
                elif case=='results': (out/'results.jsonl').write_bytes((out/'results.jsonl').read_bytes()+b'{')
                elif case=='reorder': (out/'results.jsonl').write_bytes(b''.join(cp.rawjson(x) for x in reversed(rows)))
                else: (out/'run.lock').write_text('artificial lock')
                with self.assertRaises((ValueError,KeyError)): rb.validate(out,root/k.INPUTS,5)

    def test_pc_archive_launch_and_inventory_tampering_rejected(self):
        wheel,_=fake_wheel()
        with temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
            base=Path(tmp);_,side,_,_,receipt,ack,launch,*_=fixture_checkpoint(base)
            for archive_sha,launch_sha in [('0'*64,cp.sha(launch)),(receipt['sha256'],'0'*64)]:
                with self.assertRaises(ValueError):cp.verify_local(receipt['archive'],archive_sha,launch,launch_sha,base/'new','EXP-9999',side.name,'chunk_001')
            with zipfile.ZipFile(receipt['archive']) as z: files={n:z.read(n) for n in z.namelist()}
            files['experiment/results.jsonl']+=b'{}\n';bad=base/'tampered.zip';zip_payload(files,bad)
            with self.assertRaisesRegex(ValueError,'member differs'): cp.verify_local(bad,cp.sha(bad),launch,cp.sha(launch),base/'badpc','EXP-9999',side.name,'chunk_001')

    def test_exact_ack_bytes_changed_identity_and_deadline(self):
        wheel,_=fake_wheel()
        for change in ('bytes','phase','vm','rows','launch','deadline_extension','expired','valid'):
            with self.subTest(change=change),temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
                root,side,out,plan,receipt,ack,*_=fixture_checkpoint(Path(tmp))
                if change=='phase':ack['phase']='chunk_002'
                elif change=='vm':ack['vm']={}
                elif change=='rows':ack['row_seals']={}
                elif change=='launch':ack['accepted_launch_sha256']='0'*64
                elif change=='deadline_extension':
                    receipt['ack_deadline_epoch']+=600
                    (side/'chunk_001_checkpoint_receipt.json').write_bytes(cp.rawjson(receipt))
                raw=cp.rawjson(ack);pin=hashlib.sha256(raw).hexdigest()
                if change=='bytes':raw+=b' '
                timestamp=receipt['ack_deadline_epoch']+(1 if change=='expired' else -1)
                with mock.patch.object(c,'vm_identity',return_value=receipt['checkpoint']['vm']),mock.patch.object(c.time,'time',return_value=timestamp):
                    if change=='valid':
                        c.accept_ack(side,out,plan,1,base64.b64encode(raw).decode(),pin)
                        self.assertEqual((side/'chunk_001_submitted_ack.json').read_bytes(),raw)
                    else:
                        with self.assertRaises(ValueError):c.accept_ack(side,out,plan,1,base64.b64encode(raw).decode(),pin)
                if change=='expired':self.assertTrue((side/'chunk_001_ack_timeout.json').exists())

    def test_no_next_chunk_before_ack_and_no_changed_vm(self):
        wheel,_=fake_wheel()
        with temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
            root,side,out,plan,receipt,ack,_,config,_=fixture_checkpoint(Path(tmp))
            with mock.patch.object(c.base,'invoke',side_effect=AssertionError('No child')):
                with self.assertRaises(FileNotFoundError): c.generate(root,side,out,config,plan,2)
            with mock.patch.object(c,'vm_identity',return_value={'different':'vm'}):
                with self.assertRaisesRegex(ValueError,'Different VM'):c.ensure_vm(side)
            c.save(side/'incomplete.action_started.json',{})
            with self.assertRaisesRegex(ValueError,'Incomplete'):c.no_incomplete_actions(side)

    def test_resume_argv_limit_and_old_artifacts_unchanged(self):
        wheel,_=fake_wheel()
        with temporary() as tmp,mock.patch.object(k,'WHEEL_SHA',hashlib.sha256(wheel).hexdigest()):
            root,side,out,plan,receipt,ack,_,config,_=fixture_checkpoint(Path(tmp))
            c.save(side/'chunk_001_ack_verified.json',{'ack':ack})
            c.save(side/'live_chunk_002_verified.json',{'epoch':time.time(),'vm':ack['vm'],'config_sha256':c.sha(root/k.CONFIG),'inputs_sha256':c.sha(root/k.INPUTS)})
            seen=[]
            def fake_invoke(folder,label,argv,timeout,**kwargs):
                seen.extend(str(x) for x in argv);self.assertEqual(timeout,901);synthetic_output(root,out,10)
            with mock.patch.object(k,'RUNTIME',root),mock.patch.object(c,'vm_identity',return_value=ack['vm']),mock.patch.object(c.base,'invoke',side_effect=fake_invoke):
                c.generate(root,side,out,config,plan,2)
            self.assertIn('--resume',seen);self.assertEqual(seen[seen.index('--limit')+1],'5')

    def test_expired_live_gate_before_any_generation(self):
        with temporary() as tmp:
            base=Path(tmp);root,_,config,plan,_=fixture_bound(base);side=base/'side';side.mkdir()
            c.save(side/'live_chunk_001_verified.json',{'epoch':0})
            with mock.patch.object(c.base,'invoke',side_effect=AssertionError('No child')):
                with self.assertRaisesRegex(ValueError,'expired'):c.generate(root,side,base/'absent',config,plan,1)

    def test_failure_archive_never_authorizes_generation(self):
        with self.assertRaisesRegex(ValueError,'Failure'):cp.verify_local(None,None,None,None,None,None,None,'failure')
        with temporary() as tmp:
            base=Path(tmp);root,_,_,plan,_=fixture_bound(base);side=base/'side';side.mkdir();out=base/'failed';out.mkdir()
            (out/'results.jsonl').write_bytes(b'{"incomplete":')
            orphan=out/'prompts/orphan';orphan.mkdir(parents=True);(orphan/'hidden.npy').write_bytes(b'orphan bytes')
            partial=side/'live_chunk_001/wheel';partial.mkdir(parents=True);(partial/'transformers-5.15.0-py3-none-any.whl').write_bytes(b'partial wheel')
            dest=base/'failure.zip'
            receipt=cp.make_archive(out,side,dest,plan=plan,phase='failure',vm={'artificial':True},source_root=root)
            self.assertIsNone(receipt['checkpoint']['completed_rows']);self.assertTrue(receipt['checkpoint']['failure_evidence_errors'])
            with zipfile.ZipFile(dest) as z:self.assertEqual(z.read('experiment/results.jsonl'),b'{"incomplete":')
            with self.assertRaisesRegex(ValueError,'Failure'):cp.verify_local(dest,cp.sha(dest),None,None,None,None,None,'failure')


if __name__=='__main__': unittest.main(verbosity=2)
