"""Local, bounded feedback for one receipt-button attempt (not archive evidence)."""
from __future__ import annotations

import re
import sys
import os
import threading
from time import monotonic
from version import VERSION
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



def _local_exception_message(exc):
    try:
        return str(exc)[:8192]
    except Exception:
        return describe_error(exception_fields(exc))


def exception_details(exc, *, local_message=False, tb=None):
    """Capture the original stack/chain, without locals or source-line text.

    Raw GUI construction messages are local only; Work/worker messages may
    contain archive data and are represented by technical facts instead.
    """
    chain = []
    seen = set()
    relation = 'exception'
    while exc is not None and id(exc) not in seen and len(chain) < 16:
        seen.add(id(exc))
        trace = tb if tb is not None else exc.__traceback__
        frames = []
        while trace is not None and len(frames) < 256:
            code = trace.tb_frame.f_code
            frames.append(dict(file=code.co_filename, function=code.co_name, line=trace.tb_lineno))
            trace = trace.tb_next
        item = dict(relation=relation, type=type(exc).__module__+'.'+type(exc).__name__,
                    message=_local_exception_message(exc) if local_message and isinstance(exc,TypeError) else describe_error(exception_fields(exc)),
                    frames=frames, stack_truncated=trace is not None)
        chain.append(item)
        tb = None
        if exc.__cause__ is not None:
            exc, relation = exc.__cause__, 'cause'
        elif not exc.__suppress_context__:
            exc, relation = exc.__context__, 'context'
        else:
            exc = None
    return {'exceptions': chain, 'chain_truncated': exc is not None,
            'message_mode': 'local' if local_message else 'technical'}


def runtime_details():
    qt = sys.modules.get('PySide6')
    return {'dwm': VERSION, 'python': sys.version.split()[0],
            'pyside6': getattr(qt, '__version__', ''),
            'pid': os.getpid(), 'thread_id': threading.get_ident()}


class ReceiptTrace:
    """Correlate button, listener and result in the existing local app journal."""
    def __init__(self, journal):
        self.journal = journal
        self.run_id = uuid4().hex
        self.job_id = self.job_uid = ''
        self._phase = 'button'
        self.started = self.phase_started = monotonic()
        self.phase_seconds = {}
        self.worker = {}
        self.last_exception = None
        self.complete = False
        self.log_failed = False

    @property
    def phase(self):
        return self._phase

    @phase.setter
    def phase(self, value):
        if value != self._phase:
            now = monotonic()
            self.phase_seconds[self._phase] = self.phase_seconds.get(self._phase, 0.) + now-self.phase_started
            self._phase = value
            self.phase_started = now

    def bind(self, selection):
        self.job_id = selection.job_id
        self.job_uid = selection.job_uid

    def event(self, event, status, message='', *, diagnostics=None):
        if diagnostics is not None:
            self.last_exception = diagnostics
        if self.journal is None:
            self.log_failed = True
            return
        try:
            now = monotonic()
            phases = dict(self.phase_seconds)
            phases[self.phase] = phases.get(self.phase,0.) + now-self.phase_started
            technical = dict(runtime=runtime_details(), phase=self.phase,
                elapsed_seconds=round(now-self.started,3),
                phase_seconds={k:round(v,3) for k,v in phases.items()},
                worker=dict(self.worker))
            if diagnostics is not None:
                technical['exception'] = diagnostics
            ok = self.journal.record('index_receipts.'+event, status=status,
                job_id=self.job_id, job_uid=self.job_uid, run_id=self.run_id,
                operation_id=OPERATION, message=self.phase+': '+str(message)[:850], technical=technical)
            if not ok:
                self.log_failed = True
        except Exception:
            # Journal failure is visible but cannot prevent the requested read.
            self.log_failed = True

    def finish(self, status, message, *, diagnostics=None):
        if not self.complete:
            self.complete = True
            self.event('result', status, message, diagnostics=(diagnostics or self.last_exception) if status=='error' else diagnostics)
        return self.notice(message)

    def notice(self, message):
        if self.log_failed:
            return message+' Lokal applogg kunne ikke skrives.'
        return message
