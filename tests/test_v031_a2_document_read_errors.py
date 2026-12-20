"""A280 access failure isolation and permanent Basic job-list entry point."""
from contextlib import closing
import errno
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import document_index_v027_a53 as docs
from app import document_coverage_v030_a20 as coverage
from app import index_status_v027_a55 as index_status
from app.index_execution_v027_a55 import A280
from app.progress_v027_a64 import DocumentProgressReporter,parse_count
from test_v027_a52_portable_insight import Fixture,inventory


class ReadFailureTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.f=Fixture(temp.name); self.ctx=self.f.open(with_source=True)
        self.plan=docs.make_plan(self.ctx)
        self.source_before=inventory(self.f.source)
        self.calls=[]; self.notices=[]

    def tearDown(self):
        self.assertEqual(inventory(self.f.source),self.source_before)

    def fake(self,ctx,entry,cancelled,heartbeat):
        self.calls.append(entry.relative)
        return 'indexed','synthetic text',sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(),''

    def run_open_failure(self,targets,*,remaining=None,io_errno=errno.EACCES,**kwargs):
        orig=Path.open
        failures=[]
        def open_file(path,*args,**kw):
            if path in targets and args and args[0]=='rb' and (remaining is None or len(failures)<remaining):
                failures.append(path)
                raise OSError(io_errno,'Synthetic access error',str(path))
            return orig(path,*args,**kw)
        with patch.object(Path,'open',open_file):
            result=docs.run(self.plan,**kwargs)
        return result,failures

    def test_persistent_pdf_permission_error_and_explicit_retry(self):
        result,failures=self.run_open_failure({self.f.bad},progress=self.notices.append)
        self.assertEqual(len(failures),3)
        self.assertEqual(result['state'],'finished')
        self.assertEqual(result['pending'],0)
        self.assertGreater(result['indexed'],0)
        row=next(r for r in docs.file_page(self.plan,state='error')['rows'] if r['relative'].endswith('/bad.pdf'))
        self.assertEqual(row['sha256'],'')
        self.assertEqual(row['chars'],0)
        record=json.loads(row['detail'][len(docs.READ_ERROR_PREFIX):])
        self.assertEqual((record['phase'],record['errno'],record['attempts']),('open',errno.EACCES,3))
        self.assertEqual(len(coverage.retry_history(self.plan,row['id'])),3)
        self.assertEqual(result['read_bytes'],sum(r['size'] for r in docs.file_page(self.plan)['rows'] if r['sha256']))
        self.assertEqual(docs.status(self.plan,deep=True)['done'],result['done'])
        self.assertIn('med fil-/ekstraksjonsfeil',index_status.describe(SimpleNamespace(document_status=result),A280))
        self.assertTrue(coverage.can_retry(row['status'],row['sha256'],row['detail']))
        self.assertEqual(coverage.queue_retry(self.plan,[row['id']]),1)
        retry=docs.run(self.plan,extract=self.fake)
        self.assertEqual(self.calls,[row['relative']])
        self.assertEqual(retry['indexed'],result['indexed']+1)
        self.assertEqual(retry['counts']['error'],result['counts']['error']-1)
        self.assertEqual(retry['read_bytes'],result['read_bytes']+row['size'])
        self.assertEqual(docs.search(self.plan,'synthetic')['total'],1)
        self.assertEqual(len(coverage.retry_history(self.plan,row['id'])),4)
        self.assertEqual(docs.status(self.plan,deep=True)['pending'],0)

    def test_transient_read_and_open_failure(self):
        orig=Path.open; failures=[]
        class BrokenRead(io.BytesIO):
            def read(self,*args):
                raise PermissionError(errno.EACCES,'Synthetic read error')
        def open_file(path,*args,**kw):
            if path==self.f.text and args and args[0]=='rb' and len(failures)<2:
                failures.append(path)
                if len(failures)==1: raise PermissionError(errno.EACCES,'Synthetic open error')
                return BrokenRead(b'')
            return orig(path,*args,**kw)
        with patch.object(Path,'open',open_file):
            result=docs.run(self.plan)
        row=next(r for r in docs.file_page(self.plan)['rows'] if r['relative'].endswith('/tekst.txt'))
        self.assertEqual(row['status'],'indexed')
        self.assertEqual(row['sha256'],sha256(self.f.text.read_bytes()).hexdigest())
        self.assertEqual(len(coverage.retry_history(self.plan,row['id'])),2)
        self.assertEqual(docs.search(self.plan,'Dokumenttekst')['total'],1)
        self.assertEqual(result['pending'],0)

    def test_cancel_retry_and_resume_same_revision(self):
        stop=[False]
        def progress(s):
            if s.get('read_retry'): stop[0]=True
        result,failures=self.run_open_failure({self.f.bad},cancelled=lambda:stop[0],progress=progress)
        self.assertEqual(result['state'],'paused')
        self.assertEqual(len(failures),1)
        self.assertFalse(result['counts'].get('error',0))
        reopened=docs.make_plan(self.f.open(with_source=True))
        self.assertEqual(reopened.relative,self.plan.relative)
        pending=docs.file_page(reopened,state='pending')['rows']
        self.assertTrue(any(r['relative'].endswith('/bad.pdf') for r in pending))
        result=docs.run(reopened,extract=self.fake)
        self.assertEqual(result['state'],'finished')
        self.assertEqual(len(self.calls),len(set(self.calls)))
        self.assertEqual(len(self.calls),len(pending))

    def test_consecutive_failure_guard_survives_restart(self):
        targets={self.f.bad,self.f.pdf,self.f.text}
        with self.assertRaisesRegex(docs.IndexError,'Gjentatte dokumentlesefeil'):
            self.run_open_failure(targets)
        stopped=docs.status(self.plan,deep=True)
        self.assertEqual(stopped['state'],'failed')
        self.assertEqual(stopped['counts']['error'],2)
        self.assertGreater(stopped['pending'],0)
        with self.assertRaisesRegex(docs.IndexError,'Gjentatte dokumentlesefeil'):
            self.run_open_failure(targets)
        self.assertEqual(docs.status(self.plan,deep=True)['done'],stopped['done'])
        self.assertEqual(docs.run(self.plan,extract=self.fake)['state'],'finished')

    def test_source_device_error_not_classified(self):
        with self.assertRaises(OSError):
            self.run_open_failure({self.f.bad},io_errno=errno.ENODEV)
        state=docs.status(self.plan,deep=True)
        self.assertEqual(state['state'],'failed')
        self.assertFalse(state['counts'].get('error',0))
        self.assertGreater(state['pending'],0)

    def test_parent_access_failure_stops(self):
        with patch.object(docs,'_verify_read_failure',side_effect=PermissionError(errno.EACCES,'Source directory')):
            with self.assertRaises(PermissionError):
                self.run_open_failure({self.f.bad})
        state=docs.status(self.plan,deep=True)
        self.assertEqual(state['state'],'failed')
        self.assertFalse(state['counts'].get('error',0))

    def test_temporary_output_permission_or_full_disk_is_not_source_error(self):
        orig=Path.open
        for code in (errno.EACCES,errno.ENOSPC):
            def open_file(path,*args,**kw):
                if args and args[0]=='xb' and path.name=='document.pdf':
                    raise OSError(code,'Synthetic temporary write failure')
                return orig(path,*args,**kw)
            with patch.object(Path,'open',open_file):
                with self.assertRaises(OSError): docs.run(self.plan)
            state=docs.status(self.plan,deep=True)
            self.assertEqual(state['state'],'failed')
            self.assertFalse(state['counts'].get('error',0))

    def test_sqlite_failure_does_not_commit_file_or_error_attempts(self):
        path=docs._path(self.plan,create=True); docs._create(self.plan,path,None)
        with closing(sqlite3.connect(path)) as conn:
            with conn:
                conn.execute("CREATE TRIGGER injected_failure BEFORE UPDATE ON files BEGIN SELECT RAISE(ABORT,'synthetic write failure'); END")
        before=docs.status(self.plan,deep=True)
        with self.assertRaises(sqlite3.Error):
            self.run_open_failure({self.f.bad})
        after=docs.status(self.plan,deep=True)
        self.assertEqual(after['done'],before['done'])
        self.assertEqual(after['read_bytes'],before['read_bytes'])
        self.assertEqual(after['state'],'failed')
        self.assertFalse(after['counts'].get('error',0))
        row=next(r for r in docs.file_page(self.plan)['rows'] if r['relative'].endswith('/bad.pdf'))
        self.assertFalse(coverage.retry_history(self.plan,row['id']))

    def test_count_and_retry_logging(self):
        logs=[]; messages=[]
        r=DocumentProgressReporter(lambda _,message:messages.append(message),logs.append)
        r.report(dict(done=4,total=10,indexed=3,pending=6,counts={'error':1},read_retry=2))
        c=parse_count(messages[-1]); self.assertEqual((c.done,c.indexed,c.errors),(4,3,1))
        self.assertIn('6 gjenstående',messages[-1])
        self.assertTrue(any('forsøk 2' in s for s in logs))
        self.assertEqual(r.last_status['pending'],6)


