"""A63: retry Windows sharing failures, preserve authoritative checkpoints."""
from __future__ import annotations

from contextlib import contextmanager

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from noark5_workflow.core import work_job_store as storemod
from noark5_workflow.core.job import Job, JobStatus
from app.application_api import DwmApiError
from app import work_persistence_v018_a10 as persistence
from gui_qt.detail_integration_v027_a48 import extend_main
from gui_qt.ui_consolidation_v027_a57 import checkpoint_context


def sharing_error(code=5):
    exc = PermissionError('synthetic Windows sharing error')
    exc.winerror = code
    return exc


@contextmanager
def checkpoint_io(replace_effect, *, real_wait=False):
    """Isolate fault injection to the Work store, not process-wide os/time."""
    replace = Mock(side_effect=replace_effect)
    sleep = Mock(wraps=storemod.time.sleep) if real_wait else Mock()
    os_proxy = Mock(wraps=storemod.os)
    os_proxy.replace = replace
    with patch.object(storemod, 'os', os_proxy), \
         patch.object(storemod, 'time', SimpleNamespace(sleep=sleep)):
        yield replace, sleep


class AtomicRetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'job.json'
        self.path.write_text('{"previous":true}', encoding='utf-8')
        self.previous = self.path.read_bytes()
        self.real_replace = os.replace

    def test_recover_temporary_windows_access_denial(self):
        calls = []
        def replace(src, dst):
            calls.append(src)
            self.assertEqual(self.path.read_bytes(), self.previous)
            if len(calls) < 3:
                raise sharing_error()
            return self.real_replace(src, dst)
        # The real rename can encounter additional transient Windows locks
        # after the two injected failures. Use real waits and verify the
        # exact bounded retry schedule, not a fixed number of failures.
        with checkpoint_io(replace, real_wait=True) as (_, sleep):
            storemod._atomic_json(self.path, {'new': True})
        self.assertEqual(json.loads(self.path.read_text()), {'new': True})
        self.assertEqual(len(set(calls)), 1)
        self.assertGreaterEqual(len(calls), 3)
        self.assertLessEqual(len(calls), len(storemod._REPLACE_DELAYS) + 1)
        self.assertEqual(sleep.call_count, len(calls) - 1)
        self.assertEqual([c.args for c in sleep.call_args_list],
                         [(d,) for d in storemod._REPLACE_DELAYS[:len(calls)-1]])
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_persistent_sharing_failure_preserves_old_file(self):
        with checkpoint_io(sharing_error(32)) as (replace, sleep):
            with self.assertRaises(PermissionError):
                storemod._atomic_json(self.path, {'new': True})
        self.assertEqual(replace.call_count, len(storemod._REPLACE_DELAYS)+1)
        self.assertEqual(sleep.call_count, len(storemod._REPLACE_DELAYS))
        self.assertEqual(self.path.read_bytes(), self.previous)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_other_io_errors_are_not_retried(self):
        with checkpoint_io(OSError('synthetic disk error')) as (replace, sleep):
            with self.assertRaises(OSError):
                storemod._atomic_json(self.path, {'new': True})
        self.assertEqual(replace.call_count, 1)
        sleep.assert_not_called()
        self.assertEqual(self.path.read_bytes(), self.previous)

    def test_read_sharing_error_is_retried(self):
        with patch.object(Path, 'read_text', side_effect=[sharing_error(33), '{"ok":true}']), \
             checkpoint_io(None) as (_, sleep):
            self.assertEqual(storemod._load_object(self.path), {'ok': True})
        sleep.assert_called_once()


class WorkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.store = storemod.WorkJobStore(self.folder)
        self.job = Job(job_id='JOB-001', name='Synthetic', workflow_ids=['a', 'b', 'c'])
        self.job.job_uid = str(uuid4())
        self.job.next_operation_index = 1
        self.job.progress = 1/3
        self.job.status = JobStatus.RUNNING
        self.store.write(self.job)

    def test_unchanged_definition_not_rewritten(self):
        real = storemod._atomic_json
        self.job.next_operation_index = 2
        self.job.progress = 2/3
        with patch.object(storemod, '_atomic_json', wraps=real) as atomic:
            self.store.write(self.job)
        self.assertEqual([call.args[0] for call in atomic.call_args_list], [self.store.state_path])
        self.assertEqual(self.store.verified_checkpoint(self.job)[:2], (2, 2/3))

    def test_verified_checkpoint_rejects_changed_plan(self):
        self.job.workflow_ids = ['a', 'b', 'd']
        with self.assertRaises(storemod.WorkJobStoreError):
            self.store.verified_checkpoint(self.job)

    def test_verified_checkpoint_rejects_inconsistent_cursor(self):
        raw = json.loads(self.store.state_path.read_text(encoding='utf-8'))
        raw['state']['progress'] = 1.0
        self.store.state_path.write_text(json.dumps(raw), encoding='utf-8')
        with self.assertRaises(storemod.WorkJobStoreError):
            self.store.verified_checkpoint(self.job)

    def test_definition_change_followed_by_state_failure_is_uncertain(self):
        self.job.name = 'Changed synthetic name'
        real = storemod._atomic_json
        def atomic(path, payload):
            if path == self.store.state_path:
                raise sharing_error()
            return real(path, payload)
        with patch.object(storemod, '_atomic_json', side_effect=atomic):
            with self.assertRaises(storemod.WorkCheckpointUncertainError):
                self.store.write(self.job)


