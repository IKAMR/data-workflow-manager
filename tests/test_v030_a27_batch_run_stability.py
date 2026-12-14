from __future__ import annotations
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as N
import unittest
from uuid import uuid4

from app.noark5_batch_discovery_v027_a11 import discover, plan_work
from app.batch_work_v030_a27 import inspect_work, next_work, register_choice
from gui_qt.run_buttons_v030_a27 import batch_visibility, set_visible, primary_allowed
from noark5_workflow.core.job import Job, JobStatus
from noark5_workflow.core.work_job_store import WorkJobStore
from app.resource_host_v030_a27 import observe, format_observation


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name, relative in [('1525_004', 'content/sip/content'),
                               ('1525_005', 'content/_work'),
                               ('1525_006', 'content/sip/content')]:
            source = self.root/name/relative
            (source/'DOKUMENT').mkdir(parents=True)
            (source/'arkivstruktur.xml').write_text('<arkiv/>', encoding='utf-8')
        self.candidates = discover(self.root, layout_id='ikamr_standard')

    def test_independent_next_work_and_alternative_source(self):
        self.assertEqual(len(self.candidates), 3)
        a,b,c = self.candidates
        for row in (b,c):
            target = plan_work(row)
            target.mkdir(parents=True)
            (target/'result').write_text('preserve')
        self.assertEqual([next_work(row, plan_work(row)).path.name for row in (a,b,c)],
                         ['a01','a02','a02'])
        self.assertFalse(plan_work(a).exists())
        self.assertFalse((plan_work(b).parent/'a02').exists())
        self.assertEqual((plan_work(b)/'result').read_text(), 'preserve')

    def test_legacy_work_not_discovered(self):
        p=self.root/'1525_004'/'repository_operations'/'dwm'/'a01'
        (p/'DOKUMENT').mkdir(parents=True)
        (p/'arkivstruktur.xml').write_text('<arkiv/>')
        self.assertEqual(len(discover(self.root, layout_id='ikamr_standard')), 3)

    def test_recovery_explicit_uid_and_source_no_mutation(self):
        candidate = self.candidates[1]
        target = plan_work(candidate)
        target.mkdir(parents=True)
        job = Job(job_id='JOB-007', name='Tidligere LABEL',
                  profile_id='noark5', source_extraction=candidate.source,
                  work_operations=target, status=JobStatus.FAILED,
                  workflow_ids=['x','y'], next_operation_index=1)
        WorkJobStore(target).write(job)
        before = {p.name:p.read_bytes() for p in target.iterdir() if p.is_file()}
        self.assertEqual(inspect_work(candidate,target).action,'blocked')
        plan=inspect_work(candidate,target,allow_recovery=True)
        self.assertEqual(plan.action,'recover')
        self.assertEqual(plan.uid,job.job_uid)
        wrong = N(source=self.candidates[0].source,package_root=candidate.package_root,work_base=candidate.work_base)
        self.assertEqual(inspect_work(wrong,target,allow_recovery=True).action,'blocked')
        calls=[]
        api=N(workspace=lambda:N(jobs=[]),recover_job_from_work=lambda p,expected_uid:
              (calls.append((p,expected_uid)) or N(job_id='JOB-003')))
        self.assertEqual(register_choice(api,candidate,plan,workflow_ids=('new',)), 'JOB-003')
        self.assertEqual(calls,[(target,job.job_uid)])
        self.assertEqual(before,{p.name:p.read_bytes() for p in target.iterdir() if p.is_file()})
        self.assertEqual(WorkJobStore(target).load().next_operation_index,1)

    def test_changed_work_never_overwritten(self):
        candidate=self.candidates[0]
        target=plan_work(candidate)
        choice=next_work(candidate,target)
        target.mkdir(parents=True)
        (target/'unexpected').write_text('keep')
        with self.assertRaises(ValueError):
            register_choice(N(),candidate,choice,workflow_ids=('new',))
        self.assertEqual((target/'unexpected').read_text(),'keep')

    def test_resources_observed_not_approval(self):
        snapshot=observe([N(job_id='JOB-001',source=str(self.root),work=str(self.root/'not-created'))])
        self.assertIn('Ingen automatisk',format_observation(snapshot,'JOB-001'))
        self.assertFalse((self.root/'not-created').exists())


class ButtonTests(unittest.TestCase):
    class Button:
        def __init__(self, text='Fortsett og kjør resterende (1)'):
            self.caption=text
            self.hidden=True
            self.writes=[]
        def text(self):return self.caption
        def isHidden(self):return self.hidden
        def isVisible(self):return False  # hidden ancestor, not explicit state
        def setVisible(self,value):
            self.hidden=not value
            self.writes.append(value)

    def test_mixed_list_same_state_has_no_visibility_churn(self):
        buttons=self.Button()
        w=N(api=N(workspace=lambda:N(jobs=[N(status='Ferdig'),N(status='Feil')]),running=False))
        for _ in range(20):
            set_visible(buttons,batch_visibility(w,buttons))
        self.assertEqual(buttons.writes,[True])
        w.api.running=True
        for _ in range(20):
            set_visible(buttons,batch_visibility(w,buttons))
        self.assertEqual(buttons.writes,[True,False])

    def test_selected_resume_prevents_rerun_enabled_intermediate(self):
        w=N(_v024_a2_actions_ready=True,_v024_a2_selected=lambda:(N(),N(allowed=True)))
        self.assertFalse(primary_allowed(w,True))
        w._v024_a2_selected=lambda:(N(),N(allowed=False))
        self.assertTrue(primary_allowed(w,True))

    def test_mismatched_display_cannot_run_other_job(self):
        w=N(_basic_active=True,_basic_job_id='JOB-001',_active_id='JOB-002')
        self.assertFalse(primary_allowed(w,True))

    def test_qt_run_button_geometry_if_available(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        try:
            from PySide6.QtWidgets import QApplication,QWidget,QHBoxLayout,QPushButton
        except ImportError:
            self.skipTest('PySide6 ikke installert')
        from gui_qt.run_buttons_v030_a27 import reserve_run_geometry
        app=QApplication.instance() or QApplication([])
        host=QWidget();layout=QHBoxLayout(host)
        a=QPushButton('Kjør kontroll på nytt');b=QPushButton('Fortsett jobb (5/18)')
        layout.addWidget(a,1);layout.addWidget(b,1)
        w=N(basic_run_button=a,basic_continue_button=b)
        host.resize(900,100);host.show();reserve_run_geometry(w);app.processEvents()
        before=(a.geometry(),b.geometry())
        for _ in range(20):
            reserve_run_geometry(w);set_visible(a,False);app.processEvents()
            self.assertEqual(b.geometry(),before[1])
            set_visible(a,True);set_visible(b,True);app.processEvents()
            self.assertEqual((a.geometry(),b.geometry()),before)
        host.close()
