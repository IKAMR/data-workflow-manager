"""Responsive isolated technical receipt reading; never terminate a writer."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from PySide6.QtCore import QProcess, QTimer, Slot
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout

from app.index_receipts_v030_a33 import MAX_WIRE, request_bytes
from .index_activity_v030_a32 import ActivityPanel
from .portable_insight_v027_a52 import _button
from .detail_viewer_v027_a48 import plain
from .index_windows_v030_a17 import wait_dialog, allowed, active, bring_forward

ERRORS = {
    'io': 'Kunne ikke lese Work / kvitteringsmappe (I/O-feil).',
    'invalid': 'Ugyldig Work-binding eller kvitteringsgrunnlag.',
    'limit': 'For mange kvitteringsoppføringer i valgt Work.',
    'start': 'Kunne ikke starte isolert kvitteringsleser.',
    'protocol': 'Ugyldig eller ufullstendig svar fra kvitteringsleser.',
    'process': 'Kvitteringsleseren ble avsluttet med feil.',
}


class ReceiptReadDialog(QDialog):
    """One owned read-only process. Cancellation closes only after exit."""
    def __init__(self, parent, selection):
        super().__init__(parent)
        self.setWindowTitle('Leser tekniske indekskvitteringer')
        self.resize(790, 255)
        self.request = request_bytes(selection)
        self.history = None
        self.error = ''
        self.cancelled = False
        self._complete = False
        self._buffer = b''
        self._received = 0
        self._result = None
        self._error_code = ''
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(Path(__file__).resolve().parents[1]))
        self.process.setProgram(sys.executable)
        self.process.setArguments(['-B', '-m', 'app.index_receipts_v030_a33'])
        self.process.started.connect(self._started)
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.readyReadStandardError.connect(self._discard_stderr)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._process_error)
        layout = QVBoxLayout(self)
        layout.addWidget(plain('Leser bare lagret kvitteringshistorikk fra valgt Work. '
                               'Ingen verifisering av dokument- eller metadataindeks. '
                               'Avbryt stopper kun denne leseren.', self))
        self.activity = ActivityPanel(self); layout.addWidget(self.activity)
        self.activity.begin('receipts')
        row = QHBoxLayout()
        self.cancel_button = _button(self, row, 'Avbryt og lukk', self.reject)
        layout.addLayout(row)

    def start(self):
        if not self._complete:
            if self.cancelled:
                self._finish('cancelled')
            else:
                self.process.start()

    @Slot()
    def _started(self):
        if self.cancelled or self._error_code:
            self.process.kill()
            return
        if self.process.write(self.request) != len(self.request):
            self._stop_error('protocol')
        self.process.closeWriteChannel()

    @Slot()
    def _discard_stderr(self):
        self.process.readAllStandardError()

    @Slot()
    def _read(self):
        chunk = bytes(self.process.readAllStandardOutput())
        if self.cancelled or self._error_code or self._complete:
            return
        self._received += len(chunk)
        if self._received > MAX_WIRE:
            self._stop_error('protocol'); return
        self._buffer += chunk
        while b'\n' in self._buffer:
            raw, self._buffer = self._buffer.split(b'\n', 1)
            try:
                message = json.loads(raw)
                if type(message) is not dict: raise ValueError()
                kind = message.get('type')
                if kind == 'progress' and self._result is None and type(message.get('message')) is str:
                    self.activity.update_message(message['message'])
                elif kind == 'result' and self._result is None and type(message.get('history')) is dict:
                    result = message['history']
                    if not isinstance(result.get('receipts'), list) or not isinstance(result.get('issues'), dict):
                        raise ValueError()
                    self._result = result
                elif kind == 'error' and message.get('code') in ERRORS:
                    self._error_code = message['code']
                else:
                    raise ValueError()
            except (TypeError, ValueError):
                self._stop_error('protocol'); return

    def _stop_error(self, code):
        self._error_code = code
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def _process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._error_code = 'start'
            self._finish('cancelled' if self.cancelled else 'failed')
        elif not self.cancelled:
            self._stop_error(self._error_code or 'process')
            # Crashed processes subsequently emit finished; do not release
            # an operation reservation from a running-process error signal.

    def _finished(self, exit_code, exit_status):
        self._read()
        self._discard_stderr()
        if self.cancelled:
            self.history = None
            self._finish('cancelled')
        elif self._error_code or exit_code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
            self._error_code = self._error_code or 'process'
            self._finish('failed')
        elif self._result is None or self._buffer:
            self._error_code = 'protocol'
            self._finish('failed')
        else:
            self.history = self._result
            self._finish('finished')

    def _finish(self, outcome):
        if self._complete: return
        # No dialog can report completion while the reader is still alive.
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self._complete = True
        self.activity.finish(outcome)
        self.error = ERRORS.get(self._error_code, '') if outcome == 'failed' else ''
        if outcome == 'finished': super().accept()
        else: super().reject()

    def reject(self):
        if self._complete:
            super().reject(); return
        self.cancelled = True
        self.activity.cancel()
        self.cancel_button.setEnabled(False)
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
        else:
            self._finish('cancelled')

    def accept(self):
        # Enter is not an alternate path out of an active operation.
        self.reject()

    def closeEvent(self, event):
        if self._complete: super().closeEvent(event)
        else: self.reject(); event.ignore()


    def drain(self):
        # Defensive forced-done/exception path. The enclosing wait_dialog
        # still owns the chain while this read-only process is being reaped.
        if self.process.state() != QProcess.ProcessState.NotRunning:
            from PySide6.QtCore import QEventLoop
            self.reject()
            drain = QEventLoop()
            timer = QTimer()
            timer.setInterval(50)
            timer.timeout.connect(lambda: drain.quit() if self.process.state() == QProcess.ProcessState.NotRunning else None)
            timer.start()
            if self.process.state() != QProcess.ProcessState.NotRunning: drain.exec()
            timer.stop()


def read_dialog(parent, selection):
    if not allowed(parent):
        bring_forward(active(parent)); return None, ''
    dialog = ReceiptReadDialog(parent, selection)
    try:
        wait_dialog(dialog, started=dialog.start, cleanup=dialog.drain)
        return dialog.history, dialog.error
    finally:
        dialog.deleteLater()
