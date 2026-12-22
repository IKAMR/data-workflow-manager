"""Modal placement follows the caller, never a stored desktop position."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from gui_qt.window_layout_v030_a17 import owned_position


class Placement(unittest.TestCase):
    def test_ultrawide_right_side_not_screen_centre(self):
        self.assertEqual(owned_position((3700,200,1180,720),(0,0,5120,1440),(1280,820)),
                         (3650,150))

    def test_negative_monitor_origin(self):
        self.assertEqual(owned_position((-1920,100,1000,700),(-1920,0,1920,1080),(1200,800)),
                         (-1920,50))

    def test_clamp_at_bottom_right_with_taskbar(self):
        self.assertEqual(owned_position((1700,780,220,260),(0,0,1920,1040),(1000,700)),
                         (920,340))

    def test_oversize_frame_never_moves_above_screen(self):
        self.assertEqual(owned_position((100,100,400,400),(0,0,800,600),(900,700)),(0,0))


class NativePlacement(unittest.TestCase):
    def test_nested_modal_ignores_stale_absolute_geometry(self):
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("PySide6 not available")
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [
            str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH", "")]))
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()),
            "NativePlacement._check_dialog"], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def _check_dialog(self):
        from PySide6.QtWidgets import QApplication, QDialog
        from PySide6.QtCore import QTimer, QSettings, Qt
        from gui_qt.window_layout_v030_a17 import exec_owned
        app = QApplication.instance() or QApplication([])
        area = app.primaryScreen().availableGeometry()
        owner = QDialog()
        owner.setGeometry(area.right()-310,area.y()+60,300,220)
        owner.show()
        app.processEvents()
        before = owner.geometry()
        child = QDialog(owner)
        child.setWindowModality(Qt.WindowModality.WindowModal)
        errors = []
        with tempfile.TemporaryDirectory() as td:
            prefs = QSettings(str(Path(td)/"gui.ini"),QSettings.Format.IniFormat)
            stale = QDialog()
            stale.setGeometry(area.x()+20,area.y()+20,240,160)
            prefs.setValue("a17/window/work-access-repair",stale.saveGeometry())
            def inspect():
                try:
                    frame=child.frameGeometry()
                    caller=owner.frameGeometry()
                    expected=owned_position((caller.x(),caller.y(),caller.width(),caller.height()),
                        (area.x(),area.y(),area.width(),area.height()),(frame.width(),frame.height()))
                    self.assertAlmostEqual(frame.x(),expected[0],delta=8)
                    self.assertAlmostEqual(frame.y(),expected[1],delta=8)
                    self.assertEqual(owner.geometry(),before)
                    self.assertEqual(child.parentWidget(),owner)
                    self.assertFalse(child.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
                except Exception as exc:
                    errors.append(str(exc))
                finally:
                    child.accept()
            with patch("PySide6.QtCore.QSettings",return_value=prefs):
                QTimer.singleShot(50,inspect)
                self.assertEqual(exec_owned(child,key="work-access-repair",width=500,height=300),
                                 QDialog.DialogCode.Accepted)
            self.assertEqual([int(v) for v in prefs.value("a17/window/work-access-repair/owned-size")],
                             [240,160])
        owner.close()
        self.assertEqual(errors,[])


if __name__ == "__main__":
    unittest.main()
