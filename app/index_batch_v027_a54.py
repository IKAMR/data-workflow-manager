"""Sequential opt-in index afterwork. No job plan, controls or status mutation."""
from dataclasses import dataclass
import sqlite3
from app import index_preflight_v027_a54 as resources
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app import portable_insight_v027_a52 as access


@dataclass(frozen=True)
class Request:
    selection: prep.JobSelection
    metadata: bool
    documents: bool
    blocked_reason: str = ''


def estimate_batch(requests, *, limits=None, cancelled=None, progress=None):
    seen=set(); results=[]
    for request in requests:
        access._check(cancelled)
        if getattr(request,'blocked_reason',''):raise ValueError(request.blocked_reason)
        key=access._root(request.selection.work)
        if key in seen: raise ValueError('Samme Work er valgt flere ganger')
        seen.add(key)
        if progress: progress('Forhåndskontroll: '+request.selection.job_id)
        job_progress=(lambda message:progress(request.selection.job_id+' · '+message)) if progress else None
        results.append((request,resources.inspect(request.selection,metadata=request.metadata,documents=request.documents,
                                                   limits=limits,cancelled=cancelled,progress=job_progress)))
    return tuple(results)


def eta(status):
    if status.get('state')=='finished': return '0 s'
    if status.get('pending') == 0: return 'avsluttende kontroll gjenstår'
    if 'live_eta' in status: return str(status['live_eta'])
    done=status.get('done'); seconds=status.get('seconds'); pending=status.get('pending')
    if done is None or seconds is None or pending is None or done<5 or seconds<=0: return 'ukjent (for lite målegrunnlag)'
    # Includes skipped/unsupported files; broad interval, not a promise.
    value=seconds/done*pending
    return f'{value*.5/60:.1f}–{value*3/60:.1f} min (grovt anslag)'


def status_label(s):
    if not s: return 'Ikke undersøkt'
    if s.get('done') is None: return s.get('message') or 'Kontrollpunkt utilgjengelig'
    return f"{s['state']} · {s['done']}/{s['total']} behandlet · {s['indexed']} med tekst · {s.get('counts',{}).get('error',0)} feil · {s.get('pending',s['total']-s['done'])} gjenstående · rest {eta(s)}"


def execute(request, approved, *, cancelled=None, progress=None, on_status=None):
    """Recheck approved exact report, file signatures and disk capacity."""
    if approved.blocked: raise ValueError('; '.join(approved.blocked))
    p=resources.inspect(approved.selection,metadata=request.metadata,documents=request.documents,
                        limits=approved.limits,cancelled=cancelled,progress=progress)
    if p.xml!=approved.xml or p.entries!=approved.entries:
        raise ValueError('Inventar endret etter forhåndskontroll; velg ny forhåndskontroll')
    if p.blocked: raise ValueError('; '.join(p.blocked))
    if on_status: on_status('Klargjør metadata' if request.metadata else 'Verifiserer arkivstruktur')
    result=prep.prepare_job(p.selection,build=True,metadata=request.metadata,cancelled=cancelled,progress=progress)
    if result.context is None: raise ValueError(result.message)
    if on_status and request.metadata: on_status('Metadata ferdig')
    if request.documents:
        plan=docs.make_plan(result.context,limits=p.limits,cancelled=cancelled,progress=progress)
        if plan.entries!=p.entries: raise ValueError('Dokumentinventar endret etter forhåndskontroll')
        s=docs.run(plan,cancelled=cancelled,progress=(lambda s:on_status(status_label(s))) if on_status else None,protect_checkpoint=True)
        return status_label(s)
    return 'Metadata ferdig'


def run_batch(approved, *, cancelled=None, progress=None, on_status=None):
    result=[]
    for request,p in approved:
        if cancelled and cancelled(): break
        jid=request.selection.job_id
        try:
            if progress: progress(jid+' · indeksklargjøring')
            message=execute(request,p,cancelled=cancelled,progress=progress,
                            on_status=(lambda s:on_status(jid,s)) if on_status else None)
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            message='Stoppet / sperret: '+str(exc)
        result.append((jid,message))
        if on_status: on_status(jid,message)
        if cancelled and cancelled(): break
    return tuple(result)


