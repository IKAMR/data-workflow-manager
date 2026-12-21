"""Read-only thematic projection of existing report and A46 measurements.

No new tests, decisions, aggregation of external imports or writes to Work.
"""
from __future__ import annotations

import re
from app.validation_workspace_v030_a1 import Row, selected_part, text

SERIES = (
    ('folder_created', 'Mappe – opprettet', 'C09'),
    ('registration_created', 'Registrering – opprettet', 'C16'),
    ('journal_date_archive_structure', 'Journalpost – journaldato', 'C16'),
    ('document_description_created', 'Dokumentbeskrivelse – opprettet', 'C21'),
    ('document_object_parent_created', 'Dokumentobjekt – forelders opprettelsesdato', 'C24'),
    ('running_journal', 'Løpende journal – journaldato', 'H02'),
    ('public_journal', 'Offentlig journal – journaldato', 'H06'),
    ('change_log', 'Endringslogg – endringsdato (ikke arkivperiode)', 'J01'),
)
JOURNAL = frozenset(('kdrs.c14','kdrs.c15','kdrs.c15_01','kdrs.c16','kdrs.c16_r6',
                     'kdrs.c16_01_r7'))
TOPICS = (
    ('Journalposter og dokumenttilknytning', JOURNAL),
    ('Løpende og offentlig journal / krysskontroll', frozenset('kdrs.'+i for i in
        ('h01','h02','h03','h04','h05','h06','h07','i01','i02'))),
    ('Avskrivning og dokumentflyt', frozenset(('kdrs.f06','kdrs.f07'))),
    ('Skjerming og gradering', frozenset(('kdrs.f08','kdrs.f09'))),
    ('Endringslogg', frozenset(('kdrs.j01',))),
)


def _dict(value):
    return value if isinstance(value,dict) else {}


def _counts(item):
    raw=_dict(item).get('counts')
    if not isinstance(raw,dict) or not raw or not all(
        isinstance(y,str) and re.fullmatch(r'[0-9]{4}',y) and type(n) is int and n>=0
        for y,n in raw.items()):
        return None
    return dict(sorted(raw.items()))


