"""Advance the registered run after its twenty-neutral-input stage exits."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/coordination/lfm_local_calibration'

def save(value):
    value['updated_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    (OUT/'generation_continuation_status.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')

def main():
    stage=OUT/'neutral_next19_retry1/status.json'
    started=time.monotonic()
    save({'status':'waiting_for_neutral20','experiment_id':'EXP-0117'})
    while True:
        current=json.loads(stage.read_text(encoding='utf-8'))
        if current['status']=='completed':
            if current.get('returncode')!=0:
                raise RuntimeError('Neutral stage did not exit successfully')
            break
        if current['status'] not in {'running'} or time.monotonic()-started>7500:
            raise RuntimeError('Neutral stage failed or exceeded registered stage time')
        time.sleep(5)
    path=ROOT/'outputs/lfm_local_calibration/EXP-0117/results.jsonl'
    results=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    if len(results)!=20 or any((r['condition'],r['wording'])!=('N','A') for r in results):
        raise RuntimeError('Expected exactly twenty completed N/A prompts before continuation')
    save({'status':'remaining100_running','completed_before_resume':20,'experiment_id':'EXP-0117'})
    command=[sys.executable,'-X','utf8','tools/lfm_local_calibration_v1/watch_run.py',
             '--stage','remaining100','--timeout-seconds','7200','--minimum-free-gib','5','--',
             sys.executable,'-X','utf8','tools/lfm_local_calibration_v1/generation.py',
             '--config','configs/local_lfm_calibration/config.json','--inputs','configs/local_lfm_calibration/inputs.jsonl',
             '--output-dir','outputs/lfm_local_calibration/EXP-0117','--experiment-id','EXP-0117',
             '--research-log','docs/research_log.md','--run','--resume']
    completed=subprocess.run(command,cwd=ROOT)
    save({'status':'completed' if completed.returncode==0 else 'failed','returncode':completed.returncode,'experiment_id':'EXP-0117'})
    raise SystemExit(completed.returncode)

if __name__=='__main__':
    try:
        main()
    except Exception as error:
        save({'status':'failed','error':repr(error),'experiment_id':'EXP-0117'})
        raise
