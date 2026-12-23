"""Delivery relations are explicit, scoped, and do not count as technical evidence."""
from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
from unittest import TestCase,skipUnless
import json

from app import report_delivery_relations_v032_a28 as model
from app import report_layout_v032_a27 as layout
from app import report_text_resolution_v032_a26 as resolution
from app import report_text_resources_v032_a25 as texts
from app import report_profiles_v032_a12 as profiles
from noark5_workflow.reporting import professional_report_v027_a32 as professional
import test_v032_a20_content_reports as unified

STAMP='2026-12-23T01:00:00+01:00'


def example():
    return dict(model.blank(),base='hist',base_reference='SYNTH-DELIVERY-1',
        migration={'method':'SYNTH-MIGRATION','actor':'SYNTH-VENDOR','date':'2025-01-01','reference':'SYNTH-METHOD-REF'},
        related=[{'kind':'noark_production','identity':'SYNTH-PROD-1','relation':'same_system','reference':'SYNTH-PROD-REF'},
                 {'kind':'siard','identity':'SYNTH-SIARD-1','relation':'supplement','reference':'SYNTH-SIARD-REF'}],
        versions=[{'role':'production','description':'SYNTH-PROD-VERSION','reference':'SYNTH-VERSION-REF'},
                  {'role':'archive','description':'SYNTH-ARCHIVE-VERSION <PDF>','reference':'SYNTH-VERSION-REF'}])


class ModelTests(TestCase):
    def test_requires_references_and_exact_roles(self):
        src=example()
        for mut in [dict(src,base_reference=''),dict(src,base='guess'),
                    dict(src,migration=dict(src['migration'],reference='')),
                    dict(src,migration=dict(src['migration'],date='2025-02-30')),
                    dict(src,related=src['related']*2),
                    dict(src,versions=[dict(src['versions'][0],reference='')])]:
            with self.subTest(mut=mut),self.assertRaises(ValueError):model.validate(mut)
        self.assertEqual(model.validate(src),src)
        self.assertEqual(model.field_values(None),dict.fromkeys(model.FIELDS))
        self.assertEqual(model.validate(model.blank()),model.blank())
        index={'job_uid':'SYNTH','depot_sha256':'a'*64}
        rec=model.record(src,index,'Synthetic',STAMP)
        self.assertEqual(model.field_values(rec)['related_siard_id'],'SYNTH-SIARD-1')
        self.assertIsNone(model.field_values(rec)['related_hist_id'])
        src['related'].append(dict(src['related'][1],identity='ANOTHER-SIARD'))
        self.assertIsNone(model.field_values(model.record(src,index,'Synthetic',STAMP))['related_siard_id'])
        self.assertIn('Arkivversjon',model.field_values(rec)['document_version_roles'])

    def test_record_binding_and_hash(self):
        index={'job_uid':'SYNTH','depot_sha256':'a'*64}
        value=model.record(example(),index,'Synthetic reviewer',STAMP)
        self.assertEqual(model.validate_record(value,index),value)
        for wrong in [dict(index,job_uid='OTHER'),dict(index,depot_sha256='b'*64)]:
            with self.assertRaises(ValueError):model.validate_record(value,wrong)
        manifest={'work_job_uid':'SYNTH','depot_report_sha256':'a'*64,
                  'report_delivery_relations':value,'report_delivery_relations_sha256':model.digest(value)}
        model.verify_manifest(manifest)
        manifest['report_delivery_relations']['data']['base_reference']='changed'
        with self.assertRaises(ValueError):model.verify_manifest(manifest)


