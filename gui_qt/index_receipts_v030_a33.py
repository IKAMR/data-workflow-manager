"""Responsive isolated technical receipt reading; never terminate a writer."""
from __future__ import annotations

import json
from pathlib import Path
import sys

from PySide6.QtCore import QProcess, QTimer, Slot
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout

from app.index_receipts_v030_a33 import MAX_WIRE, request_bytes
from app.index_receipt_feedback_v030_a34 import describe_error, exception_fields, stderr_detail, exception_details
from app.index_activity_v030_a32 import PHASES
from .index_activity_v030_a32 import ActivityPanel
from .portable_insight_v027_a52 import _button
from .detail_viewer_v027_a48 import plain
from .index_windows_v030_a17 import wait_dialog, allowed, active, bring_forward

ERRORS = {
    'io': 'Kunne ikke lese Work / kvitteringsmappe (I/O-feil).',
    'invalid': 'Ugyldig Work-binding eller kvitteringsgrunnlag.',
    'limit': 'For mange kvitteringsoppføringer i valgt Work.',
    'start': 'Kunne ikke starte isolert kvitteringsleser.',
    'import': 'Kvitteringsleseren mangler en nødvendig programmodul.',
    'internal': 'Intern programfeil i kvitteringsleseren.',
    'protocol': 'Ugyldig eller ufullstendig svar fra kvitteringsleser.',
    'process': 'Kvitteringsleseren ble avsluttet med feil.',
}


