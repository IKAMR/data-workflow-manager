"""A265: explicitly planned preparation of existing A29, not a test engine."""
from pathlib import Path
from noark5_workflow.core.operation import BaseOperation, ExecutionTarget, OperationDefinition
from noark5_workflow.core.result import OperationResult
from app.workflow_dependencies_v022_a7 import DOCUMENT_REGISTER_ID


class PrepareDocumentRegisterOperation(BaseOperation):
    definition = OperationDefinition(DOCUMENT_REGISTER_ID, 'Dokumentregister og referanseavstemming [A265]',
        'Klargjør eksisterende A29 fra valgt A210/Siegfried og kildeverifisert XML. Ingen ny test eller fulltekst.',
        ExecutionTarget.LOCAL, 'Rapport', 0)
    raw_result_record = True
    premis_record = True
    premis_event_type = 'Creation'
    premis_event_label = 'Dokumentregister i Work'
    allow_checkpoint = False

    def can_run(self,ctx):
        return (True,'') if ctx.work_operations is not None else (False,'Work mangler')

    def raw_result_identity(self,result,ctx):
        return {'test_id':self.definition.operation_id,'definition_version':'1'}

    def premis_should_record(self,result,ctx):
        return bool(result.ok and not result.data.get('reused'))

    def premis_detail(self,result,ctx):
        return 'Avledet A29-dokumentregister i Work. Source uendret; ingen ny filkontroll.'

    def premis_output_dir(self,result,ctx):
        return Path(ctx.work_operations) if ctx.work_operations else None

    def run(self,ctx):
        from app import document_index_v027_a29 as a29
        from app.insight_preparation_v027_a52 import snapshot_for_job
        from noark5_workflow.operations.insight_indices_v027_a54 import _selection
        import sqlite3
        from time import monotonic
        started=monotonic()
        def phase(message):
            ctx.progress(0,message)
            ctx.log(message)
        try:
            if ctx.cancelled():raise InterruptedError('Avbrutt')
            phase('A265: verifiserer A260-rapport, Source og valgt A210')
            selection=_selection(ctx)
            snap,_,_,_=snapshot_for_job(selection,ctx.cancelled)
            inventory=a29.selected_inventory(snap,cancelled=ctx.cancelled)
            state,existing,reason=a29.register_status(snap,inventory,cancelled=ctx.cancelled)
            if state in ('missing_input','blocked'):
                raise ValueError(reason)
            meta=existing
            if meta is None:
                meta=a29.build_document_index(snap,inventory=inventory,cancelled=ctx.cancelled,
                    phase=phase,progress=lambda n:ctx.progress(0,f'A29: {n:,} filer behandlet'))
                state,meta,reason=a29.register_status(snap,inventory,cancelled=ctx.cancelled)
                if state != 'ready':
                    raise ValueError(reason)
            if ctx.cancelled():raise InterruptedError('Avbrutt')
            if (meta.get('reconciliation') or {}).get('state')!='work_sha256_verified':
                raise ValueError('A29-avstemming er ikke verifisert')
            reused=bool(existing and meta['index_relative_path']==existing['index_relative_path'])
            result=dict(state='ready',reused=reused,run_id=meta['run_id'],
                        report_sha256=meta['report_sha256'],index_sha256=meta['index_sha256'],
                        canonical_sha256=inventory.get('canonical_sha'),
                        siegfried_manifest_sha256=inventory.get('manifest_sha'),
                        xml_sha256=meta['reconciliation'].get('xml_sha256'),
                        files_total=meta['files_total'],elapsed_seconds=round(monotonic()-started,3),
                        automatic_approval=False)
            msg='A29-register gjenbrukt og verifisert' if reused else 'A29-register klargjort og verifisert'
            ctx.progress(1,msg)
            return OperationResult(True,msg+' – ingen ny kontroll',data=result,
                outputs=[str(snap.work/meta['index_relative_path'])])
        except (ValueError,OSError,RuntimeError,TypeError,KeyError,sqlite3.Error,MemoryError) as exc:
            cancelled=ctx.cancelled() or isinstance(exc,InterruptedError)
            msg='A265 avbrutt' if cancelled else 'A265 ikke klargjort: '+str(exc)
            return OperationResult(False,msg,data={'state':'cancelled' if cancelled else 'blocked',
                         'automatic_approval':False,'elapsed_seconds':round(monotonic()-started,3)})
