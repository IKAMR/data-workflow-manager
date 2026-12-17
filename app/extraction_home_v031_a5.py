"""Compact, read-only extraction facts. No new control or index construction."""
from hashlib import sha256
import json
from pathlib import PurePosixPath
from app.analysis_overview_v030_a22 import exact_parts, years_for_part, count
from app.validation_workspace_v030_a1 import COUNT_FIELDS

def inventory_bytes(ctx, inventory, cancelled=None):
    """Measure existing SHA-bound inventory; never walk Source or guess total."""
    from app import individual_analysis_v027_a46 as a46
    manifest, _ = a46._read(a46.work_file(ctx.work, inventory['manifest']),
                             expected=inventory['manifest_sha'], cancelled=cancelled)
    expected = manifest.get('inventory_sha256')
    if not isinstance(expected,str) or len(expected)!=64:
        raise ValueError('Mangler verifiserbart filinventar')
    path = a46.work_file(ctx.work, str(PurePosixPath(inventory['manifest']).parent/'file_inventory.jsonl'))
    digest=sha256(); total=n=0
    with path.open('rb') as f:
        for line in f:
            a46.check_cancel(cancelled)
            digest.update(line)
            row=json.loads(line); size=row.get('size')
            if type(size) is not int or size<0: raise ValueError('Ugyldig filstørrelse i inventar')
            total+=size;n+=1
    if digest.hexdigest()!=expected or n!=inventory['files']:
        raise ValueError('Inventarets SHA-256 eller filantall stemmer ikke')
    return total

def project(snapshot, version, inventory=None, size=None, profile='', inventory_error=''):
    report=snapshot.report
    summary=report.get('summary') or {}
    meta=snapshot.metadata.get('current') or {}
    parts=report.get('archive_parts') or []
    ids=[p.get('archive_part') or {} for p in parts]
    members=[]
    for i,uid,title in exact_parts(ids):
        p=parts[i]; ident=ids[i]
        years=years_for_part(p)
        observed=next(y for y in years if y['key']=='journal')
        members.append(dict(id=uid,title=title,medium=ident.get('document_medium'),
            period_start=ident.get('archive_period_start_date'),
            period_end=ident.get('archive_period_end_date'),
            observed_start=observed['first'],observed_end=observed['last'],
            status=ident.get('status'),folders=count(p.get('folder_count')),
            registrations=count(p.get('registration_count')),
            descriptions=count(p.get('document_description_count')),
            objects=count(p.get('document_object_count'))))
    inv=inventory or {}
    return dict(job=snapshot.job_id,name=snapshot.job_name,version=version,
        owner=meta.get('owner_org'),producer=meta.get('producer_org'),
        system=meta.get('system'),system_version=meta.get('system_version'),
        start=meta.get('period_start'),end=meta.get('period_end'),
        counts=[(label,count(summary.get(key))) for key,label,_ in COUNT_FIELDS],
        parts=members,files=count(inv.get('files')),size=count(size),
        scope=inv.get('scope'),profile=profile,inventory_error=inventory_error,
        technical=(report.get('technical_validation') or {}).get('status'))

def load(work,job_id,name,uid,profile,*,cancelled=None,progress=None):
    from app.analysis_workspace_v027_a2 import load_analysis
    from app import individual_analysis_v027_a46 as a46
    from app.validation_presentation_v030_a2 import saved_inventory
    if progress: progress('Leser lagret uttrekksrapport')
    snap=load_analysis(work,job_id,name,uid)
    ctx=a46.bind_context(snap,cancelled=cancelled)
    if snap.report!=ctx.report or ctx.uid!=uid:
        raise ValueError('Rapporten gjelder annet uttrekk eller er endret')
    inventory=None;size=None;error=''
    try:
        if progress: progress('Leser lagret filinventar')
        inventory=saved_inventory(ctx,cancelled=cancelled)
        size=inventory_bytes(ctx,inventory,cancelled)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
        a46.check_cancel(cancelled)
        error=str(exc)
    model=project(snap,ctx.version,inventory,size,profile,error)
    model["report_sha"]=ctx.anchors[ctx.report_rel]
    model["report_rel"]=ctx.report_rel
    from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
    try:
        model['assessment_status']=read_status(ctx.work,ctx.report_rel,model['report_sha'],job_id,uid,cancelled=cancelled)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError):
        a46.check_cancel(cancelled)
        model['assessment_status']={}
    return model


def structure_route(label):
    """Stable route key from the existing summary schema, not a visual row number."""
    if label == 'Dokumentfiler (inventar)':
        return 'level:9'
    return next((f'level:{level}' for _, name, level in COUNT_FIELDS if name == label), None)


def action_scope(key, parts, selected_index=None, explicit_part=''):
    """Use stable model indices, never visual row positions or implicit fallback."""
    if key == 'structure':
        if explicit_part and sum(p['id']==explicit_part for p in parts)!=1:
            raise ValueError('Arkivdelen er ikke entydig.')
        return explicit_part
    if key not in ('quality','findings','period','formats') or selected_index is None:
        return ''
    if type(selected_index) is not int or not 0 <= selected_index < len(parts):
        raise ValueError('Valgt arkivdel er ikke tilgjengelig.')
    uid=parts[selected_index]['id']
    if not uid or sum(p['id']==uid for p in parts)!=1:
        raise ValueError('Valgt arkivdel mangler entydig system-ID; ingen overgang til hele uttrekket.')
    return uid


def layout_mode(width, em=10):
    """Responsive workspace in logical pixels, adjusted for effective text size."""
    units=max(0,width)*10/max(8,em)
    return 'small' if units<900 else 'medium' if units<1350 else 'large'
