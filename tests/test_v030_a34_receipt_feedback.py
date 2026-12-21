"""Button feedback, isolated process faults and local application-log access."""
from __future__ import annotations

import ast
import builtins
import importlib.util
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS, ModuleType
from enum import Enum
import unittest
from unittest.mock import Mock, patch
import sys

from app import index_receipts_v030_a33 as reader
from app.context_log_v030_a18 import ContextJournal, collect, filter_entries, export_summary
from app.index_receipt_feedback_v030_a34 import (
    ReceiptTrace, OPERATION, exception_fields, describe_error, stderr_detail, exception_details)
from app.insight_preparation_v027_a52 import JobSelection

ROOT=Path(__file__).resolve().parents[1]


class ReceiptFeedbackTests(unittest.TestCase):
    def test_journal_correlation_and_local_no_workspace(self):
        with TemporaryDirectory() as folder:
            journal=ContextJournal(folder)
            t=ReceiptTrace(journal)
            t.event('clicked','started','Klikk')
            t.bind(JobSelection(Path(folder),'JOB-001','uid'))
            t.phase='receipt_work'
            t.finish('error','I/O-feil')
            t.finish('finished','Må ikke overskrive opprinnelig utfall')
            api=NS(workspace=Mock(side_effect=AssertionError('No Joblist or Work')))
            rows, notices=collect(api,local=True,diagnostic_dir=folder)
            api.workspace.assert_not_called()
            self.assertEqual(len(rows),2)
            self.assertEqual({r.run_id for r in rows},{t.run_id})
            self.assertEqual({r.operation_id for r in rows},{OPERATION})
            self.assertEqual(len(filter_entries(rows,query='I/O-feil')),1)
            self.assertEqual({r.status for r in rows},{'started','error'})
            self.assertFalse(notices)

    def test_journal_write_error_is_visible(self):
        journal=NS(record=Mock(return_value=False))
        trace=ReceiptTrace(journal)
        trace.event('clicked','started')
        self.assertIn('Lokal applogg kunne ikke skrives',trace.finish('error','Feil'))
        trace=ReceiptTrace(NS(record=Mock(side_effect=OSError('disk full'))))
        self.assertIn('Lokal applogg kunne ikke skrives',trace.finish('blocked','Opptatt'))

    def test_worker_error_has_phase_and_technical_facts_not_raw_exception(self):
        with TemporaryDirectory() as folder:
            selection=JobSelection(Path(folder),'JOB-001','uid')
            error=PermissionError(13,'PRIVATE_MARKER',str(Path(folder)/'secret'))
            frames=[]
            def fail(*args,**kwargs):
                from app.index_activity_v030_a32 import emit
                emit(kwargs['progress'],'receipt_work')
                raise error
            with patch.object(reader,'read_history',side_effect=fail):
                self.assertEqual(reader.serve(BytesIO(reader.request_bytes(selection)),frames.append),1)
            error_frame = frames[-1]
            self.assertEqual({k:v for k,v in error_frame.items() if k not in ('diagnostics','runtime')},
                             {'type':'error','phase':'receipt_work','code':'io',
                              'error_type':'PermissionError','errno':13})
            self.assertTrue(error_frame['diagnostics']['exceptions'][0]['frames'])
            self.assertIn('python',error_frame['runtime'])
            self.assertNotIn('PRIVATE_MARKER',json.dumps(frames))
            self.assertNotIn(str(folder),json.dumps(frames))

    def test_local_chain_and_masked_export(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            journal=ContextJournal(root/'local')
            trace=ReceiptTrace(journal)
            trace.bind(JobSelection(root,'PRIVATE_JOB','PRIVATE_UID'))
            trace.phase='reader_dialog'
            trace.event('clicked','started')
            try:
                try:
                    raise TypeError('PRIVATE_INNER')
                except TypeError as inner:
                    raise TypeError('PRIVATE_OUTER') from inner
            except TypeError as exc:
                trace.finish('error','PRIVATE_SUMMARY',diagnostics=exception_details(exc,local_message=True))
            rows,_=collect(None,local=True,diagnostic_dir=root/'local')
            error=next(r for r in rows if r.status=='error')
            self.assertEqual(error.technical['phase'],'reader_dialog')
            chain=error.technical['exception']['exceptions']
            self.assertEqual([x['message'] for x in chain],['PRIVATE_OUTER','PRIVATE_INNER'])
            self.assertEqual(chain[1]['relation'],'cause')
            self.assertTrue(all(x['frames'] and x['frames'][0]['line']>0 for x in chain))
            self.assertTrue(error.technical['runtime']['dwm'])
            self.assertTrue(Path(error.detail_path).is_file())
            self.assertEqual(error.run_id,trace.run_id)
            out=export_summary(rows,root,context='PRIVATE_CONTEXT')
            summary=(out/'sammendrag.jsonl').read_text(encoding='utf-8')
            self.assertNotIn('PRIVATE_',summary)
            self.assertNotIn(trace.run_id,summary)
            self.assertNotIn(str(root),summary)
            self.assertNotIn('PRIVATE_', (out/'omfang.json').read_text(encoding='utf-8'))
            self.assertEqual(len({json.loads(line)['run'] for line in summary.splitlines()}),1)
            explicit=export_summary(rows,root,raw_entry=error)
            raw=(explicit/'valgt-raalogg.txt').read_text(encoding='utf-8')
            self.assertIn('PRIVATE_OUTER',raw)
            self.assertEqual(json.loads(raw)['event_id'],error.event_id)

    def test_module_error_and_stderr_are_bounded(self):
        missing=ModuleNotFoundError('PRIVATE_MARKER',name='app.required_module')
        self.assertEqual(describe_error(exception_fields(missing)),
                         'ModuleNotFoundError, modul=app.required_module')
        tail=b'Traceback: PRIVATE_MARKER\nModuleNotFoundError: No module named \'app.required_module\'\n'
        self.assertEqual(stderr_detail(tail),'ModuleNotFoundError, modul=app.required_module')
        self.assertNotIn('PRIVATE_MARKER',stderr_detail(b'RuntimeError: PRIVATE_MARKER'))
        self.assertEqual(describe_error({'error_type':'PRIVATE / path','module':'C:/secret','errno':True}),'')
        self.assertEqual(stderr_detail(b'x'*9000),'Ingen identifiserbar unntakstype i stderr')


class HeadlessHandlerTests(unittest.TestCase):
    """Exercise the actual slot body, not a separate pretend implementation."""
    @classmethod
    def setUpClass(cls):
        tree=ast.parse((ROOT/'gui_qt/index_batch_v027_a54.py').read_text(encoding='utf-8'))
        owner=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='IndexBatchDialog')
        method=next(x for x in owner.body if isinstance(x,ast.FunctionDef) and x.name=='diagnostics')
        method.decorator_list=[]
        cls.module=ast.Module(body=[method],type_ignores=[])

    def setUp(self):
        self.folder=TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.journal=ContextJournal(self.folder.name)
        self.messages=NS(information=Mock(),warning=Mock())
        env={'__name__':'gui_qt.index_batch_v027_a54','__package__':'gui_qt','QMessageBox':self.messages}
        exec(compile(self.module,'index_batch_v027_a54.py','exec'),env)
        self.click=env['diagnostics']
        self.selection=JobSelection(Path(self.folder.name),'JOB-001','uid')
        self.approved=object()
        self.host=NS(window=NS(_a18_diagnostic=self.journal),worker=None,approved=self.approved,
            status=NS(setText=Mock()),table=NS(selectionModel=lambda:NS(selectedRows=lambda *_:[NS(row=lambda:0)])),
            jobs=(object(),),_selection_snapshot=Mock(return_value=self.selection),_receipt_history_dialog=Mock())
        self.idle=ModuleType('gui_qt.insight_preparation_v027_a52')
        self.idle._idle=Mock(return_value=True)
        self.gui=ModuleType('gui_qt.index_receipts_v030_a33')
        self.gui.read_dialog=Mock(return_value=(None,''))
        modules=patch.dict(sys.modules,{self.idle.__name__:self.idle,self.gui.__name__:self.gui})
        modules.start(); self.addCleanup(modules.stop)

    def rows(self):
        return collect(None,local=True,diagnostic_dir=self.folder.name)[0]

    def test_busy_worker_reports_blocked_no_read(self):
        self.host.worker=object()
        self.click(self.host)
        self.gui.read_dialog.assert_not_called()
        self.assertIn('sperret',self.host.status.setText.call_args.args[0])
        self.assertIn('blocked',{r.status for r in self.rows()})
        self.assertIs(self.host.approved,self.approved)

    def test_window_guard_reports_blocked_no_read(self):
        self.idle._idle.return_value=False
        self.click(self.host)
        self.gui.read_dialog.assert_not_called()
        self.assertIn('undervindu',self.host.status.setText.call_args.args[0])
        self.assertIn('blocked',{r.status for r in self.rows()})

    def test_missing_reader_import_warns_and_logs(self):
        original=builtins.__import__
        def importing(name,*args,**kwargs):
            if name=='index_receipts_v030_a33':
                raise ModuleNotFoundError('Synthetic missing module',name='gui_qt.index_receipts_v030_a33')
            return original(name,*args,**kwargs)
        with patch('builtins.__import__',side_effect=importing):
            self.click(self.host)
        self.messages.warning.assert_called_once()
        self.assertIn('ModuleNotFoundError',self.host.status.setText.call_args.args[0])
        self.assertTrue(any('import' in r.message and r.status=='error' for r in self.rows()))
        self.gui.read_dialog.assert_not_called()

    def test_start_exception_and_reader_failure_warn_and_log(self):
        for failure in (TypeError('Synthetic constructor failure'),None):
            self.gui.read_dialog.side_effect=failure
            self.gui.read_dialog.return_value=(None,'I/O-feil')
            self.messages.warning.reset_mock()
            self.click(self.host)
            self.messages.warning.assert_called_once()
            self.assertIn('Feil' if failure else 'I/O-feil',self.host.status.setText.call_args.args[0])
        rows=self.rows()
        self.assertEqual(sum(r.status=='error' for r in rows),2)
        failure=next(r for r in rows if r.technical.get('exception'))
        self.assertEqual(failure.technical['exception']['exceptions'][0]['message'],'Synthetic constructor failure')
        self.assertTrue(failure.technical['exception']['exceptions'][0]['frames'])
        self.assertIs(self.host.approved,self.approved)

    def test_multiple_rows_require_one_explicit_selection(self):
        self.host.jobs=('first','second')
        self.host.table.selectionModel=lambda:NS(selectedRows=lambda *_:[])
        self.click(self.host)
        self.gui.read_dialog.assert_not_called()
        self.host.table.selectionModel=lambda:NS(selectedRows=lambda *_:[NS(row=lambda:0),NS(row=lambda:1)])
        self.click(self.host)
        self.gui.read_dialog.assert_not_called()
        self.host.table.selectionModel=lambda:NS(selectedRows=lambda *_:[NS(row=lambda:1)])
        self.click(self.host)
        self.host._selection_snapshot.assert_called_once_with('second')
        self.gui.read_dialog.assert_called_once()
        self.assertIs(self.host.approved,self.approved)

    def test_failed_logging_keeps_constructor_exception(self):
        self.host.window._a18_diagnostic=NS(record=Mock(side_effect=OSError('log unavailable')))
        self.gui.read_dialog.side_effect=TypeError('Synthetic constructor fault')
        self.click(self.host)
        msg=self.messages.warning.call_args.args[2]
        self.assertIn('Synthetic constructor fault',msg)
        self.assertIn('Lokal applogg kunne ikke skrives',msg)
        self.assertIn('Forsøks-ID:',msg)

    def test_cancel_not_error_and_approval_retained(self):
        self.click(self.host)
        self.assertIn('avbrutt',self.host.status.setText.call_args.args[0])
        self.messages.warning.assert_not_called()
        self.assertIn('cancelled',{r.status for r in self.rows()})
        self.assertIs(self.host.approved,self.approved)


