"""Read-only QA-05 diagnostics from the exact A130/A210/A250 revision.

The recorded test definition and outcome are not reinterpreted as Noark
compliance. No Source access or new controls, and no new persisted registry.
"""
from collections import Counter
from datetime import date, datetime
from app import individual_analysis_v027_a46 as a46

# Existing catalog metric identities, not new XPath definitions.
JOURNAL_SPECS = (
    ('kdrs.i01', 'Arkivstruktur', 'journalpost_count', 'Antall journalposter', 'count'),
    ('kdrs.c16', 'Arkivstruktur', 'journalpost_journal_date_per_year', 'Journaldato – årsfordeling', 'years'),
    ('kdrs.h01', 'Løpende journal', 'journal_registration_count', 'Antall journalregistreringer', 'count'),
    ('kdrs.h02', 'Løpende journal', 'journal_date_per_year', 'Journaldato – årsfordeling', 'years'),
    ('kdrs.h03', 'Løpende journal', 'journal_date_range', 'Journaldato – eksakt spenn', 'dates'),
    ('kdrs.h04', 'Løpende journal', 'screened_journal_registration_count', 'Skjermede journalregistreringer', 'count'),
    ('kdrs.h05', 'Offentlig journal', 'journal_registration_count', 'Antall journalregistreringer', 'count'),
    ('kdrs.h06', 'Offentlig journal', 'journal_date_per_year', 'Journaldato – årsfordeling', 'years'),
    ('kdrs.h07', 'Offentlig journal', 'journal_date_range', 'Journaldato – eksakt spenn', 'dates'),
)
DATE_SPECS = (
    ('kdrs.c02', 'archive_part_created_date_range', 'Arkivdeler – opprettet'),
    ('kdrs.c02', 'archive_part_closed_date_range', 'Arkivdeler – avsluttet'),
    ('kdrs.c08', 'folder_created_date_range', 'Mapper – opprettet'),
    ('kdrs.c08', 'folder_closed_date_range', 'Mapper – avsluttet'),
    ('kdrs.c08', 'case_date_range', 'Mapper – saksdato'),
    ('kdrs.c08', 'meeting_date_range', 'Mapper – møtedato'),
    ('kdrs.c14', 'archived_date_range', 'Registreringer – arkivert'),
    ('kdrs.c25', 'created_date_range', 'Dokumentbeskrivelser – opprettet'),
)
IDS = tuple(dict.fromkeys([t for t,*_ in JOURNAL_SPECS] + ['kdrs.i02','kdrs.c01'] +
                          [t for t,*_ in DATE_SPECS]))
SOURCES = {'Arkivstruktur':'arkivstruktur.xml',
           'Løpende journal':'loependeJournal.xml',
           'Offentlig journal':'offentligJournal.xml'}

def _dict(x):
    return x if isinstance(x,dict) else {}

def _limit(value):
    text=str(value or '')
    return text[:4096]+(' … [avkortet]' if len(text)>4096 else '')

def _record(ctx, tid, cancelled):
    try:
        result, available, rel, sha = a46.read_bound_test(ctx,tid,cancelled=cancelled)
        if result is None:
            return dict(status='not_run', available=False, reason='Ikke i valgt A130-master', source='', sha='', values={})
        return dict(status=str(result.get('status') or 'unknown'), available=available,
                    reason=_limit(result.get('error')),
                    missing_sources=[_limit(s) for s in result.get('missing_sources',())] if isinstance(result.get('missing_sources'),list) else [],
                    source=rel,sha=sha,values=_dict(result.get('values')) if available else {})
    except a46.AnalysisCancelled:
        raise
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        a46.check_cancel(cancelled)
        return dict(status='evidence_error',available=False,reason=_limit(exc),source='',sha='',values={})

def _part_map(values):
    if '_archive_parts' in values and 'archive_parts' in values:
        return {}
    rows=values.get('_archive_parts',values.get('archive_parts'))
    if not isinstance(rows,list):return {}
    ids=[_dict(_dict(row).get('archive_part')).get('system_id') for row in rows]
    counts=Counter(i for i in ids if isinstance(i,str) and i)
    return {i:_dict(row.get('values')) for i,row in zip(ids,rows)
            if isinstance(i,str) and counts[i]==1 and isinstance(row,dict)}

def _field(record, key, values=None):
    raw=record['values'] if values is None else values
    return dict(status=record['status'], available=record['available'] and key in raw,
                reason=record.get('reason',''), missing_sources=record.get('missing_sources',[]),
                source=record['source'],sha=record['sha'],value=raw.get(key) if record['available'] else None)

