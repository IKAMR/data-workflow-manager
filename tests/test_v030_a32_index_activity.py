"""Synthetic regressions for read-only A280 preflight and observable lifecycle."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import document_index_v027_a53 as docs
from app import insight_preparation_v027_a52 as prep
from app import index_preflight_v027_a54 as preflight
from app import portable_insight_v027_a52 as access
from app.index_activity_v030_a32 import Activity, emit, sqlite_handler
from test_v027_a52_portable_insight import Fixture, inventory


class ActivityContracts(unittest.TestCase):
    def test_heartbeat_is_not_measured_progress_and_export_redacts(self):
        t=[0.]
        a=Activity('preflight',clock=lambda:t[0])
        t[0]=3; emit(a.update,'hash',done=2,total=10,unit='byte',detail='SECRET:/private/file')
        t[0]=8; emit(a.update,'hash',done=2,total=10,unit='byte',detail='SECRET')
        s=a.snapshot(); self.assertEqual(s['since_worker_signal_seconds'],0)
        self.assertEqual(s['since_measured_progress_seconds'],5)
        self.assertEqual(s['measured_done'],2)
        t[0]=9; emit(a.update,'object_sql')
        self.assertIsNone(a.snapshot()['measured_total'])
        a.cancel(); t[0]=15
        self.assertEqual(a.snapshot()['outcome'],'running')
        self.assertEqual(a.snapshot()['cancel_wait_seconds'],6)
        a.finish('cancelled'); t[0]=50
        payload=a.export()
        self.assertNotIn('SECRET',payload); self.assertNotIn('private',payload)
        self.assertEqual(json.loads(payload)['elapsed_seconds'],15)
        self.assertEqual(json.loads(payload)['result_code'],'CANCELLED')

    def test_document_execution_counts(self):
        a=Activity('execution')
        a.update('JOB-001 · Dokumentindeks: 4 / 10 behandlet; 3 med tekst')
        s=a.snapshot()
        self.assertEqual((s['phase'],s['measured_done'],s['measured_total']),('document_run',4,10))
        self.assertNotIn('JOB-001',a.export())

    def test_sqlite_cancellation(self):
        cancelled=[False]
        callback=sqlite_handler(lambda:cancelled[0],None,'object_sql')
        self.assertEqual(callback(),0)
        cancelled[0]=True
        self.assertEqual(callback(),1)


class QAPublicationRegression(unittest.TestCase):
    def test_a260_retries_transient_windows_directory_and_pointer_locks(self):
        from test_v023_a11_delivery_qa import A11DeliveryBridgeTests
        from noark5_workflow.core import atomic_publish_v030_a26 as atomic

        case=A11DeliveryBridgeTests('test_a260_integration_streams_all_301_when_snapshot_partial')
        self.addCleanup(case.doCleanups)
        case.setUp()
        attempts={'directory':0,'pointer':0}
        original_rename=Path.rename
        original_replace=Path.replace

        def lock_once(kind):
            attempts[kind]+=1
            if attempts[kind]<=2:
                error=PermissionError('synthetic Windows sharing lock')
                error.winerror=5
                raise error

        def rename(source,target):
            if source.name.startswith('.a260-stage-'):
                lock_once('directory')
            return original_rename(source,target)

        def replace(source,target):
            if Path(target).name=='qa-basis-draft.json':
                lock_once('pointer')
            return original_replace(source,target)

        with patch.object(Path,'rename',rename), patch.object(Path,'replace',replace), \
             patch.object(atomic,'sleep'):
            case.test_a260_integration_streams_all_301_when_snapshot_partial()
        self.assertEqual(attempts,{'directory':3,'pointer':3})
        evidence=case.work/'noark5_evidence'
        draft=json.loads((evidence/'qa-basis-draft.json').read_text(encoding='utf-8'))
        self.assertTrue((case.work/draft['export_manifest']).is_file())
        self.assertTrue((evidence/'qa-basis-draft.html').is_file())
        self.assertFalse(list((evidence/'a260_exports_v023_a6').glob('.a260-stage-*')))


class ReadOnlyPreflight(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.f=Fixture(tmp.name)
        self.selection=prep.JobSelection(self.f.work,'JOB-001','uid-1')
        self.ctx=self.f.open(with_source=True)
        prep.prepare_metadata(self.ctx)

    def test_a280_only_reuses_object_basis_and_scans_once_no_writes(self):
        before=inventory(self.f.root); progress=[]
        with patch.object(docs,'scan_inventory',wraps=docs.scan_inventory) as scan, \
             patch.object(prep,'prepare_metadata',side_effect=AssertionError('Must not build A270')), \
             patch.object(docs,'run',side_effect=AssertionError('Must not build A280')):
            p=preflight.inspect(self.selection,metadata=False,documents=True,progress=progress.append)
        self.assertEqual(scan.call_count,1)
        self.assertIsNone(p.metadata); self.assertIsNotNone(p.documents)
        self.assertEqual(p.selection.report_sha256,self.ctx.report.digest)
        self.assertEqual(p.document_status['state'],'not_started')
        self.assertEqual(before,inventory(self.f.root))
        self.assertTrue(any('[DWM32:inventory:' in m for m in progress))
        self.assertTrue(any('[DWM32:object_sql:' in m for m in progress))
        self.assertTrue(any('[DWM32:space:' in m for m in progress))
        self.assertIn('byte',preflight.format_estimate(p))

    def test_cancel_during_inventory_keeps_existing_artifacts(self):
        before=inventory(self.f.root); stop=[False]
        def progress(message):
            if '[DWM32:inventory:' in message: stop[0]=True
        with self.assertRaisesRegex(ValueError,'avbrutt'):
            preflight.inspect(self.selection,metadata=False,documents=True,
                              cancelled=lambda:stop[0],progress=progress)
        self.assertEqual(before,inventory(self.f.root))

    def test_mismatched_registered_work_fails_even_with_valid_job(self):
        from dataclasses import replace
        bad=replace(self.selection,work_reference=str(self.f.root/'wrong'/'job.json'))
        with self.assertRaisesRegex(ValueError,'Work-identiteten'):
            preflight.inspect(bad,metadata=False,documents=True)

    def test_preflight_cancel_at_hash_before_read(self):
        before=inventory(self.f.root); stop=[False]
        def progress(message):
            if '[DWM32:hash:' in message: stop[0]=True
        with self.assertRaisesRegex(ValueError,'avbrutt'):
            preflight.inspect(self.selection,metadata=False,documents=True,
                              cancelled=lambda:stop[0],progress=progress)
        self.assertEqual(before,inventory(self.f.root))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'native Qt required')
class NativeIndexWindow(unittest.TestCase):
    def test_preflight_close_cancel_reopen_and_failure(self):
        from test_v030_a17_index_windows import A17NativeQt
        A17NativeQt.run_qt(self, '''
            from types import SimpleNamespace as NS
            from unittest.mock import patch
            from app.run_planning_v027_a58 import Target
            from gui_qt.index_batch_v027_a54 import IndexBatchDialog
            from app.index_execution_v027_a55 import A270,A280
            from app import index_batch_v027_a54 as engine
            from app.index_status_v027_a55 import Observation, identity
            from gui_qt import insight_preparation_v027_a52 as entry
            v=NS(job_id='JOB-001',job_uid='uid',name='Synthetic',effective_work_operations='work')
            t=Target(v.job_id,v.job_uid,v.name,'source','work','Klar',0,0.,(A270,A280))
            api=NS(workspace=lambda:NS(jobs=(v,)),planning_targets=lambda:('jobs.n5jobs',(t,)),settings={})
            main=QMainWindow(); main.api=api; main.show()
            main._a55_index_cache={(identity(v),op):Observation('Tilgjengelig','test','2026-01-01T00:00:00+00:00') for op in (A270,A280)}
            errors=[]; calls=[]
            def slow(requests,**kw):
                calls.append(requests)
                cancelled=kw['cancelled']; progress=kw['progress']
                from app.index_activity_v030_a32 import emit
                emit(progress,'inventory',done=1,unit='oppføringer')
                while not cancelled(): QThread.msleep(2)
                raise ValueError('avbrutt')
            with patch.object(entry,'_idle',return_value=True), patch.object(engine,'estimate_batch',side_effect=slow):
                first=IndexBatchDialog(main)
                def start():
                    try:
                        first.initial_status()
                        assert first.worker is None
                        assert first.observations[('JOB-001',A270)].historical
                        first.table.item(0,2).setCheckState(Qt.CheckState.Checked)
                        first.inspect()
                        worker=first.worker
                        assert worker is not None and not first.start.isEnabled()
                        first.inspect()
                        assert first.worker is worker
                        assert first.table.isEnabled()
                        assert not first.table.item(0,2).flags() & Qt.ItemFlag.ItemIsUserCheckable
                        QTimer.singleShot(40,first.close)
                    except Exception as exc:
                        errors.append(exc); first.reject()
                wait_dialog(first,started=start)
                assert not errors,errors
                assert first.worker is None and not first.approved and len(calls)==1
                assert calls[0][0].documents and not calls[0][0].metadata
                assert first.activity.record.outcome=='cancelled'
                assert active(main) is None
                first.deleteLater(); app.processEvents()
            with patch.object(entry,'_idle',return_value=True), patch.object(engine,'estimate_batch',side_effect=ValueError('synthetic failure')):
                second=IndexBatchDialog(main)
                def again():
                    second.initial_status()
                    second.table.item(0,2).setCheckState(Qt.CheckState.Checked)
                    second.inspect()
                def check():
                    if second.worker is not None:
                        QTimer.singleShot(10,check); return
                    try:
                        assert not second.start.isEnabled()
                        assert 'feilet' in second.status.text()
                        assert second.activity.record.outcome=='failed'
                        assert len(second.activity.records)>=2
                    except Exception as exc:errors.append(exc)
                    finally:second.reject()
                QTimer.singleShot(30,check)
                wait_dialog(second,started=again)
                assert not errors,errors
                assert active(main) is None
        ''')


if __name__=='__main__':
    unittest.main()
