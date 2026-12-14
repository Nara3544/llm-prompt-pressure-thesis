"""SETUP-0041: bind the verified own generator to verified performance cores."""
import datetime as dt
import json
from pathlib import Path
import psutil

ROOT = Path(__file__).resolve().parents[2]

def main():
    output = ROOT / 'outputs/coordination/lfm_local_budget_v2/cpu_affinity_adjustment.json'
    if output.exists():
        raise ValueError('Adjustment already recorded; refusing repeated mutation')
    proc = psutil.Process(44964)
    cmd = proc.cmdline()
    if ('tools/lfm_local_budget_v2/generation.py' not in cmd or
            '--experiment-id' not in cmd or cmd[cmd.index('--experiment-id') + 1] != 'EXP-0120' or
            39632 not in {p.pid for p in proc.parents()}):
        raise ValueError('Process identity or registered parent differs')
    before = proc.cpu_affinity()
    if before != list(range(16)) or proc.nice() != psutil.NORMAL_PRIORITY_CLASS:
        raise ValueError('Unexpected original affinity or priority')
    status = json.loads((ROOT / 'outputs/lfm_local_budget_v2/EXP-0120/status.json').read_text(encoding='utf-8'))
    item = {'setup_id': 'SETUP-0041', 'generation_experiment': 'EXP-0120',
            'pid': proc.pid, 'process_created_at': proc.create_time(),
            'before_affinity': before, 'priority_unchanged': int(proc.nice()),
            'completed_prompts_before': status['completed_prompts'],
            'current_prompt_at_adjustment': status.get('current_prompt_id'),
            'at': dt.datetime.now(dt.timezone.utc).isoformat(),
            'basis': 'Native GetSystemCpuSetInformation: logical0-11 efficiency_class1,12-15 class0',
            'documentation': 'https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-system_cpu_set_information',
            'global_settings_changed': False, 'model_or_generation_settings_changed': False}
    proc.cpu_affinity(list(range(12)))
    item['after_affinity'] = proc.cpu_affinity()
    item['verified'] = item['after_affinity'] == list(range(12))
    output.write_text(json.dumps(item, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(item))
    if not item['verified']:
        raise RuntimeError('Fresh affinity verification failed')

if __name__ == '__main__':
    main()