class EventSink:
    def _emit(self, kind, job=None, *, message='', progress=None):
        self.events.append((kind, message, progress))


class CheckpointApi(persistence.WorkPersistenceMixin, EventSink):
    def __init__(self, job, folder):
        self._work_references = {job.job_id: folder/'job.json'}
        self._unavailable_work_ids = frozenset()
        self._path = None
        self._batch = object()
        self.events = []


class PersistenceTests(WorkTests):
    # Exercise the actual Work-first mixin with real on-disk snapshots. No runner,
    # other Work jobs, or user's source files are required for this regression.
    def setUp(self):
        super().setUp()
        self.api = CheckpointApi(self.job, self.folder)

    def test_storage_failure_restores_committed_cursor_and_blocks_unwind_write(self):
        self.job.next_operation_index = 2
        self.job.progress = 2/3
        original = self.store.state_path.read_bytes()
        with checkpoint_io(sharing_error()):
            with self.assertRaises(DwmApiError):
                self.api._persist_updated_job(self.job, self.job.job_id)
        self.assertEqual(self.job.status, JobStatus.FAILED)
        self.assertEqual(self.job.next_operation_index, 1)
        self.assertEqual(self.job.progress, 1/3)
        # A runner may set its own error status and attempt to persist again.
        self.job.next_operation_index = 2
        self.job.progress = 2/3
        with patch.object(self.api, '_persist_work_event') as write:
            with self.assertRaises(DwmApiError):
                self.api._persist_updated_job(self.job, self.job.job_id)
            self.api._emit('run.error', self.job, message='synthetic error')
        write.assert_not_called()
        self.assertEqual(self.job.next_operation_index, 1)
        self.assertEqual(self.store.state_path.read_bytes(), original)
        self.assertEqual(self.api.events[-1][0], 'run.error')

    def test_unverifiable_checkpoint_is_blocked(self):
        self.store.state_path.unlink()
        with patch.object(self.api, '_persist_work_event', side_effect=DwmApiError('synthetic failure')):
            with self.assertRaises(DwmApiError):
                self.api._persist_updated_job(self.job, self.job.job_id)
        self.assertIn(self.job.job_id, self.api._unavailable_work_ids)
        self.assertEqual(self.job.status, JobStatus.FAILED)

    def test_index_publication_does_not_rewrite_other_work_jobs(self):
        self.api._path = self.folder/'list.n5jobs'
        with patch.object(self.api, '_persist_work_event') as write, patch.object(persistence, 'save_job_list') as save:
            self.api._persist_updated_job(self.job, self.job.job_id)
        write.assert_called_once_with(self.job, 'run.state', self.job.message)
        save.assert_called_once()

    def test_index_failure_does_not_invalidate_committed_work(self):
        self.api._path = self.folder/'list.n5jobs'
        with patch.object(persistence, 'save_job_list', side_effect=OSError('synthetic index error')):
            self.api._persist_updated_job(self.job, self.job.job_id)
        self.assertEqual(self.store.verified_checkpoint(self.job)[0], 1)
        self.assertTrue(self.api._work_index_warning)


class SelectorBase:
    def _a11_open_operation_results(self):
        pass
    def __init__(self):
        self.api = SimpleNamespace(running=False)
        self._worker = None
        self._job_controls_running = False
        self.calls = []
        for name in ('v022_job_selector', 'v022_new_job_button', 'v022_save_job_button', 'v022_save_list_button'):
            setattr(self, name, Mock())
    def _v022_refresh_selector(self, *, force=False):
        self.calls.append(force)
        if force:
            self.v022_job_selector.setEnabled(not (self._worker or self.api.running))
    def _set_running_ui(self, running):
        self._job_controls_running = running


class UiTests(unittest.TestCase):
    def test_selector_refresh_on_worker_finish_even_without_data_change(self):
        view = extend_main(SelectorBase)()
        view._v022_refresh_selector()
        view._set_running_ui(True)
        view._worker = object()
        view._v022_refresh_selector()
        view.v022_job_selector.setEnabled.assert_called_with(False)
        view._worker = None
        view._set_running_ui(False)
        view.v022_job_selector.setEnabled.assert_called_with(True)
        self.assertTrue(view.calls[-1])

    def test_history_context_distinguishes_checkpoint_from_execution(self):
        details = SimpleNamespace(job=SimpleNamespace(), operations=[SimpleNamespace(operation_id='a', completed=False)], message='Kunne ikke lagre autoritativ jobbstatus i Work')
        self.assertIn('Ikke fullført', checkpoint_context(details, SimpleNamespace(operation_id='a')))
        self.assertIn('Teknisk OK', checkpoint_context(details, SimpleNamespace(operation_id='a')))
        self.assertEqual(checkpoint_context(details, SimpleNamespace(operation_id='b')), '')


if __name__ == '__main__':
    unittest.main()
