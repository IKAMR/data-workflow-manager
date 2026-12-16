"""A265 is planned after A260; A29 remains one exact, reusable Work product."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import shutil
import unittest
from hashlib import sha256

from app import document_index_v027_a29 as a29
from app.workflow_dependencies_v022_a7 import (DOCUMENT_REGISTER_ID, ensure_a7_processing,
    validate_dependencies, OPTIONAL_INDEX_IDS)
from app.noark5_document_workbench_v027_a6 import find_document_index
from app.run_profiles_v022_a8 import builtin_profiles
from noark5_workflow.operations.document_register_v031_a10 import PrepareDocumentRegisterOperation


class PlanningTests(unittest.TestCase):
    def test_new_plans_only_with_relevant_inputs(self):
        for p in builtin_profiles():
            ids=p.operation_ids
            self.assertEqual(validate_dependencies(ids),())
            self.assertEqual(ids.count(DOCUMENT_REGISTER_ID),1)
            self.assertGreater(ids.index(DOCUMENT_REGISTER_ID),ids.index('build_noark5_qa_draft'))
            for optional in OPTIONAL_INDEX_IDS:
                if optional in ids:self.assertLess(ids.index(DOCUMENT_REGISTER_ID),ids.index(optional))
        technical=('run_noark5_xpath_tests_2026','siegfried_pronom_identification')
        self.assertNotIn(DOCUMENT_REGISTER_ID,ensure_a7_processing(technical))
        self.assertNotIn(DOCUMENT_REGISTER_ID,ensure_a7_processing(technical[:1],prepare_register=True))
        self.assertTrue(validate_dependencies((DOCUMENT_REGISTER_ID,)))

    def test_operation_uses_existing_register_and_preserves_failures(self):
        meta=dict(reconciliation={'state':'work_sha256_verified'},index_relative_path='index.sqlite',
                  run_id='r',report_sha256='a',index_sha256='b',files_total=3)
        ctx=SimpleNamespace(work_operations=Path('.'),cancelled=lambda:False,progress=lambda *a:None,
                            log=lambda *a:None)
        with patch('noark5_workflow.operations.insight_indices_v027_a54._selection',return_value='selection'), \
             patch('app.insight_preparation_v027_a52.snapshot_for_job',return_value=(SimpleNamespace(work=Path('.')),None,None,None)), \
             patch.object(a29,'selected_inventory',return_value={'selected':True}), \
             patch.object(a29,'register_status',return_value=('ready',meta,'')) as status, \
             patch.object(a29,'build_document_index',return_value=meta) as builder:
            r=PrepareDocumentRegisterOperation().run(ctx)
            self.assertTrue(r.ok)
            self.assertTrue(r.data['reused'])
            self.assertFalse(r.data['automatic_approval'])
            builder.assert_not_called()
            status.return_value=('missing_or_stale',None,'Mangler')
            builder.side_effect=ValueError('grunnlag mangler')
            r=PrepareDocumentRegisterOperation().run(ctx)
            self.assertFalse(r.ok)
            self.assertEqual(r.data['state'],'blocked')


class RegisterTests(unittest.TestCase):
    def setUp(self):
        # Reuse existing synthetic A6 XML/Work/Siegfried fixture, without
        # invoking its unrelated test suite or changing its test semantics.
        try:
            from test_v027_a6_document_workbench import DocumentTest
        except ImportError:
            from tests.test_v027_a6_document_workbench import DocumentTest
        self.f=DocumentTest()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        f=self.f
        self.bind_inventory()

    def bind_inventory(self, recorded_source=None):
        f=self.f
        m=f.run_dir/'manifest.json'
        f.run_manifest['source_scope']='DOKUMENT'
        if recorded_source is not None:
            f.run_manifest['source_root']=str(recorded_source)
        m.write_text(json.dumps(f.run_manifest),encoding='utf-8')
        stats=f.run_dir/'pronom_statistics.json'
        stats.write_text('{}',encoding='utf-8')
        def digest(p):return sha256(p.read_bytes()).hexdigest()
        ref={'file':stats.relative_to(f.work).as_posix(),'sha256':digest(stats),
             'manifest':m.relative_to(f.work).as_posix(),'manifest_sha256':digest(m)}
        c=f.work/'noark5_evidence/canonical-results.json'
        c.parent.mkdir(exist_ok=True)
        c.write_text(json.dumps({'a7_evidence_sources':{'siegfried_pronom':ref}}),encoding='utf-8')
        self.inventory=dict(run_id=f.run_dir.name,files=len(f.rows),scope='DOKUMENT',source=ref['file'],
            sha=ref['sha256'],manifest=ref['manifest'],manifest_sha=ref['manifest_sha256'],canonical_sha=digest(c))

    def test_exact_selected_run_offline_and_reuse(self):
        f=self.f
        # A newer unselected folder must never take precedence.
        newer=f.run_dir.parent/'20261231T000000Z-new'
        shutil.copytree(f.run_dir,newer)
        self.assertIsNone(a29.build_document_index(f.snapshot,inventory=self.inventory,reuse_only=True))
        meta=a29.build_document_index(f.snapshot,inventory=self.inventory)
        self.assertEqual(meta['run_id'],f.run_dir.name)
        self.assertEqual(meta['reconciliation']['state'],'work_sha256_verified')
        self.assertEqual(a29.build_document_index(f.snapshot,inventory=self.inventory),meta)
        f.source.rename(f.root/'offline')
        self.assertEqual(find_document_index(f.snapshot,inventory=self.inventory),meta)

    def test_tampered_raw_is_not_reused_by_active_builder(self):
        f=self.f
        a29.build_document_index(f.snapshot,inventory=self.inventory)
        with (f.run_dir/'siegfried_files.jsonl').open('ab') as stream:stream.write(b'\n')
        with self.assertRaisesRegex(ValueError,'endret'):
            a29.build_document_index(f.snapshot,inventory=self.inventory)
        with self.assertRaisesRegex(ValueError,'endret'):
            a29.find_saved_register(f.snapshot,self.inventory,verify_raw=True)

    def test_offline_manifest_spelling_differs_from_resolved_source(self):
        f=self.f
        # Model Windows 8.3 alias expansion without depending on NTFS
        # short-name generation being enabled on the test machine.
        alternate=f.source.parent/'SOURCE~1'
        self.bind_inventory(recorded_source=alternate)
        with patch.object(a29.a6,'_source_root',return_value=f.source.resolve()):
            meta=a29.build_document_index(f.snapshot,inventory=self.inventory)
            self.assertEqual(meta['source_root'],str(f.source.resolve()))
            self.assertEqual(meta['source_root_recorded'],str(alternate))
            self.assertEqual(a29.build_document_index(f.snapshot,inventory=self.inventory),meta)
        f.source.rename(f.root/'offline')
        with patch.object(a29.a6,'_source_root',side_effect=AssertionError('Source read')):
            self.assertEqual(a29.find_saved_register(f.snapshot,self.inventory,verify_raw=True),meta)
            self.assertEqual(find_document_index(f.snapshot,inventory=self.inventory),meta)
            with (f.run_dir/'siegfried_files.jsonl').open('ab') as stream:
                stream.write(b'\n')
            with self.assertRaisesRegex(ValueError,'endret'):
                a29.find_saved_register(f.snapshot,self.inventory,verify_raw=True)

    def test_wrong_manifest_and_cancel_do_not_publish(self):
        f=self.f
        with self.assertRaises(ValueError):
            a29.build_document_index(f.snapshot,inventory={**self.inventory,'manifest_sha':'a'*64})
        with self.assertRaises((ValueError,OSError)):
            a29.build_document_index(f.snapshot,inventory=self.inventory,cancelled=lambda:True)
        self.assertFalse(list((f.work/'noark5_evidence').rglob('*.sqlite')))

if __name__=='__main__':unittest.main()
