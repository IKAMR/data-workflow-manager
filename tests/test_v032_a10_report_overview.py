"""a10: stored review projection, evidence safety and compact report navigation."""
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from unittest.mock import patch
from lxml import html
from app.extraction_review_v031_a36 import project_saved_ks, read_saved_ks, panel_rows, verified_ks_scope
from noark5_workflow.reporting.qa_paged_review_v023_a12 import finding_key, DIRECTORY, MODEL
from noark5_workflow.reporting.report_presentation_v032_a7 import enhance_main
from noark5_workflow.reporting.report_documents_v032_a4 import _document_html


def synthetic():
    events={};rows=[]
    # Two real review groups, not three because one combines two source families.
    for i in range(98):
        source='Arkade 5' if i==19 else 'DWM avleveringskontroll'
        row=dict(source=source,test_id='synthetic-test',severity='ERROR' if i!=97 else 'INFORMATION',
            message='synthetic '+str(i), source_ref='synthetic.json',archive_part_id='A' if i<60 else '',
            requires_review=i!=97)
        key=finding_key(row);row['finding_key']=key
        rows.append((key,json.dumps(row)))
        if i<55:
            group=0 if i<20 else 1
            events[key]=dict(group_review=dict(id=str(group),planned_count=20 if not group else 35),
                status='acceptable_deviation',comment='Syntetisk merknad '+str(group),
                author={'display_name':'Test'},include_in_ks=False,include_in_depot=True)
    return rows,events


class OverviewTests(TestCase):
    def test_counts_groups_and_exact_scope(self):
        rows,events=synthetic()
        status=project_saved_ks(rows,events,known_parts=('A','B'))
        b=status['scopes']['extract']
        self.assertEqual((b['finding_count'],b['direct_reviewed_count'],b['restpoints'],b['information']),(98,55,42,1))
        self.assertEqual(sorted(g['count'] for g in b['groups']),[20,35])
        self.assertEqual(sum(g['sources'].get('Arkade 5',0) for g in b['groups']),1)
        self.assertEqual(b['direct_in_depot'],55);self.assertEqual(b['direct_in_ks'],0)
        self.assertEqual(status['scopes']['part:A']['finding_count'],60)
        self.assertEqual(status['scopes']['part:B']['finding_count'],0)
        self.assertNotIn('part:',status['scopes'])
        model={'review_ks_snapshot':status,'review_panel':{'records':[]}}
        self.assertEqual(sorted(n for area,_,n in panel_rows(model,'') if area=='Samlevurdering'),[20,35])
        self.assertEqual(verified_ks_scope(model,'B')['finding_count'],0)
        self.assertIsNone(verified_ks_scope(model,'unknown'))

    def test_invalid_and_cancelled_rows(self):
        rows,events=synthetic()
        with self.assertRaises(ValueError):project_saved_ks(rows[:-1],dict(events,unknown={}))
        with self.assertRaises(ValueError):project_saved_ks([('wrong',rows[0][1])],{})
        with self.assertRaises(ValueError):project_saved_ks(rows,events,cancelled=lambda:True)

    def test_absence_never_creates_index(self):
        with TemporaryDirectory() as td:
            with self.assertRaises(ValueError):read_saved_ks(td,'r.json','hash','uid','profile')
            self.assertEqual(list(Path(td).iterdir()),[])

    def test_real_a12_index_and_changed_source(self):
        from test_v023_a12_paged_review import PagedReviewTests
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
        fixture=PagedReviewTests('test_all_DWM_and_arkade_findings_are_present_beyond_preview')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        snapshot=fixture.create(3,2)
        snapshot['format_assessment']={'source':'synthetic','label':'Synthetic'}
        index=build_paged_index(fixture.work,snapshot)
        read=lambda:read_saved_ks(fixture.work,index['depot_report_relative'],index['depot_sha256'],
                                  index['job_uid'],'Synthetic',known_parts=('AD-1',))
        before={p:p.read_bytes() for p in fixture.work.rglob('*') if p.is_file()}
        result=read()
        self.assertEqual(result['scopes']['extract']['finding_count'],index['finding_count'])
        self.assertEqual(before,{p:p.read_bytes() for p in fixture.work.rglob('*') if p.is_file()})
        fixture.arc_src.write_bytes(b'changed')
        with self.assertRaises(ValueError):read()

    def test_read_existing_index_readonly_and_binding(self):
        rows,events=synthetic()
        with TemporaryDirectory() as td:
            root=Path(td);folder=root/DIRECTORY;folder.mkdir(parents=True)
            db=folder/'synthetic.sqlite'
            with sqlite3.connect(db) as conn:
                conn.execute('CREATE TABLE findings (ordinal INTEGER PRIMARY KEY,finding_key,payload)')
                conn.executemany('INSERT INTO findings(finding_key,payload) VALUES (?,?)',rows)
            conn.close()
            meta=dict(job_uid='uid',depot_report_relative='r.json',depot_sha256='hash',finding_count=98,
                      format_assessment={'source':'profile','label':'Profile'},model_id=MODEL,complete=True)
            (folder/'synthetic.json').write_text(json.dumps(meta))
            before={p:p.read_bytes() for p in folder.iterdir()}
            # The actual A12 hash/binding verifier is exercised in its own tests.
            with patch('noark5_workflow.reporting.qa_paged_review_v023_a12._open_index',return_value=(root,db)),patch('noark5_workflow.reporting.qa_paged_review_v023_a12.load_review_events',return_value=events):
                result=read_saved_ks(root,'r.json','hash','uid','Profile')
                self.assertEqual(result['scopes']['extract']['direct_reviewed_count'],55)
                with self.assertRaises(ValueError):read_saved_ks(root,'r.json','hash','other','Profile')
                with self.assertRaises(ValueError):read_saved_ks(root,'r.json','hash','uid','other')
                self.assertEqual(before,{p:p.read_bytes() for p in folder.iterdir()})
                (folder/'competing.json').write_text(json.dumps(meta))
                with self.assertRaises(ValueError):read_saved_ks(root,'r.json','hash','uid','Profile')


