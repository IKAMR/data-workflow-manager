"""Read-only context log over existing evidence; local diagnostics are not PREMIS."""
from __future__ import annotations

from collections import deque
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
from threading import Lock
from uuid import uuid4

from app.run_request_audit_v018_a9 import default_diagnostic_path

MAX_RECORDS = 500
MAX_PREVIEW = 256 * 1024
DIAGNOSTIC_BYTES = 2 * 1024 * 1024
DIAGNOSTIC_FILES = 8


def safe_path(path, *, directory=False):
    """No relative, symbolic or reparse paths, including ancestors."""
    path = Path(path)
    if not path.is_absolute():
        return None
    try:
        for component in (path, *path.parents):
            info = component.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                return None
        return path if (path.is_dir() if directory else path.is_file()) else None
    except OSError:
        return None


def small_json(path):
    path = safe_path(path)
    if path is None or path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('Metadata er utilgjengelig eller for stor')
    with path.open(encoding='utf-8') as handle:
        result = json.load(handle)
    if not isinstance(result, dict):
        raise ValueError('Ugyldig metadata')
    return result


def _tail_json(path):
    path = safe_path(path)
    if path is None:
        return
    with path.open('rb') as stream:
        size = stream.seek(0, 2)
        stream.seek(max(0, size - DIAGNOSTIC_BYTES))
        if size > DIAGNOSTIC_BYTES:
            stream.readline()
        for line in deque(stream, maxlen=MAX_RECORDS):
            try:
                value = json.loads(line)
                if isinstance(value, dict):
                    yield value
            except (UnicodeError, ValueError):
                continue


def _utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


class ContextJournal:
    """Bounded per-process local diagnostic segments; never write Source/Work."""
    def __init__(self, directory=None, *, max_bytes=None, segments=None):
        self.directory = Path(directory) if directory is not None else default_diagnostic_path().parent
        self.max_bytes = max_bytes
        self.segments = segments
        self.session_id = uuid4().hex
        self._segment = 0
        self._lock = Lock()
        self.errors = 0
        self.last_error = ''

    def record(self, event, *, status='', job_uid='', job_id='', joblist='',
               run_id='', operation_id='', message=''):
        # No document contents, arbitrary objects or stack traces.
        row = dict(timestamp_utc=_utc(), event_id=uuid4().hex, session_id=self.session_id,
                   process_id=os.getpid(), event=str(event)[:100], status=str(status)[:100],
                   job_uid=str(job_uid)[:128], job_id=str(job_id)[:100],
                   joblist=str(joblist)[:1024], run_id=str(run_id)[:100],
                   operation_id=str(operation_id)[:100], message=str(message)[:1024])
        try:
            line = (json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8')
            with self._lock:
                if status == 'error':
                    self.errors += 1
                self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
                if safe_path(self.directory, directory=True) is None:
                    raise OSError('Utrygg lokal loggmappe')
                path = self.directory / f'context-{self.session_id}-{self._segment:04d}.jsonl'
                max_bytes = self.max_bytes if self.max_bytes is not None else DIAGNOSTIC_BYTES
                segments = self.segments if self.segments is not None else DIAGNOSTIC_FILES
                if path.exists() and path.stat().st_size + len(line) > max_bytes:
                    self._segment += 1
                    path = self.directory / f'context-{self.session_id}-{self._segment:04d}.jsonl'
                if path.exists() and safe_path(path) is None:
                    raise OSError('Utrygg lokal loggfil')
                with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'ab') as stream:
                    stream.write(line)
                # Only this session's segments; never delete another client's active file.
                old = self.directory / f'context-{self.session_id}-{self._segment-segments:04d}.jsonl'
                if self._segment >= segments and safe_path(old):
                    old.unlink()
                self.last_error = ''
            return True
        except (OSError, ValueError, TypeError) as exc:
            self.last_error = str(exc)
            return False


@dataclass(frozen=True)
class ContextEntry:
    utc: str
    source: str
    event_id: str
    job_uid: str = ''
    job_id: str = ''
    run_id: str = ''
    operation_id: str = ''
    status: str = ''
    message: str = ''
    detail_path: str = ''
    folder: str = ''
    manifest: str = ''
    failures: str = ''
    joblist: str = ''
    identity: str = ''
    request_id: str = ''
    session_id: str = ''
    source_run_sha256: str = ''
    source_run_id: str = ''


