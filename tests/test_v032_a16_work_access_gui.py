"""Work dialog rows and stable sorted selection; optional native Qt."""
import os
import importlib.util
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from app.work_access_v032_a15 import Audit, Problem, audit
from gui_qt.work_access_table_v032_a16 import audit_rows, repair_rows


class Rows(unittest.TestCase):
    def test_four_observed_access_failures(self):
        result = Audit(Path("work"), 256, 252, (
            Problem("reports/run/delivery-validation.json","Ingen tilgang",False),
            Problem("reports/run/delivery-funn.jsonl","Ingen tilgang",False),
            Problem("reports/run/delivery-funn.csv","Ingen tilgang",False),
            Problem("evidence/run","Ingen tilgang",True),
        ),False,True)
        rows = audit_rows(result)
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[0].columns,("Ingen tilgang","Fil","delivery-validation.json",
                                          "reports/run/delivery-validation.json"))
        self.assertEqual(rows[-1].object_type,"Mappe")
        self.assertTrue(all(r.eligible for r in rows[:3]))
        self.assertFalse(rows[-1].eligible)
        self.assertIn(rows[0].relative,rows[0].detail)

    def test_only_confirmed_files_eligible(self):
        result = SimpleNamespace(issues=(
            Problem("x/y","Ingen tilgang",None), Problem("x/y","Fillås",False),
            Problem("x/y","Mangler",False), Problem(".","Ingen tilgang",True),
            Problem("x/y","Lenke/reparsepunkt – ikke fulgt",False),
            Problem("job.json","Ingen tilgang",False)))
        rows = audit_rows(result)
        self.assertFalse(any(r.eligible for r in rows))
        self.assertEqual(rows[0].object_type,"Ukjent")
        self.assertEqual(rows[3].object_type,"Work-rot")
        self.assertEqual(rows[4].object_type,"Lenke")

    def test_failed_stat_unknown_type_and_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            p=root/"unknown";p.write_text("test")
            original=Path.lstat
            def denied(path,*args,**kwargs):
                if path==p:raise PermissionError("denied")
                return original(path,*args,**kwargs)
            with patch.object(Path,"lstat",denied):
                result=audit(root,full=True)
            self.assertFalse(result.complete)
            self.assertIsNone(result.issues[0].directory)

    def test_repair_rows_show_frozen_plan_and_blockers(self):
        def entry(path, reasons):
            return SimpleNamespace(relative=path,directory=False,reasons=reasons,
                acl=SimpleNamespace(sddl="current"),
                parent=SimpleNamespace(sddl="parent"))
        proposed=entry("a/file.csv",("Avvik",))
        unchanged=entry("a/other.csv",())
        plan=SimpleNamespace(entries=(proposed,unchanged),candidates=(proposed,),
                             errors=("Syntetisk sperre",))
        rows=repair_rows(plan)
        self.assertEqual([r.status for r in rows],["Foreslått endring","Ingen endring","Sperret"])
        self.assertIn("Forelders DACL: parent",rows[0].detail)
        self.assertEqual(rows[2].detail,"Syntetisk sperre")
        self.assertFalse(any(r.eligible for r in rows))


class QtRows(unittest.TestCase):
    def test_sorted_selection_keeps_exact_identity(self):
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("PySide6 not available")
        # Qt lifetime and platform selection must not affect the full test suite.
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH", "")]))
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()),
            "QtRows._check_sorted_selection"], env=env, capture_output=True,
            text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _check_sorted_selection(self):
        from PySide6.QtCore import Qt, QSettings
        from PySide6.QtWidgets import QApplication, QDialog
        app=QApplication.instance() or QApplication([])
        from gui_qt.work_access_table_v032_a16 import create_table
        rows=audit_rows(SimpleNamespace(issues=(
            Problem("x/z.csv","Ingen tilgang",False),
            Problem("x/a.csv","Ingen tilgang",False),
            Problem("x/b","Ingen tilgang",True))))
        # isolate user preference writes from real Qt settings.
        with tempfile.TemporaryDirectory() as td:
            prefs=QSettings(str(Path(td)/"gui.ini"),QSettings.Format.IniFormat)
            with patch("PySide6.QtCore.QSettings",return_value=prefs):
                dialog=QDialog()
                table,selected=create_table(dialog,rows,"test")
                table.sortByColumn(2,Qt.SortOrder.AscendingOrder)
                table.selectRow(0)
                self.assertEqual(selected().relative,"x/a.csv")
                table.sortByColumn(2,Qt.SortOrder.DescendingOrder)
                self.assertEqual(selected().relative,"x/a.csv")
                table.selectRow(0)
                self.assertEqual(selected().relative,"x/z.csv")
                self.assertTrue(selected().eligible)
                table.selectRow(1)
                self.assertFalse(selected().eligible)
                dialog.close()
                app.processEvents()


if __name__ == "__main__":
    unittest.main()