class BasicOpenJoblistTests(unittest.TestCase):
    def test_real_qt_header_button_all_steps(self):
        try:
            from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QGroupBox
        except ImportError:
            self.skipTest('PySide6 ikke installert')
        if os.name!='nt' and not os.environ.get('DISPLAY'):
            os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from gui_qt.basic_main_v0113_a2 import DwmMainWindow
        app=QApplication.instance() or QApplication([])
        class Harness(QWidget):
            _a3_install_new_control=DwmMainWindow._a3_install_new_control
            _a2_set_step=DwmMainWindow._a2_set_step
            def _a2_choose_joblist(self): self.clicks+=1
            def _a3_new_control(self): pass
            def _a2_refresh_overview(self): pass
        w=Harness(); w.clicks=0; layout=QVBoxLayout(w)
        header=QHBoxLayout();layout.addLayout(header)
        w.basic_advanced_button=QPushButton('Avansert',w);header.addWidget(w.basic_advanced_button)
        w._a2_step_groups={key:QGroupBox(key,w) for key in ('source','work','run')}
        for g in w._a2_step_groups.values(): g.setLayout(QVBoxLayout());layout.addWidget(g)
        w._a2_overview_page=QWidget(w);layout.addWidget(w._a2_overview_page)
        w._a2_step_buttons={key:QPushButton(key,w) for key in ('source','work','run','overview')}
        w._a3_install_new_control();w.show();app.processEvents()
        try:
            for step in w._a2_step_buttons:
                w._a2_set_step(step);app.processEvents()
                self.assertTrue(w.basic_open_joblist_button.isVisible(),step)
                w.basic_open_joblist_button.click()
            self.assertEqual(w.clicks,4)
            self.assertLess(header.indexOf(w.basic_open_joblist_button),header.indexOf(w.basic_new_control_button))
            self.assertEqual(w.basic_open_joblist_button.text(),'Åpne jobbliste…')
        finally:w.close()


if __name__=='__main__': unittest.main()
