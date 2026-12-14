"""Offline authored HTTP/driver/candidate fixtures for SETUP-0072; no live SDK/PC/Colab/model."""
import argparse
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE_DIR = ROOT / 'tools/lfm_drive_recovery_v1'
PREP_DIR = ROOT / 'outputs/coordination/lfm_drive_recovery_cpu/SETUP-0052/preparation'

for _p in (str(PREP_DIR), str(CORE_DIR)):
    if _p not in sys.path:
        sys.path.append(_p)
if str(HERE) in sys.path:
    sys.path.remove(str(HERE))
sys.path.insert(0, str(HERE))

import api
import api_worker
import build_candidate
import capacity_driver as driver
import capacity_local as local
import capacity_worker as worker
import case_runtime as rt
import common as n
from test_recovery import FakeHTTP, Reply

assert Path(worker.__file__).resolve() == (HERE / 'capacity_worker.py').resolve()
assert Path(driver.__file__).resolve() == (HERE / 'capacity_driver.py').resolve()

OUT = None


def _plan():
    return {
        'mode': 'cpu_fixture',
        'experiment_id': 'CPU-SETUP-9999',
        'attempt': 'ARTIFICIAL',
        'file_map': {
            'run_anchor_id': 'reserved_anchor',
            'shutdown_id': 'reserved_shutdown',
            'chunks': {
                n.phase(i): {
                    'checkpoint_id': f'out_{i}',
                    'commit_id': f'commit_{i}',
                    'acceptance_id': f'accept_{i}',
                }
                for i in range(1, 25)
            },
        },
    }


def _context(mib=12, pin='a' * 64):
    plan = _plan()
    index = (12, 20, 32).index(mib) + 1
    mapping = plan['file_map']['chunks'][n.phase(index)]
    prefix = plan['experiment_id'] + '_' + plan['attempt'] + '_capacity' + str(mib)
    expected = {'bytes': mib * 1024 ** 2, 'sha256': pin}
    identity = {
        'experiment_id': plan['experiment_id'],
        'attempt': plan['attempt'],
        'mib': mib,
        'outward_id': mapping['checkpoint_id'],
        'commit_id': mapping['commit_id'],
        'acceptance_id': mapping['acceptance_id'],
        'expected_return_name': prefix + '.returned.bin',
        'expected_pc_receipt_name': prefix + '.pc_receipt.json',
    }
    return plan, mapping, prefix, expected, identity


class OwnershipNameHTTP(FakeHTTP):
    """In-memory Drive HTTP seam: supports unique/duplicate/paginated name search and refuses update_file."""

    def __init__(self):
        super().__init__()
        self.incomplete = False
        self.page_size = None
        self.cyclic_token = False
        self.wrong_meta_id = None
        self.return_id_override = None
        self._next_pc_num = 1

    def pc_upload_new(self, *, name, mime, data, file_id=None):
        fid = file_id or f'pc_new_{self._next_pc_num}'
        self._next_pc_num += 1
        self.files[fid] = {'id': fid, 'name': name, 'mimeType': mime, 'parents': [n.FOLDER], 'data': data}
        return fid

    def __call__(self, method, url, **kw):
        path = url.removeprefix(api.API)
        if method in ('PATCH', 'UPDATE'):
            raise AssertionError('update_file_must_not_be_called')
        if method == 'GET' and path == 'files':
            q = kw['params']['q']
            m = re.search(r"name='([^']*)'", q)
            name = m.group(1) if m else ''
            matched = []
            for fid, item in self.files.items():
                flags = self.trash.get(fid, {})
                if item['name'] == name and not flags.get('trashed', False):
                    matched.append({'id': fid})
            if self.cyclic_token:
                return Reply({'files': matched, 'nextPageToken': 'loop_tok'})
            if self.incomplete:
                return Reply({'files': matched, 'incompleteSearch': True})
            if self.page_size:
                tok = kw['params'].get('pageToken')
                start = int(tok) if tok else 0
                page = matched[start:start + self.page_size]
                nxt = str(start + self.page_size) if start + self.page_size < len(matched) else None
                body = {'files': page}
                if nxt is not None:
                    body['nextPageToken'] = nxt
                return Reply(body)
            return Reply({'files': matched})
        reply = super().__call__(method, url, **kw)
        if method == 'GET' and path.startswith('files/') and not path.endswith('/permissions') and kw.get('params', {}).get('alt') != 'media':
            fid = path.split('/')[1]
            if self.wrong_meta_id and fid == self.wrong_meta_id[0]:
                val = n.parse(reply.content)
                val['id'] = self.wrong_meta_id[1]
                return Reply(val)
        return reply


