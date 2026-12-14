"""Three raw sizes, one authenticated VM, new-file PC return, and one 600s phase (SETUP-0072)."""
import argparse
from pathlib import Path
import sys
import case_runtime as rt
import capacity_local as local
import capacity_worker

WORKER = Path(__file__).resolve().parent / 'capacity_worker.py'


def job(c, operation, expected, name, **values):
    rem = rt.remaining(c)
    c.n.require(rem > 0, 'phase_deadline_expired')
    folder = c.side / 'capacity_jobs'
    folder.mkdir(exist_ok=True)
    tag = operation + '_' + str(rt.time.time_ns())
    path = folder / (tag + '.job.json')
    result = folder / (tag + '.json')
    c.n.save(
        path,
        {
            'operation': operation,
            'expected': expected,
            'name': name,
            'release_path': c.release_path,
            'entry_clock': c.entry_path,
            'entry_clock_sha': c.entry_sha,
            'result': str(result),
            'phase_deadline_monotonic': c.gate.check()['phase_deadline_monotonic'],
            **values,
        },
    )
    c.runner.invoke(
        folder,
        tag,
        [sys.executable, '-B', WORKER, '--job', path],
        min(30 if operation in ('poll_return', 'poll_receipt') else 90, rem),
    )
    value = c.n.read(result)
    c.n.require(value.get('ok') is True, 'capacity_job_failed')
    return value['result']


def await_file(c, operation, expected, name, **values):
    while True:
        res = job(c, operation, expected, name, **values)
        if not res['pending']:
            return res['file_id']
        c.n.require(rt.remaining(c) > 0, 'phase_deadline_expired')


