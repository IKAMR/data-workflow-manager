"""A55 regression: explicit approval, independent index state and central history."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import index_execution_v027_a55 as execution
from app import index_status_v027_a55 as status
from app import index_batch_v027_a54 as batch
from app import index_preflight_v027_a54 as preflight
from app import insight_preparation_v027_a52 as prep
from app.index_policy_v027_a54 import Limits

A270, A280 = execution.A270, execution.A280


def approval(job_id='JOB-001'):
    selection=prep.JobSelection(Path('/synthetic/Work')/job_id,job_id,str(uuid4()),'Test','report.json','a'*64)
    estimate=preflight.Estimate((1,2),(1,2),(1,2),0,'Syntetisk')
    return preflight.Preflight(selection,('xml',),('entry',),'inventory',0,estimate,estimate,
        {'state':'not_started','relative':'index.sqlite'},100,100,0,(),())


class IndexContracts(unittest.TestCase):
    def test_exact_approval_and_scopes(self):
        p=approval(); execution.check_preflight(p,p,documents=True)
        execution.check_preflight(p,p,documents=False)
        with self.assertRaises(ValueError): execution.check_preflight(replace(p,metadata=None),p,documents=False)
        with self.assertRaises(ValueError): execution.check_preflight(replace(p,documents=None),p,documents=True)

    def test_reject_changed_policy_inventory_report_or_projection(self):
        p=approval()
        for changed in (replace(p,inventory_hash='other'),replace(p,entries=()),
                        replace(p,xml=()),replace(p,limits=Limits(timeout=5)),
                        replace(p,selection=replace(p.selection,report_sha256='b'*64)),
                        replace(p,document_status={'relative':'different.sqlite'}),
                        replace(p,blocked=('reserve',))):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                execution.check_preflight(p,changed,documents=True)

    def test_metadata_and_document_status_distinct(self):
        p=approval()
        self.assertIn('Mangler',status.describe(p,A270))
        self.assertIn('Klargjort',status.describe(replace(p,metadata=replace(p.metadata,extra_bytes=(0,0))),A270))
        self.assertIn('Ikke startet',status.describe(p,A280))
        state={'state':'finished','done':5,'total':5,'indexed':3}
        self.assertIn('utelatelser',status.describe(replace(p,document_status=state),A280))
        self.assertIn('Stoppet',status.describe(replace(p,document_status=dict(state,state='paused')),A280))
        self.assertIn('Mangler',status.describe(replace(p,document_status=None),A280))

    def test_identity_is_job_and_work_not_display_id(self):
        view=NS(job_id='JOB-001',job_uid='uid',effective_work_operations='Work')
        self.assertEqual(status.identity(view),('uid','Work'))
        self.assertNotEqual(status.identity(view),status.identity(NS(job_id='JOB-001',job_uid='other',effective_work_operations='Work')))

    def test_independent_status_checks_and_history(self):
        p=approval(); q=approval('JOB-002')
        # Since a31, status reads the bound artifacts, not a run preflight.
        contexts={x.selection.job_uid:NS(job_uid=x.selection.job_uid,
                  report=NS(digest=x.selection.report_sha256)) for x in (p,q)}
        def prepare(selection,**kwargs):
            self.assertFalse(kwargs['build'])
            return prep.Preparation(contexts[selection.job_uid],'Lesbar')
        def metadata_choices(context,cancelled=None):
            if context.job_uid==p.selection.job_uid:
                raise ValueError('Sperret metadata')
            return ()
        workflow={p.selection.job_id:{A280:'Ikke startet'}}
        with patch.object(prep,'prepare_job',side_effect=prepare), \
             patch.object(execution,'_identity',side_effect=lambda selection,*_: (selection.work,None)), \
             patch.object(status,'_artifact_names',return_value=()), \
             patch.object(prep,'metadata_choices',side_effect=metadata_choices), \
             patch.object(preflight,'inspect',side_effect=AssertionError('Status skal ikke kjøre forhåndskontroll')), \
             patch.object(status,'history',return_value='Historikk') as history:
            rows=status.inspect_all((p.selection,q.selection),workflow=workflow)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0][1][A270].label,'Utilgjengelig / ikke verifisert')
        self.assertIn('Sperret metadata',rows[0][1][A270].detail)
        self.assertIn('Ikke startet',rows[0][1][A280].label)
        self.assertIn('Mangler',rows[1][1][A270].label)
        self.assertEqual(rows[0][2],'Historikk')
        self.assertEqual(rows[1][2],'Historikk')
        self.assertEqual(history.call_count,2)

    def test_failed_scope_does_not_suppress_next_job(self):
        p=approval(); q=approval('JOB-002'); events=[]
        def run(approved,operation,**kwargs):
            return NS(ok=approved is q,message='test',data={'state':'finished','done':1,'total':1,'indexed':1})
        with patch.object(execution,'run_afterwork',side_effect=run):
            rows=batch.run_logged_batch(((batch.Request(p.selection,True,True),p),(batch.Request(q.selection,False,True),q)),on_status=lambda *args:events.append(args))
        self.assertEqual(rows,((p.selection.job_id,A270,False),(q.selection.job_id,A280,True)))
        self.assertEqual(len(events),4)

    def test_cancel_stops_queue(self):
        p=approval(); q=approval('JOB-002'); cancelled=[False]
        def run(*args,**kwargs):
            cancelled[0]=True
            return NS(ok=False,message='Stopped',data={'state':'paused'})
        with patch.object(execution,'run_afterwork',side_effect=run) as call:
            rows=batch.run_logged_batch(((batch.Request(p.selection,True,True),p),(batch.Request(q.selection,True,True),q)),cancelled=lambda:cancelled[0])
        self.assertEqual(len(rows),1); self.assertEqual(call.call_count,1)

    def test_receipt_is_unique_and_excludes_content(self):
        with TemporaryDirectory() as directory:
            root=Path(directory); p=approval(); selection=replace(p.selection,work=root)
            ctx=NS(settings={},metadata={'run_id':'RUN-example'})
            result=NS(ok=True,data={'state':'finished','relative':'index.sqlite','indexed':1,'text':'DO_NOT_LOG','current':'secret.pdf'},outputs=[])
            def folder(work,relative,create=False):
                target=work/relative; target.mkdir(parents=True,exist_ok=True); return target
            with patch.object(execution,'_identity',return_value=(root,None)),patch.object(prep,'_folder',side_effect=folder):
                execution.attach_receipt(ctx,selection,A280,result); execution.attach_receipt(ctx,selection,A280,result)
            self.assertEqual(len(set(result.outputs)),2)
            for name in result.outputs:
                text=Path(name).read_text(encoding='utf-8'); doc=json.loads(text)
                self.assertNotIn('DO_NOT_LOG',text); self.assertNotIn('secret.pdf',text)
                self.assertEqual(doc['report_sha256'],'a'*64); self.assertFalse(doc['automatic_approval'])


class IndexExecutorIntegration(unittest.TestCase):
    """Real executor/runner and Work stores; synthetic A260 and extraction only."""
    def setUp(self):
        from test_v027_a52_portable_insight import Fixture,dump
        from app import document_index_v027_a53 as docs
        directory=TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.f=Fixture(directory.name); f=self.f; self.uid=str(uuid4())
        f.job['job_uid']=self.uid; f.meta['job_uid']=self.uid
        dump(f.work/'job.json',f.job); dump(f.manifest,f.meta)
        dump(f.report.with_name('artifact_manifest.json'),{'job_uid':self.uid,'job_id':'JOB-001','run_id':'r1'})
        self.ctx=f.open(with_source=True)
        self.selection=prep.JobSelection(f.work,'JOB-001',self.uid,'Syntetisk',f.report_relative,self.ctx.report.digest)
        snap=NS(work=f.work,job_id='JOB-001',job_uid=self.uid,report=f.doc,report_path=f.report)
        for patcher in (patch.object(prep,'snapshot_for_job',return_value=(snap,f.report_relative,self.ctx.report,self.ctx.job)),
                        patch.object(prep,'_source_stamp',return_value=(f.xml,self.ctx.source)),
                        patch.object(docs,'_copy_extract',side_effect=self.fake)):
            patcher.start(); self.addCleanup(patcher.stop)
        relative='noark5_evidence/example/manifest.json'
        dump(f.work/relative,{'job_uid':self.uid,'depot_report':f.report_relative,'depot_report_sha256':self.ctx.report.digest,'automatic_approval':False})
        dump(f.work/'noark5_evidence/qa-basis-draft.json',{'job_uid':self.uid,'status':'UTKAST','automatic_approval':False,'depot_report_source':f.report_relative,'export_manifest':relative})

    def fake(self,ctx,entry,cancel,heartbeat):
        return 'indexed','synthetic',hashlib.sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(),'Syntetisk test'

    def test_logged_afterwork_preserves_source_and_job(self):
        from test_v027_a52_portable_insight import inventory
        from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
        from app.run_log_history_v018_a8 import RunLogStore
        f=self.f; before=inventory(f.source); job=(f.work/'job.json').read_bytes()
        p=preflight.inspect(self.selection,metadata=True,documents=True)
        for op in (A270,A280):
            result=execution.run_afterwork(p,op,settings={'enable_premis_provenance':True})
            self.assertTrue(result.ok,result.message)
            self.assertTrue(result.outputs)
        rows=OperationHistoryStore(f.work,self.uid).list_runs()
        self.assertEqual({row.operation_id for row in rows},{A270,A280})
        self.assertTrue(all(row.run_kind=='subjob' and row.result_id and row.work_results for row in rows))
        self.assertEqual({r.operation_id for r in RunLogStore(f.work,'JOB-001').list_runs()},{A270,A280})
        self.assertEqual(inventory(f.source),before); self.assertEqual((f.work/'job.json').read_bytes(),job)

    def test_normal_runner_uses_a260_and_records_history(self):
        from noark5_workflow.core.job import Job,JobStatus
        from noark5_workflow.core.job_runner_a39 import A39JobRunner
        from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
        from noark5_workflow.core.registry import OperationRegistry
        from noark5_workflow.executors.local import LocalExecutor
        from noark5_workflow.operations.insight_indices_v027_a54 import PrepareMetadataIndexOperation,PrepareDocumentIndexOperation
        from app.run_log_history_v018_a8 import RunLogStore
        f=self.f; flow=['run_noark5_xpath_tests_2026','build_noark5_canonical_evidence','analyze_noark5_external_evidence','audit_noark5_evidence','build_noark5_depot_report','build_noark5_qa_draft',A270,A280]
        job=Job('JOB-001',source_root=f.source,work_operations=f.work,workflow_ids=flow,next_operation_index=len(flow)-2,status=JobStatus.READY,progress=(len(flow)-2)/len(flow)); job.job_uid=self.uid
        registry=OperationRegistry(); registry.register(PrepareMetadataIndexOperation()); registry.register(PrepareDocumentIndexOperation())
        writer=RunLogStore(f.work,'JOB-001').begin(job_name='Syntetisk',job_uid=self.uid)
        settings={'_current_run_id':writer.run_id,'_current_job_uid':self.uid,'_current_run_kind':'workflow','_current_event_store_path':str(f.work/'test.events.jsonl'),'enable_premis_provenance':True}
        outcome=A39JobRunner(registry,LocalExecutor(),settings,source_factory=lambda path:NS(root=Path(path))).run(job,log_cb=writer.append)
        writer.finish('finished' if outcome.ok else 'failed')
        self.assertTrue(outcome.ok,job.message); self.assertEqual(job.next_operation_index,len(flow))
        rows=OperationHistoryStore(f.work,self.uid).list_runs()
        self.assertEqual({row.operation_id for row in rows},{A270,A280}); self.assertTrue(all(row.run_kind=='workflow' and row.result_id for row in rows))
        from xml.etree import ElementTree as ET
        root=ET.parse(f.work/(f.source.name+'_premis.xml')).getroot()
        types=[node.text for node in root.iter() if node.tag.endswith('eventType')]
        self.assertIn('Creation',types)


if __name__=='__main__': unittest.main()
