"""Read-only projection of saved A130 master results for the nine Noark levels.

No XML is opened, no test is rerun, and no professional decision is made here.
The historical U1/U2 coverage catalog is not proof of runtime availability or
normative coverage. Individual values remain owned by their original results.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path, PureWindowsPath
import re
import sqlite3
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/noark5'
MAPPING = CONFIG / 'analysis/individual_analysis_levels.json'
HISTORICAL = CONFIG / 'analysis/u1_u2_coverage_2026_05_26.json'
CATALOG = CONFIG / 'tests/xpath_catalog_2026_05_26.json'
LEVELS = ((0, 'Tverrgående kontroller'), (1, 'Arkiv'), (2, 'Arkivdel'),
          (3, 'Klassifikasjonssystem'), (4, 'Klasse'), (5, 'Mappe / sak'),
          (6, 'Registrering / journalpost'), (7, 'Dokumentbeskrivelse'),
          (8, 'Dokumentobjekt'), (9, 'Dokumentfil / filformat'))
LEVEL_CODES = ('arkiv', 'arkivdel', 'klassifikasjonssystem', 'klasse', 'mappe',
               'registrering', 'dokumentbeskrivelse', 'dokumentobjekt', 'dokumentfil')
MAX_JSON_BYTES = 64 * 1024 * 1024
MAX_RESULT_BYTES = 32 * 1024 * 1024
MAX_PREVIEW_ITEMS = 80
HEX = re.compile(r'[a-f0-9]{64}\Z')
SAFE_LEAF = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,240}\Z')
AVAILABLE = 'available'


class AnalysisError(ValueError):
    pass


class AnalysisCancelled(AnalysisError):
    pass


def check_cancel(cancelled):
    if cancelled is not None and cancelled():
        raise AnalysisCancelled('Innlasting avbrutt')


def _linked(path):
    return path.is_symlink() or bool(getattr(path, 'is_junction', lambda: False)())


def work_file(work: Path, relative: str) -> Path:
    """Do not follow symlinks, junctions, absolute or parent-relative paths."""
    if not isinstance(relative, str) or not relative or '\\' in relative or ':' in relative:
        raise AnalysisError('Ugyldig Work-relativ filreferanse')
    parts = relative.split('/')
    if any(p in ('', '.', '..') or '\x00' in p for p in parts):
        raise AnalysisError('Utrygg Work-relativ filreferanse: ' + relative)
    path = work
    for part in parts:
        path = path / part
        if _linked(path):
            raise AnalysisError('Lenke i Work-evidens: ' + relative)
    if not path.is_file() or not path.resolve(strict=True).is_relative_to(work):
        raise AnalysisError('Evidensfil mangler eller er utrygg: ' + relative)
    return path


def _pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise AnalysisError('Duplisert JSON-nøkkel: ' + k)
        result[k] = v
    return result


def _bad_constant(value):
    raise AnalysisError('Ugyldig JSON-tall: ' + value)


def _read(path: Path, *, expected=None, limit=MAX_JSON_BYTES, cancelled=None):
    """Hash the bytes actually parsed; bounded one-file load, fail visibly."""
    if expected is not None and not HEX.fullmatch(str(expected)):
        raise AnalysisError('Manglende gyldig SHA-256: ' + path.name)
    check_cancel(cancelled)
    if path.stat().st_size > limit:
        raise AnalysisError('Resultatfil er for stor for a46-visningen: ' + path.name
                            + '. Bruk eksisterende Resultatvisninger; ingen verdi er utledet.')
    data = bytearray()
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            check_cancel(cancelled)
            data.extend(chunk)
            h.update(chunk)
            if len(data) > limit:
                raise AnalysisError('Resultatfil overskrider lesegrensen: ' + path.name)
    digest = h.hexdigest()
    if expected is not None and digest != expected:
        raise AnalysisError('SHA-256-avvik: ' + path.name)
    try:
        obj = json.loads(data.decode('utf-8-sig'), object_pairs_hook=_pairs, parse_constant=_bad_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise AnalysisError('Uleselig JSON i ' + path.name + ': ' + str(exc)) from exc
    if not isinstance(obj, dict):
        raise AnalysisError('Forventet JSON-objekt: ' + path.name)
    return obj, digest


def _digest(path, cancelled=None):
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            check_cancel(cancelled)
            h.update(chunk)
    return h.hexdigest()


def _object(value, label):
    if not isinstance(value, dict):
        raise AnalysisError('Ugyldig objekt: ' + label)
    return value


def _list(value, label):
    if not isinstance(value, list):
        raise AnalysisError('Ugyldig liste: ' + label)
    return value


def _unique(rows, key, label):
    result = {}
    for row in _list(rows, label):
        row = _object(row, label)
        ident = row.get(key)
        if not isinstance(ident, str) or not ident or ident in result:
            raise AnalysisError('Manglende/duplisert identitet i ' + label)
        result[ident] = row
    return result


def load_catalogs(*, mapping_path=MAPPING, historical_path=HISTORICAL, catalog_path=CATALOG):
    mapping, _ = _read(Path(mapping_path))
    historical, _ = _read(Path(historical_path))
    catalog, _ = _read(Path(catalog_path))
    if mapping.get('model_id') != 'dwm.noark5.individual-analysis-levels.v1':
        raise AnalysisError('Ukjent a46 kartleggingsmodell')
    routes = _unique(mapping.get('coverage'), 'id', 'a46-dekningskart')
    history = _unique(historical.get('items'), 'id', 'historisk U1/U2-kart')
    tests = _unique(catalog.get('tests'), 'test_id', 'XPath-katalog')
    return mapping, routes, history, tests


def _source_token(value):
    # Compare only recorded strings; never resolve a historical absolute path.
    if not isinstance(value, str):
        return ''
    token = value.replace('\\', '/').rstrip('/')
    if re.match(r'^[A-Za-z]:/', token) or token.startswith('//'):
        token = token.casefold()
    return token


@dataclass
class Context:
    work: Path
    job_id: str
    uid: str
    report: dict
    report_rel: str
    run_rel: str
    master_rel: str
    entries: dict
    observations: dict
    anchors: dict
    audited: bool
    version: str


def bind_context(snapshot, *, cancelled=None):
    """Use exact report-declared A130 run and SHA-bound canonical references.

    Unlike a latest-file lookup, a newer unrelated A130 cannot replace the
    recorded run. Portable historical paths supply only the run folder leaf.
    """
    work = Path(snapshot.work)
    if _linked(work) or not work.is_dir():
        raise AnalysisError('Work er utilgjengelig eller en lenke')
    work = work.resolve(strict=True)
    anchors = {}

    def read(rel, expected=None):
        value, digest = _read(work_file(work, rel), expected=expected, cancelled=cancelled)
        anchors[rel] = digest
        return value

    job = read('job.json')
    props = _object(job.get('job'), 'Work/job.json job')
    uid = str(job.get('job_uid') or '')
    job_id = str(getattr(snapshot, 'job_id', '') or '')
    saved_id = str(props.get('job_id') or '')
    if (job.get('file_type') != 'dwm-work-job' or not uid or not job_id
            or job_id != saved_id or props.get('job_uid', uid) != uid
            or getattr(snapshot, 'job_uid', '') not in (None, '', uid)):
        raise AnalysisError('Valgt jobb samsvarer ikke med Work/job.json')
    report_path = Path(snapshot.report_path).absolute()
    # Windows can expose the same existing directory as an 8.3 short path
    # or as its long path. Compare only the canonical Work prefixes, not
    # the raw spellings. Keep the report suffix lexical so work_file() can
    # still reject every symlink/junction below Work before reading it.
    try:
        report_work = report_path.parents[3]
    except IndexError as exc:
        raise AnalysisError('Valgt fil er ikke original depotrapport for jobben') from exc
    report_rel = report_path.relative_to(report_work).as_posix()
    bits = report_rel.split('/')
    if (len(bits) != 4 or bits[:2] != ['noark5_reports', 'depot_validation']
            or bits[-1] != 'depot_validation_report.json'
            or not SAFE_LEAF.fullmatch(bits[2]) or not bits[2].startswith(job_id + '__')):
        raise AnalysisError('Valgt fil er ikke original depotrapport for jobben')
    try:
        same_work = ('..' not in report_path.parts and not _linked(report_work)
                     and report_work.resolve(strict=True) == work)
    except (OSError, RuntimeError, ValueError) as exc:
        raise AnalysisError('Valgt depotrapport ligger utenfor Work') from exc
    if not same_work:
        raise AnalysisError('Valgt depotrapport ligger utenfor Work')
    report = read(report_rel)
    if report.get('report_type') != 'noark5_depot_validation':
        raise AnalysisError('Ukjent depotrapportformat')
    source = _object(report.get('evidence'), 'rapportens evidens').get('source_xpath_run')
    if not isinstance(source, str) or not source.strip():
        raise AnalysisError('Rapporten mangler eksplisitt A130-kjøringsreferanse')
    parts = PureWindowsPath(source).parts
    leaf = PureWindowsPath(source).name
    if ('..' in parts or len(parts) < 3 or tuple(p.casefold() for p in parts[-3:-1]) != ('noark5_tests', 'xpath')
            or not SAFE_LEAF.fullmatch(leaf) or not leaf.startswith(job_id + '__')):
        raise AnalysisError('Rapportens A130-kjøringsreferanse er ugyldig eller gjelder annen jobb')
    run_rel = 'noark5_tests/xpath/' + leaf
    master_rel = run_rel + '/master-results.json'
    manifest_refs = ((bits[2], '/'.join(bits[:-1]) + '/artifact_manifest.json', 'build_noark5_depot_report'),
                     (leaf, run_rel + '/artifact_manifest.json', 'run_noark5_xpath_tests_2026'))
    from noark5_workflow.core.portable_work_v032_a14 import WorkLocation
    location = WorkLocation(work, job)
    recorded_sources = {_source_token(location.live(props.get(key))) for key in ('source_extraction', 'source_root', 'source_unzipped')} - {''}
    manifest_sources = set()
    for folder, rel, operation in manifest_refs:
        m = read(rel)
        token = _source_token(location.live(m.get('source_extraction')))
        if (m.get('schema_version') != 2 or m.get('job_id') != job_id or m.get('job_uid') != uid
                or m.get('operation_id') != operation or m.get('run_id') != folder.split('__', 1)[1]
                or not token or token not in recorded_sources):
            raise AnalysisError('Motstridende jobb-/Source-/kjøringsidentitet: ' + rel)
        manifest_sources.add(token)
    if len(manifest_sources) != 1:
        raise AnalysisError('A130 og A250 gjelder forskjellige registrerte Source-identiteter')
    canonical_rel = 'noark5_evidence/canonical-results.json'
    canonical = read(canonical_rel)
    if (canonical.get('model_id') != 'noark5.canonical-results.v1'
            or _object(canonical.get('extraction'), 'kanonisk identitet').get('stable_id') != uid):
        raise AnalysisError('Kanonisk resultatmodell gjelder annen jobb eller ukjent format')
    audit_rel = 'noark5_evidence/evidence-audit.json'
    audited = False
    if (work / audit_rel).exists() or _linked(work / audit_rel):
        audit = read(audit_rel)
        if audit.get('model_id') == 'dwm.noark5.evidence-audit.a7.v1':
            if (audit.get('job_uid') != uid or audit.get('job_id') != job_id
                    or audit.get('canonical_sha256') != anchors[canonical_rel]):
                raise AnalysisError('A230 samsvarer ikke med valgt kanonisk resultatmodell')
            audited = True
    masters = [s for s in _list(canonical.get('sources'), 'kanoniske kilder')
               if isinstance(s, dict) and s.get('source_kind') == 'dwm_master'
               and isinstance(s.get('reference'), dict)
               and s['reference'].get('work_relative_path') == master_rel]
    if len(masters) != 1:
        raise AnalysisError('Rapportens A130-master mangler entydig kanonisk SHA-256-binding')
    if masters[0].get('execution_profile') != 'normal':
        raise AnalysisError('A130-master er ikke ordinær kjøring')
    expected = masters[0]['reference'].get('sha256')
    if not HEX.fullmatch(str(expected or '')):
        raise AnalysisError('A130-master mangler SHA-256')
    master = read(master_rel, expected)
    if (master.get('format_version') != 1 or _object(master.get('source'), 'master source').get('execution_profile') != 'normal'):
        raise AnalysisError('Ukjent masterformat eller ikke-ordinær kjøreprofil')
    entries = _unique(master.get('tests'), 'test_id', 'mastertester')
    obs = [o for o in _list(canonical.get('observations'), 'kanoniske observasjoner')
           if isinstance(o, dict) and o.get('source_kind') == 'dwm_master'
           and o.get('run_reference') == master_rel]
    observations = _unique(obs, 'test_id', 'kanoniske masterobservasjoner')
    version = str((report.get('delivery_validation') or {}).get('version') or '')
    return Context(work, job_id, uid, report, report_rel, run_rel, master_rel,
                   entries, observations, anchors, audited, version)


def part_identities(report):
    rows = []
    for row in report.get('archive_parts') or []:
        identity = _object(_object(row, 'arkivdel').get('archive_part'), 'arkivdelidentitet')
        rows.append(identity)
    return rows


def select_part(report, part_id):
    if not part_id:
        return None
    selected = [p for p in part_identities(report) if p.get('system_id') == part_id]
    if len(selected) != 1:
        raise AnalysisError('Arkivdelen mangler entydig systemID i rapporten: ' + str(part_id))
    return selected[0]


def _part_values(values, test_id, part_id):
    if not part_id:
        return {k: v for k, v in values.items() if not k.startswith('_') and k != 'archive_parts'}, ''
    if '_archive_parts' in values and 'archive_parts' in values:
        raise AnalysisError('To konkurrerende arkivdelsamlinger')
    selected = {}
    reason = 'Ingen lagrede arkivdelverdier for testen'
    rows = values.get('_archive_parts', values.get('archive_parts'))
    if rows is not None:
        matched = []
        for row in _list(rows, 'arkivdelverdier'):
            row = _object(row, 'arkivdelverdi')
            ident = _object(row.get('archive_part'), 'arkivdelidentitet')
            if ident.get('system_id') == part_id:
                matched.append(row)
        if len(matched) != 1:
            reason = 'Arkivdel mangler eller er flertydig i lagret resultat'
        else:
            selected = _object(matched[0].get('values'), 'arkivdelens verdier').copy()
            reason = ''
    if test_id == 'kdrs.c02' and 'archive_part_records' in values:
        records = [r for r in _list(values['archive_part_records'], 'arkivdelposter')
                   if isinstance(r, dict) and r.get('system_id') == part_id]
        if len(records) == 1:
            selected['archive_part_records'] = records
        elif not reason:
            reason = 'Arkivdelidentitet mangler eller er flertydig i C02-postene'
    return selected, reason


def _preview(value):
    """Bound display only. No truncation is represented as a complete value."""
    budget = MAX_PREVIEW_ITEMS
    truncated = False

    def visit(obj, depth=0):
        nonlocal budget, truncated
        budget -= 1
        if depth >= 8 or budget < 0:
            truncated = True
            return '…'
        if isinstance(obj, str):
            if len(obj) > 1200:
                truncated = True
                return obj[:1200] + '…'
            return obj
        if isinstance(obj, dict):
            result = {}
            for k, v in obj.items():
                if budget <= 0:
                    truncated = True
                    break
                if len(k) > 1200:
                    truncated = True
                    break
                result[k] = visit(v, depth + 1)
            return result
        if isinstance(obj, list):
            result = []
            for v in obj:
                if budget <= 0:
                    truncated = True
                    break
                result.append(visit(v, depth + 1))
            return result
        return obj

    data = visit(value)
    if isinstance(value, dict):
        # Key count is not occurrence count; empty maps are not scalar zero.
        short = 'Tomt objekt' if not value else f'{len(value):,} felt/verdigrupper'.replace(',', ' ')
    elif isinstance(value, list):
        short = 'Tom liste' if not value else f'{len(value):,} listeposter'.replace(',', ' ')
    elif isinstance(value, str):
        short = value[:120] if value else '(tom tekst)'
    elif value is None:
        short = 'Ukjent (null)'
    elif isinstance(value, bool):
        short = 'true' if value else 'false'
    else:
        short = str(value)
    return short, data, truncated


def _metric_names(definition, *, part_id):
    execution = definition.get('execution') or {}
    specs = execution.get('archive_part_metrics' if part_id else 'metrics') or []
    return {m['id'] for m in specs if isinstance(m, dict) and isinstance(m.get('id'), str)}


def _finite(value):
    return not isinstance(value, float) or math.isfinite(value)


def _declared_result_ref(ctx, test_id):
    """Exact canonical reference even if the measure cannot be materialized."""
    entry = ctx.entries.get(test_id)
    if not entry:
        return '', ''
    obs = ctx.observations.get(test_id)
    if not obs:
        raise AnalysisError('Kanonisk observasjon mangler for testen')
    file = entry.get('result_file')
    if not isinstance(file, str) or not file.startswith('results/'):
        raise AnalysisError('Ugyldig individuell resultatfilreferanse')
    rel = ctx.run_rel + '/' + file
    refs = [r for r in _list(obs.get('evidence'), 'testens evidens')
            if isinstance(r, dict) and r.get('work_relative_path') == rel]
    if len(refs) != 1 or not HEX.fullmatch(str(refs[0].get('sha256') or '')):
        raise AnalysisError('Individuelt resultat mangler entydig SHA-256-binding')
    digest = refs[0]['sha256']
    return rel, digest


def read_bound_test(ctx, test_id, *, cancelled=None):
    entry = ctx.entries.get(test_id)
    if not entry:
        return None, False, '', ''
    obs = ctx.observations.get(test_id)
    rel, digest = _declared_result_ref(ctx, test_id)
    result, _ = _read(work_file(ctx.work, rel), expected=digest, limit=MAX_RESULT_BYTES, cancelled=cancelled)
    status = str(result.get('status') or 'unknown')
    if result.get('test_id') != test_id or status != entry.get('status') or status != obs.get('status'):
        raise AnalysisError('Test-ID eller status stemmer ikke med master/kanonisk observasjon')
    available = (status == 'ok' and entry.get('availability') == 'available' and entry.get('role') == 'master'
                 and obs.get('availability') == 'available' and obs.get('authoritative_internal_master') is True)
    # A verified failed result still contains useful diagnostic metadata.
    # Never expose its values as measured evidence.
    return result, available, rel, digest


def _read_test(ctx, test_id, *, cancelled=None):
    result, available, rel, digest = read_bound_test(ctx, test_id, cancelled=cancelled)
    if result is None:
        return None, 'not_run', 'Testen finnes ikke i rapportens lagrede A130-master', '', ''
    status = str(result.get('status') or 'unknown')
    if not available:
        return None, status if status != 'ok' else 'unavailable', 'Ingen autoritativ lagret verdi', rel, digest
    return result, status, '', rel, digest


def _needed(routes, part_id):
    result = defaultdict(set)
    for route in routes.values():
        for group in route.get('part' if part_id else 'whole', []):
            for ref in group:
                tid, metric = ref.split(':', 1)
                if metric != '*':
                    result[tid].add(metric)
    return result


def _metric_row(test_id, name, levels, key, value, *, status, technical, reason, rel, digest, source_xml):
    short, preview, truncated = _preview(value)
    if status != AVAILABLE:
        short, preview, truncated = 'Ukjent', None, False
    return dict(test_id=test_id, name=name, levels=tuple(levels), metric=key,
                value=short, preview=preview, truncated=truncated, status=status,
                technical=technical, reason=reason, source=rel, sha256=digest, source_xml=source_xml)


def coverage_rows(routes, history, metrics, *, part_id):
    lookup = defaultdict(dict)
    for row in metrics:
        lookup[row['test_id']][row['metric']] = row
    result = []
    for ident, h in history.items():
        if not h.get('legacy'):
            continue  # Historic phases are not raw data points.
        route = routes.get(ident)
        if route is None:
            result.append(dict(id=ident, label=ident, levels=(0,), status='unmapped', historical=h.get('status'),
                               legacy=h.get('legacy', []), expected=0, available=0, missing=[], evidence=[],
                               note='Historisk punkt mangler a46-kartlegging.'))
            continue
        groups = route.get('part' if part_id else 'whole') or []
        evidence, missing = [], []
        for group in groups:
            matches = []
            for ref in group:
                tid, key = ref.split(':', 1)
                candidates = list(lookup[tid].values()) if key == '*' else [lookup[tid].get(key)]
                matches.extend(r for r in candidates if r and r['status'] == AVAILABLE)
            if matches:
                evidence.append({'references': group, 'available': [r['test_id'] + ':' + r['metric'] for r in matches]})
            else:
                missing.append(group)
        status = ('outside_scope' if not groups else 'available' if len(evidence) == len(groups)
                  else 'partial' if evidence else 'missing')
        result.append(dict(id=ident, label=route['label'], levels=tuple(route['levels']), status=status,
                           historical=h.get('status'), legacy=h.get('legacy', []), historical_tests=h.get('tests', []),
                           historical_scopes=h.get('scope', []), expected=len(groups), available=len(evidence),
                           missing=missing, evidence=evidence, note=route.get('note', '')))
    return result


def _document_rows(snapshot, part_id, meta, cancelled):
    """Reuse existing, SHA-checked A29 document index. Never build it here."""
    from app.noark5_document_workbench_v027_a6 import _checked_db, find_document_index
    from app.document_scope_v027_a29 import SCOPE_POLICY, scope_name
    from contextlib import closing
    check_cancel(cancelled)
    meta = meta or find_document_index(snapshot)
    if not meta or meta.get('scope_policy') != SCOPE_POLICY or not scope_name(meta.get('source_scope')):
        raise AnalysisError('Ingen lagret dokumentindeks med verifisert DOKUMENT/DOKUMENTER-omfang. Åpne eksisterende PUID-visning.')
    db = _checked_db(snapshot, meta, digest=True)
    if part_id and (meta.get('xml_mapping') or {}).get('state') != 'work_sha256_verified':
        raise AnalysisError('Dokumentindeksen mangler verifisert XML-arkivdelkobling')
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())), 5000)
        where, args = (' WHERE part_id=?', (part_id,)) if part_id else ('', ())
        total = conn.execute('SELECT count(*) FROM files' + where, args).fetchone()[0]
        group_total = conn.execute('SELECT count(*) FROM (SELECT puid FROM files' + where + ' GROUP BY puid)', args).fetchone()[0]
        groups = [dict(puid=p, count=n) for p, n in conn.execute(
            'SELECT puid, count(*) AS n FROM files' + where + ' GROUP BY puid ORDER BY n DESC, puid LIMIT 80', args)]
    if not part_id and total != meta.get('files_total'):
        raise AnalysisError('Lagret dokumentindeks har motstridende filantall')
    # If the XML mapping is verified, rows with no/ambiguous part are excluded
    # from the selected scope. Never call those files missing.
    note = ('Separat lagret Siegfried-kjøring ' + str(meta.get('run_id') or '') + '. '
            + ('Kun filer med entydig valgt arkivdelkobling.' if part_id else 'Hele dokumentinventaret.'))
    data = {'files_total': total, 'puid_groups_total': group_total, 'puid_preview': groups}
    rows = []
    for key, value in data.items():
        row = _metric_row('siegfried.inventory', 'Siegfried – lagret dokumentindeks', (9,), key, value,
                          status=AVAILABLE, technical='saved_index', reason=note,
                          rel=meta['index_relative_path'], digest=meta['index_sha256'], source_xml='')
        if key == 'puid_preview' and group_total > len(groups):
            row['truncated'] = True
            row['value'] = f'Forhåndsvisning av {len(groups)} / {group_total} PUID-grupper'
        rows.append(row)
    return rows


def load_individual_analysis(snapshot, *, part_id='', document_meta=None, include_documents=True,
                             cancelled=None, progress=None, catalogs=None):
    """Load one report revision/scope; no writes, no Source access, no new tests."""
    mapping, routes, history, catalog = catalogs or load_catalogs()
    ctx = bind_context(snapshot, cancelled=cancelled)
    selected = select_part(ctx.report, part_id)
    needed = _needed(routes, part_id)
    test_levels = mapping.get('test_levels') or {}
    # Include all current routed tests, plus unexpected ordinary master tests
    # as explicitly unmapped cross-cutting items. Never run U01/U02 here.
    ids = list(dict.fromkeys([*test_levels, *ctx.entries]))
    ids = [tid for tid in ids if tid not in ('kdrs.u01', 'kdrs.u02')]
    metrics, reconciliation = [], []
    for pos, tid in enumerate(ids, 1):
        check_cancel(cancelled)
        if progress:
            progress(pos, len(ids), tid)
        definition = catalog.get(tid, {})
        levels = test_levels.get(tid, (0,))
        name = str(definition.get('name') or ctx.entries.get(tid, {}).get('name') or tid)
        rel, digest, values = '', '', {}
        try:
            rel, digest = _declared_result_ref(ctx, tid)
            payload, technical, reason, rel, digest = _read_test(ctx, tid, cancelled=cancelled)
            if payload is not None:
                raw_values = _object(payload.get('values'), 'lagrede testverdier')
                values, reason = _part_values(raw_values, tid, part_id)
                # Reconciliation is always explicitly whole vs sum of parts,
                # even when a single part is selected. Do not recalculate.
                for key, rec in (raw_values.get('_reconciliation') or {}).items():
                    if not isinstance(rec, dict):
                        continue
                    _, preview, truncated = _preview(rec)
                    reconciliation.append(dict(test_id=tid, name=name, levels=tuple(levels), metric=key,
                                               status=str(rec.get('status') or 'unknown'), preview=preview,
                                               truncated=truncated, source=rel, sha256=digest))
        except AnalysisCancelled:
            raise
        except (AnalysisError, OSError, TypeError, ValueError, RecursionError) as exc:
            technical, reason, values = 'evidence_error', str(exc), {}
        expected = _metric_names(definition, part_id=part_id) | needed.get(tid, set())
        keys = sorted(set(values) | expected)
        if not keys:
            keys = ['(ingen måleverdi i valgt omfang)']
        for key in keys:
            value = values.get(key)
            available = technical == 'ok' and key in values and value is not None and _finite(value)
            status = AVAILABLE if available else ('unavailable' if technical == 'ok' else technical)
            explanation = '' if available else (reason or ('Lagret null / ugyldig tall' if key in values else 'Målefelt mangler i valgt omfang'))
            metrics.append(_metric_row(tid, name, levels, key, value, status=status, technical=technical,
                                       reason=explanation, rel=rel, digest=digest,
                                       source_xml=str(definition.get('source_xml') or ctx.entries.get(tid, {}).get('source_xml') or '')))
    if include_documents:
        try:
            metrics.extend(_document_rows(snapshot, part_id, document_meta, cancelled))
        except AnalysisCancelled:
            raise
        except (ImportError, OSError, ValueError, RuntimeError, KeyError, TypeError, sqlite3.Error) as exc:
            check_cancel(cancelled)
            metrics.append(_metric_row('siegfried.inventory', 'Siegfried – lagret dokumentindeks', (9,), 'files_total', None,
                                       status='unavailable', technical='unknown', reason=str(exc), rel='', digest='', source_xml=''))
    check_cancel(cancelled)
    for rel, digest in ctx.anchors.items():
        if _digest(work_file(ctx.work, rel), cancelled) != digest:
            raise AnalysisError('Grunnlaget ble endret under innlasting: ' + rel)
    coverage = coverage_rows(routes, history, metrics, part_id=part_id)
    return dict(model_id='dwm.noark5.individual-analysis.v1', job_id=ctx.job_id, job_uid=ctx.uid,
                scope='archive_part' if part_id else 'whole_extraction', part_id=part_id,
                part_title=str((selected or {}).get('title') or ''), report=ctx.report_rel,
                master=ctx.master_rel, canonical_audited=ctx.audited, version=ctx.version,
                metrics=metrics, coverage=coverage, reconciliation=reconciliation,
                anchors=ctx.anchors, automatic_approval=False,
                limitations=['Lagrede måleverdier, ikke full U1/U2-uttrykksparitet eller normativ kravdekning.',
                             'Kildehash gjelder lagrede Work-filer, ikke attestasjon av dagens Source-XML.',
                             'Arkivdel krever entydig systemID. Ingen heluttrekkstall gjenbrukes som arkivdeltall.',
                             'Store enkeltfiler over 32 MiB vises som utilgjengelige; liste-/objektverdier forhåndsvises begrenset.',
                             'Filinventar er separat lagret Siegfried-kjøring, ikke nødvendigvis samme tid som A130.'])
