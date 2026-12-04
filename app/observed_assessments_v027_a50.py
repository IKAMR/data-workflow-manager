"""Source-bound professional records on A47 observed groups and owners.

Use the existing depot_annotations.json writer; no new ledger, validation
rule, inherited approval or technical-result mutation. A31 metadata-finding
and PUID collections keep their original membership and semantics.
"""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

from . import metadata_distribution_v027_a47 as md
from . import individual_analysis_v027_a46 as a46

MODEL = 'dwm.observed-assessment.v1'
TYPES = {
    'note': ('Merknad', 'note'),
    'accepted': ('Faglig akseptert (ikke vedtak)', 'note'),
    'accepted_deviation': ('Akseptabelt avvik (ikke vedtak)', 'accepted_deviation'),
    'deviation': ('Avvik', 'deviation'),
    'clarify': ('Krever avklaring', 'question'),
    'context_documented': ('Kontekst dokumentert', 'note'),
    'not_relevant': ('Ikke relevant – begrunnet', 'note'),
    'follow_up': ('Oppfølging', 'follow_up'),
    'question': ('Spørsmål', 'question'),
}
KS_TYPES = frozenset(('requires_clarification', 'context_documented', 'acceptable_deviation', 'not_relevant'))


class AssessmentError(ValueError):
    pass


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def binding(index):
    b = index.binding
    return dict(job_uid=b.uid, report_sha256=b.report_sha, source_sha256=b.source_sha,
                index_sha256=index.sha, index=index.relative)


def _report(index):
    report = a46.work_file(index.binding.work, index.binding.report_rel)
    if a46._linked(report.with_name('depot_annotations.json')):
        raise AssessmentError('Vurderingsregisteret kan ikke være en lenke.')
    return report


def _check(index, cancelled=None, *, full=False):
    md._check_binding(index.binding, cancelled)
    path = a46.work_file(index.binding.work, index.relative)
    if md.signature(path) != index.signature:
        raise AssessmentError('Metadataindeksen er endret. Last grunnlaget på nytt.')
    if full and a46._digest(path, cancelled) != index.sha:
        raise AssessmentError('Metadataindeksens SHA-256 stemmer ikke.')
    return _report(index)


def _group_query(conn, index, kind, field_id, part_id, state, sample):
    scope, args = md._scope(conn, index, kind, part_id)
    field = conn.execute('SELECT path,display_path,label FROM fields WHERE id=? AND kind=?',
                         (field_id,kind)).fetchone()
    if not field:
        raise AssessmentError('Feltet finnes ikke i valgt nivå.')
    if state == 'missing':
        if sample is not None:
            raise AssessmentError('Manglende felt skal ikke ha verdi-ID.')
        sql = ' FROM owners o WHERE '+scope+' AND NOT EXISTS (SELECT 1 FROM facts f WHERE f.owner=o.id AND f.field=?)'
        return field, sql, (*args,field_id), '', 'o.id', 'o.id'
    if state not in md.STATE_LABELS or type(sample) is not int or sample <= 0:
        raise AssessmentError('Velg en konkret verdigruppe.')
    sql = ' FROM facts f JOIN owners o ON o.id=f.owner WHERE f.field=? AND '+scope
    params = (field_id,*args)
    row = conn.execute('SELECT f.value'+sql+' AND f.state=? AND f.id=?',(*params,state,sample)).fetchone()
    if not row:
        raise AssessmentError('Verdigruppen finnes ikke i valgt omfang.')
    # Exact complete value, not the shortened value displayed by the GUI.
    sql += ' AND f.state=? AND f.value=(SELECT value FROM facts WHERE id=?)'
    return field,sql,(*params,state,sample),row[0],'f.id','o.id'


def _group(conn,index,kind,field_id,part_id,state,sample):
    field,sql,args,value,member,owner = _group_query(conn,index,kind,field_id,part_id,state,sample)
    count,owners,first = conn.execute(f'SELECT count({member}),count(distinct {owner}),min({member})'+sql,args).fetchone()
    if count <= 0:
        raise AssessmentError('Utvalget har ingen forekomster.')
    # canonical sample, not whichever occurrence happened to be selected
    return dict(model=MODEL,binding=binding(index),mode='group',kind=kind,part_id=part_id,
                field_id=field_id,path=field[0],display_path=field[1],label=field[2],state=state,
                sample=None if state=='missing' else first,value_sha256=sha256(value.encode('utf-8')).hexdigest(),
                value_preview=value[:300],value_length=len(value),member_count=count,owner_count=owners)


def _owner(conn,index,kind,owner_id):
    if kind not in md.KINDS or type(owner_id) is not int or owner_id <= 0:
        raise AssessmentError('Velg et konkret eierobjekt.')
    row = conn.execute('SELECT native_id,line,part,xsi_type FROM owners WHERE id=? AND kind=?', (owner_id,kind)).fetchone()
    if row is None:
        raise AssessmentError('Eierobjektet finnes ikke i valgt indeks.')
    native,line,part,subtype=row
    part_id=''
    if part:
        p=conn.execute("SELECT native_id FROM owners WHERE id=? AND kind='arkivdel'",(part,)).fetchone()
        if p and p[0] and sum(x[0]==p[0] for x in index.binding.parts)==1:
            if conn.execute("SELECT count(*) FROM owners WHERE kind='arkivdel' AND native_id=?",(p[0],)).fetchone()[0]==1:
                part_id=p[0]
    return dict(model=MODEL,binding=binding(index),mode='owner',kind=kind,part_id=part_id,
                owner=owner_id,system_id=native,line=line,xsi_type=subtype,member_count=1,owner_count=1,
                part_resolved=bool(part_id))


