"""Presentation-only extensions to the a1 read model; no new review ledger.

External counts are taken from the exact A210/A230-bound evidence, never from
an arbitrary latest file. Context scope is a read-only projection of the
original Arkade finding, distinguished from an XML object-level binding.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import re
import sqlite3


STATE_LABELS = {
    'available': 'Tilgjengelig', 'partial': 'Delvis tilgjengelig',
    'missing': 'Mangler grunnlag', 'outside_scope': 'Utenfor kartlagt omfang',
    'unmapped': 'Ikke kartlagt', 'unavailable': 'Utilgjengelig',
    'unknown': 'Ukjent', 'not_run': 'Ikke i kjøringen',
    'source_missing': 'Kildefil mangler', 'evidence_error': 'Evidensfeil',
    'error': 'Testfeil', 'disabled_by_legacy_source': 'Deaktivert i historisk kilde',
    'match': 'Samsvar', 'mismatch': 'Ulikt', 'not_comparable': 'Ikke sammenlignbart',
    'ok': 'Gjennomført', 'saved_index': 'Lagret indeks',
}
LABELS = {
    'archive_part_closed_date_range': 'Arkivdelens avsluttetDato – ytterdatoer',
    'archive_part_created_date_range': 'Arkivdelens opprettetDato – ytterdatoer',
    'incoming_separator': 'Innkommende periodeskille', 'outgoing_separator': 'Utgående periodeskille',
    'access_restriction_counts': 'Tilgangsrestriksjoner – fordeling',
    'screening_document_counts': 'Skjerming av dokument – fordeling',
    'screening_metadata_counts': 'Skjerming av metadata – fordeling',
    'case_date_range': 'Saksdato – ytterdatoer', 'folder_closed_date_range': 'AvsluttetDato (mappe) – ytterdatoer',
    'folder_created_date_range': 'OpprettetDato (mappe) – ytterdatoer',
    'meeting_date_range': 'Møtedato – ytterdatoer', 'case_folder_created_per_year': 'Saksmapper opprettet per år',
    'class_with_subclass_and_folder': 'Klasser med både underklasse og mappe',
    'cross_reference_children': 'Kryssreferanser – underposter',
    'folder_without_specialization': 'Mapper uten spesialisering',
    'registration_without_specialization': 'Registreringer uten spesialisering',
    'meeting_folder_count': 'Antall møtemapper', 'closed_meeting_folder_count': 'Avsluttede møtemapper',
    'document_number_count': 'Registrerte dokumentnumre', 'note_count': 'Antall merknader',
    'document_description_created_per_year': 'Dokumentbeskrivelser opprettet per år',
    'document_object_parent_created_counts': 'Datoer fra dokumentobjektets overordnede objekt (lagret fordeling)',
    'document_object_parent_created_per_year': 'Årsfordeling fra overordnet objekt',
    'format_count': 'Registrerte formatverdier', 'format_details_count': 'Registrerte formatdetaljer',
    'version_number_count': 'Registrerte versjonsnumre', 'conversion_tool_count': 'Registrerte konverteringsverktøy',
    'converted_from_format_count': 'Registrerte konvertert-fra-formater',
    'converted_to_format_count': 'Registrerte konvertert-til-formater',
    'disposal_decision_value_counts': 'Kassasjonsvedtak – verdifordeling',
    'part_count_v50': 'Part (v5.0) – antall', 'sakspart_count_v31_v40': 'Sakspart (v3.1/v4.0) – antall',
    'arkivdel': 'Arkivdel', 'klasse': 'Klasse', 'mappe': 'Mappe',
    'registrering': 'Registrering', 'dokumentbeskrivelse': 'Dokumentbeskrivelse',
}
for i in range(1, 5):
    LABELS[f'level_{i}'] = f'Hierarkinivå {i}'


def metric_label(test_id, metric, fallback):
    # The C15 expressions count direct dokumentbeskrivelse children, not
    # registrations with/without a main document. Preserve original numbers.
    if test_id == 'kdrs.c15':
        if metric == 'main_document_count':
            return 'Dokumentbeskrivelser tilknyttet som hoveddokument'
        if metric == 'non_main_document_count':
            return 'Dokumentbeskrivelser ikke tilknyttet som hoveddokument'
    return LABELS.get(metric, fallback)


def display_status(status):
    return STATE_LABELS.get(status, status)


def readable(value, indent=0):
    """Render bounded stored preview without pretending omitted rows are read."""
    pad = '  ' * indent
    if isinstance(value, dict):
        if not value: return pad + 'Ingen poster i lagret objekt'
        lines = []
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                lines.extend([pad + str(key) + ':', readable(item, indent+1)])
            else: lines.append(pad + str(key) + ': ' + readable(item).strip())
        return '\n'.join(lines)
    if isinstance(value, (list, tuple)):
        if not value: return pad + 'Ingen poster i lagret liste'
        return '\n'.join(pad + f'{i+1}.\n' + readable(item, indent+1) if isinstance(item, (dict,list))
                         else pad + f'{i+1}. ' + readable(item).strip() for i,item in enumerate(value))
    if value is None: return pad + 'Ukjent (null)'
    if value is True: return pad + 'Ja'
    if value is False: return pad + 'Nei'
    if value == '': return pad + '(tom tekst)'
    return pad + str(value)


def short_distribution(value, original, truncated=False):
    if isinstance(value, dict) and value and len(value) <= 4 and not any(isinstance(v,(dict,list)) for v in value.values()):
        text = ' | '.join(f'{k}: {readable(v)}' for k,v in value.items())
        if len(text) <= 220:
            return text + (' … (utdrag)' if truncated else '')
    return original


def bound_external(ctx, kind, *, cancelled=None):
    """Read the exact A210 sources and manifest, pinned by A46's canonical hash."""
    from app import individual_analysis_v027_a46 as a46
    canonical_rel = 'noark5_evidence/canonical-results.json'
    canonical, _ = a46._read(a46.work_file(ctx.work, canonical_rel), expected=ctx.anchors[canonical_rel], cancelled=cancelled)
    ref = (canonical.get('a7_evidence_sources') or {}).get(kind)
    if not isinstance(ref, dict):
        raise ValueError('Ingen A210-kilde for ' + kind)
    rel, manifest_rel = ref.get('file'), ref.get('manifest')
    path = a46.work_file(ctx.work, rel)
    if not a46.HEX.fullmatch(str(ref.get('manifest_sha256') or '')):
        raise ValueError('A210 mangler manifesthash')
    manifest, _ = a46._read(a46.work_file(ctx.work, manifest_rel), expected=ref['manifest_sha256'], cancelled=cancelled)
    if not a46.HEX.fullmatch(str(ref.get('sha256') or '')):
        raise ValueError('A210 mangler gyldig kildehash')
    return ref, path, manifest


