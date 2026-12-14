"""Bounded, read-only terminal evidence. Never interprets raw files as success."""
import base64
import hashlib
import os
from pathlib import Path
import re
import stat

PROTOCOL = 'lfm_research_terminal_observation_v1'
RUNTIME = '/content/lfm_drive_recovery'
STATE = Path('/content/lfm_drive_recovery_state')
FILES = ('gate.json', 'completed.json')
MAX_FILE_BYTES = 16 * 1024


def _class(error):
    name = type(error).__name__
    return name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,79}', name) else 'OtherError'


def _unavailable(reason, error=None):
    value = {'status': 'unavailable', 'reason': reason}
    if error is not None:
        value['exception_class'] = _class(error)
    return value


def _link(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


def _read_one(side, name):
    # Every directory below the fixed state root, plus its /content parent, must
    # be an actual directory. Neither caller-provided paths nor link traversal.
    try:
        parents = (STATE.parent, STATE, side.parent.parent.parent, side.parent.parent, side.parent, side)
        seen = set()
        for parent in parents:
            if str(parent) in seen:
                continue
            seen.add(str(parent))
            info = os.lstat(parent)
            if _link(info):
                return _unavailable('parent_symlink_or_reparse')
            if not stat.S_ISDIR(info.st_mode):
                return _unavailable('parent_not_directory')
        path = side / name
        before = os.lstat(path)
        if _link(before):
            return _unavailable('symlink_or_reparse')
        if not stat.S_ISREG(before.st_mode):
            return _unavailable('not_regular_file')
        if before.st_size > MAX_FILE_BYTES:
            return _unavailable('oversize')
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if not stat.S_ISREG(opened.st_mode):
                return _unavailable('not_regular_file')
            if opened.st_size > MAX_FILE_BYTES:
                return _unavailable('oversize')
            if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
                return _unavailable('changed_before_open')
            data = bytearray()
            while len(data) <= MAX_FILE_BYTES:
                block = os.read(descriptor, min(4096, MAX_FILE_BYTES + 1 - len(data)))
                if not block:
                    break
                data.extend(block)
            if len(data) > MAX_FILE_BYTES:
                return _unavailable('oversize')
            after = os.fstat(descriptor)
            current = os.lstat(path)
            stamp = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)
            if _link(current) or stamp(opened) != stamp(after) or stamp(after) != stamp(current):
                return _unavailable('changed_during_read')
            blob = bytes(data)
            if len(blob) != after.st_size:
                return _unavailable('short_read')
            return {'status': 'captured', 'bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest(),
                    'base64': base64.b64encode(blob).decode('ascii')}
        finally:
            os.close(descriptor)
    except FileNotFoundError:
        return _unavailable('missing')
    except BaseException as error:
        return _unavailable('read_failed', error)


def observe(*, root, experiment_id, attempt, worker_wait_returned, worker_returncode):
    """Read only the two fixed terminal files for the supplied trusted identity.

    Identity comes from the SHA-pinned Notebook/plan. No credential, auth output,
    log directory, arbitrary path or SDK is accepted. RC and raw evidence remain
    separate; captured malformed JSON or RC!=0 is never relabelled a success.
    """
    identity_ok = (root == RUNTIME and isinstance(experiment_id, str)
                   and re.fullmatch(r'EXP-[0-9]{4}', experiment_id)
                   and isinstance(attempt, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,200}', attempt))
    wait_ok = type(worker_wait_returned) is bool
    rc_ok = type(worker_returncode) is int and -(2 ** 31) <= worker_returncode < 2 ** 31
    result = {'schema_version': 1, 'protocol_id': PROTOCOL, 'observation_status': 'unavailable',
              'experiment_id': experiment_id if identity_ok else None,
              'attempt': attempt if identity_ok else None, 'root': RUNTIME,
              'worker_wait_returned': worker_wait_returned if wait_ok else None,
              'worker_returncode': worker_returncode if rc_ok else None,
              'worker_returncode_observed': bool(wait_ok and worker_wait_returned and rc_ok),
              'max_file_bytes': MAX_FILE_BYTES, 'actual_session_shutdown_verified': False, 'files': {}}
    if not identity_ok:
        result['reason'] = 'fixed_run_identity_invalid'
        return result
    if not wait_ok or (worker_wait_returned and not rc_ok) or (not worker_wait_returned and worker_returncode is not None):
        result['reason'] = 'worker_returncode_unavailable_or_invalid'
        return result
    try:
        side = STATE / experiment_id / 'launches' / attempt
        result['files'] = {name: _read_one(side, name) for name in FILES}
        result['observation_status'] = 'recorded'
        result['all_requested_files_captured'] = all(value['status'] == 'captured' for value in result['files'].values())
        return result
    except BaseException as error:
        result.update(reason='observer_exception', exception_class=_class(error))
        return result