def load(ctx, *, cancelled=None, arkade=True, selected_arkade=None):
    """Compact projection; retain independent per-test failures and references."""
    part_ids=[p.get('system_id') for p in a46.part_identities(ctx.report)]
    unique=Counter(i for i in part_ids if isinstance(i,str) and i)
    parts={i:{} for i,n in unique.items() if n==1}
    dates={i:[] for i in ('',*parts)}
    journal=[]
    cross={}
    for tid in IDS:
        a46.check_cancel(cancelled)
        rec=_record(ctx,tid,cancelled)
        for t,group,key,label,kind in JOURNAL_SPECS:
            if t==tid:journal.append((tid,group,label,kind,_field(rec,key)))
        if tid=='kdrs.i02':
            cross={key:_field(rec,key) for key in ('archive_structure','running_journal','public_journal','comparison')}
        if tid=='kdrs.c01':
            archives=rec['values'].get('archive_records')
            if isinstance(archives,list) and archives:
                for n,archive in enumerate(archives,1):
                    a46.check_cancel(cancelled)
                    for key,label in (('created_date','opprettet'),('closed_date','avsluttet')):
                        field=_field(rec,key,_dict(archive))
                        raw=field['value']
                        day=_date(raw)
                        if day is None and isinstance(raw,str) and 'T' in raw:
                            try:day=datetime.fromisoformat(raw).date()
                            except ValueError:pass
                        field['value']={'first':day.isoformat(),'last':day.isoformat()} if day else None
                        if raw:field['reason']='Lagret datoverdi: '+_limit(raw)
                        dates[''].append((tid,f'Arkiv {n} – {label}',field))
            else:
                for key,label in (('created_date','opprettet'),('closed_date','avsluttet')):
                    dates[''].append((tid,'Arkiv – '+label,_field(rec,key,{})))
        if tid=='kdrs.c16' or any(t==tid for t,_,_ in DATE_SPECS):
            by_part=_part_map(rec['values'])
            for t,key,label in DATE_SPECS:
                if t!=tid:continue
                dates[''].append((tid,label,_field(rec,key)))
                for i in parts:
                    a46.check_cancel(cancelled)
                    dates[i].append((tid,label,_field(rec,key,by_part.get(i,{}))))
            if tid=='kdrs.c16':
                for i in parts:
                    parts[i]['journal_years']=_field(rec,'journalpost_journal_date_per_year',by_part.get(i,{}))
    if arkade:
        try:
            from app.validation_presentation_v030_a2 import verified_arkade_source
            from noark5_workflow.reporting.qa_control_coverage_v023_a18 import _read_arkade
            ref,path,original=verified_arkade_source(ctx,cancelled=cancelled)
            if selected_arkade and str(selected_arkade).replace('\\','/') != ref['file']:
                raise ValueError('Arkade-kontrollgrunnlaget gjelder en annen import enn KS')
            result=_read_arkade(path,expected_sha256=ref['sha256'],expected_original_sha256=original,
                                journal_details=True,cancelled=cancelled)
            external=dict(available=True,source=ref['file'],sha=ref['sha256'],tests=result['journal_tests'])
        except a46.AnalysisCancelled:
            raise
        except (OSError,ValueError,TypeError,KeyError,ImportError) as exc:
            a46.check_cancel(cancelled)
            external=dict(available=False,reason=_limit(exc))
    else:external=dict(available=False,reason='Arkade ikke lest')
    a46.check_cancel(cancelled)
    return dict(journal=journal,cross=cross,parts=parts,dates=dates,arkade=external)

def _count(value):
    return value if type(value) is int and value>=0 else None

def _years(value):
    # An explicitly materialized empty counter is a valid zero dated values,
    # but a missing or malformed series never becomes empty.
    if not isinstance(value,dict) or not all(isinstance(y,str) and len(y)==4 and y.isascii()
            and y.isdigit() and _count(n) is not None for y,n in value.items()):return None
    return dict(sorted(value.items()))

def _date(value):
    if not isinstance(value,str) or len(value)!=10:return None
    try:return date.fromisoformat(value)
    except ValueError:return None

def _range(value):
    if not isinstance(value,dict) or not {'first','last'}<=value.keys():return None
    first,last=value['first'],value['last']
    if first is None and last is None:return (None,None)
    if _date(first) and _date(last) and first<=last:return first,last
    return None

