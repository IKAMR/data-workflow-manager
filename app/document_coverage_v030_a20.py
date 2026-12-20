"""Read-only coverage, complete filtered export and explicitly journalled retry."""
from __future__ import annotations

import csv
from contextlib import closing
from pathlib import Path
import sqlite3

from app import document_index_v027_a53 as docs
from app import portable_insight_v027_a52 as access
from app.context_log_v030_a18 import safe_path

RETRYABLE = frozenset(('empty', 'error', 'timeout', 'protected'))


def can_retry(status,digest,detail):
    return status in RETRYABLE and (access._hash(digest) or docs.is_read_error(status,digest,detail))
FIELDS = ('job_id','job_uid','revision','relative','status','size','chars','detail','sha256')


def entry_row(plan, ident, cancelled=None):
    if type(ident) is not int or not 1 <= ident <= len(plan.entries):
        raise docs.IndexError('Ugyldig dokumentvalg')
    with docs._read(plan, cancelled) as (conn, _, __):
        row = conn.execute('SELECT relative,status,size,chars,detail,sha256,signature FROM files WHERE id=?',
                           (ident,)).fetchone()
    entry = plan.entries[ident-1]
    if not row or (row[0],row[2],row[6]) != (entry.relative, entry.size, docs._json(entry.signature)):
        raise docs.IndexError('Oppføringen samsvarer ikke med valgt inventar')
    return dict(zip(('relative','status','size','chars','detail','sha256','signature'),row))


def prepare_copy(plan, ident, cancelled=None, progress=None):
    row = entry_row(plan, ident, cancelled)
    entry = plan.entries[ident-1]
    if entry.blocked or not access._hash(row['sha256']):
        raise docs.IndexError('Ingen lagret SHA-256 for denne oppføringen. Bruk eventuelt verifisert dokumentobjekt.')
    from app.file_insight_v030_a20 import copy_document
    return copy_document(plan.context, entry.relative, 'sha256', row['sha256'],
                         signature=entry.signature, cancelled=cancelled, progress=progress)


def summarize(status):
    if not status or status.get('state') in ('not_started','recovery') or status.get('done') is None:
        return dict(known=False, total=None, indexed=None, limited=None, pending=None,
                    omitted=None, blocked=None, physical=None)
    c = status['counts']; blocked = c.get('blocked',0)
    return dict(known=True, total=status['total'], indexed=status['indexed'], limited=c.get('limited',0),
                pending=status['pending'], omitted=sum(c.get(key,0) for key in docs.TERMINAL-docs.TEXT_STATES-{'blocked'}),
                blocked=blocked, physical=None if blocked else status['total'])


def combine(statuses):
    rows = [summarize(s) for s in statuses]
    known = [r for r in rows if r['known']]
    result = {'jobs':len(rows),'known_jobs':len(known),'unknown_jobs':len(rows)-len(known)}
    for key in ('total','indexed','limited','pending','omitted','blocked','physical'):
        result[key] = sum(r[key] for r in known) if known and all(r[key] is not None for r in known) else None
    return result


def csv_cell(value):
    if value is None:
        return ''
    if not isinstance(value, str):
        return value
    # Neutralize spreadsheet formulas and leading control characters.
    if value[:1] in ('\t','\r','\n') or value.lstrip().startswith(('=','+','-','@')):
        return "'"+value
    return value


def export(plan, target, *, state='', cancelled=None, protected=()):
    status=docs.status(plan,cancelled=cancelled)
    if not summarize(status)['known']:
        raise ValueError('Ingen tilgjengelig dokumentindeks å eksportere')
    count,_=export_many(((plan.context.job_id,plan,status,''),),target,state=state,
                        cancelled=cancelled,protected=protected)
    return count


