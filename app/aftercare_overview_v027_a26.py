"""A26: one read-only aftercare overview for every job in the open list.

The authoritative Work-backed Job objects are already loaded by the workbench.
This module never traverses Source/Work, changes results, infers a successful
repair from 100% main-job progress, or starts an operation.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass

STATE_KEY = 'dwm_a15_aftercare'

OPERATION_NUMBERS = {
    'metadata_inventory': 'A100',
    'validate_xml_schema': 'A110',
    'analyse_arkivstruktur': 'A120',
    'run_noark5_xpath_tests_2026': 'A130',
    'siegfried_pronom_identification': 'A140',
    'arkade5_noark5_test': 'A150',
    'arkade5_pronom_analysis': 'A160',
    'import_arkade5_reports': 'A200',
    'build_noark5_canonical_evidence': 'A210',
    'analyze_noark5_external_evidence': 'A220',
    'audit_noark5_evidence': 'A230',
    'compose_noark5_views': 'A240',
    'build_noark5_depot_report': 'A250',
    'build_noark5_qa_draft': 'A260',
}


def operation_code(operation_id: str) -> str:
    return OPERATION_NUMBERS.get(str(operation_id or ''), str(operation_id or '?'))


@dataclass(frozen=True)
class AftercareRow:
    job_id: str
    job_name: str
    main_status: str
    main_progress: str
    state: str
    label: str
    technical: str
    source_operation: str
    completed: tuple[str, ...]
    pending: tuple[str, ...]
    deferred: tuple[str, ...]
    not_configured: tuple[str, ...]
    error: str
    source_run_id: str
    updated_at: str

    @property
    def title(self) -> str:
        return f'{self.job_id}  {self.job_name}'.strip()

    @property
    def work_pending(self) -> str:
        return ', '.join(operation_code(op) for op in self.pending) or 'Ingen'

    @property
    def details(self) -> str:
        return '\n'.join((
            f'Uttrekk: {self.title}',
            f'Hovedjobb: {self.main_status} ({self.main_progress})',
            f'Teknisk tillegg: {self.technical}',
            f'Etterbehandling: {self.label}',
            f'Kildeoperasjon: {operation_code(self.source_operation) if self.source_operation else "Ikke registrert"}',
            f'Siste kilde-/kjørings-ID: {self.source_run_id or "Ikke registrert"}',
            f'Etterjobber fullført: {", ".join(operation_code(x) for x in self.completed) or "Ingen"}',
            f'Etterjobber gjenstår: {self.work_pending}',
            f'Utsatt til hovedjobb: {", ".join(operation_code(x) for x in self.deferred) or "Ingen"}',
            f'Ikke konfigurert: {", ".join(operation_code(x) for x in self.not_configured) or "Ingen"}',
            f'Sist endret i Work: {self.updated_at or "Ukjent"}',
            f'Feilårsak: {self.error or "Ingen registrert"}',
        ))


def _valid_ids(value: object) -> tuple[str, ...] | None:
    if not isinstance(value, (list, tuple)) or any(not isinstance(x, str) for x in value):
        return None
    return tuple(value)


def _percentage(value: object) -> str:
    try:
        fraction = float(value)
    except (ValueError, TypeError):
        return 'ukjent'
    if not 0 <= fraction <= 1:
        return 'ukjent'
    return f'{fraction:.0%}'


def _row(view, job=None, *, read_error: str = '') -> AftercareRow:
    job_id = str(getattr(view, 'job_id', '') or '')
    name = str(getattr(view, 'name', '') or job_id)
    main_status = str(getattr(view, 'status', 'Ukjent') or 'Ukjent')
    progress = _percentage(getattr(view, 'progress', None))
    raw = getattr(job, 'operation_params', {}).get(STATE_KEY) if job is not None else None
    source = ''
    technical = 'Ikke registrert'
    done: tuple[str, ...] = ()
    pending: tuple[str, ...] = ()
    deferred: tuple[str, ...] = ()
    not_configured: tuple[str, ...] = ()
    error = str(read_error or '')
    run_id = updated = ''

    if read_error or job is None:
        status, label = 'unavailable', 'Status kan ikke leses'
    elif raw is None:
        status, label = 'not_started', 'Ingen separat etterkontroll registrert'
    elif not isinstance(raw, dict):
        status, label = 'invalid', 'Ugyldig etterkontrollstatus – undersøk Work'
    else:
        done_ids = _valid_ids(raw.get('done'))
        pending_ids = _valid_ids(raw.get('pending'))
        deferred_ids = _valid_ids(raw.get('deferred', []))
        unconfigured_ids = _valid_ids(raw.get('not_configured', []))
        state = raw.get('status')
        source = str(raw.get('source_operation') or '')
        run_id = str(raw.get('source_run_id') or '')
        updated = str(raw.get('updated_at_utc') or '')
        error = str(raw.get('error') or '')
        technical = 'Fullført (registrert i Work)' if raw.get('source_completed') is True else 'Ikke fullført'
        if source == 'siegfried_pronom_identification' and raw.get('source_completed') is True:
            technical = ('Fullført – dokumentomfang verifisert' if raw.get('evidence_run_id')
                         else 'Historisk fullført – dokumentomfang ikke verifisert')
        if any(value is None for value in (done_ids, pending_ids, deferred_ids, unconfigured_ids)):
            status, label = 'invalid', 'Ugyldige deljobblister – undersøk Work'
        else:
            done, pending, deferred, not_configured = done_ids, pending_ids, deferred_ids, unconfigured_ids
            if (state == 'current' and raw.get('source_completed') is True
                    and run_id and not pending and not deferred and not not_configured
                    and not error):
                if source == 'siegfried_pronom_identification' and not raw.get('evidence_run_id'):
                    status, label = 'unverified', 'Historisk fullført – dokumentomfang ikke verifisert'
                else:
                    status, label = 'current', 'Oppdatert i Work (faglig vurdering gjenstår)'
            elif state == 'current':
                status, label = 'invalid', 'Motstridende fullført-status – undersøk Work'
            elif state == 'complete_unverified':
                status, label = 'unverified', 'Kjørt, men ikke fullstendig verifisert'
            elif state == 'blocked':
                status, label = 'blocked', f'Stoppet / utdaterte rapporter ({len(pending)} gjenstår)'
            elif state == 'running':
                status, label = 'running', f'Oppdateres ({len(pending)} gjenstår)'
            elif state == 'pending':
                status, label = 'pending', f'Venter / utsatt ({len(pending)} gjenstår)'
            else:
                status, label = 'invalid', 'Ukjent etterkontrollstatus – undersøk Work'

    if main_status.casefold().startswith('frakoblet'):
        status = 'offline'
        label = 'Work frakoblet – lagret status kan ikke bekreftes'
    return AftercareRow(job_id, name, main_status, progress, status, label,
                        technical, source, done, pending, deferred, not_configured,
                        error, run_id, updated)


def aftercare_rows(api) -> tuple[AftercareRow, ...]:
    """Read all *currently loaded* Work jobs consistently, without explicit file reads or writes.

    The lock prevents observing half of a state update from a worker. It is a
    short in-memory read; it never calls save_job_list, jobs run or file reads.
    """
    guard = getattr(api, '_guard', None)
    with guard if guard is not None else nullcontext():
        views = tuple(api.workspace().jobs)
        result = []
        for view in views:
            try:
                job = api._require_job(view.job_id)
                result.append(_row(view, job))
            except (AttributeError, KeyError, RuntimeError, ValueError, TypeError) as exc:
                result.append(_row(view, read_error=str(exc)))
        return tuple(result)


def overview_summary(rows: tuple[AftercareRow, ...]) -> str:
    if not rows:
        return 'Ingen uttrekk registrert.'
    current = sum(row.state == 'current' for row in rows)
    blocked = sum(row.state == 'blocked' for row in rows)
    others = len(rows) - current - blocked
    return (f'{len(rows)} uttrekk · {current} med oppdatert etterbehandling · '
            f'{blocked} stoppet · {others} ikke bekreftet oppdatert')


def should_sync_basic_job(*, selected_id: str | None, displayed_id: str | None,
                          registered_ids: tuple[str, ...], basic_active: bool,
                          busy: bool, draft: bool, pending_edits: bool) -> bool:
    """Only reconcile a worker-changed selection after an idle safe point.

    Never change the operator's unsaved draft or edit, or select a foreign job.
    """
    return bool(basic_active and not busy and not draft and not pending_edits
                and selected_id and selected_id != displayed_id
                and selected_id in registered_ids)
