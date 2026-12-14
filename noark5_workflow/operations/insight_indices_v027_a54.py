"""Optional A270/A280 operations through the existing operation executor.

Only explicitly selected new workflows use these operations. Interactive
index preparation remains a separate afterwork action for historical jobs.
The exact A250 report is pinned by the A260 draft/export manifest, not by
an mtime or a coincidentally newest report in Work.
"""
from __future__ import annotations

from pathlib import Path
import sqlite3
from time import monotonic

from noark5_workflow.core.operation import BaseOperation, ExecutionTarget, OperationDefinition
from noark5_workflow.core.result import OperationResult

A270 = 'prepare_noark5_metadata_index'
A280 = 'prepare_noark5_document_index'
A250 = 'build_noark5_depot_report'


def _selection(ctx):
    from app import portable_insight_v027_a52 as access
    from app import insight_preparation_v027_a52 as prep
    root = access._root(ctx.work_operations)
    job, job_stamp = access._read_json(root,'job.json',2_000_000,ctx.cancelled)
    uid = str(ctx.metadata.get('job_uid') or ctx.settings.get('_current_job_uid') or '')
    jid = str(ctx.metadata.get('job_id') or '')
    info = job.get('job') or {}
    if (not uid or not jid or job.get('file_type')!='dwm-work-job' or job.get('job_uid')!=uid
            or info.get('job_id')!=jid):
        raise ValueError('Indeksoperasjonen krever entydig aktiv Work-jobbidentitet')
    draft, draft_stamp = access._read_json(root,'noark5_evidence/qa-basis-draft.json',32_000_000,ctx.cancelled)
    relative = draft.get('depot_report_source')
    if (draft.get('job_uid')!=uid or draft.get('status')!='UTKAST' or draft.get('automatic_approval') is not False
            or not isinstance(relative,str) or not access.REPORT_PATTERN.fullmatch(relative)):
        raise ValueError('Mangler kildebundet A260-utkast for valgt jobb')
    manifest_rel = draft.get('export_manifest')
    if not isinstance(manifest_rel,str) or not manifest_rel:
        raise ValueError('Mangler A260-eksportmanifest')
    export, export_stamp = access._read_json(root,manifest_rel,2_000_000,ctx.cancelled)
    digest = export.get('depot_report_sha256')
    if (export.get('job_uid')!=uid or export.get('depot_report')!=relative or not access._hash(digest)
            or export.get('automatic_approval') is not False):
        raise ValueError('A260-eksportmanifest samsvarer ikke med valgt rapport')
    # If A250 ran in this executor context, it must agree with A260. A resumed
    # run may have an empty ctx.results; the persisted A260 pin is then used.
    actual = (ctx.results.get(A250) or {}).get('report_model')
    if actual and access.relative_selection(root,Path(actual).absolute())!=relative:
        raise ValueError('A250 fra denne kjøringen og A260 refererer ulike rapporter')
    selected=prep.JobSelection(root,jid,uid,str(info.get('name') or ''),relative,digest)
    snap,_,report_stamp,_=prep.snapshot_for_job(selected,ctx.cancelled)
    xml, stamp=prep._source_stamp(snap,ctx.cancelled,None)
    if xml is None or stamp.digest != (snap.report.get('delivery_validation') or {}).get('source_sha256'):
        raise ValueError('Registrert Source er ikke verifisert mot valgt A250')
    # Do not assume a saved Source is the active input root. Alias-safe path
    # comparison is deliberately confined to the exact XML parent.
    active=Path(ctx.extraction_root).resolve(strict=True)
    if xml.parent.resolve(strict=True)!=active and not xml.parent.resolve(strict=True).is_relative_to(active):
        raise ValueError('Aktiv Source og Work-registrering er forskjellige')
    for ref in (job_stamp,draft_stamp,export_stamp,report_stamp): ref.checked(root)
    return selected