class ReceiptReadDialog(QDialog):
    """One owned read-only process. Cancellation closes only after exit."""
    def __init__(self, parent, selection, *, trace=None):
        super().__init__(parent)
        self.setWindowTitle('Leser tekniske indekskvitteringer')
        self.resize(790, 255)
        self.request = request_bytes(selection)
        self.history = None
        self.error = ''
        self.trace = trace
        self._detail = ''
        self._stderr = b''
        self._failed_start = False
        self.cancelled = False
        self._complete = False
        self._buffer = b''
        self._received = 0
        self._result = None
        self._error_code = ''
        self._logged_phases = set()
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(Path(__file__).absolute().parents[1]))
        self.process.setProgram(sys.executable)
        self.process.setArguments(['-B', '-m', 'app.index_receipts_v030_a33'])
        self.process.started.connect(self._started)
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.readyReadStandardError.connect(self._discard_stderr)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._process_error)
        self.process.stateChanged.connect(self._state_changed)
        layout = QVBoxLayout(self)
        layout.addWidget(plain('Leser bare lagret kvitteringshistorikk fra valgt Work. '
                               'Ingen verifisering av dokument- eller metadataindeks. '
                               'Avbryt stopper kun denne leseren.', self))
        self.activity = ActivityPanel(self); layout.addWidget(self.activity)
        self.activity.begin('receipts')
        row = QHBoxLayout()
        self.log_button = _button(self, row, 'Applogg', self.open_app_log)
        self.cancel_button = _button(self, row, 'Avbryt og lukk', self.reject)
        layout.addLayout(row)

    def _log(self,event,status,message=''):
        if self.trace is not None:
            self.trace.event(event,status,message)

    def _record_exception(self, exc):
        self._detail=describe_error(exception_fields(exc))
        if self.trace is not None:
            self.trace.event('exception','error',self._detail,diagnostics=exception_details(exc))

    def open_app_log(self):
        from .context_log_v030_a18 import open_app_log
        from .index_windows_v030_a17 import root
        window=root(self)
        open_app_log(window,window.api,parent=self,operation_id='INDEX_RECEIPTS',
                     run_id=self.trace.run_id if self.trace is not None else '')

    def start(self):
        if not self._complete:
            if self.cancelled:
                self._finish('cancelled')
            else:
                self._log('process_start','started','Starter lokal Python-leser')
                try:
                    self.process.start()
                except Exception as exc:
                    self._record_exception(exc)
                    self._stop_error('start')
                    if self.process.state()==QProcess.ProcessState.NotRunning:
                        self._finish('failed')

    @Slot()
    def _started(self):
        try:
            if self.trace is not None:
                self.trace.worker['process_id']=self.process.processId()
            self._log('process_started','started','Kvitteringsprosessen startet')
            if self.cancelled or self._error_code:
                self.process.kill()
                return
            if self.process.write(self.request) != len(self.request):
                self._detail='Forespørselen kunne ikke sendes'
                self._stop_error('protocol')
            self.process.closeWriteChannel()
        except Exception as exc:
            self._record_exception(exc)
            self._stop_error('protocol')

    @Slot()
    def _discard_stderr(self):
        # Bounded tail; only validated exception facts are shown/logged.
        self._stderr=(self._stderr+bytes(self.process.readAllStandardError()))[-8192:]

    @Slot()
    def _read(self):
        try:
            chunk = bytes(self.process.readAllStandardOutput())
            if self.cancelled or self._error_code or self._complete:
                return
            self._received += len(chunk)
            if self._received > MAX_WIRE:
                self._detail='Svar oversteg maksimal størrelse'
                self._stop_error('protocol'); return
            self._buffer += chunk
            while b'\n' in self._buffer:
                raw, self._buffer = self._buffer.split(b'\n', 1)
                message = json.loads(raw)
                if type(message) is not dict: raise ValueError()
                kind = message.get('type')
                if kind == 'progress' and self._result is None and type(message.get('message')) is str:
                    first=self.activity.record.signals==0
                    self.activity.update_message(message['message'])
                    if self.trace is not None:
                        self.trace.phase=self.activity.record.phase
                        # First entry to each phase is durable. Repeated
                        # scan/read cycles are measured by Activity, not
                        # emitted as thousands of local log rows.
                        if self.trace.phase not in self._logged_phases:
                            self._logged_phases.add(self.trace.phase)
                            self.trace.worker['activity']=self.activity.record.snapshot()
                            self._log('phase_started','started','Første signal i fasen')
                    if first:
                        self._log('first_signal','started','Første signal fra kvitteringsleseren')
                elif kind == 'result' and self._result is None and type(message.get('history')) is dict:
                    result = message['history']
                    if not isinstance(result.get('receipts'), list) or not isinstance(result.get('issues'), dict):
                        raise ValueError()
                    self._result = result
                elif kind == 'error' and message.get('code') in ERRORS:
                    self._error_code = message['code']
                    phase=message.get('phase')
                    if isinstance(phase,str) and phase in PHASES and self.trace is not None:
                        self.trace.phase=phase
                    self._detail=describe_error(message)
                    if self.trace is not None and isinstance(message.get('diagnostics'),dict):
                        self.trace.worker['runtime']=message.get('runtime',{})
                        self.trace.event('exception','error',self._detail,diagnostics=message['diagnostics'])
                else:
                    raise ValueError()
        except Exception as exc:
            self._record_exception(exc)
            self._stop_error('protocol')

    def _stop_error(self, code):
        self._error_code = code
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def _state_changed(self,state):
        # FailedToStart does not promise a finished signal. Defer completion
        # until Qt has actually transitioned to NotRunning.
        if state==QProcess.ProcessState.NotRunning and self._failed_start:
            QTimer.singleShot(0,self,self._finish_failed_start)

    def _finish_failed_start(self):
        if self._failed_start and self.process.state()==QProcess.ProcessState.NotRunning:
            self._finish('cancelled' if self.cancelled else 'failed')

    def _process_error(self, error):
        name=getattr(error,'name','QProcessError')
        self._log('process_error','cancelled' if self.cancelled else 'error',name)
        if error == QProcess.ProcessError.FailedToStart:
            self._failed_start=True
            self._error_code = 'start'
            self._detail = name+': '+self.process.errorString()[:350]
            self._finish_failed_start()
        elif not self.cancelled:
            if not self._detail:
                self._detail=name
            self._stop_error(self._error_code or 'process')
            # Crashed processes subsequently emit finished; do not release
            # an operation reservation from a running-process error signal.

    def _finished(self, exit_code, exit_status):
        try:
            self._read()
            self._discard_stderr()
            if self.cancelled:
                self.history = None
                self._finish('cancelled')
            elif self._error_code or exit_code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
                self._error_code = self._error_code or 'process'
                details = [self._detail, f'Exitkode {exit_code}', stderr_detail(self._stderr)]
                self._detail='; '.join(x for x in details if x)
                self._finish('failed')
            elif self._result is None or self._buffer:
                self._error_code = 'protocol'
                self._detail='Prosessen returnerte ikke en komplett kvitteringshistorikk'
                self._finish('failed')
            else:
                self.history = self._result
                self._finish('finished')
        except Exception as exc:
            self._error_code='process'
            self._record_exception(exc)
            self._finish('failed')

    def _finish(self, outcome):
        if self._complete: return
        # No dialog can report completion while the reader is still alive.
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self._complete = True
        try:
            self.activity.finish(outcome)
        except Exception as exc:
            outcome='failed'; self.history=None
            self._error_code='process'
            self._record_exception(exc)
        self.error = ERRORS.get(self._error_code, ERRORS['process']) if outcome == 'failed' else ''
        if self.error:
            phase=self.trace.phase if self.trace is not None else self.activity.record.phase
            phase=PHASES.get(phase,phase)
            self.error += ' Fase: '+phase+'.'+(' '+self._detail if self._detail else '')
        if self.trace is not None:
            self.trace.worker['activity']=self.activity.record.snapshot()
        self._log('process_finished',outcome,self.error or 'Leser avsluttet')
        if outcome == 'finished': super().accept()
        else: super().reject()

    def reject(self):
        if self._complete:
            super().reject(); return
        self.cancelled = True
        self._log('cancel_requested','started','Avbryt kun skrivebeskyttet leser')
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


def read_dialog(parent, selection, *, trace=None):
    if not allowed(parent):
        bring_forward(active(parent)); return None, 'Et annet undervindu eier indeksoperasjonen. Lukk dette først.'
    dialog = ReceiptReadDialog(parent, selection, trace=trace)
    try:
        wait_dialog(dialog, started=dialog.start, cleanup=dialog.drain)
        if dialog.history is None and not dialog.error and not dialog.cancelled:
            return None, 'Kvitteringsdialogen ble lukket uten resultat eller bekreftet avbrudd.'
        return dialog.history, dialog.error
    finally:
        dialog.deleteLater()
