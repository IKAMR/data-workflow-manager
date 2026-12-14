"""Read-only access to ONE preserved A5/A37 projection and its exact Work report.

This is a reader of the existing SQLite format, not another XML/test engine.
The operational cache policy is unchanged. A moved copy is bound by bytes,
not old absolute paths, inode or mtime. Never create a job, index, annotation
or report in preserved Work. An explicitly selected XML copy enables document
access; historical job.json paths are NOT used in a portable session.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from hashlib import sha256, new as hash_new
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile

from app import detail_viewer_v027_a48 as detail

MODEL = 'dwm.noark5.object-index.v027-a5'
PROJECTION = 'all-object-levels-v1'
INDEX_DIR = 'noark5_evidence/noark5_objects_v027_a5'
REPORT_DIR = 'noark5_reports/depot_validation'
INDEX_PATTERN = re.compile(INDEX_DIR + r'/[a-f0-9]{32}\.sqlite\Z')
REPORT_PATTERN = re.compile(REPORT_DIR + r'/[^/]+/depot_validation_report\.json\Z')
KINDS = ('arkiv', 'arkivdel', 'klassifikasjonssystem', 'klasse', 'mappe',
         'registrering', 'dokumentbeskrivelse', 'dokumentobjekt')
COLUMNS = ('id', 'parent_id', 'part_id', 'kind', 'xml_tag', 'xsi_type',
           'native_id', 'title', 'status', 'line', 'fields', 'search_blob')
MAX_PAGE = 250
from app.index_diagnostics_v030_a30 import SQLITE_MAX_ROWS

MAX_ROWS = SQLITE_MAX_ROWS
MAX_PARTS = 10_000
MAX_DEPTH = 128
MAX_JSON = 64 * 1024 * 1024
MAX_COPY = 1024 * 1024 * 1024
BLOCK = 1024 * 1024
TEXT_SUFFIXES = frozenset(('.txt', '.xml', '.json', '.csv', '.log', '.jsonl', '.ndjson', '.tsv'))
OFFICE_SUFFIXES = frozenset(('.docx', '.xlsx'))
BINARY_SUFFIXES = frozenset(('.pdf', '.png', '.jpg', '.jpeg', '.tif', '.tiff')) | OFFICE_SUFFIXES
SORTS = {'ordinal': 'o.id', 'kind': 'o.kind', 'title': 'dwm_fold(o.title)',
         'native': 'dwm_fold(o.native_id)',
         'status': "dwm_fold(COALESCE(NULLIF(o.status,''),json_extract(o.fields,'$.dokumentstatus'),''))",
         'line': 'o.line'}
FIELDS = ('all', 'native', 'case', 'registration', 'journalpost', 'title', 'file', 'status', 'type')
FIELD_SQL = {'case': "json_extract(o.fields,'$.mappeID')",
             'registration': "json_extract(o.fields,'$.registreringsID')",
             'journalpost': "json_extract(o.fields,'$.journalpostnummer')",
             'file': "json_extract(o.fields,'$.referanseDokumentfil')",
             'title': 'o.title', 'native': 'o.native_id',
             'status': "COALESCE(NULLIF(o.status,''),json_extract(o.fields,'$.dokumentstatus'),'')",
             'type': "COALESCE(NULLIF(o.xsi_type,''),o.xml_tag)"}
RESERVED = re.compile(r'(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[0-9¹²³]|LPT[0-9¹²³])(?:\..*)?\Z', re.I)


class AccessError(ValueError):
    pass


def _check(cancelled=None):
    if cancelled and cancelled():
        raise AccessError('Innsyn avbrutt; ingen endring av Work eller Source')


def _hash(value):
    return isinstance(value, str) and bool(detail.HEX.fullmatch(value))


def _component(value):
    return (isinstance(value, str) and value not in ('', '.', '..') and
            not any(ord(c) < 32 or c in '/\\:<>"|?*' for c in value) and
            not value.endswith(('.', ' ')) and not RESERVED.fullmatch(value.split('.',1)[0].rstrip(' ')))


def _signature(path):
    s = path.stat()
    return s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino, s.st_ctime_ns


def _root(path):
    p = Path(path)
    if detail.linked(p) or not p.is_dir():
        raise AccessError('Valgt rotmappe er utilgjengelig eller en lenke')
    return p.resolve(strict=True)


def _file(root, relative):
    root = _root(root)
    if not isinstance(relative, str) or len(relative) > 4096:
        raise AccessError('Ugyldig relativ filreferanse')
    p = root
    for piece in relative.split('/'):
        if not _component(piece):
            raise AccessError('Utrygg relativ filreferanse: ' + relative)
        p = p / piece
        if detail.linked(p):
            raise AccessError('Lenke/junction i valgt filreferanse')
    if not p.is_file() or not p.resolve(strict=True).is_relative_to(root):
        raise AccessError('Fil mangler i eksplisitt valgt rot: ' + relative)
    return p


def relative_selection(root, file):
    """Retain suffix checks, normalize only selected root (including Windows 8.3)."""
    root = _root(root)
    file = Path(file)
    if not file.is_absolute() or '..' in file.parts or detail.linked(file):
        raise AccessError('Velg en ordinær fil i Work')
    for parent in file.parents:
        if detail.linked(parent):
            raise AccessError('Lenke/junction i valgt filreferanse')
        if parent.resolve(strict=True) == root:
            rel = file.relative_to(parent).as_posix()
            _file(root, rel)
            return rel
    raise AccessError('Valgt fil ligger ikke i valgt Work')


@dataclass(frozen=True)
class FileStamp:
    relative: str
    digest: str
    signature: tuple

    def checked(self, root):
        path = _file(root, self.relative)
        if _signature(path) != self.signature:
            raise AccessError('Filgrunnlaget er endret; åpne innsyn på nytt: ' + self.relative)
        return path


def _read_json(root, relative, limit, cancelled=None):
    _check(cancelled)
    path = _file(root, relative)
    before = _signature(path)
    if before[0] > limit:
        raise AccessError('JSON-grunnlaget overskrider leserens grense: ' + relative)
    chunks=[]; size=0
    with path.open('rb') as source:
        while size <= limit:
            _check(cancelled)
            chunk=source.read(min(BLOCK,limit+1-size))
            if not chunk: break
            chunks.append(chunk); size+=len(chunk)
    raw=b''.join(chunks)
    _check(cancelled)
    if len(raw) > limit or len(raw) != before[0] or _signature(path) != before:
        raise AccessError('JSON-grunnlaget ble endret under lesing')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise AccessError('Duplisert JSON-nøkkel: ' + str(key))
            result[key] = value
        return result
    value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise AccessError('JSON-grunnlaget er ikke et objekt: ' + relative)
    _check(cancelled)
    return value, FileStamp(relative, sha256(raw).hexdigest(), before)


def _fingerprint(root, relative, cancelled=None, progress=None):
    from app.index_activity_v030_a32 import emit
    _check(cancelled)
    emit(progress,'hash',detail=Path(relative).name)
    _check(cancelled)
    path = _file(root, relative)
    before = _signature(path)
    from time import monotonic
    h = sha256(); size = 0; last = monotonic()
    emit(progress,'hash',done=0,total=before[0],unit='byte',detail=Path(relative).name)
    _check(cancelled)
    with path.open('rb') as source:
        while True:
            _check(cancelled)
            block = source.read(BLOCK)
            if not block: break
            _check(cancelled)
            h.update(block); size += len(block)
            if progress and (size % (32 * BLOCK) == 0 or monotonic()-last >= .5):
                emit(progress,'hash',done=size,total=before[0],unit='byte',detail=Path(relative).name)
                last=monotonic()
    _check(cancelled)
    if size != before[0] or _signature(path) != before:
        raise AccessError('Kilde ble endret under integritetskontroll: ' + relative)
    emit(progress,'hash',done=size,total=before[0],unit='byte',detail=Path(relative).name)
    _check(cancelled)
    return FileStamp(relative, h.hexdigest(), before)


def _no_sqlite_sidecars(path):
    for suffix in ('-wal', '-shm', '-journal'):
        candidate = path.with_name(path.name + suffix)
        if candidate.exists() or detail.linked(candidate):
            raise AccessError('Indeks har SQLite-sidefiler; bruk en avsluttet, konsistent kopi')


@dataclass(frozen=True)
class AccessContext:
    work: Path
    job_uid: str
    job_id: str
    job_name: str
    job: FileStamp
    report: FileStamp
    report_manifest: FileStamp
    index_manifest: FileStamp
    index: FileStamp
    source_sha256: str
    source_attested: bool
    row_count: int
    source_root: Path | None = None
    source: FileStamp | None = None

    def checked(self):
        for item in (self.job, self.report, self.report_manifest, self.index_manifest, self.index):
            item.checked(self.work)
        path = self.index.checked(self.work)
        _no_sqlite_sidecars(path)
        return path

    def report_ref(self):
        self.checked()
        _check_temp_location(self)
        return detail.work_ref(self.work, self.report.relative, self.report.digest,
                               label='Valgt lagret depotrapport')

    def xml_ref(self):
        self.checked()
        if self.source is None or self.source_root is None:
            raise AccessError('Ingen XML-kopi er valgt i denne innsynsøkten')
        self.source.checked(self.source_root)
        _check_temp_location(self)
        return detail.work_ref(self.source_root, self.source.relative, self.source.digest,
                               label='Eksplisitt valgt XML-kopi')

    @property
    def source_status(self):
        if self.source is None:
            return 'Ingen Source tilkoblet – kun lagret metadataindeks og depotrapport.'
        if not self.source_attested:
            return 'Ved tilkobling: XML samsvarte med indeks; historisk rapportbinding mangler. Dokumentåpning sperret.'
        return 'Ved tilkobling: XML samsvarte med rapportens og indeksens SHA-256. Dokumenter kontrolleres enkeltvis ved åpning.'


@contextmanager
def _connection(ctx, cancelled=None, progress=None):
    _check(cancelled)
    db = ctx.checked()
    # immutable avoids WAL/shm and locks/writes even on read-only mounts. We
    # explicitly reject sidecars and any change in the verified file signature.
    try:
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro&immutable=1', uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON')
            conn.execute('PRAGMA trusted_schema=OFF')
            conn.create_function('dwm_fold', 1, lambda value: str(value or '').casefold(), deterministic=True)
            if cancelled or progress:
                from app.index_activity_v030_a32 import sqlite_handler
                conn.set_progress_handler(sqlite_handler(cancelled,progress,'object_sql'), 2000)
            yield conn
    except sqlite3.Error as exc:
        _check(cancelled)
        raise AccessError('Kan ikke lese lagret objektindeks: ' + str(exc)) from exc
    ctx.checked()
    _check(cancelled)


def open_context(work, report_relative, index_manifest_relative, *, cancelled=None, progress=None):
    """Older Work pilot: explicit original report and exact A37 manifest.

    No newest-file choice, no automatic indexing, no live Source lookup.
    An intact manifest is a byte identity reference, not a trusted signature.
    """
    work = _root(work)
    if not isinstance(report_relative, str) or not REPORT_PATTERN.fullmatch(report_relative):
        raise AccessError('Velg depot_validation_report.json i Work/noark5_reports/depot_validation')
    if not isinstance(index_manifest_relative, str) or not index_manifest_relative.endswith('.json'):
        raise AccessError('Velg eksisterende A37-objektindeksmanifest (.json)')
    index_rel = index_manifest_relative[:-5] + '.sqlite'
    if not INDEX_PATTERN.fullmatch(index_rel):
        raise AccessError('Velg A37-manifest i Work/' + INDEX_DIR)
    job, job_stamp = _read_json(work, 'job.json', 2_000_000, cancelled)
    uid = job.get('job_uid')
    if job.get('file_type') != 'dwm-work-job' or not isinstance(uid, str) or not uid.strip():
        raise AccessError('Work mangler gyldig jobbidentitet')
    report, report_stamp = _read_json(work, report_relative, 32_000_000, cancelled)
    if report.get('report_type') != 'noark5_depot_validation':
        raise AccessError('Valgt fil er ikke en original DWM-depotrapport')
    artifact_rel = str(Path(report_relative).with_name('artifact_manifest.json').as_posix())
    artifact, artifact_stamp = _read_json(work, artifact_rel, 128_000, cancelled)
    if artifact.get('job_uid') != uid:
        raise AccessError('Rapportmanifest og Work har ulik jobbidentitet')
    meta, manifest_stamp = _read_json(work, index_manifest_relative, 128_000, cancelled)
    if (meta.get('model_id') != MODEL or meta.get('projection') != PROJECTION or
            meta.get('complete') is not True or meta.get('job_uid') != uid or
            meta.get('report_sha256') != report_stamp.digest or meta.get('index_relative_path') != index_rel or
            not _hash(meta.get('index_sha256')) or not _hash(meta.get('source_sha256')) or
            type(meta.get('row_count')) is not int or not 1 <= meta['row_count'] <= MAX_ROWS or
            type(meta.get('index_size')) is not int or meta['index_size'] <= 0):
        raise AccessError('Indeksmanifest er ufullstendig, inkompatibelt eller knyttet til annen jobb/rapport')
    source_sha = meta['source_sha256']
    validation = report.get('delivery_validation') or {}
    expected = validation.get('source_sha256') if isinstance(validation, dict) and validation.get('complete') is True else None
    expected = str(expected or '').lower()
    if expected and (not _hash(expected) or expected != source_sha):
        raise AccessError('Objektindeksen gjelder ikke rapportens XML-revisjon')
    attested = bool(expected and meta.get('source_binding') == 'work_sha256_verified'
                    and meta.get('expected_source_sha256') == expected)
    if meta.get('source_binding') not in ('work_sha256_verified', 'current_source_only') or (
            meta.get('source_binding') == 'work_sha256_verified' and not attested):
        raise AccessError('Motstridende historisk kildebinding i indeksmanifest')
    db = _file(work, index_rel)
    _no_sqlite_sidecars(db)
    if progress:
        progress('Verifiserer bevart SQLite-indeks mot lagret SHA-256…')
    stamp = _fingerprint(work, index_rel, cancelled, progress)
    if stamp.digest != meta['index_sha256'] or stamp.signature[0] != meta['index_size']:
        raise AccessError('Indeksbytes stemmer ikke med manifestet')
    # The original inode, timestamp and source_path are historical metadata,
    # intentionally NOT current-file requirements in this separate reader.
    info = job.get('job') or {}
    if not isinstance(info, dict):
        raise AccessError('Ugyldig jobbinformasjon')
    ctx = AccessContext(work, uid, str(artifact.get('job_id') or info.get('job_id') or ''),
                        str(info.get('name') or info.get('job_name') or ''), job_stamp, report_stamp,
                        artifact_stamp, manifest_stamp, stamp, source_sha, attested, meta['row_count'])
    from app.index_activity_v030_a32 import emit
    emit(progress,'object_sql')
    with _connection(ctx, cancelled, progress) as conn:
        schema = conn.execute("SELECT type,sql FROM sqlite_master WHERE name='objects'").fetchall()
        if len(schema) != 1 or schema[0][0] != 'table' or not str(schema[0][1]).lstrip().upper().startswith('CREATE TABLE'):
            raise AccessError('Objektindeksen mangler ordinær objekttabell')
        cols = tuple(row[1] for row in conn.execute('PRAGMA table_info(objects)'))
        if cols != COLUMNS:
            raise AccessError('Ukjent objekttabellformat')
        if conn.execute('PRAGMA quick_check(1)').fetchone() != ('ok',):
            raise AccessError('SQLite-integritetskontroll feilet')
        counts = dict(conn.execute('SELECT kind,count(*) FROM objects GROUP BY kind'))
        if (not counts or set(counts) - set(KINDS) or sum(counts.values()) != ctx.row_count
                or meta.get('counts_by_kind') != counts):
            raise AccessError('Indeksens objekttall stemmer ikke med manifestet')
        if conn.execute('SELECT 1 FROM objects WHERE id<=0 OR parent_id<0 OR parent_id>=id OR part_id<0 OR part_id>id LIMIT 1').fetchone():
            raise AccessError('Ugyldig objekt- eller foreldreidentitet i lagret indeks')
    return ctx


def bind_source(ctx, xml_file, *, cancelled=None, progress=None):
    """Only the file explicitly selected by the user; never job.json paths."""
    ctx.checked()
    xml = Path(xml_file)
    if xml.name.casefold() != 'arkivstruktur.xml' or detail.linked(xml) or not xml.is_absolute():
        raise AccessError('Velg arkivstruktur.xml fra autorisert lokal Source-kopi')
    root = _root(xml.parent)
    if root.is_relative_to(ctx.work) or ctx.work.is_relative_to(root):
        raise AccessError('Source og Work må være separate røtter i denne innsynspiloten')
    stamp = _fingerprint(root, xml.name, cancelled, progress)
    if stamp.digest != ctx.source_sha256:
        raise AccessError('Valgt XML har annen SHA-256 enn lagret objektindeks')
    ctx.checked()
    return replace(ctx, source_root=root, source=stamp)


def detach_source(ctx):
    return replace(ctx, source_root=None, source=None)


@dataclass(frozen=True)
class Search:
    text: str = ''
    field: str = 'all'
    exact: bool = False
    kind: str = ''
    part: int = 0
    scope: str = 'all'
    anchor: int = 0
    sort: str = 'ordinal'
    descending: bool = False
    page: int = 0
    size: int = 100


def _get(conn, ident):
    row = conn.execute('SELECT ' + ','.join(COLUMNS[:-1]) + ' FROM objects WHERE id=?', (ident,)).fetchone()
    if row is None:
        raise AccessError('Objektet finnes ikke i valgt indeks')
    obj = dict(zip(COLUMNS[:-1], row))
    if (not _valid_id(obj['id']) or not _valid_id(obj['parent_id'], zero=True)
            or not _valid_id(obj['part_id'], zero=True) or obj['kind'] not in KINDS
            or type(obj['line']) is not int or obj['line'] < 0
            or any(not isinstance(obj[key], str) for key in ('native_id','title','status','xml_tag','xsi_type'))):
        raise AccessError('Ugyldig lagret objektidentitet eller feltformat')
    if not isinstance(obj['fields'], str) or len(obj['fields']) > 2 * BLOCK:
        raise AccessError('Ugyldig eller for stort lagret objektfelt')
    obj['fields'] = json.loads(obj['fields'])
    if not isinstance(obj['fields'], dict):
        raise AccessError('Ugyldig objektmetadata')
    obj['status'] = obj['status'] or str(obj['fields'].get('dokumentstatus') or '')
    projection = obj['fields'].pop('_dwm_projection', {})
    if (not isinstance(projection, dict) or
            not _valid_id(projection.get('legacy_id',0),zero=True) or
            type(projection.get('reference_count',0)) is not int or projection.get('reference_count',0)<0 or
            type(projection.get('fields_truncated',False)) is not bool or
            any(not isinstance(v,str) for v in obj['fields'].values())):
        raise AccessError('Ugyldig objektprojeksjon')
    # Do not allow derived field metadata to replace identity columns.
    for key in ('legacy_id', 'reference_count', 'fields_truncated'):
        if key in projection:
            obj[key] = projection[key]
    return obj


def _valid_id(ident, *, zero=False):
    return type(ident) is int and (0 if zero else 1) <= ident <= MAX_ROWS


def parts(ctx, cancelled=None):
    with _connection(ctx, cancelled) as conn:
        rows = conn.execute("SELECT id,native_id,title FROM objects WHERE kind='arkivdel' ORDER BY id LIMIT ?", (MAX_PARTS+1,)).fetchall()
        if len(rows) > MAX_PARTS:
            raise AccessError('For mange arkivdeler for pilotens avgrensningsliste')
        return tuple({'id': i, 'native_id': native, 'title': title} for i, native, title in rows)


def search_page(ctx, spec=Search(), *, cancelled=None):
    if (not isinstance(spec, Search) or not isinstance(spec.text, str) or len(spec.text) > 240 or
            spec.field not in FIELDS or spec.kind not in ('', *KINDS) or spec.sort not in SORTS or
            spec.scope not in ('all', 'children', 'descendants') or not _valid_id(spec.anchor, zero=True) or
            not _valid_id(spec.part, zero=True) or type(spec.exact) is not bool or type(spec.descending) is not bool or
            type(spec.page) is not int or not 0 <= spec.page <= MAX_ROWS or type(spec.size) is not int or not 1 <= spec.size <= MAX_PAGE):
        raise AccessError('Ugyldig søk, omfang eller side')
    if spec.exact and spec.field == 'all':
        raise AccessError('Eksakt søk krever et valgt felt')
    with _connection(ctx, cancelled) as conn:
        where, params, cte, prefix = ['1=1'], [], '', []
        if spec.scope != 'all' and spec.anchor:
            _get(conn, spec.anchor)
        if spec.scope == 'children':
            where.append('o.parent_id=?'); params.append(spec.anchor)
        elif spec.scope == 'descendants' and spec.anchor:
            # Actual parent relationships; never approximate with title/systemID.
            # IDs increase down the A37 hierarchy; this also bounds corrupt cycles.
            cte = ('WITH RECURSIVE descendants(id) AS (SELECT id FROM objects WHERE parent_id=? '
                   'UNION ALL SELECT o.id FROM objects o JOIN descendants d ON o.parent_id=d.id WHERE o.id>d.id) ')
            prefix.append(spec.anchor); where.append('o.id IN (SELECT id FROM descendants)')
        if spec.part:
            part = _get(conn, spec.part)
            if part['kind'] != 'arkivdel':
                raise AccessError('Valgt arkivdel er ikke en arkivdel i indeksen')
            where.append('o.part_id=?'); params.append(spec.part)
        if spec.kind:
            where.append('o.kind=?'); params.append(spec.kind)
        if spec.text.strip():
            term = spec.text.strip()
            if spec.field == 'all':
                where.append('instr(o.search_blob,?)>0'); params.append(term.casefold())
            else:
                expr = FIELD_SQL[spec.field]
                if spec.exact:
                    where.append(f'{expr}=?'); params.append(term)
                else:
                    where.append(f'instr(dwm_fold({expr}),?)>0'); params.append(term.casefold())
        base = ' FROM objects o WHERE ' + ' AND '.join(where)
        args = (*prefix, *params)
        total = conn.execute(cte + 'SELECT count(*)' + base, args).fetchone()[0]
        pages = (total + spec.size - 1) // spec.size
        page = min(spec.page, max(0, pages-1))
        order = SORTS[spec.sort] + (' DESC' if spec.descending else ' ASC') + ',o.id ASC'
        ids = [row[0] for row in conn.execute(cte+'SELECT o.id'+base+' ORDER BY '+order+' LIMIT ? OFFSET ?', (*args, spec.size, page*spec.size))]
        rows = [_get(conn, ident) for ident in ids]
        if ids:
            children = dict(conn.execute('SELECT parent_id,count(*) FROM objects WHERE parent_id IN (' + ','.join('?' for _ in ids) + ') GROUP BY parent_id', ids))
            for row in rows:
                row['children'] = children.get(row['id'], 0)
        return {'rows': rows, 'total': total, 'page': page, 'pages': pages, 'row_count_all': ctx.row_count}


def object_detail(ctx, ident, *, cancelled=None):
    if not _valid_id(ident):
        raise AccessError('Velg et konkret indeksert objekt')
    with _connection(ctx, cancelled) as conn:
        obj = _get(conn, ident)
        ancestors, seen = [], {ident}
        parent = obj['parent_id']
        while parent:
            if not _valid_id(parent) or parent in seen or len(ancestors) >= MAX_DEPTH:
                raise AccessError('Ufullstendig eller syklisk hierarki')
            seen.add(parent)
            row = _get(conn, parent); ancestors.append(row); parent = row['parent_id']
        obj['ancestors'] = tuple(reversed(ancestors))
        obj['children'] = conn.execute('SELECT count(*) FROM objects WHERE parent_id=?', (ident,)).fetchone()[0]
        obj['id_is_unique'] = bool(obj['native_id'] and conn.execute('SELECT count(*) FROM objects WHERE native_id=?', (obj['native_id'],)).fetchone()[0] == 1)
        return obj


def object_history(ctx, obj, cancelled=None, *, related=False):
    """Only the exact legacy/A37 direct object target; never infer A50 membership."""
    ctx.checked()
    # Re-read the object by its ordinal; caller-provided content is not authority.
    obj = object_detail(ctx, obj['id'], cancelled=cancelled)
    rel = Path(ctx.report.relative).with_name('depot_annotations.json').as_posix()
    ledger = ctx.work / rel
    if not ledger.exists() and not detail.linked(ledger):
        return (), 'Ingen merknadsfil i denne Work-kopien.'
    store, _ = _read_json(ctx.work, rel, MAX_JSON, cancelled)
    if (store.get('schema_version') != 1 or store.get('report_sha256') != ctx.report.digest or
            store.get('report_file') != Path(ctx.report.relative).name or not isinstance(store.get('annotations'), list)):
        raise AccessError('Merknadsregisteret tilhører ikke valgt rapport')
    legacy = obj.get('legacy_id', 0)
    ordinal = legacy or obj['id']
    target_id = ('analysis-a5:' if legacy else 'analysis-a37:') + json.dumps(
        [ctx.source_sha256, ordinal, obj['kind']], ensure_ascii=False, separators=(',', ':'))
    targets = {target_id: 'Direkte'}
    if related:
        # Relate only exact recorded IDs in the same verified report projection.
        # No inferred collection membership or inherited decision.
        for ancestor in obj['ancestors']:
            old = ancestor.get('legacy_id',0)
            key=('analysis-a5:' if old else 'analysis-a37:')+json.dumps(
                [ctx.source_sha256,old or ancestor['id'],ancestor['kind']],ensure_ascii=False,separators=(',',':'))
            targets[key]='Overordnet · '+ancestor['kind']
            # Older and expanded projections can both be cited.
            targets['analysis-a37:'+json.dumps([ctx.source_sha256,ancestor['id'],ancestor['kind']],
                                                     ensure_ascii=False,separators=(',',':'))]='Overordnet · '+ancestor['kind']
        targets['analysis-a37:'+json.dumps([ctx.source_sha256,obj['id'],obj['kind']],
                                                 ensure_ascii=False,separators=(',',':'))]='Direkte'
    rows = []
    for record in store['annotations']:
        _check(cancelled)
        if not isinstance(record, dict):
            raise AccessError('Ugyldig merknad i lagret register')
        target = record.get('target') or {}
        if not isinstance(target, dict):
            raise AccessError('Ugyldig mål i merknadsregisteret')
        if (target.get('view_id') == 'analysis' and target.get('target_type') == 'noark5_object'
                and target.get('target_id') in targets):
            rows.append({**record,'insight_relation':targets[target['target_id']]} if related else record)
    ctx.checked()
    return tuple(rows), ('Direkte og eksakt overordnet A5/A37-historikk fra valgt rapport. Ingen automatisk statusarv; samlingsmerknader og øvrige registre må vurderes separat.'
                         if related else 'Direkte A5/A37-merknader for eksakt objekt. Samlings- og øvrig vurderingshistorikk er ikke sammenstilt i piloten.')


def _check_temp_location(ctx):
    base = Path(tempfile.gettempdir()).resolve(strict=True)
    if base.is_relative_to(ctx.work) or (ctx.source_root and base.is_relative_to(ctx.source_root)):
        raise AccessError('Lokal midlertidig mappe ligger i valgt Source/Work; innsynskopi sperret')
    return base


def _document_path(ctx, obj):
    if ctx.source is None or ctx.source_root is None:
        raise AccessError('Velg tilhørende XML-kopi før dokumentinnsyn; ingen fallback til historisk Source')
    if not ctx.source_attested:
        raise AccessError('Historisk XML-binding er ikke dokumentert i valgt rapport')
    ctx.source.checked(ctx.source_root)
    ref = obj['fields'].get('referanseDokumentfil')
    if obj['kind'] != 'dokumentobjekt' or obj.get('reference_count') != 1 or not isinstance(ref, str) or len(ref) > 2048:
        raise AccessError('Objektet mangler én entydig dokumentfilreferanse')
    if ref != ref.strip() or '[forkortet]' in ref:
        raise AccessError('Dokumentfilreferansen er avkortet eller utrygg')
    raw = ref.replace('\\', '/')
    while raw.startswith('./'):
        raw = raw[2:]
    pieces = raw.split('/')
    if len(pieces) < 2 or pieces[0].casefold() not in ('dokument', 'dokumenter') or not all(_component(p) for p in pieces):
        raise AccessError('Dokumentreferansen er ikke en sikker, relativ DOKUMENT/DOKUMENTER-sti')
    # Reuse A29/A37's exact document-scope contract, with additional portable
    # filename restrictions above. No recursive/basename/folder alias search.
    from app.document_scope_v027_a29 import document_root, reference_key
    if not reference_key(ref):
        raise AccessError('Dokumentreferansen er ikke en brukbar A29-referanse')
    folder = document_root(ctx.source_root)
    if folder.name.casefold() != pieces[0].casefold():
        raise AccessError('Dokumentmappen samsvarer ikke med referansen')
    rel = '/'.join((folder.name, *pieces[1:]))
    return _file(ctx.source_root, rel), rel


def _checksum(fields, size):
    algorithm = str(fields.get('sjekksumAlgoritme') or '').strip().casefold().replace('-', '')
    expected = str(fields.get('sjekksum') or '').strip().lower()
    if algorithm not in ('sha256', 'sha512') or not re.fullmatch('[a-f0-9]{' + str(64 if algorithm == 'sha256' else 128) + '}', expected):
        raise AccessError('Dokumentet mangler støttet, indeksert SHA-256/SHA-512; kopiåpning sperret')
    declared = str(fields.get('filstoerrelse') or '').strip()
    if declared and (not re.fullmatch(r'[0-9]{1,20}', declared) or int(declared) != size):
        raise AccessError('Filstørrelse samsvarer ikke med indeksert filstørrelse')
    return algorithm, expected


def document_info(ctx, ident):
    obj = object_detail(ctx, ident)
    ref = obj['fields'].get('referanseDokumentfil', '')
    result = {'reference': ref, 'available': False, 'size': None, 'status': '', 'supported': False, 'can_open': False}
    try:
        path, _ = _document_path(ctx, obj)
        size = path.stat().st_size
        supported = path.suffix.lower() in TEXT_SUFFIXES | BINARY_SUFFIXES
        result.update(available=True, size=size, supported=supported)
        if not supported:
            raise AccessError('Filen finnes, men filtypen støttes ikke av a52-kopiviseren')
        if size > MAX_COPY:
            raise AccessError('Filen finnes, men overskrider pilotens kopigrense på 1 GiB')
        _checksum(obj['fields'], size)
        result.update(can_open=True, status='Filen finnes i valgt Source-kopi; sjekksum kontrolleres ved åpning.')
    except (OSError, ValueError) as exc:
        result['status'] = str(exc)
    return result


def _signature_matches(suffix, first):
    if suffix == '.pdf':
        return first.startswith(b'%PDF-')
    if suffix == '.png':
        return first.startswith(b'\x89PNG\r\n\x1a\n')
    if suffix in ('.jpg', '.jpeg'):
        return first.startswith(b'\xff\xd8\xff')
    if suffix in ('.tif', '.tiff'):
        return first.startswith((b'II*\x00', b'MM\x00*'))
    if suffix in OFFICE_SUFFIXES:
        return first.startswith(b'PK\x03\x04')
    return suffix in TEXT_SUFFIXES


@dataclass
class DocumentCopy:
    folder: tempfile.TemporaryDirectory
    path: Path
    digest: str
    algorithm: str
    size: int
    attested: bool = True
    origin: Path | None = None

    def close(self):
        # Windows may keep an external viewer's handle open. Caller must close
        # the viewer first; never silently discard a failed cleanup.
        if self.path.exists():
            self.path.chmod(stat.S_IREAD | stat.S_IWRITE)
        self.folder.cleanup()


def prepare_document(ctx, ident, *, cancelled=None, progress=None):
    """Copy only the verified bytes, never open or change the original file.

    Strong SHA-256/SHA-512 checks are required for this pilot. The expected
    value is the first scalar checksum in the existing indexed object; this
    is a copy-integrity check, not a new Noark validity or authenticity claim.
    """
    obj = object_detail(ctx, ident, cancelled=cancelled)
    path, relative = _document_path(ctx, obj)
    suffix = path.suffix.lower()
    if suffix not in TEXT_SUFFIXES | BINARY_SUFFIXES:
        raise AccessError('Dokumenttypen er ikke støttet for sikker kopiåpning i a52')
    fields = obj['fields']
    if progress:
        progress('Kontrollerer valgt XML-kopi på nytt…')
    if _fingerprint(ctx.source_root, ctx.source.relative, cancelled, progress).digest != ctx.source_sha256:
        raise AccessError('XML-kopien er endret')
    before = _signature(path)
    if before[0] > MAX_COPY:
        raise AccessError('Dokumentet overskrider pilotens kopigrense på 1 GiB')
    algorithm, expected = _checksum(fields, before[0])
    from app.file_insight_v030_a20 import copy_document
    return copy_document(ctx, relative, algorithm, expected, signature=before,
                         cancelled=cancelled, progress=progress)


def locate(ctx, ident, *, size=100, cancelled=None):
    """Position the exact object in its direct sibling list (not by systemID)."""
    if not _valid_id(ident) or type(size) is not int or not 1 <= size <= MAX_PAGE:
        raise AccessError('Ugyldig objekt eller sidestørrelse')
    with _connection(ctx, cancelled) as conn:
        obj = _get(conn, ident)
        previous = conn.execute('SELECT count(*) FROM objects WHERE parent_id=? AND id<?', (obj['parent_id'], ident)).fetchone()[0]
        return Search(scope='children', anchor=obj['parent_id'], page=previous//size, size=size)


def index_choices(work, report_relative, *, cancelled=None, progress=None):
    """Bounded discovery ONLY in the selected Work's established index folder.

    These are candidate manifests, not verified indexes. The chosen one must
    still pass open_context; there is never a newest-index fallback.
    """
    work = _root(work)
    if not isinstance(report_relative, str) or not REPORT_PATTERN.fullmatch(report_relative):
        raise AccessError('Velg eksakt original depotrapport')
    job, _ = _read_json(work, 'job.json', 2_000_000, cancelled)
    _, report = _read_json(work, report_relative, 32_000_000, cancelled)
    folder = work
    for part in INDEX_DIR.split('/'):
        folder = folder/part
        if detail.linked(folder):
            raise AccessError('Objektindeksmappen går gjennom lenke/junction')
    if not folder.is_dir():
        return ()
    candidates = []
    for n, path in enumerate(folder.iterdir()):
        _check(cancelled)
        if n >= 1000:
            raise AccessError('For mange lagrede indeksfiler til pilotens oversikt; åpne fra ordinær Arkivstruktur eller bruk en avgrenset Work-kopi')
        if not re.fullmatch(r'[a-f0-9]{32}\.json',path.name) or detail.linked(path):
            continue
        rel = path.relative_to(work).as_posix()
        try:
            meta, _ = _read_json(work, rel, 128_000, cancelled)
        except (OSError, ValueError, UnicodeError):
            _check(cancelled)
            continue
        if (meta.get('model_id') == MODEL and meta.get('projection') == PROJECTION and
                meta.get('complete') is True and meta.get('job_uid') == job.get('job_uid') and
                meta.get('report_sha256') == report.digest and meta.get('index_relative_path') == rel[:-5]+'.sqlite' and
                type(meta.get('row_count')) is int and _hash(meta.get('index_sha256'))):
            candidates.append({'relative':rel,'rows':meta['row_count'],'sha256':meta['index_sha256']})
    return tuple(sorted(candidates,key=lambda row:row['relative']))
