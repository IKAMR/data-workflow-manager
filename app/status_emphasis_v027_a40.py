"""A40 pure presentation rules; never infer archival approval from execution OK."""
from __future__ import annotations


COLORS = {
    'error': ('#A11B25', '#FFB4BD'),
    'warning': ('#945400', '#FFD189'),
    'running': ('#195D91', '#91CFFF'),
    'success': ('#176B40', '#97E6B3'),
}


def tone_from_text(value):
    s = str(getattr(value, 'value', value) or '').strip().casefold()
    if any(w in s for w in ('feil', 'failed', 'error', 'stoppet', 'avbrutt', 'mislykket')):
        return 'error'
    if any(w in s for w in ('avvik', 'warning', 'advarsel', 'krever vurdering', 'mangler evidens', 'blokkert')):
        return 'warning'
    if any(w in s for w in ('kjører', 'kjorer', 'running', 'pågår', 'pagar')):
        return 'running'
    if any(w in s for w in ('fullført', 'fullfort', 'ferdig', 'completed', 'finished', 'gjennomført', 'ok (lagret)')):
        return 'success'
    return ''


def tone_for_job(job):
    if job is None:
        return ''
    return tone_from_text(getattr(job, 'status', ''))


def stopped_index(operations, job_tone):
    """Index of first unfinished task, visual only, not an operation cursor."""
    if job_tone != 'error':
        return None
    for i, op in enumerate(operations or ()):
        if not getattr(op, 'completed', False):
            return i
    return None


def batch_should_show(job_count, eligible_count, *, busy=False):
    return job_count > 1 and eligible_count > 0 and not busy


def color_for_tone(tone, *, dark=False):
    pair = COLORS.get(tone)
    return pair[int(bool(dark))] if pair else ''
