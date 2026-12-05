"""Sequential opt-in index afterwork. No job plan, controls or status mutation."""
from dataclasses import dataclass
from app import index_preflight_v027_a54 as resources
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app import portable_insight_v027_a52 as access


@dataclass(frozen=True)
class Request:
    selection: prep.JobSelection
    metadata: bool
    documents: bool


def estimate_batch(requests, *, limits=None, cancelled=None, progress=None):
    seen=set(); results=[]
    for request in requests:
        access._check(cancelled)
        key=access._root(request.selection.work)
        if key in seen: raise ValueError('Samme Work er valgt flere ganger')
        seen.add(key)
        if progress: progress('Forhåndskontroll: '+request.selection.job_id)
        results.append((request,resources.inspect(request.selection,metadata=request.metadata,documents=request.documents,
                                                   limits=limits,cancelled=cancelled,progress=progress)))
    return tuple(results)


def eta(status):
    if status.get('state')=='finished': return '0 s'
    done=status.get('done'); seconds=status.get('seconds'); pending=status.get('pending')
    if done is None or seconds is None or pending is None or done<5 or seconds<=0: return 'ukjent (for lite målegrunnlag)'
    # Includes skipped/unsupported files; broad interval, not a promise.
    value=seconds/done*pending
    return f'{value*.5/60:.1f}–{value*3/60:.1f} min (grovt anslag)'


def status_label(s):
    if not s: return 'Ikke undersøkt'
    if s.get('done') is None: return s.get('message') or 'Kontrollpunkt utilgjengelig'
    return f"{s['state']} · {s['done']}/{s['total']} behandlet · {s['indexed']} med tekst · rest {eta(s)}"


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
        s=docs.run(plan,cancelled=cancelled,progress=(lambda s:on_status(status_label(s))) if on_status else None)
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
        except (OSError,ValueError,RuntimeError) as exc:
            message='Stoppet / sperret: '+str(exc)
        result.append((jid,message))
        if on_status: on_status(jid,message)
        if cancelled and cancelled(): break
    return tuple(result)
