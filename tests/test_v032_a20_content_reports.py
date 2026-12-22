"""Content-defined report and profile/format integration on synthetic Work."""
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zipfile import ZipFile
import json

from app import report_profiles_v032_a12 as rp
from app import reusable_profiles_v032_a11 as legacy
from app.depot_profiles_v022_a1 import new_profile
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting.qa_paged_review_v023_a12 import review_page
from noark5_workflow.reporting import report_odt_v032_a8 as odt
import test_v030_a23_report_process as fixture
import test_v032_a7_report_integrity as prior

SCOPE=process.REPORT_SCOPE


class ProfileTests(TestCase):
    def test_legacy_variants_preserved_and_conflict_not_guessed(self):
        one=dict(rp.defaults('medium'),intro='Earlier A')
        two=dict(rp.defaults('medium'),intro='Earlier B')
        p=replace(new_profile(name='Synthetic depot'),report_variants={'ks:medium':one})
        self.assertEqual(rp.variant(p,SCOPE,'medium'),rp.validate_variant(one))
        p=replace(p,report_variants={'ks:medium':one,'depot:medium':two})
        self.assertTrue(rp.legacy_conflict(p,'medium'))
        self.assertEqual(rp.variant(p,SCOPE,'medium'),rp.defaults('medium'))
        new=replace(p,report_variants={**p.report_variants,rp.variant_key(SCOPE,'medium'):two})
        self.assertFalse(rp.legacy_conflict(new,'medium'))
        self.assertEqual(rp.variant(new,SCOPE,'medium'),rp.validate_variant(two))
        self.assertEqual(new.report_variants['ks:medium'],one)
        self.assertEqual(new.report_variants['depot:medium'],two)
        self.assertEqual(len(rp.validate_variants(new.report_variants)),3)

    def test_legacy_a11_uses_its_own_lego_not_depot_medium(self):
        data=legacy.standards()['standard:short'][1]
        p=rp.from_a11(data)
        self.assertEqual(p['annexes'],['A','C'])
        self.assertFalse(p['editable_full_findings'])
        self.assertEqual(p['formats'],['pdf'])
        effective=rp.validate_variant(dict(p,formats=[],annexes=['D']))
        frozen=rp.a11_presentation('custom:synthetic','Synthetic',data,effective)
        self.assertEqual(rp.validate_presentation(frozen,SCOPE)['effective'],effective)
        self.assertTrue(frozen['modified'])
        base=rp.validate_variant(dict(rp.defaults('full'),editable_full_findings=True))
        p=replace(new_profile(name='Synthetic depot'),report_variants={'faglig:full':base})
        p=rp.migrate_legacy(p,data,SCOPE,'full')
        self.assertFalse(p.report_variants['faglig:full']['editable_full_findings'])
        self.assertEqual(p.report_variants['faglig:full']['annexes'],['A','C'])


