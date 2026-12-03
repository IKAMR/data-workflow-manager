"""A44: pure policy for the Simple overview's primary action.

Do not interpret technical completion as professional acceptance, and never
restart a completed job through the original Basic Start handler.
"""
from __future__ import annotations

from app.basic_status_v027_a39 import classify_status


def overview_action(status, *, resume_allowed=False):
    """Return (button text, action, enabled) for a saved job or draft.

    Actions: start, results, continue, busy. 'results' is read-only navigation.
    """
    if status is None:
        return 'Start kontroll…', 'start', True
    _, tone = classify_status(status)
    if tone == 'success':
        return 'Se kontrollresultater…', 'results', True
    if tone == 'running':
        return 'Kontroll pågår…', 'busy', False
    if tone == 'error':
        if resume_allowed:
            return 'Fortsett kontroll…', 'continue', True
        return 'Se kontrollresultater…', 'results', True
    if tone == 'warning':
        return 'Se kontrollresultater…', 'results', True
    return 'Start kontroll…', 'start', True
