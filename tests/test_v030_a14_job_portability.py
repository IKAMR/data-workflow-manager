"""Regression coverage for client mapping and Work recovery."""
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from app.client_drive_mapping_v030_a14 import (
    DriveMappingError, connect_previous_drive, drive_letter,
)


class FakeWindows:
    def __init__(self, current_share=r"\\server\archive"):
        self.drives = {"G:": "volume"}
        self.shares = {"G:": current_share} if current_share else {}
        self.calls = []

    def accessible(self, letter):
        return letter in self.drives

    def occupied(self, letter):
        return letter in self.drives

    def same_root(self, a, b):
        return self.drives.get(a) == self.drives.get(b)

    def network_share(self, letter):
        return self.shares.get(letter, "")

    def connect_network(self, old, share):
        self.calls.append(("network", old, share))
        self.drives[old] = "volume"
        self.shares[old] = share

    def connect_local(self, old, current):
        self.calls.append(("local", old, current))
        self.drives[old] = self.drives[current]


class DriveMappingTests(unittest.TestCase):
    def test_network_alias_idempotent_and_no_replacement(self):
        win = FakeWindows()
        self.assertEqual(connect_previous_drive("f", "G:", backend=win), "network")
        self.assertEqual(win.calls, [("network", "F:", win.shares["G:"])])
        self.assertEqual(connect_previous_drive("F:", "G:", backend=win), "existing")
        self.assertEqual(len(win.calls), 1)
        self.assertIn("G:", win.drives)

    def test_local_alias(self):
        win = FakeWindows("")
        self.assertEqual(connect_previous_drive("F", "G", backend=win), "local")
        self.assertEqual(win.calls, [("local", "F:", "G:")])

    def test_occupied_or_reserved_old_drive_is_never_replaced(self):
        for reserved in (False, True):
            win = FakeWindows()
            if reserved:
                win.shares["F:"] = r"\\server\other"
            else:
                win.drives["F:"] = "different volume"
            with self.assertRaises(DriveMappingError):
                connect_previous_drive("F", "G", backend=win)
            self.assertEqual(win.calls, [])

    def test_bad_input_and_missing_target(self):
        for old, new in (("F:\\somewhere", "G"), ("F", "F"), ("F", "H"), ("1", "G")):
            win = FakeWindows()
            with self.assertRaises(DriveMappingError):
                connect_previous_drive(old, new, backend=win)
            self.assertEqual(win.calls, [])
        self.assertEqual(drive_letter(" f: "), "F:")

    def test_verification_fails_if_alias_not_available(self):
        class NoConnection(FakeWindows):
            def connect_network(self, old, share):
                self.calls.append(old)
        with self.assertRaises(DriveMappingError):
            connect_previous_drive("F", "G", backend=NoConnection())


class WorkRecoveryTests(unittest.TestCase):
    def test_recover_preserves_uid_cursor_and_work_and_rejects_duplicate(self):
        from app.application_api import DwmApiError
        from app.work_persistence_v018_a10 import WorkPersistenceMixin
        from noark5_workflow.core.job import Job, JobBatch, JobStatus
        from noark5_workflow.core.work_job_store import WorkJobStore
        from noark5_workflow.core.job_store import save_job_list, load_job_list
        from threading import RLock

        class Harness(WorkPersistenceMixin):
            def __init__(self):
                self._batch = JobBatch()
                self._guard = RLock()
                self._work_references = {}
                self._dirty = False
                self._active_job_id = None

            def _assert_idle(self):
                pass

            def _view(self, job, position):
                return job

            def _emit(self, *_args, **_kwargs):
                pass

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            work = root / "work"
            work.mkdir()
            original = Job("JOB-001", source_root=source, work_operations=work)
            original.job_uid = str(uuid4())
            original.workflow_ids = ["a", "b"]
            original.status = JobStatus.OK
            original.next_operation_index = 2
            original.progress = 1.0
            store = WorkJobStore(work)
            store.write(original, event_kind="test")
            before = {p.name: p.read_bytes() for p in work.iterdir()}
            api = Harness()
            api._batch.add(Job("JOB-001"))
            with self.assertRaises(DwmApiError):
                api.recover_job_from_work(store.definition_path, expected_uid=str(uuid4()))
            recovered = api.recover_job_from_work(
                store.definition_path, expected_uid=original.job_uid)
            self.assertEqual(recovered.job_id, "JOB-002")
            self.assertEqual(recovered.job_uid, original.job_uid)
            self.assertEqual(recovered.status, JobStatus.OK)
            self.assertEqual(recovered.next_operation_index, 2)
            self.assertEqual(api._work_references["JOB-002"], store.definition_path)
            with self.assertRaises(DwmApiError):
                api.recover_job_from_work(work)
            self.assertEqual(before, {p.name: p.read_bytes() for p in work.iterdir()})
            new_list = root / "new.n5jobs"
            save_job_list(new_list, api._batch, active_job_id="JOB-002",
                          work_references=api._work_references)
            loaded = load_job_list(new_list)
            restored = loaded.batch.get("JOB-002")
            self.assertEqual(restored.job_uid, original.job_uid)
            self.assertEqual(restored.status, JobStatus.OK)
            self.assertEqual(restored.next_operation_index, 2)
            self.assertEqual(restored.progress, 1.0)
            self.assertEqual(before, {p.name: p.read_bytes() for p in work.iterdir()})


if __name__ == "__main__":
    unittest.main()