def period_rows(session, part_id=''):
    report=session.snapshot.report
    part=selected_part(report,part_id)
    rec=_dict(report.get('period_reconciliation'))
    rows=[]
    def add(group,label,value,status,detail,*,bound=True,missing=False,raw=None):
        rows.append(Row(group,label,value,status,'missing' if missing else 'info',
                        session.report_rel if bound else '',session.report_sha if bound else '',
                        detail,raw_preview=raw))
    def declared(label,start,end,*,bound=True,detail=''):
        add('Deklarert / oppgitt',label,text(start)+' – '+text(end),
            'Oppgitt, ikke observert' if start and end else 'Delvis / ikke dokumentert',
            detail,bound=bound,missing=not(start and end))
    if part is None:
        meta=_dict(_dict(session.snapshot.metadata).get('current'))
        declared('DIAS / lagret leveransemetadata',meta.get('period_start'),meta.get('period_end'),
                 bound=False,detail='Lagret gjeldende leveransemetadata; kan inneholde manuelle endringer. Ikke SHA-bundet til depotrapporten.')
        d=_dict(rec.get('declared_period'))
        declared('arkivuttrekk.xml',d.get('start_date'),d.get('end_date'),
                 detail='Oppgitt i lagret depotrapport / period_reconciliation.')
        obs=_dict(rec.get('observed_series'))
        bounds=(d.get('start_date'),d.get('end_date'))
    else:
        identity=_dict(part.get('archive_part'))
        declared('Valgt arkivdel – arkivperiode',identity.get('archive_period_start_date'),
                 identity.get('archive_period_end_date'),detail='Rapportert arkivdel med system-ID '+part_id)
        for key,title in (('created_date','OpprettetDato'),('closed_date','AvsluttetDato'),('status','Arkivdelstatus')):
            value=identity.get(key)
            add('Arkivdel – objektdatoer og status',title,text(value),
                'Lagret arkivdelmetadata' if value else 'Ikke dokumentert',
                'Rapportert verdi; ikke oppgitt arkivperiode eller faglig vedtak.',missing=not value)
        bounds=(identity.get('archive_period_start_date'),identity.get('archive_period_end_date'))
        matches=[p for p in (rec.get('archive_parts') or []) if isinstance(p,dict)
                 and _dict(p.get('archive_part')).get('system_id')==part_id]
        obs=_dict(matches[0].get('metrics')) if len(matches)==1 else {}
        obs={**obs,'journal_date_archive_structure':obs.get('journal_date')}
    for i,(key,label,test) in enumerate(SERIES):
        group='Observerte år – arkivstruktur' if i<5 else 'Separate kildefiler'
        if part_id and i>=5:
            add(group,label,'Ikke fordelt','Utenfor valgt omfang',
                'Kilde på uttrekksnivå; ingen sikker arkivdelkobling.',missing=True)
            continue
        item=_dict(obs.get(key))
        counts=_counts(item)
        # Do not substitute an extraction total for a missing part series.
        # C24's date semantics are always the parent's date.
        source=str(item.get('source') or test)
        active=[y for y,n in (counts or {}).items() if n>0]
        span=(active[0]+' – '+active[-1] if active else
              'Ingen positive registrerte år' if counts is not None else 'Ikke dokumentert')
        detail=source+' · '+label+'\n'+(
            '\n'.join(f'{y}: {text(n)}' for y,n in counts.items()) if counts is not None else
            'Årsserie mangler eller er tom/ugyldig; ikke tolket som null.')
        # Descriptive comparison at year granularity, never a compliance test.
        if i<5 and active and all(isinstance(b,str) and re.match(r'^[0-9]{4}(?:-|$)',b) for b in bounds):
            lo,hi=(b[:4] for b in bounds)
            if lo<=hi:
                outside=[y for y in active if y<lo or y>hi]
                detail+='\nObserverte år utenfor oppgitte ytterår: '+(', '.join(outside) if outside else 'Ingen i denne årsserien')+'. Ikke normativ konklusjon.'
        add(group,label,span,'Lagret årsserie' if counts is not None else 'Utilgjengelig',
            detail,missing=counts is None,raw=counts)
    if not part_id:
        # Existing descriptive finding only; false/default alone is not a
        # documented mismatch. Never compare unlike populations as a verdict.
        keys=('journal_date_archive_structure','running_journal','public_journal')
        findings=[f for f in (rec.get('findings') or []) if isinstance(f,dict)
                  and f.get('category')=='journal_cross_source_reconciliation']
        complete=all(_counts(obs.get(k)) is not None for k in keys)
        f=findings[0] if complete and len(findings)==1 else {}
        state=f.get('status')
        add('Journalavstemming','Årsfordeling mellom tre journalgrunnlag',
            {'match':'Rapportert lik','review':'Rapportert ulik'}.get(state,'Ikke dokumentert'),
            'Lagret observasjon – ikke normativ konklusjon' if state in ('match','review') else 'Utilgjengelig',
            str(f.get('summary') or 'Krever tre dokumenterte årsserier og lagret sammenligningsfunn.')+
            '\nPopulasjoner og kildefiler kan være forskjellige. Ikke en faglig godkjenning.',
            missing=state not in ('match','review'))
    return rows


def context_rows(rows_by_level, part_id='', *, error='', diagnostics=None, include_other=True):
    """Reuse original Row identities, source digests and raw previews once."""
    from app.journal_period_v031_a31 import rows as journal_rows
    result=journal_rows(diagnostics,part_id)
    if not include_other:return result
    for title,ids in TOPICS:
        if diagnostics and title.startswith('Løpende'):continue
        selected=[]
        seen=set()
        outside=bool(part_id and (title.startswith('Løpende') or title=='Endringslogg'))
        if not outside:
            for level,rows in sorted((rows_by_level or {}).items()):
                for r in rows:
                    key=(r.test_id,r.group,r.label,r.source,r.sha,r.detail)
                    if r.test_id in ids and key not in seen:
                        seen.add(key)
                        from dataclasses import replace
                        selected.append(replace(r,group=title,detail=r.group+'\n'+r.detail))
        if selected:
            present={r.test_id for r in selected}
            absent=sorted(ids-present)
            if absent:
                selected.append(Row(title,'Øvrige kilde-ID-er','Ikke vist i målegrunnlaget',
                     'Ikke dokumentert i valgt omfang','missing',
                     detail=', '.join(absent)+'. Ikke en påstand om at testene skulle vært kjørt.'))
        if not selected:
            selected=[Row(title,'Lagret målegrunnlag','Ikke dokumentert',
                          'Utenfor valgt omfang' if outside else 'Utilgjengelig','missing',
                          detail='Kilden gjelder hele uttrekket.' if outside else
                          error or 'Ingen tilgjengelig tematisk målerad; ikke null funn.')]
        result.extend(selected)
    return result


