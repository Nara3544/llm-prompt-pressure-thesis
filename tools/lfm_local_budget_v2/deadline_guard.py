"""SETUP-0042: enforce the user's local-compute window on one owned process."""
import argparse
import datetime as dt
import json
from pathlib import Path
import time
import psutil

ROOT = Path(__file__).resolve().parents[2]

def now():
    return dt.datetime.now(dt.timezone.utc)

def verify(args, proc):
    command = proc.cmdline()
    if (abs(proc.create_time() - args.expected_created_at) > 0.001 or
            'tools/lfm_local_budget_v2/generation.py' not in command or
            '--experiment-id' not in command or
            command[command.index('--experiment-id') + 1] != 'EXP-0120' or
            args.expected_parent not in {p.pid for p in proc.parents()}):
        raise RuntimeError('Refusing to control a process with a different identity')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--expected-created-at', type=float, required=True)
    parser.add_argument('--expected-parent', type=int, required=True)
    parser.add_argument('--soft-stop-at', required=True)
    parser.add_argument('--hard-stop-at', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    soft = dt.datetime.fromisoformat(args.soft_stop_at)
    hard = dt.datetime.fromisoformat(args.hard_stop_at)
    if not soft.tzinfo or not hard.tzinfo or soft >= hard:
        raise ValueError('Ordered timezone-aware deadlines required')
    proc = psutil.Process(args.pid)
    verify(args, proc)
    initial = {'pid': proc.pid, 'created_at': proc.create_time(), 'identity_verified': True,
               'soft_stop_at': soft.isoformat(), 'hard_stop_at': hard.isoformat(),
               'setup_id': 'SETUP-0042', 'generation_experiment': 'EXP-0120'}
    if args.dry_run:
        print(json.dumps({'status': 'verified_only', **initial}))
        return
    output = ROOT / 'outputs/coordination/lfm_local_budget_v2/local_deadline_guard'
    output.mkdir(parents=True, exist_ok=False)
    status = {**initial, 'started_at': now().isoformat(), 'status': 'monitoring'}
    def save():
        status['updated_at'] = now().isoformat()
        temporary = output / 'status.tmp'
        temporary.write_text(json.dumps(status, sort_keys=True, indent=2) + '\n', encoding='utf-8')
        temporary.replace(output / 'status.json')
    def event(value):
        with (output / 'events.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps({'at': now().isoformat(), **value}) + '\n')
    soft_count = None
    save()
    event({'event': 'guard_started', **initial})
    try:
        while True:
            try:
                if not proc.is_running():
                    status.update(status='process_exited_before_guard_stop', completed_at=now().isoformat())
                    break
                verify(args, proc)
            except psutil.NoSuchProcess:
                status.update(status='process_exited_before_guard_stop', completed_at=now().isoformat())
                break
            run_path = ROOT / 'outputs/lfm_local_budget_v2/EXP-0120/status.json'
            run = json.loads(run_path.read_text(encoding='utf-8'))
            current = now()
            completed = run.get('completed_prompts', 0)
            status.update(completed_prompts=completed, current_prompt_id=run.get('current_prompt_id'))
            reason = None
            if current >= hard:
                reason = 'hard_deadline_before_user_needs_PC'
            elif current >= soft:
                if soft_count is None:
                    soft_count = completed
                    event({'event': 'soft_window_entered', 'completed_prompts': completed})
                elif completed > soft_count:
                    reason = 'completed_row_observed_in_soft_window'
            if reason:
                verify(args, proc)
                descendants = proc.children(recursive=True)
                status.update(status='stopping_owned_generator', reason=reason, stop_started_at=current.isoformat(),
                              descendant_pids=[p.pid for p in descendants])
                save()
                event({'event': 'stop_requested', 'reason': reason, 'completed_prompts': completed})
                for child in reversed(descendants):
                    try:
                        child.terminate()
                    except psutil.NoSuchProcess:
                        pass
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except psutil.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
                status.update(status='owned_generator_stopped', completed_at=now().isoformat(),
                              all_completed_artifacts_preserved=True, unfinished_prompt_may_be_interrupted=True)
                event({'event': 'generator_stopped', 'reason': reason})
                break
            save()
            time.sleep(2)
    except BaseException as error:
        status.update(status='guard_failed', error=repr(error), completed_at=now().isoformat())
        save()
        raise
    save()
    print(json.dumps(status))

if __name__ == '__main__':
    main()
