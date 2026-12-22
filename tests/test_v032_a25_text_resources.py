"""Immutable reusable text revisions and optional fixed summary front page."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from copy import deepcopy
import json

from app import report_text_resources_v032_a25 as texts
from app import reusable_profiles_v032_a11 as profiles
from app import report_profiles_v032_a12 as rp
from noark5_workflow.reporting import report_process_v030_a23 as process
import test_v032_a20_content_reports as unified
import test_v032_a7_report_integrity as prior


def sample(body='Synthetic standard text', **kw):
    return texts.make('Synthetic text',owner='Synthetic depot',body=body,module='R05',**kw)


class TextStoreTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.store=texts.TextResources(self.root/'texts')

    def test_versions_are_immutable_and_portable(self):
        one=sample()
        self.store.save(one)
        two=self.store.revise(one,label='Synthetic text',owner='Synthetic depot',body='Second revision',
            module='R05',language='nb-NO',category='system')
        self.assertEqual(two['data']['resource_id'],one['data']['resource_id'])
        self.assertEqual(two['data']['revision'],2)
        self.assertEqual(self.store.list()[0][texts.key(one)],one)
        self.assertEqual(self.store.list()[0][texts.key(two)],two)
        with self.assertRaisesRegex(ValueError,'nyeste'):
            self.store.revise(one,label='stale',owner='Synthetic depot',body='stale',module='R05',language='nb-NO',category='system')
        imported=deepcopy(two);imported['data']['body']='Conflict'
        with self.assertRaises(FileExistsError):self.store.save(imported)
        with self.assertRaisesRegex(ValueError,'én revisjon'):texts.freeze([one,two])
        path=self.root/'export.json';profiles.write(path,two,texts.KIND)
        other=texts.TextResources(self.root/'other')
        other.save(profiles.read(path,texts.KIND))
        self.assertEqual(other.list()[0][texts.key(two)],two)
        other.save(two) # identical import is idempotent

    def test_declared_fields_are_not_evaluated(self):
        row=sample('System: {{system_name}}')
        self.assertEqual(row['data']['fields'],['system_name'])
        self.store.save(row)
        with self.assertRaisesRegex(ValueError,'dynamiske felt'):texts.freeze([row])
        with self.assertRaises(ValueError):sample('Invalid {{__import__}}')
        with self.assertRaises(ValueError):sample('Invalid {{system_name')
        bad=deepcopy(row);bad['data']['fields']=[]
        with self.assertRaises(ValueError):profiles.validate(bad,texts.KIND)

    def test_exact_frozen_snapshot_and_digest(self):
        one=sample();frozen=texts.freeze([one]);texts.verify_frozen(frozen)
        one['data']['body']='Edited after selection'
        self.assertEqual(frozen[0]['resource']['data']['body'],'Synthetic standard text')
        frozen[0]['resource']['data']['body']='Tampered'
        with self.assertRaisesRegex(ValueError,'avtrykk'):texts.verify_frozen(frozen)

    def test_standard_profile_defaults_remain(self):
        for level in ('short','medium','full'):
            data=rp.defaults(level)
            self.assertEqual(rp.variant(None,'faglig',level),data)
            self.assertEqual(rp.validate_variant(data),data)
        self.assertEqual(set(profiles.standards()),{'standard:short','standard:medium','standard:full'})


class TextReportTests(TestCase):
    setUp=unified.UnifiedTests.setUp
    prepare=unified.UnifiedTests.prepare
    note=unified.UnifiedTests.note

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_summary_first_page_and_frozen_text_in_documentation(self):
        from pypdf import PdfReader
        from docx import Document
        from lxml import html
        resource=sample('STANDARD SYNTHETIC <plain> & safe')
        data=rp.validate_variant(dict(rp.defaults('medium'),formats=['pdf','docx'],annexes=['A','C'],
                    pdf_full_findings=False,editable_full_findings=False))
        p=self.prepare(data=data,text_resources=[resource],summary_front_page=True)
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['report_front_page'],'summary')
        self.assertEqual(manifest['report_text_resources'],texts.freeze([resource]))
        doc=html.fromstring((p.folder/p.entry).read_text(encoding='utf-8'))
        front=doc.xpath('//div[@class="dwm-summary-front"]')[0].text_content()
        self.assertIn('Ingen registrert vurdering i rapportgrunnlaget',front)
        self.assertNotIn('STANDARD SYNTHETIC',front)
        self.assertIn('STANDARD SYNTHETIC <plain> & safe',doc.text_content())
        reader=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        first=reader.pages[0].extract_text()
        self.assertIn('Kort faglig sammendrag',first)
        self.assertIn('UTKAST',first)
        self.assertNotIn('STANDARD SYNTHETIC',first)
        self.assertNotIn('Innholdsfortegnelse',first)
        self.assertIn('STANDARD SYNTHETIC', '\n'.join(page.extract_text() for page in reader.pages[1:]))
        self.assertTrue(any('Vedlegg A' in page.extract_text() for page in reader.pages[1:]))
        word=Document(p.folder/'faglig-rapport-utkast.docx')
        self.assertEqual(next(par.text for par in word.paragraphs if par.text.strip()),'Kort faglig sammendrag – UTKAST')
        breaks=[i for i,par in enumerate(word.paragraphs) if par._p.xpath('.//w:br[@w:type="page"]')]
        detail=next(i for i,par in enumerate(word.paragraphs) if 'Faglig kontroll- og vurderingsgrunnlag' in par.text)
        self.assertLess(breaks[0],detail)
        self.assertTrue(any('STANDARD SYNTHETIC' in par.text for par in word.paragraphs))
        resource['data']['body']='Changed afterwards'
        p.verify()
        prior.FinalReportTests.check_links(self,p)

    def test_no_summary_or_resource_required_and_no_dynamic_selection(self):
        p=self.prepare()
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertNotIn('dwm-summary-front',main)
        self.assertNotIn('Valgte standardtekster',main)
        self.assertEqual(json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))['report_text_resources'],[])
        p.close()
        with self.assertRaisesRegex(ValueError,'dynamiske felt'):
            self.prepare(text_resources=[sample('System: {{system_name}}')])
        self.assertFalse(self.f.target.exists())
