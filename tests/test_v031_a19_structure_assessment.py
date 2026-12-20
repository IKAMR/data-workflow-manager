"""a19: explicit annotations, scope/identity and non-mutating review."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import unittest

from app import structure_assessment_v031_a19 as model
from app.validation_workspace_v030_a1 import Row, Session
from app.review_presentation_v031_a18 import summary_rows
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation


class StructureAssessment(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.report=root/'report.json'; self.source=root/'result.json'
        report={'archive_parts':[{'archive_part':{'system_id':'part-a'}},
                                 {'archive_part':{'system_id':'part-b'}}]}
        self.report.write_text(json.dumps(report),encoding='utf-8')
        self.source.write_text('{"count":12}',encoding='utf-8')
        self.report_sha=sha256(self.report.read_bytes()).hexdigest()
        self.source_sha=sha256(self.source.read_bytes()).hexdigest()
        self.session=Session(SimpleNamespace(work=root,report_path=self.report,report=report),
                             'report.json',self.report_sha,'5.0',[('part-a','A'),('part-b','B')],0,{})
        self.user=UserIdentity('id','analyst','Synthetic Analyst','test@example.test')
        self.row=Row('Klasser','Tomme klasser','12','Lagret verdi',source='result.json',
                     sha=self.source_sha,target=4,test_id='synthetic.test',raw_preview=12)
        self.head=Row('Hovedtall','Klasser','20','Rapportert antall',source='report.json',
                      sha=self.report_sha,target=4,raw_preview=20)
        self.rows=[self.head,self.row]

    def test_projection_identity_and_scope(self):
        level,targets=model.targets(self.session,'',4,self.rows)
        projected=summary_rows(self.rows,4)[-1]
        self.assertNotEqual(projected.value,self.row.value)
        self.assertEqual(model.signature(projected),model.signature(self.row))
        self.assertEqual(targets[model.signature(projected)],targets[model.signature(self.row)])
        _,other=model.targets(self.session,'part-a',4,self.rows)
        self.assertNotEqual(other[model.signature(self.row)]['id'],targets[model.signature(self.row)]['id'])
        self.assertNotEqual(level['id'],model.targets(self.session,'',5,[])[0]['id'])
        with self.assertRaises(ValueError):model.targets(self.session,'unknown',4,self.rows)

    def test_append_history_and_review_progress(self):
        head,targets=model.targets(self.session,'',4,self.rows)
        self.assertEqual(model.progress(head,targets,{}),(3,0,0))
        event=model.save(self.session,'',4,self.rows,self.row,'requires_clarification','Investigate',self.user)
        self.assertEqual(model.progress(head,targets,model.history(self.session)),(3,0,1))
        second=model.save(self.session,'',4,self.rows,self.row,'context_documented','Context',self.user,event['annotation_id'])
        model.save(self.session,'',4,self.rows,None,'not_relevant','Level rationale',self.user)
        ledger=load_depot_annotations(self.report)
        self.assertEqual(len(ledger['annotations']),3)
        self.assertEqual(second['assessment']['observed_value'],'12')
        self.assertEqual(second['assessment']['report_sha256'],self.report_sha)
        events=model.history(self.session)[targets[model.signature(self.row)]['id']]
        self.assertEqual([e['annotation_id'] for e in events],[event['annotation_id'],second['annotation_id']])
        self.assertEqual(model.progress(head,targets,model.history(self.session)),(3,2,0))
        self.assertEqual(sha256(self.report.read_bytes()).hexdigest(),self.report_sha)
        self.assertEqual(sha256(self.source.read_bytes()).hexdigest(),self.source_sha)
        self.assertEqual(model.progress(*model.targets(self.session,'part-a',4,self.rows),model.history(self.session)),(3,0,0))

    def test_existing_annotation_unchanged(self):
        existing=record_depot_annotation(self.report,annotation_type='note',text='Existing',
             user=self.user,view_id='analysis',target_type='noark5_object',target_id='existing')
        model.save(self.session,'',4,self.rows,None,'follow_up','Follow up',self.user)
        self.assertEqual(load_depot_annotations(self.report)['annotations'][0],existing)
        self.assertEqual(len(model.history(self.session)),1)

    def test_ambiguous_unbound_and_ks_not_saved(self):
        dup=replace(self.row,value='13')
        unbound=replace(self.row,sha='')
        ks=replace(self.row,group='KS-funn')
        for rows,selected in (([self.row,dup],self.row),([unbound],unbound),([ks],ks)):
            self.assertFalse(model.targets(self.session,'',4,rows)[1])
            with self.assertRaises(ValueError):
                model.save(self.session,'',4,rows,selected,'context_documented','Text',self.user)
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())

    def test_tampered_source_report_and_stale_edit_blocked(self):
        first=model.save(self.session,'',4,self.rows,self.row,'context_documented','First',self.user)
        with self.assertRaises(ValueError):
            model.save(self.session,'',4,self.rows,self.row,'follow_up','Stale',self.user)
        with self.assertRaises(ValueError):
            model.save(self.session,'',4,self.rows,self.row,'follow_up','  ',self.user,first['annotation_id'])
        self.source.write_text('changed',encoding='utf-8')
        with self.assertRaises(ValueError):
            model.save(self.session,'',4,self.rows,self.row,'follow_up','Changed source',self.user,first['annotation_id'])
        self.assertEqual(len(load_depot_annotations(self.report)['annotations']),1)
        self.report.write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError):
            model.save(self.session,'',4,self.rows,None,'context_documented','Changed report',self.user)

    def test_untrusted_source_path_blocked(self):
        row=replace(self.row,source='../result.json')
        with self.assertRaises(ValueError):
            model.save(self.session,'',4,[row],row,'context_documented','Blocked',self.user)


from importlib.util import find_spec
@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeStructureAssessment(unittest.TestCase):
    def test_visible_status_and_navigation_buttons(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        application=QApplication.instance() or QApplication([])
        parent=QWidget()
        dialog=GuidedReview(SimpleNamespace(job_id='SYNTHETIC',name='Test'),'profile',parent,guard=lambda:True)
        dialog.start_timer.stop()
        try:
            dialog.session=SimpleNamespace(qa_index={})
            dialog.mode.setCurrentIndex(dialog.mode.findData('structure'))
            dialog.structure_history={}
            dialog.structure_level={'id':'level'}
            row=Row('Theme','Value','1','Lagret verdi')
            dialog.structure_targets={model.signature(row):{'id':'row'}}
            dialog.content_rows=[row]
            dialog.overview_table.fill([(dialog.structure_cells(row),row)])
            dialog.update_structure_status()
            self.assertEqual(dialog.overview_table.columnCount(),5)
            self.assertEqual(dialog.overview_table.topLevelItem(0).text(3),'Ikke vurdert')
            self.assertTrue(dialog.level_review.isEnabled())
            self.assertTrue(dialog.row_review.isEnabled())
            dialog.content_tabs.setCurrentIndex(2)
            self.assertFalse(dialog.row_review.isEnabled())
        finally:
            dialog.session=None;dialog.deleteLater();parent.deleteLater()
            application.processEvents()
