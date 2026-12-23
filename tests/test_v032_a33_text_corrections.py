"""Editorial correction contracts: no extra assessment events or altered author."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib.util import find_spec
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from app import review_text_corrections_v032_a33 as edit
from app import review_group_revision_v032_a32 as group
from app import professional_review_v031_a6 as review
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting import qa_review_v021_a13 as ledger
from noark5_workflow.reporting import qa_text_corrections_v032_a33 as corrections
from noark5_workflow.reporting import qa_complete_report_v023_a13 as complete
from noark5_workflow.analysis.depot_assessment import (
    record_depot_assessment, correct_depot_text, load_depot_assessment, assessment_path_for)
from app.depot_review_v019_a2 import record_part_decision,correct_part_text,load_part_decisions
import test_v032_a1_collective_review as fixture
import test_a1_depot_assessment as depot_fixture
import test_v032_a31_main_assessment as main_fixture


class QATextTests(unittest.TestCase):
    setUp=fixture.CollectiveReviewTests.setUp
    make=fixture.CollectiveReviewTests.make
    preview=fixture.CollectiveReviewTests.preview
    save=fixture.CollectiveReviewTests.save
    events=fixture.CollectiveReviewTests.events

    def editor(self):
        return SimpleNamespace(user_id='editor',as_dict=lambda:{'user_id':'editor','display_name':'Redaktør'})

    def raw_files(self):
        return {p.name:p.read_bytes() for p in (self.work/ledger.REVIEW_DIR).glob('*.json')}

    def correction_files(self):
        return list((self.work/corrections.DIRECTORY).glob('*.json'))

    def test_one_group_correction_and_individual_not_rewritten(self):
        self.make(4);self.save(self.preview())
        before=self.events();batch=next(iter(before.values()))['group_review']['id']
        row=review.page(self.session,grouped=False,status='all')['rows'][0]
        separate=save_existing(self.session,row,**dict(self.values,comment='Individuell vurdering'))
        original=self.raw_files()
        params=dict(group=self.params['group'],part='',level=0)
        plan=group.preview(self.session,batch,**params)
        old_revision=complete._event_revision(self.events())
        event=edit.save_group(self.session,plan,**params,comment='Rettet felles tekst',user=self.editor())
        self.assertEqual(len(event['targets']),3)
        self.assertEqual(len(self.correction_files()),1)
        self.assertEqual(self.raw_files(),original)
        after=self.events()
        self.assertEqual(after[separate['finding_key']],separate)
        for key in plan['events']:
            self.assertEqual(after[key]['comment'],'Rettet felles tekst')
            for attr in ('status','author','created_utc','event_id','recorded_ns','group_review','include_in_ks','include_in_depot','event_sha256'):
                self.assertEqual(after[key][attr],before[key][attr])
        self.assertNotEqual(complete._event_revision(after),old_revision)
        self.assertEqual({e['comment'] for e in ledger.latest_reviews(self.work,self.snapshot)['current'].values()},
                         {'Rettet felles tekst','Individuell vurdering'})
        target=self.root/'report'
        complete.export_complete_reports(self.work,self.snapshot,self.index,target,page_rows=5)
        html=(target/'depot-rapport-utkast.html').read_text(encoding='utf-8')
        self.assertEqual(html.count('Rettet felles tekst'),1)
        self.assertNotIn(self.values['comment'],html)
        with self.assertRaisesRegex(ValueError,'endret'):
            edit.save_group(self.session,plan,**params,comment='Utdatert kladd',user=self.editor())
        fresh=group.preview(self.session,batch,**params)
        self.assertIsNone(edit.save_group(self.session,fresh,**params,comment='Rettet felles tekst',user=self.editor()))
        self.assertEqual(len(self.correction_files()),1)
        self.assertEqual(self.raw_files(),original)

    def test_individual_correction_and_later_reassessment(self):
        self.make(2)
        row=review.page(self.session,grouped=False,status='all')['rows'][0]
        first=save_existing(self.session,row,**self.values)
        row=review.page(self.session,grouped=False,status='all')['rows'][0]
        plan=edit.individual_preview(self.session,row);original=self.raw_files()
        edit.save_individual(self.session,row,plan,comment='Rettet individtekst',user=self.editor())
        saved=self.events()[first['finding_key']]
        self.assertEqual(saved['event_id'],first['event_id'])
        self.assertEqual(saved['author'],first['author'])
        self.assertEqual(saved['comment'],'Rettet individtekst')
        self.assertEqual(self.raw_files(),original)
        with self.assertRaisesRegex(ValueError,'endret'):
            edit.save_individual(self.session,row,plan,comment='Utdatert',user=self.editor())
        fresh=edit.individual_preview(self.session,row)
        self.assertEqual(fresh['history'][first['event_id']][0]['before'],first['comment'])
        edit.save_individual(self.session,row,fresh,comment='Andre retting',user=self.editor())
        self.assertEqual(len(self.correction_files()),2)
        newest=save_existing(self.session,row,**dict(self.values,comment='Ny faglig vurdering',status='requires_clarification'))
        self.assertEqual(self.events()[first['finding_key']],newest)
        self.assertEqual(len(self.raw_files()),2)

    def test_group_membership_change_and_tamper_fail_closed(self):
        self.make(2);self.save(self.preview())
        batch=next(iter(self.events().values()))['group_review']['id']
        params=dict(group=self.params['group'],part='',level=0)
        plan=group.preview(self.session,batch,**params)
        row=review.page(self.session,grouped=False,status='all')['rows'][0]
        with self.assertRaisesRegex(ValueError,'gruppemerknad'):
            edit.individual_preview(self.session,row)
        save_existing(self.session,row,**self.values)
        with self.assertRaisesRegex(ValueError,'endret'):
            edit.save_group(self.session,plan,**params,comment='Rettelse',user=self.editor())
        self.assertFalse(self.correction_files())
        plan=group.preview(self.session,batch,**params)
        edit.save_group(self.session,plan,**params,comment='Rettelse',user=self.editor())
        p=self.correction_files()[0];data=json.loads(p.read_text())
        data['comment']='Uautorisert';p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'integritet'):
            self.events()

    def test_failed_atomic_publish_no_group_partial(self):
        self.make(3);self.save(self.preview())
        original=self.events();batch=next(iter(original.values()))['group_review']['id']
        params=dict(group=self.params['group'],part='',level=0)
        plan=group.preview(self.session,batch,**params)
        with patch.object(corrections,'publish_atomic',side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                edit.save_group(self.session,plan,**params,comment='Rettelse',user=self.editor())
        self.assertEqual(self.events(),original);self.assertFalse(self.correction_files())


class DepotTextTests(unittest.TestCase):
    def test_whole_text_preserves_formal_status_identity_time_and_history(self):
        fixture=depot_fixture.A1DepotAssessmentTests()
        with TemporaryDirectory() as tmp:
            report=fixture._report(Path(tmp));source=report.read_bytes();actor=fixture._user()
            from noark5_workflow.core.identity import UserIdentity
            editor=UserIdentity(user_id='redaktor',username='editor',name='Redaktør',email='editor@example.invalid')
            first=record_depot_assessment(report,status='accepted_with_deviation',reason='Skrvefeil',ingress='I',
                formal_decision={'outcome':'conditional','authority':'Test','journal_reference':'TEST','conditions':'Forbehold'},
                user=actor,render_html=False)['assessment']
            self.assertEqual(correct_depot_text(report,expected_current=first,reason='Skrvefeil',ingress='I',
                user=actor,render_html=False)['text_correction'],None)
            second=correct_depot_text(report,expected_current=first,reason='Skrivefeil',ingress='Rettet ingress',
                user=editor,render_html=False)['assessment']
            stored=load_depot_assessment(report)
            self.assertEqual(stored['history'],[first]);self.assertEqual(len(stored['text_corrections']),1)
            self.assertEqual(stored['text_corrections'][0]['author'],editor.as_dict())
            for attr in ('assessment_id','assessed_at','status','user','formal_decision'):
                self.assertEqual(first[attr],second[attr])
            self.assertEqual(second['reason'],'Skrivefeil')
            self.assertEqual(second['ingress'],'Rettet ingress')
            self.assertEqual(report.read_bytes(),source)
            with self.assertRaisesRegex(ValueError,'endret'):
                correct_depot_text(report,expected_current=first,reason='Utdatert',user=actor,render_html=False)
            third=record_depot_assessment(report,status='accepted',reason='Ny faglig vurdering',expected_current=second,
                                         user=actor,render_html=False)['assessment']
            stored=load_depot_assessment(report)
            self.assertEqual(stored['history'],[first,third]);self.assertEqual(len(stored['text_corrections']),1)
            self.assertNotEqual(first['assessment_id'],third['assessment_id'])
            self.assertEqual(third['ingress'],'Rettet ingress')
            data=stored;data['text_corrections'][0]['after']['reason']='Manipulert'
            assessment_path_for(report).write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_depot_assessment(report)

    def test_sidecar_saved_even_if_derived_report_fails(self):
        fixture=depot_fixture.A1DepotAssessmentTests()
        with TemporaryDirectory() as tmp:
            report=fixture._report(Path(tmp));actor=fixture._user()
            first=record_depot_assessment(report,status='accepted',reason='Original',user=actor,render_html=False)['assessment']
            with patch('noark5_workflow.analysis.depot_assessment.materialize_assessed_report',side_effect=OSError('låst')):
                out=correct_depot_text(report,expected_current=first,reason='Rettet',user=actor,render_html=False)
            self.assertIn('Tekstkorreksjon lagret',out['materialization_warning'])
            self.assertEqual(load_depot_assessment(report)['current']['reason'],'Rettet')
            self.assertEqual(load_depot_assessment(report)['history'],[first])

    def test_part_correction_isolated_from_other_parts(self):
        fixture=depot_fixture.A1DepotAssessmentTests()
        with TemporaryDirectory() as tmp:
            report=fixture._report(Path(tmp));data=json.loads(report.read_text())
            data['archive_parts']=[{'archive_part':{'system_id':p,'title':p}} for p in ('part-a','part-b')]
            report.write_text(json.dumps(data));actor=fixture._user()
            record_part_decision(report,'part-a',status='accepted',reason='A',user=actor)
            record_part_decision(report,'part-b',status='requires_clarification',reason='B',user=actor)
            before=load_part_decisions(report);a=before['parts']['part-a']['current']
            new=correct_part_text(report,'part-a',expected_current=a,reason='A rettet',user=actor)['assessment']
            after=load_part_decisions(report)
            self.assertEqual(after['parts']['part-b'],before['parts']['part-b'])
            self.assertEqual(after['parts']['part-a']['history'],[a])
            self.assertEqual(new['assessment_id'],a['assessment_id'])
            self.assertEqual(new['reason'],'A rettet')
            record_part_decision(report,'part-a',status='accepted',reason='Revurdert',user=actor,expected_current=new)
            self.assertEqual(len(load_part_decisions(report)['parts']['part-a']['text_corrections']),1)


class ReportTests(unittest.TestCase):
    setUp=main_fixture.MainAssessmentTests.setUp
    prepare=main_fixture.MainAssessmentTests.prepare
    save=main_fixture.MainAssessmentTests.save
    selected=main_fixture.MainAssessmentTests.selected
    def test_report_uses_corrected_text_invalidates_prior_preview_and_omits_old_text(self):
        first=self.save()
        before=self.prepare(chosen=self.selected())
        try:
            corrected=correct_depot_text(self.report,expected_current=first,reason='NY-RETTET-HOVEDTEKST',
                ingress='NY-RETTET-INGRESS',user=self.user,render_html=False)['assessment']
            self.assertEqual(first['assessment_id'],corrected['assessment_id'])
            with self.assertRaises(ValueError):before.verify()
        finally:before.close()
        p=self.prepare(chosen=self.selected())
        try:
            report=(p.folder/p.entry).read_text(encoding='utf-8')
            self.assertIn('NY-RETTET-HOVEDTEKST',report);self.assertIn('NY-RETTET-INGRESS',report)
            self.assertNotIn('HOVEDTEKST-SYNTETISK',report);self.assertNotIn('INGRESS-SYNTETISK',report)
            p.verify()
        finally:p.close()


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeTextActions(unittest.TestCase):
    def test_text_editor_locks_status_and_uses_distinct_action(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget,QDialog,QDialogButtonBox,QComboBox,QCheckBox
        from gui_qt import professional_review_v031_a6 as ui
        app=QApplication.instance() or QApplication([])
        owner=QWidget()
        row=dict(review_status='acceptable_deviation',review_comment='Tidligere tekst',
                 include_in_ks=False,include_in_depot=True,finding_key='synthetic')
        def inspect(dialog,role,*,owner=None):
            self.assertEqual(dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).text(),
                             'Lagre tekstkorreksjon')
            self.assertFalse(dialog.findChild(QComboBox).isEnabled())
            self.assertTrue(dialog.findChild(QCheckBox).isHidden())
            return QDialog.DialogCode.Rejected
        try:
            with patch.object(ui,'finding_detail',return_value='Kildegrunnlag'),patch.object(ui,'exec_guided',side_effect=inspect):
                self.assertIsNone(ui.review_values(owner,row,text_only=True))
                self.assertIsNone(ui.review_values(owner,row,[row],'Samlet retting',text_only=True))
        finally:owner.close()


if __name__=='__main__':unittest.main()
