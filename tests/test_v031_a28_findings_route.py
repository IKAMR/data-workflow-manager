"""Scope-preserving shortcuts; no new store or automatic checklist approval."""
import unittest
from importlib.util import find_spec
from types import SimpleNamespace

from app.extraction_home_v031_a5 import action_scope
from app.professional_review_v031_a6 import entry_cursor
from app.structure_review_v031_a8 import findings_context_rows
from app.review_context_v031_a15 import period_rows
from test_v031_a15_review_context import session


class FindingsRouteTests(unittest.TestCase):
    def test_scope_is_shared_for_findings_period_and_formats(self):
        parts=[{'id':'x','title':'Lik tittel'},{'id':'y','title':'Lik tittel'}]
        for key in ('quality','findings','period','formats'):
            self.assertEqual(action_scope(key,parts,1),'y')
            self.assertEqual(action_scope(key,parts,0),'x')
            self.assertEqual(action_scope(key,parts,None),'')
        for key in ('analysis','reports','classic','level:9'):
            self.assertEqual(action_scope(key,parts,1),'')
        self.assertEqual(action_scope('structure',parts,1,'x'),'x')

    def test_unresolved_selection_never_defaults_to_whole(self):
        for parts,index in (([{'id':''}],0),([{'id':'x'},{'id':'x'}],1),
                            ([{'id':'x'}],1),([{'id':'x'}],True)):
            for key in ('quality','findings','period','formats'):
                with self.assertRaises(ValueError):
                    action_scope(key,parts,index)

    def test_scoped_entry_ignores_bookmark_but_preserves_explicit_level(self):
        saved={'mode':'structure','part':'y','level':9,'group':'a'*64,'page':5}
        parts={'x':'X','y':'Y'}
        for mode,level in (('findings',0),('structure',0),('structure',8),('structure',9)):
            c=entry_cursor(saved,parts,mode=mode,part='x',level=level)
            self.assertEqual((c['mode'],c['part'],c['level'],c['group'],c['page']),
                             (mode,'x',level,'',0))
        self.assertEqual(entry_cursor(saved,parts,mode='structure',part='x')['level'],2)
        self.assertEqual(entry_cursor(saved,parts)['part'],'y')

    def test_compact_context_uses_same_scope_as_period_series(self):
        s=session()
        s.choices=[('x','X'),('y','Y')]
        s.inventory={'files':42}
        s.snapshot.report['archive_parts'][0]['folder_count']=2
        s.snapshot.report['archive_parts'][1]['folder_count']=5
        whole=findings_context_rows(s,'')
        scoped=findings_context_rows(s,'x')
        self.assertEqual(sum(r.group=='Arkivdeler' for r in whole),2)
        self.assertEqual(sum(r.group=='Arkivdeler' for r in scoped),1)
        self.assertEqual(next(r.value for r in scoped if r.label=='System-ID'),'x')
        self.assertTrue(all(r.sha in ('','hash') for r in scoped))
        self.assertEqual(next(r.value for r in period_rows(s,'x') if r.label.startswith('Mappe')),'2002 – 2002')
        with self.assertRaises(ValueError):findings_context_rows(s,'unknown')


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeRouteTests(unittest.TestCase):
    def test_findings_shortcuts_preserve_group_and_scope(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        parent=QWidget()
        d=GuidedReview(SimpleNamespace(job_id='J',name='Synthetic'),None,parent,
                       guard=lambda:True,open_unassigned=lambda s:None)
        d.start_timer.stop()
        try:
            d.mode.setCurrentIndex(d.mode.findData('findings'))
            d.part.addItem('X','x');d.part.setCurrentIndex(d.part.findData('x'))
            d.group='a'*64
            d._actions()
            self.assertFalse(d.views.tabBar().isHidden())
            self.assertFalse(d.references.isHidden())
            self.assertFalse(d.puids.isHidden())
            self.assertFalse(d.unassigned_action.isHidden())
            d.views.setCurrentIndex(0)
            d.content_tabs.setCurrentIndex(2)
            d.views.setCurrentIndex(1)
            self.assertEqual((d.group,d.part.currentData()),('a'*64,'x'))
            d.mode.setCurrentIndex(d.mode.findData('structure'))
            d._actions()
            self.assertTrue(d.unassigned_action.isHidden())
        finally:
            d.close();parent.close()