def job_uid(api, job_id):
    # The persisted job UID, not a displayed job number, is authoritative.
    return str(getattr(api._require_job(job_id), 'job_uid', '') or '')


def _copy_entries(work, uid, jid):
    folder = Path(work) / 'noark5_evidence'
    result = {}
    for name, sql in (
        ('document_copy_history_v027_a7.sqlite',
         'SELECT output_path,recorded_utc,run_sha,file_count,id,layout,part_id FROM exports WHERE job_uid=? ORDER BY recorded_utc DESC LIMIT ?'),
        ('document_copy_attempts_v030_a16.sqlite',
         'SELECT output,date,run_sha,details FROM copy_attempts WHERE job_uid=? ORDER BY date DESC LIMIT ?'),
    ):
        db = safe_path(folder / name)
        if db is None:
            continue
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True, timeout=2)) as conn:
            conn.execute('PRAGMA query_only=ON')
            for row in conn.execute(sql, (uid, MAX_RECORDS)):
                output, date, sha = row[:3]
                if name.startswith('document_copy_attempts'):
                    detail = json.loads(row[3])
                    status = str(detail.get('status', 'unknown'))
                    message = f"Verifisert: {detail.get('files_copied', '?')} / {detail.get('files_requested', '?')}; feilet: {detail.get('files_failed', '?')}"
                else:
                    status = 'registered'
                    message = f'Verifiserte kopier: {row[3]}; øvrig status ukjent'
                path = Path(output)
                # The same historical export is one row, even when both ledgers have it.
                run_id = path.name
                event_id = 'copy:' + run_id
                summary = {}
                try:
                    candidate = small_json(path / 'sammendrag.json')
                    if candidate.get('work_job_uid') == uid and candidate.get('source_run_raw_sha256') == sha:
                        summary = candidate
                except (OSError, ValueError):
                    pass
                # Show ledger even offline; only allow attached artifacts when identity matches.
                log = path.parent / (path.name + '-kopilogg.jsonl')
                result[output] = ContextEntry(str(date), 'PUID-kopi', event_id, uid, jid,
                    run_id, 'PUID_COPY', status, message,
                    str(log) if summary and safe_path(log) else '',
                    str(path) if summary and safe_path(path, directory=True) else '',
                    str(path/'kopimanifest.jsonl') if summary and safe_path(path/'kopimanifest.jsonl') else '',
                    str(path/'kopifeil.jsonl') if summary and safe_path(path/'kopifeil.jsonl') else '',
                    identity='Work-UID + register-SHA; kopiloggen er separat detaljkilde',
                    source_run_sha256=sha,source_run_id=str(summary.get('source_run_id','')))
    return tuple(result.values())


