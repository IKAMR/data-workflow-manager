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
            created_date=ident.get('created_date'),closed_date=ident.get('closed_date'),
            observed_start=observed['first'],observed_end=observed['last'],
            status=ident.get('status'),folders=count(p.get('folder_count')),
            registrations=count(p.get('registration_count')),
            descriptions=count(p.get('document_description_count')),
            objects=count(p.get('document_object_count')),journalposts=count(p.get('journalpost_count')),
            technical=p.get('status'),years=years))
    inv=inventory or {}
    return dict(job=snapshot.job_id,name=snapshot.job_name,version=version,
        owner=meta.get('owner_org'),producer=meta.get('producer_org'),
        system=meta.get('system'),system_version=meta.get('system_version'),
        start=meta.get('period_start'),end=meta.get('period_end'),
        counts=[(label,count(summary.get(key))) for key,label,_ in COUNT_FIELDS],
        parts=members,journalposts=count(summary.get('journalpost_count')),files=count(inv.get('files')),size=count(size),
        scope=inv.get('scope'),profile=profile,inventory_error=inventory_error,
        technical=(report.get('technical_validation') or {}).get('status'),
        technical_summary=(report.get('technical_validation') or {}).get('summary') or {})

def load(work,job_id,name,uid,profile,*,cancelled=None,progress=None,include_review=False):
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
    from app.extraction_dashboard_v031_a35 import read_metrics, inventory_rows, puid_segments
    model['dashboard_metrics']=read_metrics(ctx,model['parts'],cancelled=cancelled,progress=progress)
    model['format_rows']=inventory_rows(inventory)
    model['puid_segments']=puid_segments(inventory)
    model["job_uid"]=uid
    model["report_sha"]=ctx.anchors[ctx.report_rel]
    model["report_rel"]=ctx.report_rel
    from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
    try:
        model['assessment_status']=read_status(ctx.work,ctx.report_rel,model['report_sha'],job_id,uid,cancelled=cancelled)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError):
        a46.check_cancel(cancelled)
        model['assessment_status']={}
    if include_review:
        from app.extraction_review_v031_a36 import read_panel, add_saved_ks
        try:model['review_panel']=read_panel(ctx.work,ctx.report_rel,model['report_sha'],job_id,uid,cancelled=cancelled)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            a46.check_cancel(cancelled);model['review_panel']={'error':str(exc)}
        add_saved_ks(model,ctx.work,ctx.report_rel,model['report_sha'],uid,profile,cancelled=cancelled)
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
    if key not in ('quality','findings','period','formats','xml','review_note','review_decision','review_records','review_history') or selected_index is None:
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


def panel_layout(preset, small=False):
    """Shared topology and proportional defaults (inner, outer)."""
    if preset=='parts' and not small:
        return ('side','vertical',('structure','years'),'parts',(35,65),(46,54))
    if preset=='years':
        return ('stack','vertical' if small else 'horizontal',
                ('structure','parts'),'years',(30,70),(64,36))
    if preset=='tables':
        return ('stack','vertical' if small else 'horizontal',
                ('structure','parts'),'years',(28,72),(100,0))
    return ('stack','vertical' if small else 'horizontal',
            ('structure','parts'),'years',(30,70),(48,52))


def proportional_sizes(weights, extent):
    """QSplitter.setSizes takes pixels, not stretch weights."""
    total=sum(weights)
    if total<=0:return [0]*len(weights)
    extent=max(1,int(extent))
    return [round(extent*w/total) for w in weights]


# Four independent saved series; journalposts are a subset, not a fifth layer.
HOME_METRICS = (('folder','Mapper','folders'), ('registration','Registreringer','registrations'),
                ('document_description','Dokumentbeskrivelser','descriptions'),
                ('document_object','Dokumentobjekter','objects'))


# Same four levels as the annual chart, in hierarchy order. Values are
# independent saved A250 totals, not reconstructed from the year series.
PART_COUNT_COLUMNS=(('Mapper','folders'),('Registreringer','registrations'),
                    ('Dok.beskr.','descriptions'),('Dok.objekter','objects'))

def part_count_values(part):
    return tuple(part.get(key) for _,key in PART_COUNT_COLUMNS)


def annual_overview(parts):
    """Aggregate known observations only. Missing evidence is never a zero.

    A complete reconciled series can imply zero in unlisted years. Otherwise
    the known subtotal is marked incomplete and undated/unrepresented counts
    remain a separate quantity (not inferred to be invalid dates).
    """
    parts=tuple(parts)
    series={key:[] for key,_,_ in HOME_METRICS}
    observed=set()
    for part in parts:
        by_key={row['key']:row['counts'] for row in part.get('years',())}
        for key,_,total_key in HOME_METRICS:
            values=by_key.get(key)
            total=count(part.get(total_key))
            if values is not None:
                values={int(y):n for y,n in values.items()}
                observed.update(values)
            complete=bool(values) and total is not None and sum(values.values())==total
            series[key].append((values,total,complete))
    rows=[]
    for year in sorted(observed):
        row={'year':year,'partial':[]}
        for key,_,_ in HOME_METRICS:
            values=series[key]
            known=[v[year] if year in v else 0 for v,_,complete in values
                   if v is not None and (year in v or complete)]
            row[key]=sum(known) if known else None
            if len(known)!=len(parts):row['partial'].append(key)
        rows.append(row)
    remainder={}
    for key,_,_ in HOME_METRICS:
        entries=series[key]
        remainder[key]=(sum(total-sum(v.values()) for v,total,_ in entries)
                        if entries and all(v is not None and total is not None and
                           sum(v.values())<=total for v,total,_ in entries) else None)
    return rows,remainder



def part_period_label(model, part):
    from noark5_workflow.reporting.period_assessment_a16 import period_record_label
    if not part.get('id'):
        return 'Uten entydig system-ID'
    bucket = (model.get('assessment_status') or {}).get('part:'+part['id'])
    return period_record_label(bucket.get('period_assessment')) if bucket is not None else 'Ikke verifisert'
