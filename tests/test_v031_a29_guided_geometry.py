"""Bounded owner-relative geometry and retained local choices."""
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch

from gui_qt.window_layout_v030_a17 import guided_rect
from gui_qt.mode_geometry_v027_a57 import ModeController,ModeGeometry,fit_normal
from gui_qt.console_alert_v0114_a1 import should_flag_qt_message


class GeometryTests(unittest.TestCase):
    def test_ultrawide_right_anchor_normal_opening(self):
        area=(0,0,5120,1440)
        anchor=(3890,90,1080,690)
        x,y,w,h=guided_rect(anchor,area,(1600,1800))
        self.assertEqual(x+w,anchor[0]+anchor[2])
        self.assertEqual(y,anchor[1])
        self.assertLessEqual(w+24,1600)
        self.assertLessEqual(h+48,int(area[3]*.9))
        self.assertLessEqual(y+h+12,area[3])

    def test_negative_monitor_and_laptop_are_bounded(self):
        for area,anchor in [((-1920,-100,1920,1040),(-900,-60,700,600)),
                            ((0,0,1280,720),(40,50,1000,800))]:
            x,y,w,h=guided_rect(anchor,area,(1600,900))
            ax,ay,aw,ah=area
            self.assertGreaterEqual(x,ax+12)
            self.assertGreaterEqual(y,ay+36)
            self.assertLessEqual(x+w,ax+aw-12)
            self.assertLessEqual(y+h,ay+ah-12)
        self.assertIsNone(guided_rect((0,0,800,600),(0,0,800,600),(1600,900),minimum=(900,550)))

    def test_manual_size_can_exceed_normal_cap_but_not_screen(self):
        area=(0,0,5120,1440)
        self.assertEqual(guided_rect((3500,80,1000,700),area,(1600,900),remembered=(2200,1100))[2:],(2200,1100))
        self.assertEqual(guided_rect((0,0,500,500),(0,0,1280,720),(1600,900),remembered=(2200,1100))[2:],(1256,672))

    def test_restore_disconnected_screen_never_replays_opaque_geometry(self):
        saved=ModeGeometry((-3600,70,1800,1000),'removed',(100,70),True)
        name,rect=fit_normal(saved,[('laptop',(0,0,1366,720))],preferred='laptop')
        self.assertEqual(name,'laptop')
        self.assertEqual(rect,(12,36,1342,672))
        self.assertTrue(saved.maximized)

    def test_mode_geometry_does_not_save_temporary_step5(self):
        w=SimpleNamespace(_a5_extraction_geometry_active=True,config=Mock())
        controller=ModeController(w,SimpleNamespace(_ready=True),lambda:())
        controller.save()
        w.config.setValue.assert_not_called()
        w._a5_extraction_geometry_active=False;w._a5_extraction_geometry_transition=True
        controller.save()
        w.config.setValue.assert_not_called()

    def test_signed_geometry_warning_classification(self):
        msg=('QWindowsWindow::setGeometry: Unable to set geometry '
             '1200x800-1800+60 (frame: 1224x848-1812+24) on QWidgetWindow/"DwmMainWindowWindow". '
             'Resulting geometry: 1199x790-1798+58 (frame: 1223x838-1810+22)')
        self.assertFalse(should_flag_qt_message(1,msg))
        self.assertFalse(should_flag_qt_message(1,msg.replace('-1800','+-1800').replace('-1798','+-1798')))
        self.assertTrue(should_flag_qt_message(1,msg.replace('1199x790','1199x500')))
        self.assertTrue(should_flag_qt_message(2,msg))


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class NativeGeometryTests(unittest.TestCase):
    def test_owner_geometry_and_scroll_reserve(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QDialog,QWidget,QVBoxLayout,QLabel,QScrollArea
        from PySide6.QtCore import QSettings
        from gui_qt.window_layout_v030_a17 import open_guided_geometry,remember_guided_size
        app=QApplication.instance() or QApplication([])
        owner=QWidget();owner.resize(420,350);owner.show();app.processEvents()
        before=owner.geometry()
        with tempfile.TemporaryDirectory() as tmp:
            prefs=QSettings(str(Path(tmp)/'prefs.ini'),QSettings.Format.IniFormat)
            d=QDialog(owner);l=QVBoxLayout(d)
            large=QLabel('Wide content',d);large.setMinimumSize(2200,1200);l.addWidget(large)
            try:
                self.assertTrue(open_guided_geometry(d,owner,'synthetic',prefs=prefs,scroll=True))
                d.show();app.processEvents()
                self.assertFalse(d.isMaximized())
                self.assertIsNotNone(d.findChild(QScrollArea))
                self.assertEqual(owner.geometry(),before)
                self.assertLessEqual(d.width(),owner.screen().availableGeometry().width())
                self.assertLessEqual(d.height(),owner.screen().availableGeometry().height())
                remember_guided_size(d,'synthetic',prefs)
            finally:d.close();owner.close()
