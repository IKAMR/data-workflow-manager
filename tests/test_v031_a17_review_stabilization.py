"""MP-08: scope selection is explicit and the native workbench remains read-only."""
import os
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import patch, Mock

from app.combined_review_v031_a16 import exact_scope_row, restpoints
from app.review_context_v031_a15 import period_rows
from test_v031_a15_review_context import session as period_session


class ScopeSelectionTests(unittest.TestCase):
    def test_filter_does_not_retarget(self):
        ids=['extract','part:A','part:B','unassigned']
        self.assertEqual(exact_scope_row(ids,'part:A'),1)
        self.assertEqual(exact_scope_row(['extract','part:B'],'part:A'),-1)
        self.assertEqual(exact_scope_row(['part:B'],'extract'),-1)
        self.assertEqual(exact_scope_row([], 'part:A'),-1)
        self.assertEqual(exact_scope_row(['part:A','part:A'],'part:A'),-1)

    def test_document_references_have_separate_route(self):
        routes=[r[3] for r in restpoints({})]
        self.assertIn('references',routes)
        self.assertIn('formats',routes)
        self.assertNotEqual(routes.index('references'),routes.index('formats'))


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeStabilizationTests(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        self.app=QApplication.instance() or QApplication([])

    def test_scope_filter_refresh_and_guard(self):
        from PySide6.QtCore import Qt
        from gui_qt.combined_review_v031_a16 import CombinedReview
        from gui_qt.professional_status_v027_a33 import ProfessionalStatusDialog
        from noark5_workflow.reporting.professional_status_v027_a33 import _bucket, _finalize
        buckets={key:_bucket(key,title,native,verified=key!='unassigned')
                 for key,title,native in [('extract','Hele uttrekket',''),('part:A','Arkivdel A','A'),
                                           ('part:B','Arkivdel B','B'),('unassigned','Uavklart','')]}
        for b in buckets.values():b['checklist_direct_control_count']=0
        scopes=_finalize(buckets,[{'scope_id':'part:A'},{'scope_id':'part:B'}],49)
        model=dict(complete=True,depot_sha256='hash',depot_report_relative='report.json',job_uid='uid',
                   job_id='JOB-1',job_name='Syntetisk',created_utc='now',scopes=scopes,records=[],
                   checklist_historical_count=0,unlinked_metadata_collections=[],limitations=[])
        s=SimpleNamespace(snapshot=SimpleNamespace(work='Work',job_uid='uid',report={'archive_parts':[
                              {'archive_part':{'system_id':'A'}},{'archive_part':{'system_id':'B'}}]}),
                          qa_snapshot={},qa_index={},report_rel='report.json',report_sha='hash',
                          inventory={},professional={})
        with patch.object(ProfessionalStatusDialog,'_start'), \
             patch('gui_qt.combined_review_v031_a16.count_rows',return_value=[]), \
             patch('gui_qt.combined_review_v031_a16.period_rows',return_value=[]), \
             patch('app.document_workflow_v031_a7.chain_summary',return_value='Dokumenter'), \
             patch('app.document_workflow_v031_a7.coverage_summary',return_value='Dekning'), \
             patch('gui_qt.combined_review_v031_a16.check_revision'):
            route=Mock()
            d=CombinedReview(None,s,part='A',guard=lambda:True,route=route)
            try:
                d._ready(model)
                self.assertEqual(d.checked_part(),'A')
                self.assertIs(s.professional,model)
                self.assertFalse(d.report_btn.isEnabled())
                self.assertTrue(d.summary.isColumnHidden(3))
                d.full_columns.setChecked(True)
                self.assertFalse(d.summary.isColumnHidden(3))
                d.search_scope.setText('Arkivdel B')
                self.assertIsNone(d.bucket())
                self.assertEqual(d.scope_id,'part:A')
                self.assertFalse(d.decision.isEnabled())
                self.assertFalse(d.report_btn.isEnabled())
                self.assertEqual(d.rest.rowCount(),0)
                self.assertEqual(d.records.rowCount(),0)
                d.search_scope.clear()
                self.assertEqual(d.checked_part(),'A')
                d.search_scope.setText('Arkivdel B')
                d.summary.selectRow(0)
                self.assertEqual(d.checked_part(),'B')
                with self.assertRaises(ValueError):d.checked_part(expected='A')
                d.open_point(next(i for i in range(d.rest.rowCount())
                                  if d.rest.item(i,0).data(Qt.ItemDataRole.UserRole)=='records'))
                self.assertTrue(d.blocked_only.isChecked())
                d.open_point(next(i for i in range(d.rest.rowCount())
                                  if d.rest.item(i,0).data(Qt.ItemDataRole.UserRole)=='checklist'))
                self.assertFalse(d.blocked_only.isChecked())
                self.assertEqual(d.record_family.currentData(),'Depotets sjekkliste')
                d._failed('Syntetisk feil')
                self.assertEqual(s.professional,{})
                self.assertFalse(d.decision.isEnabled())
                # A pending close requests interruption without a blocking wait.
                worker=Mock()
                d.worker=worker
                with patch.object(ProfessionalStatusDialog,'done') as close:
                    d.reject()
                    worker.requestInterruption.assert_called_once()
                    close.assert_not_called()
                    worker.wait.assert_not_called()
                    d._finished()
                    close.assert_called_once()
                    worker.deleteLater.assert_called_once()
                    self.assertIsNone(d.worker)
                d._close_result=None
            finally:
                d.close();self.app.processEvents()

    def test_annual_totals_visible_in_diagram_and_reset(self):
        from gui_qt.review_period_v031_a16 import AnnualCounts
        pane=AnnualCounts()
        try:
            pane.set_rows(period_rows(period_session()))
            pane.mode.setCurrentIndex(1)
            self.assertIn('Mapper: 3',pane.sum_note.text())
            self.assertIn('SHA-256: hash',pane.checks['folder'].toolTip())
            pane.checks['folder'].setChecked(False)
            self.assertNotIn('Mapper:',pane.sum_note.text())
            pane.set_rows([])
            self.assertIn('Ingen lagret',pane.sum_note.text())
            self.assertNotIn('hash',pane.checks['folder'].toolTip())
        finally:pane.close()
