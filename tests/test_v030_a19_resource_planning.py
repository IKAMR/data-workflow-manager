"""A19 per-job/phase resource planning and safe independent afterwork."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

from app import resource_planning_v030_a19 as a
from app import resource_survey_v027_a59 as s
from app import run_planning_v027_a58 as p
from app import index_batch_v027_a54 as batch
from app import index_observation_v030_a19 as obs
from app.index_status_v027_a55 import Observation
from app.index_policy_v027_a54 import Limits, DEFAULT, BOUNDS
from app.insight_preparation_v027_a52 import JobSelection
if __package__:
    from .test_v027_a59_resource_survey import targets
else:
    from test_v027_a59_resource_survey import targets


class Resources(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.targets=targets(self.root)
        self.scope=s.Scope(str(self.root/'a.n5jobs'),self.targets,0,None,s.CONDITIONAL)
        self.plans={t.job_id:(p.A270,p.A280) for t in self.targets}
    def run_survey(self,**kwargs):
        return a.investigate(self.scope,self.targets,self.plans,**kwargs)
    def test_quick_never_scans_and_unknown_not_zero(self):
        with patch.object(p,'inspect_documents',side_effect=AssertionError('No quick scan')):
            r=self.run_survey(mode=a.QUICK)
        self.assertTrue(r.quick)
        inv={x.inventory.target.job_id:x.inventory for x in r.records}
        self.assertEqual(len(a.capacity(self.targets,self.plans,inv)[1]),len(self.targets))
        self.assertTrue(all(x.metadata_complete and not x.documents_complete for x in r.records))
    def test_mixed_jobs_and_per_phase_reuse(self):
        self.plans[self.targets[1].job_id]=(p.A270,)
        self.plans[self.targets[2].job_id]=()
        with patch.object(p,'inspect_documents',wraps=p.inspect_documents) as scan:
            r=self.run_survey()
            self.assertEqual(scan.call_count,1)
        self.assertTrue(r.records[0].documents_complete)
        self.assertFalse(r.records[1].documents_complete)
        self.scope=replace(self.scope,generation=20)
        self.plans[self.targets[1].job_id]=(p.A280,)
        with patch.object(p,'inspect_documents',wraps=p.inspect_documents) as scan:
            result=self.run_survey(cache=r.cache)
            self.assertEqual(scan.call_count,1)
            self.assertEqual(scan.call_args.args[0].target.job_id,self.targets[1].job_id)
        self.assertTrue(result.reused)
    def test_policy_changes_document_only(self):
        r=self.run_survey()
        self.scope=replace(self.scope,limits=replace(DEFAULT,file_bytes=2*1024*1024))
        with patch.object(p,'inspect_documents',wraps=p.inspect_documents) as scan, patch.object(p,'inspect_metadata',wraps=p.inspect_metadata) as xml:
            self.run_survey(cache=r.cache)
            self.assertEqual(scan.call_count,len(self.targets))
            self.assertEqual(xml.call_count,0)
    def test_changed_document_does_not_invalidate_other_job(self):
        r=self.run_survey()
        path=Path(self.targets[0].source)/'DOKUMENTER'/'sub'/'a.txt'
        path.write_bytes(b'changed contents')
        with patch.object(p,'inspect_documents',wraps=p.inspect_documents) as scan:
            self.run_survey(cache=r.cache)
            self.assertEqual(scan.call_count,1)
            self.assertEqual(scan.call_args.args[0].target.job_id,self.targets[0].job_id)
    def test_resume_frozen_plan_and_bound_estimate(self):
        t=replace(self.targets[0],operations=(a.A260,p.A270,p.A280),cursor=2)
        self.targets=(t,);self.scope=replace(self.scope,targets=self.targets)
        self.plans=a.selected_plans(self.targets,{t.job_id:t.operations},[t.job_id])
        self.assertEqual(self.plans[t.job_id],(p.A280,))
        with self.assertRaises(ValueError):a.remaining_plan(t,(p.A270,),True)
        expected=s.Record(p.Inventory(t,metadata_error='synthetic report checkpoint'))
        with patch.object(a,'_bound_inventory',return_value=expected) as bound:
            r=self.run_survey()
        self.assertEqual(r.records,(expected,))
        self.assertEqual(bound.call_args.args[1],(p.A280,))
        self.assertNotIn(a.key(t),r.cache)
    def test_cancel_preserves_completed_phase(self):
        stop=[False]
        def row(i):stop[0]=True
        r=self.run_survey(cancelled=lambda:stop[0],row_ready=row)
        self.assertTrue(r.cancelled)
        self.assertTrue(r.records[0].metadata_complete)
        self.assertFalse(any(x.documents_complete for x in r.records))


class BatchAndStatus(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.requests=tuple(batch.Request(JobSelection(self.root/f'w{i}',f'j{i}',f'uid{i}'),True,True) for i in range(3))
        for r in self.requests:r.selection.work.mkdir()
    def test_start_modes_preflight_order_and_blocked_job(self):
        for mode,expected in ((s.START_AUTO,['check j0','check j1','check j2','run j0','run j2']),
                              (s.START_DIRECT,['check j0','run j0','check j1','check j2','run j2'])):
            order=[];updates=[]
            def check(req,**kw):
                r=req[0];order.append('check '+r.selection.job_id)
                return ((r,NS(blocked=('disk',) if r.selection.job_id=='j1' else ())),)
            def run(approval,**kw):
                r,pf=approval[0];order.append('run '+r.selection.job_id)
                return ((r.selection.job_id,p.A270,True),(r.selection.job_id,p.A280,True))
            with patch.object(batch,'estimate_batch',side_effect=check),patch.object(batch,'run_logged_batch',side_effect=run):
                result=batch.run_requested(self.requests,mode=mode,on_status=lambda *args:updates.append(args))
            self.assertEqual(order,expected)
            self.assertEqual(sum(ok for _,_,ok in result),4)
            self.assertEqual(len(updates),2)
    def test_duplicate_work_refuses_both(self):
        rows=(self.requests[0],replace(self.requests[1],selection=replace(self.requests[1].selection,work=self.requests[0].selection.work)))
        with patch.object(batch,'run_logged_batch',side_effect=AssertionError('Must not write')):
            result=batch.run_requested(rows,mode=s.START_DIRECT)
        self.assertEqual(len(result),4);self.assertFalse(any(ok for _,_,ok in result))
    def test_status_durable_uid_path_policy_and_windows_cleanup(self):
        store=obs.Store(self.root/'status.sqlite')
        key=('uid-1','work-1')
        o=Observation('Behandlet','dekning','2026-12-12T01:00:00+00:00','abc','rev',obs.policy_key(None))
        store.remember(key,p.A280,o)
        store.remember(key,p.A280,replace(o,label='Pågår'))
        reopened=obs.Store(store.path).load()
        self.assertEqual(set(reopened),{(key,p.A280)})
        saved=reopened[key,p.A280]
        self.assertTrue(saved.historical)
        self.assertEqual(saved.report_sha256,'abc');self.assertEqual(saved.revision,'rev')
        self.assertIn('endret policy',obs.display(saved,obs.policy_key(replace(DEFAULT,timeout=60))))
        store.path.unlink() # explicit SQLite close also on Windows
    def test_all_limits_boundaries(self):
        for name,(low,high) in BOUNDS.items():
            for value in (low,high):self.assertEqual(getattr(Limits(**{name:value}),name),value)
            for value in (low-1,high+1):
                with self.assertRaises(ValueError):Limits(**{name:value})

    def test_restart_resumes_only_pending_document(self):
        import subprocess,sys
        source=self.root/'source';folder=source/'DOKUMENT';folder.mkdir(parents=True)
        for name in ('a.txt','b.txt'):(folder/name).write_bytes(b'example')
        # Two actual interpreter processes with separate SQLite connections.
        # Synthetic attestation and extractor isolate the checkpoint contract.
        code="""
