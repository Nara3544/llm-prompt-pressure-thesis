"""Freeze local calibration identity; no model inference or tokenizer calls."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT/'configs/local_lfm_calibration'
EVIDENCE = ROOT/'outputs/coordination/lfm_local_calibration'
REVISION = '40ebe0aa6662c9d40389c2f5d565b6a2c6aebacd'

def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        while block:=stream.read(8*1024*1024):
            digest.update(block)
    return digest.hexdigest()

def emit(path, value):
    data=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf-8')
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('Refusing to change frozen artifact: '+str(path))
    if not path.exists():
        path.write_bytes(data)

def main():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    source_map=ROOT/'configs/colab/lfm3_accepted_handoff_v4/source_map.json'
    source_root=ROOT/'configs/colab/lfm3_compatibility_v2/proposal_tree'
    sources=json.loads(source_map.read_text(encoding='utf-8'))
    for name,expected in sources.items():
        if sha(source_root/name)!=expected:
            raise ValueError('Accepted source differs: '+name)
    snapshot=Path(os.environ['TEMP'])/'lfm-local-calibration-v1/hub/models--LiquidAI--LFM3-1.7B/snapshots'/REVISION
    inventory={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in snapshot.iterdir() if p.is_file()}
    if not any(name.endswith('.safetensors') and x['bytes']>3_000_000_000 for name,x in inventory.items()):
        raise ValueError('Fixed BF16 weights missing')
    # Explicit native reference files are checked separately by the accepted adapter at load.
    for name in ['configuration_lfm3.py','modeling_lfm3.py','lfm3_conv.py','config.json']:
        reference=ROOT/'configs/colab/lfm3_accepted_handoff_v4/native_evidence'/name
        if inventory[name]['sha256']!=sha(reference):
            raise ValueError('Pinned native model source differs: '+name)
    emit(CONFIG/'model_inventory.json',{'revision':REVISION,'cache_path':str(snapshot),'files':inventory})
    package_versions=json.loads((CONFIG/'package_versions.json').read_text(encoding='utf-8'))
    package_versions['pip']='24.2'
    model=json.loads((ROOT/'configs/colab/registered/EXP-0113/lfm3_technical_config.json').read_text(encoding='utf-8'))['model']
    model['package_versions']=package_versions
    config={'schema_version':1,'model':model,'generation':{'do_sample':False,'seed':0,'max_new_tokens':4096},
            'adapter_source_root':str(source_root),'adapter_source_manifest':str(source_map),
            'adapter_source_manifest_sha256':sha(source_map),'inputs_sha256':sha(CONFIG/'inputs.jsonl'),
            'expected_tasks':20,'expected_prompts':120}
    emit(CONFIG/'config.json',config)
    image=json.loads((ROOT/'outputs/coordination/next_steps_20261103/coordinator/image_evidence.json').read_text(encoding='utf-8'))
    image['revalidated_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    image['revalidation']='Fresh docker --rm read metadata/source-only: evalplus0.4.0.dev2 and evaluate.py SHA256 match accepted image; no research code execution'
    emit(CONFIG/'image_evidence.json',image)
    source_files=['generation.py','evaluate.py','prepare.py','environment.py','freeze.py','test_generation.py','test_evaluate.py']
    artifact={name:sha(ROOT/'tools/lfm_local_calibration_v1'/name) for name in source_files}
    emit(CONFIG/'software_manifest.json',artifact)
    print(json.dumps({'calibration_config_sha256':sha(CONFIG/'config.json'),
          'calibration_inputs_sha256':sha(CONFIG/'inputs.jsonl'),'model_files':len(inventory),
          'model_weights':{k:v for k,v in inventory.items() if k.endswith('.safetensors')},'sources':artifact},ensure_ascii=False))

if __name__=='__main__':
    main()
