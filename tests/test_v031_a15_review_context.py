import os
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import Mock
from app.review_context_v031_a15 import period_rows, context_rows
from app.validation_workspace_v030_a1 import Row


def session():
    def series(counts):
        return {'counts':counts}
    report={'archive_parts':[{'archive_part':{'system_id':'x','title':'Lik tittel',
        'archive_period_start_date':'2001-01-01','archive_period_end_date':'2002-12-31'}},
        {'archive_part':{'system_id':'y','title':'Lik tittel'}}],
        'period_reconciliation':{'declared_period':{'start_date':'2000-01-01','end_date':'2010-12-31'},
        'observed_series':{'folder_created':series({'1999':1,'2000':2,'2003':0}),
            'journal_date_archive_structure':series({'2001':3}),
            'running_journal':series({'2001':4}), 'public_journal':series({'2001':2}),
            'change_log':series({'2025':4})},
        'archive_parts':[{'archive_part':{'system_id':'x'},'metrics':{'folder_created':series({'2002':2})}},
                         {'archive_part':{'system_id':'y'},'metrics':{'folder_created':series({'2018':5})}}],
        'findings':[{'category':'journal_cross_source_reconciliation','status':'review','summary':'Ulik'}]}}
    return SimpleNamespace(snapshot=SimpleNamespace(report=report,metadata={'current':{'period_start':'1990','period_end':'2009'}}),
                           report_rel='report.json',report_sha='hash')


class ReviewContextTests(unittest.TestCase):
    def test_independent_declarations_and_observations(self):
        rows=period_rows(session())
        self.assertEqual(rows[0].sha,'')
        self.assertIn('1990',rows[0].value)
        self.assertEqual(rows[1].sha,'hash')
        folder=next(r for r in rows if r.label.startswith('Mappe'))
        self.assertEqual(folder.value,'1999 – 2000')
        self.assertIn('2003: 0',folder.detail)
        self.assertIn('utenfor oppgitte ytterår: 1999',folder.detail)
        log=next(r for r in rows if r.label.startswith('Endringslogg'))
        self.assertNotIn('utenfor oppgitte',log.detail)
        self.assertEqual(rows[-1].value,'Rapportert ulik')

    def test_selected_archive_part_never_inherits_global_journals(self):
        rows=period_rows(session(),'x')
        self.assertEqual(next(r for r in rows if r.label.startswith('Mappe')).value,'2002 – 2002')
        self.assertFalse(any('2018' in r.value or '1990' in r.value for r in rows))
        self.assertTrue(all(r.status=='Utenfor valgt omfang' for r in rows if r.group=='Separate kildefiler'))
        self.assertFalse(any(r.group=='Journalavstemming' for r in rows))
        with self.assertRaises(ValueError):period_rows(session(),'missing')

    def test_missing_and_invalid_series_never_zero(self):
        s=session()
        s.snapshot.report['period_reconciliation']['observed_series']['running_journal']={'counts':{}}
        self.assertEqual(period_rows(s)[-1].value,'Ikke dokumentert')
        s.snapshot.report['period_reconciliation']['observed_series']['folder_created']={'counts':{'2000':True}}
        self.assertEqual(next(r for r in period_rows(s) if r.label.startswith('Mappe')).category,'missing')

    def test_context_preserves_source_and_unknown_and_deduplicates(self):
        a=Row('Original','Antall','0','Lagret verdi',source='evidence',sha='digest',test_id='kdrs.f08',raw_preview=0)
        b=Row('Journal','Journal','12','Lagret verdi',test_id='kdrs.h02')
        rows=context_rows({0:[a,b],2:[a],6:[a,b]})
        found=[r for r in rows if r.test_id=='kdrs.f08']
        self.assertEqual(len(found),1)
        self.assertEqual((found[0].sha,found[0].raw_preview,found[0].value),('digest',0,'0'))
        self.assertTrue(all(r.test_id!='kdrs.h02' for r in context_rows({0:[b]},'x')))
        self.assertTrue(all(r.category=='missing' for r in context_rows(None)))

    def test_ambiguous_period_part_is_missing(self):
        s=session()
        parts=s.snapshot.report['period_reconciliation']['archive_parts']
        parts.append(parts[0])
        self.assertEqual(next(r for r in period_rows(s,'x') if r.label.startswith('Mappe')).category,'missing')


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeContextTests(unittest.TestCase):
    def test_tabs_and_theme_route(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        parent=QWidget()
        route=Mock()
        d=GuidedReview(SimpleNamespace(job_id='X',name='X'),'profile',parent,guard=lambda:True,open_analysis=route)
        d.start_timer.stop()
        try:
            d.session=session();d.refresh=Mock()
            d.set_context(period_rows(d.session),context_rows(None),'Hele uttrekket')
            self.assertEqual(d.content_tabs.count(),4)
            self.assertIn('1990',d.context_tables['Periode og år'][0].topLevelItem(0).text(2))
            d.open_analysis('Perioder og år')
            route.assert_called_once_with(d.session,'',theme='Perioder og år')
        finally:
            d.session=None;d.reject();parent.close();app.processEvents()
