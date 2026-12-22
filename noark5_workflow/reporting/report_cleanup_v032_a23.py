"""Bounded cleanup of explicitly abandoned DWM-private report directories.

A cleanup failure is not a generation/publication failure. Only directories
created by the report pipeline and explicitly handed off for disposal may be
retried. Never scan report roots for similarly named folders.
"""
from __future__ import annotations

import errno
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import stat
from threading import RLock, Thread
from time import sleep

_LOG = logging.getLogger(__name__)
_NAME = re.compile(r'(?:\.dwm-a23-private-|dwm-odt-)[a-z0-9_]{8}\Z')
_DELAYS = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0)
_WINERRORS = {5, 32, 33, 145}
_ERRNOS = {errno.EACCES, errno.EPERM, errno.EBUSY, errno.ENOTEMPTY}
_MODEL = 'dwm.report-cleanup.v1'
_LOCK = RLock()
_PENDING = {}
_WORKER = None


def _identity(path):
    """Reject symlink/junction roots and reparse ancestors before deletion."""
    for item in (path, *path.parents):
        st = item.lstat()
        if (stat.S_ISLNK(st.st_mode) or
                getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)):
            raise ValueError('Utrygg lenke i midlertidig rapportmappe.')
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError('Midlertidig rapportmappe er ikke en katalog.')
        if item == path:
            identity = (st.st_dev, st.st_ino)
    if not identity[1]:
        raise ValueError('Midlertidig rapportmappe mangler stabil filidentitet.')
    return identity


def _record(path):
    path = Path(path)
    if not path.is_absolute() or not _NAME.fullmatch(path.name) or '..' in path.parts:
        raise ValueError('Ikke en kjent DWM-privat rapportmappe.')
    device, inode = _identity(path)
    return {'model': _MODEL, 'path': str(path), 'device': device, 'inode': inode}


def _key(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def _ledger():
    from app.user_data_v032_a13 import ensure_data_root, _mkdir
    root = ensure_data_root() / 'report_operations' / 'cleanup'
    _mkdir(root.parent)
    _mkdir(root)
    return root


def _retryable(exc):
    return getattr(exc, 'winerror', None) in _WINERRORS or exc.errno in _ERRNOS


def _delete(record):
    path = Path(record['path'])
    for attempt in range(len(_DELAYS) + 1):
        try:
            # Repeat identity checks after every wait. If the directory is
            # gone/replaced, never touch whatever might now occupy its name.
            current = _record(path)
        except FileNotFoundError:
            return True
        except (ValueError, OSError) as exc:
            if isinstance(exc, OSError) and _retryable(exc) and attempt < len(_DELAYS):
                sleep(_DELAYS[attempt])
                continue
            return False
        if current != record:
            _LOG.warning('Utsatt rapportopprydding avvist: mappeidentiteten er endret.')
            return True  # retire old ticket; do not delete replacement
        try:
            shutil.rmtree(path)
            return True
        except FileNotFoundError:
            if not os.path.lexists(path):
                return True
            # A Writer child may remove a file while rmtree enumerates it.
            if attempt < len(_DELAYS):
                sleep(_DELAYS[attempt])
                continue
            return False
        except OSError as exc:
            if _retryable(exc) and attempt < len(_DELAYS):
                sleep(_DELAYS[attempt])
                continue
            return False
    return False


def _remember(record):
    key = _key(record)
    _PENDING[key] = record
    try:
        from app.user_data_v032_a13 import _write_json
        _write_json(_ledger() / (key + '.json'), record)
    except (OSError, ValueError, RuntimeError):
        # Current process still retains the ticket; never hide valid output.
        _LOG.warning('Rapportopprydding utsatt; lokal oppryddingsjournal kunne ikke lagres.')


def _forget(key, ticket=None):
    _PENDING.pop(key, None)
    if ticket is not None:
        try:
            ticket.unlink(missing_ok=True)
        except OSError:
            _LOG.warning('Ferdig oppryddingsjournal kunne ikke fjernes.')


def dispose_private_tree(path):
    """Return whether disposal completed, scheduling residuals automatically.

    The caller must own this exact directory and have finished with it.
    Never call this on an active preview or on a final published package.
    """
    with _LOCK:
        try:
            record = _record(path)
        except FileNotFoundError:
            return True
        except (OSError, ValueError):
            _LOG.warning('Midlertidig rapportmappe kunne ikke identitetsverifiseres.')
            return False
        if _delete(record):
            key = _key(record)
            if key in _PENDING:
                try:
                    ticket = _ledger() / (key + '.json')
                except (OSError, ValueError, RuntimeError):
                    ticket = None
                _forget(key, ticket)
            return True
        _remember(record)
    try:
        schedule_cleanup_retry()
    except (OSError, RuntimeError):
        _LOG.warning("Automatisk rapportopprydding utsatt til neste oppstart.")
    return False


def retry_pending_cleanup():
    """Retry only exact recorded, abandoned trees. Safe across restarts."""
    with _LOCK:
        records = dict(_PENDING)
        tickets = {}
        try:
            for ticket in _ledger().glob('*.json'):
                try:
                    st = ticket.lstat()
                    if (not stat.S_ISREG(st.st_mode) or
                            getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
                            or st.st_size > 8192):
                        continue
                    record = json.loads(ticket.read_text(encoding='utf-8'))
                    if (not isinstance(record, dict) or set(record) != {'model','path','device','inode'}
                            or record['model'] != _MODEL or not isinstance(record['path'], str)
                            or type(record['device']) is not int or type(record['inode']) is not int
                            or not record['inode'] or ticket.stem != _key(record)):
                        continue
                    path = Path(record['path'])
                    if not path.is_absolute() or not _NAME.fullmatch(path.name) or '..' in path.parts:
                        continue
                    records[ticket.stem] = record
                    tickets[ticket.stem] = ticket
                except (OSError, ValueError, UnicodeError, TypeError):
                    continue
        except (OSError, ValueError, RuntimeError):
            _LOG.warning('Kunne ikke lese utsatt rapportopprydding.')
        for key, record in records.items():
            if _delete(record):
                _forget(key, tickets.get(key))
            else:
                _PENDING[key] = record
        return len(_PENDING)


def schedule_cleanup_retry():
    """Retry in a bounded background pass, and again on future DWM startup."""
    global _WORKER
    with _LOCK:
        if _WORKER is not None and _WORKER.is_alive():
            return
        def run():
            global _WORKER
            try:
                for i, delay in enumerate((0, 5, 15, 30)):
                    if delay:
                        sleep(delay)
                    # Hand off the worker slot while holding the same lock
                    # as disposal; a new ticket cannot miss its own retry.
                    with _LOCK:
                        if not retry_pending_cleanup() or i == 3:
                            _WORKER = None
                            return
            except (OSError, ValueError, RuntimeError):
                with _LOCK:
                    _WORKER = None
                _LOG.warning('Bakgrunnsopprydding av rapportmapper utsatt.')
        _WORKER = Thread(target=run, name='DWM report cleanup', daemon=True)
        try:
            _WORKER.start()
        except (OSError, RuntimeError):
            _LOG.warning("Automatisk rapportopprydding utsatt til neste oppstart.")