def period_comparison(session, part_id=''):
    """One exact scope: declared dates vs observed years, plus separately labelled exact dates.

    The five structural series overlap; their extrema may be combined but
    their counts must not be added. Missing series remain unknown.
    """
    report=session.snapshot.report
    part=selected_part(report,part_id)
    if part is None:
        declaration=_dict(_dict(report.get('period_reconciliation')).get('declared_period'))
        start,end=declaration.get('start_date'),declaration.get('end_date')
        title='Hele uttrekket';ident={}
    else:
        ident=_dict(part.get('archive_part'))
        start,end=ident.get('archive_period_start_date'),ident.get('archive_period_end_date')
        title=str(ident.get('title') or part_id)
    def year(value):
        return value[:4] if isinstance(value,str) and re.match(r'^[0-9]{4}(?:-|$)',value) else None
    lo,hi=year(start),year(end)
    valid=bool(lo and hi and lo<=hi)
    items=[]
    observed=set()
    source_rows=period_rows(session,part_id)
    for _,label,_ in SERIES[:5]:
        matches=[r for r in source_rows if r.label==label]
        source=matches[0] if len(matches)==1 else None
        counts=source.raw_preview if source and isinstance(source.raw_preview,dict) else None
        active=sorted(y for y,n in (counts or {}).items() if n>0)
        observed.update(active)
        outside=[y for y in active if valid and (y<lo or y>hi)]
        if not counts:status='Ikke dokumentert'
        elif not active:status='Ingen positive registrerte år'
        elif not valid:status='Oppgitte ytterår mangler eller er ugyldige'
        elif outside:status='Aktivitet utenfor oppgitte ytterår'
        elif (active[0],active[-1])!=(lo,hi):status='Innenfor – ulike ytterår'
        else:status='Samme ytterår'
        items.append(dict(label=label,first=active[0] if active else None,last=active[-1] if active else None,
                          outside=outside,status=status,source=source,counts=counts))
    outside=sorted(y for y in observed if valid and (y<lo or y>hi))
    missing=sum(i['counts'] is None for i in items)
    if not observed:status='Ikke dokumentert' if missing else 'Ingen positive registrerte år'
    elif not valid:status='Oppgitte ytterår mangler eller er ugyldige'
    elif outside:status='Aktivitet utenfor oppgitte ytterår'
    elif (min(observed),max(observed))!=(lo,hi):status='Innenfor – ulike ytterår'
    else:status='Samme ytterår'
    if observed and missing:status+=' · Delvis grunnlag'
    scope='part:'+part_id if part_id else 'extract'
    professional=getattr(session,'professional',{}) or {}
    buckets=[b for b in professional.get('scopes',()) if b.get('scope_id')==scope]
    independent=getattr(session,'assessment_status', None)
    if independent is not None:
        available=scope in independent
        assessment=independent.get(scope,{}).get('period_assessment')
    else:
        available=len(buckets)==1
        assessment=buckets[0].get('period_assessment') if available else None
    from app.journal_period_v031_a31 import date_items
    items.extend(date_items(getattr(session,'journal_diagnostics',{}),part_id,start,end))
    return dict(scope=scope,title=title,start=start,end=end,created=ident.get('created_date'),
                closed=ident.get('closed_date'),archive_part_status=ident.get('status'),first=min(observed) if observed else None,
                last=max(observed) if observed else None,outside=outside,status=status,items=items,
                missing=missing,assessment=assessment,assessment_available=available)


def period_comparisons(session, part_id=''):
    """Whole extraction plus each uniquely identified part, or selected part.

    Unresolved archive parts appear as explicit unavailable entries.
    """
    if part_id:return [period_comparison(session,part_id)]
    rows=[period_comparison(session)]
    from collections import Counter
    parts=session.snapshot.report.get('archive_parts') or []
    identities=[_dict(_dict(p).get('archive_part')) for p in parts]
    ids=Counter(i.get('system_id') for i in identities if isinstance(i.get('system_id'),str))
    for i,ident in enumerate(identities,1):
        native=ident.get('system_id')
        if isinstance(native,str) and native.strip() and ids[native]==1:
            rows.append(period_comparison(session,native))
        else:
            rows.append(dict(scope='unresolved:'+str(i),title=str(ident.get('title') or 'Arkivdel '+str(i)),
                            start=ident.get('archive_period_start_date'),end=ident.get('archive_period_end_date'),
                            created=ident.get('created_date'),closed=ident.get('closed_date'),archive_part_status=ident.get('status'),
                            first=None,last=None,outside=[],status='Uten entydig system-ID',items=[],missing=5,assessment=None))
    return rows


def period_assessment_label(row):
    val=row.get('assessment')
    if not row.get('assessment_available'):return 'Ikke verifisert'
    from noark5_workflow.reporting.period_assessment_a16 import period_record_label
    return period_record_label(val)
