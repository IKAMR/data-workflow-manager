"""Synthetic recipient and rendering regressions for the a5 report pipeline."""
import json
from importlib.util import find_spec
from pathlib import Path
from unittest import TestCase, skipUnless

import test_v031_a25_depot_report as fixture
from noark5_workflow.analysis.depot_assessment import record_depot_assessment
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting.report_context_v031_a25 import ANNEXES
from app.professional_review_themes_v032_a1 import connections


class RecipientReportTests(TestCase):
    setUp=fixture.DepotReportTests.setUp
    model_with_parts=fixture.DepotReportTests.model_with_parts
    note=fixture.DepotReportTests.note

    def prepared(self, scope, **kwargs):
        self.model_with_parts()
        record_depot_assessment(self.report,status='requires_clarification',
                                reason='Godkjennes med avvik. SYNTETISK HOVEDVURDERING',
                                user=self.user,render_html=False)
        self.note('SYNTETISK KUN DEPOT')
        catalog=professional.load_catalog(self.work,self.snapshot,self.index)
        decision=next(r['id'] for r in catalog.rows if r['family']=='Depotvurdering')
        selected=professional.Selection(catalog.revision,(decision,),professional.default_depot_choices(catalog))
        p=process.prepare_report(self.work,self.snapshot,self.index,self.f.target,selection=selected,
            recipient=scope,depot_name='Syntetisk depot',recipient_name='Syntetisk mottaker',
            system_description='Beskrivelse & eksempel',**kwargs)
        self.addCleanup(lambda: p.close() if p.stage.exists() else None)
        return p

    def check_main(self, scope):
        p=self.prepared(scope)
        html=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertEqual(html.count('SYNTETISK HOVEDVURDERING'),1)
        self.assertLess(html.index('Samlet faglig vurdering av uttrekket'),html.index('Komplett funnstatus'))
        self.assertLess(html.index('Syntetisk mottaker'),html.index('Samlet faglig vurdering'))
        self.assertIn('Kontroller beslutning og begrunnelse',html)
        self.assertIn('INFORMASJON (INFORMATION)',html)
        self.assertEqual(html.count('<b>Datagrunnlag:</b>'),1)
        self.assertIn('Beskrivelse &amp; eksempel',html)
        self.assertIn('Ikke dokumentert',html)
        for name in ANNEXES:
            rel=name.replace('depot-',scope+'-',1)
            self.assertIn('target="_blank" rel="noopener" href="'+rel+'"',html)
            self.assertIn(rel,p.files)
        other='depot' if scope=='ks' else 'ks'
        self.assertFalse(any(n.startswith(other+'-') for n in p.files))
        if scope=='ks':
            self.assertNotIn('SYNTETISK KUN DEPOT',''.join((p.folder/n).read_text(encoding='utf-8-sig') for n in p.files))
        self.assertFalse(p.target.exists())
        p.verify()

    def test_ks_main(self): self.check_main('ks')
    def test_depot_main(self): self.check_main('depot')

    @skipUnless(all(find_spec(n) for n in ('lxml','docx','reportlab','pypdf')), 'PDF/Word dependencies')
    def test_pdf_word_full_register_and_single_conclusion(self):
        from pypdf import PdfReader
        from docx import Document
        p=self.prepared('ks',formats=('pdf','docx'),pdf_full_findings=True)
        pdf=PdfReader(p.folder/'ks-rapport-utkast.pdf')
        text=' '.join(page.extract_text() for page in pdf.pages)
        self.assertEqual(text.count('SYNTETISK HOVEDVURDERING'),1)
        self.assertIn('Vedlegg E',text)
        self.assertTrue(pdf.outline)
        self.assertTrue(pdf.metadata.title)
        word=Document(p.folder/'ks-rapport-utkast.docx')
        self.assertEqual(' '.join(x.text for x in word.paragraphs).count('SYNTETISK HOVEDVURDERING'),1)
        self.assertEqual(word.core_properties.author,'Syntetisk depot')
        self.assertIn('PAGE',word.sections[0].footer._element.xml)
        self.assertIn('ks-funn.csv',[r.target_ref for r in word.part.rels.values() if r.is_external])
        p.verify()


class SourceMatchTests(TestCase):
    def test_explicit_line_match_and_no_false_line_match(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE TABLE findings(finding_key, payload, source, test_id, severity)')
            def insert(key,row):
                db.execute('INSERT INTO findings VALUES (?,?,?,?,?)',(key,json.dumps(row),row['source'],row['test_id'],row['severity']))
            for i in (10,11):
                insert(str(i),dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M052',
                    severity='ERROR',metadata_id='M052',value='Under behandling',delivery_value=False,
                    file='arkivstruktur.xml',lines=[i],archive_part_id='AD-1'))
            a=dict(source='Arkade 5',test_id='N5.15',severity='ERROR',file='arkivstruktur.xml',
                   lines=[10,11],message='Saksmappestatus: Under behandling - Antall: 2',
                   context='Arkivdel (systemID, tittel): AD-1, Syntetisk')
            insert('ark',a)
            meta={'complete':True,'index_sha256':'synthetic'}
            self.assertIn('Alle XML-linjereferanser samsvarer',connections(db,meta,{'AD-1'},'5.0','AD-1')['ark']['basis'])
            a['lines']=[10,12]
            db.execute('UPDATE findings SET payload=? WHERE finding_key=?',(json.dumps(a),'ark'))
            self.assertNotIn('Alle XML-linjereferanser samsvarer',connections(db,meta,{'AD-1'},'5.0','AD-1')['ark']['basis'])
