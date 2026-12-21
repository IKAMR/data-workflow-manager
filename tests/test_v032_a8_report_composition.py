"""a8 logo, lego, restpoints and source overlap without review mutation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
import json
from hashlib import sha256
from zipfile import ZipFile

from noark5_workflow.reporting import qa_checklist_v021_a15
from noark5_workflow.reporting import report_composition_v032_a8 as composition
from noark5_workflow.reporting import report_process_v030_a23 as process
import test_v030_a23_report_process as fixture
import test_v032_a7_report_integrity as prior


class ReportCompositionTests(TestCase):
    setUp=fixture.ProcessTests.setUp
    prepare=fixture.ProcessTests.prepare
    note=fixture.ProcessTests.note
    check_links=prior.FinalReportTests.check_links

    def test_profile_search_and_explicit_legacy_completion(self):
        profiles={'1026 WebSak':process.system_profile_payload('Generic','WebSak','Acos'),
                  '2000 Other':process.system_profile_payload('Generic','Other','Acos')}
        for term in ('1026','web','SAK','web acos'):
            self.assertEqual(composition.profile_matches(term,profiles),['1026 WebSak'])
        self.assertEqual(composition.profile_matches('ACOS',profiles),list(profiles))
        self.assertEqual(process.read_system_profile('legacy')['name'],'')
        self.assertNotIn('local_history',profiles['1026 WebSak'])

    @skipUnless(all(find_spec(x) for x in ('PIL','reportlab','docx','pypdf','lxml')), 'document dependencies')
    def test_frozen_logo_and_modules_for_each_scope(self):
        from PIL import Image
        from pypdf import PdfReader
        from lxml import html
        with TemporaryDirectory() as tmp:
            logo=Path(tmp)/'synthetic.png'
            Image.new('RGB',(100,30),'navy').save(logo)
            digest=sha256(composition.logo_png(logo)).hexdigest()
            for scope in ('ks','depot','internal'):
                p=self.prepare(scope,logo_path=str(logo),formats=('pdf','docx'),sections={'summary','findings'})
                m=json.loads((p.folder/'evidensmanifest.json').read_text())
                self.assertEqual(m['depot_logo']['sha256'],digest)
                self.assertEqual(m['report_modules']['selected'],['findings','summary'])
                self.check_links(p)
                for r in ('ks','depot') if scope=='internal' else (scope,):
                    t=(p.folder/(r+'-rapport-utkast.html')).read_text()
                    self.assertIn('data:image/png;base64,',t)
                    self.assertNotIn(str(logo),t)
                    self.assertNotIn(r+'-vedlegg-b-arkivdeler.html',p.files)
                    self.assertIn(r+'-funn.jsonl',p.files)
                    self.assertIn('Faglige restpunkter',t)
                    for name in p.files:
                        if name.startswith(r+'-') and name.endswith('.html'):
                            self.assertIn(p.target.name,(p.folder/name).read_text())
                    pdf=PdfReader(p.folder/(r+'-rapport-utkast.pdf'))
                    self.assertTrue(pdf.pages[0].images)
                    for i,page in enumerate(pdf.pages,1):
                        self.assertIn('UTKAST',page.extract_text())
                        self.assertIn(f'Side {i} av {len(pdf.pages)}',page.extract_text())
                    with ZipFile(p.folder/(r+'-rapport-utkast.docx')) as z:
                        self.assertTrue(any(n.startswith('word/media/') for n in z.namelist()))
                        self.assertIn(b'NUMPAGES',z.read('word/footer1.xml'))
                Image.new('RGB',(100,30),'red').save(logo)
                p.verify()  # captured image, not a live external dependency
                p.close()
                Image.new('RGB',(100,30),'navy').save(logo)
            logo.write_text('not an image')
            with self.assertRaises(ValueError):composition.logo_png(logo)

    def test_exact_line_candidate_only_for_chosen_uniform_batch(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            base=dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M053',
                      metadata_id='M053',value='Synthetic',delivery_value=False,severity='ERROR',
                      file='arkivstruktur.xml',noark_version='5.0',review_group_id='group',
                      professional_status='acceptable_deviation',review_comment='Synthetic text',
                      reviewed_by='Synthetic reviewer',review_selected_for_report=True)
            ark=dict(source='Arkade 5',test_id='N5.22',message='Journalstatus: Synthetic - Antall: 2',
                     file='arkivstruktur.xml',severity='ERROR',lines=[10,20],professional_status='Ikke vurdert')
            rows=[ark,{**base,'lines':[10]},{**base,'lines':[20]}]
            (root/'ks-faglige-vurderinger.jsonl').write_text('')
            path=root/'ks-funn.jsonl'
            def data():
                path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                return composition.report_counts(root,'ks')
            result=data()
            self.assertEqual(result['group_count'],1)
            self.assertEqual(result['grouped_source_posts'],2)
            self.assertEqual(len(result['suggestions']),1)
            self.assertEqual(sum(result['rest'].values()),1)
            text=composition.restpoint_html(result,'ks',2)
            self.assertIn('side-000001.html#funn-1',text)
            self.assertNotIn('Synthetic text',text)
            rows[2]['lines']=[21]
            self.assertEqual(data()['suggestions'],[])
            rows[2]['lines']=[20]
            rows[2]['review_selected_for_report']=False
            self.assertEqual(data()['suggestions'],[])
            rows[2]['review_selected_for_report']=True
            rows[2]['review_group_id']='other'
            self.assertEqual(data()['suggestions'],[])

    def test_odt_missing_installation_is_explicit(self):
        from unittest.mock import patch
        from noark5_workflow.reporting.report_odt_v032_a8 import odt_bytes
        with patch('noark5_workflow.reporting.report_odt_v032_a8.libreoffice_executable',return_value=None):
            with self.assertRaisesRegex(RuntimeError,'LibreOffice Writer'):
                odt_bytes(b'')

    @skipUnless(all(find_spec(x) for x in ('PIL','docx','lxml')), 'document dependencies')
    def test_odt_recipient_packages(self):
        from noark5_workflow.reporting.report_odt_v032_a8 import libreoffice_executable
        from lxml import etree
        from PIL import Image
        if not libreoffice_executable():
            self.skipTest('LibreOffice Writer not installed')
        with TemporaryDirectory() as tmp:
            logo=Path(tmp)/'logo.png'
            Image.new('RGB',(100,30),'navy').save(logo)
            for scope in ('ks','depot','internal'):
                p=self.prepare(scope,logo_path=str(logo),formats=('odt',))
                try:
                    self.check_links(p)
                    self.assertEqual(json.loads((p.folder/'evidensmanifest.json').read_text())['report_formats'],['html','odt'])
                    for r in ('ks','depot') if scope=='internal' else (scope,):
                        name=r+'-rapport-utkast.odt'
                        self.assertIn(name,p.files)
                        self.assertNotIn(r+'-rapport-utkast.docx',p.files)
                        with ZipFile(p.folder/name) as z:
                            self.assertEqual(z.read('mimetype'),b'application/vnd.oasis.opendocument.text')
                            self.assertTrue(any(n.startswith('Pictures/') for n in z.namelist()))
                            content=etree.fromstring(z.read('content.xml'))
                            self.assertIn(p.target.name,''.join(content.itertext()))
                            hrefs=content.xpath('//*[local-name()="a"]/@*[local-name()="href"]')
                            self.assertIn(r+'-funn.csv',hrefs)
                            self.assertFalse(any(h.startswith('../') for h in hrefs))
                        p.verify()
                finally:
                    p.close()
