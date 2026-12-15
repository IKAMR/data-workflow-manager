"""Batch import without optional DIAS metadata; independent of Qt."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from app.batch_metadata_v030_a6 import choose_info, classify_info, import_optional_info
from app.noark5_batch_discovery_v027_a11 import (
    discover, assign_work, info_xml_candidates, create_direct_work_job,
)
from app.run_profiles_v022_a8 import builtin_profiles, toggle_arkade
from app.workflow_dependencies_v022_a7 import OPTIONAL_INDEX_IDS, validate_dependencies

ROOT = Path(__file__).resolve().parents[1]
LEGACY = b'<p:info xmlns:p="www.arkivverket.no/standarder/info"><system/></p:info>'
METS = b'<mets:mets xmlns:mets="http://www.loc.gov/METS/" LABEL="Test"/>'


class FakeApi:
    settings = {}

    def __init__(self):
        self.jobs = {}
        self.removed = []

    def create_job(self, **kwargs):
        job = SimpleNamespace(job_id=f'JOB-{len(self.jobs)+1:03}', **kwargs)
        self.jobs[job.job_id] = job
        return job

    def set_workflow(self, job_id, ids):
        self.jobs[job_id].workflow_ids = tuple(ids)

    def update_storage(self, job_id, values):
        for name, value in values.items():
            setattr(self.jobs[job_id], name, value)

    def use_selected_work_directly(self, job_id):
        self.jobs[job_id].effective_work_operations = self.jobs[job_id].work_operations

    def job_details(self, job_id):
        return SimpleNamespace(job=self.jobs[job_id])

    def remove_job(self, job_id):
        self.removed.append(job_id)
        self.jobs.pop(job_id)


class A6BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for i in range(23, 29):
            container = self.root / f'1502_{i:03}_example' / 'content' / 'sip' / 'content' / 'export'
            source = container / 'avleveringspakke'
            (source / 'DOKUMENT').mkdir(parents=True)
            (source / 'arkivstruktur.xml').write_text('<arkiv/>', encoding='utf-8')
            (container / 'info.xml').write_bytes(LEGACY)
        self.candidates = discover(self.root)

    def test_batch_five_jobs_without_importing_old_info(self):
        self.assertEqual(len(self.candidates), 6)
        selected = tuple(c for c in self.candidates if '1502_024' not in c.package_root.name)
        targets = assign_work(selected)
        api = FakeApi()
        for candidate in selected:
            choice = choose_info(info_xml_candidates(candidate), skip=True)
            job_id = create_direct_work_job(api, candidate, targets[candidate.source],
                                            workflow_ids=builtin_profiles()[-1].operation_ids)
            self.assertIsNone(import_optional_info(api.jobs[job_id], targets[candidate.source], choice))
            self.assertEqual(len(api.jobs[job_id].workflow_ids), 20)
            self.assertFalse((targets[candidate.source] / 'metadata').exists())
            self.assertEqual((candidate.source.parent / 'info.xml').read_bytes(), LEGACY)
        self.assertEqual(len(api.jobs), 5)
        self.assertEqual(api.removed, [])
        excluded = next(c for c in self.candidates if '1502_024' in c.package_root.name)
        self.assertFalse((excluded.package_root / 'repository_operations').exists())

    def test_legacy_retained_as_separate_hash_evidence(self):
        candidate = self.candidates[0]
        path = candidate.source.parent / 'info.xml'
        choice = choose_info((path,))
        self.assertEqual(choice.kind, 'legacy-info')
        work = self.root / 'work'
        read, persist = Mock(), Mock()
        result = import_optional_info(None, work, choice, read_mets=read, persist_mets=persist)
        self.assertIn('DIAS-metadata utsatt', result)
        read.assert_not_called()
        persist.assert_not_called()
        manifest, = (work / 'metadata' / 'received_info').glob('*/manifest.json')
        record = json.loads(manifest.read_text(encoding='utf-8'))
        self.assertEqual(record['sha256'], hashlib.sha256(LEGACY).hexdigest())
        self.assertFalse(record['applied_as_dias_metadata'])
        self.assertEqual((manifest.parent / record['preserved_file']).read_bytes(), LEGACY)
        self.assertEqual(path.read_bytes(), LEGACY)
        self.assertFalse((work / 'metadata' / 'depot_metadata.json').exists())
        self.assertIn('DIAS-metadata utsatt', import_optional_info(None, work, choice))

    def test_optional_mets_and_parser_failure(self):
        path = self.root / 'replacement.xml'
        path.write_bytes(METS)
        choice = choose_info((), explicit=path)
        self.assertEqual(choice.kind, 'mets')
        read, persist = Mock(return_value={'label': 'Test'}), Mock()
        self.assertIsNone(import_optional_info('job', self.root, choice, read_mets=read, persist_mets=persist))
        persist.assert_called_once_with('job', {'label': 'Test'}, path)
        read.side_effect = ValueError('parse error')
        self.assertIn('Jobben er opprettet', import_optional_info('job', self.root, choice,
                                                               read_mets=read, persist_mets=persist))

    def test_ambiguous_shared_and_invalid_metadata(self):
        path = self.candidates[0].source.parent / 'info.xml'
        other = self.root / 'invalid.xml'
        other.write_text('<bad', encoding='utf-8')
        self.assertEqual(classify_info(other), 'invalid')
        self.assertIsNone(choose_info((path, other)).path)
        self.assertIsNone(choose_info((path,), shared={path}).path)
        self.assertEqual(choose_info((path,), explicit=other).kind, 'invalid')
        self.assertIsNone(choose_info((path,), explicit=other, skip=True).path)

    def test_external_generic_source_folder_not_shared(self):
        external = self.root / 'external' / 'avleveringspakke'
        external.mkdir(parents=True)
        (external / 'info.xml').write_bytes(METS)
        for c in self.candidates:
            self.assertNotIn(external / 'info.xml', info_xml_candidates(c, external.parent))

    def test_four_profiles_keep_existing_operations(self):
        profiles = builtin_profiles()
        self.assertEqual([len(p.operation_ids) for p in profiles], [12, 15, 18, 20])
        new = profiles[-1]
        self.assertEqual(new.operation_ids, profiles[-2].operation_ids + OPTIONAL_INDEX_IDS)
        self.assertEqual(validate_dependencies(new.operation_ids), ())
        self.assertEqual(toggle_arkade(new, noark=False, pronom=True).operation_ids[-2:], OPTIONAL_INDEX_IDS)

    def test_gui_selects_before_work_and_registers_before_metadata(self):
        source = (ROOT / 'gui_qt/batch_discovery_v027_a11.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        methods = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        poll = ast.get_source_segment(source, methods['_poll'])
        add = ast.get_source_segment(source, methods['_add'])
        self.assertNotIn('_choose_work_folders', poll)
        self.assertIn('self._work_plans[candidate.source]', add)
        self.assertNotIn('_choose_work_folders(selected)', add)
        self.assertLess(add.index('register_choice('), add.index('import_optional_info('))
        self.assertLess(add.index('created.append(new_id)'), add.index('import_optional_info('))


if __name__ == '__main__':
    unittest.main()
