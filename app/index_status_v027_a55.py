"""Read-only explicit status of each index, independent of a main-job cursor.

The GUI caches these observations as *last checked*, never a live guarantee.
One failing/disconnected job or index cannot suppress the other observations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from app import index_preflight_v027_a54 as preflight
from app import portable_insight_v027_a52 as access
from app.index_execution_v027_a55 import A270, A280
from app.subjob_history_v018_a9 import format_run_timestamp


@dataclass(frozen=True)
class Observation:
    label: str
    detail: str
    checked_at: str
    report_sha256: str = ""
    revision: str = ""
    policy_key: str = ""
    kind: str = "observed"
    historical: bool = False
    summary: dict | None = None  # allowlisted aggregate values only


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def identity(view):
    # Pure snapshot identity; do not probe a potentially offline volume on a UI tick.
    return (str(getattr(view,'job_uid','') or ''),
            str(getattr(view,'effective_work_operations','') or ''))


def describe(p,operation):
    if operation==A270:
        if p.metadata is None:
            return 'Ikke undersøkt'
        if p.metadata.extra_bytes==(0,0):
            return 'Klargjort – verifisert grunnlag'
        return 'Mangler / nytt grunnlag'
    s=p.document_status
    if s is None: return 'Mangler verifisert indeks'
    state=s.get('state')
    labels={'not_started':'Ikke startet','paused':'Stoppet','failed':'Feilet',
            'recovery':'Gjenoppretting kreves','running':'Pågår','finished':'Behandlet'}
    label=labels.get(state,'Ukjent status')
    if s.get('done') is not None:
        label+=f" {s['done']}/{s['total']} · {s['indexed']} med tekst · {s.get('counts',{}).get('error',0)} feil · {s.get('pending',s['total']-s['done'])} gjenstående"
    if state=='finished' and s.get('indexed')!=s.get('total'):
        label+=' (med fil-/ekstraksjonsfeil)' if s.get('counts',{}).get('error',0) else ' (utelatelser)'
    return label


def observe(p,operation):
    label=describe(p,operation)
    if p.blocked:
        label+=' · start sperret'
    from app.index_observation_v030_a19 import policy_key
    revision=str((p.document_status or {}).get('relative') or '') if operation==A280 else getattr(p,'metadata_revision','')
    return Observation(label,preflight.format_estimate(p),now(),getattr(p.selection,'report_sha256',''),
                       revision,policy_key(p.limits))


def history(selection):
    from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
    from app.index_execution_v027_a55 import _identity, _safe_history
    root,_=_identity(selection); _safe_history(root,selection.job_id)
    store=OperationHistoryStore(root,selection.job_uid)
    rows=[]
    for operation,code in ((A270,'A270'),(A280,'A280')):
        entries=store.list_runs(operation_id=operation,limit=10)
        latest_ok=next((row for row in entries if row.execution_ok is True),None)
        for row in entries:
            verdict=('OK' if row.execution_ok is True else 'Ikke fullført' if row.execution_ok is False else row.execution_status)
            note=' · siste vellykkede registrerte kjøring' if row is latest_ok else ''
            if latest_ok is not None and row.execution_ok is False and row.recorded_at<=latest_ok.recorded_at:
                note=' · tidligere feil (historisk)'
            rows.append((row.recorded_at,f'{format_run_timestamp(row.recorded_at)} · {code} · {row.run_kind} · {verdict} · {row.run_id}{note}'))
    return '\n'.join(text for _,text in sorted(rows,reverse=True)) or 'Ingen registrert ordinær indekshistorikk (eldre indeks kan finnes).'


def _artifact_names(work, relative, suffix, cancelled):
    """Bounded directory inspection only; absence does not require inventorizing Source."""
    from app import insight_preparation_v027_a52 as prep
    from app.detail_viewer_v027_a48 import linked
    folder = prep._folder(work, relative)
    if folder is None:
        return ()
    names = []
    for n, path in enumerate(folder.iterdir()):
        access._check(cancelled)
        if n >= 1000:
            raise access.AccessError('For mange indeksartefakter i Work')
        if path.name.endswith(suffix):
            if linked(path) or not path.is_file():
                raise access.AccessError('Utrygg indeksartefakt')
            names.append(path.name)
    return tuple(names)


def _metadata_status(context, work, workflow, *, cancelled, progress):
    from app import insight_preparation_v027_a52 as prep
    prefix = 'Lagret kjørestatus: '+workflow+'\n'
    names = _artifact_names(work, prep.INDEX_DIR, '.json', cancelled)
    db_names = _artifact_names(work, prep.INDEX_DIR, '.sqlite', cancelled)
    if context is None:
        label = 'Ikke verifisert – objektgrunnlag utilgjengelig' if names or db_names else 'Mangler'
        return Observation(label,prefix+'Ingen lesbar rapportbundet A37-objektindeks.\nKontroller grunnlaget før eventuell klargjøring.',now())
    report = context.report.digest
    choices = prep.metadata_choices(context,cancelled)
    if not choices:
        label = 'Mangler'
        if names:
            label = 'Utdatert – annen binding'
            for name in names:
                try:
                    doc,_=access._read_json(work,prep.INDEX_DIR+'/'+name,128_000,cancelled)
                except (OSError,ValueError,TypeError):
                    access._check(cancelled)
                    label='Skadet / uleselig manifest'
                    continue
                if (doc.get('job_uid')==context.job_uid and doc.get('report_sha256')==report
                        and doc.get('arkivstruktur_sha256')==context.source_sha256):
                    label=('Ufullstendig artefakt' if doc.get('complete') is not True else 'Skadet / ugyldig manifest')
                    break
        elif db_names:
            label='Ufullstendig artefakt – manifest mangler'
        elif workflow in ('Ikke valgt','Ikke startet','Feilet','Avbrutt','Pågår'):
            label=workflow+' – ingen indeks'
        return Observation(label,prefix+'Ingen komplett rot-XML-indeks med gjeldende rapport-/objektbinding.\nIngen indeks bygges av statuskontrollen.',now(),report)
    if progress: progress('Kontrollerer rot-XML-fingeravtrykk')
    sources = prep._source_files(context,cancelled,progress) if context.source is not None else None
    compatible = [r for r in choices if sources is None or prep._source_identity(r['sources']) == sources]
    if not compatible:
        return Observation('Utdatert',prefix+'Rot-XML-fingeravtrykk avviker fra lagret indeks. Tidligere generasjon beholdes.',now(),report)
    errors = []
    for row in compatible:
        access._check(cancelled)
        try:
            if progress: progress('Verifiserer rot-XML SQLite og manifest')
            index = prep.open_metadata(context,row['relative'],cancelled,progress)
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            access._check(cancelled)
            errors.append(str(exc) or type(exc).__name__)
            continue
        if sources is not None and prep._source_files(context,cancelled,progress) != sources:
            return Observation('Utdatert / endring under kontroll',prefix+'Rot-XML-grunnlaget ble endret under lesingen.',now(),report)
        def number(n): return f'{n:,}'.replace(',', ' ')
        def size(n): return f'{n/1048576:,.2f} MiB ({number(n)} byte)'.replace(',', ' ')
        detail = [prefix+'Rapport, objektindeks, manifest, SQLite-bytes og tabelltall kontrollert.',
                  f'Objektindeks: {number(context.row_count)} objekter · {size(context.index.signature[0])}.',
                  f'Rot-XML: {number(index.metrics["rows"])} indekserte verdier · {size(index.metrics["bytes"])}.',
                  'Dekning (indekserte verdier, ikke antall Noark-objekter):',
                  f'{"XML-kilde":24} {"Verdier":>15}  {"Kildestørrelse":>20}']
        for src in index.sources:
            detail.append(f'{src["key"]:24} '+('mangler i lagret kildegrunnlag' if src['state']=='missing'
                else f'{number(src["rows"]):>15}  {size(src["source_bytes"])}'))
        detail.extend(['arkivuttrekk.xml inngår ikke i denne indeksen.',
                       'Tallene beskriver indeksens projeksjon, ikke normativ dekning eller alle XML-verdier. Dokumentfulltekst er separat.',
                       'Åpne Innsyn for metadataoppslag uten ny hovedkontroll.' if sources is not None else
                       'Source er ikke tilgjengelig/verifisert nå. Indeksen er lesbar mot lagret grunnlag, ikke bekreftet mot dagens Source.'])
        return Observation('Tilgjengelig – verifisert' if sources is not None else 'Lesbar – historisk grunnlag',
                           '\n'.join(detail),now(),report,index.manifest.relative,historical=sources is None,
                           summary={'objects':context.row_count,'values':index.metrics['rows'],
                                    'sources':{src['key']:src['rows'] if src['state']=='observed' else None for src in index.sources}})
    return Observation('Skadet / ikke verifisert',prefix+'Ingen kompatibel indeks bestod kontroll: '+errors[0],now(),report)


def _document_status(context, work, workflow, limits, *, cancelled, progress):
    from app import document_index_v027_a53 as docs
    from app.index_observation_v030_a19 import policy_key
    from app.index_summary_v031_a33 import CATEGORY_LABELS, document_summary
    prefix = 'Hovedjobbens kjøremarkør: '+workflow+'\n'
    names = _artifact_names(work,docs.INDEX_DIR,'.sqlite',cancelled)
    if not names:
        label = workflow+' – ingen indeks' if workflow in ('Ikke valgt','Ikke startet','Feilet','Avbrutt','Pågår') else 'Mangler'
        return Observation(label,prefix+'Ingen dokumenttekstindeks funnet. Metadatasøk krever ikke A280. Velg A280 som valgfritt etterarbeid ved behov.',now())
    if context is None or context.source is None:
        return Observation('Utilgjengelig – grunnlag ikke verifisert',prefix+'Dokumentindeks finnes, men rapportbundet Source/objektgrunnlag mangler.',now())
    if progress: progress('Kontrollerer inventar for eksisterende dokumentindeks')
    plan = docs.make_plan(context,limits=limits,cancelled=cancelled,progress=progress)
    data = docs.status(plan,cancelled=cancelled,deep=True,progress=progress)
    state = data['state']
    if state == 'not_started':
        label = 'Utdatert – annen binding / policy'
    elif state == 'finished':
        label = 'Tilgjengelig – verifisert'
        if data['counts'].get('error',0) or data['counts'].get('timeout',0):
            label = 'Fullført med ekstraksjonsfeil'
        elif data['indexed'] != data['total'] or data['counts'].get('limited',0):
            label += ' (begrenset dekning)'
    else:
        label = {'paused':'Delvis / stoppet','failed':'Feilet','recovery':'Gjenoppretting kreves',
                 'running':'Pågår'}.get(state,'Ikke verifisert')
    detail = [prefix+'Dokumentfulltekst (separat fra A270).', 'Status: '+label,
              ('Forventet revisjon: ' if state in ('not_started','recovery') else 'Verifisert revisjon: ')+plan.relative]
    if state == 'not_started':
        conflict=docs.checkpoint_conflict(plan,cancelled=cancelled)
        if conflict:
            detail.append(conflict)
    else:
        detail.append('Lagret SQLite-kontrollpunkt: '+state)
        detail.append('Gjenopptakelse: '+('mulig etter forhåndskontroll' if state in ('paused','failed') else
            'gjenoppretting kreves' if state=='recovery' else 'ikke nødvendig' if state=='finished' else 'ikke verifisert'))
    if state != 'not_started':
        for key, title in (('total','Inventar'),('done','Behandlet'),('indexed','Med tekst'),('pending','Gjenstående'),
                           ('index_bytes','Indeksbytes'),('read_bytes','Leste kildebytes'),('chars','Tegn')):
            value=data.get(key)
            detail.append(title+': '+(str(value) if value is not None else 'ukjent'))
        detail.extend(f'{CATEGORY_LABELS.get(k,k)}: {v}' for k,v in sorted(data.get('counts',{}).items()))
        if data.get('counts',{}).get('error',0):
            detail.append('Fil-/ekstraksjonsfeil: '+str(data['counts']['error'])+
                          ' – se Dokumentdekning og klargjør nytt forsøk.')
        if state=='failed' and data.get('message'):
            detail.append('Stoppårsak: '+data['message'])
    detail.append('Ingen ny dokumenttekst ble lest eller indeks skrevet av statuskontrollen.')
    return Observation(label,'\n'.join(detail),now(),context.report.digest,
                       '' if state=='not_started' else data.get('relative',''),policy_key(limits),
                       summary=document_summary(data))


def inspect_all(selections,*,limits=None,workflow=None,cancelled=None,progress=None):
    """Only read the current report-bound artifacts, never estimate or build."""
    from app import insight_preparation_v027_a52 as prep
    workflow = workflow or {}
    result=[]
    for selection in selections:
        access._check(cancelled)
        observations={}
        context=None
        error=''
        if progress: progress(selection.job_id+' · verifiserer rapport og objektindeks')
        job_progress=(lambda message:progress(selection.job_id+' · '+message)) if progress else None
        try:
            # Ensures current report + persistent Work identity; no builders.
            prepared=prep.prepare_job(selection,build=False,cancelled=cancelled,progress=job_progress)
            context=prepared.context
            if context is None: error=prepared.message
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            access._check(cancelled)
            error=str(exc) or type(exc).__name__
        for operation in (A270,A280):
            access._check(cancelled)
            state=workflow.get(selection.job_id,{}).get(operation,'Ikke undersøkt i kjørehistorikk')
            if progress: progress(selection.job_id+' · '+('A270' if operation==A270 else 'A280'))
            try:
                # Do not inspect unrelated artifacts when the registered Work
                # identity is unavailable. A missing A37 with valid identity
                # still allows detection of absent document afterwork.
                from app.index_execution_v027_a55 import _identity
                work,_=_identity(selection,cancelled)
                if operation==A270:
                    obs=_metadata_status(context,work,state,cancelled=cancelled,progress=job_progress)
                else:
                    obs=_document_status(context,work,state,limits,cancelled=cancelled,progress=job_progress)
                if error:
                    from dataclasses import replace
                    obs=replace(obs,detail=obs.detail+'\nGrunnlag: '+error)
                observations[operation]=obs
            except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                access._check(cancelled)
                observations[operation]=Observation('Utilgjengelig / ikke verifisert','Lagret kjørestatus: '+state+'\n'+str(exc),now())
        from app.index_activity_v030_a32 import emit
        emit(job_progress,'history')
        access._check(cancelled)
        try: details=history(selection)
        except (OSError,ValueError,RuntimeError) as exc: details='Historikk utilgjengelig: '+str(exc)
        access._check(cancelled)
        result.append((selection.job_id,observations,details))
    return tuple(result)
