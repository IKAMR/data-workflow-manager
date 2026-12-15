"""Regression coverage for a13 structure overview and thematic route."""
import os
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import Mock

from app.review_overview_v031_a13 import overview_rows, adjacent_level, analysis_part_index, FOCUS
from app.validation_workspace_v030_a1 import Row, LEVELS

class OverviewTests(unittest.TestCase):
    def test_all_levels_and_edges(self):
        self.assertEqual(set(FOCUS),set(range(len(LEVELS))))
        self.assertEqual([adjacent_level(i,1) for i in range(10)],list(range(1,10))+[9])
        self.assertEqual([adjacent_level(i,-1) for i in range(10)],[0]+list(range(9)))

    def test_overview_is_selection_of_original_rows(self):
        for level,groups in FOCUS.items():
            headline=Row('Hovedtall','Antall','Ukjent','Ikke dokumentert','missing',target=level)
            focus=Row(groups[0] if groups else 'Leveranseidentitet','Eksempel','0','Lagret verdi',source='report.json',sha='digest',target=level)
            unrelated=Row('Annet','Detaljer','123','Lagret verdi',target=level)
            rows=[headline,focus,unrelated]
            result=overview_rows(rows,level)
            self.assertEqual(result,[headline,focus])
            self.assertIs(result[1],focus)
            self.assertEqual(result[0].value,'Ukjent')
            self.assertEqual(len(rows),3)

    def test_scope_by_id_not_title_or_ordinal(self):
        def part(id):return {'archive_part':{'title':'Lik tittel','system_id':id}}
        snap=SimpleNamespace(parts=(part('one'),part('two')))
        self.assertIsNone(analysis_part_index(snap,''))
        self.assertEqual(analysis_part_index(snap,'two'),1)
        with self.assertRaises(ValueError):analysis_part_index(snap,'missing')
        with self.assertRaises(ValueError):analysis_part_index(SimpleNamespace(parts=(part('one'),part('one'))),'one')

@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeWorkbenchTests(unittest.TestCase):
    def test_level_menu_next_previous_and_retained_analysis_context(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        parent=QWidget()
        target=SimpleNamespace(job_id='SYNTHETIC',name='Example')
        route=Mock()
        dialog=GuidedReview(target,'profile',parent,guard=lambda:True,open_analysis=route)
        dialog.start_timer.stop()
        try:
            dialog.session=SimpleNamespace(qa_index={})
            dialog.show_summary=Mock()
            dialog.refresh=Mock()
            dialog._actions()
            dialog.level_menu.setCurrentRow(4)
            self.assertEqual(dialog.level.currentData(),4)
            dialog._actions()
            dialog.next_level.click()
            self.assertEqual(dialog.level.currentData(),5)
            dialog._actions()
            self.assertEqual(dialog.level_menu.currentRow(),5)
            dialog.level_menu.setCurrentRow(1)
            dialog._actions()
            dialog.prev_level.click()
            self.assertEqual(dialog.level.currentData(),0)
            dialog._actions()
            dialog.open_analysis()
            route.assert_called_once_with(dialog.session,'')
            self.assertEqual(dialog.level.currentData(),0)
            dialog.open_metrics()
            self.assertEqual(dialog.content_tabs.currentIndex(),1)
        finally:
            dialog.session=None
            dialog.reject()
            parent.close()
            app.processEvents()
