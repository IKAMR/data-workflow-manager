"""Independent EPP package dialog; no implicit active-job/Work association."""
from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from app.user_profile import load_user_profile
from noark5_workflow.operations.dias_mets import read_meta_from_mets
from noark5_workflow.operations.dias_package import create_standalone_package

_FIELDS = (
    ("label", "Pakketittel"), ("system", "Kildesystem"),
    ("system_version", "Systemversjon"), ("submission_agreement", "Avleveringsavtale"),
    ("archivist_type", "Uttrekks-/arkivtype"),
    ("period_start", "Periodestart (ÅÅÅÅ-MM-DD)"), ("period_end", "Periodeslutt (ÅÅÅÅ-MM-DD)"),
    ("owner_org", "Arkiveier"), ("archivist_org", "Arkivansvarlig organisasjon / ARCHIVIST"),
    ("submitter_org", "Overførende organisasjon"), ("submitter_person", "Overfører (person)"),
    ("producer_org", "Produsent (organisasjon)"), ("producer_person", "Produsent (person)"),
    ("producer_software", "Uttrekkssystem / programvare"), ("creator", "Arkivskaper / CREATOR"),
    ("preserver", "Bevaringsansvarlig / depot"),
)


class _PackageThread(QThread):
    progress_changed = Signal(float, str)
    phase = Signal(str)

    def __init__(self, paths, meta, settings, parent):
        super().__init__(parent)
        self.paths = dict(paths)
        self.meta = dict(meta)
        self.settings = dict(settings)
        self.stop_requested = threading.Event()
        self.result = None
        self.failure = ""

    def run(self):
        try:
            self.result = create_standalone_package(
                self.paths["content"], self.paths["output"], self.meta,
                administrative_root=self.paths["administrative"] or None,
                descriptive_root=self.paths["descriptive"] or None,
                settings=self.settings, progress=self.progress_changed.emit,
                log=self.phase.emit, cancelled=self.stop_requested.is_set,
            )
        except Exception as exc:
            self.failure = str(exc)


class DiasPackageDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Ny selvstendig DIAS-pakke – KDRS / EPP")
        self.resize(940, 790)
        self.setMinimumSize(640, 480)
        self.worker = None
        self.paths = {}
        self.fields = {}
        layout = QVBoxLayout(self)
        note = QLabel("DIAS SIP/AIC for innsjekking i EPP som AIP-0. "
                      "Velg eksplisitte mapper og metadata. Aktiv DWM-jobb og Work endres ikke. "
                      "Lokal verifikasjon er ikke et vellykket EPP-ingest.")
        note.setWordWrap(True)
        layout.addWidget(note)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        self.form_body = QWidget(scroll)
        form = QFormLayout(self.form_body)
        scroll.setWidget(self.form_body)
        layout.addWidget(scroll, 1)
        root_button = QPushButton("Velg ferdig SIP-mappe (content og metadata) …", self.form_body)
        root_button.clicked.connect(self._select_sip_root)
        form.addRow(root_button)

        for key, label in (("content", "Arkivinnhold (content) *"),
                           ("administrative", "Administrativ metadata"),
                           ("descriptive", "Beskrivende metadata"),
                           ("output", "Utdatamappe *")):
            row = QWidget(self.form_body)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            entry = QLineEdit(row)
            entry.setPlaceholderText("Valgfri mappe" if key in ("administrative", "descriptive") else "Velg mappe")
            self.paths[key] = entry
            choose = QPushButton("Velg …", row)
            choose.clicked.connect(lambda _checked=False, k=key: self._choose(k))
            row_layout.addWidget(entry, 1)
            row_layout.addWidget(choose)
            form.addRow(label, row)

        import_button = QPushButton("Importer 16 pakkefelt fra info.xml / METS …", self.form_body)
        import_button.clicked.connect(self._import)
        form.addRow(import_button)
        import_note = QLabel("Import fyller kun ET-Producer-feltene i denne pakken. "
                             "DWM sin komplette metadatamodell og den opprinnelige XML-filen endres ikke.")
        import_note.setWordWrap(True)
        form.addRow(import_note)
        for key, title in _FIELDS:
            entry = QLineEdit(self.form_body)
            if key == "archivist_type":
                entry.setPlaceholderText("SIARD, NOARK-5, NOARK-4, ADDML, JSON, CSV, generelt …")
            self.fields[key] = entry
            form.addRow(title + " *", entry)

        self.status = QLabel("Velg mapper og pakkemetadata.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 1000)
        layout.addWidget(self.progress)
        self.result_text = QPlainTextEdit(self)
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(125)
        layout.addWidget(self.result_text)
        buttons = QHBoxLayout()
        self.start_button = QPushButton("Opprett og verifiser SIP/AIC", self)
        self.start_button.clicked.connect(self._start)
        self.stop_button = QPushButton("Be om avbrudd", self)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._request_stop)
        self.close_button = QPushButton("Lukk", self)
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.start_button)
        buttons.addWidget(self.stop_button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)

    def _choose(self, key):
        chosen = QFileDialog.getExistingDirectory(self, "Velg mappe", self.paths[key].text())
        if chosen:
            self.paths[key].setText(chosen)

    def _select_sip_root(self):
        chosen = QFileDialog.getExistingDirectory(self, "Velg ferdig upakket SIP-mappe")
        if not chosen:
            return
        root = Path(chosen)
        if not (root / "content").is_dir():
            QMessageBox.warning(self, "Velg SIP-mappe", "Mappen må inneholde en content-mappe.")
            return
        for field, dirname in (("content", "content"), ("administrative", "administrative_metadata"),
                               ("descriptive", "descriptive_metadata")):
            child = root / dirname
            self.paths[field].setText(str(child) if child.is_dir() else "")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, "Velg METS XML", "", "XML (*.xml);;Alle filer (*)")
        if not path:
            return
        try:
            values = read_meta_from_mets(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "METS-import", str(exc))
            return
        count = sum(bool(values.get(k)) for k in self.fields)
        answer = QMessageBox.question(self, "Importer metadata",
                                      f"Fant {count} av 16 felt. Erstatt pakkefeltene med importerte verdier? "
                                      "Felt som mangler i XML blir tomme.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        for k, field in self.fields.items():
            field.setText(str(values.get(k, "")))
        self.status.setText(f"Importert {count} av 16 felt. Kontroller verdiene før pakking.")

    def _start(self):
        if self.worker is not None:
            return
        paths = {k: v.text().strip() for k, v in self.paths.items()}
        meta = {k: v.text().strip() for k, v in self.fields.items()}
        missing = [title for key, title in _FIELDS if not meta[key]]
        if missing or not paths["content"] or not paths["output"]:
            QMessageBox.warning(self, "Mangler pakkegrunnlag",
                                "Velg arkivinnhold, utdatamappe og fyll ut alle 16 felt.\n"
                                + "\n".join(missing))
            return
        try:
            user = load_user_profile()
            if user is None or not user.registration_complete:
                raise ValueError("Komplett lokal DWM-brukerprofil kreves.")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Brukerprofil", str(exc))
            return
        answer = QMessageBox.question(
            self, "Bekreft selvstendig pakkejobb",
            f"Arkivinnhold: {paths['content']}\nAdministrativ metadata: {paths['administrative'] or 'Ingen'}"
            f"\nBeskrivende metadata: {paths['descriptive'] or 'Ingen'}\nMål: {paths['output']}"
            f"\nPakketittel: {meta['label']}\nUtførende: {user.username}"
            "\n\nOpprett en ny SIP/AIC uten å endre aktiv jobb?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.result_text.clear()
        self.progress.setValue(0)
        self.form_body.setEnabled(False)
        self.start_button.setEnabled(False)
        self.close_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText("Forbereder pakke …")
        self.worker = _PackageThread(paths, meta, {"_current_user_identity": user.log_identity()}, self)
        self.worker.progress_changed.connect(self._progress)
        self.worker.phase.connect(self.status.setText)
        self.worker.finished.connect(self._finished)
        self.worker.start()

    def _progress(self, fraction, message):
        self.progress.setValue(round(fraction * 1000))
        self.status.setText(message)

    def _request_stop(self):
        if self.worker is not None:
            self.worker.stop_requested.set()
            self.stop_button.setEnabled(False)
            self.status.setText("Avbrudd forespurt. Avventer at arbeideren stopper …")

    def _finished(self):
        worker = self.worker
        if worker is None:
            return
        if worker.result is not None:
            data = worker.result
            v = data["verification"]
            self.status.setText("SIP/AIC ferdig – lokalt verifisert. EPP-ingest er ikke kontrollert.")
            self.result_text.setPlainText(
                f"{data['aic_path']}\nIP: {v['ip_uuid']}\n"
                f"TAR: {v['tar_files']} filer · METS: {v['mets_files']} · PREMIS: {v['premis_files']}\n"
                f"SHA-256: {v['tar_sha256']}")
        else:
            self.status.setText("Ingen ferdig pakke publisert.")
            self.result_text.setPlainText(worker.failure or "Pakking avsluttet uten resultat.")
        self.worker = None
        worker.deleteLater()
        self.form_body.setEnabled(True)
        self.start_button.setEnabled(True)
        self.close_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def reject(self):
        if self.worker is not None:
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            event.ignore()
            return
        super().closeEvent(event)


def open_package_dialog(parent):
    dialog = DiasPackageDialog(parent)
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()
