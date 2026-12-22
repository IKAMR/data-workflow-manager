"""Full audit versus explicitly scoped repair, using synthetic Work."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.work_access_v032_a15 import audit, classify, selected_file_plan, probe_target, needs_elevation, _probe_file
from app.work_access_v032_a14 import repair
from test_v032_a14_work_access import FakeACL, PRIVATE


class AccessAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "work"
        self.root.mkdir()
        self.source = self.base / "source"
        self.source.mkdir()
        self.uid = "synthetic"
        (self.root / "job.json").write_text(json.dumps(
            {"file_type":"dwm-work-job","format_version":1,"job_uid":self.uid,"job":{}}))
        self.file = self.root / "other/deep/report.json"
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"original")

    def test_full_read_only_quick_bound(self):
        original = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        full = audit(self.root, full=True, uid=self.uid)
        quick = audit(self.root, uid=self.uid)
        self.assertTrue(full.complete)
        self.assertFalse(quick.complete)
        self.assertGreater(full.checked, quick.checked)
        self.assertEqual(full.checked, full.readable)
        self.assertEqual(original, {p: p.read_bytes() for p in original})

    def test_wrong_uid_stops_before_traversal(self):
        result = audit(self.root, full=True, uid="wrong")
        self.assertFalse(result.complete)
        self.assertEqual(result.checked,1)

    def test_denied_read_and_lock_are_distinct(self):
        for win, label in ((5,"Ingen tilgang"),(32,"Fillås"),(2,"Mangler")):
            e = OSError("synthetic")
            e.winerror = win
            def fake(p):
                if p == self.file: raise e
                return _probe_file(p)
            with patch("app.work_access_v032_a15._probe_file",side_effect=fake):
                result = audit(self.root,full=True,uid=self.uid)
            self.assertIn((self.file.relative_to(self.root).as_posix(),label),
                          [(p.relative,p.kind) for p in result.issues])

    def test_inaccessible_directory_cannot_claim_complete(self):
        actual = os.scandir
        def fake(p):
            if Path(p) == self.file.parent: raise PermissionError("denied")
            return actual(p)
        with patch("app.work_access_v032_a15.os.scandir",side_effect=fake):
            result = audit(self.root,full=True)
        self.assertFalse(result.complete)
        self.assertTrue(any(p.kind=="Ingen tilgang" and p.directory for p in result.issues))

    def test_known_missing_publication(self):
        run = self.root / "noark5_evidence/a260_exports_v023_a6/20261222T111216Z-0123456789ab"
        run.mkdir(parents=True)
        (run / "funn.csv").write_bytes(b"x")
        result = audit(self.root)
        self.assertEqual(sum(p.kind=="Mangler" for p in result.issues),2)

    def test_cancel_and_limit_are_not_complete(self):
        self.assertFalse(audit(self.root,full=True,limit=2).complete)
        self.assertFalse(audit(self.root,full=True,cancelled=lambda:True).complete)

    def test_selected_repair_reuses_journal_and_does_not_touch_other(self):
        backend = FakeACL()
        backend.acls[self.file] = PRIVATE
        rel = self.file.relative_to(self.root).as_posix()
        scanner = lambda r,u,s,b: selected_file_plan(r,u,s,b,(rel,))
        plan = scanner(self.root,self.uid,(self.source,),backend)
        journal = repair(plan,backend,self.base/"log",rescan=scanner)
        self.assertEqual(backend.changed,[self.file])
        self.assertEqual(self.file.read_bytes(),b"original")
        self.assertTrue(journal.exists())

    def test_selected_files_cannot_escape_or_reset_root(self):
        for rel in ("../source/x","job.json","other/../job.json","other/deep"):
            with self.assertRaises((ValueError,OSError)):
                selected_file_plan(self.root,self.uid,(self.source,),FakeACL(),(rel,))

    def test_probe_target_never_creates_files(self):
        before = set(self.root.iterdir())
        probe_target(self.root)
        self.assertEqual(before,set(self.root.iterdir()))

    def test_report_check_blocks_inaccessible_and_never_writes(self):
        from app import work_access_v032_a15 as mod
        from types import SimpleNamespace
        bad = mod.Audit(self.root, 1, 0, (mod.Problem(".", "Ingen tilgang", True),), False, True)
        good = mod.Audit(self.root, 1, 1, (), True, True)
        with patch.object(mod,"os",SimpleNamespace(name="nt")), patch.object(mod,"audit",return_value=bad), patch.object(mod,"probe_target") as probe:
            with self.assertRaises(OSError):
                mod.check_report_access(self.root,self.base,full=True)
            probe.assert_not_called()
        with patch.object(mod,"os",SimpleNamespace(name="nt")), patch.object(mod,"audit",return_value=good), patch.object(mod,"probe_target") as probe:
            mod.check_report_access(self.root,self.base/"new"/"folder",full=True)
            probe.assert_called_once_with(self.base)

    def test_only_permission_errors_offer_uac(self):
        self.assertTrue(needs_elevation(PermissionError("denied")))
        self.assertTrue(needs_elevation("Get-Acl feilet (1)"))
        for msg in ("Jobb-ID endret","Filinnhold endret","Mangler","Fillås"):
            self.assertFalse(needs_elevation(ValueError(msg)))

    @unittest.skipUnless(os.name=="nt","Windows native sharing violation required")
    def test_native_sharing_violation_not_access_denied(self):
        import ctypes
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL("kernel32",use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
        create.restype = w.HANDLE
        kernel.CloseHandle.argtypes = [w.HANDLE]
        handle = create(str(self.file),0x80000000,0,None,3,0,None)
        self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
        try:
            result = audit(self.root,full=True)
            self.assertTrue(any(p.kind=="Fillås" for p in result.issues))
        finally:
            kernel.CloseHandle(handle)

    @unittest.skipUnless(os.name=="nt","Windows native access token required")
    def test_native_read_only(self):
        self.assertTrue(audit(self.root,full=True,uid=self.uid).complete)
        probe_target(self.root)


if __name__=="__main__":
    unittest.main()
