"""Guided projection of the existing, revision-bound KS index (no new ledger)."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from app import validation_workspace_v030_a1 as validation
from app import validation_presentation_v030_a2 as presentation
from app.validation_findings_v031_a4 import levels, context

PAGE_SIZE = 50
REVIEW_FILTERS = (
    ('Ikke ferdig vurdert', 'open'), ('Alle', 'all'),
    ('Ikke vurdert', 'new'), ('Vurdert (inkl. avklaring)', 'reviewed'),
    ('Krever avklaring', 'clarification'), ('Ferdig vurdert', 'done'),
)
ORDERS = (('Alvorligste først', 'severity'), ('Hovedområde', 'level'),
          ('Arkivdel', 'part'), ('Kilde / test-ID', 'source'), ('Kilderekkefølge', 'original'))
SEVERITIES = (('Alle kildestatuskoder', 'all'), ('Feil', 'ERROR'), ('Advarsel', 'WARNING'),
              ('Krever vurdering', 'REVIEW'), ('Merknad / info', 'note'), ('Andre / ukjente', 'other'))


def review_matches(status, selected):
    return {'all': True, 'open': not status or status == 'requires_clarification',
            'new': not status, 'reviewed': bool(status),
            'clarification': status == 'requires_clarification',
            'done': bool(status) and status != 'requires_clarification'}[selected]


def group_id(group):
    return sha256(json.dumps(group, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def preference_key(session):
    # Client-side navigation only; no archive data, comments or status in QSettings.
    index = session.qa_index or {}
    return 'qt/v031_a6_review/' + group_id((index.get('job_uid') or getattr(getattr(session,'snapshot',None),'job_uid',None), session.report_sha,
        index.get('index_sha256'), index.get('fingerprint')))


def safe_cursor(raw, parts):
    """Only known, bounded navigation fields are restored."""
    if isinstance(raw, str):
        try: raw = json.loads(raw)
        except ValueError: raw = {}
    if not isinstance(raw, dict): raw = {}
    def choice(key, options, fallback):
        value=raw.get(key)
        return value if isinstance(value,str) and value in options else fallback
    def integer(key, low, high, fallback):
        value=raw.get(key)
        return value if type(value) is int and low <= value <= high else fallback
    def digest(key):
        value=raw.get(key)
        return value if isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value) else ''
    return dict(mode=choice('mode',('structure','findings'),'structure'),
                part=choice('part',('',*parts),''),
                level=integer('level',-1,9,1),
                status=choice('status',dict((v,k) for k,v in REVIEW_FILTERS),'open'),
                severity=choice('severity',dict((v,k) for k,v in SEVERITIES),'all'),
                order=choice('order',dict((v,k) for k,v in ORDERS),'severity'),
                group=digest('group'), key=digest('key'), page=integer('page',0,10**9,0),
                index=integer('index',0,PAGE_SIZE-1,0))


def entry_cursor(raw, parts, *, mode=None, part='', level=None):
    """Explicit fresh entry ignores saved navigation, resume restores it.

    Scope-specific specialist entries remain explicit; an absent/invalid
    saved cursor falls back to Arkiv in the whole extraction.
    """
    if mode is None:
        return safe_cursor(raw,parts)
    cursor=safe_cursor(None,parts)
    cursor['mode']=mode
    cursor['level']=1 if mode=='structure' else 0
    if mode=='structure' and type(level) is int and 1 <= level <= 9:cursor['level']=level
    if part and part in parts:
        cursor['part']=part
        if mode=='structure':cursor['level']=2
    return cursor


def query(db, *, parts, mapping, version, reviews, part='', level=0, status='open',
          severity='all', order='severity', group='', grouped=True, page=0, anchor='', cancelled=None):
    """Read-only full-scope counts and bounded pages, not a list of all objects.

    Groups are source-specific, and group counts count original KS rows, not
    unique objects. Multi-level routing never duplicates rows in whole scope.
    """
    if part and part not in parts: raise ValueError('Ikke entydig arkivdel')
    if type(level) is not int or not -1 <= level <= 9: raise ValueError('Ugyldig hovedområde')
    if status not in dict((v,k) for k,v in REVIEW_FILTERS): raise ValueError('Ugyldig statusfilter')
    if severity not in dict((v,k) for k,v in SEVERITIES): raise ValueError('Ugyldig kildestatus')
    if order not in dict((v,k) for k,v in ORDERS): raise ValueError('Ugyldig rekkefølge')
    if type(page) is not int or page < 0: raise ValueError('Ugyldig side')
    known=set(parts)
    part_order={p:i for i,p in enumerate(parts)}
    def rv(key): return (reviews.get(key) or {}).get('status') or ''
    def route(raw): return levels(json.loads(raw),mapping,version)
    def at_level(raw):
        targets=route(raw)
        return int(targets==(0,) if level==-1 else level in targets)
    def group_json(raw):
        return json.dumps(presentation.finding_group(json.loads(raw)),ensure_ascii=False,separators=(',', ':'))
    def part_rank(raw):
        return part_order.get(presentation.scope_binding(json.loads(raw),known)[0],len(parts))
    conditions=[];args=[]
    if part: conditions.append('part_id(payload)=?');args.append(part)
    if level: conditions.append('at_level(payload)=1')
    if severity=='note': conditions.append("severity IN ('NOTE','INFORMATION')")
    elif severity=='other': conditions.append("severity NOT IN ('ERROR','WARNING','REVIEW','NOTE','INFORMATION')")
    elif severity!='all': conditions.append('severity=?');args.append(severity)
    base=' WHERE '+' AND '.join(conditions) if conditions else ''
    order_sql={'severity':'priority,ordinal','level':'level_rank(payload),priority,ordinal',
               'part':'part_rank(payload),priority,ordinal','source':'source,test_id,priority,ordinal',
               'original':'ordinal'}[order]
    group_order={'severity':'min(priority),count(*) DESC,g',
                 'level':'min(level_rank(payload)),min(priority),g',
                 'part':'min(part_rank(payload)),min(priority),g',
                 'source':'min(source),min(test_id),min(priority),g',
                 'original':'min(ordinal),g'}[order]
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        for name,n,fn in (
            ('part_id',1,lambda r:presentation.scope_binding(json.loads(r),known)[0]),
            ('part_rank',1,part_rank),('level_rank',1,lambda r:min(route(r))),
            ('at_level',1,at_level),('review_status',1,rv),
            ('matches_status',1,lambda k:int(review_matches(rv(k),status))),
            ('group_json',1,group_json),('group_hash',1,lambda r:group_id(json.loads(group_json(r))))):
            conn.create_function(name,n,fn,deterministic=True)
        conn.set_progress_handler(lambda:int(bool(cancelled and cancelled())),1000)
        totals=dict(conn.execute('SELECT review_status(finding_key),count(*) FROM findings'+base+' GROUP BY 1',args))
        codes=dict(conn.execute('SELECT severity,count(*) FROM findings'+base+' GROUP BY severity',args))
        conditions.append('matches_status(finding_key)=1')
        if group and not grouped: conditions.append('group_hash(payload)=?');args.append(group)
        where=' WHERE '+' AND '.join(conditions)
        if grouped:
            total=conn.execute('SELECT count(*) FROM (SELECT group_json(payload) FROM findings'+where+' GROUP BY 1)',args).fetchone()[0]
        else:
            total=conn.execute('SELECT count(*) FROM findings'+where,args).fetchone()[0]
        if anchor:
            # Re-find a stable selection even when other reviews made rows
            # disappear from earlier pages since the previous session.
            if grouped:
                candidates=conn.execute('SELECT group_json(payload) AS g FROM findings'+where+
                                        ' GROUP BY g ORDER BY '+group_order,args)
                for pos,(g,) in enumerate(candidates):
                    if group_id(json.loads(g))==anchor:page=pos//PAGE_SIZE;break
            else:
                candidates=conn.execute('SELECT finding_key FROM findings'+where+' ORDER BY '+order_sql,args)
                for pos,(k,) in enumerate(candidates):
                    if k==anchor:page=pos//PAGE_SIZE;break
        page=min(page,max(0,(total-1)//PAGE_SIZE))
        if grouped:
            rows=conn.execute('SELECT group_json(payload) AS g,count(*) FROM findings'+where+
                              ' GROUP BY g ORDER BY '+group_order+' LIMIT ? OFFSET ?',(*args,PAGE_SIZE,page*PAGE_SIZE)).fetchall()
            output=[dict(group=json.loads(g),key=group_id(json.loads(g)),count=n) for g,n in rows]
        else:
            rows=conn.execute('SELECT finding_key,payload FROM findings'+where+' ORDER BY '+order_sql+
                              ' LIMIT ? OFFSET ?',(*args,PAGE_SIZE,page*PAGE_SIZE)).fetchall()
            from noark5_workflow.reporting.qa_paged_review_v023_a12 import finding_key
            output=[]
            for key,raw in rows:
                row=json.loads(raw)
                if row.get('finding_key')!=key or finding_key(row)!=key:
                    raise ValueError('KS-funnets identitet stemmer ikke')
                event=reviews.get(key) or {}
                row.update(review_status=rv(key),review_comment=event.get('comment') or '',
                           include_in_ks=event.get('include_in_ks',True),include_in_depot=event.get('include_in_depot',True))
                row['_a4_context']=context(row,version,mapping)
                row['_validation_part_id'],row['_validation_scope_kind']=presentation.scope_binding(row,known)
                output.append(row)
    return dict(page=page,total=total,rows=output,grouped=grouped,scope_total=sum(totals.values()),
                unreviewed=totals.get('',0), clarification=totals.get('requires_clarification',0),
                reviewed=sum(totals.values())-totals.get('',0),severity=codes)


def page(session, *, cancelled=None, **params):
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, load_review_events
    validation.check_revision(session,cancelled)
    if not session.qa_index: raise ValueError(session.qa_error or 'KS-grunnlag utilgjengelig')
    root,db=_open_index(session.snapshot.work,session.qa_index)
    reviews=load_review_events(root,session.qa_index)
    return query(db,parts=dict(session.choices),mapping=session.mapping,version=session.version,
                 reviews=reviews,cancelled=cancelled,**params)


def structure_summary(session, part, level):
    rows=validation.count_rows(session.snapshot.report,part,(),session.report_rel,session.report_sha)
    rows=validation.inventory_total_rows(rows,session.inventory,part)
    return ' · '.join(f'{row.label}: {row.value}' for row in rows if row.target==level or level==0)


def specialist_actions(level):
    """A single, level-specific entrance to each existing specialist."""
    return (1 <= level <= 8, level == 8, level == 9)
