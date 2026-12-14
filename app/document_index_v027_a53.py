"""Opt-in, checkpointed document full-text index for an ordinary Work job.

A separate derived SQLite/FTS5 cache, not a control, result or approval. The
identity includes the exact A52 report/XML/object projection and a bounded
physical-document inventory. Completed file transactions survive interruption.
No writes to Source. No document OCR, execution or network services.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from hashlib import sha256
import json
import errno
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
from time import monotonic, sleep

from app import portable_insight_v027_a52 as access
from app import insight_preparation_v027_a52 as prep
from app import document_text_v027_a53 as extractor
from app.index_policy_v027_a54 import DEFAULT, Limits
from app.document_scope_v027_a29 import document_root, linked, reference_key

MODEL = 'dwm.noark5.document-text.v027-a53.v1'
INDEX_DIR = 'noark5_evidence/insight_document_text_v027_a53'
MAX_ENTRIES = 500_000
MAX_DEPTH = 64
PAGE = 50
MIN_FREE = 64 * 1024 * 1024
TERMINAL = frozenset(('indexed','limited','empty','unsupported','protected','too_large','error','timeout','blocked'))
TEXT_STATES = frozenset(('indexed','limited'))
RESULT_STATES = TERMINAL - {'blocked','timeout'}
READ_ERROR_PREFIX = 'Dokumentlesefeil: '
READ_RETRY_DELAYS = (.2, .5)
MAX_CONSECUTIVE_READ_FAILURES = 3


class DocumentReadFailure(Exception):
    """Only known access/share failures raised by source-file open or read."""
    def __init__(self, exc, phase):
        self.record = dict(category='source_access', phase=phase, errno=exc.errno,
                           winerror=getattr(exc,'winerror',None),
                           message=str(exc.strerror or type(exc).__name__)[:160],
                           utc=_utc())
        super().__init__(self.record['message'])


def _source_io(phase, action):
    try:
        return action()
    except OSError as exc:
        win = getattr(exc,'winerror',None)
        if (win in (5,32,33) if win is not None else
                isinstance(exc,PermissionError) or exc.errno in (errno.EACCES,errno.EPERM,errno.EBUSY)):
            raise DocumentReadFailure(exc,phase) from exc
        raise


def _verify_document(ctx, entry):
    root = _source(ctx)
    path = access._file(root,entry.relative)
    if access._signature(path) != entry.signature:
        raise IndexError('Dokumentinventaret er endret: '+entry.relative)
    return path


def _verify_read_failure(ctx, entry):
    # Never downgrade a root, directory, missing-file, stat or binding failure.
    path = _verify_document(ctx,entry)
    with os.scandir(path.parent) as children:
        next(children,None)
    return path


def is_read_error(status, digest, detail):
    if status != 'error' or digest != '' or not isinstance(detail,str) or not detail.startswith(READ_ERROR_PREFIX):
        return False
    try:
        value=json.loads(detail[len(READ_ERROR_PREFIX):])
        return (isinstance(value,dict) and value.get('category')=='source_access'
                and value.get('phase') in ('open','read')
                and value.get('attempts')==1+len(READ_RETRY_DELAYS))
    except (ValueError,TypeError):
        return False


def _extract_retry(extract, ctx, entry, cancelled, heartbeat, retry_notice, streak):
    attempts=[]
    for index in range(1+len(READ_RETRY_DELAYS)):
        _check(cancelled)
        try:
            return extract(ctx,entry,cancelled,heartbeat),attempts,0
        except DocumentReadFailure as exc:
            _check(cancelled)
            _verify_read_failure(ctx,entry)
            record=dict(exc.record,attempt=index+1)
            attempts.append(record)
            retry_notice(index+1)
            if index < len(READ_RETRY_DELAYS):
                deadline=monotonic()+READ_RETRY_DELAYS[index]
                while monotonic()<deadline:
                    _check(cancelled); heartbeat()
                    sleep(max(0,min(.05,deadline-monotonic())))
                continue
            if streak+1>=MAX_CONSECUTIVE_READ_FAILURES:
                raise IndexError('Gjentatte dokumentlesefeil – kontrollert stopp; kontroller Source/tilgang før fortsettelse: '
                                 +entry.relative+' – '+record['phase']+' – errno '+str(record['errno'])+
                                 ', WinError '+str(record['winerror'])+': '+record['message']) from exc
            detail=READ_ERROR_PREFIX+_json(dict(record,attempts=len(attempts)))
            return ('error','','',detail),attempts,streak+1



class IndexError(ValueError):
    pass


class Paused(IndexError):
    pass


def _check(cancelled=None):
    if cancelled and cancelled():
        raise Paused('Indeksering avbrutt; fullførte dokumenter er beholdt')


def _utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


@dataclass(frozen=True)
class Entry:
    relative: str
    signature: tuple[int, ...]
    blocked: str = ''

    @property
    def size(self):
        return self.signature[0] if self.signature else 0


@dataclass(frozen=True)
class Plan:
    context: access.AccessContext
    entries: tuple[Entry, ...]
    binding: str
    key: str
    limits: Limits | None = None

    @property
    def relative(self):
        return INDEX_DIR + '/' + self.key + '.sqlite'


def _source(ctx):
    ctx.checked()
    if not ctx.source_attested or ctx.source is None or ctx.source_root is None:
        raise IndexError('Dokumentindeksering krever registrert Source og rapportbundet arkivstruktur.xml')
    ctx.source.checked(ctx.source_root)
    root = access._root(ctx.source_root)
    if root.is_relative_to(ctx.work) or ctx.work.is_relative_to(root):
        raise IndexError('Source og Work må være separate områder')
    return root


def _directory_identity(path):
    """Independent no-follow identity for the directory, not a file stamp."""
    if linked(path):
        raise IndexError('Lenke/junction i dokumentmappe: ' + str(path))
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode)
            or getattr(info, 'st_reparse_tag', 0) in (0xA0000003, 0xA000000C)):
        raise IndexError('Dokumentmappe er ikke en ordinær mappe: ' + str(path))
    return info.st_dev, info.st_ino


def _same_directory(left, right):
    """Only accept an alias with a known, matching physical identity."""
    a, b = _directory_identity(left), _directory_identity(right)
    return bool(a[1] and b[1] and a == b)


def _inventory_directory(root, path):
    """Check each component, and resolve aliases without widening Source.

    Windows drive/UNC aliases can differ between two resolve() calls.
    A different spelling alone is not a directory mutation; require the
    resolved ancestor to be the same physical root and each suffix component
    to denote the same directory. Never accept a link or junction as an alias.
    """
    if not path.is_relative_to(root):
        raise IndexError('Dokumentmappe ligger utenfor valgt Source: ' + str(path))
    relative = path.relative_to(root)
    current = root
    identity = _directory_identity(current)
    for component in relative.parts:
        if not access._component(component):
            raise IndexError('Utrygg dokumentmappesti: ' + str(relative))
        current = current / component
        identity = _directory_identity(current)
    resolved = path.resolve(strict=True)
    if resolved != path:
        ancestor = resolved
        for _ in relative.parts:
            ancestor = ancestor.parent
        if not _same_directory(root, ancestor):
            raise IndexError('Oppløst dokumentmappesti ligger utenfor valgt Source: ' + relative.as_posix())
        # Verify each level as well as the root. Do not use a basename guess
        # or an inode comparison against an arbitrary unrelated directory.
        original = path
        actual = resolved
        for _ in relative.parts:
            if not _same_directory(original, actual):
                raise IndexError('Dokumentmappesti kan ikke knyttes entydig til Source: ' + relative.as_posix())
            original, actual = original.parent, actual.parent
    return identity


def _inventory_child(root, base, child, depth, limits):
    # Build from the checked parent, not DirEntry.path (which can be an
    # alternate spelling). Never follow an unsafe name or a linked child.
    if not child.name or child.name in ('.', '..') or '/' in child.name or (os.name == 'nt' and '\\' in child.name):
        raise IndexError('Ugyldig navn fra dokumentinventaret')
    path = base / child.name
    rel = path.relative_to(root).as_posix()
    if linked(path) or len(rel) > 4096 or not access._component(child.name):
        return path, Entry(rel, (), 'Lenke/junction eller utrygg sti; ikke fulgt')
    if child.is_dir(follow_symlinks=False):
        if depth >= (limits.depth if limits else MAX_DEPTH):
            return path, Entry(rel, (), 'Mappedybde overskrider pilotgrense; ikke fulgt')
        return path, None
    if child.is_file(follow_symlinks=False):
        return path, Entry(rel, access._signature(path))
    return path, Entry(rel, (), 'Ikke ordinær fil; ikke lest')


def _signature_fields(before, after):
    labels = ('størrelse', 'mtime', 'volum-ID', 'fil-ID', 'ctime')
    return ', '.join(label for label, old, new in zip(labels, before, after) if old != new) or 'ukjent'


def _repeat_directory(root, base, depth, limits, snapshot, identity, cancelled, progress=None):
    """A single bounded second enumeration, only for early estimates.

    The raw directory stat tuple can be unstable (e.g. on Windows volumes).
    Do not discard actual file signatures or membership. A directory with
    uncertain identity, added/removed child, or changed file stamp fails closed.
    """
    rel = base.relative_to(root).as_posix()
    if _inventory_directory(root, base) != identity or not identity[1]:
        raise IndexError('Dokumentmappens fysiske identitet er endret eller ukjent: ' + rel)
    _check(cancelled)
    remaining = dict(snapshot)
    with os.scandir(base) as children:
        for number, child in enumerate(children, 1):
            _check(cancelled)
            path, entry = _inventory_child(root, base, child, depth, limits)
            key = path.relative_to(root).as_posix()
            if key not in remaining or remaining.pop(key) != entry:
                raise IndexError('Dokumentinventar endret ved ny kontroll: ' + rel)
            if progress and number % 500 == 0:
                progress(f'Kontrollerer mappe på nytt: {rel} · {number:,} av {len(snapshot):,} oppføringer')
    _check(cancelled)
    if remaining:
        raise IndexError('Dokumentinventar endret ved ny kontroll: ' + rel)
    if _inventory_directory(root, base) != identity:
        raise IndexError('Dokumentmappens fysiske identitet er endret: ' + rel)


def scan_inventory(root, *, limits=None, cancelled=None, progress=None, observe=None, measure=None, notice=None):
    """Read physical file names and signatures only, under one explicit folder.

    The inventory is never a PRONOM or Noark count. Blocked links/directories
    are listed as excluded entries; their contents are not counted or read.
    A changed inventory gets a new revision, not a reset of an older index.
    For an early estimate only, verify unstable directory stamps by bounded
    re-enumeration; such observations are not eligible for manual cache reuse.
    Actual index planning retains its independent file fingerprints.
    """
    from app.index_activity_v030_a32 import emit
    emit(progress,'inventory')
    _check(cancelled)
    root = access._root(root)
    folder = document_root(root)
    if not access._component(folder.name):
        raise IndexError('Utrygg dokumentmappe')
    # document_root resolves its input independently. Keep one lexical anchor
    # for all relative file names, including on mapped drives.
    if folder.parent != root:
        anchored = root / folder.name
        if not _same_directory(root, folder.parent) or not _same_directory(anchored, folder):
            raise IndexError('Dokumentmappen kunne ikke knyttes til valgt Source')
        folder = anchored
    entries = []
    stack = [(folder, 0)]
    visited = files = file_bytes = 0
    last_measure = last_progress = monotonic()
    unstable = 0
    unstable_fields = set()
    while stack:
        _check(cancelled)
        base, depth = stack.pop()
        relative = base.relative_to(root).as_posix()
        identity = _inventory_directory(root, base)
        before = access._signature(base) if observe else None
        snapshot = {} if observe else None
        # Delay proof publication until the complete directory was checked.
        with os.scandir(base) as children:
            for child in children:
                _check(cancelled)
                visited += 1
                if visited > (limits.entries if limits else MAX_ENTRIES):
                    raise IndexError('Dokumentinventaret overskrider valgt oppføringsgrense')
                path, entry = _inventory_child(root, base, child, depth, limits)
                rel = path.relative_to(root).as_posix()
                if snapshot is not None:
                    if rel in snapshot:
                        raise IndexError('Tvetydig dokumentsti i mappe: ' + relative)
                    snapshot[rel] = entry
                if entry is None:
                    stack.append((path, depth+1))
                else:
                    entries.append(entry)
                    if not entry.blocked:
                        files += 1
                        file_bytes += entry.size
                if progress and (visited % 500 == 0 or monotonic()-last_progress>=.5):
                    emit(progress,'inventory',done=visited,unit='oppføringer')
                    last_progress=monotonic()
                if measure and monotonic() - last_measure >= .20:
                    measure(files, file_bytes, visited)
                    last_measure = monotonic()
        if observe:
            _check(cancelled)
            if _inventory_directory(root, base) != identity:
                raise IndexError('Dokumentmappens fysiske identitet er endret: ' + relative)
            after = access._signature(base)
            if after != before:
                fields = _signature_fields(before, after)
                if progress:
                    progress('Kontrollerer ustabil mappesignatur på nytt: ' + relative + ' (' + fields + ')')
                try:
                    _repeat_directory(root, base, depth, limits, snapshot, identity, cancelled, progress=progress)
                except (OSError, ValueError, RuntimeError) as exc:
                    _check(cancelled)
                    raise IndexError(str(exc) + ' (endret mappesignatur: ' + fields + ')') from exc
                # A fresh, matching physical inventory is a valid estimate,
                # not a reusable proof or permission to write an index.
                unstable += 1
                unstable_fields.update(fields.split(', '))
                observe(relative, None)
            else:
                observe(relative, before)
            for rel, entry in snapshot.items():
                _check(cancelled)
                if entry is not None:
                    observe(rel, None if entry.blocked else entry.signature)
    if measure: measure(files, file_bytes, visited)
    _check(cancelled)
    emit(progress,'inventory',done=visited,unit='oppføringer')
    emit(progress,'inventory_hash',done=0,total=len(entries),unit='oppføringer')
    entries.sort(key=lambda e: (e.relative.casefold(), e.relative))
    seen = set(); h = sha256()
    for n,entry in enumerate(entries,1):
        _check(cancelled)
        if n % 500 == 0: emit(progress,'inventory_hash',done=n,total=len(entries),unit='oppføringer')
        key = entry.relative.casefold() if os.name == 'nt' else entry.relative
        if key in seen:
            raise IndexError('Tvetydige dokumentstier i inventaret')
        seen.add(key)
        h.update((_json((entry.relative,entry.signature,entry.blocked))+'\n').encode('utf-8'))
    if unstable and notice:
        notice(f'{unstable} mappe(r) med ustabil signatur ({", ".join(sorted(unstable_fields))}), '
               'likt filinventar ved ny kontroll. Ferskt anslag; dokumentgrunnlaget kan ikke gjenbrukes automatisk.')
    emit(progress,'inventory_hash',done=len(entries),total=len(entries),unit='oppføringer')
    _check(cancelled)
    return tuple(entries), folder, h.hexdigest()


def make_plan(ctx, *, limits=None, cancelled=None, progress=None):
    if limits is not None and not isinstance(limits, Limits):
        raise IndexError('Ugyldig ressursgrense')
    # None and an explicit default are the same effective policy. Preserve the
    # original A53 key (used by ordinary execution), not a new schema/version.
    if limits == DEFAULT:
        limits = None
    root = _source(ctx)
    entries, folder, inventory_hash = scan_inventory(root, limits=limits, cancelled=cancelled, progress=progress)
    binding_doc = {'model_id':MODEL,'job_uid':ctx.job_uid,'report_sha256':ctx.report.digest,
                     'report_relative':ctx.report.relative,'xml_sha256':ctx.source_sha256,
                     'object_index_sha256':ctx.index.digest,'inventory_sha256':inventory_hash,
                     'source_root':str(root),'document_folder':folder.name,'entries':len(entries),
                     'policy':{'file_bytes':extractor.MAX_FILE_BYTES,'text_chars':extractor.MAX_TEXT,
                               'pdf_pages':extractor.MAX_PDF_PAGES,'timeout':extractor.TIMEOUT_SECONDS,
                               'worker_rss':extractor.MAX_WORKER_RSS,'suffixes':sorted(extractor.SUPPORTED)}}
    if limits is not None:
        binding_doc['policy'].update(limits.as_dict())
        binding_doc['policy']['configured_policy'] = 'a54-v1'
    binding = _json(binding_doc)
    _source(ctx)
    plan = Plan(ctx, entries, binding, sha256(binding.encode('utf-8')).hexdigest(), limits)
    if limits is None:
        # A previously explicit DEFAULT produced a second, deterministic key.
        # Only consider that exact serialization, never a newest-file guess.
        # The normal status/run validators still require the entire binding,
        # inventory, SQLite integrity and FTS/file correspondence.
        alternate = json.loads(binding)
        alternate['policy'].update(DEFAULT.as_dict())
        alternate['policy']['configured_policy'] = 'a54-v1'
        # Do not equate genuinely different legacy extractor defaults.
        if any(binding_doc['policy'].get(k) != DEFAULT.as_dict()[k]
               for k in binding_doc['policy'] if k in DEFAULT.as_dict()):
            return plan
        legacy_binding = _json(alternate)
        legacy = replace(plan, binding=legacy_binding,
                         key=sha256(legacy_binding.encode('utf-8')).hexdigest(), limits=DEFAULT)
        old_path, current_path = _path(legacy), _path(plan)
        if old_path is not None and old_path.exists():
            if current_path is not None and current_path.exists():
                raise IndexError('To dokumentindekser med likeverdig standardpolicy; avklar kontrollpunkt før start')
            return legacy
    return plan


def _assert_plan(plan):
    _source(plan.context)
    if sha256(plan.binding.encode('utf-8')).hexdigest() != plan.key:
        raise IndexError('Ugyldig indeksidentitet')


def _path(plan, create=False):
    _assert_plan(plan)
    folder = prep._folder(plan.context.work, INDEX_DIR, create=create)
    if folder is None:
        return None
    path = folder/(plan.key+'.sqlite')
    if linked(path) or (path.exists() and not path.is_file()):
        raise IndexError('Utrygg dokumentindeks')
    return path


@contextmanager
def _lock(folder):
    """One writer per Work, released by OS on crash or normal close."""
    path = folder/'writer.lock'
    if linked(path) or (path.exists() and not path.is_file()):
        raise IndexError('Utrygg indekslås')
    with path.open('a+b') as fp:
        if fp.tell() == 0:
            fp.write(b'\0'); fp.flush()
        fp.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fp.fileno(), fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise IndexError('Dokumentindeksering pågår allerede i dette Work') from exc
        try:
            yield
        finally:
            fp.seek(0)
            if os.name == 'nt':
                msvcrt.locking(fp.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fp.fileno(), fcntl.LOCK_UN)


def _initial(entry, limits=None):
    if entry.blocked:
        return 'blocked',entry.blocked
    if Path(entry.relative).suffix.casefold() not in extractor.SUPPORTED:
        return 'unsupported','Ikke støttet tekstformat i denne piloten'
    if entry.size > (limits.file_bytes if limits else extractor.MAX_FILE_BYTES):
        return 'too_large','Overskrider valgt filstørrelsesgrense'
    return 'pending',''


def _create(plan, path, cancelled):
    fd, name = tempfile.mkstemp(prefix='.building-',suffix='.sqlite',dir=path.parent)
    os.close(fd); stage=Path(name)
    try:
        with closing(sqlite3.connect(stage)) as conn:
            conn.execute('PRAGMA journal_mode=DELETE')
            conn.execute('PRAGMA synchronous=FULL')
            conn.executescript('''CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE files(id INTEGER PRIMARY KEY,relative TEXT NOT NULL UNIQUE,size INTEGER NOT NULL,
                    signature TEXT NOT NULL,status TEXT NOT NULL,sha256 TEXT NOT NULL DEFAULT '',
                    chars INTEGER NOT NULL DEFAULT 0,detail TEXT NOT NULL,seconds REAL NOT NULL DEFAULT 0);
                CREATE INDEX files_status ON files(status,id);
                CREATE VIRTUAL TABLE docs USING fts5(body,tokenize='unicode61 remove_diacritics 0');''')
            conn.executemany('INSERT INTO meta VALUES (?,?)',(('binding',plan.binding),('state','paused'),
                ('elapsed','0'),('created_at',_utc()),('updated_at',_utc()),('current',''),('message','Klargjort dokumentinventar')))
            for start in range(0,len(plan.entries),1000):
                _check(cancelled)
                batch=[]
                for ident,entry in enumerate(plan.entries[start:start+1000], start+1):
                    state,detail=_initial(entry,plan.limits)
                    batch.append((ident,entry.relative,entry.size,_json(entry.signature),state,detail))
                conn.executemany('INSERT INTO files(id,relative,size,signature,status,detail) VALUES (?,?,?,?,?,?)',batch)
            conn.commit()
        from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic
        def check_publication():
            _check(cancelled)
            _assert_plan(plan)
            if path.exists() or linked(path):
                raise IndexError('Indeks ble opprettet av en annen prosess')
        publish_atomic(stage,path,replace_existing=False,before_attempt=check_publication)
    except sqlite3.OperationalError as exc:
        if 'fts5' in str(exc).lower():
            raise IndexError('Denne Python/SQLite-installasjonen mangler FTS5') from exc
        raise
    finally:
        from app.index_diagnostics_v030_a30 import discard_staging
        # A permanently locked, unpublished staging file is never a usable
        # checkpoint. Do not mask the original cancellation/exception.
        discard_staging(stage)


def _meta(conn):
    return dict(conn.execute('SELECT key,value FROM meta'))


def _set(conn, **values):
    conn.executemany('UPDATE meta SET value=? WHERE key=?',[(str(v),k) for k,v in values.items()])


def _validate(conn, plan, *, deep=False, cancelled=None):
    schema=dict(conn.execute("SELECT name,sql FROM sqlite_master WHERE name IN ('meta','files','docs')"))
    if (set(schema)!= {'meta','files','docs'} or not str(schema['meta']).upper().startswith('CREATE TABLE')
            or not str(schema['files']).upper().startswith('CREATE TABLE')
            or 'USING FTS5' not in str(schema['docs']).upper()):
        raise IndexError('Ukjent dokumentindeksformat')
    meta=_meta(conn)
    if meta.get('binding')!=plan.binding or meta.get('state') not in ('paused','running','finished','failed'):
        raise IndexError('Dokumentindeksen tilhører et annet inventar eller rapportgrunnlag')
    if not math.isfinite(float(meta.get('elapsed','nan'))) or float(meta['elapsed'])<0:
        raise IndexError('Ugyldig tidsmåling i dokumentindeks')
    if deep:
        _check(cancelled)
        if conn.execute('PRAGMA quick_check(1)').fetchone()!=('ok',):
            raise IndexError('Dokumentindeksens SQLite-integritet feilet')
        cursor=conn.execute('SELECT id,relative,size,signature,status,sha256,chars,detail FROM files ORDER BY id')
        for ident,entry in enumerate(plan.entries,1):
            _check(cancelled)
            row=cursor.fetchone()
            if (not row or row[:4]!=(ident,entry.relative,entry.size,_json(entry.signature))
                    or row[4] not in TERMINAL|{'pending'} or type(row[6]) is not int or row[6]<0
                    or (row[4]=='error' and not access._hash(row[5]) and not is_read_error(row[4],row[5],row[7]))
                    or (row[4] in TEXT_STATES and (not access._hash(row[5]) or not 0<row[6]<=(plan.limits.text_chars if plan.limits else extractor.MAX_TEXT)))):
                raise IndexError('Dokumentindeksens oppføringer samsvarer ikke med inventaret')
        if cursor.fetchone() is not None:
            raise IndexError('Uventede oppføringer i dokumentindeks')
        if conn.execute("SELECT 1 FROM docs LEFT JOIN files f ON f.id=docs.rowid WHERE f.id IS NULL OR f.status NOT IN ('indexed','limited') LIMIT 1").fetchone():
            raise IndexError('Tekstindeks uten gyldig filkobling')
        if conn.execute("SELECT count(*) FROM docs").fetchone()[0]!=conn.execute("SELECT count(*) FROM files WHERE status IN ('indexed','limited')").fetchone()[0]:
            raise IndexError('Tekstindeks og dokumentstatus avviker')
        if meta['state']=='finished' and conn.execute("SELECT 1 FROM files WHERE status='pending' LIMIT 1").fetchone():
            raise IndexError('Ufullstendig dokumentindeks markert ferdig')
    return meta


def _counts(conn):
    counts=Counter(); chars=read=0
    for state,count,nchars,nread in conn.execute("SELECT status,count(*),coalesce(sum(chars),0),coalesce(sum(CASE WHEN sha256<>'' THEN size ELSE 0 END),0) FROM files GROUP BY status"):
        counts[state]=count; chars+=nchars; read+=nread
    return counts,chars,read


def _status(plan,path,meta,counts,chars,read,*,running=False,elapsed=None,current=None):
    total=len(plan.entries); pending=counts['pending']; done=total-pending
    state=meta.get('state','not_started')
    # A persisted running marker is also the recovery marker after a crash.
    # Only a live worker claims 'running'; stale markers can be resumed.
    if state=='running' and not running:
        state='paused'
    return {'state':state,'total':total,'done':done,'pending':pending,'indexed':counts['indexed']+counts['limited'],
            'counts':dict(counts),'percent':round(100*done/total,1) if total else (100.0 if state=='finished' else 0.0),
            'source_bytes':sum(e.size for e in plan.entries),'read_bytes':read,'chars':chars,
            'index_bytes':path.stat().st_size if path and path.exists() else 0,
            'seconds':round(float(meta.get('elapsed',0)) if elapsed is None else elapsed,3),
            'current':meta.get('current','') if current is None else current,'message':meta.get('message',''),
            'updated_at':meta.get('updated_at',''),'relative':plan.relative}


@contextmanager
def _read(plan, cancelled=None, *, deep=False, progress=None):
    path=_path(plan)
    if path is None or not path.is_file():
        raise IndexError('Dokumentindeks er ikke klargjort')
    # Normal read-only connection with OS locks, not immutable: the operational
    # checkpoint database may be written by a different authorized DWM process.
    access._no_sqlite_sidecars(path)
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=0)) as conn:
        conn.execute('PRAGMA query_only=ON'); conn.execute('PRAGMA trusted_schema=OFF')
        if cancelled or progress:
            from app.index_activity_v030_a32 import sqlite_handler
            conn.set_progress_handler(sqlite_handler(cancelled,progress,'document_sql'),2000)
        meta=_validate(conn,plan,deep=deep,cancelled=cancelled)
        yield conn,path,meta


def status(plan, *, cancelled=None, deep=False, progress=None):
    _check(cancelled)
    path=_path(plan)
    if path is None or not path.is_file():
        return _status(plan,path,{},Counter({'pending':len(plan.entries)}),0,0)
    journal=path.with_name(path.name+'-journal')
    if journal.exists() and not linked(journal):
        # A prior crash can leave a hot journal. Do not attempt a read-only
        # query or invent checkpoint counts; the next explicit run recovers it.
        return {**_status(plan,path,{'state':'recovery','message':'SQLite-journal finnes. Fortsett for sikker gjenoppretting; eventuell annen aktiv skriver sperres.'},Counter({'pending':len(plan.entries)}),0,0),
                'done':None,'pending':None,'indexed':None,'percent':None,'counts':{},'chars':None,'read_bytes':None,'seconds':None}
    from app.index_activity_v030_a32 import emit
    emit(progress,'document_sql')
    with _read(plan,cancelled,deep=deep,progress=progress) as (conn,path,meta):
        counts,chars,read=_counts(conn)
        return _status(plan,path,meta,counts,chars,read)


def checkpoint_conflict(plan, *, cancelled=None):
    """An absent expected revision must not silently replace an earlier Work DB.

    Inspect only bounded, exact job/report receipts. A receipt is historical,
    not proof of compatibility. The filename and stored binding are checked
    before reporting field names; no document text or raw paths are read out.
    """
    path = _path(plan)
    if path is not None and path.exists():
        return ''
    folder = path.parent if path is not None else None
    names = []
    for n, item in enumerate(folder.iterdir() if folder is not None else ()):
        _check(cancelled)
        if n >= 1000:
            raise IndexError('For mange dokumentindeksartefakter i Work')
        if re.fullmatch(r'[0-9a-f]{64}\.sqlite', item.name):
            if linked(item) or not item.is_file():
                raise IndexError('Utrygg dokumentindeksartefakt')
            names.append(item.name)
    receipts = prep._folder(plan.context.work, 'noark5_evidence/insight_index_runs')
    candidates = set()
    if receipts is not None:
        for n, item in enumerate(receipts.iterdir()):
            _check(cancelled)
            if n >= 1000:
                raise IndexError('For mange indekskvitteringer i Work')
            if item.suffix != '.json':
                continue
            try:
                doc, _ = access._read_json(plan.context.work,
                    item.relative_to(plan.context.work).as_posix(), 1_000_000, cancelled)
            except (OSError, ValueError, TypeError):
                _check(cancelled)
                continue
            revision = doc.get('index_revision')
            if (doc.get('format') == 'dwm.insight-index-run.v1'
                    and doc.get('operation_id') == 'prepare_noark5_document_index'
                    and doc.get('job_uid') == plan.context.job_uid
                    and doc.get('report_sha256') == plan.context.report.digest
                    and doc.get('report_relative') == plan.context.report.relative
                    and isinstance(revision, str)
                    and re.fullmatch(re.escape(INDEX_DIR) + r'/[0-9a-f]{64}\.sqlite', revision)):
                candidates.add(revision)
    if not names and not candidates:
        return ''
    lines = ['Start sperret – tidligere dokumentindeks/kontrollpunkt finnes eller er registrert.',
             'Forventet revisjon: ' + plan.relative]
    expected = json.loads(plan.binding)
    for revision in sorted(candidates):
        _check(cancelled)
        lines.append('Registrert revisjon (kvittering): ' + revision)
        if revision.rsplit('/', 1)[-1] not in names:
            lines.append('Registrert SQLite mangler; ingen automatisk nybygging.')
            continue
        old = folder / revision.rsplit('/', 1)[-1]
        try:
            access._no_sqlite_sidecars(old)
            with closing(sqlite3.connect(old.as_uri()+'?mode=ro', uri=True, timeout=0)) as conn:
                conn.execute('PRAGMA query_only=ON')
                conn.execute('PRAGMA trusted_schema=OFF')
                row = conn.execute("SELECT value FROM meta WHERE key='binding' AND length(value)<=65536").fetchone()
                if not row or sha256(row[0].encode('utf-8')).hexdigest()+'.sqlite' != old.name:
                    raise IndexError('Ugyldig lagret binding')
                actual = json.loads(row[0])
                if not isinstance(actual, dict):
                    raise IndexError('Ugyldig lagret binding')
                if any(actual.get(k) != expected.get(k) for k in ('job_uid','report_sha256','report_relative')):
                    raise IndexError('Annen jobb-/rapportbinding')
                fields = [k for k in expected if k != 'policy' and actual.get(k) != expected[k]]
                actual_policy = actual.get('policy')
                if isinstance(actual_policy, dict):
                    fields.extend('policy.'+k for k in expected['policy']
                                  if actual_policy.get(k) != expected['policy'][k])
                    if actual_policy.keys() != expected['policy'].keys():
                        fields.append('policy (feltskjema)')
                else:
                    fields.append('policy')
                if actual.keys() != expected.keys():
                    fields.append('bindingsskjema')
                lines.append('Avvikende felt: ' + (', '.join(fields) or 'serialisering / ukjent'))
        except (OSError, ValueError, TypeError, sqlite3.Error):
            _check(cancelled)
            lines.append('Lagret binding ikke lesbar/verifisert; kontrollpunkt beholdes.')
    if not candidates:
        lines.append('Ingen eksakt jobb-/rapportbundet kvittering; eksisterende SQLite beholdes.')
        lines.extend('Ikke verifisert artefakt: '+INDEX_DIR+'/'+name for name in sorted(names))
    return '\n'.join(lines)


def _check_space(path, limits=None):
    import shutil
    if shutil.disk_usage(path).free < (limits.reserve if limits else MIN_FREE):
        raise IndexError('For lite ledig diskplass til å fortsette dokumentindekseringen (valgt diskreserve)')


def _copy_extract(ctx,entry,cancelled,heartbeat, *, limits=None):
    """One bounded local copy + supervised parser process; no source edits."""
    root=_source(ctx); path=access._file(root,entry.relative)
    if access._signature(path)!=entry.signature:
        raise IndexError('Dokumentinventaret er endret: '+entry.relative)
    with tempfile.TemporaryDirectory(prefix='dwm-doc-text-',dir=access._check_temp_location(ctx)) as tmp:
        tmp=Path(tmp); _check_space(tmp,limits)
        if __import__('shutil').disk_usage(tmp).free < entry.size+(limits.reserve if limits else MIN_FREE):
            raise IndexError('For lite midlertidig diskplass til dokumentkopi')
        copied=tmp/('document'+path.suffix.casefold()); result=tmp/'result.json'
        h=sha256(); total=0
        with _source_io('open',lambda:path.open('rb')) as src,copied.open('xb') as out:
            while True:
                _check(cancelled)
                chunk=_source_io('read',lambda:src.read(access.BLOCK))
                if not chunk: break
                total+=len(chunk)
                if total>entry.size or total>(limits.file_bytes if limits else extractor.MAX_FILE_BYTES):
                    raise IndexError('Dokumentstørrelse endret under lesing: '+entry.relative)
                h.update(chunk); out.write(chunk); heartbeat()
        if total!=entry.size or access._signature(access._file(root,entry.relative))!=entry.signature:
            raise IndexError('Dokument ble endret under lesing: '+entry.relative)
        _check(cancelled)
        worker=Path(extractor.__file__).resolve(strict=True)
        # Keep pip --user packages on Windows, but ignore PYTHONPATH and
        # run a trusted absolute script from the app, never archive code.
        args=[sys.executable,'-E',str(worker),str(copied),str(result)]
        if limits is not None:
            args.append(_json(limits.as_dict()))
        # No shell; silence parser output (may contain archival data). The child
        # writes only a bounded result into this local temporary directory.
        process=subprocess.Popen(args,cwd=tmp,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            import psutil
            try:
                child=psutil.Process(process.pid) if process.poll() is None else None
            except psutil.NoSuchProcess:
                child=None
            start=monotonic()
            while process.poll() is None:
                _check(cancelled); heartbeat()
                timeout = limits.timeout if limits else extractor.TIMEOUT_SECONDS
                if monotonic()-start>timeout:
                    return 'timeout','',h.hexdigest(),f'Tekstekstraksjon overskred {timeout:g} sekunder'
                if child is not None:
                    try:
                        if child.memory_info().rss>(limits.worker_rss if limits else extractor.MAX_WORKER_RSS):
                            return 'error','',h.hexdigest(),'Tekstprosess overskred minnegrensen'
                    except psutil.NoSuchProcess:
                        pass
                if result.exists() and result.stat().st_size>extractor.MAX_RESULT_BYTES:
                    return 'error','',h.hexdigest(),'Ekstrahert resultat overskred grense'
                sleep(.05)
            _check(cancelled)
            if process.returncode or not result.is_file() or result.stat().st_size>extractor.MAX_RESULT_BYTES:
                return 'error','',h.hexdigest(),'Tekstprosess feilet eller ble avsluttet'
            value=json.loads(result.read_text(encoding='utf-8'))
            state,text,detail=value.get('status'),value.get('text'),value.get('detail')
            if (state not in RESULT_STATES or not isinstance(text,str) or len(text)>(limits.text_chars if limits else extractor.MAX_TEXT)
                    or not isinstance(detail,str) or len(detail)>1200 or bool(text.strip())!=(state in TEXT_STATES)):
                return 'error','',h.hexdigest(),'Ugyldig resultat fra tekstprosess'
            if access._signature(access._file(root,entry.relative))!=entry.signature:
                raise IndexError('Dokument ble endret under ekstraksjon: '+entry.relative)
            return state,text,h.hexdigest(),detail
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()


def run(plan, *, cancelled=None, progress=None, extract=None, protect_checkpoint=False):
    """Start or resume the same revision. Commit each file and checkpoint atomically.

    `extract` is a private dependency injection point for regression tests.
    No existing final index is overwritten. Abort during extraction leaves the
    current file pending; a later run restarts just that document. Abrupt process
    exit uses SQLite recovery and the OS-released writer lock.
    """
    _check(cancelled); _assert_plan(plan)
    # Do not turn a missing parser dependency into thousands of file errors.
    import importlib.util
    suffixes={Path(e.relative).suffix.casefold() for e in plan.entries if _initial(e,plan.limits)[0]=='pending'}
    required={'psutil'} if suffixes else set()
    if '.pdf' in suffixes: required.add('pypdf')
    if '.docx' in suffixes: required.add('lxml')
    missing=sorted(name for name in required if importlib.util.find_spec(name) is None)
    if missing: raise IndexError('Mangler tekstavhengigheter: '+', '.join(missing)+'. Kjør install.bat.')
    # Reinventory once before writing; a different set gets a different revision.
    # There are no new durable counts until the exact checkpoint is opened.
    def preparing(message):
        if progress:
            progress({'state':'running','total':len(plan.entries),'done':None,'pending':None,
                      'indexed':None,'counts':{},'percent':None,'source_bytes':None,'read_bytes':None,
                      'chars':None,'index_bytes':None,'seconds':None,'current':'','message':message,
                      'relative':plan.relative})
    preparing('Kontrollerer dokumentinventaret før fortsettelse…')
    if make_plan(plan.context,limits=plan.limits,cancelled=cancelled,progress=preparing).binding!=plan.binding:
        raise IndexError('Dokumentinventaret er endret; åpne dokumentindeksering på nytt')
    path=_path(plan,create=True); _check_space(path.parent,plan.limits)
    if extract is None:
        extract = _copy_extract if plan.limits is None else (lambda ctx,e,c,h: _copy_extract(ctx,e,c,h,limits=plan.limits))
    with _lock(path.parent):
        if protect_checkpoint:
            conflict = checkpoint_conflict(plan, cancelled=cancelled)
            if conflict:
                raise IndexError(conflict)
        if not path.exists():
            preparing('Oppretter kontrollpunkt og fulltekstindeks…')
            _create(plan,path,cancelled)
        if linked(path): raise IndexError('Utrygg dokumentindeks')
        for suffix in ('-wal','-shm','-journal'):
            if linked(path.with_name(path.name+suffix)):
                raise IndexError('Utrygg SQLite-sidefil')
        for suffix in ('-wal','-shm'):
            if path.with_name(path.name+suffix).exists():
                raise IndexError('Uventet WAL-sidefil; bruk avsluttet dokumentindeks')
        with closing(sqlite3.connect(path,timeout=0)) as conn:
            # A hot rollback journal is recovered by this writable connection.
            conn.execute('PRAGMA journal_mode=DELETE'); conn.execute('PRAGMA synchronous=FULL'); conn.execute('PRAGMA trusted_schema=OFF')
            preparing('Kontrollerer eksisterende SQLite-kontrollpunkt…')
            if cancelled:
                conn.set_progress_handler(lambda:int(bool(cancelled())),2000)
            try:
                meta=_validate(conn,plan,deep=True,cancelled=cancelled)
            except sqlite3.Error:
                _check(cancelled)
                raise
            finally:
                conn.set_progress_handler(None,0)
            counts,chars,read=_counts(conn)
            if meta['state']=='finished':
                return _status(plan,path,meta,counts,chars,read)
            base=float(meta['elapsed']); start=monotonic(); last=0.0
            streak=int(meta.get('read_failure_streak','0'))
            if not 0<=streak<MAX_CONSECUTIVE_READ_FAILURES:
                raise IndexError('Ugyldig lesefeilteller i kontrollpunkt')
            source_bytes=sum(e.size for e in plan.entries)
            def elapsed(): return base+monotonic()-start
            def emit(current='',force=False,message='Indeksering pågår',read_retry=None):
                nonlocal last
                now=monotonic()
                if progress and (force or now-last>=.25):
                    last=now
                    # Avoid recomputing inventory byte totals per heartbeat.
                    total=len(plan.entries); done=total-counts['pending']
                    progress({'state':'running','total':total,'done':done,'pending':counts['pending'],
                        'indexed':counts['indexed']+counts['limited'],'counts':dict(counts),
                        'percent':round(100*done/total,1) if total else 0,'source_bytes':source_bytes,
                        'read_bytes':read,'chars':chars,'index_bytes':path.stat().st_size,'seconds':round(elapsed(),3),
                        'current':current,'message':message,'relative':plan.relative,
                        'read_retry':read_retry})
            with conn:
                _set(conn,state='running',updated_at=_utc(),message='Indeksering pågår',current='')
            try:
                emit(force=True)
                while True:
                    _check(cancelled); _assert_plan(plan)
                    row=conn.execute("SELECT id FROM files WHERE status='pending' ORDER BY id LIMIT 1").fetchone()
                    if row is None: break
                    ident=row[0]; entry=plan.entries[ident-1]; _check_space(path.parent,plan.limits)
                    with conn:
                        _set(conn,current=entry.relative,updated_at=_utc(),elapsed=elapsed())
                    emit(entry.relative,force=True)
                    file_start=monotonic()
                    (state,text,digest,detail),attempts,next_streak=_extract_retry(
                        extract,plan.context,entry,cancelled,lambda:emit(entry.relative),
                        lambda n:emit(entry.relative,force=True,message=f'Dokumentlesefeil – forsøk {n} av {1+len(READ_RETRY_DELAYS)}',read_retry=n),streak)
                    read_failure=bool(attempts and next_streak and is_read_error(state,digest,detail))
                    _check(cancelled); _assert_plan(plan)
                    if (state not in TERMINAL or not isinstance(text,str) or len(text)>(plan.limits.text_chars if plan.limits else extractor.MAX_TEXT)
                            or (not access._hash(digest) and not read_failure) or bool(text.strip())!=(state in TEXT_STATES)):
                        raise IndexError('Ugyldig tekstresultat')
                    # Final per-file signature check even for timeout/error.
                    if access._signature(access._file(plan.context.source_root,entry.relative))!=entry.signature:
                        raise IndexError('Dokument ble endret under indeksering: '+entry.relative)
                    _check(cancelled)
                    with conn:
                        conn.execute('BEGIN IMMEDIATE')
                        if attempts:
                            conn.execute('''CREATE TABLE IF NOT EXISTS read_attempts_a2
                                (attempt_id INTEGER PRIMARY KEY,file_id INTEGER NOT NULL,detail TEXT NOT NULL)''')
                            conn.executemany('INSERT INTO read_attempts_a2(file_id,detail) VALUES (?,?)',
                                             ((ident,_json(record)) for record in attempts))
                        if state in TEXT_STATES: conn.execute('INSERT INTO docs(rowid,body) VALUES (?,?)',(ident,text))
                        conn.execute('UPDATE files SET status=?,sha256=?,chars=?,detail=?,seconds=? WHERE id=? AND status=\'pending\'',
                                     (state,digest,len(text),str(detail)[:1200],monotonic()-file_start,ident))
                        conn.execute("INSERT OR REPLACE INTO meta(key,value) VALUES ('read_failure_streak',?)",(str(next_streak),))
                        _set(conn,current='',updated_at=_utc(),elapsed=elapsed())
                    streak=next_streak
                    counts['pending']-=1; counts[state]+=1; chars+=len(text); read+=entry.size if digest else 0
                    emit(force=True)
                _check(cancelled)
                # Detect new/removed/changed files before claiming all visited.
                emit(force=True,message='Kontrollerer avsluttende dokumentinventar…')
                if make_plan(plan.context,limits=plan.limits,cancelled=cancelled,progress=lambda msg:emit(force=True,message=msg)).binding!=plan.binding:
                    raise IndexError('Dokumentinventaret ble endret; gammel revisjon beholdes, åpne på nytt')
                with conn:
                    _set(conn,state='finished',current='',updated_at=_utc(),elapsed=elapsed(),message=('Inventaret gjennomgått med fil-/ekstraksjonsfeil; se dokumentdekning og nytt forsøk' if counts['error'] else 'Alle oppføringer behandlet; se dekning og utelatelser'))
            except Paused as exc:
                with conn: _set(conn,state='paused',updated_at=_utc(),elapsed=elapsed(),message=str(exc))
            except Exception as exc:
                try:
                    with conn: _set(conn,state='failed',updated_at=_utc(),elapsed=elapsed(),message=str(exc)[:1200])
                except sqlite3.Error:
                    # Disk full can also block the failure marker. The last
                    # committed checkpoint and running recovery marker survive.
                    pass
                raise
            return _status(plan,path,_meta(conn),counts,chars,read)


def _match(query, phrase=False):
    if not isinstance(query,str) or not query.strip() or len(query)>240:
        raise IndexError('Skriv ett eller flere søkeord (maks 240 tegn)')
    tokens=re.findall(r'[^\W_]+',query,flags=re.UNICODE)
    if not tokens or len(tokens)>40:
        raise IndexError('Søket mangler ord eller inneholder for mange ord')
    # Quote user terms; MATCH operators and column selectors are not executable.
    return '"'+' '.join(tokens)+'"' if phrase else ' AND '.join('"'+t+'"' for t in tokens)


def search(plan, query, *, phrase=False, page=0, cancelled=None):
    if type(page) is not int or page<0: raise IndexError('Ugyldig treffside')
    match=_match(query,phrase)
    with _read(plan,cancelled) as (conn,path,meta):
        counts,chars,read=_counts(conn)
        total=conn.execute('SELECT count(*) FROM docs WHERE docs MATCH ?',(match,)).fetchone()[0]
        rows=conn.execute('''SELECT f.id,f.relative,f.status,f.sha256,f.chars,
                    snippet(docs,0,'[',']',' … ',28) FROM docs JOIN files f ON f.id=docs.rowid
                    WHERE docs MATCH ? ORDER BY bm25(docs),f.id LIMIT ? OFFSET ?''',(match,PAGE,page*PAGE)).fetchall()
        return {'rows':[dict(zip(('id','relative','status','sha256','chars','snippet'),r)) for r in rows],
                'total':total,'pages':(total+PAGE-1)//PAGE,'page':page,'status':_status(plan,path,meta,counts,chars,read)}


def search_filtered(plan, query, predicate, *, phrase=False, page=0, cancelled=None):
    """Filter exact linked-document context before pagination; no invented count."""
    if type(page) is not int or page<0: raise IndexError('Ugyldig treffside')
    match=_match(query,phrase); total=0; results=[]
    with _read(plan,cancelled) as (conn,path,meta):
        conn.execute('BEGIN')
        counts,chars,read=_counts(conn)
        for r in conn.execute('''SELECT f.id,f.relative,f.status,f.sha256,f.chars,
                    snippet(docs,0,'[',']',' … ',28) FROM docs JOIN files f ON f.id=docs.rowid
                    WHERE docs MATCH ? ORDER BY bm25(docs),f.id''',(match,)):
            _check(cancelled)
            row=dict(zip(('id','relative','status','sha256','chars','snippet'),r))
            value=predicate(row)
            if value is None: continue
            if page*PAGE<=total<(page+1)*PAGE: results.append(value)
            total+=1
        return {'rows':results,'total':total,'pages':(total+PAGE-1)//PAGE,'page':page,
                'status':_status(plan,path,meta,counts,chars,read)}


def file_page(plan, *, state='', page=0, cancelled=None):
    if state and state not in TERMINAL|{'pending'} or type(page) is not int or page<0:
        raise IndexError('Ugyldig dokumentstatus eller side')
    with _read(plan,cancelled) as (conn,_,__):
        clause=' WHERE status=?' if state else ''; args=(state,) if state else ()
        total=conn.execute('SELECT count(*) FROM files'+clause,args).fetchone()[0]
        rows=conn.execute('SELECT id,relative,status,size,chars,detail,sha256 FROM files'+clause+' ORDER BY id LIMIT ? OFFSET ?',(*args,PAGE,page*PAGE)).fetchall()
        return {'rows':[dict(zip(('id','relative','status','size','chars','detail','sha256'),r)) for r in rows],
                'total':total,'pages':(total+PAGE-1)//PAGE,'page':page}


def text_for_file(plan, ident, cancelled=None):
    if type(ident) is not int or ident<1: raise IndexError('Ugyldig dokumentvalg')
    with _read(plan,cancelled) as (conn,_,__):
        row=conn.execute('SELECT f.relative,f.sha256,f.status,d.body FROM docs d JOIN files f ON f.id=d.rowid WHERE f.id=?',(ident,)).fetchone()
        if not row: raise IndexError('Dokumentet har ingen lagret tekst')
        return dict(zip(('relative','sha256','status','text'),row))


def linked_objects(plan, ident, cancelled=None):
    """Return exact object references, not a guess by filename or title.

    Before navigation, recheck the indexed document bytes. A52 independently
    verifies the XML checksum when the user requests actual document opening.
    """
    if type(ident) is not int or not 1<=ident<=len(plan.entries): raise IndexError('Ugyldig dokumentvalg')
    entry=plan.entries[ident-1]; row=text_for_file(plan,ident,cancelled)
    stamp=access._fingerprint(plan.context.source_root,entry.relative,cancelled)
    if stamp.digest!=row['sha256'] or stamp.signature!=entry.signature:
        raise IndexError('Dokumentet er endret siden indeksering')
    key=reference_key(entry.relative)
    with access._connection(plan.context,cancelled) as conn:
        ids=[r[0] for r in conn.execute('SELECT object_id FROM document_refs WHERE ref_key=? ORDER BY object_id LIMIT 101',(key,))]
    if len(ids)>100: raise IndexError('Mer enn 100 dokumentobjekter refererer til filen; bruk Arkivstruktur')
    result=[]
    for n in ids:
        obj=access.object_detail(plan.context,n,cancelled=cancelled)
        try:
            path,relative=access._document_path(plan.context,obj)
            if relative==entry.relative or (os.name=='nt' and relative.casefold()==entry.relative.casefold()):
                result.append({'id':n,'native_id':obj['native_id'],'title':obj['title']})
        except (OSError,ValueError):
            continue
    return result