def _measure(ctx, p, data, started, *, documents, previous=None):
    """Compare preflight ranges to this run; cumulative index metrics stay separate."""
    e=p.documents if documents else p.metadata
    old=(previous or {}).get('index_bytes',0) if documents else (p.metadata.final_bytes[0] if p.metadata and p.metadata.extra_bytes==(0,0) else p.object_bytes)
    actual=(data.get('index_bytes') if documents else
            sum((data.get(name) or {}).get('bytes',0) for name in ('object_metrics','metadata_metrics')))
    mode='reused' if data.get('reused') else ('continued' if previous and previous.get('state') in ('paused','failed','recovery','running') else 'new')
    data.update(estimated_seconds=e.seconds if e else None,
                estimated_extra_bytes=e.extra_bytes if e else None,
                estimated_final_bytes=e.final_bytes if e else None,
                actual_elapsed_seconds=round(monotonic()-started,3),
                actual_index_bytes=actual, previous_index_bytes=old,
                build_mode=mode)
    ctx.log('Indeksmåling: '+mode+' · anslag tid '+str(data['estimated_seconds'])+
            ' s · faktisk tid denne kjøring '+str(data['actual_elapsed_seconds'])+
            ' s · anslått sluttindeks '+str(data['estimated_final_bytes'])+
            ' byte · faktisk indeks '+str(actual)+' byte')


