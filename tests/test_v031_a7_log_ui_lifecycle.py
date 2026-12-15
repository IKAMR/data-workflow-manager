"""Resizable log windows and presentation filters with explicit Qt teardown."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gui_qt.context_log_v030_a18 import log_pane_sizes


class LogLayoutTests(unittest.TestCase):
    def test_short_filtered_history_leaves_space_for_details(self):
        self.assertEqual(log_pane_sizes(0, 0, 24, 26), [0, 0])
        self.assertEqual(log_pane_sizes(700, 3, 24, 26), [110, 590])
        self.assertEqual(log_pane_sizes(700, 500, 24, 26), [315, 385])
        self.assertEqual(sum(log_pane_sizes(240, 500, 24, 26)), 240)
        self.assertEqual(log_pane_sizes(800, 0, 24, 26), [90, 710])


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'native Qt required')
class NativeLogTests(unittest.TestCase):
    def run_native(self, source):
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run([sys.executable, '-c', source, root],
                cwd=Path(__file__).resolve().parents[1],
                env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
                capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_notice_can_resize_scroll_and_close_without_ack(self):
        self.run_native("""
import sys
from types import SimpleNamespace as S
from PySide6.QtWidgets import QApplication,QWidget,QPlainTextEdit,QPushButton
from PySide6.QtCore import QTimer,Qt,QSettings
from gui_qt.shutdown_diagnostics_v031_a7 import show_shutdown_notice
app=QApplication([])
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
window=QWidget();window.show()
alerts=[S(status='error',utc='synthetic',message='error',technical={'exception':{'exceptions':[
    {'type':'RuntimeError','frames':[{'file':'x'*350,'line':i,'function':'synthetic'} for i in range(40)]}
]}}) for _ in range(5)]
errors=[]
def inspect():
    box=app.activeModalWidget()
    try:
        assert box.objectName()=='a7ShutdownNotice'
        assert box.isSizeGripEnabled()
        assert box.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint
        box.resize(600,380)
        app.processEvents()
        editor=box.findChild(QPlainTextEdit,'a7ShutdownDetails')
        assert editor.isReadOnly()
        assert editor.verticalScrollBar().maximum()>0
        assert editor.horizontalScrollBar().maximum()>0
        editor.verticalScrollBar().setValue(editor.verticalScrollBar().maximum())
        assert editor.verticalScrollBar().value()>0
        box.resize(700,450)
        assert box.width()>=700
    except Exception:
        import traceback;errors.append(traceback.format_exc())
    finally:
        if box is not None: box.reject()
        else: app.quit()
QTimer.singleShot(0,inspect)
assert show_shutdown_notice(window,alerts)=='later'
assert not errors,errors
""")

    def test_log_splitter_manual_and_auto_fit(self):
        self.run_native("""
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication,QMainWindow,QSplitter,QPlainTextEdit,QTableWidget,QPushButton
from PySide6.QtCore import Qt,QSettings
from app.context_log_v030_a18 import ContextJournal
from gui_qt.context_log_v030_a18 import open_app_log
app=QApplication([])
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
window=QMainWindow();window.show()
window._a18_diagnostic=ContextJournal(Path(sys.argv[1])/'diagnostics')
for i in range(3):
    window._a18_diagnostic.record('synthetic',status='error',operation_id='APP_SHUTDOWN',
        technical={'lines':['long '*100 for _ in range(200)]})
dialog=open_app_log(window,None,operation_id='APP_SHUTDOWN')
dialog.resize(900,650);app.processEvents()
splitter=dialog.findChild(QSplitter,'contextLogSplitter')
assert splitter.orientation()==Qt.Orientation.Vertical
assert splitter.count()==2
table=dialog.findChild(QTableWidget)
editor=dialog.findChild(QPlainTextEdit,'contextLogDetails')
assert table.rowCount()==3
assert splitter.sizes()[1]>splitter.sizes()[0]
assert editor.verticalScrollBar().maximum()>0
assert editor.horizontalScrollBar().maximum()>0
editor.verticalScrollBar().setValue(editor.verticalScrollBar().maximum())
assert editor.verticalScrollBar().value()>0
splitter.moveSplitter(int(splitter.height()*.7),1)
app.processEvents()
assert splitter.manual
assert splitter.sizes()[0]>splitter.sizes()[1]
assert float(QSettings('IKAMR','DWM-Qt').value('a7/log_splitter/app'))>.5
dialog.resize(950,700);app.processEvents()
assert splitter.sizes()[0]>splitter.sizes()[1]
next(b for b in dialog.findChildren(QPushButton) if b.text()=='Tilpass visning').click()
assert not splitter.manual
assert QSettings('IKAMR','DWM-Qt').value('a7/log_splitter/app') is None
assert splitter.sizes()[1]>splitter.sizes()[0]
dialog.close();app.processEvents()
""")

    def test_filters_detach_only_on_quit_and_no_late_exception(self):
        self.run_native("""
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication,QMainWindow,QSplitter,QLabel,QDialog,QHBoxLayout
from PySide6.QtCore import QTimer,QSettings,Qt
from shiboken6 import delete
from app.context_log_v030_a18 import ContextJournal
from app.shutdown_diagnostics_v031_a7 import previous_alerts
from gui_qt.shutdown_diagnostics_v031_a7 import install
from gui_qt.font_scale_v030_a24 import install as install_font
from gui_qt.console_alert_v0114_a1 import install_console_alert
from gui_qt.window_positions_v0114_a1 import install_window_positions
from gui_qt.menu_position_v0115_a7 import install_main_menu_guard
from gui_qt.presentation_v027_a42 import _install_splitter_visibility
app=QApplication([])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
monitor=install(app);monitor.journal=ContextJournal(Path(sys.argv[1])/'diagnostics')
class Window(QMainWindow):
    reject_close=True
    def closeEvent(self,event):
        if self.reject_close:event.ignore()
        else:super().closeEvent(event)
window=Window()
window.config=QSettings(str(Path(sys.argv[1])/'prefs.ini'),QSettings.Format.IniFormat)
menu=window.menuBar().addMenu('Test');menu.addAction('Item')
splitter=QSplitter(Qt.Orientation.Vertical,window)
splitter.addWidget(QLabel('a'));splitter.addWidget(QLabel('b'));window.setCentralWidget(splitter)
positions=install_window_positions(window)
menu_guard=install_main_menu_guard(window)
_install_splitter_visibility(window)
grips=app._a42_splitter_filter
font=install_font(app,window)
nav=QHBoxLayout()
install_console_alert(window,nav)
window.show()
errors=[]
def cycle():
    try:
        window.close()
        assert window.isVisible() and not font.stopped and not grips.stopped and not positions._stopped and not menu_guard._stopped
        popup=QDialog(window)
        popup.show();app.processEvents();delete(popup)
    except Exception:
        import traceback;errors.append(traceback.format_exc())
    finally:
        window.reject_close=False
        window.close()
        app.quit()
QTimer.singleShot(0,cycle)
monitor.returned(app.exec())
assert not errors,errors
assert font.stopped and grips.stopped and menu_guard._stopped and positions._stopped
assert not font.timer.isActive() and not menu_guard._timer.isActive()
assert not positions._save_timer.isActive() and not positions._result_timer.isActive()
window._a14_console_dispose() # idempotent
delete(window)
app.processEvents()
delete(app)
assert not [r for r in previous_alerts(monitor.journal.directory)[0] if r.status=='error']
""")
