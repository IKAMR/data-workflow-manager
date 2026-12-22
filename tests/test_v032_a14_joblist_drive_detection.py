"""Synthetic drive letters and identities; no real drive mapping or Source writes."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.client_drive_mapping_v030_a14 import DriveMappingError
from app.joblist_drive_detection_v032_a14 import (
    discover_joblist_drives, prepare_joblist_open,
)
from noark5_workflow.core.publication_stage_v032_a14 import publication_stage


class Backend:
    def __init__(self):
        self.drives = {"D:": "usb"}
        self.shares = {}
        self.calls = []

    def accessible(self, d):
        return d in self.drives

    occupied = accessible

    def network_share(self, d):
        return self.shares.get(d, "")

    def same_root(self, a, b):
        return self.drives.get(a) == self.drives.get(b)

    def connect_local(self, old, new):
        self.calls.append((old, new))
        self.drives[old] = self.drives[new]


class DriveDetection(unittest.TestCase):
    def setUp(self):
        self.backend = Backend()
        self.uid = str(uuid4())
        self.filename = r"D:\jobs\sample.n5jobs"
        self.ref = dict(entry_type="work_ref", job_uid=self.uid,
                        work_manifest_path=r"E:\archive\work\job.json")
        self.data = dict(file_type="noark5-workflow-manager-job-list",
                         format_version=5, jobs=[self.ref])
        self.definition = dict(file_type="dwm-work-job", format_version=1,
                               job_uid=self.uid, job=dict(
                                   source_extraction=r"E:\archive\source",
                                   work_operations=r"E:\archive\work"))
        self.sources = {"usb"}
        self.copies = {"usb"}

    def read(self, path):
        if path == self.filename:
            return self.data
        if path[2:] == r"\archive\work\job.json" and self.backend.drives.get(path[:2]) in self.copies:
            return self.definition
        raise FileNotFoundError(path)

    def is_dir(self, path):
        return path[2:] == r"\archive\source" and self.backend.drives.get(path[:2]) in self.sources

    def detect(self):
        return discover_joblist_drives(self.filename, backend=self.backend,
                                       read=self.read, is_dir=self.is_dir)

    def prepare(self, consent):
        return prepare_joblist_open(self.filename, confirm=consent,
                                    backend=self.backend, read=self.read,
                                    is_dir=self.is_dir)

    def test_discover_confirm_and_idempotent(self):
        self.assertEqual(self.detect(), (("E:", "D:"),))
        self.assertEqual(self.backend.calls, [])
        self.assertEqual(self.prepare(lambda pairs: True), (("E:", "D:"),))
        self.assertEqual(self.backend.calls, [("E:", "D:")])
        self.assertEqual(self.detect(), ())
        self.assertEqual(self.ref["work_manifest_path"], r"E:\archive\work\job.json")

    def test_cancel_no_mutation(self):
        with self.assertRaises(DriveMappingError):
            self.prepare(lambda _: False)
        self.assertEqual(self.backend.calls, [])

    def test_changed_disk_during_confirmation(self):
        def confirm(_):
            self.backend.drives.clear()
            return True
        with self.assertRaisesRegex(DriveMappingError, "Stasjonsbildet"):
            self.prepare(confirm)
        self.assertEqual(self.backend.calls, [])

    def test_occupied_and_reserved(self):
        for reserved in (False, True):
            with self.subTest(reserved=reserved):
                self.backend = Backend()
                if reserved:
                    self.backend.shares["E:"] = r"\\other\share"
                else:
                    self.backend.drives["E:"] = "other"
                with self.assertRaisesRegex(DriveMappingError, "opptatt"):
                    self.detect()
                self.assertEqual(self.backend.calls, [])

    def test_multiple_candidates_do_not_guess(self):
        self.backend.drives["F:"] = "copy"
        self.copies.add("copy")
        self.sources.add("copy")
        with self.assertRaisesRegex(DriveMappingError, "Flere"):
            self.detect()

    def test_two_letters_same_volume_not_ambiguous(self):
        self.backend.drives["F:"] = "usb"
        self.assertEqual(self.detect(), (("E:", "D:"),))

    def test_wrong_uid_or_missing_source(self):
        self.definition["job_uid"] = str(uuid4())
        self.assertEqual(self.detect(), ())
        self.definition["job_uid"] = self.uid
        self.sources.clear()
        self.assertEqual(self.detect(), ())

    def test_all_refs_must_match(self):
        self.data["jobs"].append(dict(self.ref, job_uid=str(uuid4())))
        self.assertEqual(self.detect(), ())

    def test_legacy_and_offline_unchanged(self):
        self.data["format_version"] = 4
        self.assertEqual(self.detect(), ())
        self.data["format_version"] = 5
        self.backend.drives.clear()
        self.assertEqual(self.detect(), ())

    def test_other_drive_when_list_not_on_usb(self):
        self.filename = r"C:\jobs\sample.n5jobs"
        self.assertEqual(self.detect(), (("E:", "D:"),))


class PublicationStage(unittest.TestCase):
    def test_unique_stage_and_rename(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a = publication_stage(root, prefix=".test-")
            b = publication_stage(root, prefix=".test-")
            self.assertNotEqual(a, b)
            (a / "evidence.json").write_text("synthetic", encoding="utf-8")
            target = root / "published"
            a.rename(target)
            self.assertEqual((target / "evidence.json").read_text(), "synthetic")

    def test_windows_branch_default_mkdir_not_private_tempfile(self):
        # Use a real directory but simulate the platform branch without
        # patching global os.name (which would change pathlib's path type).
        from noark5_workflow.core import publication_stage_v032_a14 as module
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.object(module, "os", SimpleNamespace(name="nt")), \
                    patch.object(module.tempfile, "mkdtemp", side_effect=AssertionError):
                stage = module.publication_stage(root, prefix=".a260-stage-")
            self.assertTrue(stage.is_dir())
            self.assertEqual(stage.parent, root)
            self.assertTrue(stage.name.startswith(".a260-stage-"))


if __name__ == "__main__":
    unittest.main()
