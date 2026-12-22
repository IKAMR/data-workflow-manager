"""Verify actual annex pages/headings and the shared presentation metadata."""
import json
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from app import report_profiles_v032_a12 as rp
from noark5_workflow.reporting import report_annex_layout_v032_a24 as atlas
from noark5_workflow.reporting import report_process_v030_a23 as process
import test_v032_a20_content_reports as unified
import test_v032_a7_report_integrity as prior


class AnnexLayoutTests(TestCase):
    setUp = unified.UnifiedTests.setUp
    prepare = unified.UnifiedTests.prepare
    note = unified.UnifiedTests.note

    def generate(self, annexes, pdf_e, word_e, formats=('pdf','docx')):
        data = rp.validate_variant(dict(rp.defaults('medium'), annexes=annexes,
            formats=list(formats), pdf_full_findings=pdf_e, editable_full_findings=word_e))
        return self.prepare(data=data)

    def layout(self, p):
        manifest = json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        return manifest, manifest['report_annex_layout']

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_all_annexes_are_actual_landscape_pages_and_word_headings(self):
        from pypdf import PdfReader
        from docx import Document
        p = self.generate(list('ABCD'), True, True)
        _, layout = self.layout(p)
        self.assertEqual(list(layout['html']), list('ABCD'))
        self.assertEqual(layout['documents'], {'pdf':list('ABCDE'),'docx':list('ABCDE')})
        self.assertIn(layout['complete_register'], p.files)
        main = (p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('PDF: A, B, C, D, E', main)
        self.assertIn('Word: A, B, C, D, E', main)
        reader=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        outlines=[x.title for x in reader.outline if not isinstance(x,list)]
        for key in 'ABCDE':
            matches=[page for page in reader.pages
                     if float(page.mediabox.width)>float(page.mediabox.height)
                     and ('Vedlegg '+key+' –') in page.extract_text()]
            self.assertTrue(matches, key)
            self.assertTrue(any(t.startswith('Vedlegg '+key+' –') for t in outlines), key)
        self.assertIn('Vedlegg i dette dokumentet: A, B, C, D, E', '\n'.join(page.extract_text() for page in reader.pages))
        doc=Document(p.folder/'faglig-rapport-utkast.docx')
        heads=[x.text for x in doc.paragraphs if x.style.name=='Heading 1']
        self.assertEqual([x[8] for x in heads if x.startswith('Vedlegg ')], list('ABCDE'))
        self.assertGreater(doc.sections[-1].page_width, doc.sections[-1].page_height)
        self.assertIn('Vedlegg i dette dokumentet: A, B, C, D, E', '\n'.join(x.text for x in doc.paragraphs))
        self.assertIn('PDF – hovedrapport med vedlegg A, B, C, D, E', atlas.preview_label('faglig-rapport-utkast.pdf',layout))
        prior.FinalReportTests.check_links(self,p)
        p.verify()

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_selective_annexes_and_independent_e(self):
        from pypdf import PdfReader
        from docx import Document
        p=self.generate(['B','D'], True, False)
        manifest, layout=self.layout(p)
        self.assertEqual(list(layout['html']), ['B','D'])
        self.assertEqual(layout['documents'], {'pdf':list('BDE'),'docx':list('BD')})
        pdf=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        headings=[x.title for x in pdf.outline if not isinstance(x,list) and x.title.startswith('Vedlegg ')]
        self.assertEqual([x[8] for x in headings], list('BDE'))
        doc=Document(p.folder/'faglig-rapport-utkast.docx')
        heads=[x.text for x in doc.paragraphs if x.style.name=='Heading 1' and x.text.startswith('Vedlegg ')]
        self.assertEqual([x[8] for x in heads],list('BD'))
        self.assertEqual(atlas.preview_label(layout['html']['D'], layout),'Vedlegg D – Perioder og vurderinger (HTML)')
        self.assertIn('Word: B, D', (p.folder/p.entry).read_text(encoding='utf-8'))
        manifest['report_profile']['effective']['annexes'].append('A')
        with self.assertRaisesRegex(ValueError,'valgt rapportprofil'):
            process._verify_final_package(p.folder,process.REPORT_SCOPE,p.files,manifest)
        manifest['report_profile']['effective']['annexes'].pop()
        manifest['report_annex_layout']['documents']['docx'].append('E')
        with self.assertRaisesRegex(ValueError,'Vedleggsoversikt'):
            process._verify_final_package(p.folder,process.REPORT_SCOPE,p.files,manifest)

    def test_html_only_and_empty_selection(self):
        p=self.generate([], False, False, ())
        _, layout=self.layout(p)
        self.assertEqual(layout['html'],{})
        self.assertEqual(layout['documents'],{})
        self.assertIn(layout['complete_register'],p.files)
        self.assertNotIn('Vedlegg i dokumentformatene', (p.folder/p.entry).read_text(encoding='utf-8'))
        p.verify()