class ReportNavigationTests(TestCase):
    def test_assessment_precedes_contents_both_scopes(self):
        for scope in ('ks','depot'):
            src='<html><head></head><body><h2>Rapportmottaker og avsender</h2><div class="dwm-toc-marker"></div><h2>Samlet faglig vurdering av uttrekket</h2><p>Begrunnelse</p><h3>Vilkår</h3><h2>System</h2><h3>Leverandør</h3></body></html>'
            result=enhance_main(src,scope,('pdf','docx','odt'))
            doc=html.fromstring(result)
            self.assertLess(result.index('Begrunnelse'),result.index('<b>Innhold:</b>'))
            self.assertEqual(len(doc.xpath('//*[@class="dwm-toc-marker"]')),1)
            for link in doc.xpath('//a[starts-with(@href,"#")]'):
                self.assertEqual(len(doc.xpath('//*[@id=$id]',id=link.get('href')[1:])),1)

    def test_print_companions_before_toc(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            for scope in ('ks','depot'):
                (root/(scope+'-rapport-utkast.html')).write_text('<html><body><h2>Rapportmottaker og avsender</h2><div class="dwm-toc-marker"></div><h2>Samlet faglig vurdering av uttrekket</h2></body></html>')
                result=_document_html(root,scope)
                self.assertLess(result.index('Filer som følger rapporten'),result.index('dwm-toc-marker'))
                self.assertIn(scope+'-funn.csv',result)


class NativeOverviewTests(TestCase):
    @skipUnless(find_spec('PySide6'), 'Native PySide6 required')
    def test_group_row_opens_readonly_detail(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QTableWidgetItem,QDialog,QPlainTextEdit
        from gui_qt.extraction_home_v031_a5 import ExtractionHomePanel
        app=QApplication.instance() or QApplication([])
        panel=ExtractionHomePanel()
        try:
            rows,events=synthetic()
            status=project_saved_ks(rows,events,known_parts=('A',))
            panel.model={'parts':[], 'review_ks_snapshot':status}
            group=status['scopes']['extract']['groups'][0]
            table=panel.extra_tables['assessments'];table.setRowCount(1)
            table.setItem(0,0,QTableWidgetItem('Samlevurdering'))
            table.setItem(0,1,QTableWidgetItem(group['ref']+' · Synthetic'))
            opened=[]
            def execute(dialog):
                body=dialog.findChild(QPlainTextEdit)
                opened.append(body.isReadOnly())
                self.assertIn(group['comment'],body.toPlainText())
                self.assertIn('Gjeldende kildeposter:',body.toPlainText())
                return QDialog.DialogCode.Rejected
            with patch.object(QDialog,'exec',execute):
                panel._review_row_open(table.item(0,0))
            self.assertEqual(opened,[True])
        finally:
            panel.close();panel.deleteLater();app.processEvents()
