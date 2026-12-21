"""A17 native Qt regression: exercise genuine event delivery and lifecycle."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class A17LayoutMath(unittest.TestCase):
    def test_flexible_only_receives_surplus(self):
        from gui_qt.window_layout_v030_a17 import distribute
        self.assertEqual(distribute([100, 40, 200], 500, 2), [100, 40, 360])
        self.assertEqual(distribute([100, 40, 200], 250, 2), [100, 40, 200])


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'native Qt required')
class A17NativeQt(unittest.TestCase):
    def run_qt(self, source):
        # Run separately from legacy tests that replace Qt with module doubles.
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', A17_PREFS=folder)
            code = '''
import os
from PySide6.QtCore import QSettings, QTimer, Qt, QThread
from PySide6.QtWidgets import QApplication, QDialog, QMainWindow, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout
from PySide6.QtTest import QTest
from gui_qt.index_windows_v030_a17 import active, allowed, wait_dialog, guard_main_class, open_dialog
app=QApplication([])
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,os.environ['A17_PREFS'])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
app.setQuitOnLastWindowClosed(False)
'''
            result = subprocess.run([sys.executable, '-c', code + textwrap.dedent(source)],
                                    cwd=ROOT, env=env, capture_output=True, text=True,
                                    timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_non_modal_main_and_single_nested_owner(self):
        self.run_qt('''
            class Main(QMainWindow):
                def __init__(self):
                    super().__init__()
                    self.api=object(); self.calls=0; self.views=0
                    self._active_id='job1'
                    self.button=QPushButton('Jobbvalg',self)
                    self.setCentralWidget(self.button)
                    self.button.clicked.connect(lambda: setattr(self,'views',self.views+1))
                def _new_job(self): self.calls += 1
                def _v022_register_current(self): self.calls += 1; return True
                def _v022_save_joblist_to_existing_file(self,**kw): self.calls+=1; return True
            Main=guard_main_class(Main)
            main=Main(); main.show()
            outer=QDialog(main)
            outer.window=main  # IndexBatchDialog uses this exact attribute contract.
            errors=[]
            def inside():
                try:
                    assert active(main) is outer
                    assert outer.windowModality()==Qt.WindowModality.NonModal
                    assert not outer.isModal()
                    QTest.mouseClick(main.button,Qt.MouseButton.LeftButton)
                    assert main.views==1
                    assert main._new_job() is False and main.calls==0
                    assert main._v022_register_current() is True
                    assert main._v022_save_joblist_to_existing_file(force=True) is True and main.calls==0
                    assert wait_dialog(QDialog(main))==QDialog.DialogCode.Rejected
                    child=QDialog(outer)
                    def inner():
                        try:
                            assert active(main) is child
                            assert not allowed(outer)
                            assert child.windowModality()==Qt.WindowModality.NonModal
                            QTest.mouseClick(main.button,Qt.MouseButton.LeftButton)
                            assert main.views==2
                            assert outer.close() is False
                        except BaseException as e: errors.append(repr(e))
                        finally: child.reject()
                    QTimer.singleShot(0,inner)
                    assert wait_dialog(child)==QDialog.DialogCode.Rejected
                    assert active(main) is outer
                except BaseException as e: errors.append(repr(e))
                finally: outer.accept()
            QTimer.singleShot(0,inside)
            assert wait_dialog(outer)==QDialog.DialogCode.Accepted
            assert active(main) is None
            main._new_job(); assert main.calls==1
            assert not errors, errors
        ''')

    def test_restore_width_and_local_date(self):
        self.run_qt('''
            from gui_qt.window_layout_v030_a17 import fit_table, fit_window
            main=QMainWindow(); main.show()
            def make():
                d=QDialog(main)
                fit_window(d,'native-test',width=700,height=300)
                l=QVBoxLayout(d); t=QTableWidget(1,3,d); l.addWidget(t)
                t.setHorizontalHeaderLabels(['Dato (lokal)','Filer','Målmappe'])
                for i,v in enumerate(['2026-12-11 12:49:01','3696','C:/very/long/path/with/a/folder']):
                    t.setItem(0,i,QTableWidgetItem(v))
                f=fit_table(t,'native-test',flexible=2,compact=(0,1),numeric=(1,))
                d.show(); app.processEvents(); f.apply()
                return d,t,f
            d,t,f=make()
            assert t.columnWidth(0)>=t.fontMetrics().horizontalAdvance(t.item(0,0).text())
            assert t.columnWidth(1)<t.columnWidth(2)
            assert t.item(0,1).textAlignment() & Qt.AlignmentFlag.AlignRight
            assert t.item(0,2).toolTip()==t.item(0,2).text()
            t.setColumnWidth(0,220)
            d.resize(600,300); app.processEvents()
            assert t.columnWidth(0)==220
            d.reject()
            d2,t2,f2=make()
            assert t2.columnWidth(0)==220
            f2.reset(); assert not f2.manual
            d2.reject()
        ''')

    def test_index_wait_dialog_cooperative_cancel(self):
        self.run_qt(''' 
            from gui_qt.portable_insight_v027_a52 import WaitDialog
            main=QMainWindow(); main.show()
            def task(cancelled,progress):
                while not cancelled(): QThread.msleep(2)
                return 'ended'
            dialog=WaitDialog(main,'Index progress',task)
            QTimer.singleShot(20,dialog.close)
            assert wait_dialog(dialog,started=dialog.worker.start)==QDialog.DialogCode.Rejected
            assert dialog.cancelled and dialog._done and not dialog.worker.isRunning()
            assert active(main) is None
            good=WaitDialog(main,'Index complete',lambda c,p: 42)
            assert wait_dialog(good,started=good.worker.start)==QDialog.DialogCode.Accepted
            assert good.result_value==42 and active(main) is None
        ''')

    def test_detail_dialog_close_and_escape_with_worker(self):
        self.run_qt('''
            from pathlib import Path
            import tempfile
            from unittest.mock import patch
            from app import detail_viewer_v027_a48 as data
            from gui_qt.detail_viewer_v027_a48 import DetailDialog
            assert DetailDialog.done is QDialog.done
            main=QMainWindow(); main.show()
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'log.txt'; path.write_text('one\\ntwo\\n',encoding='utf-8')
                ref=data.work_ref(path.parent,path.name)
                for action in ('reject','close','escape','done'):
                    def prepare(*a, cancelled, progress, **kw):
                        for _ in range(100):
                            if cancelled():return None
                            QThread.msleep(1)
                        return None
                    with patch.object(data,'prepare',prepare):
                        dialog=DetailDialog(ref,main)
                        if action=='done':
                            # Qt done must retain its native signature; don't
                            # force a programmatic close on a running worker.
                            def finish_test():
                                if dialog.worker is not None:
                                    QTimer.singleShot(5,finish_test); return
                                dialog.done(QDialog.DialogCode.Rejected)
                            QTimer.singleShot(5,finish_test)
                        elif action=='close': QTimer.singleShot(10,dialog.close)
                        elif action=='escape': QTimer.singleShot(10,lambda: QTest.keyClick(dialog,Qt.Key.Key_Escape))
                        else: QTimer.singleShot(10,dialog.reject)
                        assert wait_dialog(dialog)==QDialog.DialogCode.Rejected
                        assert dialog.worker is None
        ''')

    def test_queued_fit_after_replaced_header_and_repeated_destruction(self):
        self.run_qt("""
            from PySide6.QtWidgets import QHeaderView
            from gui_qt.window_layout_v030_a17 import fit_table
            from shiboken6 import delete
            import sys
            main=QMainWindow(); main.show()
            errors=[]
            sys.excepthook=lambda *args: errors.append(''.join(__import__('traceback').format_exception(*args)))
            for i in range(12):
                dialog=QDialog(main)
                table=QTableWidget(1,2,dialog)
                table.setHorizontalHeaderLabels(['A','B'])
                fit=fit_table(table,'a31-header')
                fit.queue()
                table.setHorizontalHeader(QHeaderView(Qt.Orientation.Horizontal,table))
                app.processEvents()
                fit.apply()
                current=fit_table(table,'a31-header')
                current.apply()
                current.queue()
                delete(dialog)
                app.processEvents()
            assert not errors,errors
        """)

    def test_destroyed_dialog_releases_reservation(self):
        self.run_qt("""
            main=QMainWindow(); main.api=object()
            dialog=QDialog(main)
            QTimer.singleShot(0,dialog.deleteLater)
            assert wait_dialog(dialog)==QDialog.DialogCode.Rejected
            assert active(main) is None
            again=QDialog(main)
            QTimer.singleShot(0,again.accept)
            assert wait_dialog(again)==QDialog.DialogCode.Accepted
            assert active(main) is None
        """)

    def test_status_open_close_during_read_and_reopen(self):
        self.run_qt("""
            from types import SimpleNamespace as NS
            from unittest.mock import patch
            from app.index_session_v030_a31 import changes
            from app.run_planning_v027_a58 import Target
            from gui_qt import index_batch_v027_a54 as batch
            from gui_qt import insight_preparation_v027_a52 as prepare
            from app.insight_preparation_v027_a52 import JobSelection
            from pathlib import Path
            import sys
            main=QMainWindow()
            job=NS(job_id='JOB-001',job_uid='uid-a',name='Test',
                   effective_work_operations=os.environ['A17_PREFS'])
            target=Target(job.job_id,job.job_uid,job.name,'Source',job.effective_work_operations,
                          'Ferdig',1,100,(batch.A270,))
            main.api=NS(settings={},planning_targets=lambda:(None,(target,)),
                        workspace=lambda:NS(jobs=(job,)),_a59_generation=0)
            selection=JobSelection(Path(job.effective_work_operations),job.job_id,job.job_uid)
            errors=[]; calls=[]
            sys.excepthook=lambda *args: errors.append(''.join(__import__('traceback').format_exception(*args)))
            def read(selections,**kw):
                calls.append('read')
                while len(calls)==1 and not kw['cancelled'](): __import__('time').sleep(.002)
                return ((job.job_id,{batch.A270:batch.status_data.Observation('Tilgjengelig','test','2026-01-01T00:00:00+00:00')},'historikk'),)
            with patch.object(prepare,'_idle',return_value=True),patch.object(batch.IndexBatchDialog,'_selection_snapshot',return_value=selection),patch.object(batch.status_data,'inspect_all',side_effect=read):
                first=batch.IndexBatchDialog(main,(job.job_id,))
                assert not first.has_selection()
                def start():
                    first.refresh_all()
                    QTimer.singleShot(20,first.close)
                assert wait_dialog(first,started=start)==QDialog.DialogCode.Rejected
                assert first.worker is None and active(main) is None
                first.deleteLater()
                app.processEvents()
                second=batch.IndexBatchDialog(main,(job.job_id,))
                def finished():
                    if second.worker is not None:
                        QTimer.singleShot(5,finished)
                    else:
                        second.reject()
                def start2():
                    second.refresh_all()
                    main.api._a59_generation+=1
                    QTimer.singleShot(5,finished)
                wait_dialog(second,started=start2)
                assert 'Indeksstatus lest nå' in second.status.text()
                assert not second.has_selection()
                assert second.table.item(0,3).text()=='Tilgjengelig'
                assert not errors,errors
                assert calls==['read','read']
        """)


if __name__ == '__main__':
    unittest.main()
