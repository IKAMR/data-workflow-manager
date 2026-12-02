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
            status = 'Historisk fullført – etterkontroll gjenstår'
        result.append((pos, name, status, oid))
    for oid in additional_ids(job):
        if oid in present or oid not in BY_ID:
            continue
        label = dependency_label(oid) + ' Tilleggsdeljobb'
        status = 'Separat registrert – kjøring ikke bekreftet'
        if oid == source and state.get('source_completed') is True:
            status = ('Fullført separat – etterkontroll oppdatert' if (state.get('status') == 'current' and
                          (oid != SIEGFRIED or state.get('evidence_run_id')))
                      else 'Fullført separat – etterkontroll ikke bekreftet')
        result.append(('+', label, status, oid))
    return result
