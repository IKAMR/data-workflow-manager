"""Local, bounded feedback for one receipt-button attempt (not archive evidence)."""
from __future__ import annotations

import re
from uuid import uuid4

OPERATION = 'INDEX_RECEIPTS'
_MODULE = re.compile(r'[A-Za-z_][A-Za-z0-9_.]{0,199}\Z')
_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,99}\Z')


def exception_fields(exc):
    """Safe technical facts for IPC/logging; never serialize exception contents."""
    kind = type(exc).__name__
    data = {'error_type': kind if _NAME.fullmatch(kind) else 'Exception'}
    for key in ('errno', 'winerror'):
        value = getattr(exc, key, None)
        if type(value) is int and -2**31 <= value < 2**31:
            data[key] = value
    name = getattr(exc, 'name', None)
    if isinstance(exc, ImportError) and isinstance(name, str) and _MODULE.fullmatch(name):
        data['module'] = name
    return data


def describe_error(data):
    """Render only validated technical fields from a child or local exception."""
    kind = data.get('error_type')
    result = [kind] if isinstance(kind, str) and _NAME.fullmatch(kind) else []
    for key in ('errno', 'winerror'):
        value = data.get(key)
        if type(value) is int and -2**31 <= value < 2**31:
            result.append(f'{key}={value}')
    name = data.get('module')
    if isinstance(name, str) and _MODULE.fullmatch(name):
        result.append('modul='+name)
    return ', '.join(result)


def stderr_detail(raw):
    """Extract exception class/missing module from a bounded stderr tail.
    Do not copy raw traceback, paths, input data or arbitrary output to logs.
    """
    tail = bytes(raw)[-8192:].decode('utf-8', errors='replace')
    for line in reversed(tail.splitlines()):
        match = re.fullmatch(r"ModuleNotFoundError: No module named '([A-Za-z_][A-Za-z0-9_.]{0,199})'", line)
        if match:
            return 'ModuleNotFoundError, modul='+match[1]
        match = re.match(r'^([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):', line)
        if match:
            return match[1][:100]
    return 'Ingen identifiserbar unntakstype i stderr' if tail.strip() else ''


class ReceiptTrace:
    """Correlate button, listener and result in the existing local app journal."""
    def __init__(self, journal):
        self.journal = journal
        self.run_id = uuid4().hex
        self.job_id = self.job_uid = ''
        self.phase = 'button'
        self.complete = False
        self.log_failed = False

    def bind(self, selection):
        self.job_id = selection.job_id
        self.job_uid = selection.job_uid

    def event(self, event, status, message=''):
        if self.journal is None:
            self.log_failed = True
            return
        try:
            ok = self.journal.record('index_receipts.'+event, status=status,
                job_id=self.job_id, job_uid=self.job_uid, run_id=self.run_id,
                operation_id=OPERATION, message=self.phase+': '+str(message)[:850])
            if not ok:
                self.log_failed = True
        except Exception:
            # Journal failure is visible but cannot prevent the requested read.
            self.log_failed = True

    def finish(self, status, message):
        if not self.complete:
            self.complete = True
            self.event('result', status, message)
        return self.notice(message)

    def notice(self, message):
        if self.log_failed:
            return message+' Lokal applogg kunne ikke skrives.'
        return message