def _status(rec, valid):
    if not rec.get('available'):
        return {'source_missing':'Kilde mangler','error':'Rapportert kjøre-/lesefeil',
                'not_run':'Ikke kjørt / ikke dokumentert','evidence_error':'Ikke verifisert',
                'ok':'Ingen autoritativ lagret måleverdi'}.get(
                    rec.get('status'),'Ikke tilgjengelig: '+str(rec.get('status') or 'ukjent'))
    return 'Lagret verdi · lest ved kontroll' if valid else 'Ugyldig / manglende lagret måleverdi'

def _detail(rec):
    return '\n'.join(x for x in ('Rapportert DWM-status: '+str(rec.get('status') or 'unknown'),
            rec.get('reason',''), 'Manglende kilde(r): '+', '.join(rec['missing_sources']) if rec.get('missing_sources') else '',
            'Lagret resultat, ikke ny lesing av original XML.') if x)

def _row(group,label,rec,kind,tid):
    from app.validation_workspace_v030_a1 import Row,text
    value=rec.get('value') if rec.get('available') else None
    detail=_detail(rec)
    if kind=='count':
        count=_count(value);valid=count is not None
        display=text(count)
    elif kind=='years':
        series=_years(value);valid=series is not None
        display=text(sum(series.values()))+' daterte verdier' if valid else 'Ikke dokumentert'
        if valid:detail+='\n'+('\n'.join(y+': '+text(n) for y,n in series.items()) or 'Tom lagret årsserie.')
    else:
        span=_range(value);valid=span is not None
        display=(' – '.join(span) if span[0] else 'Ingen daterte verdier') if valid else 'Ikke dokumentert'
        if value is not None and not valid:detail+='\nLagret råverdi: '+text(value)
    return Row(group,f'{tid.split(".")[-1].upper()} · {label}',display,_status(rec,valid),
               'info' if valid else 'error' if rec.get('status')=='error' else 'missing',
               rec.get('source',''),rec.get('sha',''),detail,test_id=tid,raw_preview=value if valid else None)

