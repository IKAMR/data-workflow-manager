"""Regression tests for targeted ACL recovery; no real archive data."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app.work_access_v032_a14 import (ACL, A260_FILES, DELIVERY_FILES, WindowsACL,
                                     scan, repair)


GOOD = ACL("D:AI-good", False, (("S-1-5-32-545", 0, 1179785, 3, 0, True),))
PRIVATE = ACL("D:P-private", True, (("S-1-5-21-1", 0, 2032127, 3, 0, False),))


class FakeACL:
    def __init__(self):
        self.acls = {}
        self.changed = []
        self.fail = None

    def inspect(self, path):
        return self.acls.get(path, GOOD)

    def reset(self, path):
        self.changed.append(path)
        if path == self.fail:
            raise PermissionError("synthetic denied")
        self.acls[path] = GOOD
        # Model normal propagation to children.
        if path.is_dir():
            for child in path.iterdir():
                self.acls[child] = GOOD


class Recovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / "work"
        self.source = base / "source"
        self.logs = base / "logs"
        self.source.mkdir()
        self.root.mkdir()
        self.uid = "synthetic-uid"
        (self.root / "job.json").write_text(json.dumps({
            "file_type": "dwm-work-job", "format_version": 1,
            "job_uid": self.uid, "job": {}}), encoding="utf-8")
        self.a260 = self.root / "noark5_evidence/a260_exports_v023_a6/20261222T111216Z-0123456789ab"
        self.delivery = self.root / "noark5_reports/depot_validation/JOB-001__20261222T110923Z-01234567"
        for d, names in ((self.a260, A260_FILES), (self.delivery, DELIVERY_FILES)):
            d.mkdir(parents=True)
            for name in names:
                (d / name).write_bytes(name.encode())
        self.other = self.delivery / "unrelated.json"
        self.other.write_bytes(b"keep")
        self.backend = FakeACL()

    def scan(self):
        return scan(self.root, self.uid, (self.source,), self.backend)

    def repair(self, plan):
        return repair(plan, self.backend, self.logs)

    def test_clean_scan_is_read_only(self):
        plan = self.scan()
        self.assertEqual(len(plan.entries), 7)
        self.assertFalse(plan.candidates)
        self.assertFalse(self.backend.changed)
        self.assertFalse(self.logs.exists())

    def test_all_affected_files_and_directory_without_content_changes(self):
        self.backend.acls[self.a260] = PRIVATE
        for p in self.delivery.iterdir():
            self.backend.acls[p] = PRIVATE
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        plan = self.scan()
        self.assertEqual(len(plan.candidates), 7)
        journal = self.repair(plan)
        self.assertEqual(self.backend.changed[0], self.a260)
        self.assertNotIn(self.other, self.backend.changed)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        self.assertEqual(records[0]["event"], "backup")
        self.assertEqual(len(records[0]["entries"]), 7)
        self.assertEqual(records[-1]["event"], "complete")
        self.assertFalse(self.scan().candidates)

    def test_wrong_uid_and_source_overlap(self):
        with self.assertRaises(ValueError):
            scan(self.root, "wrong", (self.source,), self.backend)
        with self.assertRaises(ValueError):
            scan(self.root, self.uid, (self.root,), self.backend)
        self.assertFalse(self.backend.changed)

    def test_stale_hash_blocks_before_backup_or_write(self):
        self.backend.acls[self.a260] = PRIVATE
        plan = self.scan()
        (self.a260 / "funn.csv").write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.repair(plan)
        self.assertFalse(self.backend.changed)
        self.assertFalse(self.logs.exists())

    def test_unexpected_child_blocks_directory_reset(self):
        self.backend.acls[self.a260] = PRIVATE
        (self.a260 / "not-a-dwm-file").write_bytes(b"unrecognized")
        plan = self.scan()
        self.assertTrue(plan.errors)
        with self.assertRaises(ValueError):
            self.repair(plan)
        self.assertFalse(self.backend.changed)

    def test_hardlink_to_source_blocked(self):
        target = self.a260 / "funn.csv"
        target.unlink()
        origin = self.source / "original"
        origin.write_bytes(b"keep")
        try:
            os.link(origin, target)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertTrue(self.scan().errors)
        self.assertFalse(self.backend.changed)

    def test_symbolic_link_to_source_blocked(self):
        target = self.a260 / "funn.csv"
        target.unlink()
        origin = self.source / "original"
        origin.write_bytes(b"keep")
        try:
            target.symlink_to(origin)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertTrue(self.scan().errors)
        self.assertFalse(self.backend.changed)

    def test_denied_reset_has_durable_backup_and_stops(self):
        self.backend.acls[self.a260] = PRIVATE
        self.backend.fail = self.a260
        with self.assertRaisesRegex(RuntimeError, "Journal:"):
            self.repair(self.scan())
        journal, = self.logs.glob("*.jsonl")
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        self.assertEqual(records[0]["event"], "backup")
        self.assertEqual(records[-1]["event"], "stopped")
        self.assertEqual(self.backend.changed, [self.a260])

    def test_parent_policy_change_invalidates_plan(self):
        self.backend.acls[self.a260] = PRIVATE
        plan = self.scan()
        self.backend.acls[self.a260.parent] = PRIVATE
        with self.assertRaises(ValueError):
            self.repair(plan)
        self.assertFalse(self.backend.changed)

    def test_unreadable_object_blocks_repair(self):
        self.backend.acls[self.a260] = PRIVATE
        original = self.backend.inspect
        def deny(path):
            if path.name == "delivery-funn.csv":
                raise PermissionError("synthetic denied")
            return original(path)
        with patch.object(self.backend, "inspect", side_effect=deny):
            plan = self.scan()
            self.assertTrue(plan.errors)
            with self.assertRaises(ValueError):
                self.repair(plan)
        self.assertFalse(self.backend.changed)

    def test_inherited_private_acl_mismatch(self):
        p = self.delivery / "delivery-funn.csv"
        self.backend.acls[p] = ACL("D:AI-private", False,
                                  (("S-1-5-21-1", 0, 2032127, 0, 0, True),))
        self.assertEqual([e.relative for e in self.scan().candidates],
                         [p.relative_to(self.root).as_posix()])

    @unittest.skipUnless(os.name == "nt", "Native Windows NTFS ACL required")
    def test_native_windows_reset_and_read(self):
        target = self.delivery / "delivery-funn.csv"
        backend = WindowsACL()
        subprocess.run([str(backend.system / "icacls.exe"), str(target),
                        "/inheritance:d"], check=True, capture_output=True)
        plan = scan(self.root, self.uid, (self.source,), backend)
        self.assertFalse(plan.errors, plan.errors)
        self.assertIn(target.relative_to(self.root).as_posix(),
                      [e.relative for e in plan.candidates])
        journal = repair(plan, backend, self.logs)
        self.assertTrue(journal.is_file())
        self.assertFalse(backend.inspect(target).protected)
        self.assertEqual(target.read_bytes(), b"delivery-funn.csv")


if __name__ == "__main__":
    unittest.main()