from app import document_index_v027_a53 as docs
from app.index_preflight_v027_a54 import document_estimate
from types import SimpleNamespace as NS
from pathlib import Path
from hashlib import sha256
import sys
base=Path(sys.argv[1])
ctx=NS(work=base/'w0',source_root=base/'source',source_attested=True,
       source=NS(checked=lambda root:None),checked=lambda:None,job_uid='test',
       source_sha256='a'*64,report=NS(relative='r',digest='b'*64),index=NS(digest='c'*64))
plan=docs.make_plan(ctx)
seen=[]
def extract(ctx,entry,cancelled,heartbeat):
    seen.append(Path(entry.relative).name)
    return 'indexed','example',sha256(b'example').hexdigest(),''
if sys.argv[2]=='first':
    stop=[False]
    def progress(event):
        if event.get('done')==1:stop[0]=True
    state=docs.run(plan,extract=extract,cancelled=lambda:stop[0],progress=progress)
    assert state['state']=='paused' and state['pending']==1 and seen==['a.txt'],(state,seen)
else:
    before=docs.status(plan,deep=True)
    assert before['done']==1 and before['pending']==1,before
    state=docs.run(plan,extract=extract)
    assert state['state']=='finished' and state['indexed']==2 and seen==['b.txt'],(state,seen)
    assert document_estimate(plan.entries,state).seconds==(0,0)
    docs.run(plan,extract=extract)
    assert seen==['b.txt']
