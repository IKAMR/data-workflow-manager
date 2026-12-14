"""Historical receipt isolation and durable A280 checkpoint regressions."""
from dataclasses import replace
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import document_index_v027_a53 as docs
from app import insight_preparation_v027_a52 as prep
from app import portable_insight_v027_a52 as access
from app import index_receipts_v030_a33 as reader
from app.index_activity_v030_a32 import Activity
from app.index_execution_v027_a55 import A270, A280
from app.index_policy_v027_a54 import DEFAULT
from app.index_diagnostics_v030_a30 import export_payload
from test_v027_a52_portable_insight import Fixture, dump, inventory

ROOT = Path(__file__).resolve().parents[1]


class ReceiptHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.work = self.root/'Work'
        self.folder = self.work/'noark5_evidence'/'insight_index_runs'
        self.folder.mkdir(parents=True)
        self.selection = prep.JobSelection(self.work, 'JOB-001', 'synthetic-uid')
        self.job = {'file_type':'dwm-work-job','job_uid':self.selection.job_uid,
                    'job':{'job_id':'JOB-001','source_extraction':str(self.root/'absent-source')}}
        dump(self.work/'job.json',self.job)
        self.receipt = {'format':'dwm.insight-index-run.v1','job_uid':self.selection.job_uid,
                        'job_id':'JOB-001','operation_id':A270,
                        'recorded_at':'2026-01-01T12:00:00+00:00',
                        'report_sha256':'a'*64, 'report_relative':'test/report.json',
                        'technical_diagnostics':export_payload({'operation_id':A270,'state':'finished','rows':42})}
        self.receipt['technical_diagnostics']['private_marker']='PRIVATE_TEST_MARKER'
        dump(self.folder/'good.json',self.receipt)

    def test_bound_receipts_only_no_source_index_or_lock(self):
        dump(self.folder/'foreign.json',{**self.receipt,'job_uid':'other-job'})
        dump(self.folder/'a280.json',{**self.receipt,'operation_id':A280})
        dump(self.folder/'legacy.json',{**self.receipt,'technical_diagnostics':None})
        dump(self.folder/'older.json',{**self.receipt,'report_sha256':'b'*64})
        (self.folder/'bad.json').write_text('{broken',encoding='utf-8')
        nested=self.folder/'nested'; nested.mkdir()
        dump(nested/'never-read.json',self.receipt)
        before=inventory(self.root); messages=[]
        with patch.object(prep,'snapshot_for_job',side_effect=AssertionError('report lookup')), \
             patch.object(access,'_fingerprint',side_effect=AssertionError('SHA-256 of Source/index')), \
             patch.object(docs,'make_plan',side_effect=AssertionError('document inventory')), \
             patch.object(docs,'_lock',side_effect=AssertionError('writer lock')), \
             patch.object(sqlite3,'connect',side_effect=AssertionError('SQLite open')):
            history=reader.read_history(self.selection,progress=messages.append)
            pinned=reader.read_history(replace(self.selection,report_sha256='a'*64,
                                               report_relative='test/report.json'))
        self.assertEqual(len(history['receipts']),2)
        self.assertEqual([r[1] for r in pinned['receipts']],['good.json'])
        self.assertEqual(pinned['issues'],{'foreign':1,'other_operation':1,'other_revision':1,'legacy':1,'invalid':1})
        self.assertEqual(pinned['receipts'][0][3],'a'*64)
        payload=pinned['receipts'][0][2]
        self.assertNotIn('PRIVATE_TEST_MARKER',payload)
        self.assertNotIn(self.selection.job_uid,payload)
        self.assertNotIn('a'*64,payload)
        self.assertEqual(json.loads(payload)['rows'],42)
        self.assertEqual(before,inventory(self.root))
        for phase in ('receipt_work','receipt_job','receipt_folder','receipt_scan','receipt_read','receipt_verify'):
            self.assertTrue(any('[DWM32:'+phase+':' in m for m in messages),phase)
        self.assertTrue(messages[0].endswith('[DWM32:receipt_work:-1:-1:-]'))

    def test_unbound_or_changed_work_never_returns_history(self):
        with self.assertRaisesRegex(ValueError,'Work-identitet'):
            reader.read_history(replace(self.selection,job_uid='wrong'))
        with self.assertRaisesRegex(ValueError,'Work-identiteten'):
            reader.read_history(replace(self.selection,work_reference=str(self.root/'elsewhere'/'job.json')))
        def progress(message):
            if '[DWM32:receipt_verify:' in message:
                dump(self.work/'job.json',{**self.job,'job_uid':'replacement'})
        with self.assertRaisesRegex(ValueError,'endret'):
            reader.read_history(self.selection,progress=progress)

    def test_cancel_before_first_work_access_and_during_receipt(self):
        with patch.object(prep,'registered_work',side_effect=AssertionError('Work was touched')):
            with self.assertRaisesRegex(ValueError,'avbrutt'):
                reader.read_history(self.selection,cancelled=lambda:True)
        stop=[False]
        def progress(message):
            if '[DWM32:receipt_read:' in message: stop[0]=True
        with self.assertRaisesRegex(ValueError,'avbrutt'):
            reader.read_history(self.selection,cancelled=lambda:stop[0],progress=progress)

    def test_missing_folder_invalid_and_bounded_results(self):
        with patch.object(reader,'MAX_ENTRIES',1):
            dump(self.folder/'another.json',self.receipt)
            with self.assertRaises(reader.ReceiptLimit):
                reader.read_history(self.selection)
            frames=[]
            self.assertEqual(reader.serve(BytesIO(reader.request_bytes(self.selection)),frames.append),1)
            self.assertEqual({k:v for k,v in frames[-1].items() if k not in ('diagnostics','runtime')},
                {'type':'error','code':'limit','phase':'receipt_scan','error_type':'ReceiptLimit'})
            self.assertTrue(frames[-1]['diagnostics']['exceptions'][0]['frames'])
        for file in self.folder.iterdir(): file.unlink()
        self.folder.rmdir()
        h=reader.read_history(self.selection)
        self.assertTrue(h['folder_missing'])
        self.assertEqual(h['receipts'],[])

    def test_actual_process_protocol_without_gui_or_source(self):
        result=subprocess.run([sys.executable,'-B','-m','app.index_receipts_v030_a33'],
                              cwd=ROOT,input=reader.request_bytes(self.selection),
                              capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
        messages=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(messages[0]['type'],'progress')
        self.assertIn('receipt_request',messages[0]['message'])
        self.assertEqual(messages[-1]['type'],'result')
        self.assertEqual(len(messages[-1]['history']['receipts']),1)
        self.assertNotIn(b'PRIVATE_TEST_MARKER',result.stdout)
        self.assertNotIn(str(self.work).encode(),result.stdout)

    def test_receipt_phase_diagnostics_is_allowlisted(self):
        activity=Activity('receipts')
        self.assertEqual(activity.snapshot()['phase'],'receipt_start')
        reader.read_history(self.selection,progress=activity.update)
        activity.finish('finished')
        data=json.loads(activity.export())
        self.assertEqual(data['result_code'],'OK')
        self.assertIn('receipt_read',data['phases'])
        self.assertNotIn('synthetic-uid',activity.export())
        self.assertNotIn('good.json',activity.export())


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.f=Fixture(temp.name)
        self.ctx=self.f.open(with_source=True)
        self.plan=docs.make_plan(self.ctx)
        self.calls=[]

    def extract(self,ctx,entry,cancelled,heartbeat):
        self.calls.append(entry.relative)
        return 'indexed','synthetic text',sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(),'synthetic'

    def test_cancel_during_checkpoint_commit_and_resume(self):
        protected=inventory(self.f.root)
        stop=[False]
        old_set=docs._set
        def during_commit(conn,**values):
            old_set(conn,**values)
            if self.calls and values.get('current')=='' and 'state' not in values:
                # The file status, FTS row and elapsed update are still in
                # one SQLite transaction. Cooperative stop is observed
                # only after it has committed.
                self.assertTrue(conn.in_transaction)
                stop[0]=True
        with patch.object(docs,'_set',side_effect=during_commit):
            out=docs.run(self.plan,extract=self.extract,cancelled=lambda:stop[0])
        self.assertEqual(out['state'],'paused')
        self.assertEqual(out['indexed'],1)
        self.assertEqual(docs.search(self.plan,'synthetic')['total'],1)
        original_calls=self.calls[:]
        path=self.f.work/self.plan.relative
        self.assertTrue(path.is_file())
        self.assertEqual(docs.status(self.plan,deep=True)['indexed'],1)
        # A new session constructs an equivalent plan from existing evidence.
        reopened=self.f.open(with_source=True)
        same=docs.make_plan(reopened)
        self.assertEqual(same.key,self.plan.key)
        self.assertEqual(docs.run(same,extract=self.extract)['state'],'finished')
        self.assertEqual(len(self.calls),len(set(self.calls)))
        self.assertEqual(self.calls[:1],original_calls)
        self.assertEqual(docs.search(same,'synthetic')['total'],len(self.calls))
        after=inventory(self.f.root)
        self.assertEqual({k:after[k] for k in protected},protected)
        different=docs.make_plan(reopened,limits=replace(DEFAULT,timeout=60))
        self.assertNotEqual(different.key,same.key)
        self.assertEqual(docs.status(different)['state'],'not_started')

    def test_failed_checkpoint_transaction_rolls_back_fts_and_status(self):
        original=docs._set
        failed=[False]
        def fail_once(conn,**values):
            if self.calls and values.get('current')=='' and 'state' not in values and not failed[0]:
                failed[0]=True
                raise sqlite3.OperationalError('synthetic transaction failure')
            return original(conn,**values)
        with patch.object(docs,'_set',side_effect=fail_once):
            with self.assertRaises(sqlite3.OperationalError):
                docs.run(self.plan,extract=self.extract)
        self.assertTrue(failed[0])
        self.assertEqual(docs.status(self.plan,deep=True)['indexed'],0)
        self.assertEqual(docs.search(self.plan,'synthetic')['total'],0)
        retried=self.calls.pop()
        self.assertEqual(docs.run(docs.make_plan(self.ctx),extract=self.extract)['state'],'finished')
        self.assertEqual(self.calls[0],retried)
        self.assertEqual(len(self.calls),len(set(self.calls)))

    def test_cancel_during_initial_publish_retry_does_not_create_checkpoint(self):
        from noark5_workflow.core import atomic_publish_v030_a26 as atomic
        stop=[False]
        original=Path.rename
        attempts=[]
        def locked(source,target):
            if source.name.startswith('.building-'):
                attempts.append(source)
                exc=PermissionError('synthetic sharing violation'); exc.winerror=5
                raise exc
            return original(source,target)
        with patch.object(Path,'rename',locked),patch.object(atomic,'sleep',side_effect=lambda _:stop.__setitem__(0,True)):
            with self.assertRaises(docs.Paused):
                docs.run(self.plan,extract=self.extract,cancelled=lambda:stop[0])
        self.assertEqual(len(attempts),1)
        self.assertFalse((self.f.work/self.plan.relative).exists())
        self.assertFalse(list((self.f.work/docs.INDEX_DIR).glob('.building-*')))
        self.assertEqual(docs.run(self.plan,extract=self.extract)['state'],'finished')


@unittest.skipUnless(importlib.util.find_spec('PySide6'),'native Qt required')
class NativeReceiptTests(unittest.TestCase):
    def test_read_cancel_reopen_and_no_competing_operation(self):
        from test_v030_a17_index_windows import A17NativeQt
        A17NativeQt.run_qt(self, '''
            import json, sys
            from pathlib import Path
            from tempfile import TemporaryDirectory
            from PySide6.QtCore import QProcess
            from app.insight_preparation_v027_a52 import JobSelection
            from app.index_execution_v027_a55 import A270
            from gui_qt.index_receipts_v030_a33 import ReceiptReadDialog
            from gui_qt.window_layout_v030_a17 import fit_table
            main=QMainWindow(); main.api=object(); main.show()
            errors=[]
            sys.excepthook=lambda typ,val,tb: errors.append(str(val))
            with TemporaryDirectory() as tmp:
                work=Path(tmp).resolve()
                folder=work/'noark5_evidence'/'insight_index_runs'; folder.mkdir(parents=True)
                (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'uid',
                    'job':{'job_id':'JOB-001'}}),encoding='utf-8')
                (folder/'run.json').write_text(json.dumps({'format':'dwm.insight-index-run.v1','job_uid':'uid',
                    'operation_id':A270,'technical_diagnostics':{'format':'dwm.index-technical-diagnostics.v1',
                    'rows':1}}),encoding='utf-8')
                selection=JobSelection(work,'JOB-001','uid')
                outer=QDialog(main)
                layout=QVBoxLayout(outer); t=QTableWidget(1,1,outer); layout.addWidget(t)
                t.setHorizontalHeaderLabels(['Test']); t.setItem(0,0,QTableWidgetItem('Synthetic'))
                fit_table(t,'a33-test')
                def exercise():
                    try:
                        # Process that blocks even before first worker signal.
                        slow=ReceiptReadDialog(outer,selection)
                        slow.process.setArguments(['-c','import time; time.sleep(60)'])
                        def close_slow():
                            try:
                                assert active(main) is slow
                                assert not allowed(outer)
                                assert slow.activity.record.signals==0
                            except BaseException as e: errors.append(repr(e))
                            finally: slow.close()
                        QTimer.singleShot(100,slow,close_slow)
                        assert wait_dialog(slow,started=slow.start,cleanup=slow.drain)==QDialog.DialogCode.Rejected
                        assert slow.process.state()==QProcess.ProcessState.NotRunning
                        assert slow.activity.record.outcome=='cancelled'
                        assert active(main) is outer
                        slow.deleteLater()
                        # Simulated blocked read after a real worker message.
                        blocked=ReceiptReadDialog(outer,selection)
                        blocked.process.setArguments(['-c',
                            "import json,time; print(json.dumps({'type':'progress','message':'Leser [DWM32:receipt_work:-1:-1:-]'}),flush=True); time.sleep(60)"])
                        def cancel_after_signal():
                            if blocked.activity.record.signals:
                                blocked.reject()
                            else:
                                QTimer.singleShot(20,blocked,cancel_after_signal)
                        QTimer.singleShot(20,blocked,cancel_after_signal)
                        assert wait_dialog(blocked,started=blocked.start,cleanup=blocked.drain)==QDialog.DialogCode.Rejected
                        assert blocked.activity.record.signals>=1
                        assert blocked.process.state()==QProcess.ProcessState.NotRunning
                        blocked.deleteLater()
                        # Real child: stop/reopen must not poison subsequent reads.
                        for _ in range(3):
                            good=ReceiptReadDialog(outer,selection)
                            assert wait_dialog(good,started=good.start,cleanup=good.drain)==QDialog.DialogCode.Accepted, good.error
                            assert good.process.state()==QProcess.ProcessState.NotRunning
                            assert len(good.history['receipts'])==1
                            assert active(main) is outer
                            good.deleteLater(); app.processEvents()
                        bad=ReceiptReadDialog(outer,selection)
                        bad.process.setProgram(str(work/'not-an-executable'))
                        assert wait_dialog(bad,started=bad.start,cleanup=bad.drain)==QDialog.DialogCode.Rejected
                        assert bad.error and bad.process.state()==QProcess.ProcessState.NotRunning
                        bad.deleteLater()
                    except BaseException as e: errors.append(repr(e))
                    finally: outer.reject()
                QTimer.singleShot(0,outer,exercise)
                wait_dialog(outer)
                assert active(main) is None
                assert not errors,errors
                outer.deleteLater(); app.processEvents()
        ''')

    def test_receipt_roundtrip_preserves_approved_a280(self):
        from test_v030_a17_index_windows import A17NativeQt
        A17NativeQt.run_qt(self, '''
            from types import SimpleNamespace as NS
            from unittest.mock import patch
            from app.index_execution_v027_a55 import A270,A280
            from app.run_planning_v027_a58 import Target
            from gui_qt.index_batch_v027_a54 import IndexBatchDialog
            v=NS(job_id='JOB-001',job_uid='uid',name='Synthetic',effective_work_operations='work')
            t=Target(v.job_id,v.job_uid,v.name,'source','work','Ferdig',1,100.,(A270,))
            api=NS(workspace=lambda:NS(jobs=(v,)),planning_targets=lambda:('jobs.n5jobs',(t,)),settings={})
            main=QMainWindow(); main.api=api; main.show()
            dialog=IndexBatchDialog(main,selected_ids=('JOB-001',))
            errors=[]
            def exercise():
                try:
                    dialog.table.item(0,2).setCheckState(Qt.CheckState.Checked)
                    approved=((NS(metadata=False,documents=True),NS(blocked=())),)
                    dialog.approved=approved
                    with patch('gui_qt.insight_preparation_v027_a52._idle',return_value=True), patch(
                        'gui_qt.insight_preparation_v027_a52._selection',side_effect=AssertionError('GUI filesystem lookup')), patch(
                        'gui_qt.index_receipts_v030_a33.read_dialog',return_value=(None,'')) as read:
                        dialog.diagnostics()
                        assert read.call_args.args[1].job_uid=='uid'
                    assert dialog.approved is approved
                    assert dialog.table.item(0,1).checkState()==Qt.CheckState.Unchecked
                    assert dialog.table.item(0,2).checkState()==Qt.CheckState.Checked
                    assert dialog.start.isEnabled()
                except BaseException as e: errors.append(repr(e))
                finally: dialog.reject()
            QTimer.singleShot(0,dialog,exercise)
            wait_dialog(dialog)
            assert not errors,errors
            dialog.deleteLater(); app.processEvents()
        ''')


if __name__=='__main__':
    unittest.main()