class WorkTests(TestCase):
    setUp=unified.UnifiedTests.setUp
    prepare=unified.UnifiedTests.prepare

    def store(self,data=None,expected=None):
        rec=model.record(example() if data is None else data,self.index,'Synthetic reviewer',STAMP)
        return model.save(self.work,self.snapshot,self.index,rec,expected)

    def test_save_load_conflict_and_previous_revision(self):
        self.assertIsNone(model.load(self.work,self.index))
        first=self.store()
        self.assertEqual(model.load(self.work,self.index),first)
        with self.assertRaises(ValueError):self.store(model.blank())
        self.assertEqual(model.load(self.work,self.index),first)
        new= self.store(model.blank(),first)
        self.assertEqual(model.load(self.work,self.index),new)
        other=dict(self.index,depot_sha256='b'*64)
        with self.assertRaises(ValueError):model.load(self.work,other)
        self.assertEqual(model.load(self.work,other,allow_previous=True),new)
        with self.assertRaises(ValueError):model.load(self.work,dict(other,job_uid='other'),allow_previous=True)

    def test_no_unselected_or_unstored_context(self):
        first=model.record(example(),self.index,'Synthetic reviewer',STAMP)
        with self.assertRaises(ValueError):self.prepare(delivery_relations=first)
        self.store()
        p=self.prepare()
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text())
        self.assertNotIn('report_delivery_relations',manifest)
        self.assertNotIn('SYNTH-SIARD-1',(p.folder/p.entry).read_text(encoding='utf-8'))
        p.verify()

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_actual_formats_layout_rules_and_stale_preview(self):
        from pypdf import PdfReader
        from docx import Document
        value=self.store()
        row=texts.make('Synthetic migration',owner='Synthetic',module='R08',body='METHOD {{migration_method}}')
        cfg=dict(layout.defaults(),order=list(reversed(layout.GROUPS)),texts=layout.references([row]))
        c=professional.load_catalog(self.work,self.snapshot,self.index)
        ctx=resolution.context(self.snapshot,self.index,actors={'archive_creator':'Synthetic creator',
            'archive_owner':'Synthetic owner','depot':'Synthetic depot','reviewer':'Synthetic reviewer'},
            system_name='',system_vendor='',system_version='',target_name=self.f.target.name,
            generated_at=STAMP,catalog_revision=c.revision,delivery_metadata_sha256='',delivery_relations=value)
        proposal=resolution.proposals([row],ctx)[0]
        self.assertEqual(proposal['suggested_text'],'METHOD SYNTH-MIGRATION')
        p=self.prepare(formats=('pdf','docx'),report_layout=cfg,delivery_relations=value,
            text_resources=[row],text_decisions=[resolution.decision(proposal,'include',proposal['suggested_text'])],
            report_created_at=STAMP)
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text())
        self.assertEqual(manifest['report_delivery_relations'],value)
        self.assertEqual(manifest['report_scope_summary']['finding_count'],self.index['finding_count'])
        from lxml import html
        main=html.fromstring((p.folder/p.entry).read_text(encoding='utf-8')).text_content()
        reader=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        pdf='\n'.join(page.extract_text() for page in reader.pages)
        doc=Document(p.folder/'faglig-rapport-utkast.docx')
        word='\n'.join([x.text for x in doc.paragraphs]+[cell.text for table in doc.tables for r in table.rows for cell in r.cells])
        for content in (main,pdf,word):
            for marker in ('SYNTH-SIARD-1','SYNTH-PROD-1','SYNTH-ARCHIVE-VERSION','METHOD SYNTH-MIGRATION'):
                self.assertIn(marker,content)
        self.assertLess(main.index('Relaterte uttrekk'),main.index('Migrering og uttrekksmetode'))
        p.verify()
        self.store(model.blank(),value)
        with self.assertRaisesRegex(ValueError,'Leveransekonteksten er endret'):p.verify()
        self.assertFalse(self.f.target.exists())

    def test_standard_order_includes_context_and_unknown(self):
        value=self.store(model.blank())
        p=self.prepare(delivery_relations=value)
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('Migrering og uttrekksmetode',main)
        self.assertIn('Ikke dokumentert',main)
        self.assertIn('Ingen relasjoner dokumentert',main)
        p.verify()


@skipUnless(find_spec('PySide6'),'Native Qt not installed')
class DialogTests(TestCase):
    def test_edit_roundtrip(self):
        import subprocess,sys,os
        script="""from PySide6.QtWidgets import QApplication,QWidget
from gui_qt.report_delivery_relations_v032_a28 import DeliveryRelationsDialog
from test_v032_a28_delivery_relations import example
app=QApplication([])
parent=QWidget()
d=DeliveryRelationsDialog(parent,example())
assert d.parent() is parent
d.finish()
assert d.data==example()
"""
        subprocess.run([sys.executable,'-c',script],check=True,timeout=30,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONPATH=os.pathsep.join([str(Path.cwd()),str(Path.cwd()/'tests')])))
