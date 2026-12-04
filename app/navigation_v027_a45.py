"""A45: pure read-only navigation rules, shared by both GUI modes."""
from app.basic_status_v027_a39 import classify_status

WORKSPACES = (
    ('Analyse', 'analysis', 'Innhold, metadata og faglige vurderinger'),
    ('Resultatvisninger', 'classic', 'Tekniske resultater og evidens'),
    ('Kvalitetssikring', 'ks', 'Funnvurdering, sjekklister og rapportutkast'),
    ('Kj\u00f8redetaljer', 'runs', 'Deljobber, kj\u00f8rehistorikk og logger'),
)


def opening_step(status=None, *, source='', work='', registered=False):
    if registered:
        _, tone = classify_status(status)
        if tone in ('success', 'warning'):
            return 'overview'
        if tone in ('error', 'running'):
            return 'run'
    if not str(source or '').strip():
        return 'source'
    if not str(work or '').strip():
        return 'work'
    return 'run'


def selected_job(active, *, basic=False, displayed=None, draft=False, edited=False):
    if not active or (basic and (draft or edited or active != displayed)):
        return None
    return active


def history_key(event):
    run = getattr(event, 'run_id', '')
    op = getattr(event, 'operation_id', '')
    if not isinstance(run, str) or not isinstance(op, str) or not run or not op or '|' in run or '|' in op:
        return None
    return run + '|' + op


def exact_history(events, key):
    if not isinstance(key, str) or key.count('|') != 1:
        return None
    matches = [e for e in events if history_key(e) == key]
    return matches[0] if len(matches) == 1 else None
