"""Read-only elarkivar overview over the established validation session.

The report and existing verified KS status remain independent sources.
No approval, new normative rules or annotation storage is introduced.
"""
from __future__ import annotations

from collections import Counter
import re

COUNT_KEYS = ('folder_count','registration_count','journalpost_count',
              'document_description_count','document_object_count')
YEAR_FIELDS = (('folder','Mappe / opprettet'),('registration','Registrering / opprettet'),
               ('journal','Journalpost / journaldato'),
               ('document_description','Dokumentbeskrivelse / opprettet'),
               ('document_object','Dokumentobjekt / opprettet'))


def count(value):
    return value if type(value) is int and value >= 0 else None


def exact_parts(parts):
    """Return report ordinal, unique native identity and label; never guess."""
    identities = [p if isinstance(p,dict) else {} for p in parts]
    ids = [p.get('system_id') if isinstance(p.get('system_id'),str) and p['system_id'].strip() else ''
           for p in identities]
    counts = Counter(ids)
    return [(i, uid if uid and counts[uid]==1 else None, str(p.get('title') or uid or f'Arkivdel {i+1}'))
            for i,(p,uid) in enumerate(zip(identities,ids))]


def years_for_part(part):
    volumes = part.get('yearly_volume')
    volumes = volumes if isinstance(volumes,dict) else {}
    output = []
    for key,label in YEAR_FIELDS:
        raw = volumes.get(key)
        valid = isinstance(raw,dict) and all(
            isinstance(y,str) and re.fullmatch(r'[0-9]{4}',y) and count(n) is not None
            for y,n in raw.items())
        values = dict(sorted(raw.items())) if valid else None
        positive = [y for y,n in (values or {}).items() if n>0]
        output.append({'key':key,'label':label,'counts':values,
                       'first':positive[0] if positive else None,'last':positive[-1] if positive else None,
                       'state':'observed' if positive else 'no_dated_observations' if values else 'unknown'})
    return output


def _bucket(professional,scope,report_sha):
    if professional.get('depot_sha256') != report_sha:
        return {}
    rows = [b for b in professional.get('scopes',()) if b.get('scope_id')==scope
            and b.get('identity_verified') is True]
    return rows[0] if len(rows)==1 else {}


def _review(b):
    return {k:count(b.get(k)) for k in ('finding_count','direct_reviewed_count',
        'direct_unreviewed_count','clarification_count','collection_linked_count',
        'professional_record_count','blocked_record_count','checklist_direct_control_count',
        'checklist_total')}


def priorities(review, technical):
    """Recommendations, not workflow transitions or approval."""
    result=[]
    if technical in ('error','failed'):
        result.append(('classic','Undersøk tekniske feil i Resultatvisninger og Kjøredetaljer.'))
    if review['finding_count'] is None or review['direct_unreviewed_count'] is None:
        result.append(('reload','Kontroller / oppdater KS-grunnlaget; dekning er ikke verifisert.'))
    else:
        if review['clarification_count']:
            result.append(('ks','Følg opp avklaringspliktige funn i Veiledet KS.'))
        if review['direct_unreviewed_count']:
            result.append(('ks','Gjennomgå funn uten direkte KS-vurdering.'))
    if review['blocked_record_count']:
        result.append(('professional','Undersøk sperrede faglige registreringer.'))
    if not result:
        result.append(('professional','Kontroller samlet faglig status og sjekklisten. Ingen automatisk godkjenning.'))
    return result


def build_overview(session, rows, part_id=''):
    snapshot=session.snapshot
    report=snapshot.report
    metadata=snapshot.metadata.get('current') or {}
    if not isinstance(metadata,dict): metadata={}
    parts=report.get('archive_parts') or []
    identities=[p.get('archive_part') or {} for p in parts]
    result=[]
    for i,uid,title in exact_parts(identities):
        part=parts[i]; identity=identities[i]
        b=_bucket(session.professional,'part:'+uid,session.report_sha) if uid else {}
        result.append({'ordinal':i,'part_id':uid,'title':title,
                       'medium':identity.get('document_medium'),'created':identity.get('created_date'),
                       'closed':identity.get('closed_date'),
                       'declared_start':identity.get('archive_period_start_date'),
                       'declared_end':identity.get('archive_period_end_date'),
                       'counts':{k:count(part.get(k)) for k in COUNT_KEYS},
                       'years':years_for_part(part),'technical':part.get('status'),
                       'review':_review(b),'identity_state':'unique' if uid else 'unresolved',
                       'source':session.report_rel,'sha256':session.report_sha})
    b=_bucket(session.professional,'part:'+part_id if part_id else 'extract',session.report_sha)
    technical=(report.get('technical_validation') or {}).get('status')
    if part_id:
        picked=[p for p in result if p['part_id']==part_id]
        if len(picked)!=1: raise ValueError('Arkivdel ikke entydig')
        technical=picked[0]['technical']
    review=_review(b)
    # A1 already resolves the exact per-scope measurement, with the right
    # source/sha. Do not generate zeros or infer the physical file count.
    levels=[]
    for level in range(1,10):
        candidates=[r for r in rows.get(0,()) if r.group=='Hovedtall' and r.target==level]
        r=candidates[0] if len(candidates)==1 else None
        from app.validation_findings_v031_a4 import GROUP
        def measured(label):
            item=next((x for x in rows.get(level,()) if x.group==GROUP and x.label==label),None)
            return int(item.value) if item and item.value.isdigit() else None
        a29=[x for x in rows.get(level,()) if x.group=='Dokumentreferanser (A29)']
        a29_total=(sum(int(x.value.replace(' ','')) for x in a29)
                   if a29 and all(x.value.replace(' ','').isdigit() for x in a29) else None)
        levels.append({'level':level,'value':r.value if r else 'Ukjent',
                       'errors':measured('Feil'),'warnings':measured('Advarsler'),
                       'notes':measured('Merknader / info'),'unresolved':measured('Uavklarte / ikke vurderte'),
                       'a29':a29_total,
                       'status':r.status if r else 'Ikke dokumentert',
                       'source':r.source if r else '', 'sha256':r.sha if r else ''})
    return {'job_id':snapshot.job_id,'job_name':snapshot.job_name,'version':session.version or None,
            'system':{k:metadata.get(k) for k in ('system','system_version')},
            'metadata_period':{'start':metadata.get('period_start'),'end':metadata.get('period_end')},
            'part_id':part_id,'parts':result,'technical':technical,'review':review,
            'levels':levels,'priorities':priorities(review,technical),
            'report':session.report_rel,'sha256':session.report_sha,
            'qa_error':session.qa_error,'coverage_error':session.coverage_error,'approval':None}
