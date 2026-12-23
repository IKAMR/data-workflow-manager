"""Synthetic tests for correspondence front and unchanged evidence."""
from importlib.util import find_spec
from unittest import TestCase, skipUnless
import json
from app import report_letter_v032_a29 as letter
from app import report_layout_v032_a27 as layout
from app import report_profiles_v032_a12 as rp
import test_v032_a20_content_reports as unified


class LetterTests(TestCase):
    def test_fields_are_optional_and_dates_explicit(self):
        self.assertEqual(letter.validate(letter.defaults()),letter.defaults())
        for invalid in ('2025-02-30','20250101','01.01.2025'):
            with self.assertRaises(ValueError):
                letter.validate(dict(letter.defaults(),received_date=invalid))
        for invalid in ('x'*121,'a\nb',12):
            with self.assertRaises(ValueError):
                letter.validate(dict(letter.defaults(),journal_reference=invalid))


    def test_metadata_defaults_only_from_bound_work(self):
        from app.report_context_v032_a21 import read_delivery_context, METADATA_REL
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/METADATA_REL;path.parent.mkdir()
            base=dict(file_type='dwm-depot-metadata',format_version=3,job_id='SYNTH',
                      current={'submission_agreement':'AGREEMENT','reference_code':'NOT-JOURNAL',
                               'extraction_date':'2025-01-01'})
            snapshot={'work_identity':{'job_id':'SYNTH'}}
            base['source_imports']=[{'kind':'dias-mets','fields':{'package_number':'PACKAGE'}}]
            path.write_text(json.dumps(base),encoding='utf-8')
            ctx=read_delivery_context(root,snapshot)
            self.assertEqual(ctx['submission_agreement'],'AGREEMENT')
            self.assertEqual(ctx['package_number'],'PACKAGE')
            self.assertNotIn('journal_reference',ctx)
            self.assertNotIn('received_date',ctx)
            base['source_imports'].append({'kind':'dias-mets','fields':{'package_number':'OTHER'}})
            path.write_text(json.dumps(base),encoding='utf-8')
            self.assertEqual(read_delivery_context(root,snapshot)['package_number'],'')
            self.assertFalse(read_delivery_context(root,{'work_identity':{'job_id':'OTHER'}})['submission_agreement'])


class ReportTests(TestCase):
    setUp=unified.UnifiedTests.setUp
    prepare=unified.UnifiedTests.prepare

    @skipUnless(all(find_spec(n) for n in ('docx','lxml','reportlab','pypdf')), 'document dependencies')
    def test_frozen_letter_context_all_formats(self):
        from pypdf import PdfReader
        from docx import Document
        from lxml import html
        fields=dict(letter.defaults(),submission_agreement='SYNTH-AGREEMENT',
            package_number='SYNTH-PACKAGE',journal_reference='REF <SYNTH>',
            received_date='2025-01-02')
        cfg=dict(layout.defaults(),template='letter')
        v=rp.validate_variant(dict(rp.defaults('medium'),formats=['pdf','docx'],
            annexes=['B','D'],editable_full_findings=False,pdf_full_findings=False,layout=cfg))
        p=self.prepare(data=v,letter_context=fields)
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['report_letter_context'],fields)
        letter.verify_manifest(manifest)
        self.assertEqual(manifest['report_scope_summary']['finding_count'],self.index['finding_count'])
        main=html.fromstring((p.folder/p.entry).read_text(encoding='utf-8'))
        front=main.xpath('//div[@class="dwm-summary-front"]')[0].text_content()
        pdf=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        self.assertEqual(pdf.metadata.subject,'Faglig rapportutkast')
        first=pdf.pages[0].extract_text()
        word=Document(p.folder/'faglig-rapport-utkast.docx')
        word_text='\n'.join(par.text for par in word.paragraphs)
        for content in (front,first,word_text):
            for expected in (*fields.values(),'Valgt samlet vurdering','Tekniske kildeposter','B, D'):
                self.assertIn(expected,content)
            self.assertIn('ikke et nytt depotvedtak',content)
        self.assertNotIn('Rapportidentitet og aktører',first)
        self.assertNotIn('0.1 Faglig vurdering',first)
        p.verify()
        manifest['report_letter_context']['journal_reference']='TAMPER'
        with self.assertRaises(ValueError):letter.verify_manifest(manifest)

    def test_nonletter_rejects_letter_fields(self):
        with self.assertRaises(ValueError):
            self.prepare(letter_context=letter.defaults())

    def test_empty_fields_not_invented(self):
        p=self.prepare(report_layout=dict(layout.defaults(),template='letter'))
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['report_letter_context'],letter.defaults())
        main=(p.folder/p.entry).read_text(encoding='utf-8').split('dwm-page-break"></div>')[0]
        self.assertNotIn('Mottatt dato:',main)
        self.assertNotIn('Journalreferanse:',main)
        p.verify()