def verified_arkade_source(ctx, *, cancelled=None):
    """Use A18 with exact A210 source + manifest + preserved original.

    No dependence on an unrelated PRONOM import or the alternative QA builder.
    If A250 lists imports, require this exact import among them; do not switch.
    """
    from app import individual_analysis_v027_a46 as a46
    ref,path,manifest = bound_external(ctx,'arkade_noark',cancelled=cancelled)
    rel = ref['file']
    base = rel.rsplit('/normalized/',1)[0]
    by = manifest.get('imported_by') or {}
    source = manifest.get('source') or {}
    original_hash = source.get('sha256')
    def norm(v): return str(v or '').replace('\\','/')
    if (not rel.startswith('external_evidence/arkade5/') or not rel.endswith('/normalized/arkade5_results.json')
            or ref['manifest'] != base+'/manifest.json' or manifest.get('format_version') != 2
            or manifest.get('import_id') != base.split('/')[-1]
            or by.get('job_id') != ctx.job_id or by.get('job_uid') not in (None,'',ctx.uid)
            or norm(manifest.get('normalized_file')) != rel or not a46.HEX.fullmatch(str(original_hash or ''))):
        raise ValueError('Arkade-importens identitet samsvarer ikke med valgt A210-kilde')
    imports = ((ctx.report.get('external_validation') or {}).get('arkade5') or {}).get('imports') or []
    if imports:
        selected = [r for r in imports if isinstance(r,dict) and norm(r.get('normalized_file')) == rel]
        if len(selected)!=1 or selected[0].get('source_sha256') != original_hash:
            raise ValueError('A210-Arkade-importen er ikke entydig koblet til valgt A250')
    original_rel = norm(source.get('preserved_file'))
    if not original_rel.startswith(base+'/'):
        raise ValueError('Arkade-originalen ligger ikke i valgt import')
    if a46._digest(a46.work_file(ctx.work, original_rel), cancelled) != original_hash:
        raise ValueError('Arkade-originalen har endret SHA-256')
    a46.check_cancel(cancelled)
    return ref,path,original_hash


