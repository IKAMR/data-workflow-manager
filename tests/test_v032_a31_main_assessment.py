"""Synthetic exact-scope assessment, publication, and responsive columns."""
import json
import unittest
from importlib.util import find_spec

from noark5_workflow.analysis.depot_assessment import load_depot_assessment, record_depot_assessment
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting import report_assessment_text_v032_a31 as policy
from noark5_workflow.reporting.qa_review_labels import STATUSES
import test_v032_a20_content_reports as unified


class MainAssessmentTests(unittest.TestCase):
    def setUp(self):
        unified.UnifiedTests.setUp(self)
        # Extend the minimal synthetic A12 report before creating the exact
        # index used by this test; never change a real source or its binding.
        from hashlib import sha256
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
        data=json.loads(self.report.read_text(encoding='utf-8'))
        data['assessment']={'status':'requires_clarification','reason':'Avventer faglig vurdering'}
        self.report.write_text(json.dumps(data),encoding='utf-8')
        for ref in self.snapshot['evidence_manifest']:
            if ref['kind']=='dwm_depot':ref['sha256']=sha256(self.report.read_bytes()).hexdigest()
        self.index=build_paged_index(self.work,self.snapshot)
        self.f.index=self.index
    prepare = unified.UnifiedTests.prepare

    def save(self, reason='HOVEDTEKST-SYNTETISK', ingress='INGRESS-SYNTETISK', status='accepted_with_deviation'):
        kw = {} if ingress is None else dict(ingress=ingress)
        return record_depot_assessment(self.report, status=status, reason=reason,
                                        user=self.user, render_html=False, **kw)['assessment']

    def selected(self):
        return ('assessment:'+load_depot_assessment(self.report)['current']['assessment_id'],)

    def test_legacy_main_text_and_optional_ingress_history(self):
        before = self.report.read_bytes()
        old = self.save(ingress=None)
        self.assertNotIn('ingress', old)
        second = self.save()
        third = self.save(reason='Ny hovedtekst', ingress=None)
        self.assertEqual(third['ingress'], second['ingress'])
        fourth = self.save(ingress='')
        history = load_depot_assessment(self.report)['history']
        self.assertEqual(history,[old, second, third, fourth])
        self.assertEqual(fourth['ingress'], '')
        self.assertEqual(self.report.read_bytes(), before)
        with self.assertRaises(ValueError):self.save(ingress=12)
        self.assertEqual(load_depot_assessment(self.report)['history'], history)

    def test_project_omitted_body_and_ingress_do_not_leak(self):
        self.save()
        old = load_depot_assessment(self.report)
        cat = professional.load_catalog(self.work,self.snapshot,self.index)
        row = next(r for r in cat.rows if r['family']=='Depotvurdering')
        self.assertEqual(row['evidence']['ingress'],'INGRESS-SYNTETISK')
        for options in (dict(ingress=True,main='omit'),dict(ingress=False,main='omit'),dict(ingress=False,main='later')):
            with self.subTest(options=options):
                p=self.prepare(chosen=self.selected(),assessment_text=options)
                try:
                    main=(p.folder/p.entry).read_text(encoding='utf-8')
                    all_text=''.join((p.folder/name).read_text(encoding='utf-8-sig') for name in p.files if name.endswith(('.html','.json','.jsonl','.csv')))
                    self.assertEqual('INGRESS-SYNTETISK' in all_text,options['ingress'])
                    self.assertEqual('HOVEDTEKST-SYNTETISK' in all_text,options['main']!='omit')
                    self.assertIn('Akseptert med avvik',main)
                    if options['main']=='later':
                        self.assertGreater(main.index('HOVEDTEKST-SYNTETISK'),main.index('Uttrekkets innhold og omfang'))
                    manifest=json.loads((p.folder/'evidensmanifest.json').read_text())
                    self.assertEqual(manifest['report_assessment_text'],options)
                    policy.verify_manifest(manifest)
                    p.verify()
                finally:p.close()
        self.assertEqual(load_depot_assessment(self.report),old)

    def test_unselected_assessment_does_not_leak_and_stale_preview_rejected(self):
        self.save()
        p=self.prepare(chosen=())
        materials=''.join((p.folder/name).read_text(encoding='utf-8-sig') for name in p.files if name.endswith(('.html','.json','.jsonl','.csv')))
        self.assertNotIn('INGRESS-SYNTETISK',materials)
        self.assertNotIn('HOVEDTEKST-SYNTETISK',materials)
        self.save(ingress='Ny ingress')
        with self.assertRaises(ValueError):p.verify()

    def test_conflict_visible_even_if_texts_omitted(self):
        self.save(reason='Behold',ingress='Uttrekket godkjennes',status='requires_clarification')
        p=self.prepare(chosen=self.selected(),assessment_text=dict(ingress=False,main='omit'))
        html=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('Kontroller beslutning og begrunnelse',html)
        self.assertIn('Krever avklaring',html)
        self.assertNotIn('Uttrekket godkjennes',html)
        self.assertEqual(load_depot_assessment(self.report)['current']['status'],'requires_clarification')
        p.close()
        full=self.prepare(chosen=self.selected())
        html=(full.folder/full.entry).read_text(encoding='utf-8')
        self.assertIn('Kontroller beslutning og begrunnelse',html)
        self.assertIn('Uttrekket godkjennes',html)
        self.assertIn('Behold',html)
        self.assertIn('Krever avklaring',html)
        register=(full.folder/'faglig-faglige-vurderinger.html').read_text(encoding='utf-8')
        self.assertIn('Mulig motstrid',register)

    @unittest.skipUnless(all(find_spec(m) for m in ('docx','reportlab','lxml','pypdf')), 'document dependencies')
    def test_standard_and_letter_top_in_pdf_word_html(self):
        from docx import Document
        from pypdf import PdfReader
        from lxml import html
        from app import report_layout_v032_a27 as layout
        self.save()
        for template in ('standard','letter','summary'):
            with self.subTest(template=template):
                p=self.prepare(chosen=self.selected(),formats=('pdf','docx'),
                               report_layout=dict(layout.defaults(),template=template),
                               assessment_text=dict(ingress=True,main='top'))
                try:
                    main=html.fromstring((p.folder/p.entry).read_text(encoding='utf-8'))
                    text=main.text_content()
                    self.assertEqual(text.count('INGRESS-SYNTETISK'),1)
                    self.assertEqual(text.count('HOVEDTEKST-SYNTETISK'),1)
                    self.assertLess(text.index('INGRESS-SYNTETISK'),text.index('HOVEDTEKST-SYNTETISK'))
                    if template!='standard':
                        front=main.xpath('//*[@class="dwm-summary-front"]')[0].text_content()
                        self.assertIn('HOVEDTEKST-SYNTETISK',front)
                        self.assertIn('INGRESS-SYNTETISK',front)
                    word='\n'.join(x.text for x in Document(p.folder/'faglig-rapport-utkast.docx').paragraphs)
                    pages=PdfReader(p.folder/'faglig-rapport-utkast.pdf').pages
                    pdf='\n'.join(x.extract_text() for x in pages)
                    self.assertIn('INGRESS-SYNTETISK',pages[0].extract_text())
                    for content in (word,pdf):
                        self.assertIn('INGRESS-SYNTETISK',content)
                        self.assertIn('HOVEDTEKST-SYNTETISK',content)
                        self.assertLess(content.index('INGRESS-SYNTETISK'),content.index('HOVEDTEKST-SYNTETISK'))
                    p.verify()
                finally:p.close()

    @unittest.skipUnless(all(find_spec(m) for m in ('docx','reportlab','lxml','pypdf')), 'document dependencies')
    def test_omitted_main_text_not_in_pdf_word(self):
        from docx import Document
        from pypdf import PdfReader
        self.save()
        p=self.prepare(chosen=self.selected(),formats=('pdf','docx'),
                       assessment_text=dict(ingress=True,main='omit'))
        doc=Document(p.folder/'faglig-rapport-utkast.docx')
        word='\n'.join(x.text for x in doc.paragraphs)+'\n'+'\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
        pdf='\n'.join(x.extract_text() for x in PdfReader(p.folder/'faglig-rapport-utkast.pdf').pages)
        for content in (word,pdf):
            self.assertIn('INGRESS-SYNTETISK',content)
            self.assertNotIn('HOVEDTEKST-SYNTETISK',content)
        p.verify()

    def test_status_projection_does_not_pass_whole_decision_to_parts(self):
        from noark5_workflow.reporting import professional_status_v027_a33 as state
        self.save()
        cat=professional.load_catalog(self.work,self.snapshot,self.index)
        row=next(r for r in cat.rows if r['family']=='Depotvurdering')
        buckets={k:state._bucket(k,k) for k in ('extract','part:AD-1','unassigned')}
        details=state._record_projection([row],{'AD-1'},buckets,())
        self.assertEqual(buckets['extract']['depot_assessment']['id'],row['id'])
        self.assertIsNone(buckets['part:AD-1']['depot_assessment'])
        self.assertIsNone(buckets['unassigned']['depot_assessment'])
        self.assertEqual(details[0]['direct_scope'],'extract')

    def test_invalid_options_and_status_label(self):
        for value in ({'main':'bad','ingress':True},{'main':'top','ingress':1},{'main':'top'}):
            with self.assertRaises(ValueError):policy.validate(value)
        self.assertEqual(STATUSES['acceptable_deviation'],'Akseptabelt avvik')
        manifest={'report_assessment_text':dict(policy.DEFAULT),'report_assessment_text_sha256':policy.digest(policy.DEFAULT)}
        policy.verify_manifest(manifest)
        manifest['report_assessment_text']['main']='omit'
        with self.assertRaises(ValueError):policy.verify_manifest(manifest)


@unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
class NativeColumnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def test_editor_prefills_saved_whole_assessment_and_scope_labels(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from app.depot_review_v019_a2 import DepotReviewRow
        from gui_qt.depot_review_v019_a2 import DepotDecisionDialog
        from gui_qt.professional_status_v027_a33 import _scope_assessment
        from noark5_workflow.core.identity import UserIdentity
        app=self.app
        record=dict(status='accepted_with_deviation',reason='Lagret hovedtekst',ingress='Lagret ingress')
        row=DepotReviewRow('TEST-UID','TEST','Syntetisk','','uttrekk','Hele uttrekket',None,
                           'ok','Akseptert med avvik','Ikke registrert',0,'',1,True,{'faglig_beslutning':record})
        dialog=DepotDecisionDialog(row,UserIdentity('T','tester','Tester',''),None)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.reason.toPlainText(),record['reason'])
        self.assertEqual(dialog.ingress.toPlainText(),record['ingress'])
        self.assertEqual(dialog.status.currentData(),record['status'])
        self.assertEqual(_scope_assessment(dict(scope_id='unassigned',identity_verified=False,depot_assessment=None),'depot_assessment'),'Ikke aktuelt')
        self.assertEqual(_scope_assessment(dict(scope_id='part:AD-1',identity_verified=True,depot_assessment=None),'depot_assessment'),'Ikke registrert for arkivdelen')
        self.assertEqual(_scope_assessment(dict(scope_id='extract',identity_verified=True,depot_assessment={'status':'Akseptert med avvik'}),'depot_assessment'),'Akseptert med avvik')

    def test_fit_after_resize_and_data_change(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QTableWidget,QTableWidgetItem
        from gui_qt.window_layout_v030_a17 import fit_table
        import uuid
        app=self.app
        table=QTableWidget(2,3)
        self.addCleanup(table.close)
        table.setHorizontalHeaderLabels(['Restpunkt / grunnlag','Verdi','Betydning'])
        for i,value in enumerate(('Depotvurdering','Returnert for avklaring (lagret formell beslutning)','Eksakt omfang – ingen arv')):
            table.setItem(0,i,QTableWidgetItem(value))
        table.resize(1200,350);table.show()
        fit=fit_table(table,'test_a31_'+uuid.uuid4().hex,flexible=2,responsive=True)
        app.processEvents();fit.apply()
        self.assertFalse(fit.manual)
        expected=table.fontMetrics().horizontalAdvance(table.item(0,1).text())+24
        self.assertGreaterEqual(table.columnWidth(1),expected)
        w=table.columnWidth(2)
        table.resize(1600,350);app.processEvents();fit.apply()
        self.assertGreater(table.columnWidth(2),w)
        self.assertFalse(fit.manual)
        table.setItem(1,1,QTableWidgetItem('En enda lengre verdi som skal vises uten unødig avkorting og som tilpasses'))
        app.processEvents();fit.apply()
        self.assertGreater(table.columnWidth(1),expected)


if __name__=='__main__':
    unittest.main()