def run_logged_batch(approved, *, settings=None, cancelled=None, progress=None, on_status=None):
    """Explicit afterwork through ordinary executor, separate A270/A280 records.

    Do not invoke a subsequent scope for a job after its selected scope fails;
    other selected jobs remain independent. Cancellation stops the queue.
    """
    from app.index_execution_v027_a55 import A270,A280,run_afterwork
    from app.index_status_v027_a55 import Observation,now,describe
    from types import SimpleNamespace
    results=[]
    for request,p in approved:
        if cancelled and cancelled(): break
        jid=p.selection.job_id
        for operation,selected in ((A270,request.metadata),(A280,request.documents)):
            if not selected: continue
            if cancelled and cancelled(): break
            def notify(label,detail='',data=None):
                if on_status:
                    from app.index_observation_v030_a19 import policy_key
                    data=data or {}
                    revision=(data.get('relative') or (getattr(p,'document_status',None) or {}).get('relative')
                              if operation==A280 else (data.get('metadata_metrics') or {}).get('relative') or getattr(p,'metadata_revision',''))
                    from app.index_summary_v031_a33 import document_summary
                    observed_summary=document_summary(data) if operation==A280 else None
                    on_status(jid,operation,Observation(label,detail,now(),getattr(p.selection,'report_sha256',''),
                        str(revision or ''),policy_key(getattr(p,'limits',None)),'execution',summary=observed_summary))
            notify('Pågår')
            try:
                result=run_afterwork(p,operation,settings=settings,cancelled=cancelled,
                    progress=(lambda message:progress(jid+' · '+message)) if progress else None)
                if result.ok and operation==A280:
                    label=describe(SimpleNamespace(document_status=result.data),A280)
                elif result.ok: label='Klargjort' + (' · gjenbrukt' if result.data.get('reused') else '')
                else: label='Stoppet / ikke fullført'
                detail=result.message
                if operation==A280:
                    current=result.data if 'done' in result.data else result.data.get('last_committed')
                    if current and current.get('done') is not None:
                        heading='Kjøreresultat' if result.ok else 'Sist rapporterte varige tellere (ikke ny statuskontroll)'
                        detail += '\n'+heading+': '+describe(SimpleNamespace(document_status=dict(current,state=result.data.get('state'))),A280)
                    notify(label,detail,result.data)
                else:
                    notify(label,detail,getattr(result,'data',None))
                results.append((jid,operation,result.ok))
                if not result.ok: break
            except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                notify('Stoppet / sperret',str(exc)); results.append((jid,operation,False)); break
    return tuple(results)


def run_requested(requests, *, mode, settings=None, cancelled=None, progress=None, on_status=None):
    """Freeze the selections and policy; never bypass exact preflight.

    AUTO checks all selected jobs before executing any. DIRECT checks each
    immediately before its execution. An unavailable job is independent of
    the others; duplicate Work destinations are rejected before any write.
    """
    from app.resource_survey_v027_a59 import START_AUTO,START_DIRECT
    from app.index_policy_v027_a54 import from_settings
    from app.index_execution_v027_a55 import A270,A280
    from app.index_status_v027_a55 import Observation,now
    if mode not in (START_AUTO,START_DIRECT): raise ValueError('Ugyldig startmodus')
    requests=tuple(requests); runtime=dict(settings or {}); limits=from_settings(runtime)
    if not requests:raise ValueError('Velg minst én indeksjobb')
    results=[]; roots={}; invalid={}
    def stopped(): return bool(cancelled and cancelled())
    def reject(r,reason):
        for op,selected in ((A270,r.metadata),(A280,r.documents)):
            if selected:
                if on_status: on_status(r.selection.job_id,op,Observation('Sperret – ikke kjørt',reason,now()))
                results.append((r.selection.job_id,op,False))
    for i,r in enumerate(requests):
        if stopped(): return tuple(results)
        if r.blocked_reason:
            invalid[i]=r.blocked_reason;continue
        try:
            root=access._root(r.selection.work)
            if root in roots:
                invalid[roots[root]]=invalid[i]='Samme Work valgt flere ganger'
            else: roots[root]=i
        except (OSError,ValueError,RuntimeError) as exc: invalid[i]=str(exc)
    def check(i,r):
        if stopped(): return None
        if i in invalid: reject(r,invalid[i]);return None
        try:
            approved=estimate_batch((r,),limits=limits,cancelled=cancelled,progress=progress)[0]
            if approved[1].blocked: raise ValueError('; '.join(approved[1].blocked))
            return approved
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            if not stopped():reject(r,str(exc))
            return None
    def execute_one(approved):
        r,p=approved
        values=run_logged_batch((approved,),settings=runtime,cancelled=cancelled,progress=progress,on_status=on_status)
        results.extend(values)
        if not stopped():
            done={op for _,op,_ in values}
            for op,selected in ((A270,r.metadata),(A280,r.documents)):
                if selected and op not in done:
                    if on_status: on_status(r.selection.job_id,op,Observation('Ikke kjørt','Tidligere valgt indeksoperasjon for denne jobben stoppet.',now()))
                    results.append((r.selection.job_id,op,False))
    if mode==START_AUTO:
        approved=[]
        for i,r in enumerate(requests):
            if stopped():break
            p=check(i,r)
            if p:approved.append(p)
        for p in approved:
            if stopped():break
            execute_one(p)
    else:
        for i,r in enumerate(requests):
            if stopped():break
            p=check(i,r)
            if p and not stopped():execute_one(p)
    return tuple(results)
