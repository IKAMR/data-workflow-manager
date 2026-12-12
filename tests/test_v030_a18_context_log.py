"""Context correlation, no-Work diagnostics and conservative recovery."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.context_log_v030_a18 import (
    ContextEntry, ContextJournal, collect, export_summary, filter_entries,
    historical_retry_args, preview,
)
from app.run_log_history_v018_a8 import RunLogStore
from app.run_request_audit_v018_a9 import RunRequestAudit
from noark5_workflow.core.job import JobBatch
from noark5_workflow.core.job_store import (
    JobListFormatError, load_job_list, recover_job_list, recovery_candidates,
    save_job_list,
)


class TestContextLog(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.diag = self.root/'local'
        self.work = self.root/'work'
        self.work.mkdir()
        self.joblist = self.root/'list.n5jobs'
        self.jobs = [
            SimpleNamespace(job_id='JOB-001', name='One', job_uid='uid-1', effective_work_operations=str(self.work)),
            SimpleNamespace(job_id='JOB-002', name='Two', job_uid='uid-2', effective_work_operations=None),
        ]
        self.api = SimpleNamespace(
            workspace=lambda: SimpleNamespace(job_list_path=str(self.joblist),jobs=self.jobs),
            _require_job=lambda jid:next(j for j in self.jobs if j.job_id==jid),
            run_log_history=lambda jid:RunLogStore(self.work,jid).list_runs(),
            operation_history=lambda jid,limit:(),
        )

    def test_early_failure_and_reused_job_id(self):
        journal = ContextJournal(self.diag)
        journal.record('early.error',job_uid='uid-2',job_id='JOB-001',status='error')
        journal.record('other.error',job_uid='other-uid',job_id='JOB-002',status='error')
        journal.record('startup.exception',status='error')
        audit = RunRequestAudit(self.diag/'run_requests.jsonl')
        audit.record('legacy',job_id='JOB-001',joblist=str(self.joblist))
        rows, _ = collect(self.api,job_id='JOB-002',diagnostic_dir=self.diag)
        self.assertEqual([r.message for r in rows], ['early.error'])
        self.assertEqual(rows[0].job_id,'JOB-002')
        self.assertEqual(journal.errors,3)
        rows, _ = collect(self.api,local=True,diagnostic_dir=self.diag)
        self.assertEqual(len(rows),4)
        self.assertEqual(len({r.event_id for r in rows}),4)

    def test_current_and_wrong_uid_run_metadata_and_operation_link(self):
        store = RunLogStore(self.work,'JOB-001')
        wrong=store.begin(job_name='wrong',job_uid='uid-other')
        wrong.append('Other job data')
        wrong.finish('finished')
        writer = store.begin(job_name='One',job_uid='uid-1')
        writer.append('Actual run')
        run = writer.run_id
        writer.finish('finished')
        # Explicit operation execution, not a fabricated workflow cursor.
        self.api.operation_history = lambda jid,limit: (
            SimpleNamespace(job_uid='uid-1',event_id='e1',recorded_at='2026-12-12T00:00:00+00:00',
                            run_id=run,operation_id='A140',execution_status='finished',message='Done'),
        )
        rows, _ = collect(self.api,job_id='JOB-001',diagnostic_dir=self.diag)
        self.assertEqual(len(rows),2)
        detail, = filter_entries(rows,run_id=run,operation_id='A140')
        self.assertIn('Actual run',preview(detail))
        self.assertIn('hele kjøringen',detail.identity)

    def test_copy_ledgers_deduplicate_partial_and_validate_summary(self):
        out = self.root/'out'/'DWM-filutvalg-test'
        out.mkdir(parents=True)
        (out/'sammendrag.json').write_text(json.dumps(dict(work_job_uid='uid-1',
            source_run_raw_sha256='sha')),encoding='utf-8')
        log = out.parent/(out.name+'-kopilogg.jsonl')
        log.write_text('copy error',encoding='utf-8')
        folder=self.work/'noark5_evidence';folder.mkdir()
        with sqlite3.connect(folder/'document_copy_history_v027_a7.sqlite') as conn:
            conn.execute('CREATE TABLE exports (job_uid,output_path,recorded_utc,run_sha,file_count,id,layout,part_id)')
            conn.execute('INSERT INTO exports VALUES (?,?,?,?,?,?,?,?)',('uid-1',str(out),'2026-12-11','sha',2,'id','puid',''))
        conn.close()
        with sqlite3.connect(folder/'document_copy_attempts_v030_a16.sqlite') as conn:
            conn.execute('CREATE TABLE copy_attempts (job_uid,output,date,run_sha,details)')
            conn.execute('INSERT INTO copy_attempts VALUES (?,?,?,?,?)',('uid-1',str(out),'2026-12-12','sha',json.dumps(dict(status='partial',files_copied=2,files_requested=3,files_failed=1))))
        conn.close()
        rows,_=collect(self.api,job_id='JOB-001',diagnostic_dir=self.diag)
        row,=rows
        self.assertEqual(row.status,'partial')
        self.assertEqual(preview(row),'copy error')
        (out/'sammendrag.json').write_text('{"work_job_uid":"other"}',encoding='utf-8')
        row,=collect(self.api,job_id='JOB-001',diagnostic_dir=self.diag)[0]
        self.assertEqual(row.detail_path,'')

    def test_export_protects_roots_and_never_overwrites(self):
        row=ContextEntry('2026-12-12','Deljobb','e1',job_uid='uid-1')
        with self.assertRaises(ValueError):
            export_summary((row,),self.work,protected=(self.work,))
        target=export_summary((row,),self.root,protected=(self.work,),context='one')
        other=export_summary((row,),self.root)
        self.assertNotEqual(target,other)
        self.assertEqual(json.loads((target/'sammendrag.jsonl').read_text(encoding='utf-8'))['job_uid'],'uid-1')

    def test_historical_retry_exact_scope(self):
        output=self.root/'copy';output.mkdir()
        (output/'kopifeil.jsonl').write_text('failed\n',encoding='utf-8')
        meta=dict(job_uid='uid-1',run_id='run',run_raw_sha256='sha')
        (output/'sammendrag.json').write_text(json.dumps(dict(
            model_id='dwm.noark5.document-copy.v027-a6',work_job_uid='uid-1',
            source_run_id='run',source_run_raw_sha256='sha',files_failed=1,
            selected_puids=['UNKNOWN'],layout='puid',archive_part_id='',status='partial')),encoding='utf-8')
        record=dict(output=str(output),failed=1,status='partial',layout='puid',part_id='')
        args=historical_retry_args(record,meta)
        self.assertEqual(args['retry_from'],str(output))
        self.assertEqual(args['selected_puids'],('UNKNOWN',))
        with self.assertRaises(ValueError):
            historical_retry_args(record,dict(meta,job_uid='other'))

    def test_rotation_and_logging_failure(self):
        journal=ContextJournal(self.diag)
        with patch('app.context_log_v030_a18.DIAGNOSTIC_BYTES',100), patch('app.context_log_v030_a18.DIAGNOSTIC_FILES',2):
            for _ in range(5):
                self.assertTrue(journal.record('error',status='error'))
            self.assertEqual(len(list(self.diag.glob('context-*.jsonl'))),2)
        not_folder=self.root/'file';not_folder.write_text('file')
        self.assertFalse(ContextJournal(not_folder).record('error',status='error'))


class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'job.n5jobs'
        self.batch=JobBatch(); self.batch.new_job(name='Test')
        save_job_list(self.path,self.batch)
        self.original=self.path.read_bytes()

    def test_fsync_failure_preserves_old_list(self):
        legacy=self.path.with_name(self.path.name+'.tmp')
        legacy.write_bytes(self.original)
        with patch('noark5_workflow.core.job_store.os.fsync',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                save_job_list(self.path,self.batch)
        self.assertEqual(self.path.read_bytes(),self.original)
        self.assertEqual(legacy.read_bytes(),self.original)
        self.assertEqual(list(self.path.parent.glob('.job.n5jobs.*.tmp')),[])

    def test_concurrent_change_refused(self):
        def change(_fd):
            self.path.write_text('changed by other process',encoding='utf-8')
        with patch('noark5_workflow.core.job_store.os.fsync',side_effect=change):
            with self.assertRaises(JobListFormatError):
                save_job_list(self.path,self.batch)
        self.assertEqual(self.path.read_text(encoding='utf-8'),'changed by other process')

    def test_recovery_only_distinct_copy(self):
        candidate=self.path.with_name('.job.n5jobs.crash.tmp')
        candidate.write_bytes(self.original)
        bad=self.path.with_name('.job.n5jobs.invalid.tmp');bad.write_text('{')
        self.assertEqual(recovery_candidates(self.path),(candidate,))
        output=recover_job_list(self.path,candidate)
        self.assertNotEqual(output,self.path)
        self.assertEqual(output.read_bytes(),self.original)
        self.assertEqual(candidate.read_bytes(),self.original)
        self.assertEqual(self.path.read_bytes(),self.original)
        self.assertEqual(len(load_job_list(output).batch.jobs()),1)


@unittest.skipUnless(importlib.util.find_spec('PySide6'),'native Qt required')
class TestContextWindow(unittest.TestCase):
    def test_real_qt_nonmodal_scope(self):
        source = """
from types import SimpleNamespace as S
from PySide6.QtWidgets import QApplication,QMainWindow,QTableWidget
from PySide6.QtCore import Qt
from app.context_log_v030_a18 import ContextJournal
from gui_qt.context_log_v030_a18 import open_context_log
import tempfile
app=QApplication([])
window=QMainWindow()
with tempfile.TemporaryDirectory() as folder:
    window._a18_diagnostic=ContextJournal(folder)
    window._a18_diagnostic.record('early.error',job_uid='uid',job_id='JOB-001',status='error')
    job=S(job_id='JOB-001',job_uid='uid',name='One',effective_work_operations=None)
    api=S(workspace=lambda:S(job_list_path=None,jobs=[job]),_require_job=lambda jid:job)
    dialog=open_context_log(window,api,initial_job='JOB-001')
    app.processEvents()
    assert dialog.windowModality()==Qt.WindowModality.NonModal
    assert dialog.findChild(QTableWidget).rowCount()==1
    dialog.close()
"""
        result=subprocess.run([sys.executable,'-c',source],
            cwd=Path(__file__).resolve().parents[1],env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),
            capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
