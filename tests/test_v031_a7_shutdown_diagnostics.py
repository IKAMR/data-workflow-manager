"""Shutdown errors are local diagnostics, never findings for an archive."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app.context_log_v030_a18 import ContextJournal, collect
from app.shutdown_diagnostics_v031_a7 import (
    ShutdownDiagnostics, previous_alerts, acknowledged, acknowledgement_value, alert_details,
)


class ShutdownDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.monitor = ShutdownDiagnostics(ContextJournal(self.root))

    def test_clean_exit_and_rejected_close(self):
        self.monitor.begin_close()
        self.monitor.cancel_close()
        self.monitor.exception(RuntimeError('outside shutdown'))
        self.monitor.begin_quit()
        self.monitor.returned(0)
        self.assertEqual(previous_alerts(self.root)[0], [])
        rows, _ = collect(None, local=True, diagnostic_dir=self.root)
        self.assertEqual(len(rows), 2)

    def test_exception_is_local_and_acknowledgement_retains_log(self):
        self.monitor.begin_close()
        try:
            raise RuntimeError('SYNTHETIC_PRIVATE_TEXT')
        except RuntimeError as exc:
            self.monitor.exception(exc)
        self.monitor.begin_quit()
        self.monitor.returned(0)
        rows, _ = previous_alerts(self.root)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].status, 'error')
        self.assertFalse(rows[0].job_uid)
        self.assertIn('RuntimeError', alert_details(rows))
        self.assertNotIn('SYNTHETIC_PRIVATE_TEXT', ''.join(p.read_text(encoding='utf-8') for p in self.root.glob('*.jsonl')))
        self.assertEqual(previous_alerts(self.root, current_session=self.monitor.journal.session_id)[0], [])
        seen = acknowledged(acknowledgement_value([], rows))
        self.assertEqual(previous_alerts(self.root, seen)[0], [])
        self.assertEqual(len(previous_alerts(self.root)[0]), 1)
        self.assertEqual(acknowledged('invalid'), [])

    def test_qt_warning_critical_and_nonzero_after_event_loop(self):
        self.monitor.qt(2, 'outside shutdown')
        self.monitor.begin_quit()
        self.monitor.qt(1, 'QObject::killTimer: SYNTHETIC_PRIVATE_TEXT')
        self.monitor.qt(2, 'SYNTHETIC_PRIVATE_TEXT')
        self.monitor.qt(0, 'debug')
        self.monitor.returned(7)
        self.monitor.qt(1, 'QObject::~QObject: SYNTHETIC_PRIVATE_TEXT')
        rows, _ = previous_alerts(self.root)
        self.assertEqual(len(rows), 4)
        self.assertEqual(sum(r.status == 'error' for r in rows), 2)
        self.assertIn('QObject::killTimer', alert_details(rows))
        self.assertNotIn('SYNTHETIC_PRIVATE_TEXT', alert_details(rows))

    @unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 mangler')
    def test_native_qt_close_is_captured(self):
        script = """
import sys
from pathlib import Path
from PySide6.QtCore import QTimer, qWarning
from PySide6.QtWidgets import QApplication, QWidget
from app.context_log_v030_a18 import ContextJournal
from app.shutdown_diagnostics_v031_a7 import previous_alerts
from gui_qt.shutdown_diagnostics_v031_a7 import install, attach
app = QApplication([])
monitor = install(app)
monitor.journal = ContextJournal(Path(sys.argv[1]))
class Window(QWidget):
    def closeEvent(self, event):
        qWarning('QObject::killTimer: synthetic close')
        super().closeEvent(event)
window = Window()
window.show()
attach(window, None, monitor)
QTimer.singleShot(0, window.close)
monitor.returned(app.exec())
rows, _ = previous_alerts(monitor.journal.directory)
assert any(r.status == 'warning' and 'QObject::killTimer' in r.message for r in rows), rows
"""
        result = subprocess.run([sys.executable, '-c', script, str(self.root)],
                                env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
