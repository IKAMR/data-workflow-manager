"""MP-13 regressions: exact A33 scope, shared KS ledger and themes."""
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from importlib.util import find_spec

from app import professional_review_v031_a6 as review
from app.combined_review_v031_a16 import THEMES, theme_points, can_follow, scope_part
from app.validation_workspace_v030_a1 import Session
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, finding_key


class ConclusionTests(unittest.TestCase):
    def test_routes_and_themes(self):
        self.assertEqual(len(THEMES),9)
        whole=dict(scope_id='extract',identity_verified=True,finding_count=0)
        part=dict(scope_id='part:A',native_id='A',identity_verified=True)
        unknown=dict(scope_id='unassigned',identity_verified=False,finding_count=0)
        unresolved=dict(scope_id='unresolved-part:2',identity_verified=False)
        for theme in range(9):
            self.assertTrue(theme_points(whole,theme))
        self.assertEqual(theme_points(unknown,5)[-1][1],'0')
        self.assertIsNone(scope_part(unknown))
        self.assertTrue(can_follow(unknown,'new'))
        self.assertTrue(can_follow(unknown,'records'))
        for route in ('decision','report','structure','period','formats'):
            self.assertFalse(can_follow(unknown,route))
        self.assertFalse(can_follow(unresolved,'new'))
        self.assertTrue(can_follow(whole,'report'))
        self.assertFalse(can_follow(part,'report'))

    def test_unassigned_exact_population_and_shared_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic'}))
            report=work/'report.json';report.write_text('{}')
            digest=sha256(report.read_bytes()).hexdigest()
            base=dict(source='Arkade 5',test_id='N5.32',severity='ERROR',message='Synthetic',source_ref='report.json')
            findings=[dict(base,file='a',archive_part_id='A'),
                      dict(base,file='b',archive_part_id='missing'),
                      dict(base,file='c',archive_part_id='',context='Arkivdel (systemID, tittel): A, Synthetic')]
            snap={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':'synthetic'},
                  'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':digest}],
                  'findings':findings,'findings_complete':True,'full_finding_count':3}
            index=build_paged_index(work,snap)
            s=Session(SimpleNamespace(work=work),'report.json',digest,'5.0',[('A','Synthetic')],0,{},qa_index=index)
            # A33 deliberately uses direct source identity, not inferred Arkade context.
            groups=review.page(s,unassigned=True,status='all')
            self.assertEqual(groups['scope_total'],2)
            key=groups['rows'][0]['key']
            rows=review.page(s,unassigned=True,group=key,grouped=False,status='all')['rows']
            self.assertEqual(set(r['finding_key'] for r in rows),{finding_key(r) for r in findings[1:]})
            user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'})
            save_existing(s,rows[0],status='requires_clarification',comment='Synthetic clarification',
                          user=user,include_in_ks=True,include_in_depot=False)
            self.assertEqual(review.page(s,unassigned=True,status='clarification')['total'],1)
            all_rows=review.page(s,grouped=False,status='reviewed')['rows']
            self.assertEqual(all_rows[0]['finding_key'],rows[0]['finding_key'])
            self.assertEqual(all_rows[0]['review_comment'],'Synthetic clarification')
            with self.assertRaises(ValueError):review.page(s,unassigned=True,part='A')
            report.write_text('changed')
            with self.assertRaises(ValueError):review.page(s,unassigned=True)


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeConclusionTests(unittest.TestCase):
    def test_locked_scope_and_theme_selection(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from unittest.mock import patch,Mock
        from gui_qt.combined_review_v031_a16 import CombinedReview
        from gui_qt.professional_status_v027_a33 import ProfessionalStatusDialog
        from noark5_workflow.reporting.professional_status_v027_a33 import _bucket,_finalize
        app=QApplication.instance() or QApplication([])
        buckets={key:_bucket(key,title,native,verified=key!='unassigned')
                 for key,title,native in [('extract','Hele uttrekket',''),('part:A','Arkivdel A','A'),('unassigned','Uavklart','')]}
        for b in buckets.values():b['checklist_direct_control_count']=0
        scopes=_finalize(buckets,[{'scope_id':'part:A'}],49)
        model=dict(complete=True,depot_sha256='hash',depot_report_relative='report.json',job_uid='uid',
                   job_id='JOB',job_name='Synthetic',created_utc='now',scopes=scopes,records=[],
                   checklist_historical_count=0,unlinked_metadata_collections=[],limitations=[])
        s=SimpleNamespace(snapshot=SimpleNamespace(work='Work',job_uid='uid',metadata={},report={'archive_parts':[]}),
                          qa_snapshot={},qa_index={},report_rel='report.json',report_sha='hash',
                          inventory={},professional={})
        with patch.object(ProfessionalStatusDialog,'_start'), \
             patch('gui_qt.combined_review_v031_a16.count_rows',return_value=[]), \
             patch('gui_qt.combined_review_v031_a16.period_rows',return_value=[]), \
             patch('app.document_workflow_v031_a7.chain_summary',return_value='Dokumenter'), \
             patch('app.document_workflow_v031_a7.coverage_summary',return_value='Dekning'), \
             patch('gui_qt.combined_review_v031_a16.check_revision'):
            route=Mock()
            d=CombinedReview(None,s,guard=lambda:True,route=route)
            try:
                d._ready(model)
                self.assertEqual(d.theme.count(),9)
                d.unassigned_btn.click()
                self.assertEqual(d.scope_id,'unassigned')
                self.assertFalse(d.decision.isEnabled())
                self.assertFalse(d.report_btn.isEnabled())
                d.open_point(0)
                route.assert_called_once_with('new','',unassigned=True)
                d._ready(model)
                self.assertEqual(d.scope_id,'unassigned')
                d.whole_btn.click()
                self.assertEqual(d.checked_part(),'')
                self.assertTrue(d.report_btn.isEnabled())
            finally:d.close();app.processEvents()
