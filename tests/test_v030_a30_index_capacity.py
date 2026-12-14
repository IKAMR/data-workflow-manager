"""A270 aggregate capacity, integrity and safe technical diagnostics."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import sqlite3
import unittest

from app import insight_preparation_v027_a52 as prep
from app import index_diagnostics_v030_a30 as diag
from app import index_workflow_status_v030_a30 as status
from app import noark_object_browser_v027_a5 as objects
from app.job_run_actions_v024_a2 import resume_option
from app.resource_planning_v030_a19 import remaining_plan
from app.progress_v027_a64 import ProgressMeasure
from test_v027_a52_portable_insight import Fixture, inventory
import test_v027_a5_noark_objects as object_fixture


class CapacityTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.f = Fixture(tmp.name)
        self.ctx = self.f.open(with_source=True)
        self.xml = self.f.source / 'loependejournal.xml'

    def write(self, body):
        self.xml.write_text('<loependeJournal>'+body+'</loependeJournal>', encoding='utf-8')

    def check_limit(self, code, limit, observed, **changes):
        with patch.multiple(prep, **changes):
            with self.assertRaises(prep.access.AccessError) as err:
                prep.prepare_metadata(self.ctx)
        self.assertEqual(err.exception.index_diagnostic, {
            'phase':'root_xml','code':code,'limit':limit,'observed':observed,
            'xml_type':'loependejournal.xml'})
        self.assertNotIn('SENSITIVE_MARKER', str(err.exception))

    def test_global_row_boundary_and_retry_keeps_previous_generation(self):
        self.write('<x>v</x>'*3)
        with patch.multiple(prep, MAX_VALUES=4, BATCH_ROWS=2):
            idx, metrics = prep.prepare_metadata(self.ctx)
        self.assertEqual(metrics['rows'], 4)
        previous = inventory(self.f.work)
        self.write('<x>v</x>'*4)
        source = inventory(self.f.source)
        self.check_limit('sqlite_rows', 4, 5, MAX_VALUES=4, BATCH_ROWS=2)
        self.assertEqual(inventory(self.f.work), previous)
        self.assertEqual(inventory(self.f.source), source)
        new, metrics = prep.prepare_metadata(self.ctx)
        self.assertEqual(metrics['rows'], 5)
        self.assertNotEqual(idx.database.relative, new.database.relative)
        for k,v in previous.items():
            self.assertEqual(inventory(self.f.work)[k],v)

    def test_single_value_boundary(self):
        self.write('<x>'+'v'*prep.MAX_VALUE+'</x>')
        idx, _ = prep.prepare_metadata(self.ctx)
        with prep._connection(idx) as conn:
            self.assertEqual(conn.execute('SELECT max(length(value)) FROM metadata_values').fetchone()[0],prep.MAX_VALUE)
        self.write('<x>'+'v'*(prep.MAX_VALUE+1)+'</x>')
        self.check_limit('value_chars',prep.MAX_VALUE,prep.MAX_VALUE+1,MAX_VALUE=prep.MAX_VALUE)

    def test_path_boundary(self):
        limit = len('/loependeJournal/abcd')
        self.write('<abcd>v</abcd>')
        with patch.object(prep,'MAX_PATH',limit):
            prep.prepare_metadata(self.ctx)
        self.write('<abcde>v</abcde>')
        self.check_limit('path_chars',limit,limit+1,MAX_PATH=limit)

    def test_depth_boundary(self):
        self.write('<a><b>v</b></a>')
        with patch.object(prep,'MAX_DEPTH',3):
            prep.prepare_metadata(self.ctx)
        self.write('<a><b><c>v</c></b></a>')
        self.check_limit('xml_depth',3,4,MAX_DEPTH=3)

    def test_disk_memory_cancel_after_batch_preserve_work(self):
        self.write('<x>old</x>')
        prep.prepare_metadata(self.ctx)
        previous = inventory(self.f.work)
        self.write('<x>new</x>'*5)
        source = inventory(self.f.source)
        original = prep._index_file
        disk = sqlite3.OperationalError('SENSITIVE_MARKER')
        disk.sqlite_errorcode = sqlite3.SQLITE_FULL
        for error, code in ((disk,'disk_full'),(MemoryError('SENSITIVE_MARKER'),'memory')):
            def injected(*args,**kwargs):
                result = original(*args,**kwargs)
                if result['key'] == 'loependejournal.xml':
                    raise error
                return result
            with patch.object(prep,'_index_file',side_effect=injected), patch.object(prep,'BATCH_ROWS',2):
                with self.assertRaises(prep.access.AccessError) as err:
                    prep.prepare_metadata(self.ctx)
            self.assertEqual(err.exception.index_diagnostic['code'],code)
            self.assertNotIn('SENSITIVE_MARKER',str(err.exception))
            self.assertEqual(inventory(self.f.work),previous)
        stopped = False
        def progress(message):
            nonlocal stopped
            if message.startswith('loependejournal.xml:'):
                stopped = True
        with self.assertRaises(prep.access.AccessError):
            prep.prepare_metadata(self.ctx,cancelled=lambda:stopped,progress=progress)
        self.assertEqual(inventory(self.f.work),previous)
        self.assertEqual(inventory(self.f.source),source)

    def test_many_distinct_paths_and_eviction(self):
        n=4096
        self.write(''.join(f'<p{i}>v</p{i}>' for i in range(n))+'<p0>w</p0>')
        idx, metrics = prep.prepare_metadata(self.ctx)
        self.assertEqual(metrics['rows'],n+2)
        with prep._connection(idx) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM metadata_paths').fetchone()[0],n+1)
            self.assertEqual(conn.execute("SELECT count(*) FROM metadata_values m JOIN metadata_paths p ON m.path_id=p.id WHERE p.field='p0'").fetchone()[0],2)

    def test_large_synthetic_stream(self):
        n = int(os.environ.get('DWM_A30_LARGE_ROWS','200000'))
        self.assertGreater(prep.MAX_VALUES,20_000_000)
        with self.xml.open('w',encoding='utf-8',newline='\n') as f:
            f.write('<loependeJournal>')
            for offset in range(0,n,10000):
                f.write('<x>v</x>'*min(n-offset,10000))
            f.write('</loependeJournal>')
        index, metrics = prep.prepare_metadata(self.ctx)
        self.assertEqual(metrics['rows'],n+1)
        with prep._connection(index) as conn:
            self.assertEqual(conn.execute('SELECT count(*),max(id) FROM metadata_values').fetchone(),(n+1,n+1))
            self.assertEqual(conn.execute('SELECT value FROM metadata_values WHERE id=?',(n+1,)).fetchone(),('v',))


class ObjectCapacityTests(unittest.TestCase):
    def test_row_boundary_and_no_replacement(self):
        f = object_fixture.A5ObjectIndexTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        with f.source_stub(), patch.object(objects,'MAX_ROWS',8):
            meta = objects.build_object_index(f.snapshot,reuse=False)
        self.assertEqual(meta['row_count'],8)
        previous = inventory(f.work)
        with f.source_stub(), patch.object(objects,'MAX_ROWS',7):
            with self.assertRaises(objects.ObjectIndexError) as err:
                objects.build_object_index(f.snapshot,reuse=False)
        self.assertEqual(err.exception.index_diagnostic['observed'],8)
        self.assertEqual(err.exception.index_diagnostic['limit'],7)
        self.assertEqual(inventory(f.work),previous)


    def test_object_type_and_depth_boundaries(self):
        import hashlib
        f = object_fixture.A5ObjectIndexTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        def write(text):
            f.source.write_text(text,encoding='utf8')
            f.report['delivery_validation']['source_sha256'] = hashlib.sha256(f.source.read_bytes()).hexdigest()
            f._write_report()
        def typed(n):
            return '<arkiv xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:type="'+'t'*n+'"><systemID>a</systemID></arkiv>'
        write(typed(250))
        with f.source_stub():
            self.assertEqual(objects.build_object_index(f.snapshot,reuse=False)['row_count'],1)
        write(typed(251))
        with f.source_stub(), self.assertRaises(objects.ObjectIndexError) as e:
            objects.build_object_index(f.snapshot,reuse=False)
        self.assertEqual(e.exception.index_diagnostic['code'],'object_type_chars')
        self.assertEqual(e.exception.index_diagnostic['observed'],251)
        write('<arkiv><systemID>a</systemID></arkiv>')
        with f.source_stub(),patch.object(objects,'MAX_DEPTH',2):
            objects.build_object_index(f.snapshot,reuse=False)
        write('<arkiv><a><b>v</b></a></arkiv>')
        with f.source_stub(),patch.object(objects,'MAX_DEPTH',2),self.assertRaises(objects.ObjectIndexError) as e:
            objects.build_object_index(f.snapshot,reuse=False)
        self.assertEqual(e.exception.index_diagnostic['code'],'xml_depth')
        self.assertEqual(e.exception.index_diagnostic['observed'],3)


class RunnerRetryTests(unittest.TestCase):
    def test_retry_keeps_prior_control_evidence_and_receipt(self):
        import test_v027_a54_insight_indices as fixtures
        from noark5_workflow.operations.insight_indices_v027_a54 import PrepareMetadataIndexOperation
        from noark5_workflow.core.context import OperationContext
        f = fixtures.InsightIndexTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        relative = 'noark5_evidence/example/manifest.json'
        fixtures.dump(f.f.work/relative,{'job_uid':'uid-1','depot_report':f.f.report_relative,
            'depot_report_sha256':f.ctx.report.digest,'automatic_approval':False})
        fixtures.dump(f.f.work/'noark5_evidence/qa-basis-draft.json',{
            'job_uid':'uid-1','status':'UTKAST','automatic_approval':False,
            'depot_report_source':f.f.report_relative,'export_manifest':relative})
        before = inventory(f.f.root)
        ctx = OperationContext(f.f.source,work_operations=f.f.work,
            metadata={'job_id':'JOB-001','job_uid':'uid-1','run_id':'synthetic_failed'})
        with f.patches(),patch.object(prep,'MAX_VALUES',1):
            failed = PrepareMetadataIndexOperation().run(ctx)
        self.assertFalse(failed.ok,failed.message)
        self.assertEqual(failed.data['technical_diagnostics']['failure']['code'],'sqlite_rows')
        self.assertEqual(len(failed.outputs),1)
        saved = inventory(f.f.root)
        for k,v in before.items():
            self.assertEqual(saved[k],v)
        ctx.metadata['run_id'] = 'synthetic_retry'
        with f.patches():
            success = PrepareMetadataIndexOperation().run(ctx)
        self.assertTrue(success.ok,success.message)
        self.assertTrue(success.data['object_metrics']['reused'])
        self.assertEqual(success.data['metadata_metrics']['rows'],2)
        self.assertEqual(success.data['technical_diagnostics']['state'],'finished')
        self.assertEqual(len(success.outputs),1)
        final = inventory(f.f.root)
        for k,v in saved.items():
            self.assertEqual(final[k],v)
        self.assertFalse((f.f.work/'noark5_evidence/document_index_v027_a53').exists())
        from pathlib import Path
        self.assertEqual(json.loads(diag.render_receipt(json.loads(
            Path(failed.outputs[0]).read_text(encoding='utf8'))))['state'],'failed')


class DiagnosticTests(unittest.TestCase):
    def test_owned_staging_cleanup_retry(self):
        lock = PermissionError('synthetic lock')
        lock.winerror = 32
        with patch('pathlib.Path.unlink',side_effect=[lock,None]) as remove, patch('time.sleep'):
            self.assertTrue(diag.discard_staging('owned-staging.sqlite'))
            self.assertEqual(remove.call_count,2)
        with patch('pathlib.Path.unlink',side_effect=lock) as remove, patch('time.sleep'):
            self.assertFalse(diag.discard_staging('owned-staging.sqlite'))
            self.assertEqual(remove.call_count,7)

    def test_export_allowlist(self):
        marker = 'SENSITIVE_MARKER'
        raw = {'format':'dwm.index-technical-diagnostics.v1','dwm_version':marker,
               'operation_id':diag.OPS[0],'state':'failed','phase':'root_xml',
               'seconds':12.5,'work_free':{'path':marker},'job_id':marker,
               'xml_bytes':{'arkivstruktur.xml':300,marker:666},
               'failure':{'code':'value_chars','phase':'root_xml','limit':4,'observed':5,'xml_type':marker,'exception':marker},
               'object_metrics':{'rows':8,'relative':marker,'nested':{'secret':marker}},
               'metadata_metrics':{'bytes':float('nan'),'rows':True,'source_bytes':marker}}
        body = diag.render_receipt({'format':'dwm.insight-index-run.v1','technical_diagnostics':raw,'path':marker})
        self.assertNotIn(marker,body)
        data = json.loads(body)
        self.assertEqual(data['xml_bytes'],{'arkivstruktur.xml':300})
        self.assertEqual(data['failure'],{'code':'value_chars','phase':'root_xml','limit':4,'observed':5})
        self.assertEqual(data['object_metrics'],{'rows':8})
        self.assertNotIn('metadata_metrics',data)
        self.assertNotIn('work_free',data)

    def test_resume_only_a270_and_independent_status(self):
        from pathlib import Path
        from uuid import uuid4
        from noark5_workflow.core.job import Job, JobStatus, JobBatch
        from noark5_workflow.core.job_store import save_job_list, load_job_list
        from noark5_workflow.core.work_job_store import WorkJobStore
        ops = tuple('ordinary_'+str(i) for i in range(17))+(diag.OPS[0],)
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'Source'; source.mkdir()
            work=root/'Work'; work.mkdir()
            saved = Job('JOB-001',source_root=source,work_operations=work,
                workflow_ids=list(ops),status=JobStatus.FAILED,next_operation_index=17,
                progress=17/18,message='Syntetisk A270-feil')
            saved.job_uid=str(uuid4())
            store=WorkJobStore(work)
            store.write(saved,event_kind='synthetic')
            batch=JobBatch(); batch.add(saved)
            path=save_job_list(root/'a29.n5jobs',batch,app_version='0.3.0-a29',
                               work_references={saved.job_id:store.definition_path})
            before=inventory(root)
            loaded=load_job_list(path)
            self.assertEqual(loaded.app_version,'0.3.0-a29')
            actual=loaded.batch.get(saved.job_id)
            self.assertEqual(actual.job_uid,saved.job_uid)
            job = SimpleNamespace(operations=tuple(actual.workflow_ids),cursor=actual.next_operation_index,
                                  status=actual.status.value)
            option = resume_option(status=job.status,cursor=job.cursor,total=len(ops))
            self.assertEqual((option.mode,option.position,option.total),('failed_operation',18,18))
            self.assertEqual(remaining_plan(job,ops,True),(diag.OPS[0],))
            self.assertIn('17/17',status.summary(job))
            self.assertIn('A270: Feilet',status.summary(job))
            job.status = 'Avbrutt'
            self.assertIn('A270: Avbrutt',status.summary(job))
            self.assertEqual(inventory(root),before)

    def test_unknown_total_measured_rate_not_eta(self):
        m = ProgressMeasure()
        for now,count in [(0,100),(2,200),(4,300)]:
            m.observe(f'Indekserer arkivstruktur: {count} objekter',None,now)
        self.assertIn('50,0 objekter/s',m.summary(4))
        self.assertNotIn('Gjenstående',m.summary(4))
        self.assertNotIn('%',m.summary(4))
        self.assertNotIn('objekter/s',m.summary(65))
