"""Regression for transient Windows publication locks (also runs on Linux)."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app.run_log_history_v018_a8 import RunLogStore
from noark5_workflow.core import atomic_publish_v030_a26 as atomic


def windows_error(code):
    error = PermissionError('Simulated Windows lock')
    error.winerror = code
    return error


class AtomicPublishTests(unittest.TestCase):
    def test_finish_retries_and_keeps_complete_run_metadata(self):
        with TemporaryDirectory() as tmp:
            store = RunLogStore(Path(tmp), 'JOB-001')
            writer = store.begin(job_name='test', run_kind='subjob',
                                 operation_id='metadata_inventory')
            replace = Path.replace
            calls = []

            def transient(source, target):
                calls.append(source)
                if len(calls) <= 2:
                    raise windows_error(5 if len(calls) == 1 else 32)
                return replace(source, target)

            # Real Windows locks may add attempts after the simulated pair.
            # Keep the production bound and actual delays in this I/O test.
            with patch.object(Path, 'replace', transient), patch.object(
                    atomic, 'sleep', wraps=atomic.sleep) as wait:
                writer.finish()
            self.assertGreaterEqual(len(calls), 3)
            self.assertLessEqual(len(calls), len(atomic._RETRY_DELAYS) + 1)
            self.assertEqual(wait.call_count, len(calls) - 1)
            self.assertFalse(calls[0].exists())
            run, = store.list_runs()
            self.assertEqual(run.status, 'finished')
            self.assertEqual(run.operation_id, 'metadata_inventory')
            self.assertIn('Kjøring avsluttet: finished', store.read(run.run_id))

    def test_permanent_lock_preserves_old_target_and_raises(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            target = folder / 'old.json'
            source = folder / 'new.tmp'
            target.write_text('old')
            source.write_text('new')
            with patch.object(Path, 'replace', side_effect=windows_error(5)) as replace, \
                 patch.object(atomic, 'sleep') as wait:
                with self.assertRaises(PermissionError):
                    atomic.publish_atomic(source, target)
            self.assertEqual(replace.call_count, len(atomic._RETRY_DELAYS) + 1)
            self.assertEqual(wait.call_count, len(atomic._RETRY_DELAYS))
            self.assertEqual(target.read_text(), 'old')
            self.assertEqual(source.read_text(), 'new')

    def test_other_os_error_is_not_retried(self):
        with patch.object(Path, 'replace', side_effect=FileNotFoundError('missing')) as replace, \
             patch.object(atomic, 'sleep') as wait:
            with self.assertRaises(FileNotFoundError):
                atomic.publish_atomic(Path('missing'), Path('target'))
        replace.assert_called_once()
        wait.assert_not_called()

    def test_cache_created_during_retry_is_not_overwritten(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / 'stage'
            target = folder / 'cache'
            source.mkdir()
            (source / 'report.json').write_text('new')

            def competing_publish(_):
                target.mkdir()
                (target / 'report.json').write_text('existing')

            with patch.object(Path, 'rename', side_effect=windows_error(5)) as rename, \
                 patch.object(atomic, 'sleep', side_effect=competing_publish):
                with self.assertRaises(FileExistsError):
                    atomic.publish_atomic(source, target, replace_existing=False)
            rename.assert_called_once()
            self.assertEqual((target / 'report.json').read_text(), 'existing')
            self.assertEqual((source / 'report.json').read_text(), 'new')


if __name__ == '__main__':
    unittest.main()