class ProcessLifecycleTests(unittest.TestCase):
    """Real process callback bodies evaluated with controlled signal order."""
    @classmethod
    def setUpClass(cls):
        tree=ast.parse((ROOT/'gui_qt/index_receipts_v030_a33.py').read_text(encoding='utf-8'))
        nodes=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='ReceiptReadDialog'
               or isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ERRORS' for t in x.targets)]
        class QDialog:
            def accept(self): self.accepted=True
            def reject(self): self.rejected=True
        class State(Enum):
            Starting=1
            NotRunning=2
        class Error(Enum):
            FailedToStart=1
        cls.state=State; cls.error=Error
        from app.index_activity_v030_a32 import PHASES
        env={'__name__':'gui_qt.index_receipts_v030_a33','QDialog':QDialog,
             'QProcess':NS(ProcessState=State,ProcessError=Error),'Slot':lambda *x:lambda f:f,
             'QTimer':NS(singleShot=lambda delay,owner,fn:fn()),'PHASES':PHASES,
             'describe_error':describe_error,'exception_fields':exception_fields}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'index_receipts_v030_a33.py','exec'),env)
        cls.dialog_type=env['ReceiptReadDialog']

    def test_failed_to_start_before_and_after_notrunning(self):
        for initial in (self.state.Starting,self.state.NotRunning):
            with self.subTest(initial=initial):
                d=self.dialog_type.__new__(self.dialog_type)
                d._complete=d.cancelled=d._failed_start=False
                d._error_code=d._detail=''
                d.trace=None; d.history=None
                d.activity=NS(record=NS(phase='receipt_start'),finish=Mock())
                d.process=NS(state=Mock(return_value=initial),errorString=lambda:'Synthetic executable missing')
                d._process_error(self.error.FailedToStart)
                self.assertEqual(d._complete,initial==self.state.NotRunning)
                d.process.state.return_value=self.state.NotRunning
                d._state_changed(self.state.NotRunning)
                self.assertTrue(d._complete)
                self.assertTrue(d.rejected)
                self.assertIn('Synthetic executable missing',d.error)
                d.activity.finish.assert_called_once_with('failed')


