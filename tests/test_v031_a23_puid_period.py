"""A23: evidence-bound PUID reuse and separate yearly period comparisons."""
import os
import unittest
from importlib.util import find_spec
from unittest.mock import patch
from app import document_index_v027_a29 as a29
from app.review_context_v031_a15 import period_comparisons, period_assessment_label
try:
    import test_v031_a10_document_register as register_fixture
    from test_v031_a15_review_context import session
except ImportError:
    from tests import test_v031_a10_document_register as register_fixture
    from tests.test_v031_a15_review_context import session


class PeriodTests(unittest.TestCase):
    def test_whole_and_exact_parts_no_inherited_years_or_decisions(self):
        s=session()
        s.professional={'scopes':[{'scope_id':'extract','period_assessment':{'status':'Godkjent'}},
                                 {'scope_id':'part:x','period_assessment':None}]}
        root,x,y=period_comparisons(s)
        self.assertEqual((root['first'],root['last'],root['outside']),('1999','2001',['1999']))
        self.assertEqual((x['first'],x['last'],x['outside']),('2002','2002',[]))
        self.assertEqual(y['first'],'2018')
        self.assertIn('mangler',y['status'])
        self.assertEqual(len(root['items']),5)
        self.assertEqual(root['missing'],3)
        self.assertEqual(period_assessment_label(root),'Godkjent')
        self.assertEqual(period_assessment_label(x),'Ikke registrert')
        self.assertEqual(period_assessment_label(y),'Ikke verifisert')
        self.assertEqual(period_comparisons(s,'x'),[x])
        with self.assertRaises(ValueError):period_comparisons(s,'invalid')

    def test_duplicate_identity_and_empty_years(self):
        s=session()
        s.snapshot.report['archive_parts'].append(s.snapshot.report['archive_parts'][0])
        rows=period_comparisons(s)
        self.assertEqual(len([r for r in rows if r['scope'].startswith('unresolved:')]),2)
        self.assertFalse(any(r['scope']=='part:x' for r in rows))
        s.snapshot.report['period_reconciliation']['observed_series']={'folder_created':{'counts':{'2000':0}}}
        root=period_comparisons(s)[0]
        self.assertIsNone(root['first'])
        self.assertEqual(root['status'],'Ikke dokumentert')

class PuidTests(unittest.TestCase):
    def test_verification_offline_and_missing_reason(self):
        f=register_fixture.RegisterTests();f.setUp()
        self.addCleanup(f.doCleanups)
        state,meta,reason=a29.register_status(f.f.snapshot,f.inventory)
        self.assertEqual(state,'missing_or_stale')
        self.assertIsNone(meta)
        self.assertTrue(reason)
        expected=a29.build_document_index(f.f.snapshot,inventory=f.inventory)
        f.f.source.rename(f.f.root/'offline')
        with patch.object(a29.a6,'_source_root',side_effect=AssertionError('Source read')):
            self.assertEqual(a29.register_status(f.f.snapshot,f.inventory)[:2],('ready',expected))
            with (f.f.run_dir/'siegfried_files.jsonl').open('ab') as stream:stream.write(b'\n')
            self.assertEqual(a29.register_status(f.f.snapshot,f.inventory)[0],'blocked')
        self.assertEqual(a29.register_status(f.f.snapshot,{})[0],'missing_input')

@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeTests(unittest.TestCase):
    def test_matrix_and_work_only_worker(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from gui_qt.review_period_v031_a16 import PeriodMatrix
        from gui_qt.workshop_analysis_v027_a29 import DocumentWorkerV29
        app=QApplication.instance() or QApplication([])
        table=PeriodMatrix()
        table.set_comparisons(period_comparisons(session()))
        self.assertEqual(table.topLevelItemCount(),3)
        self.assertEqual(table.topLevelItem(0).childCount(),5)
        self.assertEqual(table.topLevelItem(0).text(5),'1999')
        w=DocumentWorkerV29(None,reuse_only=True,inventory={'selected':True})
        with patch.object(a29,'register_status',return_value=('missing_or_stale',None,'Mangler')) as status, \
             patch('gui_qt.workshop_analysis_v027_a29.build_document_index') as build:
            w.run()
            status.assert_called_once()
            build.assert_not_called()
            self.assertEqual(w.reuse_reason,'Mangler')
        table.deleteLater();w.deleteLater()
