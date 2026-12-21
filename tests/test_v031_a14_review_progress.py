"""MP-04/05: scope counts, priority, bounded group actions and resume."""
import unittest
from unittest.mock import patch, Mock
from importlib.util import find_spec
import os
from types import SimpleNamespace
from pathlib import Path
from hashlib import sha256
import tempfile
import json

from app import professional_review_v031_a6 as review
from app.validation_workspace_v030_a1 import Session
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, load_review_events
import test_v031_a6_guided_review as fixtures

class ProjectionTests(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.GuidedTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.query=fixture.query

    def test_scope_progress_and_group_counts_are_filter_independent(self):
        a=self.query(status='all');b=self.query(status='new')
        self.assertEqual((a['done'],a['clarification'],a['unreviewed'],a['scope_group_total']),(1,1,121,2))
        self.assertEqual(a['scope_total'],b['scope_total'])
        r=b['rows'][0]
        self.assertEqual((r['count'],r['scope_total'],r['done'],r['clarification'],r['unreviewed']),(109,111,1,1,109))
        done=self.query(status='done')
        self.assertEqual(done['total'],1)
        self.assertEqual(done['scope_group_total'],2)
        self.assertEqual(done['rows'][0]['scope_total'],111)

    def test_custom_priority_does_not_change_counts(self):
        a=self.query(status='all')
        key=a['rows'][1]['key']
        b=self.query(status='all',order='priority',priorities=[key,key,'invalid'])
        self.assertEqual(b['rows'][0]['key'],key)
        self.assertEqual((b['scope_total'],b['scope_group_total']),(123,2))
        c=self.query(status='all',order='priority',priorities=[key],grouped=False)
        self.assertEqual(c['rows'][0]['severity'],'WARNING')

    def test_preferences_are_bounded_and_new_start_is_oversikt(self):
        key='a'*64
        raw={'priorities':[key,key,'invalid'],'mode':'findings','level':9,
             'auto_advance':True,'group_page':3,'group_index':4}
        c=review.entry_cursor(raw,{})
        self.assertEqual(c['priorities'],[key])
        self.assertTrue(c['auto_advance'])
        self.assertEqual(c['group_page'],3)
        self.assertIn('Dokumentfil',review.bookmark_label(raw,{}))
        new=review.entry_cursor(raw,{},mode='structure')
        self.assertEqual((new['level'],new['group_page'],new['group_index']),(0,0,0))
        self.assertEqual(new['priorities'],[key])
        self.assertNotEqual(review.bookmark_key('a','sha'),review.bookmark_key('b','sha'))
        self.assertNotEqual(review.bookmark_key('a','sha'),review.bookmark_key('a','sha2'))

class GroupTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.work=work=Path(tmp.name)
        (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic'}))
        (work/'report.json').write_text('{}')
        digest=sha256((work/'report.json').read_bytes()).hexdigest()
        rows=[dict(source='Arkade 5',test_id='N5.32',severity='ERROR',message='Synthetic',
                    file=f'file-{i}',source_ref='report.json',archive_part_id='part-a') for i in range(3)]
        source={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                'work_identity':{'job_uid':'synthetic'},
                'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':digest}],
                'findings':rows,'findings_complete':True,'full_finding_count':len(rows)}
        self.index=build_paged_index(work,source)
        self.session=Session(SimpleNamespace(work=work),'report.json',digest,'5.0',[('part-a','A')],0,{},qa_index=self.index)
        group=review.page(self.session,level=8)['rows'][0]['key']
        self.params=dict(part='part-a',level=8,severity='all',group=group)
        self.values=dict(status='requires_clarification',comment='Synthetic clarification',
                         user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
                         include_in_ks=True,include_in_depot=False)

    def preview(self):
        return review.group_preview(self.session,**self.params)
    def test_shared_append_only_and_stale_preview(self):
        keys=[r['finding_key'] for r in self.preview()]
        with self.assertRaises(ValueError):review.save_group(self.session,keys[:-1],**self.params,values=self.values)
        self.assertEqual(load_review_events(self.work,self.index),{})
        with self.assertRaises(ValueError):review.save_group(self.session,keys,**self.params,values={**self.values,'status':'acceptable_deviation'})
        result=review.save_group(self.session,keys,**self.params,values=self.values)
        self.assertEqual(result,{'saved':3,'total':3,'error':''})
        result=review.page(self.session,status='all',grouped=False,level=9)
        self.assertEqual(result['clarification'],3)
        self.assertEqual(result['done'],0)
        self.assertTrue(all(r['review_comment']==self.values['comment'] for r in result['rows']))
        with self.assertRaises(ValueError):self.preview()

    def test_bound_scope_and_partial_failure(self):
        with self.assertRaises(ValueError):review.group_preview(self.session,**{**self.params,'part':''})
        rows=self.preview()
        from noark5_workflow.reporting.qa_review_v021_a13 import _record_review_locked
        def fail_after_first(*args,**kwargs):
            if load_review_events(self.work,self.index):raise ValueError('synthetic failure')
            return _record_review_locked(*args,**kwargs)
        with patch('noark5_workflow.reporting.qa_review_v021_a13._record_review_locked',side_effect=fail_after_first):
            result=review.save_group(self.session,[r['finding_key'] for r in rows],**self.params,values=self.values)
        self.assertEqual(result['saved'],1)
        self.assertIn('synthetic failure',result['error'])
        self.assertEqual(len(load_review_events(self.work,self.index)),1)
        with patch.object(review,'page',return_value={'total':21,'rows':rows}):
            with self.assertRaises(ValueError):self.preview()
        rows[0]['_validation_scope_kind']='arkade_context'
        with patch.object(review,'page',return_value={'total':3,'rows':rows}):
            with self.assertRaises(ValueError):self.preview()


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeProgressTests(unittest.TestCase):
    def test_progress_and_priority_widgets(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        parent=QWidget()
        fixture=fixtures.GuidedTests();fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        d=GuidedReview(SimpleNamespace(job_id='SYN',name='Synthetic',uid='uid'),
                       None,parent,guard=lambda:True,mode='findings')
        d.start_timer.stop()
        try:
            d.session=SimpleNamespace(qa_index={'finding_count':123},choices=[('part-a','A')],
                                      coverage={},coverage_error='',qa_error='')
            d.show_summary=Mock()
            d.refresh=Mock()
            d._filling=True
            d.mode.setCurrentIndex(d.mode.findData('findings'))
            d.views.setCurrentIndex(1)
            d._filling=False
            d.show()
            with patch('app.document_workflow_v031_a7.coverage_summary',return_value='Syntetisk dekning'):
                d.show_page(fixture.query(status='all'))
            self.assertEqual(d.table.columnCount(),7)
            self.assertIn('1 av 123',d.review_summary.text())
            self.assertEqual(d.progress_bar.value(),0) # floor, not rounded 100 %
            key=d.table.selected()['key']
            d.priority_btn.click()
            self.assertIn(key,d.priorities)
            self.assertEqual(d.order.currentData(),'priority')
            self.assertFalse(d.batch_btn.isEnabled())
        finally:
            d.session=None;d.reject();parent.close();app.processEvents()
