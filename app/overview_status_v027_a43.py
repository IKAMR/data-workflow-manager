"""A43: read-only label for the run card on Simple Mode overview."""
from __future__ import annotations

from app.basic_status_v027_a39 import classify_status


def run_card_status(status, operations):
    """Return (label, tone) from saved job status, never inferred from inputs."""
    title, tone = classify_status(status)
    operations = tuple(operations or ())
    total = len(operations)
    completed = sum(bool(getattr(item, 'completed', False)) for item in operations)
    progress = f'{completed}/{total} deljobber' if total else 'ingen deljobber'
    if tone == 'success':
        return f'Teknisk fullført – {progress}', 'success'
    if tone == 'running':
        return f'Kontroll pågår – {progress}', 'running'
    if tone == 'error':
        pending = next((i + 1 for i, item in enumerate(operations)
                        if not getattr(item, 'completed', False)), None)
        if pending is not None:
            item = operations[pending - 1]
            operation = str(getattr(item, 'operation_id', '') or getattr(item, 'name', '') or '').strip()
            return f'Kontroll feilet – deljobb {pending}/{total}' + (f' ({operation})' if operation else ''), 'error'
        return 'Kontroll feilet', 'error'
    if tone == 'warning':
        return 'Avvik / krever vurdering – ' + progress, 'warning'
    return None, 'neutral'
