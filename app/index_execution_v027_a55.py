"""A55: explicit index afterwork using the ordinary executor and Work history.

A historical job is not rewritten, advanced, or implicitly given a new
workflow. The approved exact report is the input for afterwork; the ordinary
runner still requires the A260 pin. Receipts contain counts and identities,
never extracted text or a general-purpose SQLite link.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import os
import re
from uuid import UUID, uuid4

from app import insight_preparation_v027_a52 as prep
from app import portable_insight_v027_a52 as access
from app.index_policy_v027_a54 import DEFAULT
from app.detail_viewer_v027_a48 import linked

A270 = 'prepare_noark5_metadata_index'
A280 = 'prepare_noark5_document_index'


def _identity(selection, cancelled=None, *, progress=None):
    root=prep.registered_work(selection,cancelled)
    if progress is not None:
        from app.index_activity_v030_a32 import emit
        emit(progress,'receipt_job')
    doc,stamp=access._read_json(root,'job.json',2_000_000,cancelled)
    uid=doc.get('job_uid'); info=doc.get('job')
    aliases=doc.get('job_list_aliases') or []
    if (doc.get('file_type')!='dwm-work-job' or not isinstance(info,dict)
            or not uid or selection.job_uid!=uid
            or not selection.job_id or (selection.job_id!=info.get('job_id')
                and (not isinstance(aliases,list) or selection.job_id not in aliases))):
        raise ValueError('Valgt indeksjobb og autoritativ Work-identitet er forskjellige')
    return root,stamp


def approved_selection(ctx,approved):
    """Require the exact approved Work, Source, report and policy, not a guess."""
    selection=approved.selection
    root,stamp=_identity(selection,ctx.cancelled)
    if (access._root(ctx.work_operations)!=root
            or str(ctx.metadata.get('job_uid') or '')!=selection.job_uid
            or str(ctx.metadata.get('job_id') or '')!=selection.job_id
            or not selection.report_relative or not access._hash(selection.report_sha256)):
        raise ValueError('Forhåndskontroll gjelder en annen jobb eller rapport')
    snap,_,report_stamp,_=prep.snapshot_for_job(selection,ctx.cancelled)
    xml,source_stamp=prep._source_stamp(snap,ctx.cancelled,None)
    if (xml is None or source_stamp.digest!=(snap.report.get('delivery_validation') or {}).get('source_sha256')
            or access._root(xml.parent)!=access._root(ctx.extraction_root)
            or report_stamp.digest!=selection.report_sha256):
        raise ValueError('Forhåndskontrollens Source eller rapport er ikke lenger verifisert')
    stamp.checked(root); report_stamp.checked(root); source_stamp.checked(xml.parent)
    return selection


def check_preflight(approved, fresh, *, documents):
    """No write on stale approval. Metadata and documents may be selected separately."""
    if approved.blocked:
        raise ValueError(' / '.join(approved.blocked))
    if (fresh.selection!=approved.selection or fresh.xml!=approved.xml
            or fresh.limits!=approved.limits
            or (documents and (approved.documents is None or fresh.entries!=approved.entries
                               or fresh.inventory_hash!=approved.inventory_hash))
            or (documents and approved.document_status is not None
                and (fresh.document_status or {}).get('relative') != approved.document_status.get('relative'))
            or (not documents and approved.metadata is None)):
        raise ValueError('Inventar, rapport eller policy endret etter forhåndskontroll; velg ny forhåndskontroll')
    if fresh.blocked:
        raise ValueError(' / '.join(fresh.blocked))


def _safe_history(root,jid):
    # Existing central stores are local Work writers. Refuse link/reparse
    # points on every parent and known append target before entering them.
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',jid):
        raise ValueError('Ugyldig jobb-ID for kjørelogg')
    for relative in ('run_logs/'+jid,'run_history','wf/results'):
        prep._folder(root,relative,create=False)
    for relative in ('run_history/operations.jsonl','wf/results/raw-results.jsonl'):
        p=root/relative
        if linked(p) or (p.exists() and not p.is_file()):
            raise ValueError('Utrygg kjøre-/resultathistorikk i Work')


def attach_receipt(ctx,selection,operation_id,result):
    """Small immutable result link for the actual executor run, not raw text."""
    settings=ctx.settings or {}; metadata=ctx.metadata or {}
    run_id=str(metadata.get('run_id') or settings.get('_current_run_id') or '')
    if not run_id: return  # operation-contract tests and legacy standalone caller
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,180}',run_id):
        raise ValueError('Ugyldig kjørings-ID for indekskvittering')
    root,_=_identity(selection)
    folder=prep._folder(root,'noark5_evidence/insight_index_runs',create=True)
    data=result.data or {}
    # Whitelist result fields; never serialize extracted text, filenames,
    # errors with paths, or arbitrary result dictionaries into the receipt.
    counts={k:data[k] for k in ('state','total','done','pending','indexed','counts','percent','index_bytes','seconds','reused','estimated_seconds','estimated_extra_bytes',
        'estimated_final_bytes','actual_elapsed_seconds','actual_index_bytes','previous_index_bytes','build_mode') if k in data}
    for key in ('object_metrics','metadata_metrics'):
        metrics=data.get(key) or {}
        if isinstance(metrics,dict):
            counts[key]={k:metrics[k] for k in ('rows','bytes','source_bytes','seconds','reused') if k in metrics}
    policy=(getattr(ctx,'settings',{}) or {}).get('noark5_document_index_limits')
    from app.index_policy_v027_a54 import from_settings
    effective=from_settings({'noark5_document_index_limits':policy or {}}) or DEFAULT
    doc={'format':'dwm.insight-index-run.v1','job_uid':selection.job_uid,'job_id':selection.job_id,
         'run_id':run_id,'operation_id':operation_id,'recorded_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
         'report_sha256':selection.report_sha256,'report_relative':selection.report_relative,
         'index_revision':data.get('relative') if operation_id==A280 else (data.get('metadata_metrics') or {}).get('relative'),
         'execution_ok':bool(result.ok),'automatic_approval':False,'policy':effective.as_dict(),'result':counts}
    if operation_id == A270 and isinstance(data.get('technical_diagnostics'),dict) and data['technical_diagnostics']:
        from app.index_diagnostics_v030_a30 import export_payload
        doc['technical_diagnostics'] = export_payload(data['technical_diagnostics'])
    path=folder/(run_id+'-'+operation_id+'-'+uuid4().hex+'.json')
    with path.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(doc,fp,ensure_ascii=False,indent=2,allow_nan=False); fp.write('\n'); fp.flush(); os.fsync(fp.fileno())
    result.outputs.append(str(path))


def run_afterwork(approved,operation_id,*,settings=None,cancelled=None,progress=None,document_progress=None):
    """One explicitly approved operation, logged through LocalExecutor.

    The caller owns modal exclusivity. No mutation of a Job or .n5jobs, and
    no use of a historical main-job cursor as proof of successful indexing.
    """
    from app.run_log_history_v018_a8 import RunLogStore
    from noark5_workflow.core.context import OperationContext
    from noark5_workflow.executors.local import LocalExecutor
    from noark5_workflow.operations.insight_indices_v027_a54 import (
        PrepareMetadataIndexOperation,PrepareDocumentIndexOperation)
    if operation_id not in (A270,A280): raise ValueError('Ukjent indeksoperasjon')
    access._check(cancelled)
    selection=approved.selection
    root,job_stamp=_identity(selection,cancelled)
    if str(UUID(selection.job_uid))!=selection.job_uid:
        raise ValueError('Kjørelogg krever varig UUID for Work-jobben')
    snap,_,report_stamp,_=prep.snapshot_for_job(selection,cancelled)
    xml,source_stamp=prep._source_stamp(snap,cancelled,progress)
    if xml is None or not selection.report_sha256 or report_stamp.digest!=selection.report_sha256:
        raise ValueError('Valgt rapport eller Source er ikke tilgjengelig')
    source=access._root(xml.parent)
    if source.is_relative_to(root) or root.is_relative_to(source):
        raise ValueError('Source og Work må være separate områder')
    if source_stamp.digest!=(snap.report.get('delivery_validation') or {}).get('source_sha256'):
        raise ValueError('Source stemmer ikke med forhåndskontrollens rapport')
    _safe_history(root,selection.job_id)
    premis_path=root/(source.name+'_premis.xml')
    if linked(premis_path) or (premis_path.exists() and not premis_path.is_file()):
        raise ValueError('Utrygg PREMIS-fil i Work')
    job_stamp.checked(root); report_stamp.checked(root); source_stamp.checked(source)
    operation=(PrepareMetadataIndexOperation if operation_id==A270 else PrepareDocumentIndexOperation)(approved=approved,document_progress=document_progress)
    # Exact approved policy, even if Setup was changed since the check.
    runtime=dict(settings or {})
    runtime['noark5_document_index_limits']=(approved.limits or DEFAULT).as_dict()
    writer=RunLogStore(root,selection.job_id).begin(job_name=selection.name,run_kind='subjob',
        operation_id=operation_id,operation_name=operation.definition.name,job_uid=selection.job_uid)
    runtime.update(_current_run_id=writer.run_id,_current_job_uid=selection.job_uid,_current_run_kind='subjob',
        _current_event_store_path=str(root/'run_logs'/selection.job_id/(writer.run_id+'.events.jsonl')))
    ctx=OperationContext(source,work_operations=root,settings=runtime,
        metadata={'job_id':selection.job_id,'job_uid':selection.job_uid,'run_id':writer.run_id,'run_kind':'subjob'},
        cancelled_cb=cancelled,log_cb=writer.append,
        progress_cb=(lambda fraction,message:progress(message)) if progress else None)
    status='failed'
    try:
        writer.append('START: '+operation.definition.name+' (valgfritt indeks-etterarbeid)')
        result=LocalExecutor().execute(operation,ctx)
        writer.append(result.message)
        for warning in result.warnings: writer.append('MERK: '+str(warning))
        status='finished' if result.ok else 'interrupted' if ctx.cancelled() or result.data.get('state')=='paused' else 'failed'
        return result
    except Exception as exc:
        writer.append('FEIL: '+str(exc)); raise
    finally:
        writer.finish(status)
