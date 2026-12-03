"""Read-only classification of persisted subjob execution history (newest first)."""
from __future__ import annotations

import re

_ID = re.compile(r'\[([A-Za-z]\d{3})\]')


def operation_key(label: str) -> str:
    text = str(label or '')
    match = _ID.search(text)
    return match.group(1).upper() if match else ''


def result_kind(text: str) -> str:
    value = str(text or '').casefold()
    if any(token in value for token in ('feil', 'failed', 'error', 'avvik', 'stoppet')):
        return 'failure'
    if any(token in value for token in ('gjennomført', 'gjennomfort', 'fullført',
                                       'fullfort', 'finished', 'completed', 'success')):
        return 'success'
    return 'other'


def classify_history(rows):
    """Return classifications in supplied newest-first order.

    A newer successful run of the SAME operation resolves an older failed
    attempt visually, but the stored failure is never rewritten or removed.
    An unidentified operation is never silently declared recovered.
    """
    seen_success = set()
    statuses = []
    for operation, technical in rows:
        key = operation_key(operation)
        kind = result_kind(technical)
        if kind == 'failure':
            statuses.append('recovered' if key and key in seen_success else 'unresolved')
        else:
            statuses.append('normal')
        if key and kind == 'success':
            seen_success.add(key)
    return tuple(statuses)


def history_label(original, classification):
    if classification == 'recovered':
        return str(original) + ' (senere fullført)'
    if classification == 'unresolved':
        return str(original) + ' (uløst)'
    return str(original)
