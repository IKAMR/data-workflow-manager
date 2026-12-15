"""Final-alpha navigation and synthetic end-to-end release regression."""
import json
import os
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import patch

from app import structure_assessment_v031_a19 as assessment
from app.combined_review_v031_a16 import restpoints
from noark5_workflow.analysis.depot_assessment import record_depot_assessment, load_depot_assessment
from noark5_workflow.reporting.qa_paged_review_v023_a12 import review_page
from noark5_workflow.reporting.professional_status_v027_a33 import build_status
from noark5_workflow.reporting import professional_report_v027_a32 as report
import test_v031_a20_structure_report as fixture


class ReleaseFlow(unittest.TestCase):
    # Existing synthetic A23 fixture simulates the persisted KS-reader and
    # destination checks. Structure/depot writes and frozen export are real.
    def setUp(self):
        fixture.StructureReport.setUp(self)
        # Complete the synthetic report's decision contract before its
        # revision is pinned and before any assessment is registered.
        from hashlib import sha256
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
        model=json.loads(self.report.read_text(encoding='utf-8'))
        model['assessment']={}
        self.report.write_text(json.dumps(model),encoding='utf-8')
        self.snapshot['evidence_manifest'][0]['sha256']=sha256(self.report.read_bytes()).hexdigest()
        self.index=build_paged_index(self.work,self.snapshot)

    prepare = fixture.StructureReport.prepare
    context = fixture.StructureReport.context
    save = fixture.StructureReport.save

    def test_review_status_decision_report_end_to_end(self):
        session = self.context()
        old = self.save('requires_clarification', 'HISTORIC-ONLY')
        current = self.save('context_documented', 'CURRENT-STRUCTURE', old['annotation_id'])
        self.save('follow_up', 'LEVEL-FOLLOWUP', selected=False)
        row = review_page(self.work, self.index)['rows'][0]
        self.f.events.append(dict(job_uid=self.index['job_uid'],
            depot_report_sha256=self.index['depot_sha256'], finding_key=row['finding_key'],
            status='requires_clarification', comment='CURRENT-KS',
            include_in_ks=True, include_in_depot=False, author={'display_name':'Test'},
            created_utc='2026-12-15T00:00:00Z'))
        before = self.report.read_bytes()
        record_depot_assessment(self.report, status='requires_clarification',
            reason='EXPLICIT-DEPOT', user=self.user, render_html=False,
            expected_report_sha256=session.report_sha)
        self.assertEqual(load_depot_assessment(self.report)['current']['status'],
                         'requires_clarification')
        with patch('noark5_workflow.reporting.professional_status_v027_a33._checklist_snapshot',
                   return_value=([], 'synthetic-checklist', 0, 0)):
            model=build_status(self.work,self.snapshot,self.index)
        overall=next(b for b in model['scopes'] if b['scope_id']=='extract')
        self.assertEqual(overall['direct_reviewed_count'],1)
        self.assertEqual(overall['direct_unreviewed_count'],9)
        self.assertEqual(overall['structure_assessments']['done'],1)
        self.assertEqual(overall['structure_assessments']['open'],1)
        self.assertEqual(overall['depot_assessment']['status_code'],'requires_clarification')
        self.assertFalse(model['automatic_approval'])
        self.assertTrue(any(r[1]=='1' and r[3]=='structure-open' for r in restpoints(overall)))
        cat=report.load_catalog(self.work,self.snapshot,self.index)
        ident='annotation:'+current['annotation_id']
        self.assertTrue(any(r['id']==ident for r in cat.rows))
        self.assertFalse(any(r['id']=='annotation:'+old['annotation_id'] for r in cat.rows))
        prepared=self.prepare(ks=(ident,))
        content=''.join((prepared.folder/f).read_text(encoding='utf-8-sig') for f in prepared.files)
        self.assertIn('CURRENT-STRUCTURE',content)
        self.assertIn('CURRENT-KS',content)
        self.assertNotIn('HISTORIC-ONLY',content)
        self.assertNotIn('EXPLICIT-DEPOT',content)
        preview={f:(prepared.folder/f).read_bytes() for f in prepared.files}
        target=prepared.publish()
        self.assertEqual(preview,{f:(target/f).read_bytes() for f in prepared.files})
        self.assertEqual(self.report.read_bytes(),before)
        self.assertEqual(len(assessment.history(session)),2)


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeReturnButtons(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        self.app=QApplication.instance() or QApplication([])

    def test_combined_return_matches_actual_origin_and_rejects(self):
        from gui_qt.combined_review_v031_a16 import CombinedReview
        from gui_qt.professional_status_v027_a33 import ProfessionalStatusDialog
        from PySide6.QtWidgets import QDialog
        session=SimpleNamespace(snapshot=SimpleNamespace(work='Work'),qa_snapshot={},
             qa_index={},report_rel='report.json',report_sha='hash',professional={})
        for label in ('← Tilbake til uttrekksoversikt','← Tilbake til faglig gjennomgang'):
            with self.subTest(label=label), patch.object(ProfessionalStatusDialog,'_start'):
                d=CombinedReview(None,session,guard=lambda:True,route=lambda *_:None,return_label=label)
                try:
                    self.assertEqual(d.return_button.text(),label)
                    self.assertEqual(d.return_button.property('dwmActionPriority'),'navigation')
                    d.return_button.click()
                    self.assertEqual(d.result(),QDialog.DialogCode.Rejected)
                finally:d.close()

    def test_guided_specialist_entry_and_exit_share_navigation_role(self):
        from gui_qt.professional_review_v031_a6 import GuidedReview
        from PySide6.QtWidgets import QWidget
        parent=QWidget()
        target=SimpleNamespace(job_id='JOB-1',name='Synthetic',work='Work',uid='uid')
        d=GuidedReview(target,'',parent,guard=lambda:True)
        try:
            d.start_timer.stop()
            for b in (d.puids,d.close_btn,d.prev_level,d.next_level):
                self.assertEqual(b.property('dwmActionPriority'),'navigation')
            for b in (d.references,d.objects,d.analysis_btn):
                self.assertIsNone(b.property('dwmActionPriority'))
            self.assertEqual(d.save_next.property('dwmActionPriority'),'primary')
        finally:d.close();parent.close()


    def test_temporary_cancel_loses_navigation_role(self):
        from PySide6.QtWidgets import QPushButton
        from gui_qt.action_priority_v031_a20 import navigation, clear_priority
        b=QPushButton('Tilbake')
        b.setStyleSheet('QPushButton { padding: 2px; }')
        try:
            navigation(b)
            clear_priority(b)
            self.assertIsNone(b.property('dwmActionPriority'))
            self.assertEqual(b.styleSheet(),'QPushButton { padding: 2px; }')
            navigation(b)
            self.assertEqual(b.styleSheet().count('dwm-action-priority begin'),1)
        finally:b.close()
