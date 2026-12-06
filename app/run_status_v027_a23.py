"""A23: a single, presentation-only clock for all live Qt run views.

Time is measured from receipt of real runner events on the GUI thread.
Neither a timer tick, a change of view nor a saved progress snapshot is a
new runner message. No I/O, process polling or job state mutation here.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math
import re
import time

from app.basic_run_feedback_v0111_a3 import elapsed_clock, sanitized_activity_message
from app.workflow_dependencies_v022_a7 import dependency_number
from app.progress_v027_a64 import ProgressMeasure, PREPARING, MILESTONE_PREFIX, parse_count


def operation_label(operation_id: str, name: str) -> str:
    """Use the stable A-number, not the position in the chosen workflow."""
    label = str(name or operation_id or '').strip()
    number = dependency_number(str(operation_id or ''))
    if number is None:
        return label
    prefix = f'A{number:03d}'
    if re.search(r'(?<![\w])' + prefix + r'(?![\w])', label):
        # The new processing operations already carry a suffix [A210] etc.
        label = re.sub(r'\s*\[' + prefix + r'\]\s*$', '', label).strip()
        if label.startswith((prefix + ' ', '[' + prefix + ']')):
            return label
    return f'[{prefix}] {label}'


def history_rows(rows):
    """Keep original keys, times, technical results and selection intact."""
    return [(at, operation_label(op_id, name), kind, state, files, run_id, op_id)
            for at, name, kind, state, files, run_id, op_id in rows]


def _fraction(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) and 0 <= value <= 1 else None


def _name_key(name: str) -> str:
    # Compare catalog labels with the exact names announced by the runner.
    return re.sub(r'\s+', ' ', re.sub(r'\[A\d{3}\]', '', str(name))).strip().casefold()


@dataclass(frozen=True)
class LiveSnapshot:
    job_id: str
    run_kind: str
    overall_percent: int | None
    cursor: int | None
    total: int | None
    operation: str
    operation_percent: int | None
    started_at: str
    operation_elapsed: str
    since_signal: str
    last_message: str
    operation_position: int | None
    operation_failed: bool = False
    since_progress: str = '--:--:--'
    count_summary: str = ''

    @property
    def overall_title(self) -> str:
        mode = 'Arbeidsflyt' if self.run_kind == 'run' else 'Separat deljobb (hovedjobb uendret)'
        if self.cursor is None or self.total is None:
            return f'{self.job_id} · {mode} · fremdrift ukjent'
        return f'{self.job_id} · {mode} · {self.cursor}/{self.total} deljobber behandlet'

    @property
    def timing_text(self) -> str:
        return (f'Start deljobb: {self.started_at}  |  Kjøretid: {self.operation_elapsed}'
                f'  |  Tid siden siste kjøremelding: {self.since_signal}'
                f'  |  Tid siden siste målbare fremdrift: {self.since_progress}'
                + ('\n' + self.count_summary if self.count_summary else ''))

    @property
    def operation_text(self) -> str:
        fraction = ('ikke rapportert' if self.operation_percent is None
                    else f'{self.operation_percent} %')
        return f'{self.operation}  |  Deljobbfremdrift: {fraction}'

    @property
    def compact_text(self) -> str:
        total = 'ukjent' if self.overall_percent is None else f'{self.overall_percent} %'
        return (f'{self.overall_title} ({total})\n{self.operation_text}\n'
                f'{self.timing_text}\nSiste melding: {self.last_message}')


class RunTelemetry:
    """One active execution (the Qt worker is sequential), shared by all views."""

    def __init__(self, *, monotonic=time.monotonic,
                 wall_clock=lambda: datetime.now().astimezone()):
        self._monotonic = monotonic
        self._wall_clock = wall_clock
        self.measure = ProgressMeasure()
        self.job_id = ''
        self.run_kind = ''
        self.active = False
        self.last_signal = None
        self.last_message = ''
        self.operation_name = ''
        self.operation_id = ''
        self.operation_position = None
        self.operation_started = None
        self.operation_started_at = None
        self.operation_ended = None
        self.operation_fraction = None
        self.operation_failed = False

    def _start_operation(self, name, now, *, position=None, operation_id=''):
        self.measure.reset()
        self.operation_name = str(name).strip()
        self.operation_id = str(operation_id or '')
        self.operation_position = position
        self.operation_started = now
        self.operation_started_at = self._wall_clock()
        self.operation_ended = None
        self.operation_fraction = None
        self.operation_failed = False

    def observe(self, event) -> None:
        """Process events even if the operator is looking at a different job."""
        kind = str(getattr(event, 'kind', '') or '')
        job = str(getattr(event, 'job_id', '') or '')
        message = str(getattr(event, 'message', '') or '').strip()
        namespace, _, action = kind.partition('.')
        if not job or namespace not in {'run', 'subjob'}:
            return
        if action == 'started':
            now = self._monotonic()
            self.measure.reset()
            self.job_id, self.run_kind, self.active = job, namespace, True
            self.last_signal = now
            self.last_message = 'Kjøringen er startet.'
            self.operation_name = self.operation_id = ''
            self.operation_position = None
            self.operation_started = self.operation_started_at = self.operation_ended = None
            self.operation_fraction = None
            self.operation_failed = False
            if namespace == 'subjob':
                match = re.match(r'Deljobb (\d+):\s*(.*)', message)
                self._start_operation(match[2] if match else message, now,
                                      position=int(match[1]) if match else None)
            return
        if not self.active or job != self.job_id or namespace != self.run_kind:
            return
        # Persisted-state notifications (and user cancellation requests) are
        # not tool output. Empty progress is not a new message either.
        if action not in {'log', 'progress', 'finished', 'error'}:
            return
        now = self._monotonic()
        if action in {'finished', 'error'}:
            self.last_signal = now
            self.active = False
            if self.operation_started is not None and self.operation_ended is None:
                self.operation_ended = now
            self.last_message = 'Kjøringen er avsluttet.' if action == 'finished' else 'Kjøringen feilet.'
            return
        if action == 'progress':
            value = _fraction(getattr(event, 'progress', None))
            if self.operation_started is not None and self.operation_ended is None:
                self.measure.observe(message, value, now)
            count = self.measure.count
            if message == PREPARING or (count is not None and count.total is None and value != 1):
                self.operation_fraction = None
            elif value is not None:
                self.operation_fraction = value
            if not message:
                return
        elif not message:
            return
        self.last_signal = now
        if action == 'log':
            if message.startswith('START:'):
                self._start_operation(message.partition(':')[2].strip().split('\n', 1)[0], now)
            elif namespace == 'subjob' and message.startswith('SELEKTIV GJENKJØRING:'):
                match = re.match(r'SELEKTIV GJENKJØRING: operasjon (\d+) av \d+ - (.*?) \[([^\]]+)\]', message)
                if match:
                    # subjob.started was the actual start announcement; retain
                    # that time, only refine the operation's identity.
                    if self.operation_started is None:
                        self._start_operation(match[2], now, position=int(match[1]), operation_id=match[3])
                    else:
                        self.operation_name = match[2]
                        self.operation_position = int(match[1])
                        self.operation_id = match[3]
            elif message.startswith(('OK:', 'FEIL:', 'AVBRUTT', 'OK SELEKTIV:', 'FEIL SELEKTIV:')):
                if message.startswith(('FEIL:', 'FEIL SELEKTIV:')):
                    self.operation_failed = True
                if self.operation_started is not None and self.operation_ended is None:
                    self.operation_ended = now
        # Only the exact safe milestone grammar bypasses the existing log
        # sanitizer. It never contains document names, paths or contents.
        milestone = (parse_count(message[len(MILESTONE_PREFIX):])
                     if action == 'log' and message.startswith(MILESTONE_PREFIX) else None)
        self.last_message = (milestone.message if milestone is not None else
                             sanitized_activity_message(message, 'run.' + action)
                             or 'Kjøremelding mottatt – se kjøreloggen.')

    def live_for(self, job_id) -> bool:
        return bool(self.active and job_id and self.job_id == str(job_id))

    def snapshot(self, job_id, details=None) -> LiveSnapshot | None:
        if not self.live_for(job_id):
            return None
        now = self._monotonic()
        job = getattr(details, 'job', None)
        if str(getattr(job, 'job_id', '')) != self.job_id:
            job, details = None, None
        operations = tuple(getattr(details, 'operations', ()) or ())
        cursor = total = overall = None
        if job is not None:
            total = max(0, int(job.operation_count))
            cursor = max(0, min(total, int(job.current_operation)))
            fraction = _fraction(job.progress)
            overall = None if fraction is None else round(100 * fraction)
        position, op_id = self.operation_position, self.operation_id
        name = self.operation_name
        if name or op_id:
            # Do not infer a completed operation from a new cursor when the
            # next START has not yet been received. Prefer the actual event.
            matches = [op for op in operations if (op_id and op.operation_id == op_id)
                       or (name and _name_key(op.name) == _name_key(name))]
            if len(matches) == 1:
                op = matches[0]
                position, op_id, name = int(op.position), op.operation_id, op.name
            elif position is None and cursor is not None and cursor < len(operations):
                candidate = operations[cursor]
                if _name_key(candidate.name) == _name_key(name):
                    position, op_id = cursor + 1, candidate.operation_id
        if name:
            caption = 'Siste deljobb' if self.operation_ended is not None else 'Aktiv deljobb'
            if position is not None and total is not None and 0 < position <= total:
                caption += f' {position}/{total}'
            caption += ': ' + operation_label(op_id, name)
        else:
            caption = 'Venter på startmelding for deljobb'
        end = now if self.operation_ended is None else self.operation_ended
        return LiveSnapshot(
            self.job_id, self.run_kind, overall, cursor, total, caption,
            None if self.operation_fraction is None else (100 if self.operation_fraction == 1 else min(99, round(100 * self.operation_fraction))),
            self.operation_started_at.strftime('%H:%M:%S') if self.operation_started_at else '--:--:--',
            elapsed_clock(self.operation_started, end), elapsed_clock(self.last_signal, now),
            self.last_message or 'Venter på kjøremelding.', position, self.operation_failed,
            elapsed_clock(self.measure.last_advance, end),
            self.measure.summary(end, ended=self.operation_ended is not None),
        )


def live_log_caption(snapshot: LiveSnapshot, selected_id, run_options) -> str:
    """A live clock is never implicitly assigned to a selected historical run."""
    live = [str(run_id) for run_id, status in run_options if str(status) == 'running']
    if len(live) == 1 and str(selected_id or '') == live[0]:
        return snapshot.compact_text
    return 'Aktiv kjøring – ikke status for valgt logg:\n' + snapshot.compact_text
