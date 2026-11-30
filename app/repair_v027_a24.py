"""A24: repair A22's deferred A150 without rewriting old runs or Source.

An operator explicitly selects a new technical run, a saved a23 aftercare
run, or a manually completed external report. The A22 failure stays active
until A200--A260 have been re-run and their exact source bindings verified.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

from app import validator_failure_v027_a22 as a22

A150 = a22.A150
A200, A210, A220, A230, A240, A250, A260 = a22.PIPELINE[1:]
CHAIN = (A200, A210, A220, A230, A240, A250, A260)
STATE = 'dwm_a15_aftercare'
ROOT = 'noark5_evidence/'
MANUAL = 'a24_manual_noark_report'
RUN_RE = re.compile(r'^\d{8}T\d{6}Z-[0-9a-f]{8}$')
MAX_JSON = 512 * 1024 * 1024


class RepairError(ValueError):
    pass


def require(condition, text):
    if not condition:
        raise RepairError(text)


def token(value):
    return str(value or '').replace('\\', '/').rstrip('/').casefold()


def member(root, relative, *, exists=True):
    root = Path(root).resolve(strict=True)
    value = str(relative or '').replace('\\', '/')
    p = PurePosixPath(value)
    require(bool(value) and not p.is_absolute() and ':' not in value
            and all(x not in ('', '.', '..') for x in value.split('/')),
            'Utrygg Work-referanse: ' + value)
    result = root
    for component in p.parts:
        result = result / component
        require(not result.is_symlink(), 'Lenke i Work-referanse: ' + value)
    require(result.resolve(strict=False).is_relative_to(root), 'Evidens utenfor Work')
    if exists:
        require(result.is_file(), 'Mangler Work-fil: ' + value)
    return result


def digest(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path, limit=MAX_JSON):
    require(Path(path).stat().st_size <= limit, 'For stor JSON-fil: ' + str(path))
    doc = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    require(isinstance(doc, dict), 'JSON-objekt forventet: ' + str(path))
    return doc


def identity(work, job=None):
    root = Path(work).resolve(strict=True)
    doc = read(member(root, 'job.json'), 2_000_000)
    props = doc.get('job') or {}
    uid, jid = doc.get('job_uid'), props.get('job_id')
    source = props.get('source_extraction') or props.get('source_root')
    require(doc.get('file_type') == 'dwm-work-job' and uid and jid and source
            and props.get('job_uid') == uid and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', jid),
            'Ugyldig autoritativ Work-identitet')
    if job is not None:
        require(uid == str(job.job_uid) and jid == job.job_id
                and token(source) == token(job.active_extraction_root),
                'Work, jobb og Source stemmer ikke')
    return root, uid, jid, source, props


def saved_repair(work):
    _, _, _, _, props = identity(work)
    return (props.get('operation_params') or {}).get(STATE) or {}


def raw_rows(work, oid, *, run_id=None):
    root, uid, jid, source, _ = identity(work)
    path = member(root, 'wf/results/raw-results.jsonl')
    rows = []
    with path.open(encoding='utf-8-sig') as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get('operation_id') != oid or (run_id and row.get('run_id') != run_id):
                continue
            require(row.get('schema_version') == 2 and row.get('job_id') == jid
                    and row.get('job_uid') == uid and token(row.get('source_root')) == token(source),
                    'Råresultat har en annen jobb eller Source: ' + oid)
            rows.append(row)
    return rows


def time_of(value):
    dt = datetime.fromisoformat(str(value))
    require(dt.tzinfo is not None, 'Kjøretid uten tidssone')
    return dt


def run_record(work, oid, run_id, *, raw=True):
    root, uid, jid, _, _ = identity(work)
    require(isinstance(run_id, str) and RUN_RE.fullmatch(run_id), 'Ugyldig DWM-kjørings-ID')
    stem = f'run_logs/{jid}/{run_id}'
    meta = read(member(root, stem + '.json'), 2_000_000)
    member(root, stem + '.log')
    require(meta.get('run_id') == run_id and meta.get('job_id') == jid
            and meta.get('job_uid') == uid and meta.get('operation_id') == oid
            and meta.get('run_kind') == 'subjob' and meta.get('status') == 'finished',
            'Ingen fullført separat kjøring for denne jobben: ' + oid)
    require(time_of(meta['completed_at']) >= time_of(meta['started_at']), 'Ugyldig kjøretid')
    if not raw:
        return meta, None
    rows = raw_rows(root, oid, run_id=run_id)
    require(len(rows) == 1 and rows[0].get('ok') is True and rows[0].get('result_id'),
            'Mangler entydig vellykket råresultat: ' + oid)
    return meta, rows[0]


def import_paths(root):
    base = member(root, 'external_evidence/arkade5', exists=False)
    return sorted(base.glob('*/manifest.json')) if base.is_dir() else []


def _test_ids(path, prefix, key):
    # Large reports are streamed; never silently skip a report's tests.
    if path.stat().st_size <= 48 * 1024 * 1024:
        doc = read(path)
        rows = doc.get(prefix)
        require(isinstance(rows, list), 'Rapporten mangler testliste')
        return [r.get(key) if isinstance(r, dict) else None for r in rows]
    import ijson
    with path.open('rb') as f:
        return list(ijson.items(f, prefix + '.item.' + key))


def _normalized_source(path):
    if path.stat().st_size <= 48 * 1024 * 1024:
        doc = read(path)
        return doc.get('format_version'), doc.get('source_system'), (doc.get('source') or {}).get('sha256')
    import ijson
    def one(key):
        with path.open('rb') as f:
            return next(ijson.items(f, key), None)
    return one('format_version'), one('source_system'), one('source.sha256')


def noark_import(work):
    """Require one same-job import, never select a report by name/date alone."""
    root, uid, jid, source, _ = identity(work)
    paths = import_paths(root)
    require(len(paths) == 1, 'Reparasjon krever nøyaktig én Arkade Noark-import i valgt Work; avklar kildevalg')
    relative = paths[0].relative_to(root).as_posix()
    path = member(root, relative)
    m = read(path)
    by = m.get('imported_by') or {}
    require(m.get('format_version') == 2 and m.get('import_id') == path.parent.name
            and by.get('job_id') == jid and by.get('job_uid', uid) == uid,
            'Arkade-importens jobbidentitet stemmer ikke')
    rel = str(m.get('normalized_file') or '').replace('\\', '/')
    require(rel == relative.rsplit('/', 1)[0] + '/normalized/arkade5_results.json',
            'Uventet normalisert Arkade-rapportsti')
    normalized = member(root, rel)
    orig = m.get('source') or {}
    preserved = member(root, orig.get('preserved_file'))
    require(preserved.parent == path.parent / 'source' and digest(preserved) == orig.get('sha256'),
            'Bevart Arkade-original har feil SHA-256')
    version, system, h = _normalized_source(normalized)
    require(version == 2 and system == 'Arkade 5' and h == orig.get('sha256'),
            'Normalisert Arkade-kilde samsvarer ikke med original')
    tests = _test_ids(preserved, 'TestsResults', 'TestId')
    require(tests and all(isinstance(x, str) and x.startswith('N5.') for x in tests)
            and tests == _test_ids(normalized, 'tests', 'test_id'),
            'Noark-testlisten er tom eller samsvarer ikke med originalen')
    ref = {'file': rel, 'sha256': digest(normalized), 'manifest': relative,
           'manifest_sha256': digest(path), 'original_sha256': orig['sha256'],
           'import_id': m['import_id'], 'test_count': len(tests)}
    return ref, m


def _cli_source(work, manifest, run_id):
    root, uid, jid, source, props = identity(work)
    meta, row = run_record(root, A150, run_id)
    data = row.get('data') or {}
    require(data.get('cli_succeeded') is True and data.get('noark_report_missing') is False
            and data.get('import_failed') == 0
            and int(data.get('imported') or 0) + int(data.get('already_imported') or 0) == 1,
            'A150 har ikke dokumentert vellykket rapportimport')
    by = manifest.get('imported_by') or {}
    cli_id = str(by.get('run_id') or '')
    require(by.get('mode') == 'arkade5_cli_auto_import' and re.fullmatch(r'[A-Za-z0-9_-]+', cli_id),
            'Arkade-importen er ikke bundet til en CLI-kjøring')
    if data.get('cli_run_id'):
        require(data['cli_run_id'] == cli_id and manifest['import_id'] in data.get('noark_import_ids', []),
                'A150-råresultat og Arkade-import gjelder ulike kjøringer')
    stem = f'external_runs/arkade5/{jid}/noark5_test/{cli_id}/'
    cli_path = member(root, stem + 'manifest.json')
    cli = read(cli_path, 2_000_000)
    details = cli.get('metadata') or {}
    require(cli.get('tool_id') == 'arkade5' and cli.get('operation_id') == 'noark5_test'
            and cli.get('job_id') == jid and cli.get('run_id') == cli_id
            and cli.get('ok') is True and cli.get('exit_code') == 0
            and not any(cli.get(x) for x in ('cancelled', 'timed_out', 'launch_error'))
            and token(details.get('source_extraction')) == token(source)
            and token(details.get('work_operations')) == token(props.get('work_operations')),
            'Arkade CLI-manifest gjelder ikke vellykket kjøring for valgt Source')
    # A23 did not store the CLI ID in its raw envelope. Bind its imported CLI
    # run by the exact Work manifest, output and the enclosing DWM time window.
    slack = timedelta(seconds=1)
    start, end = time_of(cli['started_at']), time_of(cli['finished_at'])
    require(time_of(meta['started_at']) - slack <= start <= end <= time_of(meta['completed_at']) + slack
            and end <= time_of(row['recorded_at']) + slack,
            'Arkade CLI-kjøringen tilhører ikke valgt separat A150-kjøring')
    require(token(details.get('arkade_output_dir')) in {token(x) for x in row.get('outputs', [])},
            'A150-råresultat og CLI-output stemmer ikke')
    for name in ('stdout', 'stderr'):
        log = member(root, stem + name + '.txt').read_bytes()
        require((cli.get(name) or {}).get('sha256_utf8') in {
            sha256(log).hexdigest(), sha256(log.replace(b'\r\n', b'\n')).hexdigest()},
                'Arkade CLI-loggens SHA-256 stemmer ikke')
        require(not re.search(rb'^\s*\[Error\]|finished with errors', log, re.I | re.M),
                'Arkade rapporterte teknisk feil i loggen')
    return {'mode': 'cli', 'run_id': run_id, 'raw_result_id': row['result_id'],
            'cli_manifest': stem + 'manifest.json', 'cli_manifest_sha256': digest(cli_path)}


def verify_source(work, record):
    root, uid, jid, source, _ = identity(work)
    ref, manifest = noark_import(root)
    expected = record.get('a24_source') or {}
    require(ref == expected.get('reference'), 'Valgt Arkade-evidens er endret siden reparasjonen ble planlagt')
    if expected.get('mode') == 'cli':
        actual = _cli_source(root, manifest, record.get('source_run_id'))
        require(all(actual[k] == expected.get(k) for k in actual), 'A150-kjøringsbinding er endret')
    elif expected.get('mode') == 'manual':
        by = manifest.get('imported_by') or {}
        require(by.get('mode') == MANUAL and by.get('job_uid') == uid
                and by.get('job_id') == jid and token(by.get('source_extraction')) == token(source)
                and by.get('operator_attested') == 'true'
                and expected.get('run_id') == record.get('source_run_id')
                and expected.get('run_id') == 'manual-' + ref['original_sha256'][:24],
                'Manuell Noark-kilde mangler eksplisitt operatørbekreftelse')
    else:
        raise RepairError('Ukjent A150-reparasjonskilde')
    return ref


def _check_ref(root, ref):
    require(isinstance(ref, dict), 'Mangler bevart evidensreferanse')
    for file, sha in (('file', 'sha256'), ('manifest', 'manifest_sha256')):
        require(digest(member(root, ref[file])) == ref[sha], 'Bevart evidens har feil SHA-256')


def baseline(work):
    root, uid, jid, _, _ = identity(work)
    doc = read(member(root, ROOT + 'canonical-results.json'))
    require((doc.get('extraction') or {}).get('stable_id') == uid, 'Kanonisk jobbidentitet stemmer ikke')
    ext = doc.get('a7_evidence_sources') or {}
    require(not ext.get('arkade_noark'), 'Tidligere Noark-evidens må avklares før A150-reparasjon')
    pronom, sf = ext.get('arkade_pronom'), ext.get('siegfried_pronom')
    _check_ref(root, pronom)
    _check_ref(root, sf)
    from noark5_workflow.external_evidence.arkade5_pronom_standalone_v027_a20 import verify_standalone_reference
    require(verify_standalone_reference(root, pronom, job_id=jid, job_uid=uid),
            'Mangler verifisert selvstendig Arkade PRONOM')
    sources = doc.get('sources') or []
    masters = [r['reference'] for r in sources if r.get('source_kind') == 'dwm_master']
    require(len(masters) == 1 and digest(member(root, masters[0]['work_relative_path'])) == masters[0]['sha256'],
            'Mangler entydig verifisert DWM XPath-master')
    return {'master': masters[0], 'siegfried': sf, 'pronom': pronom}


def attach_pronom(work, base, source):
    """Attach the already verified standalone A160 CSV, never execute A160."""
    root, uid, jid, _, _ = identity(work)
    from noark5_workflow.external_evidence.arkade5_pronom_standalone_v027_a20 import verify_standalone_reference
    ref = base['pronom']
    require(verify_standalone_reference(root, ref, job_id=jid, job_uid=uid), 'Tidligere PRONOM kan ikke verifiseres')
    original = read(member(root, ref['manifest']))['source']
    csv_path = member(root, original['preserved_file'])
    require(digest(csv_path) == original['sha256'], 'Bevart A160 CSV er endret')
    selected, manifest = noark_import(root)
    existing = (manifest.get('pronom_evidence') or {}).get('statistics') or {}
    if existing.get('imported'):
        require(existing.get('sha256') == original['sha256'], 'Ny Noark-import har annen PRONOM-statistikk')
    else:
        from noark5_workflow.external_evidence.arkade5_pronom import attach_arkade5_pronom_evidence
        result = attach_arkade5_pronom_evidence(csv_path, work_operations=root, import_id=selected['import_id'])
        require(result.get('statistics_imported') is True, 'Kunne ikke koble bevart A160-statistikk')
    selected, manifest = noark_import(root)
    stats = (manifest.get('pronom_evidence') or {}).get('statistics') or {}
    require(stats.get('sha256') == original['sha256'] and stats.get('imported') is True
            and digest(member(root, stats['preserved_file'])) == original['sha256'],
            'Koblet A160-statistikk har feil SHA-256')
    return {**source, 'reference': selected, 'pronom_csv_sha256': original['sha256']}


def _canonical(work, record):
    root, uid, _, _, _ = identity(work)
    selected = verify_source(root, record)
    doc = read(member(root, ROOT + 'canonical-results.json'))
    require((doc.get('extraction') or {}).get('stable_id') == uid, 'A210 tilhører feil jobb')
    base = record['a24_baseline']
    masters = [r['reference'] for r in doc.get('sources', []) if r.get('source_kind') == 'dwm_master']
    require(masters == [base['master']] and digest(member(root, masters[0]['work_relative_path'])) == masters[0]['sha256'],
            'A210 har byttet DWM XPath-kilde')
    ext = doc.get('a7_evidence_sources') or {}
    require(set(ext) == {'arkade_noark', 'arkade_pronom', 'siegfried_pronom'}, 'A210 mangler forventet evidens')
    for ref in ext.values():
        _check_ref(root, ref)
    require(all(ext['arkade_noark'].get(k) == selected[k] for k in ('file', 'sha256', 'manifest', 'manifest_sha256'))
            and ext['siegfried_pronom'] == base['siegfried'], 'A210 har valgt feil Arkade- eller Siegfried-kilde')
    pronom = ext['arkade_pronom']
    stats = read(member(root, pronom['file']))
    require(pronom['manifest'] == selected['manifest'] and (stats.get('source') or {}).get('sha256') == record['a24_source']['pronom_csv_sha256'],
            'A210 har byttet Arkade PRONOM-kilde')
    return ext


def _analysis(work, record):
    root, uid, _, _, _ = identity(work)
    ext = _canonical(root, record)
    data = read(member(root, ROOT + 'canonical-external-analysis.json'))
    require(data.get('extraction_stable_id') == uid and (data.get('canonical_reference') or {}).get('sha256') == digest(member(root, ROOT + 'canonical-results.json')),
            'A220 er ikke bundet til ny A210')
    found = {(r.get('evidence') or {}).get('work_relative_path'): (r.get('evidence') or {}).get('sha256') for r in data.get('sources', [])}
    require(found == {r['file']: r['sha256'] for r in ext.values()}, 'A220 mangler eller blander kildegrunnlag')
    return ext


def _audit(work, record):
    root, uid, jid, _, _ = identity(work)
    ext = _analysis(root, record)
    audit = read(member(root, ROOT + 'evidence-audit.json'))
    require(audit.get('job_uid') == uid and audit.get('job_id') == jid
            and audit.get('canonical_sha256') == digest(member(root, ROOT + 'canonical-results.json'))
            and audit.get('status') == 'sources_linked_needs_review'
            and audit.get('external_analysis_status') == 'analyzed'
            and audit.get('missing_source_families') == [] and audit.get('not_configured_source_families') == []
            and audit.get('depot_approval') is None and audit.get('technical_approval') is None,
            'A230 bekrefter ikke fullstendig evidensdekning')
    require({r['kind']: (r['path'], r['sha256']) for r in audit['verified_references']} ==
            {k: (v['file'], v['sha256']) for k, v in ext.items()}, 'A230 refererer feil kilder')
    return audit


def _artifact(work, oid, run_id, relative):
    root, uid, jid, source, _ = identity(work)
    path = member(root, relative)
    manifest = member(root, path.parent.relative_to(root).as_posix() + '/artifact_manifest.json')
    data = read(manifest, 2_000_000)
    require(data.get('schema_version') == 2 and data.get('job_id') == jid and data.get('job_uid') == uid
            and data.get('run_id') == run_id and data.get('operation_id') == oid
            and token(data.get('source_extraction')) == token(source), 'Rapportmanifest gjelder feil jobb/kjøring')
    return path, manifest


def verify_views(work, run_id, record):
    root, _, jid, _, _ = identity(work)
    _, row = run_record(root, A240, run_id)
    relative = f'noark5_views/{jid}__{run_id}'
    manifest = read(member(root, relative + '/artifact_manifest.json'), 2_000_000)
    _, uid, _, source, _ = identity(root)
    require(manifest.get('schema_version') == 2 and manifest.get('job_id') == jid
            and manifest.get('job_uid') == uid and manifest.get('run_id') == run_id
            and manifest.get('operation_id') == A240 and token(manifest.get('source_extraction')) == token(source),
            'A240-manifest har feil jobb/kjøring')
    require(token((row.get('data') or {}).get('source_result_set')).endswith('/' + token(record['a24_baseline']['master']['work_relative_path'].rsplit('/', 1)[0])),
            'A240 har byttet XPath-kilde')
    path = member(root, relative + '/presentations/depot.json')
    return {'relative': relative + '/presentations/depot.json', 'sha256': digest(path)}


def depot_reference(work, run_id, *, repair=None):
    root, _, jid, _, _ = identity(work)
    _, row = run_record(root, A250, run_id)
    relative = f'noark5_reports/depot_validation/{jid}__{run_id}/depot_validation_report.json'
    path, manifest = _artifact(root, A250, run_id, relative)
    data = row.get('data') or {}
    require(token(data.get('report_model')).endswith('/' + token(relative)), 'A250-råresultat peker ikke til rapporten')
    doc = read(path)
    require(doc.get('report_type') == 'noark5_depot_validation', 'Ukjent depotrapporttype')
    if repair is not None:
        selected = verify_source(root, repair)
        imports = ((doc.get('external_validation') or {}).get('arkade5') or {}).get('imports') or []
        require(len(imports) == 1 and token(imports[0].get('normalized_file')) == token(selected['file'])
                and imports[0].get('source_sha256') == selected['original_sha256'], 'A250 har ikke valgt reparert Arkade-evidens')
        view = repair.get('a24_views') or {}
        require(token((doc.get('evidence') or {}).get('source_presentation_file')).endswith('/' + token(view.get('relative')))
                and digest(member(root, view.get('relative'))) == view.get('sha256'),
                'A250 har ikke valgt ny verifisert A240-presentasjon')
        xpath = (doc.get('evidence') or {}).get('source_xpath_run')
        require(token(xpath).endswith('/' + token(repair['a24_baseline']['master']['work_relative_path'].rsplit('/', 1)[0])),
                'A250 har ikke beholdt opprinnelig XPath-kjøring')
    return {'relative': relative, 'sha256': digest(path), 'manifest_sha256': digest(manifest),
            'run_id': run_id, 'raw_result_id': row['result_id']}


def selected_depot(work):
    """Explicit current report from persisted aftercare, not a newest-folder guess.

    With no a24 binding retain the older explicit-selection policy. Also support
    an explicitly completed A250-only regeneration with a15's stored run ID.
    """
    root, _, _, _, _ = identity(work)
    record = saved_repair(root)
    pinned = record.get('a24_depot')
    if pinned:
        fresh = depot_reference(root, pinned['run_id'], repair=record)
        require(fresh == pinned, 'Valgt A250-rapport er endret')
        # Refuse to hide a subsequent successful A250 behind an obsolete pin.
        successful = [r for r in raw_rows(root, A250) if r.get('ok') is True]
        require(successful and successful[-1]['result_id'] == pinned['raw_result_id'], 'Nyere A250 finnes; avklar rapportvalg')
        return pinned['relative']
    if record.get('source_operation') == A250 and record.get('source_completed') is True:
        fresh = depot_reference(root, record.get('source_run_id'))
        successful = [r for r in raw_rows(root, A250) if r.get('ok') is True]
        require(successful and successful[-1]['result_id'] == fresh['raw_result_id'], 'Nyere A250 finnes; avklar rapportvalg')
        return fresh['relative']
    return None


def _draft(work, record, run_id=None):
    root, uid, _, _, _ = identity(work)
    audit = _audit(root, record)
    pinned = record['a24_depot']
    require(depot_reference(root, pinned['run_id'], repair=record) == pinned, 'A250-rapport er endret')
    doc = read(member(root, ROOT + 'qa-basis-draft.json'))
    audit_sha = digest(member(root, ROOT + 'evidence-audit.json'))
    source_sha = record['a24_source']['reference']['sha256']
    require(doc.get('job_uid') == uid and doc.get('status') == 'UTKAST'
            and doc.get('automatic_approval') is False and doc.get('depot_approval') is None
            and doc.get('depot_report_source') == pinned['relative']
            and doc.get('evidence_audit_sha256') == audit_sha
            and doc.get('source_arkade_sha256') == source_sha, 'A260 peker ikke til nytt verifisert grunnlag')
    export_path = member(root, doc.get('export_manifest'))
    if run_id:
        _, raw = run_record(root, A260, run_id)
        result = raw.get('data') or {}
        exports = result.get('exports') or {}
        expected = export_path.parent.relative_to(root).as_posix()
        require(result.get('automatic_approval') is False
                and token(result.get('path')).endswith('/' + token(ROOT + 'qa-basis-draft.json'))
                and exports.get('jsonl') == expected + '/funn.jsonl'
                and exports.get('csv') == expected + '/funn.csv',
                'A260-råresultat peker ikke til publisert KS-utkast og eksport')
    manifest = read(export_path)
    require(manifest.get('job_uid') == uid and manifest.get('automatic_approval') is False
            and manifest.get('depot_report') == pinned['relative'] and manifest.get('depot_report_sha256') == pinned['sha256']
            and manifest.get('evidence_audit_sha256') == audit_sha and manifest.get('source_arkade_sha256') == source_sha,
            'A260-eksportmanifest samsvarer ikke med reparert evidens')
    for name in ('funn.jsonl', 'funn.csv'):
        entry = manifest['files'][name]
        path = member(root, export_path.parent.relative_to(root).as_posix() + '/' + name)
        require(path.stat().st_size == entry['bytes'] and digest(path) == entry['sha256'], 'A260-eksport er endret')
    member(root, ROOT + 'qa-basis-draft.html')
    return {'draft_sha256': digest(member(root, ROOT + 'qa-basis-draft.json')),
            'export_manifest': export_path.relative_to(root).as_posix(), 'export_manifest_sha256': digest(export_path)}


def preserve_draft(work):
    root = Path(work).resolve(strict=True)
    for filename in ('qa-basis-draft.json', 'qa-basis-draft.html'):
        path = member(root, ROOT + filename, exists=False)
        if not path.is_file():
            continue
        data = path.read_bytes()
        h = sha256(data).hexdigest()
        target = member(root, ROOT + 'history/a24/' + h + '/' + filename, exists=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open('xb') as f:
                f.write(data)
        except FileExistsError:
            require(digest(target) == h, 'Konflikt i bevart rapporthistorikk')


def _eligible(job, prior):
    from noark5_workflow.core.job import JobStatus
    require(job.status == JobStatus.PARTIAL and set(a22.failures(job)) == {A150}
            and job.next_operation_index == len(job.workflow_ids) and job.progress == 1.0,
            'A24 reparerer kun ferdigbehandlet jobb med dokumentert A150-avvik')
    plan = prior.aftercare_plan(job, A150)
    require(plan.downstream == CHAIN and not plan.deferred and not plan.not_configured,
            'Reparasjonen mangler nødvendige A200–A260-deljobber')
    return plan


def _initial(job, work, prior):
    _eligible(job, prior)
    return {'source_operation': A150, 'source_completed': False, 'source_run_id': '',
            'status': 'pending', 'pending': list(CHAIN), 'done': [], 'deferred': [],
            'not_configured': [], 'error': '', 'a24_baseline': baseline(work),
            'a24_original_failure': deepcopy(a22.failures(job)[A150]), 'a24_runs': {}}


def _manual_source(work, source_path, source_confirmed):
    root, uid, jid, source, _ = identity(work)
    require(source_confirmed is True, 'Operatøren må bekrefte fullført Noark-test på nøyaktig denne Source')
    report = Path(source_path).resolve(strict=True)
    require(report.is_file() and report.suffix.casefold() == '.json' and not Path(source_path).is_symlink(), 'Velg original Arkade JSON-rapport')
    doc = read(report)
    tests = doc.get('TestsResults')
    require(isinstance(doc.get('Summary'), dict) and isinstance(tests, list) and tests
            and all(isinstance(t, dict) and str(t.get('TestId') or '').startswith('N5.') for t in tests),
            'Ikke en fullstendig Arkade Noark 5 JSON-rapport')
    archive_type = str(doc['Summary'].get('ArchiveType') or '').replace(' ', '').casefold()
    require(not archive_type or archive_type in ('noark5', 'noark5archive'), 'Arkade-rapporten gjelder ikke Noark 5')
    h = digest(report)
    existing = import_paths(root)
    if existing:
        ref, manifest = noark_import(root)
        by = manifest.get('imported_by') or {}
        require(ref['original_sha256'] == h and by.get('mode') == MANUAL and by.get('job_uid') == uid,
                'Work har allerede en annen Arkade-import; ingen overskriving')
    else:
        from noark5_workflow.external_evidence.arkade5 import import_arkade5_report
        import_arkade5_report(report, work_operations=root, imported_by={
            'mode': MANUAL, 'job_id': jid, 'job_uid': uid, 'source_extraction': str(source),
            'operator_attested': 'true', 'original_report': str(report),
        })
    ref, _ = noark_import(root)
    require(ref['original_sha256'] == h, 'Manuell rapport ble endret under import')
    return {'mode': 'manual', 'run_id': 'manual-' + h[:24], 'reference': ref}


def _save_completion(api, job_id, record, work):
    from noark5_workflow.core.job import JobStatus
    from app import aftercare_v027_a15 as prior
    require(record['done'] == list(CHAIN) and not record['pending'], 'Etterbehandlingskjeden er ikke fullført')
    proof = _draft(work, record, record['a24_runs'][A260])
    with api._guard:
        api._assert_idle()
        job = api._require_job(job_id)
        _eligible(job, prior)
        require(a22.failures(job)[A150] == record['a24_original_failure'], 'Opprinnelig avvik er endret under reparasjon')
        old = deepcopy(job.operation_params), job.status, job.message, api._dirty
        current = {**record, 'status': 'current', 'a24_verified': proof, 'updated_at_utc': prior._utc()}
        job.set_operation_params(STATE, current)
        job.operation_params.pop(a22.STATE_KEY, None)
        job.status = JobStatus.OK
        kind = 'manuelt importert, operatørbekreftet Arkade-rapport' if record['a24_source']['mode'] == 'manual' else 'ny verifisert A150-kjøring'
        job.message = 'Workflow fullført; A150 gjenopprettet med ' + kind + '. KS er utkast, ikke godkjenning.'
        try:
            api._persist_work_event(job, 'aftercare.a24_repaired', job.message)
            api._dirty = True
        except Exception:
            job.operation_params, job.status, job.message, api._dirty = old
            raise
    # Work is authoritative. If the index write fails, do NOT revert a saved
    # repair or publish a contradictory blocked record.
    api.save_job_list()


def execute_aftercare(api, job_id, changed_id, *, update_dependents=True, resume=False,
                      approved_warnings=(), cancelled=None, progress=None,
                      manual_report=None, source_confirmed=False):
    """A15-compatible entry point; the special case is a completed A22 A150."""
    from app import aftercare_v027_a15 as prior
    job = api._require_job(job_id)
    if changed_id != A150 or not a22.failures(job):
        require(manual_report is None, 'Manuell reparasjon gjelder kun A150 med aktivt A22-avvik')
        if update_dependents and (changed_id == A250 or A260 in prior.aftercare_plan(job, changed_id).downstream):
            preserve_draft(prior._work(api, job_id))
        return prior.execute_aftercare(api, job_id, changed_id, update_dependents=update_dependents,
                resume=resume, approved_warnings=approved_warnings, cancelled=cancelled, progress=progress)
    _eligible(job, prior)
    work = prior._work(api, job_id)
    identity(work, job)
    approved = set(approved_warnings)
    old = prior.read_aftercare(job)
    record = None
    try:
        if cancelled and cancelled():
            raise RepairError('Reparasjon avbrutt før start')
        resumable = old.get('source_operation') == A150 and old.get('source_completed') is True
        if resumable and manual_report is None:
            require(resume, 'En vellykket A150 finnes allerede. Velg fortsett etterbehandling uten ny teknisk kjøring.')
            if old.get('a24_source'):
                record = deepcopy(old)
                require(record['pending'] == list(CHAIN[len(record['done']):]) and record['done'] == list(CHAIN[:len(record['done'])]), 'Ugyldig lagret reparasjonsrekkefølge')
                verify_source(work, record)
            else:
                # a23 saved a successful separate technical run with pending
                # aftercare. Do not re-run or trust success without evidence.
                record = _initial(job, work, prior)
                rid = old['source_run_id']
                _, manifest = noark_import(work)
                if str(rid).startswith('manual-'):
                    by = manifest.get('imported_by') or {}
                    require(by.get('mode') == MANUAL and by.get('operator_attested') == 'true', 'Mangler manuelt importgrunnlag')
                    src = {'mode': 'manual', 'run_id': rid}
                else:
                    src = _cli_source(work, manifest, rid)
                record.update(source_run_id=rid, source_completed=True)
                prior._store(api, job_id, record, message='Bevart A150-kilde; kobler PRONOM')
                record['a24_source'] = attach_pronom(work, record['a24_baseline'], src)
        else:
            require(not (resumable and manual_report is not None), 'En verifisert A150 finnes allerede; fortsett den lagrede etterbehandlingen')
            record = _initial(job, work, prior)
            if manual_report is not None:
                src = _manual_source(work, manual_report, source_confirmed)
            else:
                require(not import_paths(work), 'En Arkade-rapport finnes allerede. Velg verifisert import/fortsettelse fremfor ny A150.')
                prior._store(api, job_id, record, message='Planlagt separat A150-reparasjon')
                prior._preflight(api, job_id, A150, approved)
                before = prior._runs(work, job_id, A150)
                job._a24_repair_step = A150
                try:
                    ok = api.run_subjob(job_id, A150, allow_rerun=True, acknowledge_warnings=bool(approved))
                finally:
                    del job._a24_repair_step
                require(ok, 'A150 feilet fortsatt; tidligere status og rapporter beholdes')
                rid = _new_run(prior, work, job_id, A150, before)
                _, manifest = noark_import(work)
                src = _cli_source(work, manifest, rid)
            record.update(source_run_id=src['run_id'], source_completed=True)
            # Persist the successful source before attachment so a failure is
            # not confused with an unexecuted validator.
            prior._store(api, job_id, record, message='Bevart A150-kilde; kobler PRONOM')
            record['a24_source'] = attach_pronom(work, record['a24_baseline'], src)
        verify_source(work, record)
        preserve_draft(work)
        record.update(status='pending', error='')
        prior._store(api, job_id, record, message='A150-kilde verifisert; etterbehandling venter')
        if progress:
            progress(A150, True, 'Ny Noark-kilde verifisert; eksisterende A140/A160 beholdes')
        if not update_dependents:
            return True
        # Re-verify completed derived steps on resume instead of assuming that
        # the cursor alone is sufficient evidence.
        if A230 in record['done']:
            _audit(work, record)
        elif A220 in record['done']:
            _analysis(work, record)
        elif A210 in record['done']:
            _canonical(work, record)
        if A240 in record['done']:
            require(verify_views(work, record['a24_runs'][A240], record) == record.get('a24_views'), 'Tidligere reparert A240 er endret')
        if A250 in record['done']:
            require(depot_reference(work, record['a24_depot']['run_id'], repair=record) == record['a24_depot'], 'Tidligere reparert A250 er endret')
        while record['pending']:
            oid = record['pending'][0]
            require(not (cancelled and cancelled()), 'Stoppet; fortsett etterbehandling senere')
            prior._preflight(api, job_id, oid, approved)
            record['status'] = 'running'
            prior._store(api, job_id, record, message='Starter reparasjon ' + oid)
            before = prior._runs(work, job_id, oid)
            job._a24_repair_step = oid
            try:
                ok = api.run_subjob(job_id, oid, allow_rerun=True, acknowledge_warnings=bool(approved))
            finally:
                del job._a24_repair_step
            require(ok, oid + ' feilet; resten av etterbehandlingen er utsatt')
            rid = _new_run(prior, work, job_id, oid, before)
            run_record(work, oid, rid, raw=False)
            if oid == A210:
                _canonical(work, record)
            elif oid == A220:
                _analysis(work, record)
            elif oid == A230:
                _audit(work, record)
            elif oid == A240:
                record['a24_views'] = verify_views(work, rid, record)
            elif oid == A250:
                record['a24_depot'] = depot_reference(work, rid, repair=record)
            elif oid == A260:
                _draft(work, record, rid)
            record['a24_runs'][oid] = rid
            record['pending'].pop(0)
            record['done'].append(oid)
            prior._store(api, job_id, record, message='Verifisert ' + oid)
            if progress:
                progress(oid, True, 'Etterjobb fullført')
        _save_completion(api, job_id, record, work)
        return True
    except Exception as exc:
        # A failed validation before a new record is constructed must not
        # destroy a previously successful, resumable source selection.
        if record is not None and a22.failures(api._require_job(job_id)):
            record.update(status='blocked', error=str(exc)[:1000])
            prior._store(api, job_id, record, message=str(exc)[:300])
        if progress:
            progress((record.get('pending') or [A150])[0] if record else A150, False, str(exc))
        if record is None or not a22.failures(api._require_job(job_id)):
            raise
        return False


def _new_run(prior, work, job_id, oid, before):
    after = prior._runs(work, job_id, oid)
    choices = [k for k, v in after.items() if k not in before and v == 'finished']
    require(len(choices) == 1, 'Mangler entydig ny, vellykket deljobbkjøring: ' + oid)
    return choices[0]


def verify_a200(work, job_id, repair_step):
    """The A22 exception is only permitted in a scoped repair's A200."""
    root, _, jid, _, props = identity(work)
    record = (props.get('operation_params') or {}).get(STATE) or {}
    require(job_id == jid and repair_step == A200 and record.get('source_operation') == A150
            and record.get('source_completed') is True and record.get('status') == 'running'
            and (record.get('pending') or [None])[0] == A200,
            'A200 har ikke eksplisitt verifisert reparasjonsplan')
    return verify_source(root, record)
