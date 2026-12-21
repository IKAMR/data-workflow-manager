"""RAP-01–12: synthetic recipients, exact source register and native documents."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from zipfile import ZipFile
from unittest.mock import patch

import test_v032_a5_recipient_reports as fixture
from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting import report_context_v031_a25 as context
from noark5_workflow.reporting import report_documents_v032_a4 as documents
from noark5_workflow.reporting.report_layout_v032_a6 import note_reference,column_weights
from version import VERSION

class ReportQuality(TestCase):
    setUp=fixture.RecipientReportTests.setUp
    model_with_parts=fixture.RecipientReportTests.model_with_parts
    note=fixture.RecipientReportTests.note
    prepared=fixture.RecipientReportTests.prepared

    @skipUnless(all(find_spec(n) for n in ('lxml','docx','reportlab','pypdf')), 'PDF/Word dependencies')
    def test_both_recipients_native_chart_toc_identity_and_register(self):
        from pypdf import PdfReader
        from lxml import etree, html
        for scope in ('ks','depot'):
            with self.subTest(scope=scope):
                p=self.prepared(scope,formats=('pdf','docx'),pdf_full_findings=True)
                main=html.fromstring((p.folder/p.entry).read_bytes().decode())
                self.assertEqual(len(main.xpath('//nav')),1)
                nav=main.xpath('//nav')[0]
                self.assertEqual(len(nav.xpath('a[@target="_blank"]')),6)
                self.assertIn(' · Faglig register',nav.text_content())
                manifest=json.loads((p.folder/'evidensmanifest.json').read_text())
                self.assertEqual(manifest['report_identity']['dwm_version'],VERSION)
                self.assertEqual(manifest['report_identity']['id'],p.target.name)
                self.assertIn('Fysiske dokumentfiler: Ikke dokumentert', main.text_content())
                self.assertIn('Periodegrunnlag', main.text_content())
                for name,digest in manifest['published_files'].items():
                    self.assertEqual(sha256((p.folder/name).read_bytes()).hexdigest(),digest["sha256"])
                pdf=PdfReader(p.folder/(scope+'-rapport-utkast.pdf'))
                pages=[page.extract_text() for page in pdf.pages]
                self.assertIn('Innholdsfortegnelse',pages[0])
                self.assertIn('Vedlegg E',' '.join(pages))
                self.assertIn('Dok.beskr.',' '.join(pages))
                with ZipFile(p.folder/(scope+'-rapport-utkast.docx')) as z:
                    chart_names=[n for n in z.namelist() if n.startswith('word/charts/chart') and n.endswith('.xml')]
                    self.assertGreaterEqual(len(chart_names),2)
                    for name in chart_names:
                        self.assertIn(b'externalData',z.read(name))
                        etree.fromstring(z.read(name))
                    books=[n for n in z.namelist() if n.endswith('.xlsx')]
                    self.assertEqual(len(books),len(chart_names))
                    for name in books:
                        with ZipFile(BytesIO(z.read(name))) as wb:
                            self.assertIn(b'2001',wb.read('xl/worksheets/sheet1.xml'))
                    self.assertIn(b'cantSplit',z.read('word/document.xml'))
                self.assertTrue(p.verify() is None)
                p.close()

    def test_reference_consistency_and_profile_key(self):
        row={'review_group_id':'one','professional_status':'accepted_with_deviation',
             'review_comment':'ONE UNIQUE COMMENT','reviewed_by':'Reviewer'}
        ref=note_reference('one','accepted_with_deviation','ONE UNIQUE COMMENT','Reviewer')
        self.assertIn(ref,documents._finding_note(row))
        self.assertNotIn('ONE UNIQUE COMMENT',documents._finding_note(row))
        self.assertIn('ONE UNIQUE COMMENT',documents._finding_note(dict(row,review_group_id='')))
        self.assertNotEqual(ref,note_reference('two','accepted_with_deviation','ONE UNIQUE COMMENT','Reviewer'))
        self.assertEqual(process.system_description_key(' System-42 '),process.system_description_key('system-42'))
        self.assertNotEqual(process.system_description_key('system-42'),process.system_description_key('system-43'))
        self.assertGreater(column_weights(['Antall','Merknad'])[1],column_weights(['Antall','Merknad'])[0])

    def test_statistics_disentangled(self):
        stats={'profile':'Syntetisk profil','format_rows':[('fmt/16','PDF 1.2',10,'Tillatt'),('unknown','',2,'Må vurderes')],
               'format_source':{'path':'evidence.json','sha256':'a'*64},
               'inventory':{'files':9,'scope':'DOKUMENTER','run_id':'run','sha':'b'*64}}
        h=context._formats_html(stats)
        self.assertIn('12 observasjoner',h)
        self.assertIn('fmt/16',h)
        self.assertIn('unknown',h)
        inv=context._inventory_html(stats,{'document_object_count':11,'document_description_count':10})
        self.assertIn('9</td>',inv)
        self.assertIn('11</td>',inv)
        self.assertIn('Ingen ny filskanning',inv)

class ProfileEvidenceTests(TestCase):
    def test_verified_profile_includes_accepted_groups(self):
        # Existing A5 profile reader verifies source SHA; use the same binding.
        from noark5_workflow.reporting.qa_format_profile_v031_a5 import project
        from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET
        from noark5_workflow.reporting.report_statistics_v032_a6 import collect
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            source='external_evidence/arkade5/IM/normalized/pronom_statistics.json'
            p=root/source;p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'evidence_type':'arkade5_pronom_format_statistics','csv':{'rows':[
                {'Format-ID':'fmt/16','Antall':'12','Filtype':'PDF','Formatversjon':'1.2'},
                {'Format-ID':'fmt/999999','Antall':'2','Filtype':'Synthetic'}]}}))
            digest=sha256(p.read_bytes()).hexdigest()
            snap={'arkade':{'source':'external_evidence/arkade5/IM/normalized/results.json'},
                  'evidence_manifest':[{'kind':'external','path':source,'sha256':digest}]}
            _,profile=project(root,snap,FORMAT_SOURCE_NASJONALARKIVET)
            idx={'format_assessment':profile,'depot_report_relative':'report.json','job_uid':'synthetic'}
            stats=collect(root,snap,idx)
            self.assertEqual(sum(r[2] for r in stats['format_rows']),14)
            self.assertIn('PDF 1.2',[r[1] for r in stats['format_rows']])
            self.assertEqual(stats['source_hashes'],{source:digest})
            p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(ValueError):collect(root,snap,idx)

class GroupRegisterTests(TestCase):
    from test_v032_a1_collective_review import CollectiveReviewTests as Collective
    setUp=Collective.setUp
    make=Collective.make
    preview=Collective.preview
    save=Collective.save
    events=Collective.events

    def test_group_reference_in_main_and_e_but_not_other_recipient(self):
        from noark5_workflow.reporting import qa_complete_report_v023_a13 as complete
        self.make()
        self.save(self.preview())
        target=self.root/'report'
        complete.export_complete_reports(self.work,self.snapshot,self.index,target)
        main=(target/'depot-rapport-utkast.html').read_text()
        rows=[json.loads(line) for line in (target/'depot-funn.jsonl').read_text().splitlines()]
        references={note_reference(r.get('review_group_id'),r['professional_status'],r['review_comment'],r['reviewed_by']) for r in rows}
        references.discard('')
        self.assertTrue(references)
        self.assertTrue(all(ref in main for ref in references))
        rendered=documents._document_html(target,'depot',full_findings=True)
        self.assertEqual(rendered.count(self.values['comment']),1)
        self.assertTrue(all('Se merknad '+ref in rendered for ref in references))
        self.assertNotIn(self.values['comment'],documents._document_html(target,'ks',full_findings=True))
        self.assertEqual(len(rows),20)
