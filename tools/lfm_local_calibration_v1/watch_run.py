"""Monitor only the child process launched for a registered local run."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def main():
    import psutil
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',required=True)
    parser.add_argument('--timeout-seconds',type=int,required=True)
    parser.add_argument('--minimum-free-gib',type=float,default=6)
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    command=args.command[1:] if args.command[:1]==['--'] else args.command
    if not command or args.timeout_seconds<=0:
        raise ValueError('Command and positive timeout required')
    root=Path(__file__).resolve().parents[2]
    out=root/'outputs/coordination/lfm_local_calibration'/args.stage
    out.mkdir(parents=True,exist_ok=False)
    initial=psutil.virtual_memory().available/2**30
    if initial<args.minimum_free_gib:
        (out/'status.json').write_text(json.dumps({'status':'preflight_stopped','at':now(),'free_ram_gib':initial,'required_gib':args.minimum_free_gib}),encoding='utf-8')
        raise RuntimeError('Insufficient free RAM before launch: '+str(round(initial,2))+' GiB')
    env=os.environ.copy()
    cache=Path(env['TEMP'])/'lfm-local-calibration-v1'
    env.update(HF_HUB_CACHE=str(cache/'hub'),HF_MODULES_CACHE=str(cache/'modules'),
               HF_HOME=str(cache/'hf_home'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
               TOKENIZERS_PARALLELISM='false',PYTHONUTF8='1')
    status={'stage':args.stage,'started_at':now(),'command':command,'initial_free_ram_gib':initial}
    started=time.monotonic()
    low_count=0
    with (out/'stdout.txt').open('w',encoding='utf-8') as stream:
        child=subprocess.Popen(command,cwd=root,env=env,stdout=stream,stderr=subprocess.STDOUT)
        status.update(pid=child.pid,status='running')
        (out/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
        while child.poll() is None:
            mem=psutil.virtual_memory()
            elapsed=time.monotonic()-started
            item={'at':now(),'elapsed_seconds':elapsed,'free_ram_gib':mem.available/2**30}
            try:
                item['child_rss_bytes']=psutil.Process(child.pid).memory_info().rss
            except psutil.Error:
                pass
            with (out/'resources.jsonl').open('a',encoding='utf-8') as handle:
                handle.write(json.dumps(item)+'\n')
            low_count=low_count+1 if mem.available<1*2**30 else 0
            if elapsed>args.timeout_seconds or low_count>=3:
                status['stop_reason']='wall_time_limit' if elapsed>args.timeout_seconds else 'free_RAM_below_1GiB_three_samples'
                # The PID is the child just created here; no unrelated application is stopped.
                owner=psutil.Process(child.pid)
                for descendant in reversed(owner.children(recursive=True)):
                    try: descendant.terminate()
                    except psutil.Error: pass
                owner.terminate()
                try: child.wait(timeout=20)
                except subprocess.TimeoutExpired: child.kill()
                break
            time.sleep(5)
        status.update(status='completed' if child.returncode==0 else 'failed',
                      returncode=child.wait(),completed_at=now(),runtime_seconds=time.monotonic()-started)
        (out/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    print(json.dumps(status))
    raise SystemExit(0 if status['returncode']==0 else 1)

if __name__=='__main__':
    main()
