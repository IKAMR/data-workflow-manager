"""Exact group revision, aggregate navigation and detached decision contracts."""
import unittest
from importlib.util import find_spec
from types import SimpleNamespace

from app import review_group_revision_v032_a32 as revision
from app import finding_navigation_v032_a32 as nav
from app import professional_review_v031_a6 as review
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting import qa_review_v021_a13 as ledger
from noark5_workflow.analysis.depot_report_builder import _classify_standard_value_checks
import test_v032_a1_collective_review as fixture


class GroupRevisionTests(unittest.TestCase):
    setUp=fixture.CollectiveReviewTests.setUp
    make=fixture.CollectiveReviewTests.make
    preview=fixture.CollectiveReviewTests.preview
    save=fixture.CollectiveReviewTests.save
    events=fixture.CollectiveReviewTests.events

    def initial(self):
        self.make(4)
        plan=self.preview()
        self.assertEqual(self.save(plan)['saved'],4)
        return next(iter(self.events().values()))['group_review']['id']

    def plan(self,batch,**kw):
        return revision.preview(self.session,batch,group=self.params['group'],**kw)

    def revise(self,p,**kw):
        return revision.save(self.session,p,group=self.params['group'],part='',level=0,
            values=dict(self.values,comment='Revidert syntetisk fellesmerknad'),**kw)

    def test_revise_exact_current_members_and_preserve_individual_and_history(self):
        batch=self.initial()
        members=review.page(self.session,status='all',grouped=False)['rows']
        individual=save_existing(self.session,members[0],**dict(self.values,comment='Individuell syntetisk'))
        original={p.name:p.read_bytes() for p in (self.work/ledger.REVIEW_DIR).glob('*.json')}
        plan=self.plan(batch)
        self.assertEqual(len(plan['rows']),3)
        self.assertNotIn(individual['finding_key'],plan['events'])
        result=self.revise(plan)
        self.assertEqual(result,dict(saved=3,total=3,error=''))
        self.assertEqual(self.events()[individual['finding_key']],individual)
        self.assertEqual({e['comment'] for e in self.events().values() if e.get('group_review')},
                         {'Revidert syntetisk fellesmerknad'})
        self.assertTrue(all((self.work/ledger.REVIEW_DIR/n).read_bytes()==b for n,b in original.items()))
        groups=review.page(self.session,status='all')['rows']
        self.assertEqual(groups[0]['edit_batches'],{batch:3})
        self.assertEqual(len(list((self.work/ledger.REVIEW_DIR).glob('*.json'))),8)

    def test_scope_and_stale_revision_fail_before_write(self):
        batch=self.initial();plan=self.plan(batch)
        with self.assertRaisesRegex(ValueError,'flere områder'):self.plan(batch,part='part-a')
        save_existing(self.session,plan['rows'][0],**dict(self.values,comment='Ny uavhengig'))
        before=self.events()
        with self.assertRaisesRegex(ValueError,'endret'):self.revise(plan)
        self.assertEqual(before,self.events())

    def test_partial_revision_visible_and_resumable(self):
        batch=self.initial();plan=self.plan(batch)
        progress=[]
        result=self.revise(plan,cancelled=lambda:len(progress)>=1,
            progress=lambda msg:progress.append(msg) if 'vurderinger lagret' in msg else None)
        self.assertEqual(result['saved'],1)
        self.assertIn('Avbrutt',result['error'])
        fresh=self.plan(batch)
        self.assertEqual(len(fresh['rows']),4)
        self.assertEqual(self.revise(fresh)['saved'],4)

    def test_exact_source_anchor_and_missing_hash_not_invented(self):
        self.make(2)
        self.session.qa_snapshot=self.snapshot
        self.session.snapshot.report={}
        row=review.page(self.session,status='all',grouped=False)['rows'][0]
        model=nav.evidence(self.session,row)
        self.assertEqual(model['mid'],'M053')
        self.assertEqual(model['reference'],'report.json')
        self.assertEqual(model['sha'],self.digest)
        self.assertEqual(model['anchors']['total'],0)
        self.assertFalse(model['puid'])
        bad=dict(row,message='forged')
        with self.assertRaises(ValueError):nav.evidence(self.session,bad)