def collect(api, *, job_id='', expected_uid='', local=False, diagnostic_dir=None):
    """Snapshot of real historical entries; separate run and operation levels."""
    # Local diagnostics remain available before registration, while a
    # joblist/Work lookup is blocked, or without an API at all.
    workspace = None if local else api.workspace()
    path = str(workspace.job_list_path or '') if workspace is not None else ''
    rows = []
    notices = []
    identities = {}
    if not local:
        for job in workspace.jobs:
            if job_id and job.job_id != job_id:
                continue
            try:
                uid = job_uid(api, job.job_id)
            except Exception as exc:
                notices.append(f'{job.job_id}: identitet utilgjengelig ({type(exc).__name__})')
                continue
            if not uid or (expected_uid and uid != expected_uid):
                continue
            identities[uid] = job.job_id
            work = getattr(job, 'effective_work_operations', None)
            if not work or not safe_path(work, directory=True):
                notices.append(f'{job.job_id}: Work utilgjengelig – viser bare lokal diagnostikk')
                continue
            for source, reader in (
                ('Kjøring', lambda: api.run_log_history(job.job_id)),
                ('Deljobb', lambda: api.operation_history(job.job_id, limit=MAX_RECORDS)),
                ('PUID-kopi', lambda: _copy_entries(work, uid, job.job_id)),
            ):
                try:
                    for item in reader():
                        if source == 'PUID-kopi':
                            rows.append(item)
                        elif source == 'Kjøring':
                            log = safe_path(item.log_path)
                            if log is None or not log.is_relative_to(Path(work)):
                                continue
                            meta = small_json(log.with_suffix('.json'))
                            saved_uid = meta.get('job_uid')
                            if saved_uid and saved_uid != uid:
                                continue
                            if meta.get('run_id') != item.run_id or meta.get('job_id') != item.job_id:
                                continue
                            writer = getattr(api,'_a8_run_writer',None)
                            active = bool(getattr(api,'running',False) and writer is not None
                                          and writer.run_id == item.run_id
                                          and writer.store.job_id == job.job_id and saved_uid == uid)
                            status = ('Aktiv kjøring' if active else 'Lagret som kjørende (ikke bekreftet aktiv)') if item.status == 'running' else item.status
                            rows.append(ContextEntry(item.started_at, source, 'run:'+item.run_id,
                                uid, job.job_id, item.run_id, item.operation_id, status,
                                item.operation_name or item.run_kind, str(log), str(log.parent),
                                joblist=path, identity='Work-UID' if saved_uid else 'Eldre Work-logg uten UID'))
                        elif item.job_uid == uid:
                            rows.append(ContextEntry(item.recorded_at, source, item.event_id,
                                uid, job.job_id, item.run_id, item.operation_id,
                                item.execution_status, item.message,
                                joblist=path, identity='Work-UID; eget deljobbresultat'))
                except (OSError, ValueError, TypeError, sqlite3.Error, RuntimeError, AttributeError) as exc:
                    notices.append(f'{job.job_id} / {source}: {type(exc).__name__}')
    root = Path(diagnostic_dir) if diagnostic_dir is not None else default_diagnostic_path().parent
    if safe_path(root, directory=True):
        files = [root/'run_requests.jsonl']
        try:
            files += sorted((p for p in root.glob('context-*.jsonl') if safe_path(p)),
                            key=lambda p: p.stat().st_mtime, reverse=True)[:DIAGNOSTIC_FILES]
        except OSError:
            notices.append('Lokal loggmappe delvis utilgjengelig')
        for file in files:
            try:
                for item in _tail_json(file):
                    uid = str(item.get('job_uid', ''))
                    old_list = str(item.get('joblist', ''))
                    if not local and uid not in identities:
                        # Legacy events may be list-related but never assigned to a recycled JOB-ID.
                        if job_id or uid or not path or old_list != path:
                            continue
                    rows.append(ContextEntry(str(item.get('timestamp_utc','')), 'Lokal diagnostikk',
                        str(item.get('event_id','')), uid, identities.get(uid, str(item.get('job_id',''))),
                        str(item.get('run_id','')), str(item.get('operation_id','')),
                        ('error' if str(item.get('event','')).endswith('exception') else str(item.get('status',''))), ' | '.join(str(item.get(k,'')) for k in ('event','reason','message') if item.get(k)),
                        joblist=old_list, identity='UID' if uid else 'Historisk/lokal – UID mangler',
                        request_id=str(item.get('request_id','')),session_id=str(item.get('session_id',''))))
            except (OSError, ValueError):
                notices.append('Lokal logg utilgjengelig: '+file.name)
    # Operation history may refer to a whole run's detail log. Label that
    # difference and don't pretend the raw file contains only this operation.
    links = {(r.job_uid,r.run_id):r for r in rows if r.source == 'Kjøring'}
    rows = [replace(r,detail_path=links[(r.job_uid,r.run_id)].detail_path,
                    folder=links[(r.job_uid,r.run_id)].folder,
                    identity=r.identity+'; rålogg gjelder hele kjøringen')
            if r.source == 'Deljobb' and (r.job_uid,r.run_id) in links else r for r in rows]
    # Cap the rendered history; raw logs remain available in their own locations.
    if len(rows) > MAX_RECORDS:
        notices.append('Historikkavgrensning: viser nyeste poster; fullstendige rålogger ligger separat.')
    unique = {}
    for i, row in enumerate(rows):
        key = (row.source, row.job_uid, row.event_id or f'legacy:{i}')
        unique[key] = row
    def date_key(row):
        try:
            value = datetime.fromisoformat(row.utc)
            if value.tzinfo:
                return (1,value.timestamp(),row.utc)
        except (ValueError,OverflowError,OSError):
            pass
        return (0,0,row.utc)
    return tuple(sorted(unique.values(), key=date_key, reverse=True)[:MAX_RECORDS]), tuple(notices)


