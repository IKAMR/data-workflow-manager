"""A36: durable A250 -> A260 binding for ordinary selective aftercare.

Never select a report by folder mtime or a filename sort. On migration of an
A35 interrupted chain, require a unique successful A250 following the exact
source execution and its verified A240 presentation. All paths opened are
Work-relative; no Source reads or writes.
"""
from __future__ import annotations

from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

A240 = 'compose_noark5_views'
A250 = 'build_noark5_depot_report'
A260 = 'build_noark5_qa_draft'
STATE = 'dwm_a15_aftercare'
PIN = 'a36_depot'
RAW = 'wf/results/raw-results.jsonl'
RUN = re.compile(r'\d{8}T\d{6}Z-[0-9a-f]{8}\Z')


class DepotBindingError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise DepotBindingError(message)


def member(work, relative):
    root = Path(work).resolve(strict=True)
    require(isinstance(relative, str) and relative and '\\' not in relative
            and ':' not in relative and not PurePosixPath(relative).is_absolute()
            and all(p not in ('', '.', '..') for p in relative.split('/')),
            'Utrygg Work-referanse')
    path = root
    for part in relative.split('/'):
        path = path / part
        require(not path.is_symlink() and not getattr(path, 'is_junction', lambda: False)(),
                'Lenke i Work-referanse: ' + relative)
    require(path.is_file() and path.resolve(strict=True).is_relative_to(root),
            'Mangler Work-fil: ' + relative)
    return path


def read(path, limit=24 * 1024 * 1024):
    require(path.stat().st_size <= limit, 'Kontrollfil er for stor: ' + path.name)
    doc = json.loads(path.read_text(encoding='utf-8-sig'))
    require(isinstance(doc, dict), 'Ugyldig kontrollfil: ' + path.name)
    return doc


def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def token(value):
    return str(value or '').replace('\\', '/').rstrip('/').casefold()


def suffix(value, relative):
    value = token(value)
    relative = token(relative)
    return bool(relative and (value == relative or value.endswith('/' + relative)))


def identity(work):
    doc = read(member(work, 'job.json'), 2_000_000)
    job = doc.get('job') or {}
    uid, jid = doc.get('job_uid'), job.get('job_id')
    source = job.get('source_extraction') or job.get('source_root')
    require(doc.get('file_type') == 'dwm-work-job' and isinstance(uid, str) and uid
            and job.get('job_uid') == uid and isinstance(jid, str)
            and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', jid) and source,
            'Ugyldig varig Work-jobbidentitet')
    return uid, jid, source, job


def _time(value):
    t = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    require(t.tzinfo is not None, 'Kjoretid uten tidssone')
    return t


def _rows(work, operations):
    uid, jid, source, _ = identity(work)
    with member(work, RAW).open(encoding='utf-8-sig') as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get('operation_id') not in operations:
                continue
            require(row.get('schema_version') == 2 and row.get('job_id') == jid
                    and row.get('job_uid') == uid and token(row.get('source_root')) == token(source),
                    'Raaresultat gjelder annen jobb eller Source')
            yield i, row


def _successful(work, operation, run_id, rows):
    uid, jid, _, _ = identity(work)
    require(isinstance(run_id, str) and RUN.fullmatch(run_id), 'Ugyldig DWM-kjorings-ID')
    rel = f'run_logs/{jid}/{run_id}'
    meta = read(member(work, rel + '.json'), 2_000_000)
    member(work, rel + '.log')
    require(meta.get('job_uid') == uid and meta.get('job_id') == jid
            and meta.get('run_id') == run_id and meta.get('operation_id') == operation
            and meta.get('run_kind') == 'subjob' and meta.get('status') == 'finished'
            and _time(meta['completed_at']) >= _time(meta['started_at']),
            'Mangler fullfort separat kjorelogg: ' + operation)
    matches = [(i, r) for i, r in rows if r.get('operation_id') == operation and r.get('run_id') == run_id]
    require(len(matches) == 1 and matches[0][1].get('ok') is True
            and matches[0][1].get('result_id'), 'Mangler entydig vellykket raaresultat: ' + operation)
    return matches[0]


def _artifact(work, folder, oid, rid):
    uid, jid, source, _ = identity(work)
    manifest = member(work, folder + '/artifact_manifest.json')
    data = read(manifest, 2_000_000)
    require(data.get('schema_version') == 2 and data.get('job_uid') == uid
            and data.get('job_id') == jid and data.get('run_id') == rid
            and data.get('operation_id') == oid and token(data.get('source_extraction')) == token(source),
            'Rapportmanifest har feil jobb, Source eller kjoring')
    return manifest


def _report_fields(path):
    if path.stat().st_size <= 24 * 1024 * 1024:
        doc = read(path)
        return doc.get('report_type'), (doc.get('evidence') or {}).get('source_presentation_file')
    # Do not expand the large report into a Python object only to read two keys.
    try:
        import ijson
    except ImportError as exc:
        raise DepotBindingError('Stort rapportgrunnlag krever ijson for trygg streaming.') from exc
    with path.open('rb') as f:
        kind = next(ijson.items(f, 'report_type'), None)
    with path.open('rb') as f:
        presentation = next(ijson.items(f, 'evidence.source_presentation_file'), None)
    return kind, presentation


