"""Cumulative checkpoints and PC-only ACK creation. No model/code execution."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile
import common as k
import generation as g
import artifact_readback as rb

shared = k.load('checkpoint')
canonical, digest, sha, read = shared.canonical, shared.digest, shared.sha, shared.read
MAX_ARCHIVE = 256 * 1024**2  # bounded cumulative 120-row payload; never model weights
BOUND = ('registered_plan.json', k.CONFIG, k.INPUTS)


def require(ok, why):
    if not ok: raise ValueError(why)


def members(z):
    # Keep the accepted path/duplicate/symlink checks; only cumulative size grows.
    shared.MAX_ARCHIVE = MAX_ARCHIVE
    return shared.members(z)


def utcnow(): return datetime.now(timezone.utc).isoformat()
def rawjson(v): return (canonical(v)+'\n').encode()


def bound_launch(path, pin):
    require(sha(path) == pin, 'Independently retained launch SHA differs')
    with zipfile.ZipFile(path) as z:
        names = members(z); bundle = json.loads(z.read('bundle_manifest.json'))
        require(set(names) == set(bundle['members']) | {'bundle_manifest.json'}, 'Launch inventory differs')
        for name,info in bundle['members'].items():
            raw=z.read(name)
            require(len(raw)==info['bytes'] and hashlib.sha256(raw).hexdigest()==info['sha256'], 'Launch member differs')
        plan=json.loads(z.read('registered_plan.json'))
        require(plan.get('execution_enabled') is True and plan.get('protocol_id')==k.PROTOCOL, 'UNREGISTERED/wrong launch')
        return plan,bundle,{n:z.read(n) for n in names}


def wheel_evidence(files, *, native_sources):
    """Validate each original stage receipt against its actual shared wheel."""
    refs=json.loads(files['deduplicated_members.json'])
    for name,pin in refs.items():
        require(name.startswith('launch/live_chunk_') and name.endswith('/wheel/transformers-5.15.0-py3-none-any.whl'), 'Unexpected wheel reference')
        require(pin['sha256']==k.WHEEL_SHA and pin['object']=='objects/'+k.WHEEL_SHA+'.whl', 'Unpinned wheel object')
        raw=files[pin['object']]
        require(len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==k.WHEEL_SHA, 'Actual wheel bytes differ')
        receipt=json.loads(files[name.rsplit('/',1)[0]+'/wheel_receipt.json'])
        require(receipt['wheel_verified'] is True and receipt['wheel_sha256']==k.WHEEL_SHA
                and receipt['url']==k.WHEEL_URL and receipt['wheel_bytes']==len(raw), 'Stage wheel receipt differs')
        expected={n:native_sources[n] for n in ('cache_utils.py','configuration_utils.py','modeling_rope_utils.py')}
        require(receipt['source_sha256']==expected, 'Stage wheel/native source correspondence differs')
        require(receipt['archive_sha256']==k.PINS['configs/colab/lfm3_accepted_handoff_v4/lfm3_accepted_96fd0ed6_source_only.zip']
                and receipt['handoff_inventory_sha256']==k.PINS['configs/colab/lfm3_accepted_handoff_v4/handoff_inventory.json'], 'Stage wheel accepted-source provenance differs')
        stage=name.split('/wheel/')[0]
        live_native=json.loads(files[stage+'/live_seven_sources.json'])
        require(set(live_native)==set(native_sources) and all(live_native[n]['sha256']==pin for n,pin in native_sources.items()),'Stage seven native source mapping differs')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for n,pinsha in expected.items():
                member='transformers/'+n
                require(z.namelist().count(member)==1 and hashlib.sha256(z.read(member)).hexdigest()==pinsha, 'Wheel source bytes differ')
    objects={n for n in files if n.startswith('objects/')}
    require(objects=={r['object'] for r in refs.values()}, 'Orphan shared wheel object')
    receipts={n.rsplit('/',1)[0]+'/transformers-5.15.0-py3-none-any.whl' for n in files if n.endswith('/wheel/wheel_receipt.json')}
    require(receipts==set(refs), 'Missing/extra per-stage wheel verification')
    return refs


def make_archive(output, side, destination, *, plan, phase, vm, source_root, count=None):
    output,side,destination,source_root=map(Path,(output,side,destination,source_root))
    require(not destination.exists(), 'Checkpoint exists; no overwrite')
    require(phase=='failure' or phase.startswith('chunk_'), 'Wrong phase')
    failure_errors=[]
    try:
        rows=g.read_jsonl(output/'results.jsonl') if (output/'results.jsonl').exists() else []
        require(all('prompt_id' in r and 'result_sha256' in r for r in rows),'Unsealed result row')
    except (ValueError,KeyError) as error:
        if phase!='failure': raise
        rows=[]; failure_errors.append('Result journal invalid; raw bytes retained: '+str(error))
    if phase!='failure':
        require(len(rows)==count, 'Completed-prefix count differs')
        rb.validate(output,source_root/k.INPUTS,count)
    files={}
    for base,label in ((output,'experiment'),(side,'launch')):
        if not base.exists(): continue
        for p in sorted(base.rglob('*')):
            require(not p.is_symlink(), 'Checkpoint symlink refused')
            if p.is_file(): files[label+'/'+p.relative_to(base).as_posix()]=p.read_bytes()
    refs={}
    for name in list(files):
        if name.endswith('.whl'):
            raw=files[name]; pin=hashlib.sha256(raw).hexdigest()
            if pin!=k.WHEEL_SHA and phase=='failure':
                failure_errors.append('Unverified/partial wheel retained at original path: '+name)
                continue
            require(pin==k.WHEEL_SHA,'Unverified/partial wheel cannot be deduplicated')
            del files[name]
            obj='objects/'+pin+'.whl'; files[obj]=raw
            refs[name]={'object':obj,'sha256':pin,'bytes':len(raw)}
    files['deduplicated_members.json']=rawjson(refs)
    contract=read(source_root/'probe_contract.json')
    try: wheel_evidence(files,native_sources=contract['native_sources'])
    except (ValueError,KeyError,zipfile.BadZipFile) as error:
        if phase!='failure': raise
        failure_errors.append('Wheel evidence invalid; raw artifacts retained: '+str(error))
    for name in BOUND: files['bound/'+name]=(source_root/name).read_bytes()
    cp={'schema_version':1,'protocol_id':k.PROTOCOL,'experiment_id':plan['experiment_id'],'attempt':side.name,
        'phase':phase,'completed_rows':len(rows) if phase!='failure' else None,'parsed_result_rows':len(rows),
        'failure_evidence_errors':failure_errors,'vm':vm,'config_sha256':plan['config_sha256'],'inputs_sha256':plan['inputs_sha256'],
        'experiment_manifest_sha256':sha(output/'manifest.json') if (output/'manifest.json').exists() else None,
        'row_seals':{r['prompt_id']:r['result_sha256'] for r in rows},'bound_plan_sha256':sha(source_root/'registered_plan.json'),
        'bundle_manifest_sha256':sha(source_root/'bundle_manifest.json'),'at':utcnow(),'created_epoch':__import__('time').time(),
        'durable_copy_confirmed':False,'excluded':['model weights','venv','this receipt','later ACK/shutdown','Notebook outputs']}
    files['checkpoint_manifest.json']=rawjson(cp)
    inventory={n:{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(files.items())}
    files['checkpoint_inventory.json']=rawjson(inventory)
    require(sum(map(len,files.values()))<=MAX_ARCHIVE,'Cumulative checkpoint size ceiling exceeded')
    with destination.open('xb') as stream:
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
            for name,raw in sorted(files.items()):
                info=zipfile.ZipInfo(name,(2026,11,5,0,0,0)); info.create_system=3; info.external_attr=0o100644<<16; info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,raw)
        stream.flush(); os.fsync(stream.fileno())
    return {'archive':str(destination),'sha256':sha(destination),'bytes':destination.stat().st_size,'checkpoint':cp,
            'inventory_sha256':digest(inventory),'ack_deadline_epoch':cp['created_epoch']+600,'pc_copy_verified':False}


def verify_local(archive_path, expected_sha, launch_path, launch_sha, dest, experiment_id, attempt, phase):
    require(phase!='failure','Failure archive cannot authorize generation')
    require(sha(archive_path)==expected_sha,'Downloaded checkpoint SHA differs')
    plan,bundle,bound=bound_launch(launch_path,launch_sha)
    require(plan['experiment_id']==experiment_id,'Wrong experiment')
    dest=Path(dest); require(not dest.exists(),'PC evidence destination exists')
    with zipfile.ZipFile(archive_path) as z:
        names=members(z); inv=json.loads(z.read('checkpoint_inventory.json'))
        require(set(names)==set(inv)|{'checkpoint_inventory.json'},'Checkpoint inventory differs')
        files={n:z.read(n) for n in names}
        for n,pin in inv.items(): require(len(files[n])==pin['bytes'] and hashlib.sha256(files[n]).hexdigest()==pin['sha256'],'Checkpoint member differs')
    cp=json.loads(files['checkpoint_manifest.json'])
    for name in BOUND: require(files['bound/'+name]==bound[name],'Checkpoint differs from accepted launch')
    count=cp['completed_rows']; size=plan['policy']['chunk_size']
    require(type(count) is int and 1<=count<=120 and (count%size==0 or count==120),'Wrong cumulative boundary')
    require(phase=='chunk_'+str((count+size-1)//size).zfill(3),'Wrong phase/count')
    require(cp['protocol_id']==k.PROTOCOL and cp['experiment_id']==experiment_id and cp['attempt']==attempt and cp['phase']==phase,'Checkpoint identity differs')
    require(cp['config_sha256']==plan['config_sha256'] and cp['inputs_sha256']==plan['inputs_sha256']
            and cp['bound_plan_sha256']==hashlib.sha256(bound['registered_plan.json']).hexdigest()
            and cp['bundle_manifest_sha256']==hashlib.sha256(bound['bundle_manifest.json']).hexdigest(),'Checkpoint bound pins differ')
    contract=json.loads(bound['probe_contract.json'])
    refs=wheel_evidence(files,native_sources=contract['native_sources'])
    stages=(count+size-1)//size
    require(set(refs)=={'launch/live_chunk_'+str(i).zfill(3)+'/wheel/transformers-5.15.0-py3-none-any.whl' for i in range(1,stages+1)},'One wheel receipt per completed live gate required')
    dest.mkdir(parents=True)
    for n,raw in files.items():
        p=dest/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(raw)
    verification=rb.validate(dest/'experiment',dest/('bound/'+k.INPUTS),count)
    manifest=read(dest/'experiment/manifest.json'); config=json.loads(bound[k.CONFIG]); inputs=g.read_jsonl(dest/('bound/'+k.INPUTS))
    require(manifest['experiment_id']==experiment_id and manifest['config']==config and manifest['input_rows_sha256']==digest(inputs)
            and manifest['generation_source_sha256']==k.GEN_SHA and sha(dest/'experiment/manifest.json')==cp['experiment_manifest_sha256'],'Experiment manifest differs')
    require({n:manifest[n] for n in ('hostname','python','platform')}=={n:cp['vm'][n] for n in ('hostname','python','platform')},'Manifest VM differs')
    require(read(dest/'launch/vm_identity.json')==cp['vm'],'Checkpoint launch VM differs')
    require(read(dest/'launch/launch_identity.json')['sha256']==launch_sha and read(dest/'launch/bound_plan.json')==plan,'PC accepted launch identity differs')
    rows=g.read_jsonl(dest/'experiment/results.jsonl')
    require({r['prompt_id']:r['result_sha256'] for r in rows}==cp['row_seals'],'Row seals differ')
    return {'schema_version':1,'protocol_id':k.PROTOCOL,'experiment_id':experiment_id,'attempt':attempt,'phase':phase,
            'accepted_launch_sha256':launch_sha,'bound_plan_sha256':cp['bound_plan_sha256'],'bundle_manifest_sha256':cp['bundle_manifest_sha256'],
            'checkpoint_sha256':expected_sha,'local_archive_sha256':sha(archive_path),'checkpoint_manifest_sha256':digest(cp),
            'inventory_sha256':digest(inv),'experiment_manifest_sha256':cp['experiment_manifest_sha256'],'row_seals':cp['row_seals'],'vm':cp['vm'],
            'verification':'pc_local_archive_bound_launch_and_saved_row_hidden_token_seals_verified','verified_at':utcnow(),
            'local_archive':str(Path(archive_path).resolve()),'local_evidence':str(dest.resolve()),'saved_artifact_readback':verification,
            'model_calls':0,'generated_code_execution':False,'gpu_shutdown_verified':False}


def write_ack(result, path):
    raw=rawjson(result); path=Path(path)
    with path.open('xb') as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    require(path.read_bytes()==raw,'PC ACK readback differs')
    # Paste THIS JSON text, not a Python assignment. Notebook encodes exact bytes.
    print(raw.decode(),end=''); print('ACK_SHA256='+hashlib.sha256(raw).hexdigest())
    return raw


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('archive','launch','output','ack-output'): p.add_argument('--'+n,type=Path,required=True)
    for n in ('expected-sha256','launch-sha256','experiment-id','attempt','phase'): p.add_argument('--'+n,required=True)
    p.add_argument('--confirm-local-copy',action='store_true',required=True)
    a=p.parse_args()
    require(not a.ack_output.exists(),'ACK output exists')
    result=verify_local(a.archive,a.expected_sha256,a.launch,a.launch_sha256,a.output,a.experiment_id,a.attempt,a.phase)
    write_ack(result,a.ack_output)
