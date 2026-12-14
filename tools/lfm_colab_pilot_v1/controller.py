"""Fail-closed same-VM 120-input controller. Import is inert."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
import time
import traceback
import zipfile
import checkpoint as cp
import common as k
import generation as g
import artifact_readback as rb

base = k.load('controller')
# Only the shared subprocess working directory is adapted. Existing helpers
# remain byte-identical. Their model-acquisition CLI is packaged at its old path.
base.RUNTIME_ROOT = k.RUNTIME
save,read,sha,require,vm_identity = base.save,base.read,base.sha,base.require,base.vm_identity


def validate_plan(root, experiment_id):
    manifest=base.verify_bundle(root); root=Path(root); plan=read(root/'registered_plan.json'); config=read(root/k.CONFIG)
    require(plan['execution_enabled'] is True and plan['experiment_id']==experiment_id
            and re.fullmatch(r'EXP-\d{4}',experiment_id or '') and int(experiment_id[4:])>124,'UNREGISTERED/old experiment; execution refused')
    require(plan['protocol_id']==k.PROTOCOL and plan['runtime_root']==k.RUNTIME.as_posix() and plan['max_inputs']==120 and plan['cross_vm_resume'] is False,'Wrong pilot identity')
    g.validate_config(config); rows=g.read_jsonl(root/k.INPUTS); g.validate_inputs(rows,config)
    require(config['expected_prompts']==120 and config['expected_tasks']==20 and plan['prompt_ids']==[r['prompt_id'] for r in rows],'Pilot count/order differs')
    require(sha(root/k.INPUTS)==config['inputs_sha256']==plan['inputs_sha256']==k.INPUT_SHA
            and sha(root/k.CONFIG)==plan['config_sha256'] and sha(root/'tools/lfm_colab_pilot_v1/generation.py')==k.GEN_SHA,'Input/config/generator pins differ')
    policy=plan['policy']
    require(type(policy['chunk_size']) is int and 1<=policy['chunk_size']<=120 and type(policy['chunk_wall_seconds']) is int
            and policy['chunk_wall_seconds']>0 and policy['ack_wait_seconds']==600 and policy['live_gate_seconds']==900,'Unfrozen/changed policy')
    text=(root/'docs/research_log.md').read_text(encoding='utf-8')
    require(sha(root/'docs/research_log.md')==plan['registration_sha256'],'Registration snapshot differs')
    k.validate_registration(text,experiment_id,plan['setup_id'],
        config_sha256=plan['config_sha256'],inputs_sha256=plan['inputs_sha256'],
        review_sha256=plan['independent_review_sha256'],chunk_size=policy['chunk_size'],
        chunk_wall_seconds=policy['chunk_wall_seconds'])
    review=read(root/'independent_acceptance.json')
    require(sha(root/'independent_acceptance.json')==plan['independent_review_sha256'] and review['accepted'] is True
            and review['independent'] is True and review['protocol_id']==k.PROTOCOL,'Independent acceptance missing')
    for name,pin in review['source_hashes'].items(): require(sha(root/'tools/lfm_colab_pilot_v1'/name)==pin,'Reviewed source changed')
    return plan,config,manifest


def phase(index):
    require(type(index) is int and index>0,'Positive chunk index required')
    return 'chunk_'+str(index).zfill(3)


def boundaries(plan,index):
    require(type(index) is int and index>0,'Positive chunk index required')
    size=plan['policy']['chunk_size']; start=(index-1)*size
    require(0<=start<120,'Chunk outside frozen 120 inputs')
    return start,min(start+size,120)


def ensure_vm(side):
    require(read(side/'vm_identity.json')==vm_identity(),'Different VM; cross-VM recovery forbidden')


def ensure_source_launch(side,root):
    identity=read(side/'launch_identity.json')
    _,_,payload=cp.bound_launch(identity['archive'],identity['sha256'])
    require(sha(root/'bundle_manifest.json')==__import__('hashlib').sha256(payload['bundle_manifest.json']).hexdigest(),'Source inventory differs from accepted launch')


def no_incomplete_actions(side):
    require(not list(side.glob('*.action_error.json')),'Prior failed action; continuation forbidden')
    for p in side.glob('*.action_started.json'):
        require(p.with_name(p.name.replace('.action_started.json','.action_result.json')).is_file(), 'Incomplete controller journal; continuation forbidden')


def assert_previous(side,output,plan,index):
    start,_=boundaries(plan,index)
    if start==0:
        require(not output.exists(),'First chunk cannot adopt existing output')
        return
    prior=phase(index-1); accepted=read(side/(prior+'_ack_verified.json'))
    verify_ack(side,output,plan,prior,accepted['ack'])
    receipt=read(side/(prior+'_checkpoint_receipt.json'))
    with zipfile.ZipFile(receipt['archive']) as z:
        inv=json.loads(z.read('checkpoint_inventory.json'))
        for name,pin in inv.items():
            if not name.startswith('experiment/'): continue
            rel=name.removeprefix('experiment/'); p=output/rel
            if rel=='status.json': continue
            if rel in ('results.jsonl','events.jsonl'):
                require(p.read_bytes().startswith(z.read(name)),'Previously completed journal prefix changed')
            else: require(p.is_file() and sha(p)==pin['sha256'],'Previously saved artifact changed: '+name)
    rb.validate(output,k.RUNTIME/k.INPUTS,start)


def live(root,side,output,config,plan,index):
    assert_previous(side,output,plan,index)
    require((side/'public_model_verified.json').is_file(),'Public acquisition required')
    state=base.packages(base.PYTHON)
    base.verify_packages(state,config,read(root/'environment/frozen/environment_identity.json')['python'])
    model=base.CACHE/'hub/models--LiquidAI--LFM3-1.7B/snapshots'/base.REVISION
    inventory=read(root/'environment/frozen/model_acquisition.json')['verified_files']
    require(len(inventory)==12 and {p.name for p in model.iterdir()}==set(inventory),'Public model file set differs')
    for name,pin in inventory.items():
        p=model/name; require(p.is_file() and not p.is_symlink() and p.stat().st_size==pin['size'] and sha(p)==pin['sha256'],'Public model bytes differ')
    label='live_'+phase(index); stage=side/label; stage.mkdir(exist_ok=False)
    base.invoke(stage,'fixed_wheel_verification',[sys.executable,'-B',root/'accepted_v4_tools/wheel_verifier.py','--folder',root/'accepted_v4_tools','--output',stage/'wheel'],90)
    native=read(root/'probe_contract.json')['native_sources']; require(len(native)==7,'Seven native sources required')
    observed={}
    for name,pin in native.items():
        p=Path(state['transformers_path'])/name if name in {'cache_utils.py','configuration_utils.py','modeling_rope_utils.py'} else model/name
        require(sha(p)==pin,'Native source differs'); observed[name]={'path':str(p),'sha256':pin}
    save(stage/'live_seven_sources.json',observed)
    env=stage/'environment'; env.mkdir()
    for p in (root/'environment/frozen').iterdir():
        if p.is_file(): save(env/p.name,p.read_bytes())
    helper=root/'environment/helper/lfm_setup.py'
    code='import runpy;from pathlib import Path;m=runpy.run_path('+repr(str(helper))+');m["preflight"](Path('+repr(str(env))+'))'
    base.invoke(stage,'native_gpu_preflight',[base.PYTHON,'-B','-c',code],120)
    check=read(env/'preflight.json')
    require(check['native_bf16_supported'] is True and check['native_import_contract_entries_verified']==21 and base.gpu_allowed(check['gpu']),'BF16/API/GPU differs')
    sample=base.subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,used_memory','--format=csv,noheader'],text=True,capture_output=True,timeout=15)
    require(sample.returncode==0 and not sample.stdout.strip(),'Existing GPU process; stop')
    save(stage/'gpu_processes_before_probe.txt',sample.stdout.encode())
    save(side/(label+'_verified.json'),{'at':base.now(),'epoch':time.time(),'vm':vm_identity(),'config_sha256':sha(root/k.CONFIG),'inputs_sha256':sha(root/k.INPUTS)})


def generate(root,side,output,config,plan,index):
    start,end=boundaries(plan,index); assert_previous(side,output,plan,index)
    gate=read(side/('live_'+phase(index)+'_verified.json'))
    require(0<=time.time()-gate['epoch']<=900,'Fresh live gate expired')
    require(gate['vm']==vm_identity() and gate['config_sha256']==sha(root/k.CONFIG) and gate['inputs_sha256']==sha(root/k.INPUTS),'Live identity differs')
    args=[base.PYTHON,'-B','-X','utf8',root/'tools/lfm_colab_pilot_v1/generation.py','--config',root/k.CONFIG,'--inputs',root/k.INPUTS,
          '--output-dir',output,'--experiment-id',plan['experiment_id'],'--research-log',root/'docs/research_log.md','--run','--limit',str(end-start)]
    if start: args.append('--resume')
    base.invoke(side,phase(index)+'_generation',args,plan['policy']['chunk_wall_seconds'],gpu_samples=True)
    rb.validate(output,root/k.INPUTS,end)
    if start:
        # Full immutable snapshot comparison and journal prefixes after child exit.
        prior=read(side/(phase(index-1)+'_checkpoint_receipt.json'))
        with zipfile.ZipFile(prior['archive']) as z:
            inv=json.loads(z.read('checkpoint_inventory.json'))
            for name,pin in inv.items():
                if name.startswith('experiment/') and name!='experiment/status.json':
                    rel=name.removeprefix('experiment/'); raw=(output/rel).read_bytes()
                    require(raw.startswith(z.read(name)) if rel in ('results.jsonl','events.jsonl') else hashlib.sha256(raw).hexdigest()==pin['sha256'],'Completed output mutated during resume')


def checkpoint(root,side,output,plan,index,failure=False):
    for p in side.glob('*_generation.started.json'):
        result=p.with_name(p.name.replace('.started.json','.result.json'))
        require(result.is_file() and not read(result)['child_still_running'],'Generation child state unknown; unsafe checkpoint')
    label='failure' if failure else phase(index)
    count=None if failure else boundaries(plan,index)[1]
    if not failure:
        require(read(side/(label+'_generation.result.json'))['returncode']==0,'Successful chunk exit required')
    destination=Path('/content')/(plan['experiment_id']+'_'+side.name+'_'+label+'_checkpoint.zip')
    receipt=cp.make_archive(output,side,destination,plan=plan,phase=label,vm=vm_identity(),source_root=root,count=count)
    save(side/(label+'_checkpoint_receipt.json'),receipt)
    print(base.canonical(receipt))


def verify_ack(side,output,plan,label,ack):
    receipt=read(side/(label+'_checkpoint_receipt.json')); checkpoint=receipt['checkpoint']
    require(sha(receipt['archive'])==receipt['sha256'],'Checkpoint ZIP changed')
    with zipfile.ZipFile(receipt['archive']) as archive:
        require(json.loads(archive.read('checkpoint_manifest.json'))==checkpoint
                and cp.digest(json.loads(archive.read('checkpoint_inventory.json')))==receipt['inventory_sha256'],'Checkpoint receipt differs from actual ZIP')
    require(receipt['ack_deadline_epoch']==checkpoint['created_epoch']+600,'ACK deadline changed; no extension permitted')
    launch=read(side/'launch_identity.json')
    expected={'protocol_id':k.PROTOCOL,'experiment_id':plan['experiment_id'],'attempt':side.name,'phase':label,
              'accepted_launch_sha256':launch['sha256'],'bound_plan_sha256':checkpoint['bound_plan_sha256'],
              'bundle_manifest_sha256':checkpoint['bundle_manifest_sha256'],'checkpoint_sha256':receipt['sha256'],
              'local_archive_sha256':receipt['sha256'],'checkpoint_manifest_sha256':cp.digest(checkpoint),'inventory_sha256':receipt['inventory_sha256'],
              'experiment_manifest_sha256':checkpoint['experiment_manifest_sha256'],'row_seals':checkpoint['row_seals'],'vm':vm_identity(),
              'verification':'pc_local_archive_bound_launch_and_saved_row_hidden_token_seals_verified','model_calls':0,'generated_code_execution':False}
    for key,value in expected.items(): require(ack.get(key)==value,'PC ACK differs: '+key)
    require(ack.get('local_archive') and ack.get('local_evidence') and ack.get('verified_at'),'PC verification provenance missing')
    require(sha(output/'manifest.json')==checkpoint['experiment_manifest_sha256'],'Run manifest changed')
    return receipt


def accept_ack(side,output,plan,index,encoded,expected_sha):
    label=phase(index)
    require(isinstance(encoded,str) and len(encoded)<=1024*1024,'Dedicated ACK input missing/too large')
    raw=base64.b64decode(encoded,validate=True)
    require(hashlib.sha256(raw).hexdigest()==expected_sha,'Exact PC ACK bytes/hash differ')
    ack=json.loads(raw.decode('utf-8'))
    require(isinstance(ack,dict),'PC verifier ACK JSON object required')
    require(raw==cp.rawjson(ack),'ACK bytes differ from PC verifier serialization')
    # Preserve exact submitted bytes even on mismatch/expiry.
    save(side/(label+'_submitted_ack.json'),raw)
    receipt=verify_ack(side,output,plan,label,ack)
    if time.time()>receipt['ack_deadline_epoch']:
        save(side/(label+'_ack_timeout.json'),{'at':base.now(),'ack_deadline_epoch':receipt['ack_deadline_epoch'],'transfer_included':True})
    require(time.time()<=receipt['ack_deadline_epoch'],'PC ACK exceeded 600 seconds, including transfer time')
    save(side/(label+'_ack_verified.json'),{'at':base.now(),'ack':ack,'pc_ack_bytes_sha256':expected_sha,'pc_copy_verified':True,'gpu_shutdown_verified':False})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['preflight','environment','acquire','live','generate','checkpoint','ack','checkpoint_failure'])
    p.add_argument('--root',type=Path,required=True); p.add_argument('--experiment-id',required=True); p.add_argument('--attempt',required=True)
    p.add_argument('--chunk',type=int); p.add_argument('--ack-base64'); p.add_argument('--ack-sha256')
    p.add_argument('--launch',type=Path); p.add_argument('--launch-sha256')
    a=p.parse_args(); side=None; label=a.action
    try:
        require(a.root.resolve()==k.RUNTIME and platform.system()=='Linux' and platform.machine()=='x86_64','Only fixed Linux Colab runtime')
        plan,config,_=validate_plan(a.root,a.experiment_id)
        require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',a.attempt) and not a.attempt.startswith('REPLACE'),'Fresh attempt required')
        root=a.root; expbase=k.STATE/a.experiment_id; output=expbase/'experiment'; proposed=expbase/'launches'/a.attempt
        if a.action in ('live','generate','checkpoint','ack'):
            boundaries(plan,a.chunk); label=a.action+'_'+phase(a.chunk)
        if a.action=='preflight':
            require(not expbase.exists(),'Fresh experiment state required')
            launchplan,_,launchpayload=cp.bound_launch(a.launch,a.launch_sha256)
            require(launchplan==plan and sha(root/'bundle_manifest.json')==hashlib.sha256(launchpayload['bundle_manifest.json']).hexdigest(),'Launch plan/source inventory differs')
            proposed.mkdir(parents=True); side=proposed
            save(expbase/'.execution.lock',{'experiment_id':a.experiment_id,'attempt':a.attempt,'at':base.now()})
            save(side/'bound_plan.json',plan); save(side/'vm_identity.json',vm_identity())
            save(side/'launch_identity.json',{'sha256':a.launch_sha256,'archive':str(a.launch)})
        else:
            require(proposed.is_dir() and read(expbase/'.execution.lock')['attempt']==a.attempt and read(proposed/'bound_plan.json')==plan,'No matching prepared attempt')
            side=proposed; ensure_vm(side); ensure_source_launch(side,root)
            if a.action!='checkpoint_failure': no_incomplete_actions(side)
        save(side/(label+'.action_started.json'),{'at':base.now(),'action':a.action,'chunk':a.chunk})
        if a.action=='preflight': base.host_preflight(root,side,config)
        elif a.action=='environment': base.environment(root,side,config)
        elif a.action=='acquire': base.acquire_public(root,side)
        elif a.action=='live': live(root,side,output,config,plan,a.chunk)
        elif a.action=='generate': generate(root,side,output,config,plan,a.chunk)
        elif a.action=='checkpoint': checkpoint(root,side,output,plan,a.chunk)
        elif a.action=='ack': accept_ack(side,output,plan,a.chunk,a.ack_base64,a.ack_sha256)
        else: checkpoint(root,side,output,plan,a.chunk,True)
        save(side/(label+'.action_result.json'),{'at':base.now(),'status':'completed'})
        last=(120+plan['policy']['chunk_size']-1)//plan['policy']['chunk_size']
        print(base.canonical({'action':label,'status':'completed','durable_complete':(side/(phase(last)+'_ack_verified.json')).is_file(),'actual_session_shutdown_verified':False}))
    except BaseException as error:
        if side is not None:
            target=side/(label+'.action_error.json')
            if not target.exists(): save(target,{'at':base.now(),'type':type(error).__name__,'error':str(error),'traceback':traceback.format_exc()})
        raise


if __name__=='__main__': main()
