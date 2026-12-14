"""Job-bound export proposals do not touch Source or Work."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from app.output_location_v030_a10 import propose_output, prepare_proposed_output


class OutputLocationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / 'uttrekk'
        self.source = self.root / 'content' / 'sip' / 'avleveringspakke'
        self.work = self.root / 'repository_operations' / 'dwm' / 'a01'
        self.source.mkdir(parents=True)
        self.work.mkdir(parents=True)
        self.report = self.work / 'report.json'
        self.report.write_text('{}', encoding='utf-8')
        self.snapshot = SimpleNamespace(work=self.work, report_path=self.report,
                                        job_id='JOB-002', job_uid='uid-002')
        self.write_job(self.source)

    def write_job(self, source):
        (self.work / 'job.json').write_text(json.dumps({
            'file_type': 'dwm-work-job', 'job_uid': 'uid-002',
            'job': {'job_id': 'JOB-002', 'source_extraction': str(source)},
        }), encoding='utf-8')

    def test_package_root_and_read_only_proposal(self):
        target = self.root / 'output_dwm'
        self.assertEqual(propose_output(self.snapshot), target)
        self.assertFalse(target.exists())
        self.assertEqual(prepare_proposed_output(self.snapshot, target), target)
        self.assertTrue(target.is_dir())
        self.assertEqual(prepare_proposed_output(self.snapshot, target), target)

    def test_source_overlap_blocks_proposal(self):
        self.write_job(self.root)
        self.assertIsNone(propose_output(self.snapshot))

    def test_other_job_or_changed_proposal_is_rejected(self):
        target = self.root / 'output_dwm'
        self.snapshot.job_uid = 'different'
        self.assertIsNone(propose_output(self.snapshot))
        with self.assertRaises(ValueError):
            prepare_proposed_output(self.snapshot, target)
        self.assertFalse(target.exists())

    def test_existing_file_is_never_replaced(self):
        target = self.root / 'output_dwm'
        target.write_text('keep', encoding='utf-8')
        self.assertIsNone(propose_output(self.snapshot))
        self.assertEqual(target.read_text(encoding='utf-8'), 'keep')

    def test_symlink_is_not_an_output_proposal(self):
        target = self.root / 'output_dwm'
        try:
            target.symlink_to(self.source, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('Symlink ikke tilgjengelig')
        self.assertIsNone(propose_output(self.snapshot))
