"""Exercise real save operations with an injected Windows lock and competing writer."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from noark5_workflow.core import atomic_publish_v030_a26 as atomic
from noark5_workflow.core.job_store import save_job_list, JobListFormatError
from noark5_workflow.core.job import JobBatch
from app.storage_portability_v019_a4 import _write_portable_manifest, PORTABLE_FILE, DwmApiError


class GuardedPublication(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ref = self.root / 'job.json'
        self.ref.write_text('{}')
        self.api = NS(_work_references={'JOB-001': self.ref})
        self.item = NS(job_id='JOB-001', job_uid='example', roles=(), work_manifest_before=None)

    def write_manifest(self):
        _write_portable_manifest(self.api, self.item, 'old', 'new')

    def check_publish(self, target, save, conflict=None):
        original = os.replace
        attempts = []
        def transient(src, dst):
            # The writer resolves the parent; TEMP may use its 8.3 alias.
            # The target file need not exist yet, so compare its directory.
            destination = Path(dst)
            if destination.name == target.name and destination.parent.samefile(target.parent):
                attempts.append(src)
                if len(attempts) == 1:
                    error = PermissionError('transient')
                    error.winerror = 5
                    raise error
            return original(src, dst)
        def competitor(delay):
            target.write_text('external writer')
        with patch('os.replace', side_effect=transient):
            if conflict:
                with patch.object(atomic, 'sleep', side_effect=competitor):
                    with self.assertRaises(conflict):
                        save()
                self.assertEqual(target.read_text(), 'external writer')
                self.assertEqual(len(attempts), 1)
            else:
                save()
                self.assertGreaterEqual(len(attempts), 2)
                self.assertEqual(len(set(attempts)), 1)
                self.assertTrue(json.loads(target.read_text(encoding='utf-8')))
        self.assertFalse(list(self.root.glob('*.tmp')))

    def test_joblist_retry(self):
        path = self.root / 'list.n5jobs'
        self.check_publish(path, lambda: save_job_list(path, JobBatch()))

    def test_joblist_conflict_during_wait(self):
        path = self.root / 'list.n5jobs'
        save_job_list(path, JobBatch())
        self.check_publish(path, lambda: save_job_list(path, JobBatch()), JobListFormatError)

    def manifest_alias(self):
        # Exercise different spellings of the same parent on every platform,
        # even without Windows 8.3 aliases or permission to create symlinks.
        child = self.root / 'alias'
        child.mkdir()
        alias = child / '..' / PORTABLE_FILE
        self.assertNotEqual(alias, self.root / PORTABLE_FILE)
        self.assertTrue(alias.parent.samefile(self.root))
        return alias

    def test_manifest_retry(self):
        self.check_publish(self.manifest_alias(), self.write_manifest)

    def test_manifest_conflict_during_wait(self):
        self.check_publish(self.manifest_alias(), self.write_manifest, DwmApiError)
