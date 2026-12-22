"""Visual completion requires a complete positive ordinary-user access check."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest
from types import SimpleNamespace

from app.work_access_v032_a15 import Audit, Problem
from app.work_access_review_v032_a17 import audit_rows
from app.work_access_status_v032_a18 import audit_presentation, plan_presentation, row_visual


class Status(unittest.TestCase):
    def setUp(self):
        self.root = Path("work")
        self.issues = (Problem("a/run","Ingen tilgang",True),) + tuple(
            Problem("b/run/"+name,"Ingen tilgang",False)
            for name in ("delivery-funn.csv","delivery-funn.jsonl","delivery-validation.json"))
        self.history = {p.relative:p for p in self.issues}
        self.before = Audit(self.root,256,252,self.issues,False,True)

    def present(self,result,success=True):
        rows = audit_rows(result,self.history)
        return audit_presentation(result,rows,baseline=self.before,repair_completed=success)

    def test_practical_four_to_zero_seven_repaired_objects(self):
        after=Audit(self.root,259,259,(),True,True,tuple(self.history))
        v=self.present(after)
        self.assertTrue(v.clean)
        self.assertEqual(v.tone,"success")
        self.assertIn("REPARASJON FULLFØRT",v.title)
        self.assertIn("252/256",v.numbers)
        self.assertIn("259/259",v.numbers)
        self.assertIn("0 aktive tilgangsavvik",v.numbers)
        self.assertIn("4 tidligere avvik",v.detail)
        self.assertIn("ikke aktive feil",v.history_heading)
        for row in audit_rows(after,self.history):
            self.assertEqual(row_visual(row.status),("✓ Lesbar nå","success"))

    def test_uac_success_with_remaining_problem_is_not_green(self):
        after=Audit(self.root,259,258,(self.issues[0],),False,True,tuple(self.history)[1:])
        v=self.present(after)
        self.assertFalse(v.clean)
        self.assertEqual(v.tone,"danger")
        self.assertIn("RESTAVVIK",v.title)
        self.assertIn("Reparasjonsoperasjonen er fullført",v.detail)

    def test_missing_history_is_not_recovered_even_if_current_audit_clean(self):
        after=Audit(self.root,255,255,(),True,True,())
        v=self.present(after)
        self.assertEqual(v.tone,"warning")
        self.assertFalse(v.clean)
        self.assertIn("4 ikke verifisert",v.detail)

    def test_incomplete_or_quick_audit_never_green(self):
        for full,complete in ((True,False),(False,True)):
            after=Audit(self.root,259,259,(),complete,full,tuple(self.history))
            self.assertFalse(self.present(after).clean)

    def test_readability_without_successful_repair_does_not_claim_repair(self):
        after=Audit(self.root,259,259,(),True,True,tuple(self.history))
        v=self.present(after,False)
        self.assertEqual(v.tone,"success")
        self.assertIn("TILGANG GJENOPPRETTET",v.title)
        self.assertNotIn("REPARASJON FULLFØRT",v.title)

    def test_clean_first_open_and_clean_plan_are_distinct(self):
        after=Audit(self.root,259,259,(),True,True)
        v=audit_presentation(after,())
        self.assertEqual(v.tone,"success")
        self.assertNotIn("REPARASJON",v.title)
        for entries,candidates,errors,tone in (
                ((),(),(),"neutral"), ((1,),(),(),"success"),
                ((1,),(1,),(),"warning"), ((),(),("denied",),"danger")):
            with self.subTest(tone=tone):
                self.assertEqual(plan_presentation(SimpleNamespace(
                    entries=entries,candidates=candidates,errors=errors))[0],tone)

    def test_unverified_and_open_rows_are_distinguishable_without_color(self):
        self.assertTrue(row_visual("Ikke verifisert på nytt")[0].startswith("?"))
        self.assertEqual(row_visual("Ingen tilgang"),("! Ingen tilgang","danger"))


class NativeVisual(unittest.TestCase):
    def test_banner_and_row_visuals_with_qt(self):
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("PySide6 not available")
        env=dict(os.environ,QT_QPA_PLATFORM="offscreen")
        env["PYTHONPATH"]=os.pathsep.join(filter(None,[str(Path(__file__).resolve().parents[1]),env.get("PYTHONPATH","")]))
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),"NativeVisual._check_qt"],
                              env=env,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def _check_qt(self):
        from PySide6.QtCore import Qt, QSettings
        from PySide6.QtWidgets import QApplication,QDialog,QLabel
        from gui_qt.work_access_visual_v032_a18 import status_banner,STATUS_COLORS
        from gui_qt.work_access_table_v032_a16 import create_table
        from app.work_access_review_v032_a17 import AccessRow
        from unittest.mock import patch
        import tempfile
        app=QApplication.instance() or QApplication([])
        parent=QDialog()
        banner=status_banner(parent,"success","REPARASJON FULLFØRT",("259/259",))
        self.assertIn("REPARASJON FULLFØRT",[w.text() for w in banner.findChildren(QLabel)])
        self.assertIn(STATUS_COLORS["success"][0],banner.styleSheet())
        with tempfile.TemporaryDirectory() as td:
            prefs=QSettings(str(Path(td)/"gui.ini"),QSettings.Format.IniFormat)
            with patch("PySide6.QtCore.QSettings",return_value=prefs):
                row=AccessRow("Lesbar ved ny kontroll","Fil","x","a/x","detail")
                table,selected=create_table(parent,(row,),"synthetic")
                index=table.model().index(0,0)
                self.assertEqual(index.data(Qt.ItemDataRole.DisplayRole),"✓ Lesbar nå")
                self.assertEqual(index.data(Qt.ItemDataRole.BackgroundRole).color().name(),STATUS_COLORS["success"][0].lower())
                table.selectRow(0)
                self.assertEqual(selected(),row)


if __name__=="__main__":
    unittest.main()
