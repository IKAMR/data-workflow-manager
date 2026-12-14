"""A19 planning estimates, independently revalidated per job/phase.

Planning is not write approval. All actual index operations still perform
report-bound, policy-bound preflight and checkpoint validation.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
import sqlite3

from app import resource_survey_v027_a59 as survey
from app import run_planning_v027_a58 as plan

QUICK, FULL = 'quick', 'full'
QUICK_SIGNATURE_LIMIT = 10_000
A260 = 'build_noark5_qa_draft'


def remaining_plan(target, proposed, continuing=False):
    """Cursor is the next operation; never drop pending work or change plan."""
    if continuing:
        if tuple(proposed) != target.operations or not 0 <= target.cursor <= len(target.operations):
            raise ValueError('Fortsettelse krever uendret plan og gyldig kontrollpunkt')
        return target.operations[target.cursor:]
    return tuple(proposed)


def selected_plans(targets, proposals, continuing=()):
    continuing = set(continuing)
    return {t.job_id: remaining_plan(t,proposals[t.job_id],t.job_id in continuing) for t in targets}


def missing_phases(targets, plans, inventories):
    missing=list(survey.missing_phases(targets,plans,inventories))
    for t in targets:
        inv=inventories.get(t.job_id)
        if inv and plan.A280 in plans[t.job_id] and inv.documents and inv.documents.seconds is None:
            missing.append(t.job_id+' A280 resttid')
    return tuple(missing)


def capacity(targets, plans, inventories, *, limits=None):
    """Sum known phases only; unknown is NOT zero or an approval.

    Return missing phases separately from measurable capacity blockers.
    A280 always accounts for the prerequisite object/metadata projection.
    """
    known = {}; rows = []
    for t in targets:
        ids = plans[t.job_id]
        if not set(ids).intersection((plan.A270,plan.A280)):
            continue
        inv = inventories.get(t.job_id)
        if inv is None:
            continue
        if inv.metadata is None or inv.metadata_error:
            if inv.volume_error or inv.metadata_error.startswith("Rapportbundet grunnlag:"):
                # Preserve concrete storage failures even if estimate is unknown.
                rows.append(inv); known[t.job_id]=(plan.A270,)
            continue
        rows.append(inv)
        known[t.job_id] = ((plan.A280,) if plan.A280 in ids and
                            inv.documents is not None and not inv.document_error
                            else (plan.A270,))
    result = plan.capacity(rows,known,limits=limits)
    return result, missing_phases(targets,plans,inventories)


def key(target):
    return (target.uid,target.source,target.work,target.profile)


@dataclass(frozen=True)
class Cached:
    record: survey.Record
    work: tuple
    limits: object
    status: str
    cursor: int


@dataclass(frozen=True)
class Result:
    records: tuple
    cache: dict
    cancelled: bool = False
    reused: bool = False
    manual: object = None
    quick: bool = False


def _work(snapshot,t,cancelled):
    return survey.work_proof(replace(snapshot,targets=(t,)),cancelled)


def _compatible(old,t,work):
    return bool(old is not None and work is not None and old.work==work
                and old.status==t.status and old.cursor==t.cursor
                and key(old.record.inventory.target)==key(t))


def _with_documents(metadata, old):
    return replace(metadata, **{name:getattr(old,name) for name in
        ('files','file_bytes','candidates','candidate_bytes','excluded','formats',
         'documents','document_error','document_checked','document_notice')})


def _bound_selection(target,cancelled):
    # Reuse the exact A260 pin used by the ordinary index operation. No
    # fallback to a different report if the pin is stale or unavailable.
    from noark5_workflow.operations.insight_indices_v027_a54 import _selection
    ctx=SimpleNamespace(work_operations=Path(target.work),extraction_root=Path(target.source),
        metadata={'job_uid':target.uid,'job_id':target.job_id},settings={},results={},
        cancelled=lambda:bool(cancelled and cancelled()))
    return _selection(ctx)


def _has_report(target):
    return A260 in target.operations[:target.cursor]


def _bound_inventory(target, ids, limits, cancelled, progress):
    """Verified remaining estimate for completed A260; read-only."""
    from app import index_preflight_v027_a54 as preflight
    from app import document_index_v027_a53 as docs
    p=preflight.inspect(_bound_selection(target,cancelled),metadata=plan.A270 in ids,
        documents=plan.A280 in ids,limits=limits,cancelled=cancelled,progress=progress)
    me=p.metadata
    if me is None:
        # A280-only: preflight verified that the A37 object projection exists.
        me=preflight.Estimate((0,0),(p.object_bytes,p.object_bytes),(0,0),0,
                              'Verifisert eksisterende A37-grunnlag; A270 ikke valgt')
    counts=Counter(); candidates=0; candidate_bytes=0
    for entry in p.entries:
        survey.check_cancel(cancelled)
        counts['Sperret' if entry.blocked else (Path(entry.relative).suffix.casefold() or '(uten endelse)')]+=1
        if docs._initial(entry,limits)[0]=='pending':
            candidates+=1;candidate_bytes+=entry.size
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    notice='Rapportbundet forhåndskontroll. ' + (' · '.join(p.notes) or 'Restanslag fra denne indeksrevisjonen.')
    if p.document_status:
        state=p.document_status
        notice+=f" Behandlet {state.get('done') if state.get('done') is not None else 'ukjent'} av {state['total']}. Gjenstår {state.get('pending') if state.get('pending') is not None else 'ukjent'}."
    if not p.documents:notice='A280 er ikke valgt eller allerede passert.'
    inv=plan.Inventory(target,xml_count=sum(bool(sig) for _,_,sig in p.xml),
        xml_bytes=sum(sig[0] for _,_,sig in p.xml if sig),files=sum(not e.blocked for e in p.entries),
        file_bytes=sum(e.size for e in p.entries),candidates=candidates,candidate_bytes=candidate_bytes,
        excluded=len(p.entries)-candidates,formats=tuple(sorted(counts.items())),metadata=me,
        documents=p.documents,metadata_checked=stamp,
        document_checked=stamp if p.documents is not None else '',
        document_error='' if p.documents is not None else 'Ikke valgt',document_notice=notice)
    inv=plan.refresh_volumes(inv)
    if p.blocked:
        inv=replace(inv,volume_error='; '.join(p.blocked),metadata_error='Rapportbundet grunnlag: '+'; '.join(p.blocked))
    return survey.Record(inv)


def investigate(snapshot, targets, plans, *, cache=None, mode=FULL, reuse=True,
                cancelled=None, progress=None, phase_changed=None, row_ready=None):
    """Complete metadata phase across the chosen jobs before document scans.

    Reuse only stat-verified complete phases with matching Work proof. A
    changed A280 policy doesn't erase unchanged XML estimates. A quick
    estimate never enumerates document folders or hashes report XML.
    """
    if mode not in (QUICK,FULL):
        raise ValueError('Ukjent undersøkelsesmodus')
    targets=tuple(targets); previous=dict(cache or {}); kept=dict(previous); rows={}
    # Discard removed/replaced job identities, but not unrelated jobs' data.
    allowed={key(t) for t in snapshot.targets}
    # A draft identity is session-scoped; never persist this cache to disk.
    kept={k:v for k,v in kept.items() if k in allowed}
    works={}; reused=False; stopped=False; started=monotonic(); bound={}
    def emit(rec):
        rows[rec.inventory.target.job_id]=rec
        if row_ready:row_ready(rec.inventory)
    def announce(phase):
        if phase_changed:phase_changed(phase)
    def report(t,i,kind,f=0,b=0,n=0):
        if progress:progress(f'{kind} · jobb {i}/{len(targets)} · {t.job_id} · {f:,} filer · {plan.size_text(b)} · {n:,} oppføringer · {plan.time_text(monotonic()-started)}')
    try:
        announce(survey.METADATA)
        for i,t in enumerate(targets,1):
            survey.check_cancel(cancelled)
            k=key(t);work=_work(snapshot,t,cancelled);works[k]=work
            old=previous.get(k) if reuse else None
            compatible=_compatible(old,t,work)
            if not compatible:kept.pop(k,None)
            ids=plans[t.job_id]
            if mode==FULL and _has_report(t) and (ids==t.operations[t.cursor:] or ids==t.operations) and set(ids).intersection((plan.A270,plan.A280)):
                # Report-bound assessment (including document scan) is
                # deferred to phase two, after all cheap XML observations.
                bound[t.job_id]=ids
            if compatible and old.record.metadata_complete and survey.verify_proof(t,old.record.metadata_proof,cancelled=cancelled,progress=progress):
                rec=replace(survey._metadata_only(old.record),inventory=replace(survey._metadata_only(old.record).inventory,target=t))
                rec=replace(rec,inventory=plan.refresh_volumes(rec.inventory));reused=True
            else:
                proof=[];report(t,i,'Metadata')
                inv=plan.inspect_metadata(t,limits=snapshot.limits,cancelled=cancelled,
                    observe=lambda rel,sig:proof.append((rel,sig)),measure=lambda f,b,n:report(t,i,'Metadata',f,b,n))
                rec=survey.Record(inv,tuple(proof))
            emit(rec)
            if rec.metadata_complete and work is not None:
                # Preserve a still-unverified document proof separately;
                # do not display it until the document phase revalidates it.
                if compatible and old.limits==snapshot.limits and old.record.documents_complete:
                    candidate=replace(rec,inventory=_with_documents(rec.inventory,old.record.inventory),
                                      document_proof=old.record.document_proof)
                else:candidate=rec
                kept[k]=Cached(candidate,work,snapshot.limits,t.status,t.cursor)
            else:kept.pop(k,None)
        announce(survey.DOCUMENTS)
        for i,t in enumerate(targets,1):
            survey.check_cancel(cancelled)
            k=key(t);rec=rows[t.job_id];ids=plans[t.job_id]
            if t.job_id in bound:
                report(t,i,'Rapportbundet restanslag')
                try:
                    rec=_bound_inventory(t,ids,snapshot.limits,cancelled,
                        (lambda m:progress(f'Jobb {i}/{len(targets)} · {t.job_id} · {m}')) if progress else None)
                except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                    survey.check_cancel(cancelled)
                    rec=replace(rec,inventory=replace(rec.inventory,metadata=None,metadata_error='Rapportbundet grunnlag: '+str(exc),
                        document_error='Ikke verifisert',documents=None))
                # Result is exact for this observation, but not stat-cached:
                # next full survey must verify report/checkpoint anew.
                kept.pop(k,None);emit(rec);continue
            if plan.A280 not in ids:
                continue
            old=kept.get(k);proof=old.record.document_proof if old else ()
            if (reuse and old and old.limits==snapshot.limits and old.record.documents_complete
                    and (mode==FULL or len(proof)<=QUICK_SIGNATURE_LIMIT)
                    and survey.verify_proof(t,proof,cancelled=cancelled,progress=progress)):
                rec=replace(rec,inventory=_with_documents(rec.inventory,old.record.inventory),document_proof=proof)
                reused=True
            elif mode==QUICK:
                rec=replace(rec,inventory=replace(rec.inventory,document_error='Ukjent – rask vurdering, full undersøkelse kreves'))
                # A large proof can be revalidated by a later full survey.
                if old and len(proof)<=QUICK_SIGNATURE_LIMIT:kept[k]=replace(old,record=survey._metadata_only(rec))
                emit(rec);continue
            else:
                report(t,i,'Dokumenter');proof=[]
                inv=plan.inspect_documents(rec.inventory,limits=snapshot.limits,cancelled=cancelled,
                    progress=(lambda m:progress(f'Dokumenter · jobb {i}/{len(targets)} · {t.job_id} · {m}')) if progress else None,
                    observe=lambda rel,sig:proof.append((rel,sig)),
                    measure=lambda f,b,n:report(t,i,'Dokumenter',f,b,n))
                rec=replace(rec,inventory=inv,document_proof=tuple(proof))
            emit(rec)
            if rec.metadata_complete and works[k] is not None:
                kept[k]=Cached(rec,works[k],snapshot.limits,t.status,t.cursor)
        survey.check_cancel(cancelled)
    except (OSError,ValueError,RuntimeError,sqlite3.Error):
        if not (cancelled and cancelled()):raise
        stopped=True
    if stopped:
        for t in targets:
            rec=rows.get(t.job_id,survey.Record(plan.Inventory(t,metadata_error='Avbrutt / ikke undersøkt')))
            if not rec.documents_complete:
                rec=replace(rec,inventory=replace(rec.inventory,document_error='Avbrutt / ikke undersøkt'))
            emit(rec)
    # A concurrent Work change is never reused on the next request. Check
    # again now when possible, without delaying cooperative cancellation.
    if not stopped:
        for t in targets:
            k=key(t)
            try:
                if k in kept and works.get(k)!=_work(snapshot,t,cancelled):
                    kept.pop(k,None)
            except (OSError,ValueError,RuntimeError,sqlite3.Error):
                if not (cancelled and cancelled()):raise
                stopped=True
                break
    return Result(tuple(rows.values()),kept,stopped,reused,quick=mode==QUICK)