"""
        for phase in ('first','second'):
            result=subprocess.run([sys.executable,'-c',code,str(self.root),phase],
                                  cwd=Path(__file__).resolve().parents[1],capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))

    def test_no_execution_after_auto_cancel(self):
        cancelled=[False]
        def check(requests,**kwargs):
            cancelled[0]=True
            return ((requests[0],NS(blocked=())),)
        with patch.object(batch,'estimate_batch',side_effect=check),patch.object(batch,'run_logged_batch',side_effect=AssertionError('cancelled')):
            self.assertEqual(batch.run_requested(self.requests,mode=s.START_AUTO,cancelled=lambda:cancelled[0]),())

    def test_qt_afterwork_modes_and_single_confirmation(self):
        import importlib.util,os,subprocess,sys
        if not importlib.util.find_spec('PySide6'):self.skipTest('PySide6 kreves')
        code="""
from types import SimpleNamespace as NS
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QMainWindow
from PySide6.QtCore import QSettings,QTimer,Qt
from gui_qt import index_batch_v027_a54 as gui
from gui_qt import insight_preparation_v027_a52 as prepare
from gui_qt.index_windows_v030_a17 import wait_dialog
from app import resource_survey_v027_a59 as survey
import sys
app=QApplication([])
prefs=QSettings(sys.argv[1]+'/prefs.ini',QSettings.Format.IniFormat)
main=QMainWindow()
job=NS(job_id='JOB-001',name='Test',job_uid='uid-a',effective_work_operations=sys.argv[1])
main.api=NS(settings={},planning_targets=lambda:(None,()),workspace=lambda:NS(jobs=(job,)),
            job_details=lambda jid:NS(job=job))
errors=[]
for mode in (survey.START_AUTO,survey.START_DIRECT):
    calls=[]
    def execute(rows,**kwargs):
        calls.append((kwargs['mode'],rows[0].metadata,rows[0].documents))
        return (('JOB-001',gui.A270,True),)
    with patch.object(gui,'settings',return_value=prefs),patch.object(prepare,'_idle',return_value=True),patch.object(gui,'confirm',return_value=True) as confirm,patch.object(gui.batch,'run_requested',side_effect=execute):
        dialog=gui.IndexBatchDialog(main,('JOB-001',))
        def finish():
            if dialog.worker is not None:
                QTimer.singleShot(5,finish)
                return
            dialog.reject()
        def start():
            try:
                dialog.mode.setCurrentIndex(dialog.mode.findData(mode))
                assert not dialog.start.isEnabled()
                dialog.table.item(0,1).setCheckState(Qt.CheckState.Checked)
                assert dialog.start.isEnabled()
                dialog.start.click()
            except BaseException as exc:errors.append(repr(exc))
            QTimer.singleShot(10,finish)
        wait_dialog(dialog,started=start)
        assert not errors,errors
        assert calls==[(mode,True,False)],calls
        assert confirm.call_count==1
        assert '1 av 1' in dialog.status.text(),dialog.status.text()