def group_target(index,kind,field_id,part_id,state,sample,cancelled=None):
    with md.connection(index,cancelled) as conn:
        return _group(conn,index,kind,field_id,part_id,state,sample)


def owner_target(index,kind,owner_id,cancelled=None):
    with md.connection(index,cancelled) as conn:
        return _owner(conn,index,kind,owner_id)


def target_id(target):
    # Existing A4 target encoding keeps generic report/export routes working.
    # This is a new observed-data control family, not an A31 finding ID.
    scope='part:'+target['part_id'] if target['part_id'] else 'extract'
    control='observed:'+target['kind']
    if target['mode']=='group':
        control+=':'+digest(target['path'])
        fields=['group',scope,'Metadata og verdier',control,digest(target),'']
    else:
        fields=['item',scope,'Metadata og verdier',control,'',digest(target)]
    return 'analysis-a4:'+json.dumps(fields,ensure_ascii=False,separators=(',',':'))


def label(target):
    scope=('Arkivdel '+target['part_id']) if target['part_id'] else 'Hele uttrekket'
    if target['mode']=='owner':
        scope=scope if target['part_resolved'] else 'Arkivdel ikke entydig / uttrekk'
        return f"{target['kind']} · {target['system_id'] or '(uten entydig system-ID)'} · XML-linje {target['line']} · {scope}"
    state=target['state']; value=target['value_preview']
    value=(value+('…' if target['value_length']>len(value) else '')) if state=='value' else md.STATE_LABELS.get(state,state)
    unit='eiere uten felt' if state=='missing' else 'forekomster'
    return f"{target['kind']} / {target['display_path']} · {value} · {scope} · {target['member_count']} {unit}, {target['owner_count']} eiere"


def _fresh(conn,index,target):
    if target.get('binding')!=binding(index) or target.get('model')!=MODEL:
        raise AssessmentError('Vurderingen gjelder et annet kilde- eller indeksgrunnlag.')
    if target.get('mode')=='group':
        result=_group(conn,index,target['kind'],target['field_id'],target['part_id'],target['state'],target['sample'])
    elif target.get('mode')=='owner':
        result=_owner(conn,index,target['kind'],target['owner'])
    else:
        raise AssessmentError('Ukjent vurderingsmål.')
    if result!=target:
        raise AssessmentError('Vurderingsmålet er endret. Åpne utvalget på nytt.')
    return result


def _same_group(a,b):
    return (a['kind'],a['path'],a['state'],a['value_sha256'])==(b['kind'],b['path'],b['state'],b['value_sha256'])


def _contains(conn,index,group,owner):
    if group['kind']!=owner['kind']:
        return False
    _,sql,args,_,_,_=_group_query(conn,index,group['kind'],group['field_id'],group['part_id'],group['state'],group['sample'])
    return bool(conn.execute('SELECT 1'+sql+' AND o.id=? LIMIT 1',(*args,owner['owner'])).fetchone())


def relation(conn,index,target,other):
    if target==other:
        return 'direct'
    if target['mode']=='group' and other['mode']=='group':
        # Exact value + intersecting scopes (a nonempty contained group).
        return 'related' if _same_group(target,other) and (not target['part_id'] or not other['part_id']) else None
    if target['mode']=='group' and other['mode']=='owner':
        return 'related' if _contains(conn,index,target,other) else None
    if target['mode']=='owner' and other['mode']=='group':
        return 'related' if _contains(conn,index,other,target) else None
    return None


def _records(conn,index,report,cancelled=None):
    from noark5_workflow.analysis.depot_annotations import load_depot_annotations
    store=load_depot_annotations(report)
    if store['report_sha256']!=index.binding.report_sha or store['report_file']!=report.name:
        raise AssessmentError('Vurderingsregisteret gjelder en annen rapport.')
    records=[]; historical=[]
    for record in store['annotations']:
        md.cancel_check(cancelled)
        a=record.get('assessment') if isinstance(record,dict) else None
        if not isinstance(a,dict) or a.get('model')!=MODEL:
            continue
        t=a.get('target') or {}
        try:
            if (a.get('review') not in TYPES or a.get('target_digest')!=digest(t)
                    or (record.get('target') or {}).get('target_id')!=target_id(t)
                    or record.get('annotation_type')!=TYPES[a['review']][1]
                    or record.get('status') not in ('active','resolved','closed')
                    or (record.get('target') or {}).get('view_id')!='analysis'
                    or (record.get('target') or {}).get('target_type')!=('analysis_group' if t.get('mode')=='group' else 'analysis_item')):
                raise AssessmentError('Ugyldig lagret vurderingsidentitet.')
            _fresh(conn,index,t)
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            historical.append((record,str(exc)))
            continue
        records.append(record)
    return records,historical


