import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from app.extraction_review_v031_a36 import compact_widths,column_width,panel_mode_key,assessment_chart_rows,ks_status_text,short_label,short_number,read_panel,scope_records,note_target,panel_rows
from app.extraction_home_v031_a5 import action_scope
from app.extraction_dashboard_v031_a35 import PANELS
from noark5_workflow.analysis.depot_annotations import record_depot_annotation
from noark5_workflow.core.identity import UserIdentity


class CompactTests(unittest.TestCase):
    def test_fit_and_fallback(self):
        sizes=[1,6,4,8,1]
        widths=compact_widths(sizes,800,14)
        self.assertEqual(sum(widths),800)
        self.assertGreaterEqual(min(widths),35)
        self.assertGreater(sum(compact_widths(sizes,200,14)),200)
        self.assertEqual(compact_widths([],0,12),[])
        self.assertEqual(sum(compact_widths([1,1],1200,14)),1200)

    def test_adaptive_columns_and_full_width(self):
        for width in (320,800,1880,4000):
            slots=compact_widths([9],width,14)
            self.assertEqual(sum(slots),width)
        tight=column_width((320-12)/9,14)
        wide=column_width((1880-12)/9,14)
        self.assertLess(tight,21)
        self.assertGreater(wide,21)
        self.assertLess(wide,(1880-12)/9)
        self.assertEqual(sum(compact_widths([100],300,14)),2312)
        self.assertGreater(column_width(220,28),column_width(220,10))

    def test_assessment_mode_isolated_from_old_global(self):
        self.assertEqual(panel_mode_key('journal'),'qt/extraction_layout/a35r02/mode/journal')
        self.assertEqual(panel_mode_key('assessments'),'qt/extraction_layout/a36r02/mode/assessments')

    def test_labels_and_numbers(self):
        self.assertEqual(short_label('Dokumentbeskrivelser'),'Dok.beskr.')
        self.assertEqual(short_label('fmt/354'),'fmt/354')
        self.assertEqual(short_number('3 696'),'3,7k')
        self.assertEqual(short_number('≥ 12 000'),'≥ 12k')
        self.assertEqual(short_number('Ukjent'),'Ukjent')

class AssessmentPanelTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.work=Path(t.name)
        self.rel='reports/depot_validation_report.json';self.report=self.work/self.rel
        self.report.parent.mkdir()
        self.report.write_text(json.dumps({'report_type':'noark5_depot_validation',
            'archive_parts':[{'archive_part':{'system_id':p,'title':'Same'}} for p in ('A','B')]}))
        self.sha=hashlib.sha256(self.report.read_bytes()).hexdigest()
        self.user=UserIdentity('u','user','Expert','')

    def add(self,part,text,status='active'):
        record_depot_annotation(self.report,annotation_type='note',text=text,user=self.user,
            view_id='analysis',target_type='analysis_area',target_id=note_target(part),
            target_label='Same',expected_report_sha256=self.sha,status=status)

    def test_scope_and_history_not_duplicated(self):
        self.add('','whole');self.add('A','part A');self.add('B','part B');self.add('A','closed','closed')
        before={p:p.read_bytes() for p in self.work.rglob('*') if p.is_file()}
        model={'review_panel':read_panel(self.work,self.rel,self.sha,'JOB','uid')}
        self.assertEqual(len(scope_records(model,'')),3)
        self.assertEqual([r['text'] for r in scope_records(model,'A')],['part A'])
        self.assertEqual([r['text'] for r in scope_records(model,'B')],['part B'])
        self.assertEqual(before,{p:p.read_bytes() for p in self.work.rglob('*') if p.is_file()})
        self.assertIn(('Gjeldende merknader','Verifiserte',1),panel_rows(model,'A'))
        self.assertTrue(any(g=='KS-funn' and n is None for g,_,n in panel_rows(model,'A')))

    def test_stale_report_refuses_read_and_write(self):
        self.add('A','note')
        self.report.write_text(self.report.read_text()+' ')
        with self.assertRaises(ValueError):read_panel(self.work,self.rel,self.sha,'JOB','uid')
        with self.assertRaises(ValueError):self.add('A','not saved')

    def test_ks_snapshot_exact_binding_and_disjoint_counts(self):
        from app.extraction_review_v031_a36 import ks_summary
        model={'job':'JOB','job_uid':'uid','report_sha':self.sha,'report_rel':self.rel}
        status={'complete':True,'job_id':'JOB','job_uid':'uid','depot_sha256':self.sha,
                'depot_report_relative':self.rel,'scopes':[{'scope_id':'extract','identity_verified':True,
                'direct_reviewed_count':5,'clarification_count':2,'direct_unreviewed_count':8}]}
        model['review_ks_snapshot']=ks_summary(model,status)
        self.assertIn(('KS-funn – sist verifisert','Direkte vurdert, uten avklaring',3),panel_rows(model,''))
        self.assertIsNone(ks_summary(model,dict(status,job_uid='other')))
        self.assertIsNone(ks_summary(model,dict(status,complete=False)))

    def test_unverified_ks_is_text_only_and_verified_zero_is_numeric(self):
        model={'review_panel':{'records':[]}}
        self.assertIn('ikke verifisert',ks_status_text(model,''))
        rows=panel_rows(model,'')
        self.assertFalse(assessment_chart_rows([r for r in rows if r[0]=='KS-funn']))
        self.assertIn(('Gjeldende merknader','Verifiserte',0),assessment_chart_rows(rows))
        model['review_ks_snapshot']={'created_utc':'2026-12-18','scopes':{'extract':{
            'direct_reviewed_count':0,'clarification_count':0,'direct_unreviewed_count':7}}}
        self.assertIn('2026-12-18',ks_status_text(model,''))
        self.assertIn(('KS-funn – sist verifisert','Krever avklaring',0),assessment_chart_rows(panel_rows(model,'')))
        self.assertIn('ikke verifisert',ks_status_text(model,'A'))
        model['review_ks_snapshot']['scopes']['extract']['clarification_count']=1
        self.assertIn('ikke verifisert',ks_status_text(model,''))
        self.assertFalse(any(g.startswith('KS-funn') for g,_,_ in assessment_chart_rows(panel_rows(model,''))))

    def test_guard_and_unavailable(self):
        self.assertIn('assessments',dict(PANELS))
        for key in ('review_note','review_decision','review_records','review_history'):
            self.assertEqual(action_scope(key,[{'id':'A'}],0),'A')
            with self.assertRaises(ValueError):action_scope(key,[{'id':'A'},{'id':'A'}],0)
        self.assertIsNone(scope_records({'review_panel':{'error':'broken'}},''))
        self.assertFalse(any(n==0 for _,_,n in panel_rows({},'')))

if __name__=='__main__':unittest.main()
