"""Guided projection of the existing, revision-bound KS index (no new ledger)."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from app import validation_workspace_v030_a1 as validation
from app import validation_presentation_v030_a2 as presentation
from app.validation_findings_v031_a4 import levels, context
from app import professional_review_themes_v032_a1 as themes

PAGE_SIZE = 50
GROUP_BATCH_SIZE = 100
# Compatibility name: maximum confirmed batch, not maximum group size.
GROUP_LIMIT = GROUP_BATCH_SIZE
PRIORITY_LIMIT = 100
REVIEW_FILTERS = (
    ('Ikke ferdig vurdert', 'open'), ('Alle', 'all'),
    ('Ikke vurdert', 'new'), ('Vurdert (inkl. avklaring)', 'reviewed'), ('Med merknad', 'commented'),
    ('Krever avklaring', 'clarification'), ('Ferdig vurdert', 'done'),
)
ORDERS = (('Alvorligste først', 'severity'), ('Arkivstruktur (1–9)', 'level'),
          ('Arkivdel', 'part'), ('Kilde / test-ID', 'source'), ('Kilderekkefølge', 'original'), ('Egen prioritert rekkefølge', 'priority'))
SEVERITIES = (('Alle kildestatuskoder', 'all'), ('Feil', 'ERROR'), ('Advarsel', 'WARNING'),
              ('Krever vurdering', 'REVIEW'), ('Merknad / info', 'note'), ('Andre / ukjente', 'other'))


def review_matches(status, selected):
    return {'all': True, 'open': not status or status == 'requires_clarification',
            'new': not status, 'reviewed': bool(status),
            'clarification': status == 'requires_clarification', 'commented': bool(status),
            'done': bool(status) and status != 'requires_clarification'}[selected]


def group_id(group):
    return sha256(json.dumps(group, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def preference_key(session):
    # Client-side navigation only; no archive data, comments or status in QSettings.
    index = session.qa_index or {}
    return 'qt/v031_a6_review/' + group_id((index.get('job_uid') or getattr(getattr(session,'snapshot',None),'job_uid',None), session.report_sha,
        index.get('index_sha256'), index.get('fingerprint')))


def priority_keys(value):
    if not isinstance(value,(list,tuple)):return []
    return list(dict.fromkeys(k for k in value[:PRIORITY_LIMIT]
        if isinstance(k,str) and len(k)==64 and all(c in '0123456789abcdef' for c in k)))


def bookmark_key(uid, report_sha):
    return 'qt/v031_a14_bookmark/'+group_id((uid,report_sha))


def bookmark_label(raw, parts):
    cursor=safe_cursor(raw,parts)
    level=cursor['level']
    area=(('Oversikt' if cursor['mode']=='structure' else 'Alle hovedområder') if level==0 else 'Tverrgående' if level==-1 else validation.LEVELS[level])
    return ('Avviksvei' if cursor['mode']=='findings' else 'Strukturvei')+' · '+area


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
                level=integer('level',-1,9,0),
                status=choice('status',dict((v,k) for k,v in REVIEW_FILTERS),'open'),
                severity=choice('severity',dict((v,k) for k,v in SEVERITIES),'all'),
                order=choice('order',dict((v,k) for k,v in ORDERS),'level'),
                group=digest('group'), key=digest('key'), page=integer('page',0,10**9,0),
                index=integer('index',0,PAGE_SIZE-1,0),
                priorities=priority_keys(raw.get('priorities')),auto_advance=raw.get('auto_advance') is True,
                group_page=integer('group_page',0,10**9,0),group_index=integer('group_index',0,PAGE_SIZE-1,0))


def entry_cursor(raw, parts, *, mode=None, part='', level=None):
    """Explicit fresh entry ignores saved navigation, resume restores it.

    Scope-specific specialist entries remain explicit; an absent/invalid
    saved cursor falls back to Oversikt in the whole extraction.
    """
    if mode is None:
        return safe_cursor(raw,parts)
    cursor=safe_cursor(None,parts)
    prefs=safe_cursor(raw,parts)
    cursor.update(priorities=prefs['priorities'],auto_advance=prefs['auto_advance'])
    cursor['mode']=mode
    cursor['level']=0
    if mode=='structure' and type(level) is int and 0 <= level <= 9:cursor['level']=level
    if part and part in parts:
        cursor['part']=part
        if mode=='structure' and level is None:cursor['level']=2
    return cursor


def is_a33_unassigned(row, known):
    """Exact A33 population: only a unique directly recorded part counts."""
    from noark5_workflow.reporting.professional_status_v027_a33 import _scope_for_part, UNASSIGNED
    return _scope_for_part(row.get('archive_part_id'), known) == UNASSIGNED


def query(db, *, parts, mapping, version, reviews, part='', level=0, status='open',
          severity='all', order='severity', group='', grouped=True, page=0, anchor='', priorities=(), cancelled=None, unassigned=False, page_size=PAGE_SIZE, metadata=None):
    """Read-only full-scope counts and bounded pages, not a list of all objects.

    Groups default to source-specific; verified aggregate status themes may
    coordinate two sources. Counts always count original KS rows, not
    unique objects. Multi-level routing never duplicates rows in whole scope.
    """
    if part and part not in parts: raise ValueError('Ikke entydig arkivdel')
    if unassigned and part: raise ValueError('Uforenlige omfangsvalg')
    if type(level) is not int or not -1 <= level <= 9: raise ValueError('Ugyldig hovedområde')
    if status not in dict((v,k) for k,v in REVIEW_FILTERS): raise ValueError('Ugyldig statusfilter')
    if severity not in dict((v,k) for k,v in SEVERITIES): raise ValueError('Ugyldig kildestatus')
    if order not in dict((v,k) for k,v in ORDERS): raise ValueError('Ugyldig rekkefølge')
    if type(page_size) is not int or not 1<=page_size<=GROUP_BATCH_SIZE: raise ValueError('Ugyldig sidestørrelse')
    if type(page) is not int or page < 0: raise ValueError('Ugyldig side')
    ranks={key:i for i,key in enumerate(priority_keys(priorities))}
    known=set(parts)
    part_order={p:i for i,p in enumerate(parts)}
    def rv(key): return (reviews.get(key) or {}).get('status') or ''
    def route(raw): return levels(json.loads(raw),mapping,version)
    def at_level(raw):
        targets=route(raw)
        return int(targets==(0,) if level==-1 else level in targets)
    linked={}
    def group_json(raw):
        row=json.loads(raw)
        return json.dumps(linked.get(row.get('finding_key'),{}).get('group') or presentation.finding_group(row),ensure_ascii=False,separators=(',', ':'))
    def part_rank(raw):
        return part_order.get(presentation.scope_binding(json.loads(raw),known)[0],len(parts))
    conditions=[];args=[]
    if unassigned: conditions.append('a33_unassigned(payload)=1')
    if part: conditions.append('part_id(payload)=?');args.append(part)
    if level: conditions.append('at_level(payload)=1')
    if severity=='note': conditions.append("severity IN ('NOTE','INFORMATION')")
    elif severity=='other': conditions.append("severity NOT IN ('ERROR','WARNING','REVIEW','NOTE','INFORMATION')")
    elif severity!='all': conditions.append('severity=?');args.append(severity)
    base=' WHERE '+' AND '.join(conditions) if conditions else ''
    order_sql={'severity':'priority,ordinal','level':'level_rank(payload),priority,ordinal',
               'part':'part_rank(payload),priority,ordinal','source':'source,test_id,priority,ordinal',
               'original':'ordinal','priority':'user_rank(payload),priority,ordinal'}[order]
    group_order={'severity':'min(priority),count(*) DESC,g',
                 'level':'min(level_rank(payload)),min(priority),g',
                 'part':'min(part_rank(payload)),min(priority),g',
                 'source':'min(source),min(test_id),min(priority),g',
                 'original':'min(ordinal),g','priority':'min(user_rank(payload)),min(priority),count(*) DESC,g'}[order]
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        conn.set_progress_handler(lambda:int(bool(cancelled and cancelled())),1000)
        if not unassigned and severity in ('all','ERROR') and level in (0,5,6,7):
            linked=themes.connections(conn,metadata,known,version,part)
        linked_groups={group_id(v['group']):v for v in linked.values()}
        for name,n,fn in (
            ('part_id',1,lambda r:presentation.scope_binding(json.loads(r),known)[0]),
            ('a33_unassigned',1,lambda r:int(is_a33_unassigned(json.loads(r),known))),
            ('part_rank',1,part_rank),('level_rank',1,lambda r:min(route(r))),
            ('at_level',1,at_level),('review_status',1,rv),
            ('matches_status',1,lambda k:int(bool((reviews.get(k) or {}).get('comment','').strip()) if status=='commented' else review_matches(rv(k),status))),
            ('user_rank',1,lambda r:ranks.get(group_id(json.loads(group_json(r))),PRIORITY_LIMIT)),
            ('group_json',1,group_json),('group_hash',1,lambda r:group_id(json.loads(group_json(r))))):
            conn.create_function(name,n,fn,deterministic=True)
        conn.set_progress_handler(lambda:int(bool(cancelled and cancelled())),1000)
        totals=dict(conn.execute('SELECT review_status(finding_key),count(*) FROM findings'+base+' GROUP BY 1',args))
        codes=dict(conn.execute('SELECT severity,count(*) FROM findings'+base+' GROUP BY severity',args))
        base_args=tuple(args)
        group_total=conn.execute('SELECT count(*) FROM (SELECT group_json(payload) FROM findings'+base+' GROUP BY 1)',base_args).fetchone()[0]
        group_counts = {}
        prior_review = None
        if group and not grouped:
            clause = ' AND ' if base else ' WHERE '
            group_counts = dict(conn.execute('SELECT review_status(finding_key),count(*) FROM findings'+base+
                clause+'group_hash(payload)=? GROUP BY 1', (*base_args, group)))
            if group in linked_groups:
                # Reuse a previous complete, uniform DWM batch if only the
                # explicitly coordinated Arkade source is still unreviewed.
                prior=None; seen=0; valid=True; ark_new=0
                for key,source in conn.execute('SELECT finding_key,source FROM findings'+base+
                        clause+'group_hash(payload)=?',(*base_args,group)):
                    ev=reviews.get(key) or {}
                    if source==themes.ARK:
                        ark_new+=int(not ev);continue
                    if source!=themes.DWM or not ev.get('group_review'):
                        valid=False;break
                    cur={k:ev.get(k) for k in ('group_review','status','comment','author','include_in_ks','include_in_depot')}
                    if prior is None:prior=cur
                    elif prior!=cur:valid=False;break
                    seen+=1
                if valid and prior and seen==linked_groups[group]['count'] and ark_new==1:
                    prior_review=prior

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
                    if group_id(json.loads(g))==anchor:page=pos//page_size;break
            else:
                candidates=conn.execute('SELECT finding_key FROM findings'+where+' ORDER BY '+order_sql,args)
                for pos,(k,) in enumerate(candidates):
                    if k==anchor:page=pos//page_size;break
        page=min(page,max(0,(total-1)//page_size))
        if grouped:
            rows=conn.execute('SELECT group_json(payload) AS g,count(*),min(ordinal) FROM findings'+where+
                              ' GROUP BY g ORDER BY '+group_order+' LIMIT ? OFFSET ?',(*args,page_size,page*page_size)).fetchall()
            output=[dict(group=json.loads(g),key=group_id(json.loads(g)),count=n,
                         scope_total=0,unreviewed=0,clarification=0,done=0,severity=json.loads(g)[4]) for g,n,_ in rows]
            if rows:
                lookup={g:r for (g,_,_),r in zip(rows,output)}
                clause=' AND ' if base else ' WHERE '
                placeholders=','.join('?' for _ in rows)
                for g,state,source,n in conn.execute('SELECT group_json(payload),review_status(finding_key),source,count(*) FROM findings'+
                    base+clause+'group_json(payload) IN ('+placeholders+') GROUP BY 1,2,3',
                    (*base_args,*lookup)):
                    r=lookup[g];r['scope_total']+=n
                    field='unreviewed' if not state else 'clarification' if state=='requires_clarification' else 'done'
                    r[field]+=n
                    by_source=r.setdefault('source_states',{}).setdefault(source,{'done':0,'clarification':0,'unreviewed':0})
                    by_source[field]+=n
                # Aggregate only distinct current notes for visible groups; do not
                # copy one common note for every member. Include mixed assessments.
                notes={g:{} for g in lookup}
                edits={g:{} for g in lookup}
                edit_notes={g:{} for g in lookup}
                for g,k in conn.execute('SELECT group_json(payload),finding_key FROM findings'+base+clause+
                        'group_json(payload) IN ('+placeholders+')',(*base_args,*lookup)):
                    ev=reviews.get(k) or {}
                    comment=ev.get('comment') or ''
                    batch=ev.get('group_review') or {}
                    if batch.get('id'):
                        edits[g][batch['id']]=edits[g].get(batch['id'],0)+1
                        edit_notes[g].setdefault(batch['id'],comment[:140])
                    if not comment:continue
                    note_key=(ev.get('status',''),comment)
                    bucket=notes[g]
                    if note_key in bucket:bucket[note_key]+=1
                    elif len(bucket)<50:bucket[note_key]=1
                    else:lookup[g]['notes_truncated']=True
                for g,r in lookup.items():
                    r['notes']=[dict(status=k[0],comment=k[1],count=n) for k,n in notes[g].items()]
                    r['edit_batches']=edits[g]
                    r['edit_batch_notes']=edit_notes[g]
                for r,(_,_,ordinal) in zip(output,rows):
                    sample=conn.execute('SELECT payload FROM findings WHERE ordinal=?',(ordinal,)).fetchone()
                    r.update(themes.describe(r['group'],r['scope_total'],version,linked_groups.get(r['key']),json.loads(sample[0]).get('message','') if sample else ''))
                    r['coordinated']=r['key'] in linked_groups
                    display=r['source_states'].get(themes.DWM,{}) if r['coordinated'] else r
                    r['display_counts']={k:display.get(k,0) for k in ('done','clarification','unreviewed')}
                    r['display_total']=sum(r['display_counts'].values())
                    if r['coordinated']:
                        ark=r['source_states'].get(themes.ARK,{})
                        r['sources']+=' · '+('ikke vurdert' if ark.get('unreviewed') else 'avklaring' if ark.get('clarification') else 'vurdert')
                        if ark.get('unreviewed')==1 and not display.get('unreviewed') and display.get('done',0)+display.get('clarification',0)==linked_groups[r['key']]['count']:
                            r['basis']+=' Kun Arkade-kildeposten gjenstår; åpne samlet vurdering for å kontrollere om tidligere merknad kan videreføres.'
        else:
            rows=conn.execute('SELECT finding_key,payload FROM findings'+where+' ORDER BY '+order_sql+
                              ' LIMIT ? OFFSET ?',(*args,page_size,page*page_size)).fetchall()
            from noark5_workflow.reporting.qa_paged_review_v023_a12 import finding_key
            output=[]
            for key,raw in rows:
                row=json.loads(raw)
                if row.get('finding_key')!=key or finding_key(row)!=key:
                    raise ValueError('KS-funnets identitet stemmer ikke')
                event=reviews.get(key) or {}
                row.update(review_status=rv(key),review_comment=event.get('comment') or '',
                           include_in_ks=event.get('include_in_ks',True),include_in_depot=event.get('include_in_depot',True),
                           review_group=event.get('group_review'),review_event_id=event.get('event_id',''),
                           review_text_correction=event.get('text_correction'))
                row['_a4_context']=context(row,version,mapping)
                mapped_group=group_id(linked[key]['group']) if key in linked else group_id(presentation.finding_group(row))
                if mapped_group in linked_groups:row['_coordinated_group']=mapped_group
                row['_validation_part_id'],row['_validation_scope_kind']=presentation.scope_binding(row,known)
                output.append(row)
    return dict(page=page,total=total,rows=output,grouped=grouped,scope_total=sum(totals.values()),
                unreviewed=totals.get('',0), clarification=totals.get('requires_clarification',0),
                reviewed=sum(totals.values())-totals.get('',0),
                done=sum(totals.values())-totals.get('',0)-totals.get('requires_clarification',0),
                scope_group_total=group_total,severity=codes,group_counts=group_counts,
                coordination=linked_groups.get(group) if group else None, prior_review=prior_review)


def page(session, *, cancelled=None, **params):
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index, load_review_events
    validation.check_revision(session,cancelled)
    if not session.qa_index: raise ValueError(session.qa_error or 'KS-grunnlag utilgjengelig')
    root,db=_open_index(session.snapshot.work,session.qa_index)
    reviews=load_review_events(root,session.qa_index)
    return query(db,parts=dict(session.choices),mapping=session.mapping,version=session.version,
                 reviews=reviews,cancelled=cancelled,metadata=session.qa_index,**params)


def structure_summary(session, part, level):
    rows=validation.count_rows(session.snapshot.report,part,(),session.report_rel,session.report_sha)
    rows=validation.inventory_total_rows(rows,session.inventory,part)
    return ' · '.join(f'{row.label}: {row.value}' for row in rows if row.target==level or level==0)


def specialist_actions(level):
    """A single, level-specific entrance to each existing specialist."""
    return (1 <= level <= 8, level in (0,8,9), level == 9)


def preview_group_batch(session, *, part, level, severity, group, cancelled=None, collective=False):
    """Select the next bounded batch, never an implicit entire large group."""
    if not group or (not part and not collective):
        raise ValueError('Velg én entydig arkivdel og én funngruppe.')
    result=page(session,part=part,level=level,severity=severity,group=group,
                grouped=False,status='new',page_size=GROUP_BATCH_SIZE,cancelled=cancelled)
    rows=result['rows']
    total=result['total']
    if not total or len(rows)!=min(total,GROUP_BATCH_SIZE):
        raise ValueError('Ingen komplett forhåndsvisning av uvurderte funn.')
    if any(((part and r['_validation_part_id']!=part) or not r['_validation_part_id']
           or r['_validation_scope_kind']!='direct') and not (collective and r.get('_coordinated_group')==group and (not part or r['_validation_part_id']==part)) for r in rows):
        raise ValueError('Alle valgte funn må ha direkte dokumentert arkivdelkobling. Vurder enkeltvis.')
    if any((r.get('_coordinated_group') or group_id(presentation.finding_group(r)))!=group or r.get('review_status') for r in rows):
        raise ValueError('Uentydig funngruppe eller endret vurderingsstatus.')
    keys=[r['finding_key'] for r in rows]
    if len(set(keys))!=len(keys):
        raise ValueError('Duplisert funnidentitet i valgt pulje.')
    meta=session.qa_index
    binding=dict(job_uid=meta['job_uid'],report_sha=session.report_sha,
                 index_sha=meta['index_sha256'],fingerprint=meta['snapshot_fingerprint'],arkade_sha=meta.get('arkade_source_sha256'),
                 part=part,level=level,severity=severity,group=group,collective=collective)
    if collective:
        binding['group_counts']=result['group_counts']
        if result.get('prior_review'):binding['prior_review']=result['prior_review']
        if result.get('coordination'):
            c=result['coordination']
            binding['coordination']={**{k:c[k] for k in ('count','test_id','basis')},
                'title':themes.describe(c['group'],c['count']+1,session.version,c)['title']}
    return dict(rows=rows,keys=keys,total=total,binding=binding)


def group_preview(session, *, part, level, severity, group, cancelled=None):
    """Compatibility accessor for the explicitly chosen batch rows."""
    return preview_group_batch(session,part=part,level=level,severity=severity,group=group,
                               cancelled=cancelled)['rows']


def save_group(session, expected_keys, *, part, level, severity, group, values,
               expected_plan=None, cancelled=None, progress=None, collective=False):
    """Explicit batch confirmation; same A13 individual events and optional group identity."""
    from noark5_workflow.reporting.qa_review_v021_a13 import review_writer
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _save_group_batch_locked
    from noark5_workflow.reporting.qa_review_labels import STATUSES
    from uuid import uuid4
    if collective and (expected_plan is None or values.get('status') not in STATUSES):
        raise ValueError('Samlet vurdering krever bekreftet forhåndsvisning og gyldig status.')
    if not collective and values.get('status')!='requires_clarification':
        raise ValueError('Gruppebehandling kan bare markere behov for avklaring.')
    expected_keys=list(expected_keys)
    def stopped():
        return dict(saved=0,total=len(expected_keys),error='Avbrutt før lagring.')
    if cancelled and cancelled():return stopped()
    params=dict(part=part,level=level,severity=severity,group=group,collective=collective)
    with review_writer(session.snapshot.work):
        if progress:progress('Verifiserer valgt pulje og vurderingshistorikk …')
        try:
            plan=preview_group_batch(session,**params,cancelled=cancelled)
        except (ValueError,sqlite3.Error,InterruptedError):
            if cancelled and cancelled():return stopped()
            raise
        if plan['keys']!=expected_keys or (expected_plan is not None and
                any(plan[k]!=expected_plan[k] for k in ('total','binding','keys'))):
            raise ValueError('Funngruppen eller kilderevisjonen er endret siden forhåndsvisning. Ingen lagring.')
        meta=session.qa_index
        snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                  'work_identity':{'job_uid':meta['job_uid']},
                  'evidence_manifest':[{'kind':'dwm_depot','path':session.report_rel,'sha256':session.report_sha}]}
        group_review = dict(id=uuid4().hex, planned_count=len(plan['rows']),
                            group_key=group, part=part, level=level, severity=severity) if collective else None
        prior=plan['binding'].get('prior_review')
        reuse=bool(group_review and prior and len(plan['rows'])==1
                   and plan['rows'][0]['source']==themes.ARK
                   and values['user'].as_dict()==prior['author']
                   and all(values.get(k)==prior[k] for k in ('status','comment','include_in_ks','include_in_depot')))
        if reuse:
            # The original batch metadata remains immutable. A new source
            # event explicitly joins its identical prior assessment.
            group_review=prior['group_review']
        if group_review and not reuse and plan['binding'].get('coordination'):
            group_review['coordination']=plan['binding']['coordination']
        return _save_group_batch_locked(session.snapshot.work,snapshot,meta,plan['rows'],
                    values=values,group_review=group_review,extend_existing=reuse,cancelled=cancelled,progress=progress,
                    verify_revision=lambda:validation.check_revision(session))
