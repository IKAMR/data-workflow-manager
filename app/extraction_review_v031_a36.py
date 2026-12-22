"""Compact chart geometry and read-only, report-bound assessment projection."""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import json
import sqlite3
from contextlib import closing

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
        if model.get('review_ks_error'):
            return ('KS-status ikke verifisert: ingen entydig verifisert lagret indeks. Åpne Faglige registreringer … for eksplisitt kontroll av grunnlaget.')
        return ('KS-status ikke verifisert for dette omfanget. Velg «Faglige registreringer …» '
                'for å hente verifisert KS-status. Dette betyr ikke at kontrollresultatene mangler.')
    return 'Lagret KS-indeks – sist verifisert: '+model['review_ks_snapshot'].get('created_utc','')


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

def read_bundle(work,rel,sha,job,uid,*,include=True,profile='',cancelled=None):
    from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
    result={'assessment_status':read_status(work,rel,sha,job,uid,cancelled=cancelled)}
    if include:
        try:result['review_panel']=read_panel(work,rel,sha,job,uid,cancelled=cancelled)
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
            if cancelled and cancelled():raise InterruptedError('Avbrutt')
            result['review_panel']={'error':str(exc)}
        add_saved_ks(result,work,rel,sha,uid,profile,cancelled=cancelled)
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
    scope=model.get('assessment_status',{}).get('part:'+part_id if part_id else 'extract',{})
    decision=scope.get('depot_assessment') or {}
    if decision.get('id') and not decision.get('blocked'):
        rows.append(('Depotvurdering',decision.get('status','Registrert'),1))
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
        if 'groups' in ks:
            rows += [('KS-funn – sist verifisert','Kildeposter totalt',ks['finding_count']),
                     ('KS-funn – sist verifisert','Direkte vurderte kildeposter',ks['direct_reviewed_count']),
                     ('KS-funn – sist verifisert','Valgt til depotrapport',ks['direct_in_depot']),
                     ('KS-funn – sist verifisert','Valgt til KS-rapport',ks['direct_in_ks']),
                     ('KS-funn – sist verifisert','Restpunkter uten vurdering',ks['restpoints']),
                     ('KS-funn – sist verifisert','Informasjon uten vurdering',ks['information']),
                     ('Samlevurderinger','Gjeldende puljer',len(ks['groups']))]
            for g in ks['groups']:
                source=' + '.join(str(n)+' '+s for s,n in sorted(g['sources'].items()))
                rows.append(('Samlevurdering',(' / '.join(sorted(g['tests'])))+' · '+g['status']+' · '+source+' · '+g['ref'],g['count']))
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

def read_saved_ks(work, rel, sha, uid, profile, *, known_parts=(), cancelled=None):
    """Verify exactly one existing A12 revision for the displayed report/profile.

    This overview never builds an index or chooses between competing revisions.
    The specialist workflow can explicitly resolve missing/ambiguous evidence.
    """
    from noark5_workflow.reporting import qa_paged_review_v023_a12 as paged
    from noark5_workflow.reporting import qa_complete_report_v023_a13 as complete
    root=Path(work).resolve(strict=True)
    folder=root/paged.DIRECTORY
    if folder.is_symlink() or folder.parent.is_symlink() or not folder.is_dir():
        raise ValueError('Ingen lagret KS-indeks for dette uttrekket')
    verified=[]
    for manifest in sorted(folder.glob('*.json')):
        complete._check_cancel(cancelled)
        if manifest.is_symlink() or manifest.stat().st_size>64*1024:continue
        try:
            candidate=json.loads(manifest.read_text(encoding='utf-8'))
            if not isinstance(candidate,dict):continue
            fmt=candidate.get('format_assessment') or {}
            if (candidate.get('job_uid'),candidate.get('depot_report_relative'),candidate.get('depot_sha256'))!=(uid,rel,sha) or profile not in (fmt.get('label'),fmt.get('source')):
                continue
            _,db=paged._open_index(root,candidate,digest=True)
            verified.append((candidate,db))
        except (OSError,ValueError,RuntimeError,KeyError,TypeError,sqlite3.Error):
            continue
    if len(verified)!=1:
        raise ValueError('Ingen entydig verifiserbar lagret KS-indeks for valgt profil. Åpne Faglige registreringer.')
    index,db=verified[0]
    reviews=paged.load_review_events(root,index)
    revision=complete._event_revision(reviews)
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        result=project_saved_ks(conn.execute('SELECT finding_key,payload FROM findings ORDER BY ordinal'),reviews,known_parts=known_parts,cancelled=cancelled)
    if result['scopes']['extract']['finding_count']!=index.get('finding_count'):
        raise ValueError('KS-indeksens funntall avviker')
    paged._open_index(root,index,digest=True)
    if complete._event_revision(paged.load_review_events(root,index))!=revision:
        raise ValueError('KS-vurderingene ble endret under lesing')
    result['created_utc']=datetime.now(timezone.utc).isoformat(timespec='seconds')
    return result


