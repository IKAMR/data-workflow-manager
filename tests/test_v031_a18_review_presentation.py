"""a18: fresh entry, read-only summary, source-bound shares and XPath parity."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from lxml import etree
from app.validation_workspace_v030_a1 import Row
from app.review_presentation_v031_a18 import summary_rows, display_value
from app.noark5_format_overview_v027_a7 import mime_category
from app.structure_review_v031_a8 import content_from_report
from types import SimpleNamespace
from noark5_workflow.analysis.a17_xpath_stream import StreamPlan

def row(group,label,value,target,raw=None,sha='sha'):
    return Row(group,label,str(value),'Lagret verdi',source='report.json',sha=sha,target=target,raw_preview=raw)

class ReviewPresentation(unittest.TestCase):
    def test_ratio_and_duplicate_removal_does_not_change_original(self):
        raw=[row('Hovedtall','Klasser','70 093',4),
             row('Klasser','Antall klasser',70093,4,70093),
             row('Klasser','Tomme klasser',59143,4,59143)]
        result=summary_rows(raw,4)
        self.assertEqual(len(result),2)
        self.assertEqual(result[1].value,'59 143 (84,4 %)')
        self.assertEqual(raw[2].value,'59143')
        self.assertEqual(raw[2].raw_preview,59143)
        self.assertIn('SHA-256: sha',result[1].detail)

    def test_cross_cutting_scope_retained(self):
        import sqlite3
        from contextlib import closing
        from app.professional_review_v031_a6 import query
        with TemporaryDirectory() as td:
            db=Path(td)/'index.sqlite'
            with closing(sqlite3.connect(db)) as conn:
                conn.execute('CREATE TABLE findings (ordinal INTEGER, finding_key TEXT,source TEXT,severity TEXT,priority INTEGER,test_id TEXT,payload TEXT)')
                conn.commit()
            self.assertEqual(query(db,parts={},mapping={},version='5.0',reviews={},level=-1)['scope_total'],0)

    def test_no_denominator_no_share(self):
        for raw in (None,0,2):
            rows=[Row('Hovedtall','Mapper','Ukjent' if raw is None else str(raw),
                      'Lagret verdi','missing' if raw is None else 'info',source='r',sha='s',target=5),
                  row('Mapper pr. type','Uten undermapper eller registreringer',5,5,5)]
            self.assertEqual(summary_rows(rows,5)[-1].value,'5')

    def test_journalstatus_conflict_keeps_measurement(self):
        empty=row('Journalposter pr. status','Tom journalstatus',12,6,12)
        status=row('Journalposter pr. status','Journalstatus – fordeling','12',6,{'Arkivert':12})
        result=summary_rows([empty,status],6)
        self.assertEqual(result[0].raw_preview,12)
        self.assertEqual(result[0].status,'Lagret verdi – må avstemmes')
        self.assertIn('original evidens',result[0].detail)
        self.assertEqual(empty.status,'Lagret verdi')

    def test_value_presentation_and_puid_order(self):
        self.assertEqual(display_value(row('g','dato','first: ...',2,{'first':'1999','last':'2024'})),'1999 – 2024')
        self.assertEqual(display_value(row('g','n','12345',2,12345)),'12 345')
        head=row('Hovedtall','Fysiske dokumentfiler',100,9)
        small=row('Siegfried – PUID-fordeling','fmt/4 | GIF | 89a',2,9)
        big=row('Siegfried – PUID-fordeling','fmt/354 | PDF/A | 1b',80,9)
        foreign=row('Siegfried – PUID-fordeling','fmt/3 | Eksempel',10,9,sha='other')
        entries=summary_rows([head,small,big,foreign],9)
        self.assertEqual([r.value for r in entries],['100','80 (80,0 %)','10','2 (2,0 %)'])

    def test_format_categories(self):
        for puid,name in [('fmt/4','Graphics Interchange Format'),('fmt/11','Portable Network Graphics'),
                          ('fmt/12','Portable Network Graphics'),('fmt/13','Portable Network Graphics')]:
            self.assertEqual(mime_category(puid,name),('Bilde','image/*'))
        self.assertEqual(mime_category('__unidentified__','PNG'),('Ukjent','ukjent'))

    def test_archive_part_details_are_bound_and_scoped(self):
        s=SimpleNamespace(snapshot=SimpleNamespace(report={'archive_parts':[
            {'archive_part':{'system_id':'X','title':'Del X','status':'Avsluttet periode',
                             'document_medium':'Fysisk arkiv','archive_period_start_date':'2000-01-01'},
             'folder_count':42},
            {'archive_part':{'system_id':'Y','title':'Del Y'}}]}),
            report_rel='report.json',report_sha='sha',inventory={})
        result=content_from_report(s,'X',2)
        archive=next(r for r in result if r.group=='Arkivdeler')
        self.assertIn('Avsluttet periode',archive.value)
        self.assertIn('Mapper: 42',archive.detail)
        self.assertFalse(any(r.label=='Del Y' for r in result))
        self.assertEqual(archive.sha,'sha')

class JournalPredicate(unittest.TestCase):
    def test_catalogue_expression_matches_lxml(self):
        expr='count(//journalstatus[not(text())])'
        xml='<r><registrering><journalstatus>Arkivert</journalstatus></registrering><journalstatus/><journalstatus> </journalstatus><journalstatus>Utgår</journalstatus><journalstatus><x/>tail</journalstatus><journalstatus><x/></journalstatus></r>'
        test={'test_id':'kdrs.c20','source_xml':'arkivstruktur.xml',
              'execution':{'kind':'metrics','metrics':[{'id':'empty','type':'xpath','expression':expr}]}}
        with TemporaryDirectory() as td:
            path=Path(td)/'arkivstruktur.xml';path.write_text(xml,encoding='utf-8')
            plan=StreamPlan([test]);self.assertFalse(plan.unsupported);plan.scan(path)
            self.assertEqual(plan.results()['kdrs.c20']['empty'],int(etree.fromstring(xml.encode()).xpath(expr)))


from importlib.util import find_spec
@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeNavigation(unittest.TestCase):
    def test_specialist_and_last_level(self):
        import os
        from unittest.mock import Mock
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.professional_review_v031_a6 import GuidedReview
        app=QApplication.instance() or QApplication([])
        parent=QWidget()
        d=GuidedReview(SimpleNamespace(job_id='SYNTHETIC',name='Test'),'profile',parent,
            guard=lambda:True,open_combined=Mock())
        d.start_timer.stop()
        try:
            d.session=SimpleNamespace(qa_index={})
            d.show_summary=Mock();d.refresh=Mock()
            d.open_formats=Mock();d.open_objects=Mock();d.open_combined=Mock()
            d._actions()
            d.select_level(9);d._actions()
            d.open_level_specialist(9)
            d.open_formats.assert_called_once()
            self.assertTrue(d.next_level.isEnabled())
            d.next_level.click()
            d.open_combined.assert_called_once()
            d.select_level(3);d._actions()
            d.open_level_specialist(3)
            d.open_objects.assert_called_once()
        finally:
            d.session=None;d.reject();parent.close();app.processEvents()

if __name__=='__main__':unittest.main()
