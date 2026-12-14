"""Repeatable lightweight software verification and owned failure capture."""
from datetime import datetime, timezone
import contextlib
import hashlib
import json
from pathlib import Path
import time
import unittest
import build
import test_pilot


def main():
    out=build.ROOT/'outputs/harness_review/LFM_COLAB_PILOT_V1'
    out.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    console=out/('fixtures_'+stamp+'.txt');started=time.perf_counter()
    with console.open('x',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_pilot))
    protected=json.loads((out/'protected_before.json').read_text(encoding='utf-8'))
    changes=[rel for rel,pin in protected.items() if hashlib.sha256((build.ROOT/rel).read_bytes()).hexdigest()!=pin]
    compiled=[]
    for p in sorted(build.HERE.glob('*.py')):
        compile(p.read_bytes(),str(p),'exec');compiled.append(p.name)
    report={'at_utc':datetime.now(timezone.utc).isoformat(),'kind':'artificial-software-fixtures-only',
        'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
        'passed':result.wasSuccessful() and not changes,'runtime_seconds':time.perf_counter()-started,
        'console':str(console.relative_to(build.ROOT).as_posix()),'protected_files_checked':len(protected),
        'protected_changes':changes,'compiled_in_memory':compiled,'source_hashes':build.source_identity(),
        'model_calls':0,'tokenizer_calls':0,'adapter_apply_calls':0,'generated_code_execution':False,'real_data_analysis':False,
        'network_calls':0,'cloud_transfer':False,'canonical_log_written':False,'new_exp_allocated':False}
    (out/('verification_'+stamp+'.json')).write_bytes(build.data(report))
    (out/'verification_latest.json').write_bytes(build.data(report))
    print(json.dumps(report,indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
