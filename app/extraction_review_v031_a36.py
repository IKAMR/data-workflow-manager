"""Compact chart geometry and read-only, report-bound assessment projection."""
from pathlib import Path
from collections import Counter

ABBREVIATIONS = {
    'Dokumentbeskrivelser':'Dok.beskr.', 'Dokumentobjekter':'Dok.obj.',
    'Dokumentfiler (inventar)':'Dok.filer', 'Registreringer':'Reg.',
    'Klassifikasjonssystemer':'Klass.sys.', 'Saksframlegg/innstilling':'Saksfr.',
    'Inngående brev':'Inng. brev', 'Utgående brev':'Utg. brev',
    'Internt notat uten oppfølging':'Notat u/oppf.', 'Internt notat':'Int. notat',
    'Gjennomført uten teknisk feil':'Gj.ført', 'Deaktivert for eldre kilde':'Eldre kilde',
    'Ingen registrerte verdier':'Ingen verdier', 'Ikke dokumentert':'Ikke dok.',
    'Ikke vurdert':'Ikke vurd.', 'Krever avklaring':'Avklaring',
}

def compact_widths(sizes, viewport, line_height):
    """Allocate actual viewport, scroll only below the minimum readable pitch."""
    if not sizes:return []
    pitch=max(23,round(line_height*1.65))
    weights=[max(1,n) for n in sizes]
    minima=[n*pitch+12 for n in weights]
    desired=max(sum(minima),viewport)
    extra=desired-sum(minima)
    widths=[];used=0;total=sum(weights);cumulative=0
    for n,m in zip(weights,minima):
        cumulative+=n
        share=extra*cumulative//total
        widths.append(m+share-used);used=share
    return widths

def column_width(pitch, line_height):
    """Narrow at high density; expand with available width up to a readable cap."""
    return max(3,min(round(pitch*.45),max(64,round(line_height*5))))


def panel_mode_key(key):
    # Do not inherit the old global chart setting for this status panel.
    return ('qt/extraction_layout/a36r02/mode/' if key=='assessments'
            else 'qt/extraction_layout/a35r02/mode/')+key


def assessment_chart_rows(rows):
    """Only verified numeric quantities belong in assessment charts; zero is real."""
    return [(g,label,n) for g,label,n in rows if type(n) is int and n>=0]


def verified_ks_scope(model,part_id):
    snapshot=model.get('review_ks_snapshot') or {}
    ks=(snapshot.get('scopes') or {}).get('part:'+part_id if part_id else 'extract')
    keys=('direct_reviewed_count','clarification_count','direct_unreviewed_count')
    if (not ks or any(type(ks.get(k)) is not int or ks[k]<0 for k in keys)
            or ks['clarification_count']>ks['direct_reviewed_count']):
        return None
    return ks


def ks_status_text(model,part_id):
    if verified_ks_scope(model,part_id) is None:
        return ('KS-status ikke verifisert for dette omfanget. Velg «Faglige registreringer …» '
                'for å hente verifisert KS-status. Dette betyr ikke at kontrollresultatene mangler.')
    return 'KS-status sist verifisert: '+model['review_ks_snapshot'].get('created_utc','')


def short_label(label):
    return ABBREVIATIONS.get(label,label)

def short_number(text):
    prefix='≥ ' if text.startswith('≥ ') else ''
    raw=text.removeprefix('≥ ').replace(' ','')
    if not raw.isdigit():return text
    n=int(raw)
    for scale,suffix in ((10**9,'mrd'),(10**6,'m'),(1000,'k')):
        if n>=scale:return prefix+f'{n/scale:.1f}'.rstrip('0').rstrip('.').replace('.',',')+suffix
    return text