@unittest.skipUnless(importlib.util.find_spec("PySide6"),"native Qt required")
class NativeButtonTests(unittest.TestCase):
    def test_actual_click_success_failure_busy_and_local_log(self):
        from test_v030_a17_index_windows import A17NativeQt
        A17NativeQt.run_qt(self, '''
            import json
            from pathlib import Path
            from tempfile import TemporaryDirectory
            from types import SimpleNamespace as NS
            from unittest.mock import patch
            from PySide6.QtWidgets import QInputDialog,QMessageBox
            from app.context_log_v030_a18 import ContextJournal,collect
            from app.index_execution_v027_a55 import A270,A280
            from app.run_planning_v027_a58 import Target
            from gui_qt.index_batch_v027_a54 import IndexBatchDialog
            from gui_qt.index_receipts_v030_a33 import ReceiptReadDialog
            with TemporaryDirectory() as temp:
                base=Path(temp).resolve()
                work=base/'work'; folder=work/'noark5_evidence'/'insight_index_runs'
                folder.mkdir(parents=True)
                (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'uid',
                    'job':{'job_id':'JOB-001'}}),encoding='utf-8')
                (folder/'run.json').write_text(json.dumps({'format':'dwm.insight-index-run.v1',
                    'job_uid':'uid','operation_id':A270,'technical_diagnostics':{
                    'format':'dwm.index-technical-diagnostics.v1','rows':1}}),encoding='utf-8')
                v=NS(job_id='JOB-001',job_uid='uid',name='Synthetic',effective_work_operations=str(work))
                t=Target(v.job_id,v.job_uid,v.name,'source',str(work),'Ferdig',1,100.,(A270,))
                api=NS(workspace=lambda:NS(jobs=(v,)),planning_targets=lambda:('jobs.n5jobs',(t,)),settings={})
                main=QMainWindow(); main.api=api; main._a18_diagnostic=ContextJournal(base/'log')
                main.show()
                dialog=IndexBatchDialog(main,selected_ids=('JOB-001',))
                errors=[]
                def exercise():
                    try:
                        assert not dialog.has_selection()
                        dialog.table.selectRow(0)
                        with patch.object(QInputDialog,'getItem',return_value=('',False)) as choose, patch.object(QMessageBox,'warning') as warn:
                            QTest.mouseClick(dialog.diagnostic_btn,Qt.MouseButton.LeftButton)
                            assert choose.call_count==1,dialog.status.text()
                            assert not warn.called
                        assert active(main) is dialog
                        dialog.table.item(0,2).setCheckState(Qt.CheckState.Checked)
                        approved=((NS(metadata=False,documents=True,selection=NS(job_id=v.job_id)),NS(blocked=())),)
                        dialog.approved=approved
                        with patch.object(QInputDialog,'getItem',return_value=('',False)) as choose, patch.object(QMessageBox,'warning') as warn:
                            QTest.mouseClick(dialog.diagnostic_btn,Qt.MouseButton.LeftButton)
                            assert choose.call_count==1,dialog.status.text()
                            assert not warn.called
                            assert 'lest' in dialog.status.text()
                            assert dialog.approved is approved
                            assert dialog.start.isEnabled()
                        original=ReceiptReadDialog.start
                        def fail_start(self):
                            self.process.setProgram(str(base/'missing-executable'))
                            original(self)
                        with patch.object(ReceiptReadDialog,'start',fail_start), patch.object(QMessageBox,'warning') as warn:
                            QTest.mouseClick(dialog.diagnostic_btn,Qt.MouseButton.LeftButton)
                            assert warn.called
                            assert 'starte isolert' in dialog.status.text()
                        dialog.worker=object(); dialog._set_running(True)
                        assert dialog.diagnostic_btn.isEnabled()
                        QTest.mouseClick(dialog.diagnostic_btn,Qt.MouseButton.LeftButton)
                        assert 'sperret' in dialog.status.text()
                        dialog.worker=None; dialog._set_running(False)
                        assert dialog.approved is approved
                        # Existing child reservation redirects a click to
                        # the owned child rather than starting a second read.
                        child=QDialog(dialog)
                        from gui_qt import index_windows_v030_a17 as windows
                        def click_parent():
                            try:
                                with patch.object(windows,'bring_forward',wraps=windows.bring_forward) as brought:
                                    QTest.mouseClick(dialog.diagnostic_btn,Qt.MouseButton.LeftButton)
                                    assert brought.called
                                    assert brought.call_args.args[0] is child
                            except BaseException as exc: errors.append(__import__('traceback').format_exc())
                            finally: child.reject()
                        QTimer.singleShot(0,child,click_parent)
                        wait_dialog(child)
                        child.deleteLater()
                        with patch.object(api,'workspace',side_effect=AssertionError('Work lookup')):
                            QTest.mouseClick(dialog.app_log_btn,Qt.MouseButton.LeftButton)
                            log=main._a34_app_log
                            assert log.isVisible()
                            assert log.findChild(QTableWidget).rowCount()>=3
                            assert log._a34_operation_filter.text()=='INDEX_RECEIPTS'
                            log.close(); app.processEvents()
                        rows,_=collect(None,local=True,diagnostic_dir=base/'log')
                        assert any('clicked' in r.message for r in rows)
                        assert any(r.status=='error' for r in rows)
                        assert any(r.status=='blocked' for r in rows)
                    except BaseException as exc: errors.append(__import__('traceback').format_exc())
                    finally:
                        dialog.worker=None
                        dialog.reject()
                QTimer.singleShot(0,dialog,exercise)
                wait_dialog(dialog)
                assert not errors,errors
                assert active(main) is None
                dialog.deleteLater();app.processEvents()
        ''')


if __name__=='__main__':
    unittest.main()
