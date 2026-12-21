"""Read-only selected-structure evidence and report-bound professional annotations."""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from hashlib import new as hash_new
import json
from pathlib import Path
import re
import sqlite3

from app import validation_workspace_v030_a1 as validation
from app import noark_object_browser_v027_a5 as objects

CATALOG = Path(__file__).resolve().parents[1]/'config/noark5/standards/structure_fields_v031_a8.json'
VIEW = 'analysis'
TARGET = 'noark5_object_property'
STATES = {'note':'Gjennomgått med merknad','deviation':'Avvik',
          'question':'Krever avklaring','follow_up':'Oppfølging','accepted_deviation':'Akseptabelt avvik'}
UNCHECKED = 'Ikke kontrollert'


def catalog(version):
    return json.loads(CATALOG.read_text(encoding='utf-8'))['versions'].get(version)


def declarations(version, kind, specialization=''):
    spec = catalog(version)
    if not spec:
        return []
    types = spec['types']
    selected = specialization or kind
    # Do not infer the namespace of qualified xsi:type from its local name.
    chain = []
    while selected in types and selected not in chain:
        chain.append(selected)
        if selected == kind:
            break
        selected = types[selected]['base']
    if not chain or chain[-1] != kind:
        return []
    return [dict(row, owner=t) for t in reversed(chain) for row in types[t]['fields']]


def matrix(session, level, part='', *, cancelled=None, progress=None):
    """Show XSD reference and individually evidenced tests, never infer normative coverage."""
    from app.control_coverage_v030_a21 import build_projection
    from app.validation_findings_v031_a4 import ARKADE_ROUTES
    validation.check_revision(session, cancelled)
    spec = catalog(session.version)
    rows = []
    if spec:
        for i, kind in enumerate(validation.CODES[:8],1):
            if level not in (0,i): continue
            for typ in spec['types']:
                ds = declarations(session.version, kind, typ)
                for field in ds:
                    if field['owner'] != typ: continue
                    occurrence = ('Valgalternativ: ' if field['choice'] else '') + field['minimum']+'–'+field['maximum']
                    rows.append(dict(area=validation.LEVELS[i], kind='XSD', identifier=typ+'.'+field['name'],
                        name=occurrence+' · '+field['type'], result=UNCHECKED,
                        detail=f"Noark {session.version} · {spec['path']}:{field['line']}\nSHA-256: {spec['sha256']}\n"
                               'Direkte XSD-deklarasjon, ikke komplett normativt krav. Ingen automatisk kobling til testutfall.'))
    if spec:
        registry=json.loads((CATALOG.parent/'requirements'/f'{session.version}.json').read_text(encoding='utf-8'))
        for r in registry['requirements']:
            if r.get('verification_status')!='verified' or r.get('subject') not in validation.CODES[:8]:continue
            i=validation.CODES.index(r['subject'])+1
            if level not in (0,i):continue
            testable=r['extract_validation'].get('directly_testable_from_extract')
            rows.append(dict(area=validation.LEVELS[i],kind='Krav',identifier=r['requirement_id'],
                name=r['normative_summary'],result=UNCHECKED if testable else 'Ikke etterprøvbart fra uttrekk alene',
                detail=r['source_id']+' · '+r['source_location']+'\n'+r['extract_validation'].get('reason','')))
    # Tests apply to their documented scope only. No whole-extraction result
    # carried into an individual archive part.
    issues = []
    try:
        projection = build_projection(session.snapshot.work,session.version,cancelled=cancelled,progress=progress)
        if (projection.get('canonical_sha256') or '') != session.canonical_sha:
            raise ValueError('Kanonisk grunnlag endret')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        if isinstance(exc,InterruptedError): raise
        issues.append('Individuelle kontrollutfall utilgjengelige: '+str(exc))
        projection = {'observations':[],'issues':[]}
    for r in projection['observations']:
        tid = r['test_id']
        levels = session.mapping.get(tid,()) if r['engine']=='dwm_xpath' else ARKADE_ROUTES.get(tid,())
        if level and level not in levels: continue
        evidence = r.get('evidence') or {}
        # A recorded test status/measurement is never a proof of this XSD clause.
        state = r['execution']
        result = (UNCHECKED+' i valgt arkivdel' if part else
                  'Lagret måling' if state=='performed' and r['outcome']=='measurement' and evidence else
                  ('Rapportert: '+str(r['source_status'] or 'ukjent')) if r['outcome']=='reported_results' and evidence else
                  {'failed':'Kjøring feilet','aborted':'Avbrutt','not_applicable':'Rapportert ikke relevant'}.get(state,UNCHECKED))
        rows.append(dict(area=', '.join(validation.LEVELS[n] for n in levels if 0<=n<len(validation.LEVELS)) or 'Uten nivå',
                         kind='Test',identifier=tid,name=r['name'],result=result,
                         detail=json.dumps({
                             'omfang':'Hele uttrekket – ikke arkivdel', 'motor':r['engine'],
                             'kjøring':r['run'],'status':r['source_status'],'utførelse':state,
                             'definisjon':r['definition'],'metadata-ID':r['metadata_ids'],
                             'evidens':evidence,'måling':r['actual'],'avgrenset_forhåndsvisning':r.get('actual_truncated',False),'melding':r['message']},
                             ensure_ascii=False,indent=2)))
    validation.check_revision(session,cancelled)
    return rows, issues+projection['issues']+([] if spec else ['Ingen XSD-referanse for valgt versjon.'])