def project_saved_ks(rows,reviews,*,known_parts=(),cancelled=None):
    """Same current A13 events and A12 source rows as reports, never count group as a finding."""
    from noark5_workflow.reporting.qa_complete_report_v023_a13 import _check_cancel, finding_key
    from noark5_workflow.reporting.qa_review_v021_a13 import group_report_key, STATUSES
    from noark5_workflow.reporting.report_layout_v032_a6 import note_reference
    scopes={};seen=set()
    def bucket(scope):
        return scopes.setdefault(scope,dict(finding_count=0,direct_reviewed_count=0,clarification_count=0,
            direct_unreviewed_count=0,restpoints=0,information=0,direct_in_ks=0,direct_in_depot=0,groups={}))
    bucket('extract')
    known=set(known_parts)
    for part in known:bucket('part:'+part)
    for key,payload in rows:
        _check_cancel(cancelled)
        row=json.loads(payload)
        if row.get('finding_key')!=key or finding_key(row)!=key:raise ValueError('Ugyldig KS-funnidentitet')
        event=reviews.get(key)
        if event:
            if key in seen or event.get('status') not in STATUSES:raise ValueError('Ugyldig faglig KS-vurdering')
            seen.add(key)
        part=row.get('archive_part_id')
        for scope in ('extract','part:'+part) if isinstance(part,str) and part in known else ('extract',):
            b=bucket(scope);b['finding_count']+=1
            if not event:
                b['direct_unreviewed_count']+=1
                b['information' if row.get('requires_review') is False else 'restpoints']+=1
                continue
            b['direct_reviewed_count']+=1
            b['clarification_count']+=int(event['status']=='requires_clarification')
            b['direct_in_ks']+=int(event.get('include_in_ks') is True)
            b['direct_in_depot']+=int(event.get('include_in_depot') is True)
            if not event.get('group_review'):continue
            group=event['group_review'];author=(event.get('author') or {}).get('display_name')
            ref=note_reference(group['id'],event['status'],event.get('comment'),author)
            identity=group_report_key(event)
            g=b['groups'].setdefault(identity,dict(ref=ref,status=STATUSES[event['status']],comment=event.get('comment',''),
                author=author or '',created=event.get('created_utc',''),planned=group.get('planned_count'),count=0,
                ks=0,depot=0, sources=Counter(), tests=set(),members=[]))
            g['count']+=1;g['ks']+=int(event.get('include_in_ks') is True);g['depot']+=int(event.get('include_in_depot') is True)
            g['sources'][row.get('source','')]+=1;g['tests'].add(row.get('test_id',''))
            if len(g['members'])<100:
                g['members'].append({k:row.get(k) for k in ('source','test_id','severity','message','file','lines')})
    if seen!=set(reviews):raise ValueError('Vurderingsregisteret avviker fra KS-indeksen')
    for b in scopes.values():
        b['groups']=sorted(b['groups'].values(),key=lambda g:(g['ref'],g['status']))
    return {'scopes':scopes}


def add_saved_ks(result,work,rel,sha,uid,profile,*,cancelled=None):
    if not profile:return
    try:result['review_ks_snapshot']=read_saved_ks(work,rel,sha,uid,profile,known_parts=[k[5:] for k in result.get('assessment_status',{}) if k.startswith('part:')],cancelled=cancelled)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
        if cancelled and cancelled():raise InterruptedError('Avbrutt')
        result['review_ks_error']=str(exc)
