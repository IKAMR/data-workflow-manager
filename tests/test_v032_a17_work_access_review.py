"""Access observations remain visible even for blocked/partial repairs."""
import json
import importlib.util
import sys
import subprocess
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.work_access_v032_a14 import A260_FILES, DELIVERY_FILES, Blocker, Plan, scan, repair
from app.work_access_v032_a15 import audit, _probe_file, Problem, Audit
from app.work_access_review_v032_a17 import (
    audit_rows, repair_rows, explain_observations, inspection_failure,
    observation_payload, decode_observations)
from test_v032_a14_work_access import FakeACL


class Review(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root, self.source = base / "work", base / "source"
        self.root.mkdir()
        self.source.mkdir()
        self.uid = "synthetic"
        (self.root / "job.json").write_text(json.dumps({
            "file_type":"dwm-work-job","format_version":1,"job_uid":self.uid,"job":{}}))
        self.a260 = self.root / "noark5_evidence/a260_exports_v023_a6/20261222T111216Z-0123456789ab"
        self.delivery = self.root / "noark5_reports/depot_validation/JOB-001__20261222T110923Z-01234567"
        for folder, names in ((self.a260,A260_FILES), (self.delivery,DELIVERY_FILES)):
            folder.mkdir(parents=True)
            for name in names:
                (folder/name).write_bytes(b"same")
        self.backend = FakeACL()

    def rel(self, p):
        return p.relative_to(self.root).as_posix()

    def first_audit(self):
        real_scandir = os.scandir
        def denied_dir(path):
            if Path(path) == self.a260:
                raise PermissionError("synthetic denied")
            return real_scandir(path)
        def denied_file(path):
            if path.parent == self.delivery:
                raise PermissionError("synthetic denied")
            return _probe_file(path)
        with patch("app.work_access_v032_a15.os.scandir", side_effect=denied_dir), \
             patch("app.work_access_v032_a15._probe_file", side_effect=denied_file):
            result = audit(self.root, full=True, uid=self.uid)
        self.assertEqual(len(result.issues), 4)
        return result

    def test_four_findings_two_scoped_blockers_no_write(self):
        first = self.first_audit()
        def denied(path):
            if path == self.a260 or path.parent == self.delivery:
                raise PermissionError("synthetic denied")
            return FakeACL.inspect(self.backend,path)
        with patch.object(self.backend, "inspect", side_effect=denied):
            plan = scan(self.root,self.uid,(self.source,),self.backend)
        self.assertEqual((len(plan.entries),len(plan.candidates),len(plan.errors)),(0,0,2))
        self.assertEqual({b.relative for b in plan.blockers},{self.rel(self.a260),self.rel(self.delivery)})
        self.assertEqual(plan.blockers[1].failed_relative,self.rel(self.delivery/"delivery-funn.csv"))
        blocked = repair_rows(plan)
        self.assertTrue(all(r.status=="Sperret" and r.object_type=="Mappe" for r in blocked))
        self.assertEqual({r.relative for r in blocked},{self.rel(self.a260),self.rel(self.delivery)})
        rows = explain_observations(audit_rows(first),plan)
        self.assertEqual(len(rows),4)
        self.assertTrue(all(r.status=="Ingen tilgang" and r.plan_status=="Sperret"
                            and "Sperret filsett" in r.detail for r in rows))
        with self.assertRaises(ValueError):
            repair(plan,self.backend,self.root.parent/"logs")
        self.assertEqual(self.backend.changed,[])
        self.assertFalse((self.root.parent/"logs").exists())

    def test_selected_file_plan_failure_has_path_and_all_original_rows(self):
        first = self.first_audit()
        rel = self.rel(self.delivery/"delivery-funn.csv")
        plan = inspection_failure(self.root,self.uid,(self.source,),(rel,),PermissionError("denied"))
        row, = repair_rows(plan)
        self.assertEqual((row.status,row.object_type,row.name,row.relative),
                         ("Sperret","Fil","delivery-funn.csv",rel))
        rows = explain_observations(audit_rows(first),plan)
        self.assertEqual(len(rows),4)
        self.assertEqual(sum("Sperret filsett" in r.detail for r in rows),1)
        self.assertEqual(sum("Ikke undersøkt" in r.detail for r in rows),3)

    def test_positive_ordinary_read_required_and_retains_history(self):
        first = self.first_audit()
        history = {p.relative:p for p in first.issues}
        checked = audit(self.root,full=True,uid=self.uid,track=first.issues)
        rows = audit_rows(checked,history)
        self.assertEqual(len(rows),4)
        self.assertTrue(all(r.status=="Lesbar ved ny kontroll" and not r.eligible for r in rows))
        self.assertEqual(len(checked.tracked_readable),4)
        self.assertTrue(all("Tidligere avvik: Ingen tilgang" in r.detail for r in rows))

    def test_missing_or_unobserved_not_marked_readable(self):
        first = self.first_audit()
        history = {p.relative:p for p in first.issues}
        absent = self.delivery/"delivery-funn.csv"
        absent.unlink()
        new = audit(self.root,full=True,uid=self.uid,track=first.issues)
        missing = next(r for r in audit_rows(new,history) if r.relative==self.rel(absent))
        self.assertEqual(missing.status,"Mangler")
        limited = audit(self.root,full=True,limit=1,uid=self.uid,track=first.issues)
        rows = audit_rows(limited,history)
        self.assertTrue(all(r.status=="Ikke verifisert på nytt" for r in rows))
        invalid = audit(self.root,full=True,uid="wrong",track=first.issues)
        self.assertFalse(invalid.tracked_readable)
        self.assertEqual(len(audit_rows(invalid,history)),5)

    def test_partial_recheck_retains_open_and_new_findings(self):
        first = self.first_audit()
        old = {p.relative:p for p in first.issues}
        denied = self.delivery/"delivery-validation.json"
        new_denied = self.a260/"manifest.json"
        def probe(path):
            if path in (denied,new_denied):
                raise PermissionError("denied")
            return _probe_file(path)
        with patch("app.work_access_v032_a15._probe_file",side_effect=probe):
            checked = audit(self.root,full=True,uid=self.uid,track=first.issues)
        rows = audit_rows(checked,old)
        self.assertEqual(len(rows),5)
        self.assertEqual(sum(r.status=="Lesbar ved ny kontroll" for r in rows),3)
        self.assertEqual(sum(r.status=="Ingen tilgang" for r in rows),2)

    def test_readable_path_not_verified_if_object_type_changed(self):
        old = Problem(self.rel(self.delivery),"Ingen tilgang",False)
        checked = audit(self.root,full=True,uid=self.uid,track=(old,))
        row, = audit_rows(checked,{old.relative:old})
        self.assertEqual(row.status,"Ikke verifisert på nytt")

    def test_uac_snapshot_is_display_only_and_all_rows_roundtrip(self):
        first = self.first_audit()
        rows = audit_rows(first)
        decoded = decode_observations(json.loads(json.dumps(observation_payload(rows))))
        self.assertEqual([r.columns for r in decoded],[r.columns for r in rows])
        self.assertTrue(all(not r.eligible for r in decoded))
        self.assertIsNone(decode_observations(None))
        with self.assertRaises(ValueError):
            decode_observations([["invalid"]])


class NativeReview(unittest.TestCase):
    def test_blocked_dialog_keeps_four_observations_and_no_repair(self):
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("PySide6 not available")
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [
            str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH", "")]))
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()),
            "NativeReview._check_dialog"], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def _check_dialog(self):
        from PySide6.QtWidgets import QApplication, QDialog, QTableView, QPushButton
        from PySide6.QtCore import QTimer, QSettings
        from gui_qt.work_access_v032_a14 import repair_dialog
        app = QApplication.instance() or QApplication([])
        root = Path("work")
        issues = (Problem("a/run","Ingen tilgang",True),) + tuple(
            Problem("b/run/"+n,"Ingen tilgang",False) for n in sorted(DELIVERY_FILES))
        observations = audit_rows(Audit(root,256,252,issues,False,True))
        plan = Plan(root,"synthetic",(Path("source"),),(),("Ingen tilgang","Ingen tilgang"),
                   (Blocker("a/run",True,"Ingen tilgang"),Blocker("b/run",True,"Ingen tilgang")))
        errors = []
        def inspect():
            dialog = app.activeModalWidget()
            if not isinstance(dialog,QDialog):
                errors.append("No active review dialog")
                app.quit()
                return
            try:
                tables = dialog.findChildren(QTableView)
                self.assertEqual([t.model().rowCount() for t in tables],[4,2])
                self.assertEqual(tables[0].model().columnCount(),5)
                buttons = dialog.findChildren(QPushButton)
                self.assertFalse(next(b for b in buttons if b.text().startswith("Reparer")).isEnabled())
                self.assertTrue(next(b for b in buttons if b.text().startswith("Prøv som administrator")).isEnabled())
            except Exception as exc:
                errors.append(str(exc))
            finally:
                dialog.reject()
        with tempfile.TemporaryDirectory() as td:
            prefs = QSettings(str(Path(td)/"gui.ini"), QSettings.Format.IniFormat)
            with patch("PySide6.QtCore.QSettings",return_value=prefs), \
                 patch("gui_qt.work_access_v032_a14._work_task",side_effect=lambda w,t,f:f()), \
                 patch("app.work_access_v032_a14.WindowsACL",return_value=FakeACL()), \
                 patch("app.work_access_v032_a14.scan",return_value=plan), \
                 patch("app.work_access_v032_a14.repair") as write, \
                 patch("app.work_access_v032_a15.is_admin",return_value=False), \
                 patch("app.user_profile.user_data_dir",return_value=td):
                QTimer.singleShot(50,inspect)
                self.assertFalse(repair_dialog(None,root,"synthetic",(Path("source"),),"Synthetic",
                                               observations=observations))
                write.assert_not_called()
        self.assertEqual(errors,[])


if __name__ == "__main__":
    unittest.main()