def content_from_report(session, part, level):
    """Immediate, report-bound facts, independent of availability of the KS index."""
    report=session.snapshot.report
    totals=validation.count_rows(report,part,(),session.report_rel,session.report_sha)
    rows=[r for r in validation.inventory_total_rows(totals,session.inventory,part)
          if level==0 or r.target==level]
    def add(group,label,value,detail=''):
        rows.append(validation.Row(group,label,validation.text(value),'Lagret rapport',
                    'info' if value is not None and value!='' else 'missing',
                    session.report_rel,session.report_sha,detail,level))
    if level in (0,1) and not part:
        metadata=getattr(session.snapshot,'metadata',{}) or {}
        meta=metadata.get('current') or {}
        for key,title in (('owner_org','Arkiveier'),('producer_org','Arkivprodusent'),
                          ('system','System'),('system_version','Systemversjon'),
                          ('period_start','Deklarert fra'),('period_end','Deklarert til')):
            # Metadata may originate in info.xml rather than the report; do
            # not attach a report digest to a field from another source.
            value=meta.get(key)
            rows.append(validation.Row('Leveranseidentitet',title,validation.text(value),
                        'Lagret leveransemetadata','info' if value else 'missing',
                        detail='Fra lagret leveransemetadata, ikke kontrollert XML-felt.'))
    if level==2:
        parts=report.get('archive_parts') or []
        for entry in parts:
            identity=entry.get('archive_part') or {}
            ident=identity.get('system_id')
            if part and ident!=part:continue
            title=str(identity.get('title') or 'Uten tittel')
            details=[str(identity.get('document_medium') or 'Medium ikke dokumentert'),
                     str(identity.get('status') or 'Status ikke dokumentert'),
                     validation.text(identity.get('archive_period_start_date'))+' – '+validation.text(identity.get('archive_period_end_date'))]
            for key, name, _ in validation.COUNT_FIELDS:
                if type(entry.get(key)) is int and key not in ('archive_count','archive_part_count'):
                    details.append(name+': '+validation.text(entry[key]))
            details += ['Deklarert arkivperiode: '+details[2],
                        'OpprettetDato: '+validation.text(identity.get('created_date')),
                        'AvsluttetDato: '+validation.text(identity.get('closed_date'))]
            add('Arkivdeler',title,' · '.join(details[:3]),
                '\n'.join(details)+'\n'+validation.text(identity))
            if part:
                for key,label in (('system_id','System-ID'),('status','Arkivdelstatus'),
                    ('archive_period_start_date','Deklarert fra'),('archive_period_end_date','Deklarert til'),
                    ('created_date','OpprettetDato (objektdato)'),('closed_date','AvsluttetDato (objektdato)')):
                    add('Arkivdel',label,identity.get(key))
    return rows


def findings_context_rows(session, part):
    """Compact existing report facts for the findings route, without loading A46."""
    if part and part not in dict(session.choices):
        raise ValueError('Arkivdel er ikke entydig.')
    return content_from_report(session,part,0) + [
        r for r in content_from_report(session,part,2) if r.group in ('Arkivdeler','Arkivdel')]


