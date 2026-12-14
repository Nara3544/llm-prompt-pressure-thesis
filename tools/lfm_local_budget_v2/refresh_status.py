"""Refresh the coordinator's operational progress snapshot; no model calls."""
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'outputs/coordination/lfm_local_budget_v2'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}

def main():
    path = BASE / 'status.json'
    status = read(path)
    generated = read(ROOT / 'outputs/lfm_local_budget_v2/EXP-0120/status.json')
    watcher = read(ROOT / 'outputs/coordination/lfm_local_calibration/budget6144_full120/status.json')
    resource_file = ROOT / 'outputs/coordination/lfm_local_calibration/budget6144_full120/resources.jsonl'
    resource_lines = resource_file.read_text(encoding='utf-8').splitlines() if resource_file.exists() else []
    resource = json.loads(resource_lines[-1]) if resource_lines else {}
    status.update(updated_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                  generation_status=generated.get('status'),
                  completed_prompts=generated.get('completed_prompts', 0),
                  current_prompt_id=generated.get('current_prompt_id'),
                  generation_supervisor_status=watcher.get('status'),
                  latest_free_ram_gib=resource.get('free_ram_gib'),
                  generation_elapsed_seconds=resource.get('elapsed_seconds'),
                  onedrive_restart_requested=False)
    if generated.get('status') == 'failed' or watcher.get('status') in ('failed', 'preflight_stopped'):
        status['status'] = 'generation_stopped'
        status['blocking_reason'] = generated.get('error', watcher.get('stop_reason', 'inspect watcher status'))
    elif generated.get('status') == 'completed':
        if status.get('status') not in ('completed', 'scoring', 'auditing'):
            status['status'] = 'generation_completed'
    else:
        status['status'] = 'generating'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(status, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)
    print(json.dumps({k: status.get(k) for k in ('status', 'completed_prompts', 'current_prompt_id',
                       'generation_elapsed_seconds', 'latest_free_ram_gib', 'blocking_reason')}))

if __name__ == '__main__':
    main()