def arkade_coverage(ctx, *, cancelled=None):
    from app import individual_analysis_v027_a46 as a46
    from noark5_workflow.reporting.qa_control_coverage_v023_a18 import reconcile_controls
    ref,path,original_hash=verified_arkade_source(ctx,cancelled=cancelled)
    rel=ref['file']
    coverage = reconcile_controls(master={'tests':list(ctx.entries.values())},
        depot_tests=(ctx.report.get('technical_validation') or {}).get('tests') or [],
        depot_summary=ctx.report.get('summary') or {}, parts=ctx.report.get('archive_parts') or [],
        arkade_path=path, arkade_source_sha256=ref['sha256'], arkade_original_sha256=original_hash,
        depot_technical_status=str((ctx.report.get('technical_validation') or {}).get('status') or ''))
    a46.check_cancel(cancelled)
    return coverage, (rel,ref['sha256'])


def saved_inventory(ctx, *, cancelled=None):
    """Whole-inventory summary from exact saved Siegfried statistics.

    No live file re-scan, no implicit A29/A280 construction. Per-part counts
    still require the existing A29 verified XML/document mapping.
    """
    from app import individual_analysis_v027_a46 as a46
    from app.document_scope_v027_a29 import inventory_summary, scope_name
    ref,path,m = bound_external(ctx,'siegfried_pronom',cancelled=cancelled)
    stat,_ = a46._read(path,expected=ref['sha256'],cancelled=cancelled)
    job,_ = a46._read(a46.work_file(ctx.work,'job.json'),expected=ctx.anchors['job.json'],cancelled=cancelled)
    props=job.get('job') or {}
    def token(v): return str(v or '').strip().replace('\\','/').rstrip('/').casefold()
    rel=ref['file']; base=rel.rsplit('/',1)[0]
    scope=scope_name(m.get('source_scope'))
    from noark5_workflow.analysis.siegfried_statistics import summarize_dwm_siegfried_statistics
    if summarize_dwm_siegfried_statistics(stat) is None:
        raise ValueError('Ukjent Siegfried-statistikkformat')
    summary=inventory_summary(ctx.report,stat)
    if (not rel.startswith('external_evidence/siegfried/') or not rel.endswith('/pronom_statistics.json')
            or ref['manifest']!=base+'/manifest.json' or m.get('file_type')!='dwm-siegfried-run'
            or m.get('job_id')!=ctx.job_id or m.get('job_uid')!=ctx.uid
            or m.get('run_id')!=base.split('/')[-1] or stat.get('run_id')!=m.get('run_id')
            or not token(m.get('source_root')) or token(m.get('source_root')) not in
            {token(props.get(k)) for k in ('source_extraction','source_root','source_unzipped')}
            or not scope or scope!=summary.scope or summary.files is None or m.get('files_total')!=summary.files):
        raise ValueError(summary.reason or 'Siegfried-statistikk og A210-manifest har motstridende identitet/omfang')
    # A210 pins the statistics and manifest. This is NOT a fresh hash check
    # of every physical document. Preserve every format-group row, not just
    # the first 80 PUID groups from the detailed A46 view.
    return dict(files=summary.files,scope=scope,run_id=m['run_id'],groups=stat['format_groups'],
                source=rel,sha=ref['sha256'],manifest=ref['manifest'],manifest_sha=ref['manifest_sha256'],
                canonical_sha=ctx.anchors['noark5_evidence/canonical-results.json'])


def scope_binding(row, known):
    """Exact recorded part first; otherwise explicit Arkade context systemID.

    A title, substring of an ID, XML line, or test name is never enough.
    An explicit context ID is not promoted to XML object-level verification.
    Conflicting/multiple context paths stay unresolved. Never mutate payload.
    """
    direct=row.get('archive_part_id')
    if isinstance(direct,str) and direct in known:
        return direct,'direct'
    if direct not in (None,'') or row.get('source')!='Arkade 5':
        return '', 'unassigned'
    context=row.get('context')
    if not isinstance(context,str) or len(context)>16000: return '', 'unassigned'
    prefix='Arkivdel (systemID, tittel): '
    # Restrict to one explicit context segment, as supplied by the existing
    # normalized Arkade path. Reject competing IDs/segments.
    if context.count(prefix)!=1 or not context.startswith(prefix) or ' / ' in context:
        return '', 'unassigned'
    ident, comma, title=context[len(prefix):].partition(',')
    if comma and ident in known and title.strip():
        return ident,'arkade_context'
    return '', 'unassigned'


def finding_group(row):
    """Source-specific group identity; never infer equivalent findings by text."""
    return tuple(str(row.get(k)) if row.get(k) is not None else '' for k in ('source','test_id','metadata_id','value','severity')) + (
        str(row.get('message') or '') if not row.get('metadata_id') else '',)


