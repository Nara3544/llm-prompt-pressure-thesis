"""One bounded same-VM SDK job for new-file capacity return (SETUP-0072)."""
import argparse
import contextlib
import hashlib
import logging
import math
import os
from pathlib import Path
import re
import time
import case_runtime as rt
from capacity_local import file_identity

PROTOCOL = 'lfm_capacity_roundtrip_v2'
SIZES = (12, 20, 32)
MIB = 1024 ** 2
MAX_BYTES = 32 * MIB


def _all_reserved_ids(plan, n):
    fmap = plan.get('file_map')
    n.require(isinstance(fmap, dict) and set(fmap) == {'chunks', 'shutdown_id', 'run_anchor_id'}, 'file_map_schema')
    chunks = fmap['chunks']
    n.require(isinstance(chunks, dict) and set(chunks) == {n.phase(i) for i in range(1, 25)}, 'file_map_chunks')
    ids = [n.ident(fmap['shutdown_id']), n.ident(fmap['run_anchor_id'])]
    for entry in chunks.values():
        n.require(isinstance(entry, dict) and set(entry) == {'checkpoint_id', 'commit_id', 'acceptance_id'}, 'file_map_schema')
        ids.extend(n.ident(entry[k]) for k in ('checkpoint_id', 'commit_id', 'acceptance_id'))
    n.require(len(ids) == len(set(ids)), 'duplicate_preallocated_id')
    return set(ids)


def _expected_context(expected, plan, n):
    if not isinstance(expected, dict):
        raise ValueError('capacity_expected_invalid')
    raw_bytes = expected.get('bytes')
    if type(raw_bytes) is int and raw_bytes > MAX_BYTES:
        raise ValueError('capacity_over_limit_before_upload')
    if type(raw_bytes) is not int or raw_bytes not in (12 * MIB, 20 * MIB, 32 * MIB):
        raise ValueError('capacity_size_not_registered')
    n.require(
        set(expected) == {'bytes', 'sha256'}
        and isinstance(expected.get('sha256'), str)
        and re.fullmatch(r'[0-9a-f]{64}', expected['sha256']) is not None,
        'capacity_expected_invalid',
    )
    n.require(isinstance(plan, dict) and plan.get('mode') == 'cpu_fixture', 'bound_plan_required')
    exp_id = n.ident(plan.get('experiment_id'))
    attempt = n.ident(plan.get('attempt'))
    reserved = _all_reserved_ids(plan, n)
    mib = raw_bytes // MIB
    index = SIZES.index(mib) + 1
    mapping = plan['file_map']['chunks'][n.phase(index)]
    outward_id = n.ident(mapping['checkpoint_id'])
    commit_id = n.ident(mapping['commit_id'])
    acceptance_id = n.ident(mapping['acceptance_id'])
    n.require(len({outward_id, commit_id, acceptance_id}) == 3, 'capacity_ids_not_distinct')
    prefix = exp_id + '_' + attempt + '_capacity' + str(mib)
    identity = {
        'experiment_id': exp_id,
        'attempt': attempt,
        'mib': mib,
        'outward_id': outward_id,
        'commit_id': commit_id,
        'acceptance_id': acceptance_id,
        'expected_return_name': prefix + '.returned.bin',
        'expected_pc_receipt_name': prefix + '.pc_receipt.json',
    }
    return mib, mapping, prefix, identity, reserved


def _prior_ids(job, reserved, n):
    raw = job.get('prior_pc_ids', [])
    n.require(isinstance(raw, list), 'prior_pc_ids_invalid')
    checked = [n.ident(item) for item in raw]
    n.require(len(checked) == len(set(checked)), 'prior_pc_ids_duplicate')
    prior = set(checked)
    n.require(not (prior & reserved), 'prior_pc_id_reserved_collision')
    return prior


def _resolve_unique_file(drive, n, name):
    n.require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,240}', name) is not None, 'unsafe_return_name')
    rows = []
    token = None
    seen = set()
    query = "'" + n.FOLDER + "' in parents and trashed=false and name='" + name + "'"
    while True:
        result = drive.json(
            'files',
            q=query,
            fields='files(id),nextPageToken,incompleteSearch',
            pageSize=100,
            **({'pageToken': token} if token else {}),
        )
        n.require(result.get('incompleteSearch') is not True, 'partial_return_search')
        rows += result.get('files', [])
        token = result.get('nextPageToken')
        if not token:
            break
        n.require(token not in seen and len(seen) < 100, 'partial_return_search')
        seen.add(token)
    n.require(len(rows) <= 1, 'duplicate_return')
    if not rows:
        return None
    return n.ident(rows[0].get('id'))


