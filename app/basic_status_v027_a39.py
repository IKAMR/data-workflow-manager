"""Read-only Simple Mode status projection. No runner or Work mutations."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SimpleStatus:
    title: str
    tone: str
    detail: str
    progress: str
    pending: str


def _text(value):
    if hasattr(value, 'value'):
        value = value.value
    return str(value or '').strip()


def classify_status(value):
    status = _text(value).casefold()
    if any(word in status for word in ('feil', 'failed', 'error', 'stoppet', 'avbrutt')):
        return 'KONTROLL FEILET', 'error'
    if any(word in status for word in ('avvik', 'warning', 'advarsel', 'vurdering')):
        return 'AVVIK / KREVER VURDERING', 'warning'
    if any(word in status for word in ('kjører', 'kjorer', 'running', 'pågår', 'pagar')):
        return 'KONTROLL PÅGÅR', 'running'
    if any(word in status for word in ('ferdig', 'fullført', 'fullfort', 'completed', 'finished')):
        return 'TEKNISK FULLFØRT', 'success'
    return 'KONTROLLSTATUS: ' + (_text(value).upper() or 'IKKE STARTET'), 'neutral'


def make_status(job_id, job_name, status, operations):
    title, tone = classify_status(status)
    operations = tuple(operations or ())
    completed = sum(bool(getattr(op, 'completed', False)) for op in operations)
    count = len(operations)
    pending = next(((i + 1, op) for i, op in enumerate(operations)
                    if not getattr(op, 'completed', False)), None)
    position = ''
    if pending is not None and tone == 'error':
        n, op = pending
        name = _text(getattr(op, 'name', '')) or _text(getattr(op, 'operation_id', ''))
        position = f'Stoppet ved deljobb {n}/{count}: {name}'
    progress = f'{completed} av {count} deljobber fullført · {round(100 * completed / count)} %' if count else ''
    return SimpleStatus(title, tone, f'{job_id} · {job_name}'.strip(' ·'), progress, position)


def single_continue_label(option):
    """Show exact resume cursor without altering existing resume policy."""
    if option is not None and getattr(option, 'allowed', False):
        position, total = getattr(option, 'position', None), getattr(option, 'total', None)
        if isinstance(position, int) and isinstance(total, int) and 1 <= position <= total:
            return f'Fortsett jobb ({position}/{total})'
    return 'Fortsett jobb'
