"""Read model for the first professional validation workspace.

No new controls, severity policy or professional storage. Reuse A46's
revision-bound measurements and the established QA/KS evidence pipeline.
All categories here are presentation filters, not persisted decisions.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from dataclasses import dataclass, field, replace
import json
from pathlib import Path
import sqlite3
from typing import Any

from app import validation_presentation_v030_a2 as presentation

LEVELS = ('Oversikt', 'Arkiv', 'Arkivdel', 'Klassifikasjonssystem', 'Klasse',
          'Mappe', 'Registrering', 'Dokumentbeskrivelse', 'Dokumentobjekt', 'Dokumentfil')
CODES = ('arkiv', 'arkivdel', 'klassifikasjonssystem', 'klasse', 'mappe',
         'registrering', 'dokumentbeskrivelse', 'dokumentobjekt', 'dokumentfil')
FILTERS = (('Alle', 'all'), ('Problemomr\u00e5der', 'problems'), ('Feil', 'error'),
           ('Advarsler', 'warning'), ('M\u00e5 unders\u00f8kes', 'review'),
           ('Merknader', 'note'), ('Manglende grunnlag', 'missing'),
           ('Teknisk OK / samsvar', 'ok'))
PROBLEMS = frozenset(('error', 'warning', 'review', 'missing'))
SEVERITY = {'ERROR': 'error', 'WARNING': 'warning', 'REVIEW': 'review',
            'NOTE': 'note', 'INFORMATION': 'note'}
CONTROL_STATES = (
    ('executed_ok', 'Teknisk OK', 'ok'), ('reported_error', 'Rapportert feil', 'error'),
    ('reported_warning', 'Rapportert advarsel', 'warning'), ('not_run', 'Ikke kj\u00f8rt', 'missing'),
    ('interrupted', 'Avbrutt', 'missing'), ('skipped', 'Hoppet over', 'missing'),
    ('unknown', 'Ukjent status', 'missing'), ('not_relevant', 'Ikke relevant', 'info'),
)
COUNT_FIELDS = (
    ('archive_count', 'Arkiv', 1), ('archive_part_count', 'Arkivdeler', 2),
    ('classification_system_count', 'Klassifikasjonssystemer', 3),
    ('class_count', 'Klasser', 4), ('folder_count', 'Mapper', 5),
    ('registration_count', 'Registreringer', 6),
    ('document_description_count', 'Dokumentbeskrivelser', 7),
    ('document_object_count', 'Dokumentobjekter', 8),
)
# Metric identifiers are existing A46 result identifiers, not new XPath.
COUNT_METRICS = {1: ('kdrs.c01', 'archive_count'), 2: ('kdrs.c02', 'archive_part_count'),
                 3: ('kdrs.c05', 'classification_system_count'), 4: ('kdrs.c06', 'class_count'),
                 5: ('kdrs.c08', 'folder_count'), 6: ('kdrs.c14', 'registration_count'),
                 7: ('kdrs.c21', 'document_description_count'), 8: ('kdrs.c24', 'document_object_count'),
                 9: ('siegfried.inventory', 'files_total')}
PART_COUNT_METRICS = {**COUNT_METRICS, 3: ('kdrs.c05_01_r3', 'classification_system_count'),
                      4: ('kdrs.c05_01_r3', 'class_count')}


@dataclass(frozen=True)
class Row:
    group: str
    label: str
    value: str
    status: str
    category: str = 'info'
    source: str = ''
    sha: str = ''
    detail: str = ''
    target: int | None = None
    test_id: str = ''
    raw_preview: Any = None


def matches(category, selected):
    return selected == 'all' or (selected == 'problems' and category in PROBLEMS) or category == selected


def filtered(rows, selected):
    return [row for row in rows if matches(row.category, selected)]


def next_level(current, direction, rows_by_level, selected):
    """Navigation never silently resets the filter or wraps around."""
    for n in range(current + direction, len(LEVELS) if direction > 0 else -1, direction):
        if selected == 'all' or filtered(rows_by_level.get(n, ()), selected):
            return n
    return None


def validation_target(api, job_id):
    """Read the authoritative immutable job-list target, not the UID-less JobView.

    The existing planning API supplies the real Job UID and effective Work
    together. Reject drafts and ambiguous selections; load_session still
    verifies the selected UID against job.json and the exact report/evidence.
    Never infer a UID from a file in a potentially unrelated Work directory.
    """
    if not isinstance(job_id, str) or not job_id:
        raise ValueError('Velg en registrert jobb.')
    job_list, targets = api.planning_targets()
    matches = [target for target in targets if target.job_id == job_id]
    if len(matches) != 1:
        raise ValueError('Valgt jobb finnes ikke entydig i jobblisten.')
    target = matches[0]
    if not isinstance(target.uid, str) or not target.uid.strip() or target.uid.startswith('draft:'):
        raise ValueError('Valgt jobb mangler registrert jobbidentitet (job_uid).')
    if target.profile != 'noark5':
        raise ValueError('Faglig validering i denne versjonen gjelder Noark 5-jobber.')
    if not isinstance(target.work, str) or not target.work.strip():
        raise ValueError('Valgt jobb mangler Work-mappe.')
    if str(target.status).casefold().startswith('frakoblet'):
        raise ValueError('Work er frakoblet for valgt jobb. Koble til riktig Work f\u00f8rst.')
    return job_list, target


def same_validation_target(api, binding):
    """Guard legacy entry points against a changed job list, UID or Work."""
    try:
        return validation_target(api, binding[1].job_id) == binding
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError):
        return False


def part_choices(report):
    parts = report.get('archive_parts') or []
    if not isinstance(parts, list):
        raise ValueError('Ugyldig arkivdelgrunnlag')
    identities = [p.get('archive_part') or {} for p in parts if isinstance(p, dict)]
    if len(identities) != len(parts) or not all(isinstance(p, dict) for p in identities):
        raise ValueError('Ugyldig arkivdelidentitet')
    ids = [p.get('system_id') if isinstance(p.get('system_id'), str) else '' for p in identities]
    counts = Counter(ids)
    return [(ident, str(p.get('title') or ident)) for p, ident in zip(identities, ids)
            if ident and counts[ident] == 1], sum(not i or counts[i] != 1 for i in ids)


def selected_part(report, part_id):
    if not part_id:
        return None
    parts = [p for p in report.get('archive_parts', ())
             if (p.get('archive_part') or {}).get('system_id') == part_id]
    if len(parts) != 1:
        raise ValueError('Valgt arkivdel er ikke entydig')
    return parts[0]


def text(value):
    if value is None or value == '':
        return 'Ikke dokumentert'
    if type(value) is int:
        return f'{value:,}'.replace(',', ' ')
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, indent=2, default=str)
    return str(value)


def metric_row(metric, label=None):
    available = metric.get('status') == 'available'
    technical = str(metric.get('technical') or 'unknown')
    status = 'Lagret verdi' if available else presentation.display_status(str(metric.get('status') or 'Ukjent'))
    cat = 'info' if available else ('error' if technical in ('error', 'failed', 'fail') else
                                   'warning' if technical == 'warning' else 'missing')
    detail = '\n'.join((str(metric.get('test_id') or ''), str(metric.get('metric') or ''),
                       'Teknisk status: ' + technical, str(metric.get('reason') or ''),
                       'Kilde-XML: ' + str(metric.get('source_xml') or ''), '',
                       presentation.readable(metric.get('preview')),
                       'Avgrenset forh\u00e5ndsvisning; \u00e5pne originalen for hele verdien.' if metric.get('truncated') else ''))
    levels = [x for x in metric.get('levels', ()) if type(x) is int and 1 <= x <= 9]
    return Row(str(metric.get('name') or metric.get('test_id') or 'M\u00e5leverdi'),
               label or str(metric.get('metric') or ''),
               presentation.short_distribution(metric.get('preview'), str(metric.get('value')), metric.get('truncated')) if available else 'Ukjent', status, cat,
               str(metric.get('source') or ''), str(metric.get('sha256') or ''), detail,
               levels[0] if len(set(levels)) == 1 else None, str(metric.get('test_id') or ''),
               raw_preview=metric.get('preview'))


def count_rows(report, part_id, metrics, report_rel, report_sha):
    part = selected_part(report, part_id)
    source = part if part is not None else report.get('summary') or {}
    lookup = {(m.get('test_id'), m.get('metric')): m for m in metrics if m.get('status') == 'available'}
    rows = []
    for key, label, level in COUNT_FIELDS + (('files_total', 'Fysiske dokumentfiler', 9),):
        # No whole-archive count for a selected part. A selected part is not
        # evidence for an actual count of archives in that part.
        value = source.get(key) if level != 9 and not (part_id and level == 1) else None
        if part_id and level == 1:
            rows.append(Row('Hovedtall', label, '\u2014', 'Ikke et arkivdeltall', 'info', target=level)); continue
        if part_id and level == 2:
            rows.append(Row('Hovedtall', label, '1 valgt arkivdel', 'Valgt omfang', 'info', report_rel, report_sha, target=level)); continue
        metric = lookup.get((PART_COUNT_METRICS if part_id else COUNT_METRICS).get(level, ()))
        if (type(value) is not int or value < 0) and metric is not None:
            if type(metric.get('preview')) is int and metric['preview'] >= 0:
                rows.append(replace(metric_row(metric, label), target=level)); continue
        if type(value) is int and value >= 0:
            rows.append(Row('Hovedtall', label, text(value), 'Rapportert antall', 'info', report_rel, report_sha,
                            'Opptelling i valgt rapport/omfang. Ikke normativ godkjenning.', level))
        else:
            rows.append(Row('Hovedtall', label, 'Ukjent', 'Ikke dokumentert i valgt omfang',
                            'missing', report_rel, report_sha, target=level))
    return rows


def inventory_total_rows(rows, inventory, part_id):
    """Use the exact whole-extraction A210 count, not an observation count."""
    count = (inventory or {}).get('files')
    if part_id or type(count) is not int or count < 0:
        return rows
    return [Row('Hovedtall', 'Fysiske dokumentfiler', text(count),
                'Lagret Siegfried-inventar (A210)', 'info', inventory.get('source',''),
                inventory.get('sha',''), 'SHA-bundet lagret dokumentstatistikk. Ikke ny filkontroll. Kjøring: '
                + inventory.get('run_id',''), 9) if r.target == 9 else r for r in rows]


def control_rows(coverage, report_rel, report_sha, error='', refs=None):
    rows = []
    for key, title in (('dwm_xpath', 'DWM XPath'), ('arkade_noark', 'Arkade 5 Noark')):
        block = coverage.get(key) or {}
        rel, sha = (refs or {}).get(key, ('', ''))
        counts = block.get('by_state')
        if not block.get('available') or not isinstance(counts, dict):
            rows.append(Row('Kontrollstatus', title, 'Ukjent', 'Manglende verifisert grunnlag',
                            'missing', detail=error)); continue
        for state, label, cat in CONTROL_STATES:
            count = counts.get(state)
            if type(count) is not int or count < 0:
                rows.append(Row(title, label, 'Ukjent', 'Ikke dokumentert', 'missing')); continue
            # Zero errors is useful positive information, but not proof of
            # planned test coverage. Do not show zero as a problem hit.
            actual = cat if count else 'info'
            rows.append(Row(title, label, text(count), 'Testposter, ikke forekomster', actual, rel, sha,
                            detail='Separat kontrollmotor. Teknisk status er ikke depotgodkjenning.'))
    for key, value in (coverage.get('archive_part_reconciliation') or {}).items():
        if not isinstance(value, dict):
            continue
        match = value.get('matches')
        cat = 'ok' if match is True else 'review' if match is False else 'missing'
        label = dict((k,l) for k,l,_ in COUNT_FIELDS).get(key, key)
        rows.append(Row('Avstemming', label, text(value.get('depot_report_total')) + ' / ' +
                        text(value.get('sum_of_archive_parts')),
                        'Samsvar' if match is True else 'Ulikt' if match is False else 'Ikke sammenlignbart',
                        cat, report_rel, report_sha, text(value), 2))
    for issue in coverage.get('control_issues') or ():
        rows.append(Row('Kontrollgrunnlag', str(issue), '', 'Se kontrollgrunnlag', 'review'))
    return rows


def finding_counts(bucket, error=''):
    if not isinstance(bucket, dict):
        return [Row('KS-funn', 'Funnregister', 'Ukjent', 'Ikke verifisert', 'missing', detail=error)]
    if type(bucket.get('finding_count')) is not int:
        rows = [Row('KS-funn', 'Funnregister', 'Ukjent', 'Ikke verifisert', 'missing', detail=error)]
    else:
        rows = [Row('KS-funn', 'Registrerte funn', text(bucket['finding_count']), 'Funnposter, ikke antall tester', 'info')]
        counts = bucket.get('severity_counts') or {}
        for severity, cat in SEVERITY.items():
            count = counts.get(severity, 0)
            rows.append(Row('KS-funn', severity, text(count), 'Opprinnelig alvorlighetskode', cat if count else 'info',
                            detail='Rapportert alvorlighetsgrad. Ikke automatisk faglig avvik eller avvisning.'))
        for severity, count in counts.items():
            if severity not in SEVERITY:
                rows.append(Row('KS-funn', str(severity), text(count), 'Ukjent alvorlighetskode', 'review' if count else 'info'))
        for key, label in (('direct_reviewed_count', 'Direkte KS-vurdert'), ('direct_unreviewed_count', 'Ikke direkte KS-vurdert'),
                           ('clarification_count', 'Krever avklaring'), ('professional_record_count', 'Faglige registreringer')):
            n = bucket.get(key)
            rows.append(Row('Faglig status', label, text(n), 'Lagret status' if n is not None else 'Ikke verifisert',
                            'missing' if n is None else 'review' if key == 'clarification_count' and n else 'info'))
    for key, label in (('depot_assessment', 'Depotvurdering'), ('period_assessment', 'Periodevurdering')):
        value = bucket.get(key)
        status = ('Ikke verifisert' if key not in bucket else 'Ikke registrert' if not value else 'Ikke verifisert' if value.get('blocked') else str(value.get('status') or 'Ukjent'))
        rows.append(Row('Faglig status', label, status, 'Eksisterende vurdering', 'review' if value and value.get('blocked') else 'info'))
    return rows


@dataclass
class Session:
    snapshot: Any
    report_rel: str
    report_sha: str
    version: str
    choices: list
    unresolved_parts: int
    mapping: dict
    coverage: dict = field(default_factory=dict)
    qa_index: dict = field(default_factory=dict)
    professional: dict = field(default_factory=dict)
    qa_error: str = ''
    coverage_error: str = ''
    evidence: dict = field(default_factory=dict)
    control_refs: dict = field(default_factory=dict)
    inventory: dict = field(default_factory=dict)
    inventory_error: str = ''
    document_meta: dict = field(default_factory=dict)
    canonical_sha: str = ''
    qa_snapshot: dict = field(default_factory=dict)
    assessment_status: dict = field(default_factory=dict)
    journal_diagnostics: dict = field(default_factory=dict)

    def refresh_assessments(self, cancelled=None):
        from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
        check_revision(self, cancelled)
        return read_status(self.snapshot.work, self.report_rel, self.report_sha,
                           self.snapshot.job_id, self.snapshot.job_uid, cancelled=cancelled)

    def scope_bucket(self, part_id):
        key = 'part:' + part_id if part_id else 'extract'
        rows = [s for s in self.professional.get('scopes', ()) if s.get('scope_id') == key]
        base = None
        if len(rows) == 1 and rows[0].get('identity_verified'):
            base = dict(rows[0])
        elif not part_id and self.qa_index:
            base = {'finding_count': self.qa_index['finding_count'], 'severity_counts': self.qa_index.get('severity_counts', {})}
        if key in self.assessment_status:
            return dict(base or {}, **self.assessment_status[key])
        return base


def check_revision(session, cancelled=None):
    from app import individual_analysis_v027_a46 as a46
    a46.check_cancel(cancelled)
    root = Path(session.snapshot.work).resolve(strict=True)
    if a46._digest(a46.work_file(root, session.report_rel), cancelled) != session.report_sha:
        raise a46.AnalysisError('Valgt depotrapport er endret. Last grunnlaget p\u00e5 nytt.')
    if session.canonical_sha and a46._digest(a46.work_file(root,'noark5_evidence/canonical-results.json'),cancelled)!=session.canonical_sha:
        raise a46.AnalysisError('Kanonisk evidens er endret. Last grunnlaget på nytt.')


def load_session(work, job_id, job_name, uid, *, cancelled=None, progress=None, format_source=None):
    from app.analysis_workspace_v027_a2 import load_analysis
    from app import individual_analysis_v027_a46 as a46
    from noark5_workflow.reporting.qa_workflow_v022_a3 import build_review_snapshot_v022_a3
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
    from noark5_workflow.reporting import professional_status_v027_a33 as professional
    from noark5_workflow.reporting.qa_work_snapshot_v022_a3 import build_saved_work_snapshot
    from noark5_workflow.reporting.qa_control_coverage_v023_a18 import reconcile_controls
    if progress: progress('Kontrollerer jobb og rapportidentitet')
    snapshot = load_analysis(work, job_id, job_name, uid)
    ctx = a46.bind_context(snapshot, cancelled=cancelled)
    if snapshot.report != ctx.report or (uid and ctx.uid != uid):
        raise a46.AnalysisError('Rapporten ble endret under innlasting eller gjelder annen jobb')
    choices, unresolved = part_choices(ctx.report)
    mapping, _, _, _ = a46.load_catalogs()
    session = Session(snapshot, ctx.report_rel, ctx.anchors[ctx.report_rel], ctx.version,
                      choices, unresolved, mapping.get('test_levels') or {})
    session.canonical_sha=ctx.anchors.get('noark5_evidence/canonical-results.json','')
    session.control_refs['dwm_xpath'] = (ctx.master_rel, ctx.anchors[ctx.master_rel])
    try:
        session.assessment_status = session.refresh_assessments(cancelled)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
        a46.check_cancel(cancelled)
        session.assessment_status = {}
    qa = None
    try:
        a46.check_cancel(cancelled)
        if progress: progress('Leser kontroll- og KS-grunnlag')
        qa = build_review_snapshot_v022_a3(work=ctx.work, depot_report=ctx.report_rel,
                                           **({"format_source":format_source} if format_source else {}),
                                           **({"cancelled":cancelled} if cancelled else {}))
        a46.check_cancel(cancelled)
        index = build_paged_index(ctx.work, qa, cancelled=cancelled,
                                  progress=(lambda n: progress(f'KS-funn: {n:,}')) if progress else None)
        if (index.get('job_uid') != ctx.uid or index.get('depot_report_relative') != ctx.report_rel or
                index.get('depot_sha256') != session.report_sha):
            raise ValueError('KS-indeks gjelder annen jobb eller rapport')
        session.qa_index = index
        session.qa_snapshot = qa
        session.coverage = qa.get('control_coverage') or {}
        for item in index.get('source_files') or ():
            if item.get('path') and item.get('sha256'):
                session.evidence[item['path']] = item['sha256']
        if progress: progress('Leser eksisterende faglige vurderinger')
        session.professional = professional.build_status(ctx.work, qa, index, cancelled=cancelled,
                                progress=(lambda n: progress(f'Faglig status: {n:,}')) if progress else None)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
        a46.check_cancel(cancelled)
        session.qa_error = str(exc)
    # a2: use the exact A210 canonical external source, independently of
    # the ordinary Work bridge and unrelated PRONOM import availability.
    if not (session.coverage.get('arkade_noark') or {}).get('available'):
        try:
            if progress: progress('Verifiserer Arkade-kontroller fra A210')
            coverage, arkade_ref = presentation.arkade_coverage(ctx, cancelled=cancelled)
            selected_arkade = (qa.get('arkade') or {}).get('source') if qa else None
            if selected_arkade and str(selected_arkade).replace('\\','/') != arkade_ref[0]:
                raise ValueError('Arkade-kontrollgrunnlaget gjelder en annen import enn KS')
            session.coverage = coverage
            session.coverage_error = ''
            session.control_refs['arkade_noark'] = arkade_ref
            session.evidence[arkade_ref[0]] = arkade_ref[1]
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
            a46.check_cancel(cancelled)
            session.coverage_error = str(exc)
    # Canonical QA snapshots do not always carry A18. Use the existing saved
    # Work snapshot reader for the very same report, not a new classification.
    if not session.coverage:
        try:
            a46.check_cancel(cancelled)
            if progress: progress('Avstemmer kontrollmotorer fra lagret Work')
            saved = build_saved_work_snapshot(ctx.work, depot_report=ctx.report_rel,
                arkade_evidence=(qa.get('arkade') or {}).get('source') if qa else None)
            refs = [r for r in saved.get('evidence_manifest', ()) if r.get('kind') == 'dwm_depot']
            if len(refs) != 1 or refs[0].get('sha256') != session.report_sha or refs[0].get('path') != ctx.report_rel:
                raise ValueError('Kontrolloversikten gjelder annen rapport')
            session.coverage = saved.get('control_coverage') or {}
            if (session.coverage.get('arkade_noark') or {}).get('available'):
                session.coverage_error = ''
            for item in saved.get('evidence_manifest', ()):
                if item.get('kind') == 'external' and item.get('path') and item.get('sha256'):
                    session.evidence[item['path']] = item['sha256']
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
            a46.check_cancel(cancelled)
            session.coverage_error = str(exc)
            # Even when the external source is unavailable, retain the
            # verified canonical DWM master. Never turn this into Arkade OK.
            try:
                parts = ctx.report.get('archive_parts') or []
                session.coverage = reconcile_controls(master={'tests': list(ctx.entries.values())},
                    depot_tests=(ctx.report.get('technical_validation') or {}).get('tests') or [],
                    depot_summary=ctx.report.get('summary') or {}, parts=parts)
            except (OSError, ValueError, TypeError, KeyError) as sub:
                session.coverage_error += '\n' + str(sub)
    arkade_sha = (session.coverage.get('arkade_noark') or {}).get('source_sha256')
    paths = [rel for rel, digest in session.evidence.items() if arkade_sha and digest == arkade_sha]
    if len(paths) == 1: session.control_refs['arkade_noark'] = (paths[0], arkade_sha)
    try:
        if progress: progress('Leser lagret Siegfried-statistikk fra A210')
        session.inventory = presentation.saved_inventory(ctx, cancelled=cancelled)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
        a46.check_cancel(cancelled)
        session.inventory_error = str(exc)
    try:
        if progress: progress('Leser journal- og periodeutfall fra lagret kontrollgrunnlag')
        from app.journal_period_v031_a31 import load
        session.journal_diagnostics = load(ctx, cancelled=cancelled,
            selected_arkade=(qa.get('arkade') or {}).get('source') if qa else None)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
        a46.check_cancel(cancelled)
        session.journal_diagnostics = {'error': str(exc)}
    check_revision(session, cancelled)
    return session


def document_register_status(session, *, cancelled=None, progress=None):
    """One Work-only A210/A29 reader for all validation routes."""
    from app.document_index_v027_a29 import register_status
    check_revision(session, cancelled)
    if progress: progress('Verifiserer A210, Siegfried-raw/inventar og A29-register')
    state, meta, reason = register_status(session.snapshot, session.inventory, cancelled=cancelled)
    if state == 'missing_input' and session.inventory_error:
        reason += ': '+session.inventory_error
    check_revision(session, cancelled)
    return state, meta, reason


def load_scope(session, part_id='', *, cancelled=None, progress=None, include_documents=True):
    from app import individual_analysis_v027_a46 as a46
    from app.metadata_distribution_v027_a47 import metric_label
    check_revision(session, cancelled)
    if part_id and part_id not in {i for i, _ in session.choices}:
        raise ValueError('Arkivdel er ikke entydig i valgt rapport')
    document_meta = None
    register_state, register_reason = '', ''
    if include_documents:
        register_state, document_meta, register_reason = document_register_status(session,cancelled=cancelled,progress=progress)
    model = a46.load_individual_analysis(session.snapshot, part_id=part_id, cancelled=cancelled, include_documents=bool(document_meta),
        document_meta=document_meta,
        progress=(lambda i,n,t: progress(f'Individuelle analyser {i}/{n} - {t}')) if progress else None)
    if model.get('anchors', {}).get(session.report_rel) != session.report_sha or model.get('part_id') != part_id:
        raise ValueError('M\u00e5leverdier gjelder annen rapport eller omfang')
    report = session.snapshot.report
    rows = {n: [] for n in range(10)}
    totals = count_rows(report, part_id, model.get('metrics', ()), session.report_rel, session.report_sha)
    # A29 file-level index is not required for a whole-extraction count from
    # the exact A210 statistics. Never copy that count into a selected part.
    inventory = session.inventory if not part_id else {}
    if inventory:
        root=Path(session.snapshot.work).resolve(strict=True)
        for rel,digest in ((inventory['source'],inventory['sha']),(inventory['manifest'],inventory['manifest_sha'])):
            if a46._digest(a46.work_file(root,rel),cancelled)!=digest:
                raise a46.AnalysisError('Siegfried-evidens endret. Last grunnlaget på nytt.')
    if part_id and totals[-1].category != 'missing':
        totals[-1] = replace(totals[-1], label='Filer med entydig arkivdelkobling',
                             status='Lagret dokumentregister – ikke fullstendig filinventar per arkivdel')
    totals = inventory_total_rows(totals, inventory, part_id)
    rows[0].extend(totals)
    for row in totals:
        if row.target is not None: rows[row.target].append(row)
    if not part_id:
        rows[0].extend(control_rows(session.coverage, session.report_rel, session.report_sha, session.coverage_error, session.control_refs))
    else:
        rows[0].append(Row('Kontrollstatus', 'Kontrollmotorer', 'Hele uttrekket',
                          'Testutfall er ikke fordelt per arkivdel', 'info'))
    bucket = session.scope_bucket(part_id)
    # Preserve A33's authoritative status. Add a separate read projection for
    # explicitly named Arkade part context, using the same KS finding keys.
    if session.qa_index and part_id:
        try:
            scoped = scope_finding_summary(session, part_id, cancelled=cancelled)
            if scoped['bindings'].get('arkade_context',0) or bucket is None:
                rows[0].extend([
                    Row('KS-funn (inkl. kildekontekst)', 'Funnposter i utvidet omfang', text(scoped['total']), 'Direkte + eksplisitt Arkade-kontekst', 'info'),
                    Row('KS-funn (inkl. kildekontekst)', 'Arkade – angitt system-ID', text(scoped['bindings'].get('arkade_context',0)), 'Kildekontekst, ikke XML-objektbinding', 'review'),
                    Row('KS-funn (inkl. kildekontekst)', 'Direkte vurdert i utvidet omfang', text(scoped['reviewed']), 'Eksisterende funnnøkler', 'info'),
                ])
                for severity,count in scoped['severity'].items():
                    rows[0].append(Row('KS-funn (inkl. kildekontekst)', severity, text(count), 'Funnposter', SEVERITY.get(severity,'review') if count else 'info'))
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
            a46.check_cancel(cancelled)
            rows[0].append(Row('KS-funn (inkl. kildekontekst)', 'Arkade-omfang', 'Utilgjengelig', 'Ikke verifisert', 'missing', detail=str(exc)))
    if part_id and bucket and bucket.get('technical_status'):
        rows[0].append(Row('Kontrollstatus', 'Arkivdelstatus fra rapport', str(bucket['technical_status']),
                          'Rapportert, ikke godkjent', 'info', session.report_rel, session.report_sha, target=2))
    original_counts = finding_counts(bucket, session.qa_error)
    if part_id:
        original_counts = [replace(r, group='KS-funn (direkte binding)') if r.group == 'KS-funn' else r for r in original_counts]
    rows[0].extend(original_counts)
    if session.qa_error:
        rows[0].append(Row('Faglig grunnlag', 'KS / faglig status', 'Delvis eller utilgjengelig', 'Se detaljer', 'missing', detail=session.qa_error))
    if session.coverage_error and not part_id:
        rows[0].append(Row('Kontrollgrunnlag', 'Ekstern kontrollavstemming', 'Delvis eller utilgjengelig', 'Se detaljer', 'missing', detail=session.coverage_error))
    if not part_id and session.unresolved_parts:
        rows[0].append(Row('Arkivdelgrunnlag', 'Ikke entydige arkivdeler', text(session.unresolved_parts),
                           'Kan ikke velges som eget omfang', 'review', session.report_rel, session.report_sha, target=2))
    parts = [selected_part(report, part_id)] if part_id else report.get('archive_parts') or []
    for part in parts:
        identity = part.get('archive_part') or {}
        ident = identity.get('system_id')
        rows[2].append(Row('Arkivdeler', str(identity.get('title') or 'Uten tittel'), text(ident),
                           'Rapportert identitet', 'info' if ident in dict(session.choices) else 'review',
                           session.report_rel, session.report_sha, text(identity), 2))
    for metric in model.get('metrics', ()):
        tid, key = str(metric.get('test_id') or ''), str(metric.get('metric') or '')
        row = metric_row(metric, presentation.metric_label(tid, key, metric_label(tid,key)))
        if tid == 'kdrs.c15':
            row = replace(row, group='Journalposter og dokumenttilknytning (C15)')
        if tid == 'siegfried.inventory' and key == 'files_total':
            row = replace(row,label='Filer i A29-register (valgt omfang)')
        if tid == 'siegfried.inventory' and key == 'puid_preview' and metric.get('status')=='available' and (part_id or not inventory):
            for puid,count in presentation.puid_preview_rows(metric.get('preview')):
                rows[9].append(Row('Siegfried – PUID-fordeling (A29)',puid or '(tom PUID)',text(count),
                    'Avgrenset lagret PUID-utdrag' if metric.get('truncated') else 'Lagret PUID-gruppe',
                    'info',row.source,row.sha,'A29, valgt omfang. '+('Kun entydig arkivdelkobling.' if part_id else 'Ikke ny filkontroll.'),9,
                    raw_preview={'puid':puid,'count':count}))
        for level in set(metric.get('levels', ())) & set(rows):
            # Keep historical tverrg\u00e5ende level 0 as real rows in addition to summary.
            rows[level].append(row)
    accepted = next((m for m in model.get('metrics',()) if document_meta and m.get('test_id')=='siegfried.inventory'
                    and m.get('metric')=='files_total' and m.get('status')=='available'
                    and m.get('sha256') and m.get('sha256')==document_meta.get('index_sha256')),None)
    if include_documents:
        register=Row('Dokumentregister (A29)','Registerstatus','Tilgjengelig' if accepted else 'Ikke tilgjengelig i valgt grunnlag',
                     'Verifisert lagret register' if accepted else 'Klargjør eller undersøk eksisterende grunnlag',
                     'info' if accepted else 'missing', str(accepted.get('source') or '') if accepted else '',
                     str(accepted.get('sha256') or '') if accepted else '',
                     register_reason if not accepted else 'Koblet til valgt rapport og omfang. Avledet register, ikke ny kontroll.',8,
                     raw_preview={'state':register_state,'reason':register_reason})
        for level in (0,8,9): rows[level].append(register)
    if document_meta and include_documents and not part_id:
        rec = document_meta.get('reconciliation') or {}
        if accepted and rec.get('state')=='work_sha256_verified':
            # Same A29 index SHA and selected report. Counts are distinct
            # from file-content checksums and from the older A210 statistics.
            for key,title in (('unique_references','Unike brukbare filreferanser'),('matched_references','Referanser med fysisk fil'),
                ('missing_references','Referanser uten fil'),('repeated_object_references','Gjentatte dokumentobjektreferanser'),
                ('objects_without_usable_reference','Objekter uten brukbar referanse'),('files_without_usable_reference','Filer uten brukbar referanse')):
                n=rec.get(key)
                category='missing' if type(n) is not int else ('ok' if n==0 else 'review') if key in ('missing_references','objects_without_usable_reference','files_without_usable_reference') else 'info'
                r=Row('Dokumentavstemming (A29)',title,text(n),'Lagret referanseavstemming',category,detail='A29-register: '+str(document_meta.get('run_id') or '')+'\nIndeks-SHA: '+str(document_meta.get('index_sha256') or ''),target=9)
                for level in (0,8,9): rows[level].append(r)
    if include_documents:
        from app.document_scope_v027_a29 import REFERENCE_LABELS, REFERENCE_MODEL
        from app.document_index_v027_a29 import reference_counts, reference_database
        counts = None
        if accepted and document_meta.get('reference_model') == REFERENCE_MODEL and (
                document_meta.get('reconciliation') or {}).get('state') == 'work_sha256_verified':
            try:
                counts = reference_counts(reference_database(session.snapshot, document_meta), part_id,cancelled=cancelled)
            except (OSError, ValueError, sqlite3.Error, KeyError) as exc:
                a46.check_cancel(cancelled)
                register_reason = str(exc)
                counts = None
        if counts is None:
            r = Row('Dokumentreferanser (A29)', 'Referansedetaljer', 'Ikke tilgjengelig',
                    'Undersøk / klargjør dokumentregister', 'missing', detail=register_reason+'\nIngen konklusjon om fravær av referanseavvik.', target=8)
            for level in (0,8,9): rows[level].append(r)
        else:
            for code, title in REFERENCE_LABELS.items():
                count = counts.get(code, 0)
                r = Row('Dokumentreferanser (A29)', title, text(count),
                        'Lagret observasjon – ikke normativ konklusjon',
                        'info' if code == 'shared' else 'review' if count else 'ok',
                        str(accepted.get('source') or ''), str(accepted.get('sha256') or ''),
                        detail='Antall dokumentobjekter i valgt omfang. Kildeverifisert XML og lagret '
                        'Siegfried-inventar; ingen ny kontroll av filene. Åpne Dokumentobjekt → Dokumentreferanser for detaljer.',
                        target=8, raw_preview={'reference_category':code})
                for level in (0,8,9): rows[level].append(r)
        from app.document_workflow_v031_a7 import reference_controls
        controls, issues = reference_controls(session,part_id,cancelled=cancelled,progress=progress)
        for control in controls:
            r = Row('Arkade – dokumentkontroller',control['test_id']+' – '+control['name'],
                    control['errors'],control['status'],'review' if control['status']=='Rapportert: feil' else 'info',
                    detail=control['detail'],target=8,test_id=control['test_id'])
            for level in (0,8,9): rows[level].append(r)
    if inventory and include_documents:
        # Always retain the separate A46 index rows, including unavailable
        # state. Do not silently merge historical and current index runs.
        r = Row('Siegfried – A210', 'Lagret filantall', text(inventory['files']),
                          'Dokumentomfang: '+inventory['scope'], 'info', inventory['source'], inventory['sha'],
                          'Kjøring: '+inventory['run_id'], 9)
        for level in (0,8,9): rows[level].append(r)
        for group in inventory['groups']:
            rows[9].append(Row('Siegfried – PUID-fordeling', ' | '.join(str(group.get(k) or '') for k in ('puid','format','version')),
                              text(group['count']), 'Lagret formatidentifikasjon', 'info', inventory['source'], inventory['sha'],
                              presentation.readable(group), 9, raw_preview=group))
    elif include_documents and not part_id and session.inventory_error:
        for level in (0,8,9):
            rows[level].append(Row('Siegfried – A210', 'Lagret statistikk', 'Utilgjengelig', 'Se detaljer', 'missing', detail=session.inventory_error))
    if not part_id:
        for item in model.get('reconciliation', ()):
            status = str(item.get('status') or 'unknown')
            category = 'ok' if status == 'match' else 'review' if status == 'mismatch' else 'missing'
            r = Row('Avstemming', str(item.get('name') or item.get('test_id')) + ' / ' + str(item.get('metric')),
                    status, 'Lagret total mot arkivdelsum', category, str(item.get('source') or ''),
                    str(item.get('sha256') or ''), text(item.get('preview')))
            rows[0].append(r)
    # Explicit date-series semantics; never conflate different date fields.
    from app.analysis_workspace_v027_a2 import annual_rows, METRICS
    part_index = next((i for i,p in enumerate(session.snapshot.parts)
                       if (p.get('archive_part') or {}).get('system_id') == part_id), None) if part_id else None
    if not part_id or part_index is not None:
        years = annual_rows(session.snapshot, part_index)
        if years:
            for i, (key, title) in enumerate(METRICS):
                values = {year: counts[i] for year, counts in years}
                rows[0].append(Row('Perioder / volum', title, f'{len(values)} registrerte år',
                                'Rapportert årsfordeling fra arkivdeler', 'info', session.report_rel, session.report_sha, text(values), 2))
    for cov in model.get('coverage', ()):
        status = str(cov.get('status') or 'unknown')
        cat = 'info' if status in ('available', 'outside_scope') else 'missing'
        row = Row('U1/U2-dekning', str(cov.get('label') or cov.get('id')), f"{cov.get('available',0)} / {cov.get('expected',0)}",
                  presentation.display_status(status), cat, detail=presentation.readable(cov))
        for level in set(cov.get('levels', ())) & set(rows):
            rows[level].append(row)
    # Integrated counts are distinct from A29 and control test counts.
    from app.validation_findings_v031_a4 import GROUP, summarize, summary_rows
    try:
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, load_review_events
        if not session.qa_index: raise ValueError('KS-indeks ikke tilgjengelig')
        if progress: progress('Kartlegger eksisterende KS-funn per hovedområde')
        root,db=_open_index(session.snapshot.work,session.qa_index,digest=True)
        reviews=load_review_events(root,session.qa_index)
        counts=summarize(db,part_id,set(dict(session.choices)),session.mapping,session.version,reviews,cancelled=cancelled)
        for n,items in summary_rows(counts).items(): rows[n].extend(items)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
        a46.check_cancel(cancelled)
        for n in rows:
            rows[n].append(Row(GROUP,'Funnregister','Ukjent','Ikke verifisert','missing',detail=str(exc)))
    check_revision(session, cancelled)
    return rows


def finding_page(session, part_id='', selected='all', page=0, *, cancelled=None, page_size=100, group=None, grouped=False, level=0):
    """Page existing KS index; same exact archive_part_id rule as A33.

    No heuristic mapping from title, line or test name. Findings without a
    verified part remain in whole scope. No new index or decision registry.
    """
    from app import individual_analysis_v027_a46 as a46
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, load_review_events, finding_key
    check_revision(session, cancelled)
    if not session.qa_index:
        raise ValueError(session.qa_error or 'KS-indeks ikke tilgjengelig')
    if part_id and part_id not in dict(session.choices):
        raise ValueError('Arkivdel er ikke entydig')
    if selected not in dict((v,k) for k,v in FILTERS) or type(page) is not int or page < 0 or type(page_size) is not int or not 1 <= page_size <= 100:
        raise ValueError('Ugyldig KS-filter eller side')
    if type(level) is not int or not 0 <= level <= 9: raise ValueError('Ugyldig hovedområde')
    root, db = _open_index(session.snapshot.work, session.qa_index, digest=True)
    reviews = load_review_events(root, session.qa_index)
    projection = presentation.scoped_db(db, part_id, selected, set(dict(session.choices)), page=page,
        page_size=page_size, group=group, cancelled=cancelled, reviews=reviews,
        level=level, mapping=session.mapping, version=session.version)
    total, rows = projection['total'], projection['rows']
    if grouped:
        return {'total':projection['group_total'], 'rows':[{'_validation_group':g,'count':n} for g,n in projection['groups']],
                'page':page,'page_size':page_size,'grouped':True,'finding_total':total}

    output = []
    for key, raw in rows:
        a46.check_cancel(cancelled)
        value = json.loads(raw)
        if value.get('finding_key') != key or finding_key(value) != key:
            raise ValueError('KS-funn har endret identitet')
        event = reviews.get(key) or {}
        binding, kind = presentation.scope_binding(value, set(dict(session.choices)))
        value['_validation_scope_kind'] = {'direct':'Direkte arkivdel-ID','arkade_context':'Arkade: eksplisitt system-ID i kildekontekst','unassigned':'Ikke entydig arkivdelkoblet'}[kind]
        value['_validation_part_id'] = binding
        value['review_status'] = event.get('status') or ''
        value['review_comment'] = event.get('comment') or ''
        value['include_in_ks'] = event.get('include_in_ks', True)
        value['include_in_depot'] = event.get('include_in_depot', True)
        from app.validation_findings_v031_a4 import context
        value['_a4_context'] = context(value,session.version,session.mapping)
        output.append(value)
    return {'total': total, 'rows': output, 'page': page, 'page_size': page_size}


def scope_finding_summary(session, part_id, *, cancelled=None):
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, load_review_events
    root,db = _open_index(session.snapshot.work, session.qa_index, digest=True)
    reviews=load_review_events(root,session.qa_index)
    return presentation.scoped_db(db,part_id,'all',set(dict(session.choices)),page_size=1,cancelled=cancelled,reviews=reviews)


def query_finding_rows(db, part_id, selected, page, *, page_size=100, cancelled=None):
    """Bounded read of an already validated KS index (no public file opening)."""
    conditions, args = [], []
    if part_id:
        conditions.append("json_type(payload, '$.archive_part_id') = 'text' AND json_extract(payload, '$.archive_part_id') = ?")
        args.append(part_id)
    severities = [s for s,c in SEVERITY.items() if matches(c, selected)]
    if selected != 'all':
        clause = 'severity IN (' + ','.join('?' for _ in severities) + ')' if severities else '0'
        args.extend(severities)
        if selected in ('review', 'problems'):
            clause = '(' + clause + ' OR severity NOT IN (' + ','.join('?' for _ in SEVERITY) + '))'
            args.extend(SEVERITY)
        conditions.append(clause)
    where = ' WHERE ' + ' AND '.join(conditions) if conditions else ''
    with closing(sqlite3.connect(Path(db).as_uri() + '?mode=ro', uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())), 1000)
        total = conn.execute('SELECT count(*) FROM findings' + where, args).fetchone()[0]
        rows = conn.execute('SELECT finding_key,payload FROM findings' + where +
                            ' ORDER BY priority,ordinal LIMIT ? OFFSET ?', (*args, page_size, page * page_size)).fetchall()
    return total, rows