class StandardNavigationTests(unittest.TestCase):
    def test_all_comparisons_match_existing_depot_count(self):
        checks={'journal_status':{'metric_id':'synthetic_metric','value_set_id':'M053_journalstatus',
            'versions':{'3.1':{'status':'additional_observed_values','additional_observed_values':{'SYNTHETIC':3}},
                        '4.0':{'status':'all_observed_values_standard'},
                        '5.0':{'status':'additional_observed_values','additional_observed_values':{'SYNTHETIC':3}}}},
            'unknown':{'status':'additional_observed_values'}}
        rows=list(nav.standard_checks({'standard_values':{'tests':[{'test_id':'kdrs.synthetic','checks':checks}]}}))
        self.assertEqual(len(rows),_classify_standard_value_checks(checks)['additional_observed_values'])
        self.assertEqual([(r['metadata_id'],r['version']) for r in rows],[('M053','3.1'),('M053','5.0'),('','')])
        self.assertEqual(rows[0]['payload']['additional_observed_values'],{'SYNTHETIC':3})

    def test_external_areas_keep_exact_control_ids_and_imports(self):
        report={'external_validation':{'arkade5':{
            'unique_control_ids':{'arkade_errors':['arkade:N5.15','arkade:N5.2']},
            'imports':[{'import_id':'synthetic','coverage':{'arkade_control_areas':[
                {'control_id':'arkade:N5.15','arkade_test_id':'N5.15'},
                {'control_id':'arkade:N5.2','arkade_test_id':'N5.20'}]}}]}}}
        rows=nav.external_controls(report,'arkade5_external_errors')
        self.assertEqual([r['test_id'] for r in rows],['N5.15','N5.2'])
        self.assertEqual(rows[0]['imports'][0]['import_id'],'synthetic')
        self.assertEqual(rows[1]['imports'],[])
        self.assertEqual(nav.external_controls(report,'unrelated'),[])

    def test_no_implicit_comparison_from_summary_count(self):
        self.assertEqual(list(nav.standard_checks({'standard_values':{'summary':{'status_counts':{'additional_observed_values':11}}}})),[])


class DepotDraftTests(unittest.TestCase):
    def test_saved_revision_changed_while_editor_open(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from test_a1_depot_assessment import A1DepotAssessmentTests
        from noark5_workflow.analysis.depot_assessment import record_depot_assessment,load_depot_assessment
        fixture=A1DepotAssessmentTests()
        with TemporaryDirectory() as tmp:
            report=fixture._report(Path(tmp));user=fixture._user()
            def save(reason,expected):
                return record_depot_assessment(report,status='requires_clarification',
                    reason=reason,user=user,render_html=False,expected_current=expected)
            first=save('Første syntetiske',{})['assessment']
            second=save('Andre syntetiske',first)['assessment']
            with self.assertRaisesRegex(ValueError,'endret'):save('Utdatert kladd',first)
            self.assertEqual(load_depot_assessment(report)['history'],[first,second])


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke tilgjengelig')
class NativeNavigationTests(unittest.TestCase):
    def test_guided_modal_is_window_modal_and_detached_editor_is_independent(self):
        # Native modality behavior and no parent-dependent draft lifetime.
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import Qt,QTimer
        from PySide6.QtWidgets import QApplication,QDialog,QWidget
        from gui_qt.window_layout_v030_a17 import exec_guided
        app=QApplication.instance() or QApplication([])
        owner=QWidget();owner.show()
        editor=QDialog();editor.setWindowModality(Qt.WindowModality.NonModal);editor.show()
        child=QDialog(owner);seen=[]
        def check():
            seen.append((child.windowModality(),editor.isModal(),editor.isEnabled(),editor.parentWidget()))
            child.accept()
        QTimer.singleShot(10,check)
        exec_guided(child,'test_a32',owner=owner)
        self.assertEqual(seen,[(Qt.WindowModality.WindowModal,False,True,None)])
        editor.close();owner.close()


if __name__=='__main__':unittest.main()