class _IndexOperation(BaseOperation):
    raw_result_record = True
    premis_record = True
    premis_event_type = 'Creation'
    premis_event_label = 'Søkeindeks i Work'
    # Use normal workflow cursor, not an additional mandatory checkpoint.
    allow_checkpoint = False

    def __init__(self, approved=None, document_progress=None):
        # Only the explicitly confirmed interactive Work route supplies this.
        # Ordinary runner/registry instances always use the A260 pin.
        self.approved = approved
        self.document_progress = document_progress

    def raw_result_identity(self, result, ctx):
        return {'test_id': self.definition.operation_id, 'definition_version': '1'}

    def premis_should_record(self, result, ctx):
        # A reused index is a logged execution, not a new creation.
        return bool(result.ok and not result.data.get('reused'))

    def premis_detail(self, result, ctx):
        return self.definition.name + ': avledet søkeindeks i Work; Source uendret.'

    def can_run(self, ctx):
        if ctx.work_operations is None:
            return False,'Jobben mangler Work – operasjoner'
        if ctx.cancelled():
            return False,'Indeksklargjøring avbrutt før start'
        return True,''

    def premis_output_dir(self,result,ctx):
        return Path(ctx.work_operations) if ctx.work_operations is not None else None

    def run(self,ctx):
        from app import portable_insight_v027_a52 as access
        from app import insight_preparation_v027_a52 as prep
        from app import document_index_v027_a53 as docs
        from app import index_preflight_v027_a54 as preflight
        from app.index_policy_v027_a54 import from_settings
        from app import index_diagnostics_v030_a30 as diagnostics
        started=monotonic()
        selection = p = reporter = None
        phase = 'preflight'
        try:
            from app.index_execution_v027_a55 import approved_selection, check_preflight
            want_doc=self.definition.operation_id==A280
            from app.progress_v027_a64 import DocumentProgressReporter
            reporter = DocumentProgressReporter(ctx.progress, ctx.log,
                        structured=self.document_progress) if want_doc else None
            report_preparing = reporter.preparing if reporter is not None else lambda msg:ctx.progress(0,msg)
            if reporter is not None:
                reporter.preparing()
            selection=(_selection(ctx) if self.approved is None else approved_selection(ctx,self.approved))
            limits=from_settings(ctx.settings) if self.approved is None else self.approved.limits
            p=preflight.inspect(selection,metadata=not want_doc,documents=want_doc,limits=limits,
                                cancelled=ctx.cancelled,progress=report_preparing)
            if self.approved is not None:
                check_preflight(self.approved,p,documents=want_doc)
            # Log only inventory counts and estimates; no document text, titles
            # or per-file contents in executor/PREMIS result records.
            ctx.log(preflight.format_estimate(p))
            no_capacity = p.notes and any('overstiger ledig' in note for note in p.notes)
            if p.blocked or no_capacity:
                message = ('Indeksoperasjon sperret: '+'; '.join(p.blocked) if p.blocked else
                           'Indeksoperasjon sperret av kapasitet; se ressursanslag og Work-plass')
                result = OperationResult(False,message)
                if not want_doc:
                    result.data.update(state='failed', automatic_approval=False,
                        technical_diagnostics=diagnostics.for_run(A270,'failed',started,p,
                            error={'phase':'preflight','code':'failed'}))
                    try:
                        return self._result(ctx,selection,result)
                    except (OSError,ValueError,RuntimeError,MemoryError):
                        ctx.log('Teknisk indekskvittering kunne ikke lagres.')
                return result
            phase = 'objects'
            prepared=prep.prepare_job(selection,build=True,metadata=not want_doc,cancelled=ctx.cancelled,
                                      progress=report_preparing)
            if prepared.context is None:
                raise ValueError(prepared.message)
            if not want_doc:
                data={'state':'finished','object_metrics':prepared.object_metrics,'metadata_metrics':prepared.metadata_metrics,
                      'report_sha256':prepared.context.report.digest,'index_scope':'metadata','automatic_approval':False,
                      'seconds':monotonic()-started,
                      'reused':bool((prepared.object_metrics or {}).get('reused') and (prepared.metadata_metrics or {}).get('reused'))}
                _measure(ctx,p,data,started,documents=False)
                data['technical_diagnostics'] = diagnostics.for_run(A270, 'finished', started, p, data)
                ctx.progress(1,'Metadataindekser klargjort')
                return self._result(ctx,selection,OperationResult(True,'Metadataindekser klargjort; ingen ny kontroll',data=data))
            plan=docs.make_plan(prepared.context,limits=limits,cancelled=ctx.cancelled,
                                progress=report_preparing)
            if plan.entries!=p.entries or (p.document_status is not None and p.document_status.get('relative')!=plan.relative):
                raise ValueError('Dokumentinventar endret etter ressurskontroll')
            previous=docs.status(plan,cancelled=ctx.cancelled)
            s=docs.run(plan,cancelled=ctx.cancelled,progress=reporter.report,protect_checkpoint=True)
            reporter.finish(s)
            clean={k:v for k,v in s.items() if k not in ('current','message')}
            clean.update(report_sha256=prepared.context.report.digest,index_scope='documents',automatic_approval=False,
                         reused=previous.get('state')=='finished')
            _measure(ctx,p,clean,started,documents=True,previous=previous)
            ok=s['state']=='finished'
            warnings=[]
            if ok and s.get('indexed',0)<s['total']:
                warnings.append('Ikke alle oppføringer har søkbar tekst; se indeksdekning og utelatelser')
            message = ('Dokumentinventar gjennomgått med fil-/ekstraksjonsfeil; se Dokumentdekning og nytt forsøk'
                       if ok and s.get('counts',{}).get('error',0) else 'Dokumentindeks behandlet' if ok
                       else 'Dokumentindeks stoppet; kontrollpunkt beholdt')
            return self._result(ctx,selection,OperationResult(ok,message,data=clean,warnings=warnings))
        except (OSError,ValueError,RuntimeError,sqlite3.Error,MemoryError) as exc:
            state = 'paused' if ctx.cancelled() else 'failed'
            message = 'Indeksoperasjon avbrutt' if state == 'paused' else 'Indeksoperasjon ikke fullført: '+str(exc)
            data = {'state':state, 'automatic_approval':False}
            if self.definition.operation_id == A270:
                error = {'phase':phase,'code':'paused'} if state == 'paused' else diagnostics.failure(exc,phase)
                if state != 'paused' and isinstance(exc, MemoryError):
                    message = 'Indeksoperasjon ikke fullført: minnegrense; fase '+phase
                data['technical_diagnostics'] = diagnostics.for_run(A270,state,started,p,error=error)
            if self.definition.operation_id == A280:
                if reporter is not None and reporter.last_status is not None:
                    data['last_committed'] = reporter.last_status
                message += '. Fullførte transaksjoner beholdes; oppdater status for verifisert kontrollpunkt.'
            result = OperationResult(False,message,data=data)
            if selection is not None and self.definition.operation_id == A270:
                try:
                    return self._result(ctx,selection,result)
                except (OSError,ValueError,RuntimeError,MemoryError):
                    # Diagnostic receipt must not hide the original failure.
                    ctx.log('Teknisk indekskvittering kunne ikke lagres.')
            return result

    def _result(self,ctx,selection,result):
        from app.index_execution_v027_a55 import attach_receipt
        attach_receipt(ctx,selection,self.definition.operation_id,result)
        return result


class PrepareMetadataIndexOperation(_IndexOperation):
    definition = OperationDefinition(A270,'Metadataindeksering til innsyn',
        'Valgfri avledet arkivstruktur- og rot-XML-indeks etter A250/A260; ingen dokumenttekst eller ny kontroll.',
        ExecutionTarget.LOCAL,'Metadata',0)


class PrepareDocumentIndexOperation(_IndexOperation):
    definition = OperationDefinition(A280,'Dokumentfulltekstindeksering',
        'Valgfri avbrytbar dokumentindeks med varig kontrollpunkt og separat dekning.',
        ExecutionTarget.LOCAL,'Metadata',0)