def finding_detail(row, status_labels):
    return '\n'.join((f"{row.get('source','')} | {row.get('test_id','')}",
        'Alvorlighet (kilde): '+str(row.get('severity') or 'Ukjent'),
        'Melding: '+str(row.get('message') or 'Ikke oppgitt'),
        'Metadata-ID: '+str(row.get('metadata_id') or 'Ikke oppgitt'),
        'Observert verdi: '+readable(row.get('value')),
        'Standardverdi: '+readable(row.get('standard_value')),
        'Avleveringsverdi: '+readable(row.get('delivery_value')),
        'Faglig vurdering: '+status_labels.get(row.get('review_status'), row.get('review_status') or 'Ikke vurdert'),
        'Merknad: '+str(row.get('review_comment') or 'Ingen registrert her'),
        *([f"Samlet vurdering: {row['review_group']['id']} (planlagt pulje: {row['review_group']['planned_count']} funn)"] if isinstance(row.get('review_group'), dict) and {'id','planned_count'} <= row['review_group'].keys() else []),
        'Arkivdelkobling: '+str(row.get('_validation_scope_kind') or 'Ikke kartlagt'),
        'Kontekst: '+str(row.get('context') or ''), 'Fil: '+str(row.get('file') or ''),
        'Linjer: '+', '.join(str(n) for n in row.get('lines') or ()),
        'Evidens: '+str(row.get('source_ref') or '')))


def scoped_db(db, part_id, selected, known, *, page=0, page_size=100, group=None, cancelled=None, reviews=None, level=0, mapping=None, version=""):
    """Full-population counts and bounded rows on the existing verified index.

    Groups keep source, test, M-ID, value and severity. Group count is a count
    of source finding records, not unique objects or cross-tool problem count.
    SQL never writes or changes the authoritative KS database.
    """
    from app.validation_workspace_v030_a1 import SEVERITY, matches
    if page<0 or not 1<=page_size<=100: raise ValueError('Ugyldig side')
    conditions=[]; args=[]
    if part_id:
        conditions.append('scope_id(payload)=?');args.append(part_id)
    if level:
        conditions.append('at_level(payload)=1')
    if selected!='all':
        severities=[s for s,c in SEVERITY.items() if matches(c,selected)]
        clause='severity IN ('+','.join('?' for _ in severities)+')' if severities else '0'
        args.extend(severities)
        if selected in ('review','problems'):
            clause='('+clause+' OR severity NOT IN ('+','.join('?' for _ in SEVERITY)+'))';args.extend(SEVERITY)
        conditions.append(clause)
    if group is not None:
        conditions.append('group_id(payload)=?');args.append(json.dumps(group,ensure_ascii=False,separators=(',',':')))
    where=' WHERE '+' AND '.join(conditions) if conditions else ''
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        if level:
            from app.validation_findings_v031_a4 import levels
            conn.create_function('at_level',1,lambda raw:int(level in levels(json.loads(raw),mapping or {},version)),deterministic=True)
        conn.create_function('scope_id',1,lambda raw:scope_binding(json.loads(raw),known)[0],deterministic=True)
        conn.create_function('scope_kind',1,lambda raw:scope_binding(json.loads(raw),known)[1],deterministic=True)
        conn.create_function('group_id',1,lambda raw:json.dumps(finding_group(json.loads(raw)),ensure_ascii=False,separators=(',',':')),deterministic=True)
        conn.set_progress_handler(lambda:int(bool(cancelled and cancelled())),1000)
        total=conn.execute('SELECT count(*) FROM findings'+where,args).fetchone()[0]
        rows=conn.execute('SELECT finding_key,payload FROM findings'+where+' ORDER BY priority,ordinal LIMIT ? OFFSET ?',(*args,page_size,page*page_size)).fetchall()
        group_count=conn.execute('SELECT count(*) FROM (SELECT group_id(payload) FROM findings'+where+' GROUP BY group_id(payload))',args).fetchone()[0]
        groups=conn.execute('SELECT group_id(payload),count(*) FROM findings'+where+' GROUP BY group_id(payload) ORDER BY min(priority),count(*) DESC,group_id(payload) LIMIT ? OFFSET ?',(*args,page_size,page*page_size)).fetchall()
        bindings=dict(conn.execute('SELECT scope_kind(payload),count(*) FROM findings'+where+' GROUP BY scope_kind(payload)',args))
        severity=dict(conn.execute('SELECT severity,count(*) FROM findings'+where+' GROUP BY severity',args))
        conn.create_function('has_review',1,lambda key:int(key in (reviews or {})),deterministic=True)
        reviewed=conn.execute('SELECT coalesce(sum(has_review(finding_key)),0) FROM findings'+where,args).fetchone()[0]
    return dict(total=total,rows=rows,group_total=group_count,groups=[(json.loads(g),n) for g,n in groups],bindings=bindings,severity=severity,reviewed=reviewed)


