import unittest
from importlib.util import find_spec
from app.combined_review_v031_a16 import annual_projection, scope_part, restpoints, preservation_counts
from app.review_context_v031_a15 import period_rows
from test_v031_a15_review_context import session


class ProjectionTests(unittest.TestCase):
    def test_separate_years_and_totals(self):
        rows, totals = annual_projection(period_rows(session()))
        by_year = {r['year']:r for r in rows}
        self.assertEqual(set(by_year), {'1999','2000','2001','2003'})
        self.assertEqual(by_year['2003']['folder'], 0)
        self.assertIsNone(by_year['2001']['folder'])
        self.assertEqual(by_year['2001']['journal'], 3)
        self.assertEqual(totals['folder'], 3)
        self.assertEqual(totals['journal'], 3)
        self.assertIsNone(totals['document_object'])

    def test_scope_never_inherits(self):
        rows, totals = annual_projection(period_rows(session(),'x'))
        self.assertEqual([r['year'] for r in rows], ['2002'])
        self.assertEqual(totals['folder'],2)
        self.assertIsNone(totals['journal'])
        self.assertEqual(annual_projection([])[0],())

    def test_scope_binding(self):
        self.assertEqual(scope_part({'scope_id':'extract','identity_verified':True}), '')
        self.assertEqual(scope_part({'scope_id':'part:x','native_id':'x','identity_verified':True}),'x')
        for b in ({'scope_id':'part:x','native_id':'y','identity_verified':True},
                  {'scope_id':'part:x','native_id':'x','identity_verified':False},
                  {'scope_id':'unassigned','identity_verified':False},None):
            self.assertIsNone(scope_part(b))

    def test_preservation_missing_parts_never_zero(self):
        report={'archive_parts':[{'archive_part':{'system_id':'x'},'screening_count':0},
                                {'archive_part':{'system_id':'y'},'screening_count':5}]}
        self.assertEqual(preservation_counts(report,'x')[0][1],0)
        self.assertEqual(preservation_counts(report,'')[0][1],5)
        del report['archive_parts'][1]['screening_count']
        self.assertIsNone(preservation_counts(report,'')[0][1])

    def test_restpoints_not_approval(self):
        b={'direct_unreviewed_count':0,'clarification_count':2,'blocked_record_count':None,
           'checklist_direct_control_count':4,'checklist_total':49,
           'period_assessment':{'status':'Godkjent','blocked':True}}
        rows=restpoints(b)
        self.assertEqual(rows[0][1:3],('0','Ingen registrert'))
        self.assertEqual(rows[1][1:3],('2','Oppfølging'))
        self.assertEqual(rows[2][1],'Ukjent')
        self.assertEqual(rows[3][1],'4 / 49')
        self.assertEqual(rows[4][1],'Ikke verifisert')
        self.assertEqual(rows[5][1],'Ikke registrert')


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeTests(unittest.TestCase):
    def test_period_panel_modes_and_scope_reset(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from gui_qt.review_period_v031_a16 import AnnualCounts
        app=QApplication.instance() or QApplication([])
        d=AnnualCounts()
        try:
            d.set_rows(period_rows(session()))
            self.assertEqual(d.table.topLevelItem(0).text(1),'3')
            d.mode.setCurrentIndex(1)
            self.assertTrue(d.table.isHidden())
            d.mode.setCurrentIndex(2)
            self.assertTrue(d.area.isHidden())
            d.set_rows(period_rows(session(),'x'))
            self.assertEqual(d.table.topLevelItem(0).text(1),'2')
            d.set_rows([])
            self.assertEqual(d.table.topLevelItemCount(),0)
        finally:d.close()