"""
        result=subprocess.run([sys.executable,'-c',code,str(self.root)],cwd=Path(__file__).resolve().parents[1],
                              env=dict(os.environ,QT_QPA_PLATFORM='offscreen',XDG_CONFIG_HOME=str(self.root)),
                              capture_output=True,timeout=25)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))

    def test_recovery_keeps_space_conservative_and_time_unknown(self):
        from app.document_index_v027_a53 import Entry
        from app.index_preflight_v027_a54 import document_estimate
        estimate=document_estimate([Entry('DOKUMENT/a.txt',(320,))],{'state':'recovery','pending':None,'index_bytes':128})
        self.assertIsNone(estimate.seconds)
        self.assertGreater(estimate.extra_bytes[1],0)

    def test_measurement_and_receipt_are_bound_to_actual_run(self):
        import json
        from time import monotonic
        from noark5_workflow.operations.insight_indices_v027_a54 import _measure
        from app.index_execution_v027_a55 import attach_receipt
        from app.index_preflight_v027_a54 import Estimate
        selection=replace(self.requests[0].selection,report_relative='report.json', report_sha256='a'*64)
        (selection.work/'job.json').write_text(json.dumps(dict(file_type='dwm-work-job',job_uid=selection.job_uid,job=dict(job_id=selection.job_id))),encoding='utf-8')
        e=Estimate((2,4),(100,200),(30,60),10,'test')
        messages=[]
        ctx=NS(settings={},metadata={'run_id':'sample'},log=messages.append)
        data={'index_bytes':120,'relative':'test.sqlite','seconds':10,'body':'must not be stored'}
        _measure(ctx,NS(documents=e),data,monotonic(),documents=True,previous={'state':'paused','done':2,'index_bytes':90})
        result=NS(data=data,outputs=[],ok=True)
        attach_receipt(ctx,selection,p.A280,result)
        receipt=json.loads(Path(result.outputs[0]).read_text(encoding='utf-8'))
        self.assertEqual(receipt['result']['build_mode'],'continued')
        self.assertEqual(receipt['result']['actual_index_bytes'],120)
        self.assertEqual(receipt['result']['estimated_seconds'],[2,4])
        self.assertEqual(receipt['report_sha256'],selection.report_sha256)
        self.assertNotIn('body',receipt['result'])
        self.assertTrue(messages)

    def test_same_job_failure_skips_next_scope_and_continues_other_job(self):
        from app import index_execution_v027_a55 as engine
        calls=[];updates=[]
        def check(rows,**kwargs):
            r=rows[0]
            return ((r,NS(selection=r.selection,blocked=(),limits=None,document_status=None)),)
        def run(approved,operation,**kwargs):
            calls.append((approved.selection.job_id,operation))
            return NS(ok=approved.selection.job_id!='j0',message='test',
                      data=dict(state='finished',done=1,total=1,indexed=1,relative='index.sqlite'))
        with patch.object(batch,'estimate_batch',side_effect=check),patch.object(engine,'run_afterwork',side_effect=run):
            result=batch.run_requested(self.requests[:2],mode=s.START_DIRECT,on_status=lambda *args:updates.append(args))
        self.assertEqual(calls,[('j0',p.A270),('j1',p.A270),('j1',p.A280)])
        self.assertEqual([ok for _,_,ok in result],[False,False,True,True])
        self.assertTrue(any(j=='j0' and op==p.A280 and o.label=='Ikke kjørt' for j,op,o in updates))

    def test_status_observation_preserves_report_and_revisions(self):
        from app import index_status_v027_a55 as status
        selection=replace(self.requests[0].selection,report_sha256='f'*64)
        checked=NS(selection=selection,metadata=NS(extra_bytes=(0,0)),metadata_revision='metadata.sqlite',
                   document_status={'relative':'doc.sqlite','state':'finished','done':2,'total':2,'indexed':1},
                   blocked=(),limits=None)
        with patch.object(status.preflight,'format_estimate',return_value='estimate'):
            meta=status.observe(checked,p.A270);doc=status.observe(checked,p.A280)
        self.assertEqual(meta.revision,'metadata.sqlite')
        self.assertEqual(doc.revision,'doc.sqlite')
        self.assertEqual(doc.report_sha256,selection.report_sha256)
        self.assertIn('utelatelser',doc.label)