class UnifiedTests(TestCase):
    setUp=fixture.ProcessTests.setUp
    note=fixture.ProcessTests.note

    def prepare(self, *, formats=(), chosen=(), data=None, **kw):
        c=professional.load_catalog(self.work,self.snapshot,self.index)
        selection=professional.Selection(c.revision,language='nb-NO',report=tuple(chosen))
        args=dict(formats=formats,archive_creator='Synthetic creator',archive_owner='Synthetic owner',
                  depot_name='Synthetic depot',reviewer='Synthetic reviewer',page_rows=3)
        if data is not None:
            args.update(header=data['header'],sections=data['sections'],detail_modules=data['detail_modules'],
                        formats=data['formats'],pdf_full_findings=data['pdf_full_findings'],editable_full_findings=data['editable_full_findings'],
                        presentation=rp.presentation(None,SCOPE,'medium',data),logo_data=rp.default_logo())
        args.update(kw)
        p=process.prepare_report(self.work,self.snapshot,self.index,self.f.target,selection=selection,**args)
        self.addCleanup(lambda:p.close() if p.stage.exists() else None)
        return p

    def test_single_report_legacy_content_flags_exact_bytes(self):
        rows=review_page(self.work,self.index)['rows']
        for row,flags,comment in zip(rows,[(True,False),(False,True),(True,True),(False,False)],
                                     ['MARK-A','MARK-B','MARK-C','EXCLUDED-D']):
            self.f.events.append({'job_uid':self.index['job_uid'],'depot_report_sha256':self.index['depot_sha256'],
                'finding_key':row['finding_key'],'status':'requires_clarification','comment':comment,
                'include_in_ks':flags[0],'include_in_depot':flags[1],'author':{'display_name':'Synthetic'},
                'created_utc':'2026-12-12T00:00:00Z'})
        a=self.note('INCLUDED-ANNOTATION')
        self.note('EXCLUDED-ANNOTATION')
        data=rp.validate_variant(dict(rp.defaults('medium'),formats=[],pdf_full_findings=False,
            editable_full_findings=False,annexes=['B'],top=['counts'],intro='LEGO <synthetic>'))
        p=self.prepare(chosen=('annotation:'+a['annotation_id'],),data=data)
        m=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(set(m['report_scope_summary']['selected']),{SCOPE})
        self.assertEqual(m['report_scope_summary']['selected'][SCOPE]['reviewed_source_posts'],3)
        self.assertEqual(m['report_formats'],['html'])
        self.assertEqual(m['report_profile']['effective'],data)
        self.assertEqual(m['report_actors']['reviewer'],'Synthetic reviewer')
        self.assertNotIn('recipient',m['a23_process'])
        self.assertFalse(any(n.startswith(('ks-','depot-')) for n in p.files))
        self.assertEqual(p.entry,'faglig-rapport-utkast.html')
        self.assertIn('faglig-vedlegg-b-arkivdeler.html',p.files)
        self.assertFalse(any(n.startswith(('faglig-vedlegg-a','faglig-vedlegg-c','faglig-vedlegg-d')) for n in p.files))
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        for label in ('Arkivskaper','Arkiveier','Arkivdepot','Utførende','Synthetic creator','Synthetic owner',
                      'Synthetic depot','Synthetic reviewer','LEGO &lt;synthetic&gt;'):
            self.assertIn(label,main)
        self.assertNotIn('Rapportmottaker',main)
        records=[json.loads(line) for line in (p.folder/'faglig-funn.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(records),self.index['finding_count'])
        comments=[r['review_comment'] for r in records]
        self.assertEqual(comments.count('MARK-A'),1)
        self.assertEqual(comments.count('MARK-B'),1)
        self.assertEqual(comments.count('MARK-C'),1)
        self.assertNotIn('EXCLUDED-D',comments)
        notes=(p.folder/'faglig-faglige-vurderinger.jsonl').read_text(encoding='utf-8')
        self.assertIn('INCLUDED-ANNOTATION',notes)
        self.assertNotIn('EXCLUDED-ANNOTATION',notes)
        prior.FinalReportTests.check_links(self,p)
        before={name:(p.folder/name).read_bytes() for name in p.files}
        dest=p.publish()
        self.assertEqual(before,{name:(dest/name).read_bytes() for name in before})

    @skipUnless(all(find_spec(n) for n in ('lxml','docx','reportlab')), 'document dependencies')
    def test_format_matrix_without_libreoffice(self):
        for formats in ((),('pdf',),('docx',),('pdf','docx')):
            with self.subTest(formats=formats),patch.object(odt,'libreoffice_executable',return_value=None):
                data=rp.validate_variant(dict(rp.defaults('medium'),formats=list(formats),pdf_full_findings=False,
                    editable_full_findings=False,annexes=['C']))
                p=self.prepare(data=data)
                for fmt in ('pdf','docx','odt'):
                    self.assertEqual('faglig-rapport-utkast.'+fmt in p.files,fmt in formats)
                if 'pdf' in formats:
                    self.assertTrue((p.folder/'faglig-rapport-utkast.pdf').read_bytes().startswith(b'%PDF'))
                if 'docx' in formats:
                    from docx import Document
                    doc=Document(p.folder/'faglig-rapport-utkast.docx')
                    text='\n'.join(par.text for par in doc.paragraphs)
                    for actor in ('Synthetic creator','Synthetic owner','Synthetic depot','Synthetic reviewer'):
                        self.assertIn(actor,text)
                prior.FinalReportTests.check_links(self,p)
                p.verify()
                p.close()

    def test_odt_missing_fails_before_staging_only_when_requested(self):
        with patch.object(odt,'libreoffice_executable',return_value=None):
            with self.assertRaisesRegex(ValueError,'LibreOffice'):
                self.prepare(formats=('odt',))
            self.assertFalse(self.f.target.exists())
            self.assertFalse(list(self.f.target.parent.glob('.dwm-a23-private-*')))
            p=self.prepare(formats=())
            self.assertTrue((p.folder/p.entry).is_file())

    def test_no_optional_chapters_still_valid(self):
        data=rp.validate_variant(dict(rp.defaults('short'),sections=[],detail_modules=[],formats=[],
                  annexes=[],top=[],pdf_full_findings=False,editable_full_findings=False))
        p=self.prepare(data=data)
        self.assertTrue((p.folder/p.entry).is_file())
        self.assertFalse(any('vedlegg-' in n for n in p.files))
        prior.FinalReportTests.check_links(self,p)

    def test_installed_a51_projection_does_not_make_recipient_guide(self):
        from types import SimpleNamespace
        from noark5_workflow.reporting import observed_assessment_projection_v027_a51 as projection
        status=SimpleNamespace(_linked_parts=lambda row,known: ())
        with patch.object(professional,'_annotation_rows',professional._annotation_rows), \
                patch.object(professional,'_write_supplement',professional._write_supplement), \
                patch.object(professional,'_a51_observed_projection',False,create=True):
            projection.install_projection(professional,status)
            note=self.note('SYNTHETIC-PROJECTION')
            p=self.prepare(chosen=('annotation:'+note['annotation_id'],))
            self.assertFalse(any('delingsoversikt' in n for n in p.files))
            self.assertIn('SYNTHETIC-PROJECTION',(p.folder/'faglig-faglige-vurderinger.jsonl').read_text(encoding='utf-8'))
            prior.FinalReportTests.check_links(self,p)
            p.verify()

    def test_recheck_and_no_overwrite(self):
        p=self.prepare()
        self.note('Later revision')
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())

    @skipUnless(all(find_spec(n) for n in ('lxml','docx')), 'document dependencies')
    def test_odt_only_if_writer_available(self):
        if not odt.libreoffice_executable():self.skipTest('Local LibreOffice not installed')
        p=self.prepare(formats=('odt',))
        self.assertIn('faglig-rapport-utkast.odt',p.files)
        self.assertNotIn('faglig-rapport-utkast.docx',p.files)
        with ZipFile(p.folder/'faglig-rapport-utkast.odt') as z:
            self.assertEqual(z.read('mimetype'),b'application/vnd.oasis.opendocument.text')
            self.assertIsNone(z.testzip())
        p.verify()
