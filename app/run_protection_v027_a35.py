"""Read-only projection of historical completion and current aftercare status."""
from __future__ import annotations

from app.aftercare_v027_a15 import read_aftercare, aftercare_summary
from app.additional_subjobs_v027_a14 import SIEGFRIED, additional_ids
from app.workflow_dependencies_v022_a7 import BY_ID, dependency_label


def completed_job(job):
    if job is None:
        return False
    status = getattr(job, 'status', '')
    status = getattr(status, 'value', status)
    return bool(status == 'Ferdig' and job.workflow_ids and
                job.next_operation_index == len(job.workflow_ids))


def technical_label(job):
    state = read_aftercare(job)
    if not state:
        return ''
    operation = state.get('source_operation')
    if operation not in BY_ID:
        return ''
    if state.get('source_completed') is not True:
        label = 'Ikke fullført'
    elif (state.get('status') == 'current' and
          (operation != SIEGFRIED or state.get('evidence_run_id'))):
        label = 'Fullført separat – verifisert etterkontroll'
    elif operation == SIEGFRIED and state.get('evidence_run_id'):
        label = 'Fullført separat – dokumentomfang verifisert'
    elif operation == SIEGFRIED:
        label = 'Fullført separat – dokumentomfang ikke verifisert'
    else:
        label = 'Fullført separat – oppdatert grunnlag ikke bekreftet'
    return f'{dependency_label(operation)}: {label}'


def status_text(job):
    text = aftercare_summary(job)
    technical = technical_label(job)
    return '\n'.join(x for x in (technical, text) if x)


def pending_operation(job):
    state = read_aftercare(job)
    op = state.get('source_operation')
    return (op if state.get('pending') and op in BY_ID
            and state.get('status') in ('blocked', 'pending', 'running') else None)


def current_rows(job, rows):
    """Do not alter the parent cursor; distinguish invalidated derived rows."""
    state = read_aftercare(job)
    pending = set(state.get('pending', ()))
    source = state.get('source_operation')
    result = []
    present = set()
    for pos, name, status, oid in rows:
        present.add(oid)
        if oid in pending:
            status = 'Utdatert – etterkontroll gjenstår'
            if (state.get('status') == 'blocked' and oid == next(iter(state.get('pending', ())), None)
                    and str(state.get('error', '')).startswith(dependency_label(oid))):
                status = 'Feil – etterkontroll gjenstår'
        elif oid == source and state.get('source_completed') is True:
            status = _source_status(state, oid, separate=False)
        result.append((pos, name, status, oid))
    for oid in additional_ids(job):
        if oid in present or oid not in BY_ID:
            continue
        label = dependency_label(oid) + ' Tilleggsdeljobb'
        status = 'Separat registrert – kjøring ikke bekreftet'
        if oid == source and state.get('source_completed') is True:
            status = _source_status(state, oid)
        elif oid == source:
            status = 'Teknisk deljobb ikke fullført'
        result.append(('+', label, status, oid))
    return result


def _source_status(state, oid, *, separate=True):
    prefix = 'Fullført separat' if separate else 'Fullført'
    if oid == SIEGFRIED:
        if state.get('evidence_run_id'):
            return prefix + ' – dokumentomfang verifisert'
        return prefix + ' – dokumentomfang ikke verifisert'
    if state.get('status') == 'current':
        return prefix + ' – etterkontroll oppdatert'
    return prefix + ' – etterkontroll ikke bekreftet'


def overall_status(job):
    """Status override and tone, not a change to the job's historical state."""
    if not completed_job(job):
        return '', ''
    state = read_aftercare(job)
    if not state:
        return '', ''
    pending = len(state.get('pending', ()))
    if state.get('status') == 'running':
        return f'Etterkontroll pågår ({pending})', 'warning'
    if pending or state.get('status') in ('blocked', 'pending'):
        return f'Etterkontroll gjenstår ({pending})', 'warning'
    if (state.get('status') == 'current' and not state.get('error')
            and not state.get('deferred') and not state.get('not_configured')
            and state.get('source_completed') is True
            and (state.get('source_operation') != SIEGFRIED or state.get('evidence_run_id'))):
        return 'Etterkontroll oppdatert', 'success'
    return 'Etterkontroll ikke verifisert', 'warning'


def operation_tone(label):
    if label.startswith('Feil'):
        return 'error'
    if any(marker in label for marker in ('Utdatert', 'ikke verifisert', 'ikke bekreftet', 'ikke fullført', 'gjenstår')):
        return 'warning'
    if label.startswith('Fullført') and ('dokumentomfang verifisert' in label or 'etterkontroll oppdatert' in label):
        return 'success'
    return ''