def _require_deadline(job, n):
    deadline = job.get('phase_deadline_monotonic')
    n.require(type(deadline) in (int, float) and math.isfinite(deadline), 'phase_deadline_required')
    if time.monotonic() >= deadline:
        raise n.ProtocolError('phase_deadline_expired')
    return deadline


def _poll_unique_new(drive, n, name, deadline, forbidden, collision_code):
    end = min(time.monotonic() + 20, deadline)
    while time.monotonic() < end:
        fid = _resolve_unique_file(drive, n, name)
        if fid is not None:
            n.require(fid not in forbidden, collision_code)
            return {'pending': False, 'file_id': fid}
        time.sleep(min(2, max(0, end - time.monotonic())))
    if time.monotonic() >= deadline:
        raise n.ProtocolError('phase_deadline_expired')
    return {'pending': True}


def transfer(job, drive, n, *, plan=None):
    operation = job.get('operation')
    expected = job.get('expected')
    _, mapping, prefix, identity, reserved = _expected_context(expected, plan, n)
    prior_ids = _prior_ids(job, reserved, n)

    if operation == 'publish_outward':
        n.require(
            job.get('file_id') == mapping['checkpoint_id']
            and job.get('name') == prefix + '.bin'
            and job.get('commit_id') == mapping['commit_id']
            and job.get('commit_name') == prefix + '.bin.commit.json'
            and job.get('case_identity') == identity,
            'outward_identity_differs',
        )
        path = Path(job['binary'])
        n.require(file_identity(path) == expected, 'capacity_input_changed')
        blob = path.read_bytes()
        drive.account_folder()
        # Create-only, once per reserved ID. Failure propagates with no retry or adoption.
        outward = drive.upload_verified(
            mapping['checkpoint_id'],
            name=prefix + '.bin',
            mime='application/octet-stream',
            blob=blob,
            maximum=MAX_BYTES,
        )
        commit_doc = {
            'kind': 'capacity_outward_commit',
            'protocol_id': PROTOCOL,
            'expected': expected,
            'case_identity': identity,
            'outward_readback': outward,
            'pc_binary_verified': False,
            'ACK_created': False,
        }
        commit = drive.upload_verified(
            mapping['commit_id'],
            name=prefix + '.bin.commit.json',
            mime='application/json',
            blob=n.raw(commit_doc),
            maximum=n.POLICY['ack_max_bytes'],
        )
        return {'outward_upload': outward, 'outward_commit': commit}

    if operation == 'poll_return':
        n.require(
            job.get('name') == identity['expected_return_name']
            and job.get('case_identity') == identity,
            'return_poll_identity_differs',
        )
        deadline = _require_deadline(job, n)
        drive.account_folder()
        return _poll_unique_new(
            drive,
            n,
            job['name'],
            deadline,
            reserved | prior_ids,
            'return_id_collision',
        )

    if operation == 'readback_return':
        n.require(
            job.get('name') == identity['expected_return_name']
            and job.get('case_identity') == identity,
            'return_readback_identity_differs',
        )
        return_id = n.ident(job.get('return_id'))
        n.require(return_id not in (reserved | prior_ids), 'return_id_collision')
        drive.account_folder()
        n.require(_resolve_unique_file(drive, n, job['name']) == return_id, 'return_id_differs')
        rb = drive.readback(
            return_id,
            name=job['name'],
            mime='application/octet-stream',
            expected_sha=expected['sha256'],
            expected_size=expected['bytes'],
            maximum=MAX_BYTES,
        )[1]
        n.require(_resolve_unique_file(drive, n, job['name']) == return_id, 'return_id_differs')
        return rb

    if operation == 'poll_receipt':
        n.require(
            job.get('name') == identity['expected_pc_receipt_name']
            and job.get('case_identity') == identity,
            'pc_receipt_poll_identity_differs',
        )
        return_id = n.ident(job.get('return_id'))
        n.require(return_id not in (reserved | prior_ids), 'return_id_collision')
        deadline = _require_deadline(job, n)
        drive.account_folder()
        return _poll_unique_new(
            drive,
            n,
            job['name'],
            deadline,
            reserved | prior_ids | {return_id},
            'pc_receipt_id_collision',
        )

    if operation == 'pc_receipt':
        n.require(
            job.get('name') == identity['expected_pc_receipt_name']
            and job.get('case_identity') == identity,
            'pc_receipt_identity_differs',
        )
        return_id = n.ident(job.get('return_id'))
        pc_receipt_id = n.ident(job.get('pc_receipt_id'))
        n.require(return_id not in (reserved | prior_ids), 'return_id_collision')
        n.require(pc_receipt_id not in (reserved | prior_ids | {return_id}), 'pc_receipt_id_collision')
        drive.account_folder()
        n.require(_resolve_unique_file(drive, n, job['name']) == pc_receipt_id, 'pc_receipt_id_differs')
        blob = drive.find_ack(job['name'])
        n.require(blob is not None, 'PC_receipt_missing')
        n.require(
            bool(drive.metadata_diagnostics) and drive.metadata_diagnostics[-1].get('file_id') == pc_receipt_id,
            'PC_receipt_ID_differs',
        )
        n.require(_resolve_unique_file(drive, n, job['name']) == pc_receipt_id, 'pc_receipt_id_differs')
        n.require(_resolve_unique_file(drive, n, identity['expected_return_name']) == return_id, 'return_id_differs')
        value = n.parse(blob)
        n.require(
            isinstance(value, dict)
            and value.get('pc_binary_verified') is True
            and value.get('checkpoint_verified') is False
            and value.get('ACK_created') is False
            and type(value.get('bytes')) is int
            and value['bytes'] == expected['bytes']
            and value.get('sha256') == expected['sha256']
            and value.get('case_identity') == identity
            and value.get('returned_file_id') == return_id
            and value.get('returned_file_name') == identity['expected_return_name'],
            'PC_receipt_differs',
        )
        return {
            'pc_receipt_id': pc_receipt_id,
            'pc_receipt_sha256': hashlib.sha256(blob).hexdigest(),
            'pc_receipt_verified': True,
            'returned_file_id': return_id,
        }

    if operation == 'accept_item':
        n.require(
            job.get('file_id') == mapping['acceptance_id']
            and job.get('name') == prefix + '.accepted.json'
            and job.get('case_identity') == identity,
            'acceptance_identity_differs',
        )
        return_id = n.ident(job.get('return_id'))
        pc_receipt_id = n.ident(job.get('pc_receipt_id'))
        n.require(return_id not in (reserved | prior_ids), 'return_id_collision')
        n.require(pc_receipt_id not in (reserved | prior_ids | {return_id}), 'pc_receipt_id_collision')
        receipt_sha = job.get('pc_receipt_sha256')
        n.require(
            isinstance(receipt_sha, str) and re.fullmatch(r'[0-9a-f]{64}', receipt_sha) is not None,
            'acceptance_receipt_sha_invalid',
        )
        drive.account_folder()
        accept_doc = {
            'kind': 'capacity_item_accepted',
            'protocol_id': PROTOCOL,
            'expected': expected,
            'case_identity': identity,
            'return_id': return_id,
            'pc_receipt_id': pc_receipt_id,
            'pc_receipt_sha256': receipt_sha,
            'outward_verified': True,
            'return_verified': True,
            'pc_receipt_verified': True,
            'accepted_epoch': time.time(),
        }
        return drive.upload_verified(
            mapping['acceptance_id'],
            name=prefix + '.accepted.json',
            mime='application/json',
            blob=n.raw(accept_doc),
            maximum=n.POLICY['ack_max_bytes'],
        )

    raise ValueError('unknown_capacity_operation')


def run(job_path):
    job = rt.read(job_path)
    c = rt.load_case(job['release_path'], job['entry_clock'], job['entry_clock_sha'])
    c.n.require(c.kind == 'capacity', 'wrong_capacity_kind')
    c.n.require(rt.remaining(c) > 0, 'phase_deadline_expired')
    drive = None
    try:
        logging.disable(logging.CRITICAL)
        with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            drive = c.api.client(c.plan['control_identity'])
            result = transfer(job, drive, c.n, plan=c.plan)
        c.n.save(Path(job['result']), {'ok': True, 'result': result, 'metadata_diagnostics': drive.metadata_diagnostics})
    except BaseException as error:
        c.n.safe_event(
            Path(job['result']),
            {
                'ok': False,
                'code': error.safe_code if isinstance(error, c.n.ProtocolError) else 'capacity_job_failed',
                'metadata_diagnostics': drive.metadata_diagnostics if drive else [],
            },
        )
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--job')
    a = p.parse_args()
    if a.job is None:
        print('DISABLED: root case release and bounded caller required')
    else:
        try:
            run(a.job)
        except BaseException:
            print('CAPACITY_JOB_FAILED')
            raise SystemExit(1)
