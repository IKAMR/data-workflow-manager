"""Explicit, descriptive context analysis over exact KS source objects.
No role attribution from free text, no new test and no new assessment ledger.
"""
from collections import defaultdict
from contextlib import closing
from uuid import uuid4
import sqlite3
import re

from . import professional_review_v031_a6 as review
from . import validation_workspace_v030_a1 as validation
from . import xml_insight_v032_a35 as xml
from . import detail_viewer_v027_a48 as viewer

MAX_CONTEXT=1000
# Each dimension is an explicit path on the nearest owner of that kind.
# No fallback from saksansvarlig to saksbehandler, or from flyt role to leader.
DIMENSIONS={
    'Arkivdel':('arkivdel',('tittel',)),
    'Klasse':('klasse',('klasseID',)),
    'Saksansvarlig (M306)':('mappe',('saksansvarlig',)),
    'Administrativ enhet – sak (M305)':('mappe',('administrativEnhet',)),
    'Saksbehandler – journalpost (M307)':('registrering',('saksbehandler',)),
    'Saksbehandler – korrespondansepart (M307)':('registrering',('korrespondansepart','saksbehandler')),
    'Administrativ enhet – journalpost (M305)':('registrering',('administrativEnhet',)),
    'Administrativ enhet – korrespondansepart (M305)':('registrering',('korrespondansepart','administrativEnhet')),
    'Saksstatus':('mappe',('saksstatus',)),
    'Journalstatus':('registrering',('journalstatus',)),
    'Avskrivningsmåte':('registrering',('avskrivning','avskrivningsmaate')),
    'Avskrevet av (M618)':('registrering',('avskrivning','avskrevetAv')),
    'Dokumentflyt – fra (M665)':('registrering',('dokumentflyt','flytFra')),
    'Dokumentflyt – til (M660)':('registrering',('dokumentflyt','flytTil')),
    'Saksår':('mappe',('saksaar',)),
    'Journalår':('registrering',('journaldato',)),
}


def _children(conn,owner,path):
    ids=[owner]
    for tag in path:
        ids=[r[0] for i in ids for r in conn.execute(
            'SELECT id FROM nodes WHERE parent=? AND label=? AND kind=?',(i,xml.Q+tag,'element'))]
    return [conn.execute('SELECT value FROM nodes WHERE id=?',(i,)).fetchone()[0] for i in ids]


def _resolve(conn, row, digest):
    oid=row.get('object_id')
    if not oid or row.get('source_xml_sha256')!=digest or str(row.get('file') or '').casefold()!='arkivstruktur.xml':
        return None,'Ingen eksakt XML-attest, fil og objekt-ID'
    levels=(row.get('_a4_context') or {}).get('levels',[])
    kinds={xml.Q+xml.KINDS[n-1] for n in levels if type(n) is int and 1<=n<=8}
    matches=[]
    for ident in xml.matching_ids(conn,oid):
        trail=xml.chain(conn,ident)
        if not kinds or trail[-1]['label'] not in kinds:continue
        part=next((r['id'] for r in reversed(trail) if r['label']==xml.Q+'arkivdel'),None)
        part_id=row.get('_validation_part_id') or row.get('archive_part_id') or ''
        if part_id and (part is None or _children(conn,part,('systemID',))!=[part_id]):continue
        matches.append(trail)
    if len(matches)!=1:return None,'Ingen entydig attestert objektkobling'
    return matches[0],''


def analyze(index, rows, *, cancelled=None):
    """One result per source record; multiple values are a separate group."""
    if not index.ref.expected or index.digest!=index.ref.expected or not index.nodes:
        raise viewer.DetailError('Attestert og komplett XML-struktur kreves.')
    index.verify_live()
    members=[]
    with index.connection(cancelled) as conn:
        for row in rows:
            viewer.check(cancelled)
            trail,reason=_resolve(conn,row,index.digest)
            item=dict(row=row,node=None,values={},reason=reason,owners={})
            if trail:
                item['node']=trail[-1]['id'];item['line']=trail[-1]['line']
                item['kind']=xml.local(trail[-1]['label'])
                owners={xml.local(n['label']):n['id'] for n in trail if n['label'] in xml.ARCHIVE}
                item['owners']=owners
                for name,(kind,path) in DIMENSIONS.items():
                    values=_children(conn,owners[kind],path) if kind in owners else []
                    if name=='Journalår':
                        values=[v[:4] if re.match(r'^\d{4}-\d{2}-\d{2}',v) else '' for v in values]
                    if name=='Arkivdel' and kind in owners:
                        # Distinct archive parts with identical titles must not merge.
                        ids=_children(conn,owners[kind],('systemID',))
                        values=[(values[0] if len(values)==1 else 'Uten entydig tittel')+' · '+ids[0]] if len(ids)==1 else []
                    item['values'][name]=tuple(sorted(set(values)))
            members.append(item)
    index.verify_live()
    return members


