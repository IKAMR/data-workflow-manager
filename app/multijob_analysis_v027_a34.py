"""Internal comparison of separate, explicitly selected Work jobs.

Reuse the A12/A33 status and report selection contract. Read stored evidence,
not document content; no new checks, review writes or cross-job decisions.
Never turn missing evidence into zero, or sum different jobs/units.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import ntpath
import os
from pathlib import Path, PureWindowsPath
import posixpath
import re
import sqlite3

MODEL = 'dwm.noark5.multijob-analysis.v027-a34.v1'
MAX_JOBS = 50
MAX_RUNS = 1000
MAX_FILES = 30_000_000
MAX_LINE = 2_000_000
MAX_GROUPS = 20_000
HEX = re.compile(r'[a-f0-9]{64}\Z')
RUN_ID = re.compile(r'[A-Za-z0-9_-]{1,200}\Z')
JOB_ID = re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
SUMMARY_FIELDS = ('archive_count', 'archive_part_count', 'folder_count',
                  'registration_count', 'journalpost_count',
                  'document_description_count', 'document_object_count')
SERIES_LABELS = {'folder_created': 'Mapper (opprettet)',
                 'registration_created': 'Registreringer (opprettet)',
                 'journal_date_archive_structure': 'Journalposter (journaldato)',
                 'document_description_created': 'Dokumentbeskrivelser (opprettet)',
                 'document_object_parent_created': 'Dokumentobjekt (forelder opprettet)'}


class ComparisonError(ValueError):
    pass


class ComparisonCancelled(ComparisonError):
    pass


@dataclass(frozen=True)
class JobRequest:
    job_id: str
    job_uid: str
    name: str
    work: str
    # Only supplied when the operator has selected an exact Analyse report.
    report_relative: str = ''
    selection_error: str = ''


def request_from_job(job):
    return JobRequest(str(getattr(job, 'job_id', '') or ''),
                      str(getattr(job, 'job_uid', '') or ''),
                      str(getattr(job, 'name', '') or ''),
                      str(getattr(job, 'effective_work_operations', '') or ''))


def _cancel(cancelled):
    if cancelled is not None and cancelled():
        raise ComparisonCancelled('Sammenligning avbrutt')


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _linked(path):
    return path.is_symlink() or bool(getattr(path, 'is_junction', lambda: False)())


def _stat_signature(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _digest(path, cancelled=None):
    h = sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            _cancel(cancelled)
            h.update(chunk)
    return h.hexdigest()


def _file(root, relative):
    # A32's existing Work-relative path discipline, including junctions.
    from noark5_workflow.reporting.professional_report_v027_a32 import _safe_file
    return _safe_file(root, relative)


def _json(root, relative, *, limit=2_000_000):
    path = _file(root, relative)
    if not path.is_file() or path.stat().st_size > limit:
        raise ComparisonError('Mangler sikker kontrollfil: ' + relative)
    raw = path.read_bytes()
    if len(raw) > limit:
        raise ComparisonError('Kontrollfil er for stor: ' + relative)
    data = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(data, dict):
        raise ComparisonError('Ugyldig kontrollfil: ' + relative)
    return data, sha256(raw).hexdigest()


def _job(request):
    if request.selection_error:
        raise ComparisonError(request.selection_error)
    if (not JOB_ID.fullmatch(request.job_id) or not request.job_uid.strip()
            or not request.work):
        raise ComparisonError('Jobben mangler entydig ID, job_uid eller Work')
    path = Path(request.work)
    if not path.is_absolute() or _linked(path) or not path.is_dir():
        raise ComparisonError('Work er frakoblet eller har utrygg plassering')
    root = path.resolve(strict=True)
    definition, digest = _json(root, 'job.json')
    props = definition.get('job')
    if (definition.get('file_type') != 'dwm-work-job' or definition.get('job_uid') != request.job_uid
            or not isinstance(props, dict) or props.get('job_id') != request.job_id
            or props.get('job_uid', request.job_uid) != request.job_uid):
        raise ComparisonError('Valgt jobb og lagret Work-identitet samsvarer ikke')
    return root, definition, digest


def _selected_report(root, request):
    # Established A12 logic handles explicit selection, unique original report
    # and the A24 selected A250. Do not pick newest report by folder name.
    from noark5_workflow.reporting.qa_decision_v021_a12 import _find_depot
    _, relative = _find_depot(root, request.report_relative or None)
    path = _file(root, relative)
    if (not path.is_file() or path.name != 'depot_validation_report.json'
            or not path.parent.name.startswith(request.job_id + '__')
            or not relative.startswith('noark5_reports/depot_validation/')):
        raise ComparisonError('Depotrapporten tilhører ikke valgt jobb')
    manifest_rel = path.parent.relative_to(root).as_posix() + '/artifact_manifest.json'
    manifest, manifest_sha = _json(root, manifest_rel)
    if (manifest.get('job_uid') != request.job_uid
            or manifest.get('job_id', request.job_id) != request.job_id
            or manifest.get('operation_id', 'build_noark5_depot_report') != 'build_noark5_depot_report'):
        raise ComparisonError('Depotrapportens jobbmanifest har annen identitet')
    model, digest = _json(root, relative, limit=64 * 1024 * 1024)
    if model.get('report_type') != 'noark5_depot_validation':
        raise ComparisonError('Kun original depotvalideringsrapport kan sammenlignes')
    return relative, model, digest, manifest_rel, manifest_sha


def _report_projection(model):
    from noark5_workflow.reporting.period_assessment_a16 import review_candidate
    summary = model.get('summary') or {}
    delivery = model.get('delivery_validation') or {}
    if not isinstance(summary, dict) or not isinstance(delivery, dict):
        raise ComparisonError('Ugyldig lagret rapportgrunnlag')
    version = str(delivery.get('version') or '')
    complete = delivery.get('complete') is True and bool(version)
    metadata = {}
    rules = delivery.get('rules') or []
    if not isinstance(rules, list):
        raise ComparisonError('Ugyldige lagrede metadatakontroller')
    if complete:
        for rule in rules:
            if not isinstance(rule, dict):
                raise ComparisonError('Ugyldig metadatakontroll')
            mid = rule.get('metadata_id')
            if not isinstance(mid, str) or not re.fullmatch(r'M\d{3}', mid):
                continue
            if mid in metadata:
                raise ComparisonError('Metadatakontroll har ikke entydig ID: ' + mid)
            observed = _count(rule.get('observed_count'))
            deviations = _count(rule.get('delivery_deviations'))
            if observed is not None and deviations is not None and deviations > observed:
                # Do not invent a rate when the reported units/counts disagree.
                observed = None
            metadata[mid] = {'observed': observed, 'deviations': deviations,
                             'status': str(rule.get('status') or '')}
    periods = review_candidate(model)
    # Part identity is local to this report; equal titles across jobs never
    # imply equal archive parts. Unknown/duplicate native IDs remain unknown.
    from noark5_workflow.reporting.professional_status_v027_a33 import _parts
    original_parts = model.get('archive_parts') or []
    part_rows = []
    for ident, part in zip(_parts(model), original_parts):
        known = ident['identity_verified']
        part_rows.append({**ident, 'counts': {name: _count(part.get(name)) if known else None
                                             for name in SUMMARY_FIELDS}})
    return {'parts': part_rows, 'counts': {name: _count(summary.get(name)) for name in SUMMARY_FIELDS},
            'technical_status': str((model.get('technical_validation') or {}).get('status') or 'Ikke dokumentert'),
            'noark_version': version, 'metadata_complete': complete, 'metadata': metadata,
            'delivery_status': str(delivery.get('status') or ''), 'periods': periods,
            'report_run_id': str(model.get('run_id') or '')}


def _professional(root, request, relative, digest, *, cancelled, progress):
    from noark5_workflow.reporting.qa_workflow_v022_a3 import build_review_snapshot_v022_a3
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
    from noark5_workflow.reporting.professional_status_v027_a33 import build_status
    _cancel(cancelled)
    snapshot = build_review_snapshot_v022_a3(work=root, depot_report=relative)
    _cancel(cancelled)
    index = build_paged_index(root, snapshot, cancelled=cancelled, progress=progress)
    if (index.get('job_uid') != request.job_uid or index.get('depot_report_relative') != relative
            or index.get('depot_sha256') != digest):
        raise ComparisonError('KS-indeksen er ikke bundet til valgt depotrapport')
    status = build_status(root, snapshot, index, cancelled=cancelled, progress=progress)
    if (status.get('job_uid') != request.job_uid or status.get('depot_report_relative') != relative
            or status.get('depot_sha256') != digest or status.get('complete') is not True):
        raise ComparisonError('Faglig status gjelder en annen jobb eller rapport')
    return status


def _windows_path(value):
    return isinstance(value, str) and bool(PureWindowsPath(value).drive)


def _path_token(value, windows):
    # Deliberately lexical: comparison of saved Work must also work without
    # live Source. An unprovable path alias is unavailable, not guessed.
    if not isinstance(value, str) or not value or '\x00' in value:
        return ''
    module = ntpath if windows else posixpath
    if not module.isabs(value) or (windows and not _windows_path(value)):
        return ''
    return module.normcase(module.normpath(value))


def _timestamp(value):
    try:
        moment = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if moment.tzinfo is not None:
            return moment.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        pass
    raise ComparisonError('Siegfried-kjøringen mangler entydig tidspunkt')


def _select_siegfried(root, request, definition, cancelled):
    from app.document_scope_v027_a29 import scope_name
    base = 'external_evidence/siegfried'
    folder = _file(root, base)
    if not folder.is_dir():
        raise ComparisonError('Ingen lagret Siegfried-kjøring')
    candidates = []
    for number, child in enumerate(folder.iterdir(), 1):
        _cancel(cancelled)
        if number > MAX_RUNS:
            raise ComparisonError('For mange Siegfried-kjøringer for sikker sammenligning')
        if child.name.startswith('.'):
            continue  # A10 copy-published partial checkpoints are not completed runs.
        if _linked(child):
            raise ComparisonError('Lenket Siegfried-kjøringsmappe')
        if not child.is_dir():
            continue
        rel = base + '/' + child.name + '/manifest.json'
        if not _file(root, rel).exists():
            continue
        manifest, digest = _json(root, rel)
        if manifest.get('file_type') != 'dwm-siegfried-run':
            continue
        if manifest.get('job_id') != request.job_id and manifest.get('job_uid') != request.job_uid:
            continue
        if (manifest.get('job_id') != request.job_id
                or manifest.get('job_uid') not in ('', None, request.job_uid)):
            raise ComparisonError('Siegfried-historikk har motstridende jobbidentitet')
        # Keep old manifests in selection: a newer historical/unknown scope
        # must not be silently replaced by an older document-only run.
        candidates.append((_timestamp(manifest.get('created_at')), child.name, manifest, digest, rel))
    if not candidates:
        raise ComparisonError('Ingen lagret Siegfried-kjøring for valgt jobb')
    candidates.sort(key=lambda item: (item[0], item[1]))
    timestamp, name, manifest, manifest_sha, rel = candidates[-1]
    if (len(candidates) > 1 and candidates[-2][0] == timestamp
            and not all(item[2].get('run_id') == item[1] for item in candidates if item[0] == timestamp)):
        raise ComparisonError('Siegfried-kjøringer har likt tidspunkt uten sikker run-ID')
    scope = scope_name(manifest.get('source_scope'))
    if not scope:
        raise ComparisonError('Historisk/ukjent Siegfried-omfang; ikke sammenlignbart med dokumentinventar')
    total = _count(manifest.get('files_total'))
    if (not RUN_ID.fullmatch(name) or manifest.get('run_id') != name
            or manifest.get('job_uid') != request.job_uid
            or manifest.get('raw_file') != 'siegfried_files.jsonl'
            or total is None or total > MAX_FILES
            or not HEX.fullmatch(str(manifest.get('raw_sha256') or ''))
            or not HEX.fullmatch(str(manifest.get('inventory_sha256') or ''))):
        raise ComparisonError('Siegfried-manifest mangler komplett, varig kjøringsbinding')
    source = manifest.get('source_root')
    windows = _windows_path(source)
    token = _path_token(source, windows)
    props = definition['job']
    known = {_path_token(props.get(key), windows) for key in
             ('source_extraction', 'source_unzipped', 'source_root')}
    if not token or token not in known:
        raise ComparisonError('Lagret Siegfried-kilde samsvarer ikke med Work-jobben')
    return manifest, manifest_sha, rel, scope, total, source, windows


def _scan_saved_formats(root, manifest, relative, scope, total, source, windows,
                        *, cancelled, progress):
    """Stream the two already saved JSONL files, not Source document bytes.

    A6 classifies each physical file exactly once. Temporary SQLite uniqueness
    checking spills to disk instead of keeping millions of paths in memory.
    No new persistent index is required for cross-job PUID comparisons.
    """
    from app.document_scope_v027_a29 import inventory_key, reference_key
    from app.noark5_document_workbench_v027_a6 import _raw_record
    base = relative.rsplit('/', 1)[0] + '/'
    raw = _file(root, base + 'siegfried_files.jsonl')
    inv = _file(root, base + 'file_inventory.jsonl')
    if not raw.is_file() or not inv.is_file():
        raise ComparisonError('Lagret Siegfried-råfil eller inventar mangler')
    raw_sha, inv_sha = sha256(), sha256()
    groups = Counter()
    names = {}
    module = ntpath if windows else posixpath
    count = 0
    # SQLite's empty filename is a private temporary DB, deleted on close.
    with closing(sqlite3.connect('')) as seen, raw.open('rb') as results, inv.open('rb') as inventory:
        initial = (_stat_signature(os.fstat(results.fileno())), _stat_signature(os.fstat(inventory.fileno())))
        seen.execute('PRAGMA temp_store=FILE')
        seen.execute('CREATE TABLE paths (key TEXT PRIMARY KEY) WITHOUT ROWID')
        while True:
            _cancel(cancelled)
            line = results.readline(MAX_LINE + 1)
            ref = inventory.readline(MAX_LINE + 1)
            if not line and not ref:
                break
            if not line or not ref or len(line) > MAX_LINE or len(ref) > MAX_LINE or count >= total:
                raise ComparisonError('Ufullstendig eller motstridende Siegfried-inventar')
            raw_sha.update(line)
            inv_sha.update(ref)
            result, entry = json.loads(line), json.loads(ref)
            if (not isinstance(result, dict) or not isinstance(entry, dict)
                    or _count(entry.get('size')) is None or _count(entry.get('mtime_ns')) is None):
                raise ComparisonError('Ugyldig lagret filpost')
            rel = entry.get('path')
            inventory_key(rel, scope)
            key = reference_key(rel, windows=windows)
            try:
                seen.execute('INSERT INTO paths VALUES (?)', (key,))
            except sqlite3.IntegrityError as exc:
                raise ComparisonError('Duplisert dokumentsti i inventaret') from exc
            expected = _path_token(module.join(source, *rel.split('/')), windows)
            if not expected or _path_token(result.get('filename'), windows) != expected:
                raise ComparisonError('Siegfried-råfil og inventar viser ikke samme dokumentsti')
            puid, name, _version, _state = _raw_record(result)
            groups[puid] += 1
            if name and not names.get(puid):
                names[puid] = name
            if len(groups) > MAX_GROUPS:
                raise ComparisonError('For mange filformatgrupper')
            count += 1
            if count % 10000 == 0:
                seen.commit()
                if progress:
                    progress(count)
        if (count != total or raw_sha.hexdigest() != manifest['raw_sha256']
                or inv_sha.hexdigest() != manifest['inventory_sha256']):
            raise ComparisonError('Filantall eller SHA-256 stemmer ikke med lagret Siegfried-manifest')
        if initial != (_stat_signature(raw.stat()), _stat_signature(inv.stat())):
            raise ComparisonError('Siegfried-råfil eller inventar ble endret under lesing')
    if progress:
        progress(count)
    return dict(sorted(groups.items())), names, initial


def _formats(root, request, definition, *, cancelled, progress):
    manifest, manifest_sha, relative, scope, total, source, windows = _select_siegfried(
        root, request, definition, cancelled)
    groups, names, initial = _scan_saved_formats(root, manifest, relative, scope, total, source, windows,
                                        cancelled=cancelled, progress=progress)
    # The selected manifest/run must still be the same after the scan.
    current = _select_siegfried(root, request, definition, cancelled)
    base = relative.rsplit('/', 1)[0] + '/'
    if (current[1:3] != (manifest_sha, relative) or initial != tuple(
            _stat_signature(_file(root, base + filename).stat())
            for filename in ('siegfried_files.jsonl', 'file_inventory.jsonl'))):
        raise ComparisonError('Siegfried-grunnlaget endret seg under sammenligning')
    return {'scope': scope, 'run_id': manifest['run_id'], 'files_total': total,
            'groups': groups, 'names': names, 'raw_sha256': manifest['raw_sha256'],
            'inventory_sha256': manifest['inventory_sha256'], 'manifest_sha256': manifest_sha,
            'manifest_relative': relative, 'created_at': str(manifest['created_at']),
            'program_version': str(manifest.get('program_version') or ''),
            'signature': str(manifest.get('signature') or ''),
            'identified': sum(n for p, n in groups.items() if not p.startswith('__')),
            'unidentified': groups.get('__unidentified__', 0),
            'ambiguous': groups.get('__ambiguous__', 0), 'errors': groups.get('__error__', 0)}


def _empty(request):
    return {'job_id': request.job_id, 'job_uid': request.job_uid, 'name': request.name,
            'work': request.work, 'report': None, 'professional': None, 'formats': None,
            'issues': {}, 'state': 'unavailable'}


READ_ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, sqlite3.Error)


def _one(request, *, include_professional, include_formats, cancelled, progress):
    result = _empty(request)
    _cancel(cancelled)
    try:
        root, definition, job_sha = _job(request)
    except READ_ERRORS as exc:
        result['issues']['work'] = str(exc)
        return result
    try:
        relative, model, digest, manifest_rel, manifest_sha = _selected_report(root, request)
        result['report'] = {**_report_projection(model), 'relative': relative,
                            'sha256': digest, 'manifest_sha256': manifest_sha}
        if include_professional:
            try:
                status = _professional(root, request, relative, digest, cancelled=cancelled,
                                       progress=lambda n: progress('KS og faglig status', n))
                # Do not retain private review text or sum across jobs. A33's
                # independently verified scope counts are the comparison basis.
                result['professional'] = {k: status.get(k) for k in (
                    'job_uid', 'depot_report_relative', 'depot_sha256', 'index_sha256',
                    'catalog_revision', 'qa_revision', 'checklist_revision', 'created_utc', 'scopes')}
                # Keep selected years, but not annotation text, from A33's
                # exact-scope period evidence.
                result['professional']['period_years'] = {
                    r['direct_scope']: (r.get('evidence') or {}).get('selected_years')
                    for r in status.get('records', ()) if r.get('family') == 'Periodevurdering'
                    and not r.get('blocked') and r.get('direct_scope') != 'unassigned'}
            except READ_ERRORS as exc:
                _cancel(cancelled)
                result['issues']['professional'] = str(exc)
        else:
            result['issues']['professional'] = 'Ikke valgt ved innlasting'
    except READ_ERRORS as exc:
        _cancel(cancelled)
        result['report'] = result['professional'] = None
        result['issues']['report'] = str(exc)
    _cancel(cancelled)
    if include_formats:
        try:
            result['formats'] = _formats(root, request, definition, cancelled=cancelled,
                                        progress=lambda n: progress('Lagret Siegfried-inventar', n))
        except READ_ERRORS as exc:
            _cancel(cancelled)
            result['issues']['formats'] = str(exc)
    else:
        result['issues']['formats'] = 'Ikke valgt ved innlasting'
    if result['report'] is not None:
        try:
            if (_digest(_file(root, relative), cancelled) != digest
                    or _digest(_file(root, manifest_rel), cancelled) != manifest_sha):
                raise ComparisonError('Depotrapport eller jobbmanifest ble endret under innlasting')
        except READ_ERRORS as exc:
            _cancel(cancelled)
            result['report'] = result['professional'] = None
            result['issues']['report'] = str(exc)
    try:
        if _digest(_file(root, 'job.json'), cancelled) != job_sha:
            raise ComparisonError('Work-jobbdefinisjonen endret seg under innlasting')
    except READ_ERRORS as exc:
        _cancel(cancelled)
        result['report'] = result['professional'] = result['formats'] = None
        result['issues']['work'] = str(exc)
    _cancel(cancelled)
    required = ['report'] + (['professional'] if include_professional else []) + (['formats'] if include_formats else [])
    available = sum(result[k] is not None for k in required)
    result['state'] = 'complete' if available == len(required) else 'partial' if available else 'unavailable'
    return result


def compare_jobs(requests, *, include_professional=True, include_formats=True,
                 cancelled=None, progress=None):
    """Independent per-job snapshots, no parallel Source access or decisions."""
    requests = tuple(requests)
    if not 2 <= len(requests) <= MAX_JOBS or any(not isinstance(r, JobRequest) for r in requests):
        raise ComparisonError(f'Velg mellom 2 og {MAX_JOBS} jobber')
    uids = Counter(r.job_uid for r in requests if r.job_uid)
    paths = []
    for r in requests:
        _cancel(cancelled)
        try:
            paths.append(Path(r.work).resolve(strict=False) if r.work and Path(r.work).is_absolute() else None)
        except (OSError, RuntimeError, ValueError):
            paths.append(None)
    duplicates = Counter(p for p in paths if p is not None)
    results = []
    for n, (request, path) in enumerate(zip(requests, paths), 1):
        _cancel(cancelled)
        if progress:
            progress(n, len(requests), request.job_id, 'Kontrollerer Work', 0)
        if ((request.job_uid and uids[request.job_uid] > 1)
                or (path is not None and duplicates[path] > 1)):
            row = _empty(request)
            row['issues']['work'] = 'Samme varige jobb-ID eller Work valgt flere ganger; ingen dobbelttelling'
        else:
            def notify(stage, count):
                if progress:
                    progress(n, len(requests), request.job_id, stage, count)
            row = _one(request, include_professional=include_professional,
                       include_formats=include_formats, cancelled=cancelled, progress=notify)
        results.append(row)
    _cancel(cancelled)
    return {'model_id': MODEL, 'automatic_approval': False, 'jobs': results,
            'created_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'include_professional': include_professional, 'include_formats': include_formats,
            'limitations': ['Separate øyeblikksbilder, ikke en felles depotbeslutning eller normativ sammenligning.',
                'Ingen summer på tvers av uttrekk, dato- eller funntyper.',
                'Manglende evidens er ukjent; null betyr verifisert null i aktuell måleenhet.',
                'Siegfried sammenlignes som siste fullførte, identitetsbundne dokumentinventar; kan ha annen kjøretid enn depotrapporten.',
                'Ulike Siegfried-/signaturversjoner kan påvirke identifikasjonen.',
                'Faglig status viser A33-koblinger, ikke en godkjenningsprosent.']}


def whole(job):
    return next((r for r in (job.get('professional') or {}).get('scopes', ())
                 if r.get('scope_id') == 'extract'), {})


def puid_matrix(model):
    """One physical file per PUID/pseudo group; absent only means zero when known."""
    jobs = model['jobs']
    keys = sorted({p for job in jobs if job['formats'] is not None for p in job['formats']['groups']},
                  key=lambda p: (p.startswith('__'), p))
    for puid in keys:
        names = sorted({job['formats']['names'].get(puid, '') for job in jobs
                        if job['formats'] is not None} - {''})
        yield (puid, ' / '.join(names), *(job['formats']['groups'].get(puid, 0)
              if job['formats'] is not None else None for job in jobs))


def metadata_matrix(model):
    """Same M-ID in different Noark versions is deliberately a different row."""
    jobs = model['jobs']
    keys = sorted({(job['report']['noark_version'], mid) for job in jobs if job['report'] is not None
                   for mid in job['report']['metadata']})
    for version, mid in keys:
        values = []
        for job in jobs:
            report = job['report']
            rule = report['metadata'].get(mid) if report is not None and report['noark_version'] == version else None
            values.append(rule['deviations'] if rule is not None else None)
        yield (version, mid, *values)


STATE = {'complete': 'Tilgjengelig', 'partial': 'Delvis tilgjengelig', 'unavailable': 'Utilgjengelig'}

def _years(value):
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return str(value[0]) + '–' + str(value[1])
    return None


def _assessment(value, *, available):
    if not available:
        return None
    if not value:
        return 'Ikke registrert'
    return 'Sperret: ' + str(value.get('status') or '') if value.get('blocked') else value.get('status')


def comparison_tables(model):
    """Presentation-neutral complete logical tables for the paged GUI."""
    jobs = model['jobs']
    headers = tuple(j['job_id'] + ' · ' + j['name'] for j in jobs)
    summary, professional, periods, rules, sources, parts = [], [], [], [], [], []
    tables = {}
    for job, label in zip(jobs, headers):
        report = job['report'] or {}
        counts, formats, prof = report.get('counts', {}), job['formats'] or {}, whole(job)
        physical = formats.get('files_total')
        objects = counts.get('document_object_count')
        summary.append((job['job_id'], job['name'], STATE[job['state']], report.get('noark_version') or None,
                        report.get('technical_status'), counts.get('archive_count'), counts.get('archive_part_count'),
                        counts.get('folder_count'), counts.get('registration_count'), counts.get('journalpost_count'),
                        counts.get('document_description_count'), objects, physical,
                        physical-objects if physical is not None and objects is not None else None,
                        len(formats['groups']) if formats else None, formats.get('identified'), formats.get('unidentified'),
                        formats.get('ambiguous'), formats.get('errors'), prof.get('finding_count'),
                        _assessment(prof.get('depot_assessment'), available=bool(prof))))
        for part in report.get('parts', ()):
            pc = part['counts']
            parts.append((job['job_id'], job['name'], part['ordinal'], part['title'],
                          part['native_id'] or None, part['technical_status'],
                          'Entydig' if part['identity_verified'] else part['identity_warning'],
                          pc.get('folder_count'), pc.get('registration_count'), pc.get('journalpost_count'),
                          pc.get('document_description_count'), pc.get('document_object_count')))
        scopes = (job['professional'] or {}).get('scopes') or []
        if not scopes:
            professional.append((job['job_id'], job['name'], 'Hele uttrekket', None, 'Ikke tilgjengelig',
                                 *([None] * 13)))
        for scope in scopes:
            severity = scope.get('severity_counts') or {}
            total = scope.get('finding_count')
            direct, checklist_total = scope.get('checklist_direct_control_count'), scope.get('checklist_total')
            checklist = f'{direct}/{checklist_total}' if direct is not None and checklist_total is not None else None
            professional.append((job['job_id'], job['name'], scope['title'], scope.get('native_id') or None,
                                 scope.get('review_state'), total,
                                 severity.get('ERROR', 0) if total is not None else None,
                                 severity.get('WARNING', 0) if total is not None else None,
                                 scope.get('direct_reviewed_count'), scope.get('collection_linked_count'),
                                 scope.get('direct_and_collection_count'), scope.get('without_known_link_count'),
                                 scope.get('clarification_count'), scope.get('professional_record_count'),
                                 scope.get('blocked_record_count'), checklist,
                                 _assessment(scope.get('period_assessment'), available=scope.get('identity_verified', False)),
                                 _assessment(scope.get('depot_assessment'), available=scope.get('identity_verified', False))))
        period = report.get('periods') or {}
        year_choices = (job['professional'] or {}).get('period_years') or {}
        series = period.get('source_years') or {}
        periods.append((job['job_id'], job['name'], _years(period.get('declared_years')),
                        _years(period.get('observed_years')), *(_years(series.get(k)) for k in SERIES_LABELS),
                        _years(year_choices.get('extract')),
                        _assessment(prof.get('period_assessment'), available=bool(prof))))
        for mid, rule in sorted(report.get('metadata', {}).items()):
            rules.append((job['job_id'], job['name'], report.get('noark_version'), mid,
                          rule['observed'], rule['deviations'], rule['status']))
        for key, issue in job['issues'].items():
            sources.append((job['job_id'], job['name'], key, 'Ikke tilgjengelig / ikke valgt', None, None, issue))
        if report:
            sources.append((job['job_id'], job['name'], 'Depotrapport', 'Lagret original', report.get('relative'),
                            report.get('sha256'), 'Run-ID: ' + str(report.get('report_run_id') or 'Ikke dokumentert')))
        if job['professional'] is not None:
            status = job['professional']
            sources.append((job['job_id'], job['name'], 'KS-indeks', 'Kildeverifisert A33',
                            status.get('depot_report_relative'), status.get('index_sha256'),
                            'Faglig revisjon: ' + str(status.get('catalog_revision') or '') +
                            ' · KS-revisjon: ' + str(status.get('qa_revision') or '') +
                            ' · Lest: ' + str(status.get('created_utc') or '')))
        if formats:
            sources.append((job['job_id'], job['name'], 'Siegfried', 'Lagret dokumentinventar: ' + formats['scope'],
                            formats['manifest_relative'], formats['raw_sha256'],
                            'Run-ID: ' + formats['run_id'] + ' · ' + formats['created_at'] +
                            ' · Versjon: ' + (formats['program_version'] or 'Ukjent') +
                            ' · Signatur: ' + (formats['signature'] or 'Ukjent') +
                            ' · Inventar-SHA: ' + formats['inventory_sha256']))
    tables['summary'] = (('Jobb', 'Uttrekk', 'Grunnlag', 'Noark (avlevering)', 'Teknisk status',
                    'Arkiver', 'Arkivdeler', 'Mapper', 'Registreringer', 'Journalposter', 'Dok.beskrivelser',
                    'Dok.objekter', 'Dok.filer', 'Filer − objekter', 'PUID/statusgrupper', 'Identifisert',
                    'Uidentifisert', 'Flertydig', 'Ident.feil', 'KS-funn', 'Depotvurdering'), summary)
    tables['parts'] = (('Jobb', 'Uttrekk', 'Nr. i rapport', 'Arkivdel', 'System-ID', 'Lagret status',
                       'Identitet', 'Mapper', 'Registreringer', 'Journalposter', 'Dok.beskrivelser', 'Dok.objekter'), parts)
    tables['professional'] = (('Jobb', 'Uttrekk', 'Omfang', 'System-ID', 'Behandling', 'KS-funn', 'FEIL',
                    'WARNING', 'Direkte KS', 'Samlingskoblet', 'Begge', 'Uten påvist kobling', 'Til avklaring (KS)',
                    'Faglige poster', 'Sperret', 'Sjekkliste (direkte)', 'Periodevurdering', 'Depotvurdering'), professional)
    tables['periods'] = (('Jobb', 'Uttrekk', 'Oppgitt', 'Observert', *SERIES_LABELS.values(),
                                   'Valgte ytterår', 'Periodevurdering'), periods)
    tables['metadata'] = (('Noark-versjon', 'Metadata-ID', *headers), tuple(metadata_matrix(model)))
    tables['rules'] = (('Jobb', 'Uttrekk', 'Noark-versjon', 'Metadata-ID', 'Observerte', 'Avvik', 'Kildestatus'), rules)
    tables['formats'] = (('PUID / status', 'Rapportert formatnavn', *headers), tuple(puid_matrix(model)))
    tables['sources'] = (('Jobb', 'Uttrekk', 'Kilde', 'Status', 'Work-relativ kilde', 'SHA-256', 'Detaljer'), sources)
    return tables
