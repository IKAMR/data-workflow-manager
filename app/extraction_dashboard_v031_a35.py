"""Read-only dashboard metrics from the exact A250/A130/Siegfried binding."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from app.analysis_overview_v030_a22 import count
from noark5_workflow.reporting.report_content_a201 import DISTRIBUTIONS as BASE_DISTRIBUTIONS, SCALARS
# Existing A130 catalogue metric IDs; no new XPath or inferred distributions.
DISTRIBUTIONS = {**BASE_DISTRIBUTIONS,
    'archive_status': ('kdrs.c01','archive_status_counts','Arkivstatus',False,False),
    'archive_part_status': ('kdrs.c02','archive_part_status_counts','Arkivdelstatus',False,False),
    'document_medium': ('kdrs.c02','document_medium_counts','Dokumentmedium (dokumentbeskrivelse)',False,True),
    'screening_document': ('kdrs.f08','screening_document_counts','Skjerming dokument',False,True),
    'screening_metadata': ('kdrs.f08','screening_metadata_counts','Skjerming metadata',False,True),
    'grading': ('kdrs.f09','grading_value_counts_v50','Gradering (v5.0)',False,False),
}
# None means no bound categorical metric in the current normal catalogue.
STANDARD_FIELDS = (
    ('M050','Arkivstatus','archive_status'),('M051','Arkivdelstatus','archive_part_status'),
    ('M052','Saksstatus','folder_status'),('M053','Journalstatus','journalpost_status'),
    ('M054','Dokumentstatus','document_status'),('M056','Presedensstatus',None),
    ('M082','Journalposttype','journalpost_type'),('M087','Korrespondanseparttype','correspondence_type'),
    ('M089','Slettingstype','deletion_type'),('M217','Tilknyttet registrering som','document_relation'),
    ('M300','Dokumentmedium','document_medium'),('M450','Kassasjonsvedtak','disposal_decision'),
    ('M503','Skjerming dokument','screening_document'),('M506','Gradering','grading'),
    ('M508','Elektronisk signatur verifisert',None),('M619','Avskrivningsmåte','writeoff_method'),
    ('M700','Variantformat','variant_format'),
)
# Additional current catalogue standard checks beyond the historical 17.
OTHER_FIELDS = (('M500','Tilgangsrestriksjon','access_restriction'),
                ('M502','Skjerming metadata','screening_metadata'))


PANELS = (
    ('structure', 'Arkivstruktur'), ('parts', 'Arkivdeler'), ('years', 'Årsfordeling'),
    ('formats', 'Filformater'), ('journal', 'Journalposter'),
    ('cases', 'Saker og dokumenter'), ('screening', 'Skjerming'),
    ('disposal', 'Bevaring og kassasjon'), ('quality', 'Kvalitet og avvik'),
    ('writeoff','Avskrivning'),('values','Noark-verdilister'),
    ('assessments','Merknader og depotvurderinger'),
)
DEFAULT = ('structure', 'parts', 'years')
EXTRAS = tuple(k for k, _ in PANELS if k not in DEFAULT)
METRICS = {
    'formats': ('document_format', 'variant_format'),
    'journal': ('journalpost_type', 'journalpost_status', 'correspondence_parties',
                'correspondence_type', 'document_flows', 'document_flow'),
    'cases': ('folder_type', 'folder_status', 'registration_type', 'document_type',
              'document_relation', 'document_status', 'main_document_links', 'other_document_links',
              'part_legacy', 'part_noark5', 'notes', 'cross_references', 'precedents'),
    'screening': ('screenings','access_restriction','screening_document','screening_metadata','grading'),
    'writeoff': ('writeoffs','writeoff_method'),
    'values': tuple(k for _,_,k in STANDARD_FIELDS+OTHER_FIELDS if k),
    'disposal': ('disposal_decisions','disposal_decision','performed_disposals',
                 'conversions','deletions','deletion_type'),
}
LIMIT = 30


def normalize_panels(value):
    if not isinstance(value, (list, tuple)):
        return DEFAULT
    result = tuple(k for k, _ in PANELS if k in value)
    return result or DEFAULT


def visible_panels(chosen, preset, focus='all'):
    if focus != 'all':
        return (focus,) if focus in dict(PANELS) else ()
    return tuple(k for k in chosen if not (preset == 'tables' and k == 'years'))


def extra_rows(chosen, narrow=False):
    keys = [k for k in EXTRAS if k in chosen]
    cols = 1 if narrow else 2
    return tuple(tuple(keys[i:i+cols]) for i in range(0,len(keys),cols))


def distribution_rows(label, value):
    if not isinstance(value, dict) or any(not isinstance(k,str) or count(v) is None for k,v in value.items()):
        return [(label,'Ikke dokumentert',None)]
    if not value:
        return [(label,'Ingen registrerte verdier',0)]
    ordered = sorted(value.items(),key=lambda kv:(-kv[1],kv[0]))
    rows = [(label,k or '(tom verdi)',v) for k,v in ordered[:LIMIT]]
    if len(ordered)>LIMIT:
        rows.append((label,f'Øvrige {len(ordered)-LIMIT} kategorier',sum(v for _,v in ordered[LIMIT:])))
    return rows


def _scoped_values(values):
    """Reject duplicate IDs including malformed duplicate entries."""
    if not isinstance(values,dict) or ('_archive_parts' in values and 'archive_parts' in values):
        return {}
    raw=values.get('_archive_parts',values.get('archive_parts',[]))
    if not isinstance(raw,list):
        return {}
    ids=Counter(p.get('archive_part',{}).get('system_id') for p in raw
                if isinstance(p,dict) and isinstance(p.get('archive_part'),dict)
                and isinstance(p['archive_part'].get('system_id'),str))
    return {p['archive_part']['system_id']:p['values'] for p in raw
            if isinstance(p,dict) and isinstance(p.get('archive_part'),dict)
            and isinstance(p['archive_part'].get('system_id'),str)
            and p['archive_part']['system_id'] and ids[p['archive_part']['system_id']]==1
            and isinstance(p.get('values'),dict)}


def read_metrics(ctx, parts, *, cancelled=None, progress=None):
    """Read each needed bound test once, project bounded aggregates only."""
    from app import individual_analysis_v027_a46 as a46
    ids={p['id'] for p in parts if p['id']}
    scopes={'':{},**{sid:{} for sid in ids}}
    by_test={}
    for key in dict.fromkeys(k for keys in METRICS.values() for k in keys):
        spec=DISTRIBUTIONS.get(key) or SCALARS[key]
        by_test.setdefault(spec[0],[]).append((key,spec))
    for tid, defs in by_test.items():
        a46.check_cancel(cancelled)
        if progress: progress('Leser lagrede fagmålinger: '+tid)
        try:
            result, available, _, _=a46.read_bound_test(ctx,tid,cancelled=cancelled)
            values=result.get('values') if available else None
            if not isinstance(values,dict):
                continue
            by_part=_scoped_values(values)
            for sid, raw in [('',values),*((s,v) for s,v in by_part.items() if s in ids)]:
                for key, (_,metric,label,_,allow_part) in defs:
                    if sid and not allow_part:continue
                    value=raw.get(metric)
                    scopes[sid][key]=(distribution_rows(label,value) if key in DISTRIBUTIONS
                                      else [(label,'Antall',count(value))])
        except a46.AnalysisCancelled:
            raise
        except (OSError,ValueError,TypeError,KeyError,RuntimeError,RecursionError):
            a46.check_cancel(cancelled)
    return scopes


def inventory_rows(inv):
    if not inv:
        return [('Siegfried PRONOM','Ikke dokumentert',None)]
    groups=inv.get('groups',[])
    rows=[]
    for group in sorted(groups,key=lambda g:(-g['count'],g['puid']))[:LIMIT]:
        title=' · '.join(str(group.get(k) or '') for k in ('puid','format','version')).strip(' ·')
        rows.append(('Siegfried PRONOM',title or '(ukjent)',group['count']))
    if len(groups)>LIMIT:
        rows.append(('Siegfried PRONOM',f'Øvrige {len(groups)-LIMIT} formatgrupper',None))
    return [('Siegfried – inventar',str(inv.get('scope') or 'Ukjent omfang'),inv.get('files'))]+rows


def panel_rows(model, key, index=None):
    """None selects whole extraction; invalid/ambiguous part never falls back."""
    if not model:
        return []
    whole=index is None
    parts=model.get('parts',[])
    part=None if whole else parts[index] if type(index) is int and 0<=index<len(parts) else {}
    sid='' if whole else part.get('id')
    if not whole and (not sid or sum(p.get('id')==sid for p in parts)!=1):
        return [('Omfang','Arkivdel mangler entydig system-ID',None)]
    if key=='assessments':
        from app.extraction_review_v031_a36 import panel_rows
        return panel_rows(model,sid)
    values=model.get('dashboard_metrics',{}).get(sid,{})
    rows=[]
    totals=dict(model.get('counts',[]))
    if key=='cases':
        rows.extend(('Arkivstruktur',label,totals.get(label) if whole else part.get(field))
                    for label,field in (('Mapper','folders'),('Registreringer','registrations'),
                                       ('Dokumentbeskrivelser','descriptions'),('Dokumentobjekter','objects')))
    if key=='journal':
        rows.append(('Journalposter','Antall',model.get('journalposts') if whole else part.get('journalposts')))
    if key=='formats':
        rows.extend(model.get('format_rows',[]) if whole else
                    [('Siegfried PRONOM','Arkivdelfordeling: åpne Dokumenter og formater',None)])
    # F09 supplies a v5.0-specific value distribution; an empty v5 path is
    # not evidence that historical grading values are absent.
    if model.get('version')!='5.0':
        values={k:v for k,v in values.items() if k!='grading'}
    if key=='values':
        for mid,label,metric in STANDARD_FIELDS+OTHER_FIELDS:
            group=mid+' · '+label
            saved=values.get(metric) if metric else None
            if saved is None:
                rows.append((group,'Ingen lagret verdifordeling',None))
            else:
                rows.extend((group,category,n) for _,category,n in saved)
        return rows
    for metric in METRICS.get(key,()):
        spec=DISTRIBUTIONS.get(metric) or SCALARS[metric]
        rows.extend(values.get(metric,[(spec[2],'Ikke dokumentert',None)]))
    if key=='quality':
        if whole:
            rows.append(('A250','Kontrollutfall',{'ok':'Ingen rapporterte tekniske feil','error':'Tekniske avvik i rapporten'}.get(model.get('technical'),model.get('technical'))))
            labels={'ok':'Gjennomført uten teknisk feil','error':'Teknisk feil',
                    'legacy_disabled':'Deaktivert for eldre kilde','other':'Annen status'}
            rows.extend(('A250 – teststatus',labels.get(k,str(k)),v) for k,v in
                        model.get('technical_summary',{}).items() if count(v) is not None)
        else:
            rows.append(('A250','Kontrollutfall for arkivdelen',part.get('technical')))
        from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
        rows.append(('Faglig status',scope_text(model.get('assessment_status',{}),sid),'–'))
    return rows


MODES=('table','chart','combined')
PALETTE=('#60bca1','#62a8df','#ae97df','#e2859c','#e7bd6c','#77b8c4','#c2a5e0','#e49b6d')
VALUE_COLORS={'standard':'#65b99a','semantic':'#62a8df','additional':'#e8bc67','unknown':'#839397'}

def normalize_mode(mode, default='combined'):
    return mode if mode in MODES else default

@lru_cache(maxsize=1)
def reference_values():
    """Read existing versioned references, not a new compliance assessment."""
    from app.noark_semantic_values_v021_a6 import load_registry
    root=Path(__file__).resolve().parents[1]/'config/noark5/standards'
    semantic=load_registry()
    current=json.loads((root/'noark5_standard_values.json').read_text(encoding='utf-8'))
    refs={}
    for version,sets in current['versions'].items():
        for spec in sets['value_sets'].values():
            # Registry reference values may be obligatory or optional. Listing only.
            refs.setdefault((version,spec['metadata_id']),set()).update(spec['values'])
    for version,fields in semantic['xsd_enumerations_by_version'].items():
        for mid,vals in fields.items():
            refs.setdefault((version,mid),set()).update(vals)
    historical={(c['metadata_id'],v) for c in semantic['concepts']
                for vals in c.get('exact_xsd_literals',{}).values() for v in vals}
    linked={(a['metadata_id'],a['raw_value']) for a in semantic['aliases']
            if a['status']=='owner_confirmed_semantic_example'}
    return refs,historical,linked

def value_state(group,label,n,version):
    fields=STANDARD_FIELDS+OTHER_FIELDS
    mid=next((m for m,title,k in fields
              if group==m+' · '+title or (k and group==DISTRIBUTIONS[k][2])),None)
    if not mid:return None
    if count(n) is None or label in ('(tom verdi)','Ingen registrerte verdier') or label.startswith('Øvrige '):
        return 'unknown'
    if version not in ('3.1','4.0','5.0'):return 'unknown'
    try:refs,historical,linked=reference_values()
    except (OSError,ValueError,KeyError,TypeError):return 'unknown'
    if label in refs.get((version,mid),()):return 'standard'
    if (mid,label) in historical or (mid,label) in linked:return 'semantic'
    if (version,mid) not in refs:return 'unknown'
    return 'additional'

def chart_rows(rows, version):
    """Per-group scales; never add totals to category distributions."""
    maxima={}
    for group,label,n in rows:
        if count(n) is not None:maxima[group]=max(maxima.get(group,0),n)
    return [(g,l,n,maxima.get(g,0),value_state(g,l,n,version)) for g,l,n in rows]

def puid_segments(inv, limit=8):
    """First selected PUID per file (existing Siegfried parser contract).
    Stack only when saved group counts reconcile exactly with inventory.
    """
    if not inv or count(inv.get('files')) is None:return []
    groups=inv.get('groups')
    if not isinstance(groups,list) or any(not isinstance(g,dict) or count(g.get('count')) is None or not isinstance(g.get('puid'),str) for g in groups):return []
    if sum(g['count'] for g in groups)!=inv['files']:return []
    totals=Counter()
    for g in groups:totals[g.get('puid') or 'Uidentifisert']+=g['count']
    ordered=sorted(totals.items(),key=lambda r:(-r[1],r[0]))
    top=ordered[:limit]
    if len(ordered)>limit:top.append(('Øvrige PUID',sum(n for _,n in ordered[limit:])))
    return [(label,n) for label,n in top if n>0]


ORIENTATIONS=('auto','vertical','horizontal')
HIERARCHY_COLORS=('#5aa7eb','#79caa1','#ab93e6','#e78399')

def chart_orientation(width, height, preference='auto'):
    """Resolve from actual panel geometry, not screen size or preset."""
    if preference in ORIENTATIONS[1:]:
        return preference
    return 'vertical' if width >= 1.25*max(1,height) else 'horizontal'


def chart_groups(rows, version):
    """Independent axes per measurement; unknown/text values remain explicit."""
    groups={}
    for g,label,n,_,state in chart_rows(rows,version):
        bars=groups.setdefault(g,[])
        color=VALUE_COLORS.get(state,PALETTE[(len(groups)-1)%len(PALETTE)])
        short=label.split(' · ',1)[0] if g=='Siegfried PRONOM' else label
        bars.append((short,((label,n,color),),None))
    return list(groups.items())


def archive_part_groups(parts, indices):
    return [('Arkivobjektnivåer (ikke unike dokumenter)',[
        (parts[i]['title'],tuple((label,parts[i].get(field),HIERARCHY_COLORS[j])
         for j,(label,field) in enumerate((('Mapper','folders'),('Registreringer','registrations'),
                         ('Dokumentbeskrivelser','descriptions'),('Dokumentobjekter','objects')))),i)
        for i in indices])]