def content_view_rows(rows_by_level, level):
    """Keep content separate from technical coverage and KS finding counts."""
    from app.validation_findings_v031_a4 import GROUP
    return [r for r in rows_by_level.get(level,()) if r.group not in
            (GROUP,'U1/U2-dekning','Kontrollstatus','Kontrollgrunnlag','Faglig grunnlag')
            and not r.group.startswith('KS-funn')]


def property_rows(version,obj,counts=None):
    ds = declarations(version,obj['kind'],obj.get('xsi_type') or (obj.get('xml_tag') if obj.get('xml_tag')!=obj['kind'] else ''))
    rows = []
    fields = obj['fields']
    for f in ds:
        name = f['name']
        n = counts.get(name,0) if counts is not None else None
        minimum,maximum = f['minimum'],f['maximum']
        result = UNCHECKED
        if n is not None and not f['choice']:
            result = ('Utenfor deklarert antall' if n<int(minimum) or
                      (maximum!='unbounded' and n>int(maximum)) else 'Antall innenfor deklarert intervall')
        rows.append(dict(key=name,label=name,value=fields.get(name,'—'),
                         occurrence=('Valg: ' if f['choice'] else '')+minimum+'–'+maximum,
                         count=n,result=result, detail=f"{f['owner']} · XSD-linje {f['line']} · {f['type']}"))
    known = {f['name'] for f in ds}
    for name,value in fields.items():
        if name not in known:
            rows.append(dict(key=name,label=name,value=value,occurrence='—',
                             count=counts.get(name,0) if counts is not None else None,
                             result=UNCHECKED,detail='Ingen direkte deklarasjon i valgt katalog.'))
    rows.insert(0,dict(key='',label='Hele objektet',value=obj.get('native_id',''),occurrence='—',count=None,
                      result='System-ID entydig i indeks' if obj.get('id_is_unique') else 'System-ID ikke entydig / mangler',
                      detail='Indeksobservasjon – ikke normativ kontroll.'))
    return rows


def reference_observations(session,meta,obj):
    # Only an exact first-value reference with a known target kind. Other
    # references require nested or repeated evidence and remain uncontrolled.
    validation.check_revision(session)
    if meta.get('source_binding')!='work_sha256_verified':
        return {}
    value=obj['fields'].get('referanseArkivdel','')
    if not value or '[forkortet]' in value:return {}
    with objects._connection(session.snapshot,meta) as conn:
        n=conn.execute('SELECT count(*) FROM objects WHERE kind=? AND native_id=?',
                       ('arkivdel',value)).fetchone()[0]
    return {'referanseArkivdel': f'Første verdi: {n} eksakte arkivdeltreff i objektindeks'}


