"""Install process-lifetime shutdown capture; present prior alerts on next start."""
from __future__ import annotations

import sys
import threading

from app.shutdown_diagnostics_v031_a7 import (
    ShutdownDiagnostics, ACK_KEY, acknowledged, previous_alerts, acknowledgement_value, alert_details,
)


def install(application):
    from PySide6.QtCore import qInstallMessageHandler
    monitor = ShutdownDiagnostics()
    previous = sys.excepthook
    thread_previous = threading.excepthook
    unraisable_previous = sys.unraisablehook

    def python_hook(kind, value, trace):
        try:
            monitor.exception(value, trace)
        finally:
            previous(kind, value, trace)

    def thread_hook(args):
        try:
            monitor.exception(args.exc_value, args.exc_traceback, channel='thread')
        finally:
            thread_previous(args)

    def unraisable_hook(args):
        try:
            monitor.exception(args.exc_value, args.exc_traceback, channel='unraisable')
        finally:
            unraisable_previous(args)

    sys.excepthook = python_hook
    threading.excepthook = thread_hook
    sys.unraisablehook = unraisable_hook
    holder = [None]

    def qt_hook(kind, context, message):
        try:
            monitor.qt(kind, message)
        finally:
            if holder[0] is not None:
                holder[0](kind, context, message)
            else:
                try:
                    sys.__stderr__.write(str(message) + '\n')
                except (AttributeError, OSError, ValueError):
                    pass

    holder[0] = qInstallMessageHandler(qt_hook)
    application.aboutToQuit.connect(monitor.begin_quit)
    # Keep hooks installed through Python/Qt teardown after exec() returns.
    return monitor


def show_shutdown_notice(window, alerts):
    """Return the explicit action; closing or Escape never acknowledges."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton
    from .window_layout_v030_a17 import fit_window
    errors = sum(r.status == 'error' for r in alerts)
    warnings = len(alerts) - errors
    box = QDialog(window)
    box.setObjectName('a7ShutdownNotice')
    box.setWindowTitle('DWM – forrige avslutning')
    box.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
    box.setSizeGripEnabled(True)
    layout = QVBoxLayout(box)
    summary = QLabel(f'Lokal avslutningsdiagnostikk: {errors} feil og {warnings} advarsler fra tidligere økter.')
    summary.setWordWrap(True)
    layout.addWidget(summary)
    note = QLabel('Dette er klientdiagnostikk, ikke avvik i uttrekket. '
                  'Detaljene beholdes i Applogg etter kvittering.')
    note.setWordWrap(True)
    layout.addWidget(note)
    editor = QPlainTextEdit(box)
    editor.setObjectName('a7ShutdownDetails')
    editor.setReadOnly(True)
    editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    editor.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    editor.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    editor.setPlainText(alert_details(alerts))
    layout.addWidget(editor, 1)
    buttons = QHBoxLayout()
    action = 'later'
    def choose(value):
        nonlocal action
        action = value
        box.accept()
    for title, name in (('Kvitter', 'ack'), ('Åpne Applogg', 'log'), ('Senere', 'later')):
        button = QPushButton(title)
        button.clicked.connect(lambda _=False, value=name: choose(value))
        buttons.addWidget(button)
        if name == 'ack':
            button.setDefault(True)
    layout.addLayout(buttons)
    fit_window(box, 'shutdown_notice', width=1000, height=600)
    box.exec()
    box.deleteLater()
    return action


def attach(window, api, monitor):
    from PySide6.QtCore import QObject, QEvent, QTimer, QSettings, QCoreApplication
    from .window_layout_v030_a17 import qt_valid

    class CloseObserver(QObject):
        def __init__(self, parent):
            super().__init__(parent)
            self.check = QTimer(self)
            self.check.setSingleShot(True)
            self.check.timeout.connect(self.after_close)
            self.stopped = False
            QCoreApplication.instance().aboutToQuit.connect(self.dispose)

        def dispose(self):
            self.stopped = True
            self.check.stop()
            if qt_valid(window):
                window.removeEventFilter(self)

        def eventFilter(self, watched, event):
            if self.stopped or QCoreApplication.closingDown() or not qt_valid(event):
                return False
            if watched is window and event.type() == QEvent.Type.Close:
                monitor.begin_close()
                self.check.start(0)
            return False

        def after_close(self):
            # A rejected close is not an ongoing application shutdown.
            if not self.stopped and qt_valid(window) and window.isVisible():
                monitor.cancel_close()

    observer = CloseObserver(window)
    window.installEventFilter(observer)
    window._a7_close_observer = observer
    settings = getattr(window, 'config', None)
    if settings is None:
        settings = QSettings()

    def show_notice():
        if monitor.phase:
            return
        seen = acknowledged(settings.value(ACK_KEY, '[]'))
        alerts, _ = previous_alerts(monitor.journal.directory, seen, monitor.journal.session_id)
        if not alerts:
            return
        action = show_shutdown_notice(window, alerts)
        if action not in ('ack', 'log'):
            return
        settings.setValue(ACK_KEY, acknowledgement_value(seen, alerts))
        settings.sync()
        if action == 'log':
            from gui_qt.context_log_v030_a18 import open_app_log
            open_app_log(window, api, operation_id='APP_SHUTDOWN')

    timer = QTimer(window)
    timer.setSingleShot(True)
    timer.timeout.connect(show_notice)
    QCoreApplication.instance().aboutToQuit.connect(timer.stop)
    window._a7_shutdown_notice_timer = timer
    timer.start(0)
