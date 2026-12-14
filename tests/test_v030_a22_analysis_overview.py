"""Synthetic regression for exact scope and guided KS filters."""
from __future__ import annotations
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from app.analysis_overview_v030_a22 import build_overview,exact_parts,years_for_part
from app.validation_workspace_v030_a1 import Row


class OverviewTests(unittest.TestCase):
    def setUp(self):
        part=lambda uid: {'archive_part':{'system_id':uid,'title':'Same title',
                                           'document_medium':'synthetic','archive_period_start_date':'2010-01-01'},
                          'folder_count':0,'registration_count':2,
                          'yearly_volume':{'folder':{'2011':0},'registration':{'2012':2},'journal':{}}}
        self.report={'technical_validation':{'status':'ok'},'archive_parts':[part('A'),part('B'),part('B'),part('')]}
        shot=SimpleNamespace(report=self.report,metadata={'current':{'system':'Test','period_start':'2010'}},job_id='JOB-TEST',job_name='Synthetic')
        review={'scope_id':'extract','identity_verified':True,'finding_count':3,'direct_unreviewed_count':1,
                'direct_reviewed_count':2,'clarification_count':1,'collection_linked_count':2}
        self.session=SimpleNamespace(snapshot=shot,version='5.0',professional={'depot_sha256':'a'*64,
                'scopes':[review,{**review,'scope_id':'part:A','finding_count':0,'direct_unreviewed_count':0,'clarification_count':0}]},
                report_sha='a'*64,report_rel='report.json',qa_error='',coverage_error='')
        self.rows={0:[Row('Hovedtall','Arkiv','1','Lagret',target=1,source='r',sha='a'*64),
                      Row('Hovedtall','Mapper','0','Lagret',target=5)]}
    def test_unique_scope_and_unknown_duplicate(self):
        m=build_overview(self.session,self.rows)
        self.assertEqual([p['part_id'] for p in m['parts']],['A',None,None,None])
        self.assertEqual(m['parts'][0]['review']['finding_count'],0)
        self.assertIsNone(m['parts'][1]['review']['finding_count'])
        self.assertEqual(m['review']['finding_count'],3)
        self.assertEqual(m['priorities'][0][0],'ks')
        self.assertIsNone(m['approval'])
        with self.assertRaises(ValueError):build_overview(self.session,self.rows,'B')
    def test_periods_and_levels_not_inferred(self):
        m=build_overview(self.session,self.rows,'A')
        self.assertEqual(len(m['levels']),9)
        self.assertEqual(m['levels'][4]['value'],'0')
        self.assertEqual(m['levels'][8]['value'],'Ukjent')
        self.assertEqual(m['parts'][0]['declared_start'],'2010-01-01')
        yrs=m['parts'][0]['years']
        self.assertEqual(yrs[0]['state'],'no_dated_observations')
        self.assertEqual(yrs[1]['first'],'2012')
        self.assertEqual(yrs[2]['state'],'unknown')
        self.assertIsNone(yrs[2]['first'])
        self.assertIsNone(m['parts'][0]['counts']['journalpost_count'])
    def test_stale_status_never_inherited(self):
        self.session.professional['depot_sha256']='b'*64
        m=build_overview(self.session,self.rows)
        self.assertIsNone(m['review']['finding_count'])
        self.assertEqual(m['priorities'][0][0],'reload')
    def test_bad_count_and_dates_unknown(self):
        for raw in ({'2012':True},{'garbage':1},{'2012':-1}):
            self.assertEqual(years_for_part({'yearly_volume':{'folder':raw}})[0]['state'],'unknown')
        self.assertEqual(exact_parts([{'system_id':' '},{'system_id':'A'}])[0][1],None)
    def test_separate_part_review_not_extract_rollup(self):
        m=build_overview(self.session,self.rows,'A')
        self.assertEqual(m['review']['finding_count'],0)
        self.assertEqual(m['priorities'][0][0],'professional')


    def test_native_overview_selection_if_available(self):
        import importlib.util,os
        if not importlib.util.find_spec('PySide6'): self.skipTest('Native PySide6 ikke installert')
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication,QDialog,QComboBox
        from gui_qt.analysis_overview_v030_a22 import OverviewPanel
        app=QApplication.instance() or QApplication([])
        owner=QDialog();owner.worker=None;owner.scope=QComboBox(owner)
        owner.scope.addItem('Hele uttrekket','');owner.scope.addItem('Arkivdel A','A')
        panel=OverviewPanel(owner)
        try:
            panel.refresh(self.session,self.rows,'')
            self.assertEqual(panel.levels.rowCount(),9)
            self.assertEqual(panel.parts.rowCount(),4)
            panel.parts.sortItems(0,Qt.SortOrder.DescendingOrder)
            n=next(i for i in range(panel.parts.rowCount()) if panel.parts.item(i,0).data(Qt.ItemDataRole.UserRole)==0)
            panel.parts.selectRow(n);panel.open_part()
            self.assertEqual(owner.scope.currentData(),'A')
            panel.part_filter.setCurrentIndex(panel.part_filter.findData('identity'))
            self.assertEqual(panel.parts.rowCount(),3)
            panel.parts.selectRow(0);panel.open_part()
            self.assertEqual(owner.scope.currentData(),'A')
            panel.clear();self.assertEqual(panel.parts.rowCount(),0)
            self.assertFalse(panel.next_action.isEnabled())
        finally:
            owner.close()

class GuidedFilterTests(unittest.TestCase):
    def test_real_sql_exact_filters_and_pages(self):
        from noark5_workflow.reporting import qa_paged_review_v023_a12 as qa
        with TemporaryDirectory() as tmp:
            root=Path(tmp); db=root/'synthetic.sqlite'
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute('CREATE TABLE findings(finding_key TEXT,severity TEXT,source TEXT,test_id TEXT,search_text TEXT,priority INT,ordinal INT,payload TEXT)')
                for i,part in enumerate(('A','A','AB',None)):
                    key=f'key{i}'
                    row={'finding_key':key,'archive_part_id':part,'source':'test'}
                    conn.execute('INSERT INTO findings VALUES(?,?,?,?,?,?,?,?)',(key,'ERROR','test','T','text',0,i,json.dumps(row)))
            # The transaction context commits but does not close the connection.
            # Assert closure on every platform, before Windows removes the fixture.
            with self.assertRaises(sqlite3.ProgrammingError):
                conn.execute('SELECT 1')
            reviews={'key0':{'status':'requires_clarification'},'key1':{'status':'accepted'},'key2':{'status':'requires_clarification'}}
            with patch.object(qa,'_open_index',return_value=(root,db)):
                page=qa.review_page(root,{'finding_count':4},archive_part_id='A',reviews=reviews,page_size=1)
                self.assertEqual((page['total'],page['total_all'],page['pages']),(2,4,2))
                p=qa.review_page(root,{'finding_count':4},archive_part_id='A',reviewed='clarification',reviews=reviews)
                self.assertEqual([r['finding_key'] for r in p['rows']],['key0'])
                p=qa.review_page(root,{'finding_count':4},reviewed='pending',reviews=reviews)
                self.assertEqual([r['finding_key'] for r in p['rows']],['key3'])
                p=qa.review_page(root,{'finding_count':4},archive_part_id="A' OR 1=1 --",reviews=reviews)
                self.assertEqual(p['total'],0)
            # Also check that the API has released its read handles (Windows).
            db.unlink()
            self.assertFalse(db.exists())