def filter_entries(entries, *, query='', source='', run_id='', operation_id=''):
    q = query.casefold().strip()
    return tuple(row for row in entries if (not source or row.source == source)
                 and (not run_id or row.run_id == run_id)
                 and (not operation_id or row.operation_id == operation_id)
                 and (not q or q in ' '.join(str(v) for v in asdict(row).values()).casefold()))


def preview(entry):
    path = safe_path(entry.detail_path) if entry.detail_path else None
    if not path:
        return 'Ingen tilgjengelig separat detaljlogg.'
    with path.open('rb') as stream:
        size = stream.seek(0, 2)
        stream.seek(max(0, size-MAX_PREVIEW))
        return ('[Siste del av loggen]\n' if size > MAX_PREVIEW else '') + stream.read(MAX_PREVIEW).decode('utf-8', errors='replace')


def protected_roots(api):
    return tuple(Path(v).resolve() for j in api.workspace().jobs
                 for key in ('source_root','source_extraction','work_root','work_content',
                             'work_operations','effective_work_operations','archive_root')
                 if (v := getattr(j,key,None))) + (default_diagnostic_path().parent.resolve(),)


def export_summary(entries, destination, *, protected=(), context='', raw_entry=None):
    directory = safe_path(destination, directory=True)
    if directory is None or any(directory.resolve().is_relative_to(Path(p).resolve()) for p in protected):
        raise ValueError('Velg en sikker mappe utenfor Source, Work, arkiv og lokal diagnostikk.')
    rows = tuple(entries)
    raw = safe_path(raw_entry.detail_path) if raw_entry and raw_entry in rows and raw_entry.detail_path else None
    if raw_entry and raw is None:
        raise ValueError('Valgt rålogg er utilgjengelig eller utenfor utvalget')
    target = Path(tempfile.mkdtemp(prefix='DWM-kontekstlogg-', dir=directory))
    with (target/'sammendrag.jsonl').open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(json.dumps(asdict(row), ensure_ascii=False)+'\n')
    if raw:
        with raw.open('rb') as source, (target/'valgt-raalogg.txt').open('xb') as out:
            # Freeze the length at open; a live producer may append afterwards.
            remaining = os.fstat(source.fileno()).st_size
            while remaining:
                block = source.read(min(1024*1024, remaining))
                if not block:
                    raise OSError('Råloggen ble endret under eksport')
                out.write(block)
                remaining -= len(block)
    with (target/'omfang.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(exported_utc=_utc(), context=context, rows=len(rows),
                       raw_log_source=str(raw) if raw else '',
                       note='Filtrert sammendrag; eventuell valgt rålogg gjelder hele kjøringen/operasjonen. Ikke proveniens.'), stream, ensure_ascii=False, indent=2)
    return target


def historical_retry_args(record, meta):
    """Prepare ONLY ordinary original-PUID retry; copy engine revalidates all SHA evidence."""
    if record.get('status') not in ('partial','failed') or not record.get('failed'):
        raise ValueError('Ingen registrerte gjenværende feil')
    folder = safe_path(record['output'], directory=True)
    if folder is None:
        raise ValueError('Tidligere kopimappe er utilgjengelig')
    summary = small_json(folder/'sammendrag.json')
    if (summary.get('model_id') != 'dwm.noark5.document-copy.v027-a6'
            or summary.get('work_job_uid') != meta['job_uid']
            or summary.get('source_run_id') != meta['run_id']
            or summary.get('source_run_raw_sha256') != meta['run_raw_sha256']
            or summary.get('files_failed') != record['failed']
            or summary.get('status') != record['status']
            or not safe_path(folder/'kopifeil.jsonl')):
        raise ValueError('Tidligere kopiering tilhører ikke samme jobb/filregister')
    if summary.get('dwm_format_id'):
        raise ValueError('Supplert format: bruk eksisterende resultatdialog for nytt forsøk.')
    selected = summary.get('selected_puids')
    if not isinstance(selected,list) or not selected or not all(isinstance(x,str) for x in selected):
        raise ValueError('Ugyldig tidligere utvalg')
    if summary.get('layout') != record.get('layout') or summary.get('archive_part_id') != record.get('part_id'):
        raise ValueError('Historikkens omfang stemmer ikke med sammendrag')
    return dict(meta=meta,selected_puids=tuple(selected),destination=folder.parent,
                structure=summary['layout'],part_id=summary['archive_part_id'],retry_from=str(folder))