def puid_preview_rows(value):
    # Use only actual, typed rows from the existing bounded A29 preview.
    # Do not infer missing values, full coverage or unique-file totals.
    if not isinstance(value,list):return ()
    rows=[];seen=set()
    for item in value:
        if not isinstance(item,dict):return ()
        puid,count=item.get('puid'),item.get('count')
        if not isinstance(puid,str) or puid in seen or type(count) is not int or count<0:return ()
        seen.add(puid);rows.append((puid,count))
    return tuple(rows)


def overview_rows(rows, level):
    """A compact summary alongside, never replacing, all measurement rows."""
    from app.validation_workspace_v030_a1 import Row
    if level == 9:
        groups={'Hovedtall','Dokumentregister (A29)','Siegfried – PUID-fordeling','Siegfried – PUID-fordeling (A29)',
                'Arkade – dokumentkontroller','Dokumentavstemming (A29)','Dokumentreferanser (A29)','Avvik og funn per hovedområde','Siegfried – A210','U1/U2-dekning'}
        return [r for r in rows if r.group in groups or r.category in ('error','warning','review','missing')
                or (r.test_id=='siegfried.inventory' and r.label in ('Antall PUID-grupper','Filer i A29-register (valgt omfang)'))]
    if level != 0:
        # Prefer identity and headline counts. All metric rows stay in their
        # original tab, including duplicate independent source observations.
        return [r for r in rows if r.group in ('Hovedtall','Arkivdeler','U1/U2-dekning','Arkade – dokumentkontroller','Siegfried – A210','Dokumentregister (A29)','Dokumentavstemming (A29)','Dokumentreferanser (A29)','Avvik og funn per hovedområde') or r.category in ('error','warning','review','missing')]
    result=[]
    for engine in ('DWM XPath','Arkade 5 Noark'):
        engine_rows=[r for r in rows if r.group==engine]
        if not engine_rows: continue
        good=next((r for r in engine_rows if r.label=='Teknisk OK'),None)
        # Do not sum incomplete/filtered or nonnumeric counts. Keep the
        # actual component rows available, including all eight state counts.
        if good and len(engine_rows)==8:
            try:
                counts={r.label:int(r.value.replace(' ','')) for r in engine_rows}
                total=sum(counts.values()); n=counts['Teknisk OK']
            except (TypeError,ValueError,KeyError):
                result.extend(engine_rows);continue
            category='ok' if n==total and total>0 else 'review' if total else 'missing'
            if counts.get('Rapportert feil'):category='error'
            elif counts.get('Rapportert advarsel'):category='warning'
            result.append(Row(engine,'Teknisk OK / dokumenterte testposter',f'{n} / {total}',
                              'Kildens testutfall, ikke faglig godkjenning',category,good.source,good.sha,
                              '\n'.join(f'{r.label}: {r.value}' for r in engine_rows)))
        else:result.extend(engine_rows)
    base_groups={'Hovedtall','Kontrollstatus','Kontrollgrunnlag','Faglig grunnlag','Faglig status','KS-funn',
                 'KS-funn (direkte binding)','KS-funn (inkl. kildekontekst)','Arkivdelgrunnlag','Dokumentavstemming (A29)','Dokumentregister (A29)','Dokumentreferanser (A29)','Arkade – dokumentkontroller','Siegfried – A210','Avvik og funn per hovedområde'}
    result.extend(r for r in rows if r.group in base_groups)
    # Distinct report-level reconciliation comparisons only. The full A46
    # per-test reconciliation collection remains in Måleverdier.
    result.extend(r for r in rows if r.group=='Avstemming' and r.status in ('Samsvar','Ulikt','Ikke sammenlignbart'))
    return result or list(rows)


def finding_target(row, version):
    if version not in ('3.1','4.0','5.0') or row.get('source')!='DWM avleveringskontroll':
        return None
    mid=row.get('metadata_id')
    if row.get('test_id')!='DWM-AVLEVERING-'+str(mid):return None
    # Presentation routing for the four existing versioned delivery tests.
    # Their actual rules/semantics are unchanged.
    return {'M051':2,'M052':5,'M053':6,'M054':7}.get(mid)