def groups(members, dimension):
    if dimension not in DIMENSIONS:raise ValueError('Ukjent kontekstdimensjon')
    grouped=defaultdict(list)
    for member in members:
        vals=member['values'].get(dimension,())
        key=('unbound',()) if not member['node'] else ('missing',()) if not vals or vals==('',) else ('multiple',vals) if len(vals)>1 else ('value',vals)
        grouped[key].append(member)
    result=[]
    for (state,values),ms in grouped.items():
        title={'unbound':'Ingen sikker objektkobling','missing':'Ikke registrert / tom','multiple':'Flere registrerte verdier: '+ ' | '.join(values),'value':' | '.join(values)}[state]
        nodes={m['node'] for m in ms if m['node']}
        eligible=[m['row']['finding_key'] for m in ms if m['node'] and not m['row'].get('review_status')
                  and m['row'].get('_validation_scope_kind')=='direct' and m['row'].get('_validation_part_id')]
        result.append(dict(state=state,title=title,members=ms,objects=len(nodes),
            cases=len({m['owners']['mappe'] for m in ms if 'mappe' in m['owners']}),
            registrations=len({m['owners']['registrering'] for m in ms if 'registrering' in m['owners']}),keys=eligible))
    return sorted(result,key=lambda g:(g['state']!='value',-len(g['members']),g['title']))


def population(session, *, part, level, severity, group, only_key='', cancelled=None):
    """Whole selected group within current scope, not only visible status/page.
    Explicit ceiling; no claim of exhaustive analysis above it.
    """
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index,_checked_review_row
    rows=[];total=None
    if only_key:
        result=review.page(session,part=part,level=level,severity=severity,group=group,grouped=False,
            status='all',anchor=only_key,page_size=review.GROUP_BATCH_SIZE,cancelled=cancelled)
        rows=[r for r in result['rows'] if r['finding_key']==only_key]
        if not rows:raise ValueError('Valgt enkeltfunn finnes ikke i gruppen.')
        total=1
    for page in range(0 if only_key else MAX_CONTEXT//review.GROUP_BATCH_SIZE):
        result=review.page(session,part=part,level=level,severity=severity,group=group,
            grouped=False,status='all',page=page,page_size=review.GROUP_BATCH_SIZE,cancelled=cancelled)
        if total is None:total=result['total']
        if total!=result['total']:raise ValueError('Funngruppen er endret. Åpne på nytt.')
        rows.extend(result['rows'])
        if len(rows)>=total:break
    if len({r['finding_key'] for r in rows})!=len(rows):raise ValueError('Dupliserte funn.')
    _,db=_open_index(session.snapshot.work,session.qa_index,digest=True)
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        for row in rows:
            viewer.check(cancelled)
            _checked_review_row(conn,session.qa_snapshot,session.qa_index,row)
    return dict(rows=rows,total=total if not only_key else 1,truncated=not only_key and total>len(rows))


def preview(session, index, selected, *, part, level, severity, group, cancelled=None):
    keys=list(selected)
    if not keys or len(keys)>review.GROUP_BATCH_SIZE or len(set(keys))!=len(keys):
        raise ValueError('Velg 1–100 entydige, uvurderte kildeposter.')
    pop=population(session,part=part,level=level,severity=severity,group=group,cancelled=cancelled)
    by_key={r['finding_key']:r for r in pop['rows']}
    if len(keys)==1 and keys[0] not in by_key:
        by_key.update({r['finding_key']:r for r in population(session,part=part,level=level,severity=severity,group=group,only_key=keys[0],cancelled=cancelled)['rows']})
    rows=[by_key.get(k) for k in keys]
    if any(not r or r.get('review_status') or r.get('_validation_scope_kind')!='direct' or
           not r.get('_validation_part_id') for r in rows):
        raise ValueError('Valgt funn er vurdert eller uten sikker arkivdel; ingen lagring.')
    members=analyze(index,rows,cancelled=cancelled)
    if any(not m['node'] for m in members):raise ValueError('Objektkoblingen kunne ikke verifiseres.')
    return dict(keys=keys,rows=rows,identity=[(m['row']['finding_key'],m['node']) for m in members],
        sha=index.digest,report_sha=session.report_sha,index_sha=session.qa_index['index_sha256'],
        fingerprint=session.qa_index['snapshot_fingerprint'])


def save(session, index, plan, *, part, level, severity, group, values, cancelled=None, progress=None):
    """Reuse existing locked A13 batch writer and group identity, with explicit subset.
    A coordinated Arkade summary is never silently included in this subset.
    """
    from noark5_workflow.reporting.qa_review_v021_a13 import review_writer
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import _save_group_batch_locked
    from .ks_xml_evidence_v023_a19 import _file_hash
    with review_writer(session.snapshot.work):
        fresh=preview(session,index,plan['keys'],part=part,level=level,severity=severity,group=group,cancelled=cancelled)
        if fresh!=plan:raise ValueError('Valgt delgruppe eller grunnlag er endret. Ingen lagring.')
        if _file_hash(index.ref.path,cancelled)!=index.digest:raise ValueError('Original XML er endret. Ingen lagring.')
        index.verify_live()
        meta=session.qa_index
        snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':meta['job_uid']},
                  'evidence_manifest':[{'kind':'dwm_depot','path':session.report_rel,'sha256':session.report_sha}]}
        identity=dict(id=uuid4().hex,planned_count=len(fresh['rows']),group_key=group,part=part,level=level,severity=severity)
        def verify():
            validation.check_revision(session)
            index.verify_live()
        return _save_group_batch_locked(session.snapshot.work,snapshot,meta,fresh['rows'],values=values,
            group_review=identity,cancelled=cancelled,progress=progress,verify_revision=verify)
