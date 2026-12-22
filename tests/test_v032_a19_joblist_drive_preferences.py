"""Persistent consent never replaces fresh Work identity verification."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.client_drive_mapping_v030_a14 import DriveMappingError
from app.joblist_drive_detection_v032_a14 import prepare_joblist_open
from app.joblist_drive_preferences_v032_a19 import (
    DrivePreferences, ONCE, REMEMBER, joblist_identity,
)
import test_v032_a14_joblist_drive_detection as original


class RememberDrive(unittest.TestCase):
    def setUp(self):
        fixture = original.DriveDetection()
        fixture.setUp()
        self.fixture = fixture
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "preferences"
        self.store = DrivePreferences(self.root)
        self.calls = []
        self.pairs = (("E:", "D:"),)

    def open(self, choice=REMEMBER, store=None):
        f = self.fixture
        def confirm(pairs):
            self.calls.append(pairs)
            return choice
        return prepare_joblist_open(f.filename, confirm=confirm,
            backend=f.backend, read=f.read, is_dir=f.is_dir,
            preferences=store or self.store)

    def test_once_asks_again(self):
        self.assertEqual(self.open(ONCE), self.pairs)
        self.assertEqual(self.open(ONCE), self.pairs)
        self.assertEqual(self.calls, [self.pairs, self.pairs])
        self.assertFalse(self.root.exists())

    def test_remember_reopens_after_restart(self):
        self.assertEqual(self.open(), self.pairs)
        self.assertEqual(self.open(False, DrivePreferences(self.root)), self.pairs)
        self.assertEqual(self.calls, [self.pairs])
        self.assertEqual(self.fixture.backend.calls, [])
        self.assertEqual(self.fixture.ref["work_manifest_path"], r"E:\archive\work\job.json")

    def test_forget(self):
        self.open()
        self.assertTrue(self.store.forget(self.fixture.filename))
        self.assertFalse(self.store.forget(self.fixture.filename))
        self.open(ONCE)
        self.assertEqual(len(self.calls), 2)

    def test_other_joblist_does_not_inherit(self):
        self.open()
        self.fixture.filename = r"D:\jobs\other.n5jobs"
        self.open(ONCE)
        self.assertEqual(len(self.calls), 2)

    def test_changed_drive_and_occupied_old_drive(self):
        self.open()
        self.fixture.backend.drives = {"F:": "usb", "E:": "unrelated", "D:": "other"}
        self.assertEqual(self.open(), (("E:", "F:"),))
        self.assertEqual(self.open(False), (("E:", "F:"),))
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.fixture.backend.calls, [])

    def test_changed_identity_same_path(self):
        self.open()
        uid = str(uuid4())
        self.fixture.ref["job_uid"] = uid
        self.fixture.definition["job_uid"] = uid
        self.open(ONCE)
        self.assertEqual(len(self.calls), 2)

    def test_fresh_validation_of_wrong_uid_or_missing_source(self):
        self.open()
        self.fixture.definition["job_uid"] = str(uuid4())
        self.assertEqual(self.open(False), ())
        self.fixture.definition["job_uid"] = self.fixture.uid
        self.fixture.sources.clear()
        self.assertEqual(self.open(False), ())
        self.assertEqual(len(self.calls), 1)

    def test_ambiguous_alternative_never_uses_old_preference(self):
        self.fixture.filename = r"C:\jobs\sample.n5jobs"
        self.open()
        self.fixture.backend.drives["F:"] = "copy"
        self.fixture.copies.add("copy")
        self.fixture.sources.add("copy")
        with self.assertRaisesRegex(DriveMappingError, "Flere"):
            self.open(False)

    def test_cancel_and_corrupt_record(self):
        with self.assertRaises(DriveMappingError):
            self.open(False)
        self.assertFalse(self.root.exists())
        self.open()
        self.store.path(self.fixture.filename).write_text("{", encoding="utf-8")
        self.open(ONCE)
        self.assertEqual(len(self.calls), 3)

    def test_change_during_confirmation_not_saved(self):
        f = self.fixture
        def confirm(_):
            uid = str(uuid4())
            f.ref["job_uid"] = f.definition["job_uid"] = uid
            return REMEMBER
        with self.assertRaisesRegex(DriveMappingError, "Stasjonsbildet"):
            prepare_joblist_open(f.filename, confirm=confirm, backend=f.backend,
                read=f.read, is_dir=f.is_dir, preferences=self.store)
        self.assertFalse(self.root.exists())

    def test_write_failure_explicit_and_no_partial_record(self):
        with patch("app.joblist_drive_preferences_v032_a19.os.replace",
                   side_effect=PermissionError("denied")):
            with self.assertRaisesRegex(DriveMappingError, "Kunne ikke huske"):
                self.open()
        self.assertEqual(list(self.root.iterdir()), [])
        self.open(ONCE)

    def test_case_normalized_path_and_status_independent_signature(self):
        f = self.fixture
        self.open()
        self.assertEqual(self.store.path(f.filename), self.store.path(f.filename.lower()))
        identity = joblist_identity(f.data)
        f.data["active_job_id"] = "JOB-002"
        f.ref["status"] = "Ferdig"
        self.assertEqual(identity, joblist_identity(f.data))
        self.open(False)
        self.assertEqual(len(self.calls), 1)


if __name__ == "__main__":
    unittest.main()