class CapacityRoundtripV2Tests(unittest.TestCase):
    def setUp(self):
        parent = OUT / 'fx'
        parent.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='v2-', dir=parent)
        self.dir = Path(self.tmp.name)
        self.assertTrue(self.dir.resolve().is_relative_to(OUT.resolve()))

    def tearDown(self):
        self.tmp.cleanup()

    def test_publish_outward_sizes_overlimit_and_partial_failure_no_retry(self):
        for mib in (12, 20, 32):
            with self.subTest(mib=mib):
                plan, mapping, prefix, _, identity = _context(mib)
                bin_path = self.dir / (prefix + '.bin')
                small = b'\x11' * (mib * 1024 ** 2) if mib == 12 else None
                if small is not None:
                    bin_path.write_bytes(small)
                    expected = {'bytes': len(small), 'sha256': hashlib.sha256(small).hexdigest()}
                else:
                    # Use lightweight fake file_identity/read_bytes for 20/32MiB outward schema test.
                    bin_path.write_bytes(b'placeholder')
                    expected = {'bytes': mib * 1024 ** 2, 'sha256': 'c' * 64}
                job = {
                    'operation': 'publish_outward',
                    'expected': expected,
                    'file_id': mapping['checkpoint_id'],
                    'name': prefix + '.bin',
                    'commit_id': mapping['commit_id'],
                    'commit_name': prefix + '.bin.commit.json',
                    'binary': str(bin_path),
                    'case_identity': identity,
                }
                http = OwnershipNameHTTP()
                drive = api.Drive(http)
                if mib == 12:
                    res = worker.transfer(job, drive, n, plan=plan)
                else:
                    with mock.patch.object(worker, 'file_identity', return_value=expected), mock.patch.object(Path, 'read_bytes', return_value=b'Z' * 16):
                        with mock.patch.object(drive, 'upload_verified', side_effect=[{'readback_verified': True, 'file_id': mapping['checkpoint_id']}, {'readback_verified': True, 'file_id': mapping['commit_id']}]):
                            res = worker.transfer(job, drive, n, plan=plan)
                self.assertTrue(res['outward_upload']['readback_verified'] and res['outward_commit']['readback_verified'])
                if mib == 12:
                    commit = n.parse(http.files[mapping['commit_id']]['data'])
                    self.assertEqual(commit['kind'], 'capacity_outward_commit')
                    self.assertEqual(commit['protocol_id'], worker.PROTOCOL)
                    self.assertEqual(commit['expected'], expected)
                    self.assertEqual(commit['case_identity'], identity)
                    self.assertFalse(commit['pc_binary_verified'])
                    self.assertFalse(commit['ACK_created'])

        plan, mapping, prefix, expected, identity = _context(12)
        for bad_bytes in (32 * 1024 ** 2 + 1, 13 * 1024 ** 2):
            drive = mock.Mock()
            with self.assertRaises(ValueError) as ctx:
                worker.transfer({'operation': 'publish_outward', 'expected': {'bytes': bad_bytes, 'sha256': 'a' * 64}}, drive, n, plan=plan)
            self.assertEqual(drive.mock_calls, [])
            if bad_bytes > 32 * 1024 ** 2:
                self.assertEqual(ctx.exception.args, ('capacity_over_limit_before_upload',))
            else:
                self.assertEqual(ctx.exception.args, ('capacity_size_not_registered',))

        for fail_at in (1, 2):
            drive = mock.Mock()
            drive.upload_verified.side_effect = [OSError('ARTIFICIAL')] if fail_at == 1 else [{'readback_verified': True}, OSError('ARTIFICIAL')]
            bpath = self.dir / f'fail_{fail_at}.bin'
            bpath.write_bytes(b'x')
            with mock.patch.object(worker, 'file_identity', return_value=expected):
                with self.assertRaises(OSError):
                    worker.transfer(
                        {
                            'operation': 'publish_outward',
                            'expected': expected,
                            'file_id': mapping['checkpoint_id'],
                            'name': prefix + '.bin',
                            'commit_id': mapping['commit_id'],
                            'commit_name': prefix + '.bin.commit.json',
                            'binary': str(bpath),
                            'case_identity': identity,
                        },
                        drive,
                        n,
                        plan=plan,
                    )
            self.assertEqual(drive.upload_verified.call_count, fail_at)

    def test_full_12mib_new_file_roundtrip_end_to_end_in_memory(self):
        blob = b'R' * (12 * 1024 ** 2)
        pin = hashlib.sha256(blob).hexdigest()
        plan, mapping, prefix, expected, identity = _context(12, pin)
        bin_path = self.dir / (prefix + '.bin')
        bin_path.write_bytes(blob)

        http = OwnershipNameHTTP()
        drive = api.Drive(http)

        # 1. CPU publishes outward binary + commit to reserved IDs.
        pub = worker.transfer(
            {
                'operation': 'publish_outward',
                'expected': expected,
                'file_id': mapping['checkpoint_id'],
                'name': prefix + '.bin',
                'commit_id': mapping['commit_id'],
                'commit_name': prefix + '.bin.commit.json',
                'binary': str(bin_path),
                'case_identity': identity,
            },
            drive,
            n,
            plan=plan,
        )
        self.assertTrue(pub['outward_upload']['readback_verified'] and pub['outward_commit']['readback_verified'])

        # 2. PC reads outward commit + outward binary, checks locally, and creates NEW return file.
        commit_obj = n.parse(http.files[mapping['commit_id']]['data'])
        pc_bin_path = self.dir / 'pc_materialized.bin'
        pc_bin_path.write_bytes(http.files[commit_obj['case_identity']['outward_id']]['data'])
        receipt_body = local.check_pc(pc_bin_path, {**commit_obj['expected'], 'case_identity': commit_obj['case_identity']})
        return_fid = http.pc_upload_new(
            name=commit_obj['case_identity']['expected_return_name'],
            mime='application/octet-stream',
            data=pc_bin_path.read_bytes(),
        )
        receipt_body['returned_file_id'] = return_fid
        receipt_body['returned_file_name'] = commit_obj['case_identity']['expected_return_name']
        pc_receipt_fid = http.pc_upload_new(
            name=commit_obj['case_identity']['expected_pc_receipt_name'],
            mime='application/json',
            data=n.raw(receipt_body),
        )

        # 3. CPU polls return, verifies full bytes + unique name + new ID, polls receipt, verifies receipt + link, writes acceptance.
        clock = SimpleNamespace(m=10.0)
        with mock.patch.object(worker.time, 'monotonic', side_effect=lambda: clock.m):
            polled_ret = worker.transfer(
                {'operation': 'poll_return', 'expected': expected, 'name': identity['expected_return_name'], 'case_identity': identity, 'phase_deadline_monotonic': 600.0},
                drive,
                n,
                plan=plan,
            )
            self.assertEqual(polled_ret, {'pending': False, 'file_id': return_fid})

        rb_ret = worker.transfer(
            {'operation': 'readback_return', 'expected': expected, 'name': identity['expected_return_name'], 'case_identity': identity, 'return_id': return_fid},
            drive,
            n,
            plan=plan,
        )
        self.assertTrue(rb_ret['readback_verified'])
        self.assertEqual(rb_ret['file_id'], return_fid)

        with mock.patch.object(worker.time, 'monotonic', side_effect=lambda: clock.m):
            polled_rc = worker.transfer(
                {'operation': 'poll_receipt', 'expected': expected, 'name': identity['expected_pc_receipt_name'], 'case_identity': identity, 'return_id': return_fid, 'phase_deadline_monotonic': 600.0},
                drive,
                n,
                plan=plan,
            )
            self.assertEqual(polled_rc, {'pending': False, 'file_id': pc_receipt_fid})

        rc = worker.transfer(
            {'operation': 'pc_receipt', 'expected': expected, 'name': identity['expected_pc_receipt_name'], 'case_identity': identity, 'return_id': return_fid, 'pc_receipt_id': pc_receipt_fid},
            drive,
            n,
            plan=plan,
        )
        self.assertTrue(rc['pc_receipt_verified'])
        self.assertEqual(rc['returned_file_id'], return_fid)

        acc = worker.transfer(
            {
                'operation': 'accept_item',
                'expected': expected,
                'file_id': mapping['acceptance_id'],
                'name': prefix + '.accepted.json',
                'case_identity': identity,
                'return_id': return_fid,
                'pc_receipt_id': pc_receipt_fid,
                'pc_receipt_sha256': rc['pc_receipt_sha256'],
            },
            drive,
            n,
            plan=plan,
        )
        self.assertTrue(acc['readback_verified'])
        self.assertEqual(http.files[mapping['acceptance_id']]['name'], prefix + '.accepted.json')
        self.assertEqual(set(http.files), {mapping['checkpoint_id'], mapping['commit_id'], mapping['acceptance_id'], return_fid, pc_receipt_fid})

    def test_search_pagination_and_all_rejection_cases(self):
        blob = b'A' * (12 * 1024 ** 2)
        pin = hashlib.sha256(blob).hexdigest()
        plan, _, _, expected, identity = _context(12, pin)
        ret_name = identity['expected_return_name']
        rc_name = identity['expected_pc_receipt_name']

        # Multi-page search succeeds when target is on page 2 with non-matching files on page 1.
        http = OwnershipNameHTTP()
        http.page_size = 1
        http.pc_upload_new(name='unrelated.bin', mime='application/octet-stream', data=b'x')
        ret_fid = http.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        drive = api.Drive(http)
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0):
            self.assertEqual(
                worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, drive, n, plan=plan),
                {'pending': False, 'file_id': ret_fid},
            )

        # Cyclic nextPageToken and incompleteSearch rejected.
        http.cyclic_token = True
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'partial_return_search'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, drive, n, plan=plan)
        http.cyclic_token = False
        http.incomplete = True
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'partial_return_search'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, drive, n, plan=plan)
        http.incomplete = False
        http.page_size = None

        # Pending poll returns pending=True when file absent and deadline not expired; expired deadline fails before Drive call.
        clock = SimpleNamespace(m=0.0)
        def advance(s):
            clock.m += s
        http_empty = OwnershipNameHTTP()
        with mock.patch.object(worker.time, 'monotonic', side_effect=lambda: clock.m), mock.patch.object(worker.time, 'sleep', side_effect=advance):
            self.assertEqual(
                worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, api.Drive(http_empty), n, plan=plan),
                {'pending': True},
            )
        mock_drive = mock.Mock()
        with mock.patch.object(worker.time, 'monotonic', return_value=600.0), self.assertRaisesRegex(ValueError, 'phase_deadline_expired'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, mock_drive, n, plan=plan)
        self.assertEqual(mock_drive.mock_calls, [])

        # Reserved ID collision & prior PC ID reuse & same ID as return_id rejected.
        http_col = OwnershipNameHTTP()
        http_col.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob, file_id='out_2')
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'return_id_collision'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, api.Drive(http_col), n, plan=plan)

        http_prior = OwnershipNameHTTP()
        prior_fid = http_prior.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'return_id_collision'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0, 'prior_pc_ids': [prior_fid]}, api.Drive(http_prior), n, plan=plan)

        http_same = OwnershipNameHTTP()
        same_fid = http_same.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        http_same.files[same_fid + '_rc'] = {'id': same_fid + '_rc', 'name': rc_name, 'mimeType': 'application/json', 'parents': [n.FOLDER], 'data': b'{}'}
        # Force poll_receipt collision when receipt has same ID as return_id.
        http_rc_col = OwnershipNameHTTP()
        http_rc_col.pc_upload_new(name=rc_name, mime='application/json', data=b'{}', file_id=same_fid)
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'pc_receipt_id_collision'):
            worker.transfer({'operation': 'poll_receipt', 'expected': expected, 'name': rc_name, 'case_identity': identity, 'return_id': same_fid, 'phase_deadline_monotonic': 600.0}, api.Drive(http_rc_col), n, plan=plan)

        # Duplicate return name during poll and duplicate injected mid-readback rejected.
        http_dup = OwnershipNameHTTP()
        id1 = http_dup.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        http_dup.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        with mock.patch.object(worker.time, 'monotonic', return_value=1.0), self.assertRaisesRegex(ValueError, 'duplicate_return'):
            worker.transfer({'operation': 'poll_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'phase_deadline_monotonic': 600.0}, api.Drive(http_dup), n, plan=plan)
        with self.assertRaisesRegex(ValueError, 'duplicate_return'):
            worker.transfer({'operation': 'readback_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'return_id': id1}, api.Drive(http_dup), n, plan=plan)

        # Full readback & receipt validation failures: wrong MIME, trashed, non-private, tampered bytes, bad receipt fields.
        http_bad = OwnershipNameHTTP()
        r_fid = http_bad.pc_upload_new(name=ret_name, mime='application/octet-stream', data=blob)
        valid_rc = {**expected, 'case_identity': identity, 'pc_binary_verified': True, 'checkpoint_verified': False, 'ACK_created': False, 'returned_file_id': r_fid, 'returned_file_name': ret_name}
        c_fid = http_bad.pc_upload_new(name=rc_name, mime='application/json', data=n.raw(valid_rc))
        drive_bad = api.Drive(http_bad)

        http_bad.files[r_fid]['mimeType'] = 'application/json'
        with self.assertRaisesRegex(ValueError, 'file_identity_differs'):
            worker.transfer({'operation': 'readback_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'return_id': r_fid}, drive_bad, n, plan=plan)
        http_bad.files[r_fid]['mimeType'] = 'application/octet-stream'

        http_bad.files[r_fid]['data'] = b'B' * len(blob)
        with self.assertRaisesRegex(ValueError, 'binary_sha_differs'):
            worker.transfer({'operation': 'readback_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'return_id': r_fid}, drive_bad, n, plan=plan)
        http_bad.files[r_fid]['data'] = blob

        http_bad.trash[r_fid] = {'trashed': True}
        with self.assertRaisesRegex(ValueError, 'return_id_differs'):
            worker.transfer({'operation': 'readback_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'return_id': r_fid}, drive_bad, n, plan=plan)
        http_bad.trash.pop(r_fid)

        http_bad.private = False
        with self.assertRaisesRegex(ValueError, 'not_owner_private'):
            worker.transfer({'operation': 'readback_return', 'expected': expected, 'name': ret_name, 'case_identity': identity, 'return_id': r_fid}, drive_bad, n, plan=plan)
        http_bad.private = True

        # Receipt field mismatches.
        for bad_patch in (
            {'returned_file_id': 'other_id'},
            {'returned_file_name': 'other.bin'},
            {'sha256': 'd' * 64},
            {'bytes': 20 * 1024 ** 2},
            {'case_identity': {**identity, 'attempt': 'OTHER'}},
            {'pc_binary_verified': False},
            {'checkpoint_verified': True},
            {'ACK_created': True},
        ):
            http_bad.files[c_fid]['data'] = n.raw({**valid_rc, **bad_patch})
            with self.subTest(bad_patch=bad_patch), self.assertRaisesRegex(ValueError, 'PC_receipt_differs'):
                worker.transfer({'operation': 'pc_receipt', 'expected': expected, 'name': rc_name, 'case_identity': identity, 'return_id': r_fid, 'pc_receipt_id': c_fid}, drive_bad, n, plan=plan)

    def test_three_sizes_driver_orchestration_and_frozen_guard_evidence_compat(self):
        plan = _plan()
        calls = []
        c = SimpleNamespace(
            kind='capacity',
            clock={'overall_deadline_monotonic': 99999999999.0},
            side=self.dir,
            plan=plan,
            n=n,
        )

        def fake_job(ctx, operation, expected, name, **kw):
            calls.append((operation, expected['bytes'], name, list(kw.get('prior_pc_ids', []))))
            mib = expected['bytes'] // (1024 ** 2)
            if operation == 'publish_outward':
                return {'outward_upload': {'readback_verified': True}, 'outward_commit': {'readback_verified': True}}
            if operation == 'poll_return':
                return {'pending': False, 'file_id': f'new_ret_{mib}'}
            if operation == 'readback_return':
                return {'readback_verified': True, 'file_id': kw['return_id']}
            if operation == 'poll_receipt':
                return {'pending': False, 'file_id': f'new_rc_{mib}'}
            if operation == 'pc_receipt':
                return {'pc_receipt_verified': True, 'pc_receipt_id': kw['pc_receipt_id'], 'pc_receipt_sha256': 'e' * 64}
            if operation == 'accept_item':
                return {'readback_verified': True}
            raise AssertionError('unexpected_operation')

        with (
            mock.patch.object(rt, 'load_case', return_value=c),
            mock.patch.object(rt, 'start_guard') as guard,
            mock.patch.object(rt, 'preflight') as preflight,
            mock.patch.object(rt, 'wait_for_guard') as wait,
            mock.patch.object(local, 'make_file', side_effect=lambda path, size: {'bytes': size, 'sha256': 'a' * 64}),
            mock.patch.object(driver, 'job', side_effect=fake_job),
        ):
            driver.run('ARTIFICIAL', 'ARTIFICIAL', 'ARTIFICIAL')

        guard.assert_called_once_with(c)
        preflight.assert_called_once_with(c)
        wait.assert_called_once_with(c, 'capacity_complete')
        report = n.read(self.dir / 'capacity_results.json')
        self.assertTrue(report['complete'] and report['over_limit_rejected'])
        self.assertEqual([item['mib'] for item in report['items']], [12, 20, 32])
        self.assertEqual([item['return_id'] for item in report['items']], ['new_ret_12', 'new_ret_20', 'new_ret_32'])
        self.assertEqual([item['pc_receipt_id'] for item in report['items']], ['new_rc_12', 'new_rc_20', 'new_rc_32'])
        for mib in (12, 20, 32):
            ops = [row[0] for row in calls if row[1] == mib * 1024 ** 2]
            self.assertEqual(ops, ['publish_outward', 'poll_return', 'readback_return', 'poll_receipt', 'pc_receipt', 'accept_item'])
        prior_32 = [row[3] for row in calls if row[1] == 32 * 1024 ** 2][0]
        self.assertEqual(prior_32, ['new_ret_12', 'new_rc_12', 'new_ret_20', 'new_rc_20'])

        # Frozen api_worker.guard_evidence() compatibility check with v2 capacity_results.json.
        (self.dir / 'guard_contract.json').write_bytes(n.raw({'controller': {'pid': 1, 'pgid': 1, 'ppid': 1, 'start_ticks': '1', 'boot_id': 'b'}, 'boot_id': 'b'}))
        (self.dir / 'gate.json').write_bytes(n.raw({'version': 1, 'index': 0, 'stage': 'terminal', 'reason': 'capacity_complete', 'terminal': True}))
        (self.dir / 'guard_stop_attempt.json').write_bytes(n.raw({'reason': 'capacity_complete', 'at_epoch': 100.0, 'known_children': []}))
        (self.dir / 'guard_ready.json').write_bytes(n.raw({'guard': {'pid': 2, 'pgid': 2, 'ppid': 1, 'start_ticks': '2', 'boot_id': 'b'}}))
        with mock.patch.object(api_worker, '_proc_observation', return_value={'status': 'not_present', 'stop_verified': False}):
            evidence = api_worker.guard_evidence({'side': str(self.dir)})
        self.assertEqual(evidence['capture_status'], 'complete')
        self.assertTrue(evidence['capacity']['complete'] and evidence['capacity']['over_limit_rejected'])
        self.assertEqual([item['return_id'] for item in evidence['capacity']['items']], ['new_ret_12', 'new_ret_20', 'new_ret_32'])
        self.assertEqual([item['pc_receipt_id'] for item in evidence['capacity']['items']], ['new_rc_12', 'new_rc_20', 'new_rc_32'])

        # Failure in publish_outward stops immediately and triggers rt.fail(c) without polling.
        fail_dir = self.dir / 'fail_run'
        fail_dir.mkdir()
        c_fail = SimpleNamespace(kind='capacity', clock={'overall_deadline_monotonic': 99999999999.0}, side=fail_dir, plan=plan, n=n)
        fail_calls = []
        def fail_job(ctx, operation, expected, name, **kw):
            fail_calls.append(operation)
            raise OSError('ARTIFICIAL outward failure')
        with (
            mock.patch.object(rt, 'load_case', return_value=c_fail),
            mock.patch.object(rt, 'start_guard'),
            mock.patch.object(rt, 'preflight'),
            mock.patch.object(rt, 'fail') as fail_hook,
            mock.patch.object(local, 'make_file', side_effect=lambda path, size: {'bytes': size, 'sha256': 'a' * 64}),
            mock.patch.object(driver, 'job', side_effect=fail_job),
        ):
            with self.assertRaises(OSError):
                driver.run('ARTIFICIAL', 'ARTIFICIAL', 'ARTIFICIAL')
        self.assertEqual(fail_calls, ['publish_outward'])
        fail_hook.assert_called_once_with(c_fail)

    def test_candidate_builder_disabled_and_noarg_callers(self):
        cand_dir = self.dir / 'cand'
        manifest = build_candidate.write_candidate(cand_dir)
        note = n.parse((cand_dir / 'UNREGISTERED_capacity.ipynb').read_bytes())
        release = n.parse((cand_dir / 'UNREGISTERED_capacity_release.json').read_bytes())
        self.assertFalse(note['metadata']['execution_enabled'])
        self.assertEqual(note['metadata']['capacity_protocol_id'], 'lfm_capacity_roundtrip_v2')
        self.assertEqual(note['metadata']['capacity_return_ownership_revision'], 'SETUP-0072')
        for gate_key in ('root_released', 'case_registered', 'source_review_accepted', 'helpers_review_accepted', 'expected_gpu_attached_storage_only'):
            self.assertFalse(release[gate_key])
        self.assertEqual(release['launch'], '/content/UNREGISTERED_cpu_gate_launch.zip')
        self.assertEqual(release['helper_hashes'], manifest['helper_hashes'])
        self.assertEqual(release['source_hashes'], build_candidate.CORE19_PINS)
        for name, expected_sha in build_candidate.UNTOUCHED_HELPERS.items():
            self.assertEqual(hashlib.sha256((cand_dir / 'helpers' / name).read_bytes()).hexdigest(), expected_sha)
        for script in ('capacity_driver.py', 'capacity_worker.py'):
            buf = io.StringIO()
            with mock.patch.object(sys, 'argv', [script]), contextlib.redirect_stdout(buf):
                runpy.run_path(str(HERE / script), run_name='__main__')
            self.assertIn('DISABLED:', buf.getvalue())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    OUT = args.output.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    allowed_root = (ROOT / 'outputs/harness_review/LFM_DRIVE_RECOVERY_V1/capacity_return_ownership_revision').resolve()
    if not OUT.is_relative_to(allowed_root):
        raise ValueError('owned_output_required')
    stream = io.StringIO()
    started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CapacityRoundtripV2Tests)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    report = {
        'schema_version': 1,
        'setup_id': 'SETUP-0072',
        'protocol_id': 'lfm_capacity_roundtrip_v2',
        'scope': 'new offline authored HTTP/driver/candidate fixtures only',
        'tests': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors),
        'seconds': time.monotonic() - started,
        'actual_SDK_Colab_GPU_model_PCtransfer': 0,
        'old_suite_runs': 0,
        'successful': result.wasSuccessful(),
    }
    (OUT / 'test_output.txt').write_text(stream.getvalue(), encoding='utf-8')
    (OUT / 'test_result.json').write_bytes(n.raw(report))
    print(json.dumps(report, sort_keys=True))
    sys.exit(0 if result.wasSuccessful() else 1)
