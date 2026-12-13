"""Explicit, optional preparation for an ordinary Work job, not portable writes.

Reuse the existing A37 builder for hierarchy. A separate read-only searchable
projection covers scalar element values and attributes in four Noark XMLs.
Document content is deliberately outside this preparation. No technical test,
job-state update, report rewrite, or implicit Source discovery is performed.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from time import monotonic
from uuid import uuid4

from app import portable_insight_v027_a52 as access
from app.detail_viewer_v027_a48 import linked

MODEL = 'dwm.noark5.insight-xml-metadata.v027-a52.v1'
INDEX_DIR = 'noark5_evidence/insight_metadata_v027_a52'
ROOTS = {'arkivstruktur.xml': 'arkiv', 'loependejournal.xml': 'loependeJournal',
         'offentligjournal.xml': 'offentligJournal', 'endringslogg.xml': 'endringslogg'}
LABELS = {'arkivstruktur.xml': 'Arkivstruktur', 'loependejournal.xml': 'Løpende journal',
          'offentligjournal.xml': 'Offentlig journal', 'endringslogg.xml': 'Endringslogg'}
from app.index_diagnostics_v030_a30 import SQLITE_MAX_ROWS, limit_error, failure, discard_staging
from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic

# Aggregate capacity follows SQLite's signed INTEGER PRIMARY KEY range,
# not an arbitrary per-delivery row ceiling. Actual capacity is disk/SQLite
# constrained; individual values, paths, depth and parser limits remain.
MAX_VALUES = SQLITE_MAX_ROWS
BATCH_ROWS = 10_000
MAX_VALUE = 2_000_000
MAX_PATH = 32_768
MAX_DEPTH = 128
PAGE = 100
COLUMNS = ('id', 'file', 'path_id', 'line', 'value')
PATH_COLUMNS = ('id', 'field', 'path')


@dataclass(frozen=True)
class JobSelection:
    work: Path
    job_id: str = ''
    job_uid: str = ''
    name: str = ''
    report_relative: str = ''
    report_sha256: str = ''
    work_reference: str = ''  # registered job.json reference, checked on worker


@dataclass(frozen=True)
class Preparation:
    context: access.AccessContext | None
    message: str
    object_metrics: dict | None = None
    metadata_metrics: dict | None = None
    can_build: bool = False


@dataclass(frozen=True)
class MetadataIndex:
    context: access.AccessContext
    manifest: access.FileStamp
    database: access.FileStamp
    sources: tuple[dict, ...]
    metrics: dict

    def checked(self):
        self.context.checked()
        self.manifest.checked(self.context.work)
        path = self.database.checked(self.context.work)
        access._no_sqlite_sidecars(path)
        return path


def selection_from_view(view):
    """Only the explicitly selected API job, never a previous selection."""
    work = getattr(view, 'effective_work_operations', None)
    if not work:
        raise access.AccessError('Valgt jobb mangler Work-mappe')
    return JobSelection(Path(work), str(view.job_id),
                        str(getattr(view, 'job_uid', '') or ''), str(getattr(view, 'name', '') or ''))


def registered_work(selection, cancelled=None):
    access._check(cancelled)
    work=access._root(selection.work)
    ref=getattr(selection,'work_reference','')
    if ref and Path(ref).parent.resolve(strict=False)!=work:
        raise access.AccessError('Work-identiteten stemmer ikke med valgt jobb')
    access._check(cancelled)
    return work


def snapshot_for_job(selection, cancelled=None):
    # Use the established ordinary Analyse report-selection policy. Portable
    # access retains its explicit historic report selection and never calls this.
    from app.analysis_workspace_v027_a2 import AnalysisSnapshot, find_report
    work = registered_work(selection,cancelled)
    job, stamp = access._read_json(work, 'job.json', 2_000_000, cancelled)
    uid = job.get('job_uid')
    info = job.get('job')
    if (job.get('file_type') != 'dwm-work-job' or not isinstance(uid, str) or not uid.strip()
            or not isinstance(info, dict) or (selection.job_uid and selection.job_uid != uid)):
        raise access.AccessError('Valgt jobb og Work-jobbidentitet stemmer ikke')
    saved_id = str(info.get('job_id') or '')
    job_id = selection.job_id or saved_id
    aliases = job.get('job_list_aliases') or []
    if (not job_id or (job_id != saved_id and (not isinstance(aliases, list) or job_id not in aliases))):
        raise access.AccessError('Valgt JOB-ID er ikke registrert for denne Work-jobben')
    # Optional exact binding from a registered runner operation. Ordinary
    # interactive Analyse keeps its existing current-report selection policy.
    if selection.report_relative:
        if not access.REPORT_PATTERN.fullmatch(selection.report_relative):
            raise access.AccessError('Ugyldig eksplisitt depotrapportreferanse')
        report = access._file(work, selection.report_relative)
    else:
        report = find_report(work, job_id, uid)
    if report is None:
        raise access.AccessError('Ingen ferdig depotrapport for valgt jobb. Kjør ordinær Noark-kontroll med etterarbeid først.')
    rel = access.relative_selection(work, Path(report).absolute())
    if not access.REPORT_PATTERN.fullmatch(rel):
        raise access.AccessError('Ugyldig depotrapportsti')
    model, report_stamp = access._read_json(work, rel, 32_000_000, cancelled)
    artifact, artifact_stamp = access._read_json(work, str(Path(rel).with_name('artifact_manifest.json').as_posix()), 128_000, cancelled)
    if selection.report_sha256 and report_stamp.digest != selection.report_sha256:
        raise access.AccessError('Eksakt valgt depotrapport har endret bytes')
    if model.get('report_type') != 'noark5_depot_validation' or artifact.get('job_uid') != uid or artifact.get('job_id') != job_id:
        raise access.AccessError('Depotrapporten tilhører ikke valgt jobb')
    stamp.checked(work); report_stamp.checked(work); artifact_stamp.checked(work)
    snap = AnalysisSnapshot(work, job_id, selection.name or str(info.get('name') or ''), uid,
                            work / rel, model, {}, (), False, {})
    return snap, rel, report_stamp, stamp


def _folder(work, relative, create=False):
    root = access._root(work)
    path = root
    for name in relative.split('/'):
        if not access._component(name):
            raise access.AccessError('Ugyldig indeksmappe')
        path = path / name
        if linked(path) or (path.exists() and not path.is_dir()):
            raise access.AccessError('Utrygg indeksmappe i Work')
        if create:
            path.mkdir(exist_ok=True)
        elif not path.exists():
            return None
    if not path.resolve(strict=True).is_relative_to(root):
        raise access.AccessError('Indeksmappe ligger utenfor Work')
    return path


def _source_stamp(snapshot, cancelled, progress):
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    xml = resolve_source_xml(snapshot.work, 'arkivstruktur.xml')
    if xml is None:
        return None, None
    xml = Path(xml).absolute()
    root = access._root(xml.parent)
    if root.is_relative_to(snapshot.work) or snapshot.work.is_relative_to(root):
        raise access.AccessError('Registrert Source og Work må være separate mapper')
    stamp = access._fingerprint(root, xml.name, cancelled, progress)
    return xml, stamp


def prepare_job(selection, *, build=False, metadata=False, cancelled=None, progress=None):
    """Explicit operational mode; a read-only lookup never calls a builder."""
    if metadata and not build:
        raise access.AccessError('Metadataindeksering krever uttrykkelig valg av bygging')
    from app.index_activity_v030_a32 import emit
    emit(progress,'request')
    started = monotonic()
    snapshot, rel, report_stamp, job_stamp = snapshot_for_job(selection, cancelled)
    emit(progress,'source')
    try:
        xml, source_stamp = _source_stamp(snapshot, cancelled, progress)
        source_error = '' if xml is not None else 'Registrert Source er ikke tilgjengelig.'
    except (OSError, ValueError, RuntimeError) as exc:
        access._check(cancelled)
        xml = source_stamp = None
        source_error = 'Registrert Source kan ikke knyttes entydig: ' + str(exc)
    validation = snapshot.report.get('delivery_validation') or {}
    expected = str(validation.get('source_sha256') or '').lower() if isinstance(validation,dict) and validation.get('complete') is True else ''
    if source_stamp is not None and expected and source_stamp.digest != expected:
        source_error = 'Registrert arkivstruktur.xml har annen SHA-256 enn depotrapporten. Ingen ny indeks bygges.'
        xml = source_stamp = None
    if build and xml is None:
        raise access.AccessError(source_error or 'Registrert Source mangler')
    report_stamp.checked(snapshot.work); job_stamp.checked(snapshot.work)
    choices = access.index_choices(snapshot.work, rel, cancelled=cancelled, progress=progress)
    valid = []
    for row in choices:
        access._check(cancelled)
        # Cheap check before hashing a potentially large historic index.
        try:
            meta, _ = access._read_json(snapshot.work, row['relative'], 128_000, cancelled)
            if source_stamp is not None and meta.get('source_sha256') != source_stamp.digest:
                continue
            ctx = access.open_context(snapshot.work, rel, row['relative'], cancelled=cancelled, progress=progress)
            if (ctx.job_uid != snapshot.job_uid or ctx.job_id != snapshot.job_id
                    or ctx.report.digest != report_stamp.digest or ctx.job.digest != job_stamp.digest):
                raise access.AccessError('Depotrapporten ble endret under åpning')
            valid.append(ctx)
            # With exact current Source, compatible expanded projections of the
            # same report/XML are interchangeable for this read-only view.
            if source_stamp is not None or expected:
                break
        except (OSError, ValueError, RuntimeError):
            access._check(cancelled)
    if len({c.source_sha256 for c in valid}) > 1:
        raise access.AccessError('Flere historiske XML-revisjoner passer rapporten; velg eksakt indeks via bevart kopi.')
    ctx = valid[0] if valid else None
    reused = ctx is not None
    if ctx is None:
        if not build:
            reason = 'Ingen komplett A37-indeks for valgt depotrapport.'
            return Preparation(None, reason + (' ' + source_error if source_error else ' Bygg metadataindekser som etterarbeid.'), can_build=xml is not None)
        _folder(snapshot.work, access.INDEX_DIR, create=True)
        from app.noark_object_browser_v027_a5 import build_object_index
        meta = build_object_index(snapshot, expanded=True, reuse=False, cancelled=cancelled,
                                  progress=(lambda n: progress(f'Indekserer arkivstruktur: {n:,} objekter')) if progress else None)
        report_stamp.checked(snapshot.work); job_stamp.checked(snapshot.work)
        ctx = access.open_context(snapshot.work, rel, meta['index_relative_path'][:-7] + '.json', cancelled=cancelled, progress=progress)
        if (ctx.job_uid != snapshot.job_uid or ctx.job_id != snapshot.job_id
                    or ctx.report.digest != report_stamp.digest or ctx.job.digest != job_stamp.digest):
            raise access.AccessError('Rapportgrunnlaget ble endret under indeksbygging')
    report_stamp.checked(snapshot.work); job_stamp.checked(snapshot.work)
    if xml is not None:
        source_stamp.checked(xml.parent)
        ctx = access.bind_source(ctx, xml, cancelled=cancelled, progress=progress)
    object_metrics = {'rows': ctx.row_count, 'bytes': ctx.index.signature[0], 'seconds': round(monotonic()-started, 3),
                      'reused': reused, 'relative': ctx.index.relative}
    if metadata:
        index, metrics = prepare_metadata(ctx, object_metrics=object_metrics, cancelled=cancelled, progress=progress)
        ctx.checked()
        return Preparation(ctx, 'Metadataindekser klargjort. Ingen dokumentfulltekst lest.', object_metrics, metrics)
    return Preparation(ctx, source_error or 'Registrert Source er tilkoblet.', object_metrics)


def _source_files(ctx, cancelled=None, progress=None):
    ctx.checked()
    if ctx.source is None or ctx.source_root is None:
        raise access.AccessError('Klargjøring krever eksplisitt tilkoblet Source')
    ctx.source.checked(ctx.source_root)
    result = {key: [] for key in ROOTS}
    for path in ctx.source_root.iterdir():
        access._check(cancelled)
        key = path.name.casefold()
        if key in result:
            result[key].append(path.name)
    files = []
    for key, names in result.items():
        if len(names) > 1:
            raise access.AccessError('Flere rot-XML-filer med samme navn: ' + key)
        if not names:
            if key == 'arkivstruktur.xml':
                raise access.AccessError('Arkivstruktur mangler')
            files.append({'key': key, 'state': 'missing'})
            continue
        name = names[0]
        stamp = access._fingerprint(ctx.source_root, name, cancelled, progress)
        if key == 'arkivstruktur.xml' and stamp.digest != ctx.source_sha256:
            raise access.AccessError('Arkivstruktur er endret etter objektindeksering')
        files.append({'key': key, 'state': 'observed', 'relative': name,
                      'sha256': stamp.digest, 'source_bytes': stamp.signature[0]})
    return files


def _source_identity(rows):
    return [{key: row[key] for key in ('key', 'state', 'relative', 'sha256', 'source_bytes') if key in row} for row in rows]


def _valid_sources(rows):
    if not isinstance(rows, list) or len(rows) != len(ROOTS) or [r.get('key') for r in rows if isinstance(r, dict)] != list(ROOTS):
        raise access.AccessError('Ugyldig rot-XML-manifest')
    for row in rows:
        if type(row.get('seconds')) not in (int,float) or not math.isfinite(row['seconds']) or row['seconds']<0:
            raise access.AccessError('Ugyldig målt tidsbruk i rot-XML-manifest')
        if row.get('state') == 'missing' and row['key'] != 'arkivstruktur.xml':
            if row.get('rows') != 0:
                raise access.AccessError('Manglende XML kan ikke ha indekserte verdier')
        elif (row.get('state') != 'observed' or not access._component(row.get('relative'))
              or row['relative'].casefold() != row['key'] or not access._hash(row.get('sha256'))
              or type(row.get('source_bytes')) is not int or row['source_bytes'] <= 0
              or type(row.get('rows')) is not int or not 0 <= row['rows'] <= MAX_VALUES):
            raise access.AccessError('Ugyldig filbinding i rot-XML-manifest')
    return rows


def metadata_choices(ctx, cancelled=None):
    ctx.checked()
    folder = _folder(ctx.work, INDEX_DIR)
    if folder is None:
        return ()
    rows = []
    for n, path in enumerate(folder.iterdir()):
        access._check(cancelled)
        if n >= 1000:
            raise access.AccessError('For mange rot-XML-indekser i Work')
        if linked(path) or not re.fullmatch(r'[a-f0-9]{32}\.json', path.name):
            continue
        rel = path.relative_to(ctx.work).as_posix()
        try:
            meta, _ = access._read_json(ctx.work, rel, 128_000, cancelled)
            if (meta.get('model_id') == MODEL and meta.get('complete') is True and
                    meta.get('job_uid') == ctx.job_uid and meta.get('report_sha256') == ctx.report.digest and
                    meta.get('arkivstruktur_sha256') == ctx.source_sha256 and meta.get('database') == rel[:-5]+'.sqlite'):
                _valid_sources(meta.get('sources'))
                rows.append({'relative': rel, 'sources': meta['sources'], 'metrics': meta.get('metrics') or {}})
        except (OSError, ValueError, TypeError):
            access._check(cancelled)
    return tuple(sorted(rows, key=lambda r: r['relative']))


@contextmanager
def _connection(index, cancelled=None, progress=None):
    db = index.checked()
    access._check(cancelled)
    try:
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1', uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON')
            conn.execute('PRAGMA trusted_schema=OFF')
            conn.create_function('dwm_fold', 1, lambda v: str(v or '').casefold(), deterministic=True)
            if cancelled or progress:
                from app.index_activity_v030_a32 import sqlite_handler
                conn.set_progress_handler(sqlite_handler(cancelled,progress,'metadata_sql'), 2000)
            yield conn
    except sqlite3.Error as exc:
        access._check(cancelled)
        raise access.AccessError('Rot-XML-indeksen kan ikke leses: '+str(exc)) from exc
    index.checked(); access._check(cancelled)


def open_metadata(ctx, relative, cancelled=None, progress=None):
    ctx.checked()
    if not re.fullmatch(INDEX_DIR+r'/[a-f0-9]{32}\.json', relative):
        raise access.AccessError('Ugyldig rot-XML-indeksreferanse')
    doc, stamp = access._read_json(ctx.work, relative, 128_000, cancelled)
    db_rel = relative[:-5]+'.sqlite'
    rows = _valid_sources(doc.get('sources'))
    if (doc.get('model_id') != MODEL or doc.get('complete') is not True or doc.get('job_uid') != ctx.job_uid
            or doc.get('report_sha256') != ctx.report.digest or doc.get('arkivstruktur_sha256') != ctx.source_sha256
            or rows[0].get('sha256') != ctx.source_sha256 or doc.get('database') != db_rel
            or not access._hash(doc.get('database_sha256'))):
        raise access.AccessError('Rot-XML-indeksen gjelder en annen rapport eller XML-revisjon')
    access._no_sqlite_sidecars(access._file(ctx.work, db_rel))
    db = access._fingerprint(ctx.work, db_rel, cancelled, progress)
    if db.digest != doc['database_sha256'] or db.signature[0] != doc.get('database_bytes'):
        raise access.AccessError('Rot-XML-indeksens bytes er endret')
    metrics = doc.get('metrics')
    if (not isinstance(metrics, dict) or metrics.get('rows') != sum(r['rows'] for r in rows)
            or metrics.get('bytes') != db.signature[0] or metrics.get('source_bytes') != sum(r.get('source_bytes',0) for r in rows)
            or type(metrics.get('seconds')) not in (int,float) or not math.isfinite(metrics['seconds']) or metrics['seconds']<0
            or doc.get('document_fulltext') is not False or doc.get('automatic_approval') is not False):
        raise access.AccessError('Rot-XML-indeksens målegrunnlag er ugyldig')
    index = MetadataIndex(ctx, stamp, db, tuple(rows), metrics)
    from app.index_activity_v030_a32 import emit
    emit(progress,'metadata_sql')
    with _connection(index, cancelled, progress) as conn:
        _validate_database(conn, rows)
    return index


def _validate_database(conn, rows):
    for table, columns in (('metadata_values',COLUMNS),('metadata_paths',PATH_COLUMNS)):
        schema = conn.execute('SELECT type,sql FROM sqlite_master WHERE name=?',(table,)).fetchall()
        if len(schema) != 1 or schema[0][0] != 'table' or not str(schema[0][1]).lstrip().upper().startswith('CREATE TABLE'):
            raise access.AccessError('Ukjent rot-XML-tabellformat')
        if tuple(r[1] for r in conn.execute('PRAGMA table_info('+table+')')) != columns:
            raise access.AccessError('Ukjent rot-XML-kolonner')
    if conn.execute('SELECT 1 FROM metadata_values m LEFT JOIN metadata_paths p ON m.path_id=p.id WHERE p.id IS NULL LIMIT 1').fetchone():
        raise access.AccessError('Rot-XML-indeks mangler feltstikoblinger')
    if conn.execute('PRAGMA quick_check(1)').fetchone() != ('ok',):
        raise access.AccessError('Rot-XML-indeksens integritetskontroll feilet')
    counts = dict(conn.execute('SELECT file,count(*) FROM metadata_values GROUP BY file'))
    expected = {r['key']: r['rows'] for r in rows if r['rows']}
    if counts != expected or sum(counts.values()) > MAX_VALUES:
        raise access.AccessError('Rot-XML-indeksens antall samsvarer ikke med manifestet')


class _Reader:
    def __init__(self, fp, cancelled):
        self.fp, self.cancelled, self.digest = fp, cancelled, sha256()
    def read(self, size=-1):
        access._check(self.cancelled)
        raw = self.fp.read(size)
        self.digest.update(raw)
        return raw


def _index_file(conn, path_id, ctx, row, remaining, cancelled, progress):
    from lxml import etree
    path = access._file(ctx.source_root, row['relative'])
    before = access._signature(path)
    started = monotonic(); stack = []; count = 0; events = 0
    def add(field, field_path, line, value):
        nonlocal count
        count += 1
        for code, limit, measured in (
            ('sqlite_rows', MAX_VALUES, MAX_VALUES-remaining+count),
            ('path_chars', MAX_PATH, len(field_path)),
            ('value_chars', MAX_VALUE, len(value)),
        ):
            if measured > limit:
                raise limit_error(access.AccessError, 'root_xml', code, limit, measured, row['key'])
        conn.execute('INSERT INTO metadata_values(file,path_id,line,value) VALUES(?,?,?,?)',
                     (row['key'], path_id(field,field_path), line, value))
        if count % BATCH_ROWS == 0:
            # Only the private staging database is committed. The current
            # generation is never visible without the complete manifest.
            access._check(cancelled)
            conn.commit()
    with path.open('rb') as fp:
        reader = _Reader(fp, cancelled)
        parser = etree.iterparse(reader, events=('start','end'), resolve_entities=False,
                                 load_dtd=False, no_network=True, huge_tree=False)
        for event, el in parser:
            events += 1
            if events % 4096 == 0:
                access._check(cancelled)
                if progress and events % 32768 == 0:
                    progress(f"{row['key']}: {count:,} metadatafelt")
            if event == 'start':
                if not stack:
                    if etree.QName(el).localname != ROOTS[row['key']] or el.getroottree().docinfo.doctype:
                        raise access.AccessError('Uventet rotelement eller DTD i '+row['relative'])
                if len(stack) >= MAX_DEPTH:
                    raise limit_error(access.AccessError, 'root_xml', 'xml_depth', MAX_DEPTH, len(stack)+1, row['key'])
                if stack:
                    stack[-1][1] = True
                stack.append([str(el.tag), False])
                field_path = '/' + '/'.join(f[0] for f in stack)
                for attr, value in el.attrib.items():
                    add('@'+attr, field_path+'/@'+attr, int(el.sourceline or 0), value)
            else:
                tag, has_child = stack.pop()
                if not has_child:
                    add(tag, '/'+'/'.join([*(f[0] for f in stack),tag]), int(el.sourceline or 0), el.text or '')
                el.clear()
                while el.getprevious() is not None:
                    del el.getparent()[0]
        if stack or reader.digest.hexdigest() != row['sha256'] or access._signature(path) != before:
            raise access.AccessError('Rot-XML ble endret under indeksering')
    access._check(cancelled)
    if progress: progress(f"{row['key']}: {count:,} metadatafelt")
    access._check(cancelled)
    return {**row, 'rows': count, 'seconds': round(monotonic()-started, 3)}


def prepare_metadata(ctx, *, object_metrics=None, cancelled=None, progress=None):
    """Explicit optional Work afterwork; immutable successful generations only."""
    started = monotonic()
    files = _source_files(ctx, cancelled, progress)
    for candidate in metadata_choices(ctx, cancelled):
        if _source_identity(candidate['sources']) == files:
            try:
                index = open_metadata(ctx, candidate['relative'], cancelled, progress)
                return index, {**index.metrics, 'reused': True, 'lookup_seconds': round(monotonic()-started, 3),
                               'relative': index.database.relative}
            except (OSError, ValueError, RuntimeError):
                access._check(cancelled)
    folder = _folder(ctx.work, INDEX_DIR, create=True)
    ident = uuid4().hex
    db = folder/(ident+'.sqlite'); manifest = folder/(ident+'.json')
    fd, path = tempfile.mkstemp(prefix='.building-',suffix='.sqlite',dir=folder); os.close(fd)
    stage = Path(path); meta_stage = folder/('.'+ident+'.tmp')
    published = False
    owned_db = owned_manifest = False
    phase = 'root_xml'
    try:
        rows = []; count = 0
        with closing(sqlite3.connect(stage)) as conn:
            conn.execute('PRAGMA journal_mode=DELETE'); conn.execute('PRAGMA synchronous=FULL')
            conn.execute('PRAGMA cache_size=-32768')
            conn.execute('PRAGMA temp_store=FILE')
            if cancelled:
                conn.set_progress_handler(lambda: int(bool(cancelled())), 2000)
            conn.execute('CREATE TABLE metadata_paths(id INTEGER PRIMARY KEY,field TEXT NOT NULL,path TEXT NOT NULL,UNIQUE(field,path))')
            conn.execute('CREATE TABLE metadata_values(id INTEGER PRIMARY KEY,file TEXT NOT NULL,path_id INTEGER NOT NULL,line INTEGER NOT NULL,value TEXT NOT NULL)')
            @lru_cache(maxsize=1024)
            def path_id(field,path):
                conn.execute('INSERT OR IGNORE INTO metadata_paths(field,path) VALUES(?,?)',(field,path))
                return conn.execute('SELECT id FROM metadata_paths WHERE field=? AND path=?',(field,path)).fetchone()[0]
            for row in files:
                access._check(cancelled)
                if row['state'] == 'missing':
                    rows.append({**row,'rows':0,'seconds':0}); continue
                if progress: progress('Indekserer '+row['relative']+' (kun metadata)')
                access._check(cancelled)
                item = _index_file(conn, path_id, ctx, row, MAX_VALUES-count, cancelled, progress)
                rows.append(item); count += item['rows']
            phase = 'verify'
            if progress: progress('Rot-XML: bygger søkeindekser og verifiserer')
            access._check(cancelled)
            conn.execute('CREATE INDEX metadata_file ON metadata_values(file,id)')
            conn.execute('CREATE INDEX metadata_path ON metadata_values(path_id,id)')
            conn.commit(); path_id.cache_clear()
            _validate_database(conn, rows)
        # Include absence/presence of every supported XML in the identity.
        if _source_files(ctx, cancelled, progress) != files:
            raise access.AccessError('Metadatafilene ble endret under klargjøring')
        ctx.checked(); access._check(cancelled)
        h = sha256()
        with stage.open('rb') as fp:
            for block in iter(lambda: fp.read(access.BLOCK), b''):
                access._check(cancelled); h.update(block)
        metrics = {'rows': count, 'bytes': stage.stat().st_size,
                   'source_bytes': sum(r.get('source_bytes',0) for r in rows),
                   'seconds': round(monotonic()-started,3), 'object_index': object_metrics}
        doc = {'model_id': MODEL, 'complete': True, 'job_uid': ctx.job_uid,
               'report_sha256': ctx.report.digest, 'arkivstruktur_sha256': ctx.source_sha256,
               'database': INDEX_DIR+'/'+db.name, 'database_sha256': h.hexdigest(),
               'database_bytes': metrics['bytes'], 'sources': rows, 'metrics': metrics,
               'document_fulltext': False, 'automatic_approval': False}
        with meta_stage.open('x',encoding='utf-8',newline='\n') as fp:
            json.dump(doc,fp,ensure_ascii=False,indent=2,allow_nan=False); fp.write('\n'); fp.flush(); os.fsync(fp.fileno())
        access._check(cancelled); ctx.checked()
        phase = 'publish'
        publish_atomic(stage, db, replace_existing=False)
        owned_db = True
        publish_atomic(meta_stage, manifest, replace_existing=False)
        owned_manifest = True
        index = open_metadata(ctx, INDEX_DIR+'/'+manifest.name, cancelled, progress)
        published = True
        return index, {**metrics, 'reused': False, 'relative': doc['database']}
    except access.AccessError as exc:
        if not getattr(exc, 'index_diagnostic', None):
            exc.index_diagnostic = failure(exc, phase)
        raise
    except (sqlite3.Error, SyntaxError, MemoryError, OSError) as exc:
        access._check(cancelled)
        diagnostic = failure(exc, phase)
        safe = access.AccessError('Rot-XML-indeks ikke fullført: '+diagnostic['code']+'; fase '+phase)
        safe.index_diagnostic = diagnostic
        raise safe from exc
    finally:
        discard_staging(stage); discard_staging(meta_stage)
        if not published:
            # Remove the new manifest before the database. If a permanently
            # locked manifest cannot be removed, leave its fully verified
            # database intact; readers still check identity and integrity.
            removed = not owned_manifest or discard_staging(manifest)
            if owned_db and removed:
                discard_staging(db)


def search_metadata(index, *, text='', file='', field='', exact=False, page=0, cancelled=None):
    if (not isinstance(text,str) or len(text)>512 or not isinstance(field,str) or len(field)>240
            or file not in ('',*ROOTS) or type(exact) is not bool or type(page) is not int or page<0):
        raise access.AccessError('Ugyldig metadatafilter')
    where=[]; args=[]
    if file: where.append('m.file=?'); args.append(file)
    if field.strip(): where.append('instr(dwm_fold(p.field),?)>0'); args.append(field.strip().casefold())
    if text:
        where.append('dwm_fold(m.value)=?' if exact else 'instr(dwm_fold(m.value),?)>0'); args.append(text.casefold())
    clause = ' FROM metadata_values m JOIN metadata_paths p ON m.path_id=p.id' + (' WHERE '+' AND '.join(where) if where else '')
    with _connection(index,cancelled) as conn:
        total=conn.execute('SELECT count(*)'+clause,args).fetchone()[0]
        pages=(total+PAGE-1)//PAGE; page=min(page,max(0,pages-1))
        rows=conn.execute('SELECT m.id,m.file,p.field,p.path,m.line,substr(m.value,1,4000),length(m.value)'+clause+' ORDER BY m.id LIMIT ? OFFSET ?',(*args,PAGE,page*PAGE)).fetchall()
    return {'total':total,'page':page,'pages':pages,'rows':[dict(zip(('id','file','field','path','line','value','value_length'),r)) for r in rows]}


def metadata_xml_ref(index, key):
    index.checked()
    ctx=index.context
    if ctx.source is None or ctx.source_root is None:
        raise access.AccessError('Ingen Source tilkoblet; bare lagret metadataindeks er tilgjengelig')
    ctx.source.checked(ctx.source_root)
    row=next((r for r in index.sources if r['key']==key and r['state']=='observed'),None)
    if row is None: raise access.AccessError('Valgt XML er ikke indeksert')
    from app.detail_viewer_v027_a48 import work_ref
    access._check_temp_location(ctx)
    return work_ref(ctx.source_root,row['relative'],row['sha256'],label='Lagret rot-XML-revisjon')


def prepare_current_metadata(selection, ctx, *, cancelled=None, progress=None):
    """On-demand build only for the same registered ordinary job and Source.

    In particular, a portable copy selected in an ordinary viewer is not a
    license to write an index to the operational Work directory.
    """
    ctx.checked()
    snapshot, rel, report_stamp, job_stamp = snapshot_for_job(selection, cancelled)
    if (snapshot.work != ctx.work or snapshot.job_uid != ctx.job_uid or rel != ctx.report.relative
            or report_stamp.digest != ctx.report.digest or job_stamp.digest != ctx.job.digest):
        raise access.AccessError('Gjeldende jobb eller rapport er endret. Åpne Innsyn på nytt.')
    xml, stamp = _source_stamp(snapshot, cancelled, progress)
    if (xml is None or stamp.digest != ctx.source_sha256 or ctx.source is None or
            xml.parent.resolve(strict=True) != ctx.source_root):
        raise access.AccessError('Klargjør bare fra jobbens registrerte Source, ikke en alternativ eller frakoblet kopi.')
    current = access.bind_source(ctx, xml, cancelled=cancelled, progress=progress)
    return prepare_metadata(current, cancelled=cancelled, progress=progress)


def bind_registered_source(ctx, *, cancelled=None, progress=None):
    """Explicit ordinary-job route; never invoked by preserved-copy opening."""
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    ctx.checked()
    try:
        xml = resolve_source_xml(ctx.work, 'arkivstruktur.xml')
        if xml is None:
            raise access.AccessError('Registrert Source er ikke tilgjengelig')
        return access.bind_source(ctx, Path(xml).absolute(), cancelled=cancelled, progress=progress), ''
    except (OSError,ValueError,RuntimeError) as exc:
        access._check(cancelled)
        return ctx, str(exc)
