"""Read-only routing of existing KS source findings; no new Noark rules."""
from collections import Counter
from contextlib import closing
from functools import lru_cache
import json
from pathlib import Path
import sqlite3

# Exact catalog IDs, not KDRS numbers or inferred equivalent tests. 0 is
# cross-cutting/unassigned. A finding can appear in several views, but is
# counted once in the whole-extraction view.
ARKADE_LEVELS = {
    1:(0,), 2:(0,), 3:(0,), 4:(1,), 5:(2,), 6:(2,), 7:(3,),
    8:(4,), 9:(4,), 10:(5,), 11:(5,), 12:(4,), 13:(4,5,),
    14:(5,), 15:(5,), 16:(6,), 17:(6,), 18:(6,), 19:(4,6,),
    20:(4,6,), 21:(6,7,), 22:(6,), 23:(7,), 24:(7,8,), 25:(7,),
    26:(8,), 27:(6,), 28:(9,), 29:(8,9,), 30:(8,9,),
    32:(8,9,), 33:(9,), 34:(8,9,), 35:(5,6,), 36:(0,),
    37:(4,5,6,), 38:(5,6,), 39:(6,), 40:(6,), 41:(6,), 42:(0,),
    43:(0,), 44:(0,), 45:(0,), 46:(8,), 47:(0,), 48:(2,),
    51:(4,), 59:(6,), 60:(6,), 61:(0,), 62:(0,), 63:(0,), 64:(8,9,),
}
ARKADE_ROUTES = {f'N5.{n:02d}': levels for n, levels in ARKADE_LEVELS.items()}
# Explicit single-field catalog references, independently checked in each XSD.
ARKADE_FIELDS = {'N5.32':'referanseDokumentfil', 'N5.33':'referanseDokumentfil',
                 'N5.34':'referanseDokumentfil', 'N5.47':'systemID'}
XPATH_SOURCE = 'DWM – XPath-kontroll (lagret teknisk resultat)'
MANUAL_SOURCE = 'Manuell observasjon (DWM)'
GROUP = 'Avvik og funn per hovedområde'


@lru_cache(maxsize=1)
def _catalogs():
    root = Path(__file__).resolve().parents[1] / 'config/noark5'
    arkade = json.loads((root/'external/arkade5_test_catalog.json').read_text(encoding='utf-8'))
    xsd = json.loads((root/'standards/noark5_xsd_metadata_reference.json').read_text(encoding='utf-8'))
    return {t['arkade_test_id']: t for t in arkade['tests']}, xsd['versions']


def levels(row, mapping, version):
    from app.validation_presentation_v030_a2 import finding_target
    source, tid = row.get('source'), row.get('test_id')
    if source == 'DWM – valgt formatprofil' and str(tid).startswith('FORMAT:'):
        return (9,)
    if source == 'Arkade 5':
        return ARKADE_ROUTES.get(tid,(0,))
    if source == 'DWM avleveringskontroll':
        target = finding_target(row, version)
        return (target,) if target is not None else (0,)
    if source == 'DWM periodekonsistens' and tid == 'DWM-PERIODE-M107-M108':
        return (2,)
    if source == 'DWM depotvalidering':
        return {'journal_cross_source_reconciliation':(6,),
                'document_activity_without_folder_or_journal':(5,6,7,8)}.get(tid,(0,))
    if source in (XPATH_SOURCE,'DWM XPath'):
        routed = tuple(sorted({n for n in mapping.get(tid,()) if type(n) is int and 0<=n<=9}))
        return routed or (0,)
    if source == 'DWM arkivdelstatus' and tid == 'arkivdel.active_period':
        return (2,)
    return (0,)


def classification(row, version):
    source, tid = row.get('source'), row.get('test_id')
    if source == 'DWM – valgt formatprofil':
        return 'Formatprofilobservasjon – ikke normativ filfeil'
    if source == MANUAL_SOURCE:
        return 'Manuell faglig observasjon'
    if source == 'Arkade 5':
        test = _catalogs()[0].get(tid,{})
        typ = test.get('arkade_type')
        return {'StructureControl':'Rapportert teknisk strukturkontroll',
                'ContentControl':'Rapportert innholdskontroll',
                'ContentAnalysis':'Rapportert innholdsobservasjon',
                'StructureAnalysis':'Rapportert strukturobservasjon'}.get(typ,'Eksternt funn – ukjent kontrolltype')
    if source == 'DWM avleveringskontroll' and levels(row,{},version)!=(0,):
        return 'Versjonsbundet krav-/avleveringskontroll'
    if source in (XPATH_SOURCE,'DWM XPath') or (source=='DWM depotvalidering' and tid=='technical_error'):
        return 'Lagret teknisk kontrollstatus'
    if source=='DWM periodekonsistens':
        return 'Operativ periodeobservasjon'
    return 'Rapportert funn – ikke normativt klassifisert'


