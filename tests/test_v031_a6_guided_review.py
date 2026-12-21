import ast
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace

from app import professional_review_v031_a6 as model
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, finding_key, load_review_events
from app.validation_findings_v031_a4 import save_existing
from app.validation_workspace_v030_a1 import Session
from hashlib import sha256


class GuidedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'index.sqlite'
        self.rows=[]
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute('CREATE TABLE findings (ordinal INTEGER, finding_key TEXT,source TEXT,severity TEXT,priority INTEGER,test_id TEXT,payload TEXT)')
            for i in range(123):
                row=dict(source='Arkade 5',test_id='N5.32' if i<111 else 'N5.04',
                         severity='ERROR' if i<111 else 'WARNING',
                         message='File ref' if i<111 else 'Archive',
                         source_ref='evidence.json',file=f'file-{i}',
                         archive_part_id='part-a' if i%2==0 else 'part-b')
                if i==122:row['archive_part_id']='unknown'
                row['finding_key']=finding_key(row);self.rows.append(row)
                conn.execute('INSERT INTO findings VALUES (?,?,?,?,?,?,?)',
                             (i,row['finding_key'],row['source'],row['severity'],0 if i<111 else 1,row['test_id'],json.dumps(row)))
            conn.commit()
        self.reviews={self.rows[0]['finding_key']:{'status':'context_documented','comment':'synthetic'},
                      self.rows[1]['finding_key']:{'status':'requires_clarification','comment':'synthetic'}}

    def query(self, **kw):
        return model.query(self.db,parts={'part-a':'A','part-b':'B'},mapping={},version='5.0',
                           reviews=self.reviews,**kw)

    def test_both_routes_same_keys_and_status(self):
        all_rows=self.query(status='all',grouped=False)
        by_structure=self.query(status='all',grouped=False,level=8)
        self.assertEqual(all_rows['rows'][0]['finding_key'],by_structure['rows'][0]['finding_key'])
        self.assertEqual(by_structure['rows'][0]['review_status'],'context_documented')
        self.assertEqual(by_structure['rows'][0]['review_comment'],'synthetic')
        self.assertEqual(self.query(status='all',level=9)['scope_total'],111)
        self.assertEqual(all_rows['scope_total'],123) # never sum level totals
        self.assertEqual(self.query(status='all',level=8)['scope_total'],111)
        self.assertEqual(self.query(status='all',part='part-a')['scope_total'],61)

    def test_groups_filters_and_pages(self):
        groups=self.query()
        self.assertEqual(groups['scope_total'],123)
        self.assertEqual(groups['reviewed'],2)
        self.assertEqual(groups['unreviewed'],121)
        self.assertEqual(groups['clarification'],1)
        self.assertEqual(groups['total'],2)
        group=groups['rows'][0]['key']
        first=self.query(group=group,grouped=False)
        self.assertEqual(first['total'],110)
        self.assertEqual(first['rows'][0]['finding_key'],self.rows[1]['finding_key'])
        self.assertEqual(len(first['rows']),50)
        last=self.query(group=group,grouped=False,page=999)
        self.assertEqual(last['page'],2);self.assertEqual(len(last['rows']),10)
        anchored=self.query(group=group,grouped=False,anchor=self.rows[110]['finding_key'])
        self.assertEqual(anchored['page'],2)
        self.assertEqual(anchored['rows'][-1]['finding_key'],self.rows[110]['finding_key'])
        self.assertEqual(self.query(status='new',grouped=False)['total'],121)
        self.assertEqual(self.query(status='reviewed',grouped=False)['total'],2)
        self.assertEqual(self.query(status='clarification',grouped=False)['total'],1)
        self.assertEqual(self.query(status='done',grouped=False)['total'],1)
        self.assertEqual(self.query(status='all',severity='WARNING',grouped=False)['total'],12)

    def test_global_order_and_read_only(self):
        before=self.db.read_bytes()
        for order in ('severity','level','part','source','original'):
            self.assertEqual(self.query(order=order,status='all',grouped=False)['total'],123)
            self.assertEqual(self.query(order=order,status='all')['total'],2)
        self.assertEqual(self.query(order='part',status='all',grouped=False)['rows'][0]['archive_part_id'],'part-a')
        self.assertEqual(self.db.read_bytes(),before)
        self.assertNotIn('unknown', [r['_validation_part_id'] for r in self.query(status='all',grouped=False,page=2)['rows']])
        with self.assertRaises(ValueError):self.query(part='unknown')
        with self.assertRaises(ValueError):self.query(order='DROP TABLE')

    def test_cursor_is_revision_bound_and_sanitized(self):
        s=SimpleNamespace(report_sha='report-a',qa_index={'job_uid':'uid','index_sha256':'index'})
        before=model.preference_key(s);s.report_sha='report-b'
        self.assertNotEqual(before,model.preference_key(s))
        s.qa_index={};s.snapshot=SimpleNamespace(job_uid='uid-a')
        before=model.preference_key(s);s.snapshot.job_uid='uid-b'
        self.assertNotEqual(before,model.preference_key(s))
        raw={'mode':'findings','part':'part-a','level':8,'page':2,'key':'a'*64,'group':'b'*64,
             'status':'done','severity':'ERROR','order':'part','comment':'not stored'}
        self.assertEqual(model.safe_cursor(json.dumps(raw),{'part-a'})['key'],'a'*64)
        self.assertNotIn('comment',model.safe_cursor(raw,{'part-a'}))
        invalid=model.safe_cursor({'part':[],'page':-1,'key':'bad','status':'bad'}, {})
        self.assertEqual(invalid['part'],'');self.assertEqual(invalid['page'],0);self.assertEqual(invalid['key'],'')
        self.assertEqual(invalid['status'],'open')

    def test_unknown_and_invalid_rows(self):
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute("UPDATE findings SET payload=? WHERE ordinal=0", (json.dumps({**self.rows[0],'message':'changed'}),));conn.commit()
        with self.assertRaises(ValueError):self.query(grouped=False,status='all')

    def test_real_index_and_review_shared_by_routes(self):
        work=Path(self.tmp.name)
        (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic'}))
        report=work/'report.json';report.write_text('{}')
        digest=sha256(report.read_bytes()).hexdigest()
        original=dict(self.rows[0]);original.pop('finding_key')
        original['source_ref']='report.json'
        snap={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
              'work_identity':{'job_uid':'synthetic'},
              'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':digest}],
              'findings':[original],'findings_complete':True,'full_finding_count':1}
        index=build_paged_index(work,snap)
        session=Session(SimpleNamespace(work=work),'report.json',digest,'5.0',[('part-a','A')],0,{},qa_index=index)
        group=model.page(session,level=8)['rows'][0]['key']
        finding=model.page(session,level=8,group=group,grouped=False)['rows'][0]
        self.assertEqual(finding['finding_key'],finding_key(original))
        user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'})
        save_existing(session,finding,status='context_documented',comment='Synthetic reviewed',
                      user=user,include_in_ks=True,include_in_depot=False)
        self.assertEqual(model.page(session,level=9,grouped=False)['total'],0)
        viewed=model.page(session,level=0,status='reviewed',grouped=False)['rows'][0]
        self.assertEqual(viewed['review_comment'],'Synthetic reviewed')
        self.assertEqual(viewed['review_status'],'context_documented')
        self.assertEqual(len(load_review_events(work,index)),1)
        self.assertEqual(index['finding_count'],1)
        report.write_text('changed')
        with self.assertRaises(ValueError):model.page(session,level=8)

    def test_guided_navigation_does_not_shadow_qt_geometry(self):
        path = Path(__file__).resolve().parents[1] / 'gui_qt/professional_review_v031_a6.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        cls = next(node for node in tree.body
                   if isinstance(node, ast.ClassDef) and node.name == 'GuidedReview')
        methods = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}
        self.assertIn('move_finding', methods)
        reserved = {'move', 'resize', 'geometry', 'size', 'result', 'parent', 'layout'}
        self.assertFalse(methods & reserved)
        assigned = {node.attr for node in ast.walk(cls)
                    if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
                    and isinstance(node.value, ast.Name) and node.value.id == 'self'}
        self.assertFalse(assigned & reserved)

    @unittest.skipUnless(find_spec('PySide6') is not None,'PySide6 ikke installert')
    def test_native_dialog_navigation(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from PySide6.QtTest import QTest
        from unittest.mock import patch
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        host=QWidget();host.config=None
        session=SimpleNamespace(version='5.0',report_rel='report.json',report_sha='report',
            qa_index={'index_sha256':'a','job_uid':'uid','finding_count':123},choices=[('part-a','A'),('part-b','B')],
            snapshot=SimpleNamespace(work=Path('work'),job_id='JOB-001',job_uid='uid',metadata={},report={'summary':{},'archive_parts':[{'archive_part':{'system_id':'part-a'}},{'archive_part':{'system_id':'part-b'}}]}),
            inventory={},coverage={},qa_error='',coverage_error='',document_meta={},professional={},assessment_status={},qa_snapshot={},refresh_assessments=lambda c:{},scope_bucket=lambda part:None)
        t=SimpleNamespace(job_id='JOB-001',name='Synthetic',uid='uid',work='work')
        def wait(d):
            for _ in range(300):
                if d.worker is None and d._page_result is not None:return
                app.processEvents();__import__("time").sleep(.01)
            self.fail('Guided review did not finish')
        def page(s,**kw):
            kw.pop('cancelled',None)
            return self.query(**kw)
        with patch('app.validation_workspace_v030_a1.load_session',return_value=session),patch.object(model,'page',side_effect=page),patch('app.document_workflow_v031_a7.reference_summary',return_value=None),patch('app.validation_workspace_v030_a1.check_revision'),patch('app.validation_workspace_v030_a1.load_scope',return_value={1:[model.validation.Row('Hovedtall','Arkiv','1','Lagret')],8:[model.validation.Row('Hovedtall','Dokumentobjekter','2','Lagret')]}):
            d=GuidedReview(t,None,host,guard=lambda:True,mode='findings')
            d.move(10,20)  # same native QWidget overload as the global window-position controller
            d.show()
            wait(d);self.assertEqual(d._page_result['scope_total'],123);self.assertEqual(d.views.currentIndex(),1)
            d.open_selected();wait(d)
            self.assertTrue(d.group);self.assertEqual(d.table.selected()['finding_key'],self.rows[1]['finding_key'])
            d.next.click();self.assertEqual(d.table.selected()['finding_key'],self.rows[2]['finding_key'])
            d.mode.setCurrentIndex(d.mode.findData('structure'));wait(d)
            self.assertEqual(d.views.currentIndex(),0);self.assertEqual(d.content_table.topLevelItemCount(),7)
            self.assertFalse(d.status_filter.isVisible())
            d.views.setCurrentIndex(1);self.assertTrue(d.status_filter.isVisible())
            d.level.setCurrentIndex(d.level.findData(8));wait(d)
            self.assertEqual(d._page_result['scope_total'],111)
            self.assertEqual(d.views.currentIndex(),0);self.assertEqual(d.content_table.topLevelItemCount(),1)
            self.assertTrue(d.references.isVisible())
            self.assertFalse(d.puids.isVisible())
            self.assertTrue(d.objects.isVisible())
            self.assertIn('manglende',d.summary.text())
            self.assertIn('Mangler',d.coverage_note.text())
            d.level.setCurrentIndex(d.level.findData(9));wait(d)
            self.assertTrue(d.references.isVisible());self.assertFalse(d.objects.isVisible())
            self.assertTrue(d.puids.isVisible())
            # Pure navigation with the existing specialist must not reload or
            # shift the selected structural level. The specialist itself is
            # separately tested with its real MIN/MAX widgets in a7.
            from unittest.mock import MagicMock
            from PySide6.QtCore import Qt
            specialist=MagicMock()
            specialist.meta=None
            specialist.authority.findData.return_value=-1
            specialist.windowState.return_value=Qt.WindowState.WindowNoState
            prior=(d.level.currentData(),d.part.currentData(),d.views.currentIndex(),d.status.text())
            with patch('gui_qt.individual_analysis_v027_a46.Noark5ControlWorkspaceV46',return_value=specialist), \
                 patch('gui_qt.professional_review_v031_a6.exec_guided',side_effect=lambda d,*_,**kw:d.exec()), \
                 patch('app.document_workflow_v031_a7.format_table',return_value=[]), \
                 patch.object(d,'refresh',wraps=d.refresh) as refreshed:
                d.puids.click();wait(d)
                specialist.exec.assert_called_once()
                specialist.configure_guided_entry.assert_called_once()
                refreshed.assert_not_called()
            self.assertEqual(prior,(d.level.currentData(),d.part.currentData(),d.views.currentIndex(),d.status.text()))
            d.level.setCurrentIndex(d.level.findData(7));wait(d)
            self.assertFalse(d.references.isVisible());self.assertFalse(d.puids.isVisible())
            self.assertTrue(d.objects.isVisible())
            d.reject();self.assertFalse(d.isVisible())
            d.deleteLater()