def _matches(conn,index,target,records,cancelled=None):
    result=[]
    for record in records:
        md.cancel_check(cancelled)
        rel=relation(conn,index,target,record['assessment']['target'])
        if rel:
            result.append((rel,record))
    return result


def marks(matches):
    active=[(rel,r) for rel,r in matches if r.get('status')!='closed']
    direct=[r for rel,r in active if rel=='direct']; related=[r for rel,r in active if rel=='related']
    # Last direct registration is shown as such, never a group-derived decision.
    latest=TYPES[direct[-1]['assessment']['review']][0] if direct else ''
    badge=' '.join(([f'💬 {len(direct)}'] if direct else [])+([f'↳ 💬 {len(related)}'] if related else []))
    return dict(status=latest or ('Relaterte registreringer' if related else 'Ingen registrering'),
                badge=badge,direct=len(direct),related=len(related))


def history(index,target,cancelled=None):
    report=_check(index,cancelled,full=True)
    with md.connection(index,cancelled) as conn:
        _fresh(conn,index,target)
        records,old=_records(conn,index,report,cancelled)
        return _matches(conn,index,target,records,cancelled),old


def annotate_groups(index,kind,field_id,part_id,rows,cancelled=None):
    report=_check(index,cancelled)
    with md.connection(index,cancelled) as conn:
        records,old=_records(conn,index,report,cancelled)
        # Fast no-record path. Never run a count query for every value when
        # there is no professional evidence to show.
        relevant=[r for r in records if r['assessment']['target']['kind']==kind]
        for row in rows:
            md.cancel_check(cancelled)
            if relevant:
                t=_group(conn,index,kind,field_id,part_id,row['state'],row['sample'])
                row.update(marks(_matches(conn,index,t,relevant,cancelled)))
            else:
                row.update(marks(()))
        return len(old)


def annotate_owners(index,kind,rows,cancelled=None):
    report=_check(index,cancelled)
    with md.connection(index,cancelled) as conn:
        records,old=_records(conn,index,report,cancelled)
        relevant=[r for r in records if r['assessment']['target']['kind']==kind]
        cache={}
        for row in rows:
            md.cancel_check(cancelled)
            oid=row['owner']
            if oid not in cache:
                t=_owner(conn,index,kind,oid)
                cache[oid]=marks(_matches(conn,index,t,relevant,cancelled))
            row.update(cache[oid])
        return len(old)


def save(index,target,*,review,text,user,sources=(),cancelled=None,source_resolver=None):
    """Explicit save; recheck exact source, report, index and selector first."""
    if review not in TYPES or not isinstance(text,str) or not text.strip():
        raise AssessmentError('Velg vurderingstype og skriv en begrunnelse.')
    if len(text)>20000:
        raise AssessmentError('Begrunnelsen er for lang (maks 20 000 tegn).')
    report=_check(index,cancelled,full=True)
    if source_resolver is None:
        from .ks_xml_evidence_v023_a19 import resolve_source_xml
        source_resolver=resolve_source_xml
    source=source_resolver(index.binding.work,'arkivstruktur.xml')
    if source is None or a46._linked(Path(source)) or a46._digest(Path(source),cancelled)!=index.binding.source_sha:
        raise AssessmentError('Original XML-kilde kan ikke verifiseres. Ingen vurdering lagret.')
    with md.connection(index,cancelled) as conn:
        _fresh(conn,index,target)
    # Retain existing report and assessment history even when the standard text
    # was adapted by a human. Older readers see the explicit label and text.
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation
    provenance=list(dict.fromkeys(s.provenance for s in sources))
    body=TYPES[review][0]+'\n'+text.strip()
    if provenance:
        body+='\n\nKilde til valgt standardtekst (kan være tilpasset):\n'+'\n'.join(provenance)
    md._check_binding(index.binding,cancelled)
    md.cancel_check(cancelled)
    return record_depot_annotation(report,annotation_type=TYPES[review][1],text=body,user=user,
        view_id='analysis',target_type='analysis_group' if target['mode']=='group' else 'analysis_item',
        target_id=target_id(target),target_label=label(target)+' · '+TYPES[review][0],
        expected_report_sha256=index.binding.report_sha,
        assessment=dict(model=MODEL,review=review,target=target,target_digest=digest(target),dakm_sources=provenance))


def ks_progress(info,reviews):
    """The indexed direct KS findings only; clarification remains open."""
    if not isinstance(info,dict) or type(info.get('finding_count')) is not int or info['finding_count']<0:
        return None
    if not isinstance(reviews,dict) or any(not isinstance(v,dict) or v.get('status') not in KS_TYPES for v in reviews.values()):
        return None
    total=info['finding_count']; reviewed=len(reviews)
    if reviewed>total:
        return None
    clarify=sum(v['status']=='requires_clarification' for v in reviews.values())
    return dict(total=total,reviewed=reviewed,pending=total-reviewed,clarify=clarify,
                documented=reviewed-clarify)
