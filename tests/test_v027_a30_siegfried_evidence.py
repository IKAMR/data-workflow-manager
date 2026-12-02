"""Regression: A210 with several same-second Siegfried runs."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / 'noark5_workflow' / 'operations' / 'canonical_siegfried_selector_v027_a30.py'


class EvidenceError(ValueError):
    pass


def load_selector():
    # Standalone selector contract: no PySide6, no repository checkout required.
    package = types.ModuleType('noark5_workflow')
    package.__path__ = []
    ops = types.ModuleType('noark5_workflow.operations')
    ops.__path__ = []
    base = types.ModuleType('noark5_workflow.operations.canonical_evidence_v022_a7')
    base.EvidenceError = EvidenceError
    base._read = lambda path: json.loads(path.read_text(encoding='utf-8'))
    base._hash = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    base._within = lambda root, rel: (root / rel)
    base._source_token = lambda val: str(val or '').replace('\\', '/').rstrip('/').casefold()
    base._members = lambda root, pattern: sorted(root.glob(pattern))
    with patch.dict(sys.modules, {'noark5_workflow': package,
                                  'noark5_workflow.operations': ops,
                                  'noark5_workflow.operations.canonical_evidence_v022_a7': base}):
        spec = importlib.util.spec_from_file_location('a30_selector_unit', SOURCE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.select_external_sources


class A30SiegfriedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.job = {'job_id': 'JOB-001', 'job_uid': 'uid-1'}
        self.write('job.json', {'job': {'source_extraction': 'G:/source'}})
        self.select = load_selector()

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')
        return path

    def add(self, rid, when='2026-11-25T15:54:00Z', *, source='G:/source', uid='uid-1', stats_id=None, count=9):
        folder = 'external_evidence/siegfried/' + rid
        self.write(folder + '/manifest.json', {
            'job_id': 'JOB-001', 'job_uid': uid, 'run_id': rid, 'created_at': when,
            'source_root': source, 'files_total': count,
        })
        self.write(folder + '/pronom_statistics.json', {
            'run_id': rid if stats_id is None else stats_id, 'files_total': count,
        })

    def test_equal_timestamps_select_one_run_by_run_id(self):
        self.add('20261125T155400Z-aaaaaaaaaa')
        self.add('20261125T155400Z-bbbbbbbbbb')
        result = self.select(self.root, self.job)
        self.assertIn('bbbbbbbbbb', result['siegfried_pronom']['manifest'])
        self.assertIn('bbbbbbbbbb', result['siegfried_pronom']['file'])
        self.assertEqual(len(result), 1)
        self.assertEqual(len(result['siegfried_pronom']['sha256']), 64)

    def test_newest_created_at_precedes_run_id(self):
        self.add('20261125T155400Z-ffffffffff', '2026-11-25T15:54:00Z')
        self.add('20261126T120000Z-aaaaaaaaaa', '2026-11-26T12:00:00Z')
        result = self.select(self.root, self.job)
        self.assertIn('20261126T120000Z', result['siegfried_pronom']['file'])

    def test_mismatch_statistics_run_id_is_blocked(self):
        self.add('20261125T155400Z-aaaaaaaaaa', stats_id='other')
        with self.assertRaisesRegex(EvidenceError, 'ulike kjøringer'):
            self.select(self.root, self.job)

    def test_wrong_source_is_blocked(self):
        self.add('20261125T155400Z-aaaaaaaaaa', source='G:/different')
        with self.assertRaisesRegex(EvidenceError, 'annen Source'):
            self.select(self.root, self.job)

    def test_wrong_job_uid_is_blocked(self):
        self.add('20261125T155400Z-aaaaaaaaaa', uid='wrong-uid')
        with self.assertRaisesRegex(EvidenceError, 'varig jobb-ID'):
            self.select(self.root, self.job)

    def test_manifest_directory_id_mismatch_is_blocked(self):
        self.add('20261125T155400Z-aaaaaaaaaa')
        path = self.root / 'external_evidence/siegfried/20261125T155400Z-aaaaaaaaaa/manifest.json'
        data = json.loads(path.read_text())
        data['run_id'] = '20261125T155400Z-bbbbbbbbbb'
        path.write_text(json.dumps(data))
        with self.assertRaises(EvidenceError):
            self.select(self.root, self.job)

    def test_one_legacy_run_without_run_id_remains_accepted(self):
        self.add('run1')
        folder = self.root / 'external_evidence/siegfried/run1'
        for name in ('manifest.json', 'pronom_statistics.json'):
            file = folder / name
            data = json.loads(file.read_text())
            data.pop('run_id', None)
            file.write_text(json.dumps(data))
        result = self.select(self.root, self.job)
        self.assertIn('run1/pronom_statistics.json', result['siegfried_pronom']['file'])

    def test_older_manifest_without_run_id_accepts_statistics_identity(self):
        self.add('run1')
        manifest = self.root / 'external_evidence/siegfried/run1/manifest.json'
        data = json.loads(manifest.read_text())
        data.pop('run_id')
        manifest.write_text(json.dumps(data))
        result = self.select(self.root, self.job)
        self.assertIn('run1/pronom_statistics.json', result['siegfried_pronom']['file'])

    def test_older_statistics_without_run_id_accepts_manifest_identity(self):
        self.add('run1')
        stat = self.root / 'external_evidence/siegfried/run1/pronom_statistics.json'
        data = json.loads(stat.read_text())
        data.pop('run_id')
        stat.write_text(json.dumps(data))
        result = self.select(self.root, self.job)
        self.assertIn('run1/pronom_statistics.json', result['siegfried_pronom']['file'])

    def test_one_sided_run_id_must_match_directory(self):
        self.add('run1')
        manifest = self.root / 'external_evidence/siegfried/run1/manifest.json'
        data = json.loads(manifest.read_text())
        data.pop('run_id')
        manifest.write_text(json.dumps(data))
        stat = self.root / 'external_evidence/siegfried/run1/pronom_statistics.json'
        data = json.loads(stat.read_text())
        data['run_id'] = 'different-run'
        stat.write_text(json.dumps(data))
        with self.assertRaisesRegex(EvidenceError, 'konsistent run_id'):
            self.select(self.root, self.job)

    def test_two_legacy_runs_same_time_still_rejected(self):
        for rid in ('run1', 'run2'):
            self.add(rid)
            folder = self.root / 'external_evidence/siegfried' / rid
            for name in ('manifest.json', 'pronom_statistics.json'):
                file = folder / name
                data = json.loads(file.read_text())
                data.pop('run_id', None)
                file.write_text(json.dumps(data))
        with self.assertRaisesRegex(EvidenceError, 'samme tidspunkt'):
            self.select(self.root, self.job)

    def test_two_legacy_runs_different_times_select_newest(self):
        self.add('run1', when='2026-11-20T12:00:00Z')
        self.add('run2', when='2026-11-21T12:00:00Z')
        for rid in ('run1', 'run2'):
            folder = self.root / 'external_evidence/siegfried' / rid
            for name in ('manifest.json', 'pronom_statistics.json'):
                file = folder / name
                data = json.loads(file.read_text())
                data.pop('run_id', None)
                file.write_text(json.dumps(data))
        result = self.select(self.root, self.job)
        self.assertIn('run2/pronom_statistics.json', result['siegfried_pronom']['file'])

    def test_no_siegfried_is_non_blocking(self):
        self.assertEqual(self.select(self.root, self.job), {})

    def test_a20_wiring_is_present(self):
        text = (SOURCE.parent / 'canonical_evidence_v027_a20.py').read_text(encoding='utf-8')
        self.assertIn('base._select_external_sources = select_external_sources', text)


if __name__ == '__main__':
    unittest.main()