def run(release, entry_clock, entry_sha):
    c = rt.load_case(release, entry_clock, entry_sha)
    c.n.require(c.kind == 'capacity', 'wrong_capacity_kind')
    c.n.require(c.clock['overall_deadline_monotonic'] - rt.time.monotonic() > 660, 'insufficient_capacity_budget')
    try:
        rt.start_guard(c)
        rt.preflight(c)
        seen_pc_ids = []
        report = {
            'protocol_id': capacity_worker.PROTOCOL,
            'items': [],
            'complete': False,
            'over_limit_rejected': False,
        }
        for index, mib in enumerate((12, 20, 32), 1):
            mapping = c.plan['file_map']['chunks']['chunk_' + str(index).zfill(3)]
            prefix = c.plan['experiment_id'] + '_' + c.plan['attempt'] + '_capacity' + str(mib)
            return_name = prefix + '.returned.bin'
            pc_receipt_name = prefix + '.pc_receipt.json'
            path = c.side / (prefix + '.bin')
            source = local.make_file(path, mib * 1024 ** 2)
            expected = {k: source[k] for k in ('bytes', 'sha256')}
            identity = {
                'experiment_id': c.plan['experiment_id'],
                'attempt': c.plan['attempt'],
                'mib': mib,
                'outward_id': mapping['checkpoint_id'],
                'commit_id': mapping['commit_id'],
                'acceptance_id': mapping['acceptance_id'],
                'expected_return_name': return_name,
                'expected_pc_receipt_name': pc_receipt_name,
            }
            c.n.save(c.side / ('capacity' + str(mib) + '_input.json'), {**source, 'case_identity': identity})
            published = job(
                c,
                'publish_outward',
                expected,
                prefix + '.bin',
                file_id=mapping['checkpoint_id'],
                commit_id=mapping['commit_id'],
                commit_name=prefix + '.bin.commit.json',
                binary=str(path),
                case_identity=identity,
                prior_pc_ids=list(seen_pc_ids),
            )
            c.n.require(
                published['outward_upload']['readback_verified'] is True
                and published['outward_commit']['readback_verified'] is True,
                'outward_publish_unverified',
            )
            c.n.save(c.side / ('capacity' + str(mib) + '_outward_readbacks.json'), published)
            actual_return_id = await_file(
                c,
                'poll_return',
                expected,
                return_name,
                case_identity=identity,
                prior_pc_ids=list(seen_pc_ids),
            )
            returned = job(
                c,
                'readback_return',
                expected,
                return_name,
                case_identity=identity,
                return_id=actual_return_id,
                prior_pc_ids=list(seen_pc_ids),
            )
            c.n.require(
                returned['readback_verified'] is True and returned['file_id'] == actual_return_id,
                'return_readback_unverified',
            )
            actual_pc_receipt_id = await_file(
                c,
                'poll_receipt',
                expected,
                pc_receipt_name,
                case_identity=identity,
                return_id=actual_return_id,
                prior_pc_ids=list(seen_pc_ids),
            )
            receipt = job(
                c,
                'pc_receipt',
                expected,
                pc_receipt_name,
                case_identity=identity,
                return_id=actual_return_id,
                pc_receipt_id=actual_pc_receipt_id,
                prior_pc_ids=list(seen_pc_ids),
            )
            c.n.require(
                receipt['pc_receipt_verified'] is True and receipt['pc_receipt_id'] == actual_pc_receipt_id,
                'pc_receipt_unverified',
            )
            accepted = job(
                c,
                'accept_item',
                expected,
                prefix + '.accepted.json',
                file_id=mapping['acceptance_id'],
                case_identity=identity,
                return_id=actual_return_id,
                pc_receipt_id=actual_pc_receipt_id,
                pc_receipt_sha256=receipt['pc_receipt_sha256'],
                prior_pc_ids=list(seen_pc_ids),
            )
            c.n.require(accepted['readback_verified'] is True, 'acceptance_unverified')
            seen_pc_ids.extend([actual_return_id, actual_pc_receipt_id])
            report['items'].append(
                {
                    'mib': mib,
                    **expected,
                    'outward_id': mapping['checkpoint_id'],
                    'commit_id': mapping['commit_id'],
                    'acceptance_id': mapping['acceptance_id'],
                    'return_id': actual_return_id,
                    'pc_receipt_id': actual_pc_receipt_id,
                    'pc_receipt_sha256': receipt['pc_receipt_sha256'],
                    'upload_verified': published['outward_upload']['readback_verified'],
                    'commit_verified': published['outward_commit']['readback_verified'],
                    'return_verified': returned['readback_verified'],
                    'pc_receipt_verified': receipt['pc_receipt_verified'],
                    'acceptance_verified': accepted['readback_verified'],
                }
            )
            c.n.save(c.side / 'capacity_results.json', report, replace=(c.side / 'capacity_results.json').exists())

        over = c.side / 'over_limit.bin'
        original = local.make_file(over, 32 * 1024 ** 2 + 1)

        class NoDrive:
            def __getattr__(self, name):
                raise AssertionError('over_limit_must_not_call_Drive')

        try:
            capacity_worker.transfer(
                {'operation': 'publish_outward', 'expected': {k: original[k] for k in ('bytes', 'sha256')}},
                NoDrive(),
                c.n,
                plan=c.plan,
            )
        except ValueError as error:
            c.n.require(error.args == ('capacity_over_limit_before_upload',), 'wrong_upper_limit_failure')
            report['over_limit_rejected'] = True
        c.n.require(report['over_limit_rejected'], 'upper_limit_was_not_refused')
        report['complete'] = True
        c.n.save(c.side / 'capacity_results.json', report, replace=True)
        rt.wait_for_guard(c, 'capacity_complete')
    except BaseException:
        rt.fail(c)
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--release')
    p.add_argument('--entry-clock')
    p.add_argument('--entry-clock-sha')
    a = p.parse_args()
    if a.release is None:
        print('DISABLED: root case release and same-VM auth/entry clock required')
    else:
        try:
            run(a.release, a.entry_clock, a.entry_clock_sha)
        except BaseException:
            print('CAPACITY_CASE_FAILED')
            raise SystemExit(1)