def rows(diagnostics, part_id=''):
    """Show source outcomes separately, without guessing population equivalence."""
    from app.validation_workspace_v030_a1 import Row,text
    if not diagnostics:return []
    if diagnostics.get('error'):
        return [Row('Journalavstemming','Grunnlag','Ikke dokumentert','Ikke verifisert','missing',detail=diagnostics['error'])]
    if part_id:
        item=diagnostics.get('parts',{}).get(part_id,{}).get('journal_years')
        return ([_row('Arkivstruktur – valgt arkivdel','Journaldato – årsfordeling',item,'years','kdrs.c16')] if item else [])+[
            Row('Journalavstemming','I01/I02, H01–H07 og Arkade N5.59/60','Ikke fordelt','Utenfor valgt omfang','missing',
                detail='Heluttrekksgrunnlag. Ingen sikker arkivdelkobling i disse testene.')]
    output=[]
    for tid,group,label,kind,rec in diagnostics['journal']:
        r=_row(group+' · '+SOURCES[group],label,rec,kind,tid)
        output.append(r)
    counts=[(tid,r) for tid,_,_,_,r in diagnostics['journal'] if tid in ('kdrs.i01','kdrs.h01','kdrs.h05')]
    measured=[_count(r['value']) if r['available'] else None for _,r in counts]
    known=len(measured)==3 and all(n is not None for n in measured)
    output.append(Row('Journalavstemming','I01/H01/H05 · Rapporterte antall',
        ' / '.join(text(n) for n in measured),
        ('Like tall' if len(set(measured))==1 else 'Ulike tall')+' (beskrivende)' if known else 'Ufullstendig grunnlag',
        'info' if known else 'missing',
        detail='Arkivstruktur / løpende / offentlig journal. Ikke nødvendigvis samme populasjon.\n'+
        '\n'.join(tid+' · '+r['source']+' · SHA-256: '+r['sha'] for tid,r in counts if r['sha'])))
    cross=diagnostics['cross']
    for key,label,source in (('archive_structure','Opprettelsesdato for journalposter','arkivstruktur.xml'),
                             ('running_journal','Journaldato','loependeJournal.xml'),
                             ('public_journal','Journaldato','offentligJournal.xml')):
        rec=dict(cross[key]);val=_dict(rec['value'])
        rec['value']=val.get('date_range') if val.get('source_xml')==source else None
        output.append(_row('I02 – lagrede datospenn',source+' · '+label,rec,'dates','kdrs.i02'))
    rec=cross['comparison'];val=_dict(rec['value']);state=val.get('status')
    valid=rec['available'] and state in ('match','mismatch','not_comparable') and type(val.get('comparable')) is bool and type(val.get('all_equal')) is bool
    valid=valid and ((state=='match' and val['comparable'] and val['all_equal']) or
                     (state=='mismatch' and val['comparable'] and not val['all_equal']) or
                     (state=='not_comparable' and not val['comparable'] and not val['all_equal']))
    output.append(Row('I02 – lagret krysskontroll','I02 · Rapportert utfall',
         {'match':'Rapportert likt','mismatch':'Rapportert ulikt','not_comparable':'Ikke sammenlignbart'}.get(state,'Ikke dokumentert') if valid else 'Ikke dokumentert',
         _status(rec,valid),'review' if valid and state=='mismatch' else 'info' if valid else 'missing',
         rec['source'],rec['sha'],_detail(rec)+'\nDatofeltene er forskjellige. Ikke normativ ekvivalens.',test_id='kdrs.i02'))
    # Only compare explicitly measured, complete date counters; empty is known
    # empty, while missing data or failed test cannot equal zero.
    series=[_years(r['value']) if r['available'] else None for _,_,_,kind,r in diagnostics['journal'] if kind=='years']
    # The row displays no single fictitious source hash for a three-source comparison.
    known=all(x is not None for x in series) and len(series)==3
    result='Ikke dokumentert' if not known else 'Like daterte årsserier' if series[0]==series[1]==series[2] else 'Ulike daterte årsserier'
    refs='\n'.join(tid+' · '+r['source']+' · SHA-256: '+r['sha'] for tid,_,_,kind,r in diagnostics['journal'] if kind=='years' and r['sha'])
    output.append(Row('Journalavstemming','C16/H02/H06 · Daterte verdier',result,
                      'Beskrivende sammenligning, ikke kontrollutfall','info' if known else 'missing',
                      detail='Samme årsnøkler og tellinger; ikke nødvendigvis samme populasjon.\n'+refs))
    external=diagnostics['arkade']
    for tid in ('N5.59','N5.60'):
        t=external.get('tests',{}).get(tid,{})
        unique=external.get('available') and t.get('occurrences')==1
        err=_count(t.get('number_of_errors'))
        messages=t.get('messages',[])
        detail='Arkades eget periodeskille og kildeutfall beholdes. Ingen likestilling med DWM I01/I02.'
        if unique:
            detail+='\n'+'\n'.join(str(m.get('result_type',''))+' · '+str(m.get('message',''))+
                        (' · '+str(m['file_name']) if m.get('file_name') else '') for m in messages)
            if t.get('message_count',0)>len(messages):
                detail+='\nAvgrenset visning (feil/advarsler først): '+str(len(messages))+' av '+str(t['message_count'])+' resultatmeldinger. Se opprinnelig evidens / KS.'
        else:detail+='\n'+(external.get('reason','') or 'Testpost mangler eller er ikke entydig.')
        output.append(Row('Arkade 5 – eget kontrollgrunnlag',tid,
            text(err)+' rapporterte feil' if unique and err is not None else 'Ikke dokumentert',
            t.get('source_status') or 'Ukjent' if unique else 'Ikke verifisert' if not external.get('available') or t else 'Ikke dokumentert',
            'review' if unique and (err or t.get('source_status','').casefold() not in ('ok','success')) else 'info' if unique else 'missing',
            external.get('source',''),external.get('sha',''),detail,test_id=tid))
    return output

def date_items(diagnostics, part_id, start, end):
    """Exact date ranges, explicitly distinct from year-based activity."""
    items=[]
    lo,hi=_date(start),_date(end)
    for tid,label,rec in (diagnostics or {}).get('dates',{}).get(part_id,()):
        span=_range(rec.get('value')) if rec.get('available') else None
        first,last=span or (None,None)
        status=_status(rec,span is not None)
        if span is not None:
            if not first:status='Ingen daterte verdier'
            elif not(lo and hi and lo<=hi):status='Oppgitte eksakte datoer mangler eller er ugyldige'
            elif _date(first)<lo or _date(last)>hi:status='Dato utenfor oppgitt spenn (beskrivende)'
            else:status='Innenfor oppgitt spenn (beskrivende)'
        source=_row('Eksakte datofelt',label,rec,'dates',tid)
        items.append(dict(label=label+' (dato)',first=first,last=last,status=status,source=source,outside=[],exact=True))
    return items
