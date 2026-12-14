"""Environment bookkeeping only; never constructs or runs a model."""
import ctypes
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/coordination/lfm_local_calibration'
CONFIG = ROOT / 'configs/local_lfm_calibration'

def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(value,ensure_ascii=False))

def inventory():
    class Memory(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ['total_phys','avail_phys','total_page','avail_page','total_virtual','avail_virtual','avail_extended']]
    mem = Memory()
    mem.length = ctypes.sizeof(mem)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
        raise OSError('Cannot query physical RAM')
    write('ram_preflight.json', {'at':dt.datetime.now(dt.timezone.utc).isoformat(),
          'total_ram_gib':round(mem.total_phys/2**30,2), 'free_ram_gib':round(mem.avail_phys/2**30,2)})
    cache = Path(os.environ['TEMP'])/'lfm-local-calibration-v1/hub/models--LiquidAI--LFM3-1.7B'
    print('Snapshot/cache files:', [(p.name,p.stat().st_size) for p in cache.rglob('*') if p.is_file() and p.stat().st_size>100_000_000])
    unpack = []
    for directory in Path(os.environ['TEMP']).glob('pip-unpack-*'):
        for p in directory.glob('torch*.whl'):
            unpack.append((p.name,p.stat().st_size))
    print('Torch download files:', unpack)

def lock():
    report = json.loads((CONFIG/'environment_resolution.json').read_text(encoding='utf-8'))
    entries = report['install']
    # Reuse the exact resolved artifacts and wheel hashes rather than resolve twice.
    requirements = []
    for entry in entries:
        meta, download = entry['metadata'], entry['download_info']
        digest = download['archive_info']['hashes']['sha256']
        requirements.append(meta['name'] + ' @ ' + download['url'] + ' --hash=sha256:' + digest)
    requirements.sort()
    (CONFIG/'requirements-windows.lock.txt').write_text('\n'.join(requirements)+'\n',encoding='utf-8')
    (CONFIG/'package_versions.json').write_text(json.dumps({e['metadata']['name']:e['metadata']['version'] for e in entries},indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('Locked wheels:',len(entries))

def installed():
    import importlib.metadata as metadata
    import torch
    expected = json.loads((CONFIG/'package_versions.json').read_text(encoding='utf-8'))
    actual = {name:metadata.version(name) for name in expected}
    if actual != expected:
        raise ValueError('Installed environment differs from lock')
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError('Native CUDA BF16 is required')
    write('cuda_preflight.json',{'at':dt.datetime.now(dt.timezone.utc).isoformat(),'python':sys.executable,
          'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0),
          'bf16_supported':torch.cuda.is_bf16_supported(),'packages':actual})

if __name__=='__main__':
    {'inventory':inventory,'lock':lock,'installed':installed}[sys.argv[1]]()