def field_reference(field, version):
    schema=_catalogs()[1].get(version,{})
    ref=schema.get('types',{}).get(field) if field else None
    return dict(field_metadata_id=ref[0] if ref else '', field=field or '',
                schema_path=schema.get('sources',{}).get('metadatakatalog',{}).get('path','') if ref else '',
                schema_commit='8d28e312e1e38af8cb93bfe05cecef11e09af34f' if ref else '',
                version=version or 'Ukjent')

def context(row, version, mapping):
    """Supplement the original row; never replace or guess evidence fields."""
    catalog, _ = _catalogs()
    source, tid = row.get('source'), row.get('test_id')
    field = ARKADE_FIELDS.get(tid) if source=='Arkade 5' else None
    return dict(levels=list(levels(row,mapping,version)), kind=classification(row,version),
                source_metadata_id=row.get('metadata_id') or '', **field_reference(field,version),
                catalog_name=catalog.get(tid,{}).get('name_nb','') if source=='Arkade 5' else '')


def summarize(db, part, known, mapping, version, reviews, *, cancelled=None):
    from app.validation_presentation_v030_a2 import scope_binding
    counts = {n:Counter() for n in range(10)}
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        for key, raw in conn.execute('SELECT finding_key,payload FROM findings'):
            if cancelled and cancelled(): raise ValueError('Avbrutt')
            row=json.loads(raw)
            if part and scope_binding(row,known)[0]!=part: continue
            targets=levels(row,mapping,version)
            severity=str(row.get('severity') or '').upper()
            status=(reviews.get(key) or {}).get('status')
            for n in set(targets)|{0}:
                c=counts[n];c['total']+=1
                c[severity]+=1
                c['unresolved']+=int(not status or status=='requires_clarification')
                c['unreviewed']+=int(not status)
            if targets==(0,):counts[0]['unrouted']+=1
    return counts


def summary_rows(counts):
    from app.validation_workspace_v030_a1 import LEVELS, Row
    result={n:[] for n in range(10)}
    for n,c in counts.items():
        detail='Kildebundne KS-funnposter. Et funn kan vises på flere nivåer; ikke summer nivåene. ' \
               'A29-observasjoner vises separat. Null funn er ikke dokumentert kravdekning.'
        unknown=c['total']-sum(c[k] for k in ('ERROR','WARNING','REVIEW','NOTE','INFORMATION'))
        values=(('Funnposter',c['total'],'info'),('Feil',c['ERROR'],'error'),
                ('Advarsler',c['WARNING'],'warning'),('Merknader / info',c['NOTE']+c['INFORMATION'],'note'),
                ('Krever vurdering / ukjent kode',c['REVIEW']+unknown,'review'),
                ('Uavklarte / ikke vurderte',c['unresolved'],'review'))
        for title,num,cat in values:
            result[n].append(Row(GROUP,title,str(num),'Rapportert / faglig status separat',cat if num else 'info',
                                 detail=detail,target=n))
        if n:
            result[0].append(Row(GROUP,f'{n}. {LEVELS[n]}',
                f"{c['ERROR']} feil · {c['WARNING']} advarsler · {c['NOTE']+c['INFORMATION']} merknader/info · {c['unresolved']} uavklart",
                f"{c['total']} KS-funnposter", 'review' if c['unresolved'] else 'error' if c['ERROR'] else 'warning' if c['WARNING'] else 'info',
                detail=detail,target=n))
    result[0].append(Row(GROUP,'Tverrgående / uten entydig nivå',str(counts[0]['unrouted']),
                         'Beholdt i Oversikt','review' if counts[0]['unrouted'] else 'info'))
    return result


def save_existing(session, row, *, status, comment, user, include_in_ks, include_in_depot):
    from app.validation_workspace_v030_a1 import check_revision
    from noark5_workflow.reporting.qa_paged_review_v023_a12 import save_review_for_page
    check_revision(session)
    # Identity-only snapshot; save_review_for_page verifies exact report, index,
    # ledger and complete original payload before delegating to existing a13.
    meta=session.qa_index
    snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
              'work_identity':{'job_uid':meta['job_uid']},
              'evidence_manifest':[{'kind':'dwm_depot','path':session.report_rel,'sha256':session.report_sha}]}
    return save_review_for_page(session.snapshot.work,snapshot,meta,row,
         status=status,comment=comment,user=user,include_in_ks=include_in_ks,include_in_depot=include_in_depot)
