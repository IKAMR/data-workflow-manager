"""RAP-13–27: synthetic frozen packages, scope isolation and all output choices."""
import json
from pathlib import Path
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from zipfile import ZipFile
from urllib.parse import urlsplit, unquote
from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting import report_context_v031_a25 as context
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting import qa_checklist_v021_a15  # load real dependency before fixture stubs
import test_v030_a23_report_process as fixture


class FinalReportTests(TestCase):
    setUp=fixture.ProcessTests.setUp
    prepare=fixture.ProcessTests.prepare
    note=fixture.ProcessTests.note

    def check_links(self,p):
        from lxml import html
        for name in p.files:
            if not name.endswith('.html'):continue
            root=p.folder.resolve()
            doc=html.fromstring((root/name).read_text(encoding='utf-8'))
            for a in doc.xpath('//a[@href]'):
                href=urlsplit(a.get('href'))
                self.assertFalse(href.scheme or href.netloc)
                dest=((root/name).parent/unquote(href.path)).resolve() if href.path else root/name
                self.assertTrue(dest.is_relative_to(root), name)
                self.assertIn(dest.relative_to(root).as_posix(),p.files)
                if href.fragment:
                    target=html.fromstring(dest.read_text(encoding='utf-8'))
                    self.assertTrue(target.xpath('//*[@id=$id or @name=$id]',id=unquote(href.fragment)),(name,a.get('href')))

    @skipUnless(all(find_spec(n) for n in ('lxml','docx','reportlab','pypdf')), 'PDF/Word dependencies')
    def test_all_scopes_formats_and_guides_match_final_bytes(self):
        from pypdf import PdfReader
        from docx import Document
        ks=self.note('SYNTHETIC-KS-ONLY')
        depot=self.note('SYNTHETIC-DEPOT-ONLY')
        for scope in ('ks','depot','internal'):
            for formats,e in (((),False),(('pdf',),False),(('pdf',),True),(('docx',),False),(('pdf','docx'),False),(('pdf','docx'),True)):
                with self.subTest(scope=scope,formats=formats):
                    p=self.prepare(scope,ks=('annotation:'+ks['annotation_id'],),depot=('annotation:'+depot['annotation_id'],),formats=formats,pdf_full_findings=e)
                    p.verify()
                    summary=json.loads((p.folder/'evidensmanifest.json').read_text())['report_scope_summary']
                    self.assertEqual(set(summary['selected']),{'ks','depot'} if scope=='internal' else {scope})
                    self.check_links(p)
                    scopes=('ks','depot') if scope=='internal' else (scope,)
                    if scope=='internal':
                        for r in scopes:
                            guide=json.loads((p.folder/(r+'-delingsoversikt.json')).read_text())
                            expected=process._final_recipient_files(p.files,r)
                            self.assertEqual(guide['recipient_files'],expected)
                            self.assertEqual(guide['report_identity']['id'],p.target.name)
                            self.assertIn(r+'-vedlegg-a-uttrekk.html',expected)
                            self.assertEqual(r+'-rapport-utkast.pdf' in expected,'pdf' in formats)
                            self.assertEqual(r+'-rapport-utkast.docx' in expected,'docx' in formats)
                    for r in scopes:
                        other='SYNTHETIC-DEPOT-ONLY' if r=='ks' else 'SYNTHETIC-KS-ONLY'
                        for name in process._final_recipient_files(p.files,r):
                            path=p.folder/name
                            if name.endswith('.pdf'):
                                reader=PdfReader(path)
                                self.assertLess(float(reader.pages[0].mediabox.width),float(reader.pages[0].mediabox.height))
                                self.assertTrue(any(float(page.mediabox.width)>float(page.mediabox.height) for page in reader.pages))
                                val=' '.join(page.extract_text() for page in reader.pages)
                                self.assertEqual('Vedlegg E' in val,e)
                            elif name.endswith('.docx'):
                                doc=Document(path)
                                self.assertLess(doc.sections[0].page_width,doc.sections[0].page_height)
                                self.assertGreater(doc.sections[-1].page_width,doc.sections[-1].page_height)
                                with ZipFile(path) as z:
                                    val=' '.join(z.read(n).decode('utf-8') for n in z.namelist() if n.endswith(('.xml','.rels')))
                            else:val=path.read_text(encoding='utf-8-sig')
                            self.assertNotIn(other,val)
                    p.close()

    def test_guide_semantic_corruption_even_if_outer_manifest_matches(self):
        p=self.prepare('internal')
        path=p.folder/'ks-delingsoversikt.json'
        g=json.loads(path.read_text())
        g['recipient_files'].pop('ks-rapport-utkast.html')
        process._json(path,g)
        manifest_path=p.folder/'evidensmanifest.json'
        manifest=json.loads(manifest_path.read_text())
        manifest['published_files'][path.name]=process._fingerprint(path)
        process._json(manifest_path,manifest)
        p.files=process._inventory(p.folder)
        with self.assertRaisesRegex(ValueError,'delingsoversikt'):p.verify()

    def test_header_and_separate_system_text(self):
        for header in ('small','medium','full'):
            p=self.prepare('ks',header=header,system_description='GENERIC-SYSTEM',local_system_history='LOCAL-USE',system_profile='SYSTEM-1')
            content=(p.folder/p.entry).read_text()
            self.assertIn('GENERIC-SYSTEM',content)
            self.assertIn('LOCAL-USE',content)
            self.assertEqual('Arkiveier (kanonisk kilde' in content,header!='small')
            self.assertEqual('Kontrollgrunnlag og leveransebinding' in content,header=='full')
            p.close()

    def test_summary_units_and_decision_warning(self):
        stat={'format_rows':[('fmt/1','X',5,'Akseptert i valgt profil'),('unknown','',2,'Ikke identifisert')]}
        text=context._format_summary(stat)
        self.assertIn('7 observasjoner',text)
        self.assertIn('Ikke identifisert',text)
        self.assertIn('PRONOM-observasjoner',context._inventory_html(stat,{}))
        self.assertEqual(process.read_system_profile('Legacy text')['description'],'Legacy text')
        profile=process.system_profile_payload('Generic','System','Vendor')
        self.assertEqual(process.read_system_profile(json.dumps({'model':'dwm.report-system-profile.v1',**profile})),profile)
        self.assertNotIn('local_history',profile)
        for status in ('requires_clarification','new_extraction_required'):
            self.assertTrue(professional.decision_text_warning({'status_code':status,'text':'Godkjennes'}))
        self.assertFalse(professional.decision_text_warning({'status_code':'accepted','text':'Godkjennes'}))