def selected_counts(session,meta,obj,*,cancelled=None,progress=None):
    """Explicit, streaming re-read of XML, exact expanded ordinal, SHA verified.
    No index rebuild, no writes; count only direct children of one object.
    """
    from lxml import etree
    validation.check_revision(session,cancelled)
    if meta.get('source_binding')!='work_sha256_verified' or meta.get('projection')!=objects.EXPANDED_PROJECTION:
        raise ValueError('Krever kildeverifisert utvidet objektindeks')
    fresh = objects.object_details(session.snapshot,meta,obj['id'])
    source = objects._source(session.snapshot)
    signature=objects._signature(source)
    if str(source)!=meta['source_path'] or list(signature)!=meta['source_signature']:
        raise ValueError('XML er endret siden indeksering')
    spec=catalog(session.version)
    if not spec:raise ValueError('Ingen valgt versjonsreferanse')
    namespace=spec['namespace']
    frames=[];active=[];ordinal=0;counts=Counter();selected=False;matched=False
    with source.open('rb') as stream:
        reader=objects._HashingReader(stream)
        for n,(event,el) in enumerate(etree.iterparse(reader,events=('start','end'),
                    resolve_entities=False,load_dtd=False,no_network=True,huge_tree=False)):
            if n%8192==0:
                if cancelled and cancelled(): raise InterruptedError('Avbrutt')
                if progress: progress(f'Leser arkivstruktur · {reader.bytes:,} byte'.replace(',',' '))
            if event=='start':
                if len(frames)>=objects.MAX_DEPTH: raise ValueError('XML-dybde overskrider grensen')
                name=objects._local(el.tag)
                if not frames and etree.QName(el).namespace!=namespace:
                    raise ValueError('XML-navnerom avviker fra valgt XSD-referanse')
                if frames and frames[-1][1]==fresh['id']:
                    # Bound distinct fields, not occurrences.
                    if etree.QName(el).namespace!=namespace:
                        raise ValueError('Valgt objekt inneholder direkte felt i annet XML-navnerom')
                    if name not in counts and len(counts)>=4096: raise ValueError('For mange direkte feltnavn')
                    counts[name]+=1
                kind=objects.EXPANDED_TAGS.get(name)
                parent=active[-1] if active else None
                admissible=bool(kind and ((parent[0] if parent else None) in objects.EXPANDED_PARENTS.get(kind,()))
                                and (not frames or frames[-1] is parent))
                ident=0
                if admissible:
                    ordinal+=1;ident=ordinal
                    if ident==fresh['id']:
                        if kind!=fresh['kind'] or name!=fresh['xml_tag'] or int(el.sourceline or 0)!=fresh['line']:
                            raise ValueError('Objektidentitet avviker')
                        selected=True
                frame=(kind,ident);frames.append(frame)
                if admissible: active.append(frame)
            else:
                frame=frames.pop()
                if frame[1]:
                    active.pop()
                    if frame[1]==fresh['id']: matched=True
                el.clear()
                parent=el.getparent()
                if parent is not None:
                    while el.getprevious() is not None: del parent[0]
        for _ in iter(lambda:reader.read(1024*1024),b''):
            if cancelled and cancelled(): raise InterruptedError('Avbrutt')
        if (not selected or not matched or frames or reader.bytes!=signature[0] or
                reader.sha.hexdigest()!=meta['source_sha256'] or objects._signature(source)!=signature):
            raise ValueError('Valgt XML-objekt kunne ikke verifiseres')
    validation.check_revision(session,cancelled)
    return dict(counts)


def target(meta,obj,key):
    base=objects._object_target(meta,obj)
    return base if not key else base+':property:'+json.dumps(key,ensure_ascii=False)


def annotations(session,meta,obj,*,history=False):
    from noark5_workflow.analysis.depot_annotations import load_depot_annotations
    validation.check_revision(session)
    base=target(meta,obj,'')
    result={}
    for row in load_depot_annotations(session.snapshot.report_path)['annotations']:
        t=row.get('target') or {}
        a=row.get('assessment') or {}
        if (a.get('model')!='dwm.structure-review.v1' or a.get('version')!=session.version
                or a.get('source_sha256')!=meta['source_sha256']):continue
        if (t.get('view_id')==VIEW and t.get('target_type') in (TARGET,'noark5_object')
                and (t.get('target_id')==base or str(t.get('target_id','')).startswith(base+':property:'))):
            if history:result.setdefault(t['target_id'],[]).append(row)
            else:result[t['target_id']]=row
    return result


def save(session,meta,obj,key,kind,text,user,*,state=None,expected_event=None):
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation
    validation.check_revision(session)
    fresh=objects.object_details(session.snapshot,meta,obj['id'])
    if meta.get('source_binding')!='work_sha256_verified':
        raise ValueError('Krever kildeverifisert objektgrunnlag')
    if kind not in STATES or key not in {r['key'] for r in property_rows(session.version,fresh)}:
        raise ValueError('Ugyldig egenskap eller vurdering')
    if state is not None:
        from app.structure_assessment_v031_a19 import TYPES, NO_REMARK
        if state == NO_REMARK or TYPES.get(state)!=kind:raise ValueError('Ugyldig faglig status')
    if expected_event is not None:
        events=annotations(session,meta,fresh,history=True).get(target(meta,fresh,key),[])
        if (events[-1]['annotation_id'] if events else '')!=expected_event:
            raise ValueError('Vurderingen er endret. Oppdater grunnlaget.')
    # Save explicit scope only when the verified object's own ancestry maps
    # to exactly one native report part. Never guess from the display title.
    part = '' if fresh['kind']=='arkiv' and not fresh.get('ancestors') else None
    parts = [o for o in (*fresh.get('ancestors', ()),fresh) if o.get('kind')=='arkivdel']
    if len(parts)==1 and parts[0].get('native_id'):
        candidate = parts[0]['native_id']
        try:
            validation.selected_part(session.snapshot.report,candidate)
            part = candidate
        except ValueError:
            pass
    return record_depot_annotation(session.snapshot.report_path,annotation_type=kind,text=text,user=user,
        view_id=VIEW,target_type=TARGET if key else 'noark5_object',target_id=target(meta,fresh,key),
        target_label=f"{fresh['kind']} · {fresh['native_id']} · {key or 'Hele objektet'}",
        expected_report_sha256=session.report_sha,
        assessment={'model':'dwm.structure-review.v1','version':session.version,'property':key,
                    'source_sha256':meta['source_sha256'],'status':state or kind,'part':part})