def make_binding(work, record, *, run_id=None):
    """Resolve the actual A250; migration is allowed only for an exact chain."""
    uid, jid, _, _ = identity(work)
    source_op, source_id = record.get('source_operation'), record.get('source_run_id')
    require(isinstance(source_op, str) and record.get('source_completed') is True,
            'Etterkontrollen mangler fullfort kildeoperasjon')
    rows = list(_rows(work, {source_op, A240, A250}))
    start, _ = _successful(work, source_op, source_id, rows)
    if source_op == A250:
        require(run_id in (None, source_id), 'A250-kilde samsvarer ikke med etterkontrollen')
        chosen = source_id
    else:
        candidates = [(i, r) for i, r in rows if i > start and r.get('operation_id') == A250 and r.get('ok') is True]
        if run_id is None:
            # A35 migration: never guess between two successful candidates.
            require(len(candidates) == 1, 'A250 kan ikke gjenfinnes entydig i lagret etterkontroll')
            chosen = candidates[0][1].get('run_id')
        else:
            chosen = run_id
    pos, raw = _successful(work, A250, chosen, rows)
    require(pos >= start and not any(i > pos and r.get('operation_id') == A250 and r.get('ok') is True for i, r in rows),
            'Nyere A250 finnes; avklar rapportvalg')
    folder = f'noark5_reports/depot_validation/{jid}__{chosen}'
    relative = folder + '/depot_validation_report.json'
    report = member(work, relative)
    manifest = _artifact(work, folder, A250, chosen)
    data = raw.get('data') or {}
    require(suffix(data.get('report_model'), relative)
            and suffix(data.get('artifact_manifest'), folder + '/artifact_manifest.json'),
            'A250-raaresultat peker ikke til rapporten')
    kind, presentation = _report_fields(report)
    require(kind == 'noark5_depot_validation' and token(presentation)
            and token(presentation) == token(data.get('source_presentation')),
            'A250-rapport har motstridende presentasjonsgrunnlag')
    view_run = ''
    view_hash = ''
    # When the chain contains A240, bind exactly the preceding verified view.
    # Direct A250-only regeneration can legitimately reuse a main-run view.
    if source_op == A240 or A240 in record.get('done', ()):
        if source_op == A240:
            view_run = source_id
        elif record.get('a36_view_run_id'):
            view_run = record['a36_view_run_id']
        else:
            candidates = [r for i, r in rows if start < i < pos and r.get('operation_id') == A240 and r.get('ok') is True]
            require(len(candidates) == 1, 'A240 kan ikke gjenfinnes entydig i lagret etterkontroll')
            view_run = candidates[0].get('run_id')
        view_pos, view = _successful(work, A240, view_run, rows)
        view_folder = f'noark5_views/{jid}__{view_run}'
        view_rel = view_folder + '/presentations/depot.json'
        view_manifest = _artifact(work, view_folder, A240, view_run)
        require(start <= view_pos < pos and suffix(presentation, view_rel)
                and suffix((view.get('data') or {}).get('artifact_manifest'), view_folder + '/artifact_manifest.json'),
                'A250 bruker ikke A240 fra denne etterkontrollen')
        view_hash = digest(member(work, view_rel))
        view_manifest_hash = digest(view_manifest)
    else:
        view_manifest_hash = ''
    return {'relative': relative, 'sha256': digest(report), 'manifest_sha256': digest(manifest),
            'run_id': chosen, 'raw_result_id': raw['result_id'], 'job_uid': uid,
            'source_operation': source_op, 'source_run_id': source_id,
            'view_run_id': view_run, 'view_sha256': view_hash, 'view_manifest_sha256': view_manifest_hash}


def ensure_binding(work, record):
    pin = record.get(PIN)
    if pin is not None:
        require(isinstance(pin, dict), 'Ugyldig lagret A250-referanse')
        fresh = make_binding(work, record, run_id=pin.get('run_id'))
        require(fresh == pin, 'Lagret A250-rapport eller kilde er endret')
        return pin
    require(record.get('source_operation') == A250 or A250 in record.get('done', ()),
            'A250 er ikke fullfort i denne etterkontrollen')
    return make_binding(work, record)


def selected_depot(work, state):
    """Read the persisted, verified pin. Explicit report choices are separate."""
    require(isinstance(state, dict) and isinstance(state.get(PIN), dict)
            and A250 not in state.get('pending', ())
            and (A250 in state.get('done', ()) or state.get('source_operation') == A250),
            'Ugyldig eller utdatert A250-binding')
    return ensure_binding(work, state)['relative']


def verify_draft(work, pin):
    uid, _, _, _ = identity(work)
    draft_path = member(work, 'noark5_evidence/qa-basis-draft.json')
    draft = read(draft_path)
    audit_sha = digest(member(work, 'noark5_evidence/evidence-audit.json'))
    require(draft.get('job_uid') == uid and draft.get('status') == 'UTKAST'
            and draft.get('automatic_approval') is False and draft.get('depot_approval') is None
            and draft.get('depot_report_source') == pin['relative']
            and draft.get('evidence_audit_sha256') == audit_sha,
            'A260 er ikke bundet til valgt A250 og aktuell A230')
    manifest_path = member(work, draft.get('export_manifest'))
    manifest = read(manifest_path)
    require(manifest.get('job_uid') == uid and manifest.get('automatic_approval') is False
            and manifest.get('depot_report') == pin['relative']
            and manifest.get('depot_report_sha256') == pin['sha256']
            and manifest.get('evidence_audit_sha256') == audit_sha,
            'A260-eksportmanifest har feil rapportgrunnlag')
    root = Path(work).resolve(strict=True)
    rel = manifest_path.parent.relative_to(root).as_posix()
    for name in ('funn.jsonl', 'funn.csv'):
        path = member(work, rel + '/' + name)
        entry = manifest['files'][name]
        require(path.stat().st_size == entry['bytes'] and digest(path) == entry['sha256'],
                'A260-eksport er endret: ' + name)
    member(work, 'noark5_evidence/qa-basis-draft.html')
    return {'draft_sha256': digest(draft_path), 'export_manifest': draft['export_manifest'],
            'export_manifest_sha256': digest(manifest_path)}
