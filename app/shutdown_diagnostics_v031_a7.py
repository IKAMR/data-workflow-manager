"""Local shutdown diagnostics, independent of archive data and Work."""
from __future__ import annotations

import json
import re
import sys
from threading import Lock

from app.context_log_v030_a18 import ContextJournal, collect
from app.index_receipt_feedback_v030_a34 import exception_details, runtime_details
from gui_qt.console_alert_v0114_a1 import should_flag_qt_message

EVENT = 'gui.shutdown.'
OPERATION = 'APP_SHUTDOWN'
ACK_KEY = 'qt/a7_shutdown_acknowledged'
MAX_ACK = 500
_ID = re.compile(r'[0-9a-f]{32}\Z')

# Known technical Qt messages, not arbitrary message text from archive code.
_QT_KNOWN = (
    ('QThread: Destroyed while thread', 'QThread ødelagt mens tråden kjørte'),
    ('QObject::killTimer', 'QObject::killTimer'),
    ('QObject::~QObject', 'QObject::~QObject'),
    ('QObject::startTimer', 'QObject::startTimer'),
    ('QObject::disconnect', 'QObject::disconnect'),
    ('QObject::moveToThread', 'QObject::moveToThread'),
    ('QBasicTimer::stop', 'QBasicTimer::stop'),
    ('QBasicTimer::start', 'QBasicTimer::start'),
    ('QSocketNotifier:', 'QSocketNotifier'),
    ('QCoreApplication::', 'QCoreApplication'),
    ('QPainter::', 'QPainter'),
    ('QBackingStore::', 'QBackingStore'),
)


def qt_summary(kind, message):
    if not should_flag_qt_message(kind, message):
        return None
    severity = int(getattr(kind, 'value', kind))
    label = {1: 'Qt-advarsel', 2: 'Qt-kritisk feil', 3: 'Qt-fatal feil'}[severity]
    for prefix, description in _QT_KNOWN:
        if str(message).startswith(prefix):
            return label + ': ' + description
    return label + ' (råtekst ikke lagret)'


class ShutdownDiagnostics:
    def __init__(self, journal=None):
        self.journal = journal if journal is not None else ContextJournal()
        self.phase = ''
        self.lock = Lock()
        self.quitting = False

    def begin_close(self):
        if not self.quitting:
            self.phase = 'close'

    def cancel_close(self):
        if not self.quitting:
            self.phase = ''

    def begin_quit(self):
        self.quitting = True
        self.phase = 'about_to_quit'
        self._record('started', 'started', 'Qt aboutToQuit')

    def returned(self, code):
        self.quitting = True
        self.phase = 'event_loop_returned'
        self._record('returned', 'error' if code else 'ok',
                     'Qt avslutningskode: '+str(int(code)))

    def _record(self, event, status, message, *, technical=None):
        # No GUI callbacks or queued signals; works while widgets are going away.
        with self.lock:
            try:
                details = {'phase': self.phase, 'runtime': runtime_details()}
                if technical:
                    details.update(technical)
                ok = self.journal.record(EVENT + event, status=status,
                                         operation_id=OPERATION, message=message, technical=details)
            except Exception:
                ok = False
            if not ok:
                try:
                    sys.__stderr__.write('[DWM] Kunne ikke skrive lokal avslutningsdiagnostikk.\n')
                except (OSError, AttributeError, ValueError):
                    pass
            return ok

    def exception(self, exc, tb=None, *, channel='python'):
        if not self.phase or exc is None:
            return
        try:
            details = exception_details(exc, tb=tb)
        except Exception:
            details = {'capture_failed': True}
        self._record('exception', 'error', channel + ': ' + type(exc).__name__,
                     technical={'exception': details})

    def qt(self, kind, message):
        if not self.phase:
            return
        summary = qt_summary(kind, message)
        if summary is not None:
            # Treat Qt warning and critical/fatal separately in the notice,
            # never claim a Qt warning means the archive control failed.
            severity = int(getattr(kind, 'value', kind))
            self._record('qt', 'warning' if severity == 1 else 'error', summary,
                         technical={'qt_severity': severity})


def acknowledged(value):
    try:
        items = json.loads(value) if isinstance(value, str) else []
    except (ValueError, TypeError):
        items = []
    return [x for x in items[-MAX_ACK:] if isinstance(x, str) and _ID.fullmatch(x)] if isinstance(items, list) else []


def previous_alerts(directory, seen=(), current_session=''):
    rows, notices = collect(None, local=True, diagnostic_dir=directory)
    seen = set(seen)
    alerts = [r for r in rows if r.event.startswith(EVENT)
              and r.operation_id == OPERATION and r.status in ('error', 'warning')
              and r.session_id != current_session and _ID.fullmatch(r.event_id)
              and r.event_id not in seen]
    return alerts, notices


def acknowledgement_value(seen, alerts):
    return json.dumps(list(dict.fromkeys([*seen, *(r.event_id for r in alerts)]))[-MAX_ACK:])

def alert_details(alerts):
    lines = []
    for row in alerts[:40]:
        lines.extend((row.utc + ' | ' + row.message, ''))
        detail = row.technical.get('exception') if isinstance(row.technical, dict) else None
        chain = detail.get('exceptions') if isinstance(detail, dict) else None
        if not isinstance(chain, list):
            continue
        for entry in chain[:4]:
            if not isinstance(entry, dict):
                continue
            lines.append(str(entry.get('type', '')))
            frames = entry.get('frames')
            if isinstance(frames, list):
                for frame in frames[-40:]:
                    if isinstance(frame, dict):
                        lines.append(f"{frame.get('file','')}:{frame.get('line','')} {frame.get('function','')}")
        lines.append('')
    if len(alerts) > 40:
        lines.append('Flere hendelser finnes i Applogg.')
    return '\n'.join(lines)