def document_evidence(session,meta,obj,*,verify_hash=False,cancelled=None,progress=None):
    from app.noark_navigation_v027_a37 import document_file
    from app.document_index_v027_a29 import reference_database
    from app.document_scope_v027_a29 import reference_key
    validation.check_revision(session,cancelled)
    obj=objects.object_details(session.snapshot,meta,obj['id'])
    if obj['kind']!='dokumentobjekt': raise ValueError('Velg dokumentobjekt')
    f=obj['fields'];info=document_file(session.snapshot,meta,obj['id'])
    rows=[('Filreferanse',f.get('referanseDokumentfil',''),info['status'],'Observasjon')]
    size=info['size'];declared=f.get('filstoerrelse','')
    valid=bool(re.fullmatch(r'[0-9]{1,30}',declared))
    rows.append(('Størrelse (byte)',declared,str(size) if size is not None else '—',
                 ('Samsvar' if int(declared)==size else 'Ulikt') if valid and size is not None else UNCHECKED))
    checksum=f.get('sjekksum','');algo=f.get('sjekksumAlgoritme','')
    algorithm=algo.lower().replace('-','').replace(' ','')
    digest='';status=UNCHECKED
    if verify_hash and info['path'] and algorithm in ('md5','sha1','sha256','sha384','sha512'):
        h=hash_new(algorithm)
        if re.fullmatch(r'[a-fA-F0-9]{'+str(h.digest_size*2)+'}',checksum):
            path=info['path'];sig=objects._signature(path)
            with path.open('rb') as stream:
                done=0
                for block in iter(lambda:stream.read(1024*1024),b''):
                    if cancelled and cancelled(): raise InterruptedError('Avbrutt')
                    h.update(block);done+=len(block)
                    if progress: progress(f'Leser valgt fil · {done:,} byte'.replace(',',' '))
            if objects._signature(path)!=sig or done!=sig[0] or document_file(session.snapshot,meta,obj['id'])['path']!=path:
                raise ValueError('Dokumentfil endret under lesing')
            digest=h.hexdigest();status='Samsvar' if digest==checksum.lower() else 'Ulikt'
    rows.append(('Sjekksum '+algo,checksum,digest or 'Ingen ny verifisert hash',status))
    identified='A29 mangler / ingen entydig kobling'
    try:
        _,dm,_=validation.document_register_status(session,cancelled=cancelled)
        if (dm and meta.get('source_binding')=='work_sha256_verified' and obj.get('id_is_unique')
                and dm.get('reconciliation',{}).get('xml_sha256')==meta['source_sha256']
                and obj.get('reference_count')==1 and reference_key(info['reference'])):
            db=reference_database(session.snapshot,dm)
            with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
                records=conn.execute('SELECT rel,puid,fmt,version,ident_state FROM files WHERE doc_id=? AND xml_line=? LIMIT 2',
                                     (obj['native_id'],obj['line'])).fetchall()
            if len(records)==1 and reference_key(records[0][0])==reference_key(info['reference']):
                identified=' · '.join(str(x) for x in records[0][1:])
    except (ValueError,OSError,sqlite3.Error) as exc:
        identified='Lagret formatgrunnlag utilgjengelig: '+str(exc)
    rows.append(('Format',f.get('format','')+' '+f.get('formatDetaljer',''),identified,
                 'Ingen automatisk ekvivalensvurdering'))
    validation.check_revision(session,cancelled)
    return rows