def read_panel(work, report_rel, report_sha, job_id, uid, *, cancelled=None):
    """Read current A32 annotations, including blocked records, with exact source binding.
    No KS index is created; full KS counts remain unavailable until explicit review.
    """
    from noark5_workflow.reporting import professional_report_v027_a32 as r
    from noark5_workflow.reporting import professional_status_v027_a33 as s
    root=Path(work).resolve(strict=True);sources=r._Sources(root,cancelled)
    model=sources.read(report_rel)
    if sources.hashes[report_rel]!=report_sha or model.get('report_type')!='noark5_depot_validation':
        raise ValueError('Depotrapporten er endret eller ugyldig')
    path=r._safe_file(root,report_rel)
    manifest=sources.read(path.with_name('artifact_manifest.json').relative_to(root).as_posix(),required=False)
    if manifest is not None and (manifest.get('job_id') not in (None,'',job_id) or manifest.get('job_uid') not in (None,'',uid)):
        raise ValueError('Depotrapportens jobbmanifest avviker')
    known={p['native_id'] for p in s._parts(model) if p['identity_verified']}
    index={'depot_sha256':report_sha,'job_uid':uid,'depot_report_relative':report_rel}
    records=r._annotation_rows(root,path,model,index,sources)
    fresh=r._Sources(root,cancelled)
    if any(fresh.fingerprint(rel,required=False)!=digest for rel,digest in sources.hashes.items()):
        raise ValueError('Merknadsgrunnlaget ble endret under lesing')
    return {'records':[{**row,'direct_scope':s._record_scope(row,known),'linked_parts':s._linked_parts(row,known)} for row in records]}

def read_bundle(work,rel,sha,job,uid,*,include=True,cancelled=None):
    from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
    result={'assessment_status':read_status(work,rel,sha,job,uid,cancelled=cancelled)}
    if include:
        try:result['review_panel']=read_panel(work,rel,sha,job,uid,cancelled=cancelled)
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
            if cancelled and cancelled():raise InterruptedError('Avbrutt')
            result['review_panel']={'error':str(exc)}
    return result

def scope_records(model,part_id):
    data=model.get('review_panel')
    if not data or 'error' in data:return None
    scope='part:'+part_id if part_id else 'extract'
    return [r for r in data['records'] if not part_id or r['direct_scope']==scope or scope in r['linked_parts']]

def panel_rows(model,part_id):
    from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text, label
    rows=[('Vurderingsstatus',scope_text(model.get('assessment_status',{}),part_id),None)]
    if not part_id:
        statuses=model.get('assessment_status',{})
        for field,title in (('depot_assessment','Depotvurdering – arkivdeler'),
                            ('period_assessment','Periodevurdering – arkivdeler')):
            counts=Counter(label(statuses['part:'+p['id']].get(field))
                           if p.get('id') and 'part:'+p['id'] in statuses else 'Ikke verifisert'
                           for p in model.get('parts',[]))
            rows.extend((title,k,n) for k,n in sorted(counts.items()))
    records=scope_records(model,part_id)
    if records is None:
        rows.append(('Faglige registreringer','Ikke verifisert / ikke lest',None))
    else:
        blocked=sum(bool(r.get('blocked')) for r in records)
        rows += [('Gjeldende merknader','Verifiserte',len(records)-blocked),
                 ('Gjeldende merknader','Sperrede',blocked)]
        families=Counter(r['family'] for r in records if not r.get('blocked'))
        rows += [('Registreringstype',k,n) for k,n in sorted(families.items())]
    ks=verified_ks_scope(model,part_id)
    if ks is not None:
        direct=ks.get('direct_reviewed_count');clarification=ks.get('clarification_count')
        complete=direct-clarification if type(direct) is int and type(clarification) is int and direct>=clarification else None
        rows.extend(('KS-funn – sist verifisert',title,n) for title,n in (
            ('Direkte vurdert, uten avklaring',complete),('Krever avklaring',clarification),
            ('Ikke direkte vurdert',ks.get('direct_unreviewed_count'))))
    else:
        rows.append(('KS-funn','Ikke verifisert – åpne Faglige registreringer …',None))
    return rows

def note_target(part_id):
    """Existing exact Analyse target, included by A32/A33 in the report."""
    from app.analysis_annotations_v027_a4 import Target, AREAS
    return Target('area','part:'+part_id if part_id else 'extract',AREAS[0]).id

def ks_summary(model, status):
    """Only accept an explicitly loaded complete A33 snapshot for same report/job."""
    if not status or not status.get('complete') or status.get('depot_sha256')!=model.get('report_sha') or status.get('job_id')!=model.get('job') or status.get('job_uid')!=model.get('job_uid') or status.get('depot_report_relative')!=model.get('report_rel'):
        return None
    fields=('direct_reviewed_count','clarification_count','direct_unreviewed_count')
    return {'created_utc':status.get('created_utc',''),
            'scopes':{b['scope_id']:{k:b.get(k) for k in fields}
                      for b in status.get('scopes',[]) if b.get('identity_verified')}}
