"""Explicit receipt evidence workflow; background hashing and cancellation."""
def open_evidence(parent, request):
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtWidgets import (QDialog, QFormLayout, QLineEdit, QComboBox, QLabel,
        QPushButton, QFileDialog, QMessageBox, QHBoxLayout)
    from app.ingest_evidence_v030_a26 import context, append, KINDS
    from app.identity_provider import LocalUserProfileIdentityProvider

    if parent.window.api.running or getattr(parent.window,'_worker',None) is not None:
        QMessageBox.warning(parent,'Mottak','Avslutt pågående kjøring først.')
        return
    try:
        receipt, ledger, _, _ = context(request)
    except (OSError, ValueError, KeyError) as exc:
        QMessageBox.warning(parent,'Mottak',str(exc))
        return

    class Worker(QThread):
        result = Signal(object)
        def run(self):
            try:
                record = append(request, self.file, actor=self.actor,
                                cancelled=self.isInterruptionRequested, **self.options)
                self.result.emit((True,record))
            except Exception as exc:
                self.result.emit((False,str(exc)))

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setWindowTitle('Mottak – dokumenter tidligere arbeid / sjekksum')
            self.worker=None
            layout=QFormLayout(self)
            layout.addRow(QLabel(str(receipt)))
            self.mode=QComboBox()
            self.mode.addItem('Sammenlign ekstern SHA-256','checksum')
            for key, label in KINDS.items():
                self.mode.addItem('Registrer tidligere '+label.lower(),key)
            layout.addRow('Handling',self.mode)
            self.file=QLineEdit()
            choose=QPushButton('Velg fil…')
            choose.clicked.connect(self.choose)
            row=QHBoxLayout();row.addWidget(self.file);row.addWidget(choose)
            layout.addRow('Mottaksfil / dokumentasjon',row)
            self.sha=QLineEdit();layout.addRow('Forventet SHA-256',self.sha)
            self.date=QLineEdit();self.date.setPlaceholderText('YYYY-MM-DDTtt:mm:ss+01:00')
            layout.addRow('Utført tidspunkt (med tidssone)',self.date)
            self.engine=QLineEdit();layout.addRow('Verktøy / utførende',self.engine)
            self.outcome=QComboBox()
            for label,key in [('Ukjent','unknown'),('Oppgitt OK','reported_ok'),('Oppgitt feil','reported_error')]:
                self.outcome.addItem(label,key)
            layout.addRow('Eksternt oppgitt resultat',self.outcome)
            self.note=QLineEdit();layout.addRow('Grunnlag (ingen passord)',self.note)
            self.status=QLabel('Ingen antivirus, utpakking eller dekryptering kjøres her. Karantene frigjøres ikke.')
            self.status.setWordWrap(True);layout.addRow(self.status)
            self.start=QPushButton('Utfør / registrer')
            self.cancel=QPushButton('Lukk')
            self.start.clicked.connect(self.begin);self.cancel.clicked.connect(self.stop)
            row=QHBoxLayout();row.addWidget(self.start);row.addWidget(self.cancel)
            layout.addRow(row)
            self.fields=(self.mode,self.file,choose,self.sha,self.date,self.engine,self.outcome,self.note)
            self.mode.currentIndexChanged.connect(self.mode_changed)
            self.mode_changed()
        def mode_changed(self):
            checksum=self.mode.currentData()=='checksum'
            self.sha.setEnabled(checksum)
            for item in (self.date,self.engine,self.outcome,self.note):
                item.setEnabled(not checksum)
        def choose(self):
            path,_=QFileDialog.getOpenFileName(self,'Velg mottaksfil',str(receipt))
            if path:self.file.setText(path)
        def begin(self):
            if self.worker is not None:return
            mode=self.mode.currentData()
            options={'expected':self.sha.text()} if mode=='checksum' else dict(
                operation=mode,performed_at=self.date.text().strip(),engine=self.engine.text(),
                outcome=self.outcome.currentData(),note=self.note.text())
            self.worker=Worker(self)
            self.worker.file=self.file.text();self.worker.options=options
            self.worker.actor=LocalUserProfileIdentityProvider().current_identity()
            self.worker.result.connect(self.done)
            self.worker.finished.connect(self.finished)
            for widget in self.fields:widget.setEnabled(False)
            self.start.setEnabled(False);self.cancel.setText('Avbryt')
            self.status.setText('Leser fil og kontrollerer mottakets identitet…')
            self.worker.start()
        def done(self,result):
            ok,value=result
            self.status.setText((value['message']+'\nLogg: '+str(ledger)) if ok else
                                'Ikke bekreftet: '+value+'\nKontroller loggen før nytt forsøk.')
        def finished(self):
            self.worker.deleteLater();self.worker=None
            self.start.setEnabled(True);self.cancel.setText('Lukk')
            for widget in self.fields:widget.setEnabled(True)
            self.mode_changed()
        def stop(self):
            if self.worker is not None:
                self.worker.requestInterruption()
                self.status.setText('Avbrudd forespurt…')
            else:self.accept()
        def reject(self):
            if self.worker is not None:self.stop()
            else:super().reject()
        def closeEvent(self,event):
            if self.worker is not None:self.stop();event.ignore()
            else:super().closeEvent(event)
    Dialog().exec()
