"""Read-only, source-bound Noark 5 object index for Analyse (v0.2.7-a5).

Only an explicit user request reads the selected job's arkivstruktur.xml. A
complete SQLite projection is stored in Work, not in Source. Missing and
ambiguous object identities are never filled in from aggregate statistics.
The original depot report and the A4 annotation ledger remain authoritative.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
from typing import Any, Callable
import json
import os
import re
import sqlite3
import tempfile
from uuid import uuid4

MODEL = 'dwm.noark5.object-index.v027-a5'
INDEX_DIR = 'noark5_evidence/noark5_objects_v027_a5'
MAX_JOB_BYTES = 2_000_000
MAX_META_BYTES = 128_000
MAX_DEPTH = 128
from app.index_diagnostics_v030_a30 import SQLITE_MAX_ROWS, limit_error, failure, discard_staging
from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic

MAX_ROWS = SQLITE_MAX_ROWS
MAX_PAGE = 250
MAX_CACHED = 100
XSI_TYPE = '{http://www.w3.org/2001/XMLSchema-instance}type'
OBJECT_TAGS = {
    'arkiv': 'arkiv', 'arkivdel': 'arkivdel',
    'mappe': 'mappe', 'saksmappe': 'mappe',
    'registrering': 'registrering', 'journalpost': 'registrering',
    'basisregistrering': 'registrering',
}
# Extended projection is a new cache variant of the SAME reader. Old four-level
# caches and annotation ordinals stay readable, never reinterpreted as full.
EXPANDED_PROJECTION = 'all-object-levels-v1'
EXPANDED_TAGS = {**OBJECT_TAGS, **{k: k for k in (
    'klassifikasjonssystem', 'klasse', 'dokumentbeskrivelse', 'dokumentobjekt')}}
EXPANDED_PARENTS = {
    'arkiv': (None, 'arkiv'), 'arkivdel': ('arkiv',),
    'klassifikasjonssystem': ('arkivdel',),
    'klasse': ('klassifikasjonssystem', 'klasse'),
    'mappe': ('arkivdel', 'klasse', 'mappe'),
    'registrering': ('arkivdel', 'klasse', 'mappe'),
    'dokumentbeskrivelse': ('registrering',),
    # 3.1/4.0 also allow a direct document object under a registration.
    'dokumentobjekt': ('dokumentbeskrivelse', 'registrering'),
}
MAX_EXPANDED_FIELDS = 128


def _legacy_admissible(kind, parent):
    return bool(kind == 'arkiv' and (parent is None or parent == 'arkiv') or
                kind == 'arkivdel' and parent == 'arkiv' or
                kind == 'mappe' and parent in ('arkivdel', 'mappe') or
                kind == 'registrering' and parent in ('mappe', 'arkivdel'))


FIELDS = {
    'systemID', 'tittel', 'arkivstatus', 'arkivdelstatus', 'saksstatus',
    'journalstatus', 'mappeID', 'registreringsID', 'saksaar',
    'sakssekvensnummer', 'journalaar', 'journalsekvensnummer',
    'journalpostnummer', 'journalposttype', 'registreringstype',
    'opprettetDato', 'avsluttetDato', 'saksdato', 'journaldato',
    'registreringsdato', 'dokumentetsDato',
}


class ObjectIndexError(ValueError):
    """The projection is unavailable, incomplete or no longer source-bound."""


def _sha(path: Path) -> str:
    h = sha256()
    with path.open('rb') as inp:
        for block in iter(lambda: inp.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _root(snapshot: Any) -> tuple[Path, Path, str]:
    """Bind Analyse to one exact persisted Work job and its depot report.

    Older Qt job snapshots can omit job_uid even when job.json has it. Only
    recover that missing value from a matching, Work-owned report manifest;
    never reinterpret a non-empty but contradictory job_uid.
    """
    work = Path(snapshot.work)
    if work.is_symlink() or not work.is_dir():
        raise ObjectIndexError('Ugyldig eller frakoblet Work')
    work = work.resolve(strict=True)
    definition = work / 'job.json'
    if (definition.is_symlink() or not definition.is_file()
            or definition.stat().st_size > MAX_JOB_BYTES):
        raise ObjectIndexError('Work mangler sikker jobbdefinisjon')
    try:
        data = json.loads(definition.read_text(encoding='utf-8-sig'))
    except (ValueError, OSError, UnicodeError) as exc:
        raise ObjectIndexError('Uleselig Work-jobbdefinisjon') from exc
    if not isinstance(data, dict) or data.get('file_type') != 'dwm-work-job':
        raise ObjectIndexError('Work/job.json er ikke en støttet DWM-jobbdefinisjon')
    saved_uid = str(data.get('job_uid') or '').strip()
    if not saved_uid:
        raise ObjectIndexError('Work/job.json mangler varig jobbidentitet (job_uid)')
    supplied_uid = str(getattr(snapshot, 'job_uid', '') or '').strip()
    if supplied_uid and supplied_uid != saved_uid:
        raise ObjectIndexError(
            'Valgt Analyse-jobb og Work er knyttet til forskjellige jobbidentiteter '
            '(job_uid). Kontroller Work-mappen i jobblisten; ikke endre job.json manuelt.')
    report = Path(snapshot.report_path)
    if (report.is_symlink() or not report.is_file()
            or not report.resolve(strict=True).is_relative_to(work)):
        raise ObjectIndexError('Analyse mangler original depotrapport i valgt Work')
    # A populated uid is independently asserted against job.json above; a2's
    # find_report() also verifies the report manifest when one is available.
    if not supplied_uid:
        selected_id = str(getattr(snapshot, 'job_id', '') or '').strip()
        job_info = data.get('job') or {}
        if not isinstance(job_info, dict):
            raise ObjectIndexError('Work/job.json mangler jobbinformasjon')
        aliases = {str(job_info.get('job_id') or '')}
        recorded_aliases = data.get('job_list_aliases') or []
        if isinstance(recorded_aliases, list):
            aliases.update(a for a in recorded_aliases if isinstance(a, str))
        if not selected_id or selected_id not in aliases:
            raise ObjectIndexError(
                'Analyse mangler job_uid, og JOB-ID stemmer ikke med valgt Work. '
                'Kontroller jobblistens Work-kobling.')
        manifest = report.parent / 'artifact_manifest.json'
        if (manifest.is_symlink() or not manifest.is_file()
                or manifest.stat().st_size > MAX_META_BYTES):
            raise ObjectIndexError(
                'Analyse mangler job_uid, og depotrapporten har ikke et verifiserbart '
                'jobbmanifest. Kan ikke knytte rapport til Work uten sikker kilde.')
        try:
            report_identity = json.loads(manifest.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError, UnicodeError) as exc:
            raise ObjectIndexError('Kan ikke lese depotrapportens jobbmanifest') from exc
        if (not isinstance(report_identity, dict)
                or str(report_identity.get('job_uid') or '') != saved_uid
                or str(report_identity.get('job_id') or '') != selected_id):
            raise ObjectIndexError(
                'Rapportens jobbmanifest samsvarer ikke med valgt Analyse-jobb og Work. '
                'Velg riktig jobb eller tilhørende Work-område.')
    return work, report, saved_uid


def _source(snapshot: Any) -> Path:
    # Reuse the established *exact* Source selection from Guided KS; never
    # scan sibling jobs, historical drives or arbitrary user-picked XML files.
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    path = resolve_source_xml(snapshot.work, 'arkivstruktur.xml')
    if path is None or path.is_symlink() or not path.is_file():
        raise ObjectIndexError('arkivstruktur.xml finnes ikke i jobbens registrerte Source')
    return path.resolve(strict=True)


def _expected_source_sha(snapshot: Any) -> str:
    validation = (snapshot.report or {}).get('delivery_validation') or {}
    if (not isinstance(validation, dict) or validation.get('complete') is not True):
        return ''
    digest = str(validation.get('source_sha256') or '').lower()
    if not re.fullmatch(r'[a-f0-9]{64}', digest):
        return ''
    return digest


def _folder(work: Path) -> Path:
    base = work / 'noark5_evidence'
    for node in (base, base / 'noark5_objects_v027_a5'):
        if node.is_symlink() or (node.exists() and not node.is_dir()):
            raise ObjectIndexError('Utrygg objektindeksmappe i Work')
        node.mkdir(exist_ok=True)
    return base / 'noark5_objects_v027_a5'


def _local(tag: Any) -> str:
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def _signature(path: Path) -> tuple[int, int, int, int]:
    s = path.stat()
    return (s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino)


def _verify_manifest(snapshot: Any, meta: dict, *, db_digest: bool = False) -> Path:
    work, report, uid = _root(snapshot)
    if (not isinstance(meta, dict) or meta.get('model_id') != MODEL
            or meta.get('complete') is not True or meta.get('job_uid') != uid
            or meta.get('report_sha256') != _sha(report)):
        raise ObjectIndexError('Objektindeksen tilhører en annen rapportrevisjon')
    rel = meta.get('index_relative_path')
    if (not isinstance(rel, str) or not re.fullmatch(
            r'noark5_evidence/noark5_objects_v027_a5/[0-9a-f]{32}\.sqlite', rel)):
        raise ObjectIndexError('Ugyldig indeksreferanse')
    db = work / rel
    manifest_file = db.with_suffix('.json')
    folder = db.parent
    if ((work / 'noark5_evidence').is_symlink() or folder.is_symlink()
            or not db.resolve(strict=False).is_relative_to(work)
            or not manifest_file.resolve(strict=False).is_relative_to(work)
            or db.is_symlink() or manifest_file.is_symlink()
            or not db.is_file() or not manifest_file.is_file()
            or manifest_file.stat().st_size > MAX_META_BYTES):
        raise ObjectIndexError('Indeks eller manifest mangler / er utrygt')
    try:
        actual = json.loads(manifest_file.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ObjectIndexError('Uleselig indeksmanifest') from exc
    if actual != meta:
        raise ObjectIndexError('Indeksmanifestet ble endret etter innlasting')
    stat = db.stat()
    if (stat.st_size != meta.get('index_size')
            or stat.st_mtime_ns != meta.get('index_mtime_ns')):
        raise ObjectIndexError('Objektindeksfilen er endret etter indeksering')
    if db_digest and _sha(db) != meta.get('index_sha256'):
        raise ObjectIndexError('Objektindeksen har endret SHA-256')
    # Source may be disconnected. The complete, report-bound Work index is
    # still browseable, but it must never claim *current* source verification.
    return db


def _same_index_source(work, source, meta, signature):
    from noark5_workflow.core.portable_work_v032_a14 import location_for_work
    recorded = meta.get('source_path')
    if str(source) == recorded:
        return signature == meta.get('source_signature')
    location = location_for_work(work)
    if (not location or not location.enabled or not recorded
            or Path(location.live(recorded)) != Path(source)):
        return False
    # Do not consider differing path/device or copied file verified by name.
    # Require the existing XML SHA binding for a relocated index.
    return bool(meta.get('source_sha256') and _sha(Path(source)) == meta['source_sha256'])


def current_source_status(snapshot: Any, meta: dict) -> str:
    """Source status for display; never silently upgrade historical evidence."""
    _verify_manifest(snapshot, meta)
    try:
        source = _source(snapshot)
        if not _same_index_source(snapshot.work, source, meta, list(_signature(source))):
            return 'Kilde er endret eller flyttet etter indeksering'
    except (OSError, ValueError):
        return 'Original Source er frakoblet; viser bare lagret Work-indeks'
    return ('Kilde verifisert mot Work-evidens ved indeksering'
            if meta.get('source_binding') == 'work_sha256_verified'
            else 'Gjeldende Source lest; historisk SHA-256 er ikke dokumentert')


def find_cached_index(snapshot: Any, *, expanded: bool = False) -> dict | None:
    """Use a COMPLETE and unchanged cache; no XML or arbitrary disk traversal."""
    try:
        work, report, uid = _root(snapshot)
        folder = work / INDEX_DIR
        if folder.is_symlink() or not folder.is_dir():
            return None
        report_sha = _sha(report)
        try:
            source = _source(snapshot)
            source_path, sig = str(source), list(_signature(source))
        except (OSError, ValueError):
            source_path = sig = None
        candidates = sorted(folder.glob('*.json'), reverse=True)[:MAX_CACHED]
        for path in candidates:
            if (path.is_symlink() or path.stat().st_size > MAX_META_BYTES
                    or not re.fullmatch(r'[0-9a-f]{32}\.json', path.name)):
                continue
            try:
                doc = json.loads(path.read_text(encoding='utf-8'))
                if bool(doc.get('projection') == EXPANDED_PROJECTION) != expanded:
                    continue
                if (doc.get('job_uid') != uid or doc.get('report_sha256') != report_sha
                        or (source_path and not _same_index_source(work, source_path, doc, sig))):
                    continue
                _verify_manifest(snapshot, doc, db_digest=True)
                return doc
            except (OSError, ValueError, TypeError):
                continue
    except (OSError, ValueError):
        pass
    return None


class _HashingReader:
    def __init__(self, file):
        self.file = file
        self.sha = sha256()
        self.bytes = 0

    def read(self, size: int = -1) -> bytes:
        data = self.file.read(size)
        if data:
            self.sha.update(data)
            self.bytes += len(data)
        return data


def build_object_index(snapshot: Any, *,
                       cancelled: Callable[[], bool] | None = None,
                       progress: Callable[[int], None] | None = None,
                       reuse: bool = True, expanded: bool = False) -> dict:
    """Read all of one explicit Source XML and atomically publish derived Work data.

    Memory remains proportional to XML depth, not the number of objects. On
    cancellation, parse error or changed Source, no index manifest is published.
    """
    from lxml import etree

    work, report, uid = _root(snapshot)
    if cancelled and cancelled():
        raise ObjectIndexError('Indeksering avbrutt før start')
    if reuse:
        existing = find_cached_index(snapshot, expanded=expanded)
        if existing is not None:
            return existing
    source = _source(snapshot)
    expected = _expected_source_sha(snapshot)
    folder = _folder(work)
    report_sha = _sha(report)
    original = _signature(source)
    fd, temporary = tempfile.mkstemp(prefix='.a5-', suffix='.sqlite', dir=folder)
    os.close(fd)
    stage = Path(temporary)
    connection = None
    published_db = None
    counts: Counter[str] = Counter()
    ignored = Counter()
    frames: list[dict] = []
    active: list[dict] = []
    ordinal = 0
    # Track the legacy reader's ordinals alongside the full hierarchy. This
    # retains the exact old annotation target even when classes/documents
    # insert new rows ahead of it. It is not a second parse or a second ledger.
    legacy_active: list[dict] = []
    legacy_ordinal = 0
    tags = EXPANDED_TAGS if expanded else OBJECT_TAGS
    event_total = 0
    root_tag = ''
    try:
        connection = sqlite3.connect(stage)
        connection.execute('PRAGMA journal_mode=DELETE')
        connection.execute('PRAGMA synchronous=FULL')
        connection.execute('PRAGMA cache_size=-32768')
        connection.execute('PRAGMA temp_store=FILE')
        connection.execute('CREATE TABLE objects ('
                           'id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL, '
                           'part_id INTEGER NOT NULL, kind TEXT NOT NULL, xml_tag TEXT NOT NULL, '
                           'xsi_type TEXT NOT NULL, native_id TEXT NOT NULL, title TEXT NOT NULL, '
                           'status TEXT NOT NULL, line INTEGER NOT NULL, '
                           'fields TEXT NOT NULL, search_blob TEXT NOT NULL)')
        connection.execute('CREATE INDEX objects_by_parent ON objects(parent_id, id)')
        connection.execute('CREATE INDEX objects_by_part ON objects(part_id, id)')
        connection.execute('CREATE INDEX objects_by_native ON objects(native_id)')
        if expanded:
            from app.document_scope_v027_a29 import reference_key
            connection.execute('CREATE INDEX objects_by_kind ON objects(kind, id)')
            connection.execute('CREATE TABLE document_refs (object_id INTEGER PRIMARY KEY, ref_key TEXT NOT NULL)')
            connection.execute('CREATE INDEX document_refs_key ON document_refs(ref_key)')
        with source.open('rb') as inp:
            reader = _HashingReader(inp)
            try:
                stream = etree.iterparse(reader, events=('start', 'end'),
                                         resolve_entities=False, load_dtd=False,
                                         no_network=True, huge_tree=False)
                for event, element in stream:
                    event_total += 1
                    if event_total % 8192 == 0 and cancelled and cancelled():
                        raise ObjectIndexError('Indeksering avbrutt, ingen delvis indeks publisert')
                    name = _local(element.tag)
                    if event == 'start':
                        if not frames:
                            root_tag = name
                            # In Noark 5 3.1/4.0/5.0, arkivstruktur.xml is the
                            # FILE NAME; its XSD root ELEMENT is <arkiv>.
                            if root_tag != 'arkiv':
                                raise ObjectIndexError(
                                    'Ugyldig rotelement i arkivstruktur.xml: forventer '
                                    '<arkiv>, fant <' + root_tag + '>')
                        if len(frames) >= MAX_DEPTH:
                            raise limit_error(ObjectIndexError, 'objects', 'xml_depth', MAX_DEPTH, len(frames)+1, 'arkivstruktur.xml')
                        if frames:
                            frames[-1]['has_child'] = True
                        parent = active[-1] if active else None
                        kind = tags.get(name)
                        parent_kind = parent['kind'] if parent else None
                        admissible = ((parent_kind in EXPANDED_PARENTS.get(kind, ())
                                       and (not frames or frames[-1] is parent))
                                      if expanded else _legacy_admissible(kind, parent_kind))
                        if kind and not admissible:
                            ignored[name] += 1
                        frame = {'tag': name, 'kind': kind if admissible else None,
                                 'has_child': False}
                        if expanded:
                            legacy_kind = OBJECT_TAGS.get(name)
                            legacy_parent = legacy_active[-1]['legacy_kind'] if legacy_active else None
                            if _legacy_admissible(legacy_kind, legacy_parent):
                                legacy_ordinal += 1
                                frame.update(legacy_kind=legacy_kind, legacy_id=legacy_ordinal)
                                legacy_active.append(frame)
                        if admissible:
                            ordinal += 1
                            if ordinal > MAX_ROWS:
                                raise limit_error(ObjectIndexError, 'objects', 'sqlite_rows', MAX_ROWS, ordinal, 'arkivstruktur.xml')
                            typ = str(element.attrib.get(XSI_TYPE) or '')
                            if len(typ) > 250:
                                raise limit_error(ObjectIndexError, 'objects', 'object_type_chars', 250, len(typ), 'arkivstruktur.xml')
                            frame.update(id=ordinal,
                                         parent_id=parent['id'] if parent else 0,
                                         part_id=(ordinal if kind == 'arkivdel' else
                                                  parent['part_id'] if parent else 0),
                                         xsi_type=typ, fields={}, reference_count=0, fields_truncated=False,
                                         line=int(element.sourceline or 0))
                            active.append(frame)
                        frames.append(frame)
                    else:
                        if not frames or frames[-1]['tag'] != name:
                            raise ObjectIndexError('Uventet XML-avslutning')
                        frame = frames[-1]
                        owner = frames[-2] if len(frames) >= 2 else None
                        if owner and owner.get('kind') and not frame.get('kind'):
                            if expanded and name == 'referanseDokumentfil' and owner['kind'] == 'dokumentobjekt':
                                owner['reference_count'] += 1
                            if (((name in FIELDS and not expanded) or (expanded and not frame['has_child']))
                                    and name != '_dwm_projection' and name not in owner['fields']):
                                if not expanded or len(owner['fields']) < MAX_EXPANDED_FIELDS:
                                    raw = (element.text or '').strip()
                                    limit = 2048 if expanded and name == 'referanseDokumentfil' else 1000
                                    if len(raw) > limit:
                                        raw = raw[:limit] + ' [forkortet]'
                                    owner['fields'][name] = raw
                                else:
                                    owner['fields_truncated'] = True
                        if frame.get('kind'):
                            fields = frame['fields']
                            title = fields.get('tittel', '')
                            if expanded and not title:
                                title = fields.get('referanseDokumentfil', '') or fields.get('klasseID', '')
                            native = fields.get('systemID', '')
                            status = (fields.get('saksstatus') or fields.get('journalstatus')
                                      or fields.get('arkivdelstatus') or fields.get('arkivstatus') or '')
                            search = ' '.join((native, title, frame['tag'], frame['xsi_type'],
                                               *(fields.keys() if expanded else ()), *fields.values())).casefold()
                            if expanded:
                                fields['_dwm_projection'] = dict(
                                    legacy_id=frame.get('legacy_id', 0),
                                    reference_count=frame['reference_count'],
                                    fields_truncated=frame['fields_truncated'])
                            connection.execute('INSERT INTO objects VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                                               (frame['id'], frame['parent_id'], frame['part_id'],
                                                frame['kind'], frame['tag'], frame['xsi_type'], native,
                                                title, status, frame['line'],
                                                json.dumps(fields, ensure_ascii=False), search))
                            if expanded and frame['kind'] == 'dokumentobjekt' and frame['reference_count'] == 1:
                                key = reference_key(fields.get('referanseDokumentfil', ''))
                                if key:
                                    connection.execute('INSERT INTO document_refs VALUES (?,?)', (frame['id'], key))
                            counts[frame['kind']] += 1
                            active.pop()
                            completed = sum(counts.values())
                            if completed % 10000 == 0:
                                connection.commit()
                            if completed % 1000 == 0 and progress:
                                progress(completed)
                        if expanded and frame.get('legacy_kind'):
                            legacy_active.pop()
                        frames.pop()
                        element.clear()
                        parent_element = element.getparent()
                        if parent_element is not None:
                            while element.getprevious() is not None:
                                del parent_element[0]
                del stream
            except etree.XMLSyntaxError as exc:
                error = ObjectIndexError('Uleselig eller ufullstendig Source XML; fase objects')
                error.index_diagnostic = {'phase':'objects','code':'xml_parse','xml_type':'arkivstruktur.xml'}
                raise error from exc
            # Capture exact Source bytes, including trailing whitespace.
            for piece in iter(lambda: reader.read(1024 * 1024), b''):
                if cancelled and cancelled():
                    raise ObjectIndexError('Indeksering avbrutt etter XML-lesing')
            source_sha = reader.sha.hexdigest()
            if reader.bytes != original[0] or frames or active:
                raise ObjectIndexError('Ufullstendig Source XML; indeksen publiseres ikke')
        if _signature(source) != original:
            raise ObjectIndexError('Source XML endret seg under indeksering')
        if expected and source_sha != expected:
            raise ObjectIndexError('Source SHA-256 samsvarer ikke med lagret Work-evidens')
        if cancelled and cancelled():
            raise ObjectIndexError('Indeksering avbrutt før publisering')
        if _sha(report) != report_sha:
            raise ObjectIndexError('Depotrapporten endret seg under indeksering')
        connection.commit()
        if (connection.execute('PRAGMA quick_check(1)').fetchone() != ('ok',)
                or connection.execute('SELECT count(*) FROM objects').fetchone()[0] != sum(counts.values())):
            raise ObjectIndexError('Objektindeksens integritetskontroll feilet')
        if cancelled and cancelled():
            raise ObjectIndexError('Indeksering avbrutt før publisering')
        connection.close()
        connection = None
        db_digest = _sha(stage)
        key = uuid4().hex
        dest = folder / (key + '.sqlite')
        manifest = dest.with_suffix('.json')
        metadata = {
            'model_id': MODEL, 'complete': True, 'job_uid': uid,
            'report_sha256': report_sha,
            'index_relative_path': INDEX_DIR + '/' + dest.name,
            'index_sha256': db_digest,
            'index_size': stage.stat().st_size,
            'index_mtime_ns': stage.stat().st_mtime_ns,
            'source_path': str(source), 'source_sha256': source_sha,
            'source_signature': list(original),
            'source_binding': ('work_sha256_verified' if expected else 'current_source_only'),
            'expected_source_sha256': expected or None,
            'row_count': sum(counts.values()),
            'counts_by_kind': dict(sorted(counts.items())),
            'ignored_unanchored_elements': dict(sorted(ignored.items())),
            'automatic_approval': False,
            'note': 'Fullstendig strukturindeks, ikke en normativ Noark 5-godkjenning.',
        }
        if expanded:
            metadata['projection'] = EXPANDED_PROJECTION
        # Publish complete SQLite first, then its manifest. Never overwrite
        # a previous evidence version, test result or A4 review ledger.
        publish_atomic(stage, dest, replace_existing=False)
        published_db = dest
        fd, temp_manifest = tempfile.mkstemp(prefix='.a5-meta-', dir=folder)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as out:
                json.dump(metadata, out, ensure_ascii=False, indent=2)
                out.write('\n')
                out.flush()
                os.fsync(out.fileno())
            publish_atomic(Path(temp_manifest), manifest, replace_existing=False)
        finally:
            discard_staging(temp_manifest)
        if progress:
            progress(metadata['row_count'])
        return metadata
    except (sqlite3.Error, OSError, UnicodeError, MemoryError) as exc:
        diagnostic = failure(exc, 'objects')
        error = ObjectIndexError('Kan ikke bygge komplett objektindeks: '+diagnostic['code']+'; fase objects')
        error.index_diagnostic = diagnostic
        raise error from exc
    finally:
        if connection is not None:
            connection.close()
        discard_staging(stage)
        if published_db is not None and not published_db.with_suffix('.json').exists():
            discard_staging(published_db)


def _connection(snapshot: Any, meta: dict):
    from contextlib import closing
    db = _verify_manifest(snapshot, meta)
    conn = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    conn.execute('PRAGMA query_only=ON')
    return closing(conn)


def _get(conn: sqlite3.Connection, object_id: int) -> dict | None:
    row = conn.execute('SELECT id, parent_id, part_id, kind, xml_tag, xsi_type, '
                       'native_id, title, status, line, fields FROM objects WHERE id=?',
                       (object_id,)).fetchone()
    if row is None:
        return None
    obj = dict(zip(('id','parent_id','part_id','kind','xml_tag','xsi_type',
                    'native_id','title','status','line','fields'), row))
    obj['fields'] = json.loads(obj['fields'])
    projection = obj['fields'].pop('_dwm_projection', None)
    if isinstance(projection, dict):
        obj.update(projection)
    return obj


def object_details(snapshot: Any, meta: dict, object_id: int) -> dict:
    if type(object_id) is not int or object_id <= 0:
        raise ObjectIndexError('Velg et lagret Noark-objekt')
    try:
        with _connection(snapshot, meta) as conn:
            obj = _get(conn, object_id)
            if obj is None:
                raise ObjectIndexError('Valgt objekt finnes ikke i denne rapportindeksen')
            lineage = []
            n = obj['parent_id']
            while n:
                ancestor = _get(conn, n)
                if ancestor is None or len(lineage) >= MAX_DEPTH:
                    raise ObjectIndexError('Ufullstendig objekt-hierarki')
                lineage.append(ancestor)
                n = ancestor['parent_id']
            obj['ancestors'] = tuple(reversed(lineage))
            obj['children'] = conn.execute('SELECT count(*) FROM objects WHERE parent_id=?',
                                           (object_id,)).fetchone()[0]
            obj['id_is_unique'] = bool(obj['native_id'] and conn.execute(
                'SELECT count(*) FROM objects WHERE native_id=?',
                (obj['native_id'],)).fetchone()[0] == 1)
            return obj
    except sqlite3.Error as exc:
        raise ObjectIndexError('Kan ikke lese objektindeks') from exc


def object_page(snapshot: Any, meta: dict, *, parent_id: int | None = 0,
                page: int = 0, page_size: int = 100,
                search: str = '', kind: str = '', archive_part: str = '',
                repeated_reference: bool = False, native_id: str = "", source_line: int = 0) -> dict:
    """Read a bounded page of actual XML objects, never aggregate guesses."""
    expanded = isinstance(meta, dict) and meta.get('projection') == EXPANDED_PROJECTION
    if ((not isinstance(meta, dict)) or
            (repeated_reference and not expanded) or
            (parent_id is None and not expanded) or
            (parent_id is not None and (type(parent_id) is not int or parent_id < 0))
            or type(page) is not int or page < 0
            or type(page_size) is not int or not 1 <= page_size <= MAX_PAGE
            or kind not in ({''} | set((EXPANDED_TAGS if expanded else OBJECT_TAGS).values()))
            or not isinstance(search, str) or len(search) > 240
            or not isinstance(native_id,str) or len(native_id)>240
            or type(source_line) is not int or source_line<0
            or not isinstance(archive_part, str) or len(archive_part) > 1000):
        raise ObjectIndexError('Ugyldig side eller søkefilter')
    try:
        with _connection(snapshot, meta) as conn:
            if parent_id and _get(conn, parent_id) is None:
                raise ObjectIndexError('Valgt overordnet objekt finnes ikke')
            filters = ['1=1']
            args: list[Any] = []
            if parent_id is not None:
                filters.append('parent_id=?')
                args.append(parent_id)
            if archive_part:
                parts = conn.execute('SELECT id FROM objects WHERE kind=? AND native_id=? LIMIT 2',
                                     ('arkivdel', archive_part)).fetchall()
                if len(parts) != 1:
                    raise ObjectIndexError('Arkivdelen har ikke entydig system-ID i denne indeksen')
                filters.append('part_id=?')
                args.append(parts[0][0])
            if kind:
                filters.append('kind=?')
                args.append(kind)
            if repeated_reference:
                filters.append('id IN (SELECT object_id FROM document_refs WHERE ref_key IN '
                               '(SELECT ref_key FROM document_refs GROUP BY ref_key HAVING count(*) > 1))')
            if native_id:
                filters.append('native_id=?');args.append(native_id)
            if source_line:
                filters.append('line=?');args.append(source_line)
            if search.strip() and not native_id:
                filters.append('instr(search_blob, ?) > 0')
                args.append(search.strip().casefold())
            clause = ' AND '.join(filters)
            total = conn.execute('SELECT count(*) FROM objects WHERE '+clause, args).fetchone()[0]
            ids = [r[0] for r in conn.execute('SELECT id FROM objects WHERE '+clause+
                                            ' ORDER BY id LIMIT ? OFFSET ?',
                                            (*args, page_size, page * page_size))]
            rows = [_get(conn, n) for n in ids]
            if ids:
                placeholders = ','.join('?' for _ in ids)
                children = dict(conn.execute('SELECT parent_id,count(*) FROM objects WHERE parent_id IN ('+
                                             placeholders+') GROUP BY parent_id', ids))
                for row in rows:
                    row['children'] = children.get(row['id'], 0)
            return {'rows': rows, 'total': total, 'page': page,
                    'pages': (total + page_size - 1) // page_size,
                    'complete': True, 'row_count_all': meta['row_count']}
    except sqlite3.Error as exc:
        raise ObjectIndexError('Kan ikke lese sidevis objektregister') from exc


def _object_target(meta: dict, obj: dict) -> str:
    # Exact observed ordinal is only stable within the SHA-verified source.
    legacy = (obj.get('legacy_id', 0) if meta.get('projection') == EXPANDED_PROJECTION
              else obj['id'])
    prefix, ordinal = ('analysis-a5:', legacy) if legacy else ('analysis-a37:', obj['id'])
    return prefix + json.dumps(
        [str(meta['source_sha256']), int(ordinal), str(obj['kind'])],
        ensure_ascii=False, separators=(',', ':'))


def object_comments(snapshot: Any, meta: dict, object_id: int) -> tuple[dict, ...]:
    from noark5_workflow.analysis.depot_annotations import list_depot_annotations
    obj = object_details(snapshot, meta, object_id)
    return tuple(list_depot_annotations(
        snapshot.report_path, view_id='analysis', target_type='noark5_object',
        target_id=_object_target(meta, obj)))


def save_object_comment(snapshot: Any, meta: dict, object_id: int, *,
                        text: str, kind: str, user: Any) -> dict:
    """Append to the existing A4/depot_annotations.json, no second ledger."""
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation
    if kind not in ('note', 'deviation', 'question', 'follow_up'):
        raise ObjectIndexError('Ukjent kommentartype')
    obj = object_details(snapshot, meta, object_id)
    _root(snapshot)  # report and job scope rechecked
    report = Path(snapshot.report_path)
    if report.with_name('depot_annotations.json').is_symlink():
        raise ObjectIndexError('Kommentarregisteret kan ikke være en symbolsk lenke')
    return record_depot_annotation(
        report, annotation_type=kind, text=text, user=user,
        view_id='analysis', target_type='noark5_object',
        target_id=_object_target(meta, obj),
        target_label=f"{obj['kind']} / {obj['native_id'] or 'uten systemID'} / XML-linje {obj['line']}")


def linked_delivery_findings(snapshot: Any, meta: dict, object_id: int) -> dict:
    """Only exact, unique systemID and verified same-source delivery evidence."""
    obj = object_details(snapshot, meta, object_id)
    if not (getattr(snapshot, 'findings_complete', False)
            and meta.get('source_binding') == 'work_sha256_verified'
            and obj['id_is_unique']):
        return {'complete': False, 'rows': (),
                'note': 'Funn kan ikke knyttes sikkert til objektet (kilde/ID/dekning).'}
    native = obj['native_id']
    part = next((x['native_id'] for x in (obj, *reversed(obj['ancestors']))
                 if x['kind'] == 'arkivdel'), '')
    rows = tuple(f for f in snapshot.findings
                 if str(f.get('object_id') or '') == native
                 and (not f.get('archive_part_id') or f.get('archive_part_id') == part))
    return {'complete': True, 'rows': rows,
            'note': 'Bare identitetsmatchende DWM-avleveringsfunn (ikke alle testmotorer).'}
