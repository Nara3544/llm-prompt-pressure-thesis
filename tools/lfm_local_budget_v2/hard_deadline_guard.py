"""SETUP-0044: hard stop independent of progress files or optional logging."""
import argparse
import datetime as dt
import json
from pathlib import Path
import threading
import time
import psutil

ROOT = Path(__file__).resolve().parents[2]

def verify(proc, args, initial=False):
    command = proc.cmdline()
    if (abs(proc.create_time() - args.expected_created_at) > 0.001 or
            'tools/lfm_local_budget_v2/generation.py' not in command or
            '--experiment-id' not in command or
            command[command.index('--experiment-id') + 1] != 'EXP-0120'):
        raise RuntimeError('Process birth or exact registered command differs; no signal sent')
    if initial and args.expected_parent not in {p.pid for p in proc.parents()}:
        raise RuntimeError('Initial process ownership not established; no signal sent')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--expected-created-at', type=float, required=True)
    parser.add_argument('--expected-parent', type=int, required=True)
    parser.add_argument('--hard-stop-at', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    deadline = dt.datetime.fromisoformat(args.hard_stop_at)
    if not deadline.tzinfo:
        raise ValueError('Timezone-aware hard deadline required')
    proc = psutil.Process(args.pid)
    verify(proc, args, initial=True)
    state = {'setup_id': 'SETUP-0044', 'experiment_id': 'EXP-0120', 'pid': proc.pid,
             'expected_created_at': args.expected_created_at, 'guard_pid': psutil.Process().pid,
             'hard_stop_at': deadline.isoformat(), 'status': 'armed',
             'started_at': dt.datetime.now(dt.timezone.utc).isoformat(),
             'progress_files_used_for_control': False, 'logging_can_block_control': False}
    if args.dry_run:
        print(json.dumps({**state, 'status': 'identity_verified_only'}))
        return
    output = ROOT / 'outputs/coordination/lfm_local_budget_v2/local_hard_deadline_guard_v2'
    def publish(snapshot):
        # A blocked/failed optional disk write never blocks the control thread.
        def write():
            try:
                output.mkdir(parents=True, exist_ok=True)
                target = output / (snapshot['status'] + '.json')
                with target.open('x', encoding='utf-8') as stream:
                    stream.write(json.dumps(snapshot, sort_keys=True, indent=2) + '\n')
            except OSError:
                pass
        thread = threading.Thread(target=write, daemon=True)
        thread.start()
        return thread
    publish(dict(state))
    owned = {}
    while dt.datetime.now(dt.timezone.utc) < deadline:
        if not proc.is_running():
            break
        try:
            verify(proc, args)
            for child in proc.children(recursive=True):
                owned[(child.pid, child.create_time())] = child
        except psutil.NoSuchProcess:
            break
        time.sleep(2)
    # Ownership is rechecked at signaling time. Parent liveness is not required.
    live = [p for p in owned.values() if p.is_running()]
    if proc.is_running():
        verify(proc, args)
        try:
            for child in proc.children(recursive=True):
                owned[(child.pid, child.create_time())] = child
        except psutil.NoSuchProcess:
            pass
        live = [p for p in owned.values() if p.is_running()] + [proc]
    if live:
        state['status'] = 'stopping_owned_processes'
        for target in reversed(live):
            try:
                target.terminate()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs(live, timeout=10)
        for target in alive:
            try:
                target.kill()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs(alive, timeout=10)
        state.update(status='stopped' if not alive else 'stop_incomplete',
                     remaining_pids=[p.pid for p in alive],
                     controlled_pids=[p.pid for p in live])
    else:
        state.update(status='already_exited', remaining_pids=[], controlled_pids=[])
    state['completed_at'] = dt.datetime.now(dt.timezone.utc).isoformat()
    logger = publish(dict(state))
    logger.join(timeout=1)
    print(json.dumps(state))
    if state['remaining_pids']:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