def export_many(jobs, target, *, state='', cancelled=None, protected=()):
    """Whole selected job scope; unavailable jobs get explicit unknown rows."""
    if state and state not in docs.TERMINAL|{'pending'}:
        raise ValueError('Ugyldig statusfilter')
    jobs=tuple(jobs)
    target=Path(target).absolute()
    folder=safe_path(target.parent,directory=True)
    if folder is None or target.suffix.lower()!='.csv':
        raise ValueError('Velg en eksisterende, ordinær målmappe og CSV-fil')
    roots=tuple(protected)+tuple(root for _,plan,_,_ in jobs if plan is not None
                                    for root in (plan.context.work,plan.context.source_root))
    for root in roots:
        if root and target.resolve().is_relative_to(Path(root).resolve()):
            raise ValueError('Eksportmål må ligge utenfor Source og Work')
    out=target.open('x',encoding='utf-8-sig',newline='')
    count=unknown=0
    try:
        with out:
            writer=csv.writer(out,delimiter=';')
            writer.writerow(FIELDS)
            for jid,plan,status,error in jobs:
                docs._check(cancelled)
                if plan is None or not summarize(status)['known']:
                    writer.writerow([csv_cell(v) for v in (jid,
                        plan.context.job_uid if plan else '',plan.relative if plan else '',
                        '', 'unknown',None,None,error or 'Ingen verifisert indeksdekning','')])
                    unknown+=1
                    continue
                with docs._read(plan,cancelled,deep=True) as (conn,_,__):
                    conn.execute('BEGIN')
                    where=' WHERE status=?' if state else ''
                    for row in conn.execute('SELECT relative,status,size,chars,detail,sha256 FROM files'+where+' ORDER BY id',
                                            (state,) if state else ()):
                        docs._check(cancelled)
                        writer.writerow([csv_cell(v) for v in (jid,plan.context.job_uid,plan.relative,*row)])
                        count+=1
            docs._check(cancelled)
        return count,unknown
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def queue_retry(plan, ids, *, cancelled=None, progress=None):
    """Reset only explicitly chosen retryable rows; keep prior state atomically.

    The ordinary A280 start/continue path remains the only extractor.
    """
    ids = tuple(dict.fromkeys(ids))
    if not ids or any(type(i) is not int or not 1 <= i <= len(plan.entries) for i in ids):
        raise ValueError('Velg konkrete dokumentoppføringer')
    if docs.make_plan(plan.context,limits=plan.limits,cancelled=cancelled,progress=progress).binding != plan.binding:
        raise docs.IndexError('Inventaret er endret – åpne ny revisjon')
    path = docs._path(plan)
    if path is None or not path.is_file():
        raise docs.IndexError('Dokumentindeks mangler')
    with docs._lock(path.parent):
        if docs.linked(path) or not path.is_file():
            raise docs.IndexError('Utrygg dokumentindeks')
        access._no_sqlite_sidecars(path)
        with closing(sqlite3.connect(path,timeout=0)) as conn:
            conn.execute('PRAGMA trusted_schema=OFF')
            conn.execute('BEGIN IMMEDIATE')
            docs._validate(conn,plan,deep=True,cancelled=cancelled)
            rows = []
            for ident in ids:
                docs._check(cancelled)
                entry = plan.entries[ident-1]
                row = conn.execute('SELECT status,sha256,chars,detail,seconds FROM files WHERE id=?',(ident,)).fetchone()
                if (not row or row[0] not in RETRYABLE or docs._initial(entry,plan.limits)[0]!='pending'
                        or not can_retry(row[0],row[1],row[3])):
                    raise docs.IndexError('Oppføring kan ikke prøves på nytt under samme policy')
                if row[1]:
                    stamp = access._fingerprint(plan.context.source_root,entry.relative,cancelled)
                    if stamp.digest != row[1] or stamp.signature != entry.signature:
                        raise docs.IndexError('Dokumentets bytes er endret; behold tidligere revisjon')
                else:
                    # No prior readable bytes exist to compare. Exact report/inventory
                    # and signature remain mandatory; run computes the first hash.
                    docs._verify_read_failure(plan.context,entry)
                rows.append((ident,*row))
            with conn:
                conn.execute('''CREATE TABLE IF NOT EXISTS retry_history_a20
                    (attempt INTEGER PRIMARY KEY, file_id INTEGER NOT NULL, utc TEXT NOT NULL,
                     status TEXT NOT NULL, sha256 TEXT NOT NULL, chars INTEGER NOT NULL,
                     detail TEXT NOT NULL, seconds REAL NOT NULL)''')
                for ident,old,digest,chars,reason,seconds in rows:
                    docs._check(cancelled)
                    conn.execute('INSERT INTO retry_history_a20(file_id,utc,status,sha256,chars,detail,seconds) VALUES (?,?,?,?,?,?,?)',
                                 (ident,docs._utc(),old,digest,chars,reason,seconds))
                    conn.execute("UPDATE files SET status='pending',sha256='',chars=0,detail='',seconds=0 WHERE id=?",(ident,))
                docs._set(conn,state='paused',updated_at=docs._utc(),current='',message='Valgte utelatelser klargjort for nytt forsøk')
    return len(ids)


def retry_history(plan, ident, cancelled=None):
    entry_row(plan, ident, cancelled)
    with docs._read(plan,cancelled) as (conn,_,__):
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        history = list(conn.execute('SELECT utc,status,sha256,detail,seconds FROM retry_history_a20 WHERE file_id=? ORDER BY attempt',
                                    (ident,))) if 'retry_history_a20' in tables else []
        if 'read_attempts_a2' in tables:
            import json
            for (detail,) in conn.execute('SELECT detail FROM read_attempts_a2 WHERE file_id=? ORDER BY attempt_id',(ident,)):
                record=json.loads(detail)
                history.append((record['utc'],'source_access','',detail,0))
        return tuple(sorted(history,key=lambda row:row[0]))


def inspect_jobs(selections, *, limits, cancelled=None, progress=None):
    """Inspect independently; missing/offline jobs remain visible as unknown."""
    from app.insight_preparation_v027_a52 import prepare_job
    result = []
    for selection in selections:
        docs._check(cancelled)
        try:
            if progress: progress('Leser dekning for '+selection.job_id)
            prepared = prepare_job(selection, cancelled=cancelled, progress=progress)
            if prepared.context is None:
                raise ValueError(prepared.message)
            plan = docs.make_plan(prepared.context,limits=limits,cancelled=cancelled,progress=progress)
            status = docs.status(plan,cancelled=cancelled,deep=True)
            result.append((selection.job_id,plan,status,''))
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            docs._check(cancelled)
            result.append((selection.job_id,None,None,str(exc)))
    return result
