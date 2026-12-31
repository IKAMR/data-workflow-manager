"""Common EPP package workspace, independent or explicitly selected-job seeded."""
from __future__ import annotations

import threading
from pathlib import Path, PurePosixPath

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea,
    QVBoxLayout, QWidget, QSplitter, QTreeWidget, QTreeWidgetItem,
    QInputDialog, QListWidget, QListWidgetItem, QDialogButtonBox,
)

from app.user_profile import load_user_profile
from noark5_workflow.operations.dias_mets import read_meta_from_mets
from noark5_workflow.operations.dias_package import create_standalone_package
from noark5_workflow.operations.dias_epp import inspect_external_package
from noark5_workflow.operations.dias_plan import PackagePlan, GENERATED, REPO, swm_suggestions, siard_period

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

    def __init__(self, plan, output, meta, settings, parent, external=None):
        super().__init__(parent)
        self.plan = plan.clone()
        self.output, self.meta, self.settings = output, dict(meta), dict(settings)
        self.external = external
        self.stop_requested = threading.Event()
        self.result = None
        self.failure = ""

    def run(self):
        try:
            if self.external:
                v = inspect_external_package(self.external, progress=self.progress_changed.emit,
                                             cancelled=self.stop_requested.is_set)
                self.result = {"aic_path": self.external, "verification": v}
            else:
                self.result = create_standalone_package(
                    None, self.output, self.meta, plan=self.plan, settings=self.settings,
                    progress=self.progress_changed.emit, log=self.phase.emit,
                    cancelled=self.stop_requested.is_set)
        except Exception as exc:
            self.failure = str(exc)


class DiasPackageDialog(QDialog):
    def __init__(self, parent, *, job=None, report=None):
        super().__init__(parent)
        self.setWindowTitle("DIAS SIP/AIC til KDRS / EPP")
        self.resize(1280, 850)
        self.setMinimumSize(720, 480)
        self.worker = None
        self.plan = PackagePlan()
        self.fields = {}
        self.issue_map = {}
        layout = QVBoxLayout(self)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.body = QWidget(self)
        body = QVBoxLayout(self.body)
        body.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        for label, func in (("Importer SIP-rot …", self._sip), ("Foreslå SWM-filer …", self._swm),
                            ("Åpne utkast …", self._open_draft), ("Lagre nytt utkast …", self._save_draft),
                            ("Kontroller ekstern AIC …", self._external)):
            self._button(bar, label, func)
        bar.addStretch()
        body.addLayout(bar)
        split = QSplitter(Qt.Orientation.Horizontal, self.body)
        body.addWidget(split, 1)
        left = QScrollArea()
        left.setWidgetResizable(True)
        form_body = QWidget()
        form = QFormLayout(form_body)
        left.setWidget(form_body)
        split.addWidget(left)
        import_button = QPushButton("Importer 16 pakkefelt fra info.xml / METS …")
        import_button.clicked.connect(self._import)
        form.addRow(import_button)
        for key, title in _FIELDS:
            edit = QLineEdit()
            self.fields[key] = edit
            form.addRow(title + " *", edit)
        period = QPushButton("Foreslå periode fra valgt SIARD-fil …")
        period.clicked.connect(self._period)
        form.addRow(period)
        self.output = QLineEdit()
        out_row = QHBoxLayout()
        out_row.addWidget(self.output, 1)
        self._button(out_row, "Velg …", self._output)
        form.addRow("Utdatamappe *", out_row)
        right = QWidget()
        pane = QVBoxLayout(right)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Innhold i TAR", "Opphav / status", "Byte"])
        self.tree.setColumnWidth(0, 300)
        self.tree.setColumnWidth(1, 155)
        self.tree.itemExpanded.connect(self._expand)
        self.tree.currentItemChanged.connect(self._selection)
        pane.addWidget(self.tree, 1)
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        pane.addWidget(self.detail)
        actions = QHBoxLayout()
        for label, func in (("Legg til filer …", self._files), ("Legg til mappe …", self._folder),
                            ("Ny mappe …", self._mkdir), ("Fjern", self._remove)):
            self._button(actions, label, func)
        pane.addLayout(actions)
        actions = QHBoxLayout()
        for label, func in (("Flytt / gi nytt navn …", self._move), ("Kontroller kilder", self._refresh),
                            ("Godta endret kildefil …", self._accept_change)):
            self._button(actions, label, func)
        pane.addLayout(actions)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        pane.addWidget(self.summary)
        split.addWidget(right)
        split.setSizes([520, 740])
        layout.addWidget(self.body, 1)
        self.status = QLabel("Velg innhold, metadata og utdatamappe.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        layout.addWidget(self.progress)
        self.result_text = QPlainTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(110)
        layout.addWidget(self.result_text)
        buttons = QHBoxLayout()
        self.start_button = self._button(buttons, "Opprett og verifiser SIP/AIC", self._start)
        self.stop_button = self._button(buttons, "Be om avbrudd", self._request_stop)
        self.stop_button.setEnabled(False)
        buttons.addStretch()
        self.close_button = self._button(buttons, "Lukk", self.reject)
        layout.addLayout(buttons)
        self._rebuild()
        if job is not None:
            self._seed_job(job, report)

    def _button(self, layout, label, func):
        b = QPushButton(label)
        b.clicked.connect(func)
        layout.addWidget(b)
        return b

    def _warn(self, exc):
        QMessageBox.warning(self, "DIAS-pakkeplan", str(exc))

    def _attempt(self, func):
        try:
            func()
            self.issue_map = {k: v for k, v in self.issue_map.items() if k in self.plan.entries}
            self._rebuild()
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            self._warn(exc)

    def _seed_job(self, job, report):
        self.plan.binding = f"{job.job_id} – {job.name} (UID: {getattr(job, 'job_uid', '') or 'ukjent'})"
        self.fields["label"].setText(job.name)
        self.fields["archivist_type"].setText("NOARK-5")
        for attr in ("source_root", "source_extraction", "work_root", "work_content",
                     "work_operations", "effective_work_operations"):
            path = getattr(job, attr, None)
            if path:
                self.plan.guards.add(str(Path(path).absolute()))
        roots = list(dict.fromkeys(str(p) for p in (getattr(job, 'work_content', None),
                      getattr(job, 'source_extraction', None), getattr(job, 'source_root', None)) if p))
        if roots:
            root, ok = QInputDialog.getItem(self, "Velg arkivversjon",
                "Velg eksplisitt content fra jobben (kilde eller arbeidskopi):", roots, 0, False)
            if ok:
                def select_source():
                    from noark5_workflow.sources.noark5_extraction import Noark5Extraction
                    chosen = Path(root)
                    detected = Noark5Extraction.detect(chosen)
                    structure = detected.metadata_files.get("arkivstruktur")
                    if structure and structure.parent != chosen.resolve():
                        if QMessageBox.question(self, "Noark 5 – uttrekksrot",
                            f"Bruk den identifiserte uttrekksroten?\n{structure.parent}",
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                            return
                        chosen = structure.parent
                    elif not structure:
                        if QMessageBox.question(self, "Uttrekksrot ikke identifisert",
                            "Ingen arkivstruktur.xml funnet. Bruke valgt mappe likevel?",
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                            return
                    self.plan.add_folder(chosen, "content", contents=True, origin="Valgt jobb")
                self._attempt(select_source)
        work = getattr(job, "effective_work_operations", None)
        suggestions = []
        if work:
            work = Path(work)
            self.plan.guards.add(str(work.absolute()))
            if report:
                p = Path(report)
                if p.is_file() and p.resolve().is_relative_to(work.resolve()):
                    suggestions.append((p, REPO + "/validation/" + p.name))
            # Offer report outputs and logs, never silently include a multi-job log.
            for base, dest in ((work / "report", REPO + "/report"),
                               (work / "wf" / "logs", REPO + "/logs")):
                if base.is_dir() and not base.is_symlink():
                    from noark5_workflow.operations.dias_plan import checked_path
                    try:
                        checked_path(base, directory=True)
                        for p in sorted(base.rglob("*")):
                            if p.is_file() and not p.is_symlink():
                                checked_path(p)
                                suggestions.append((p, dest + "/" + p.relative_to(base).as_posix()))
                    except (OSError, ValueError) as exc:
                        self._warn(exc)
        if suggestions:
            self._suggest(suggestions, "Velg dokumentasjon fra jobben",
                "Kontroller rapportversjon og loggomfang. Felles flerjobblogger kan inneholde andre kommuner. "
                "Ingen fil velges automatisk; inkluder bare dokumentasjon for denne arkivversjonen.")
        self._rebuild()

    def _rebuild(self):
        self.note.setText("DIAS SIP/AIC – EPP oppretter AIP-0 ved ingest. "
            + (f"Pakkegrunnlag fra eksplisitt valgt jobb: {self.plan.binding}." if self.plan.binding else
               "Selvstendig pakke; ingen automatisk kobling til aktiv kontrolljobb.")
            + " Kildene og jobblisten endres ikke.")
        self.tree.clear()
        self.detail.clear()
        self._children = {}
        for p in (*self.plan.entries, *GENERATED):
            parent = str(PurePosixPath(p).parent)
            self._children.setdefault(parent, []).append(p)
        for parent, paths in self._children.items():
            paths.sort(key=lambda p: (not (p in self.plan.entries and self.plan.entries[p].directory), p.casefold()))
        for p in self._children.get(".", []):
            item = self._item(p)
            self.tree.addTopLevelItem(item)
            if p in self.plan.entries and self.plan.entries[p].directory:
                item.setExpanded(True)
        count = sum(not e.directory for e in self.plan.entries.values())
        size = sum(e.stamp[0] for e in self.plan.entries.values() if e.stamp)
        self.summary.setText(f"{count} valgte filer · {size:,} byte · {len(self.issue_map)} kilder med avvik. "
            "Fem genererte TAR-filer kommer i tillegg. Ytre AIC: info.xml, IP/log.xml, content/IP.tar. "
            "Oppdater kontrollerer valgt grunnlag; nye filer må importeres eksplisitt.")

    def _item(self, p):
        e = self.plan.entries.get(p)
        item = QTreeWidgetItem([PurePosixPath(p).name + ("/" if e and e.directory else ""),
            (self.issue_map.get(p) or e.origin) if e else "Genereres / låst",
            str(e.stamp[0]) if e and e.stamp else ""])
        item.setData(0, Qt.ItemDataRole.UserRole, p)
        if self._children.get(p):
            item.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
        if e and e.source:
            item.setToolTip(0, e.source)
        return item

    def _expand(self, item):
        if not item.childCount():
            p = item.data(0, Qt.ItemDataRole.UserRole)
            for child in self._children.get(p, ()):
                item.addChild(self._item(child))

    def _selection(self, item, previous):
        p = item.data(0, Qt.ItemDataRole.UserRole) if item else ""
        e = self.plan.entries.get(p)
        self.detail.setText(p + (f" ← {e.source}" if e and e.source else ""))

    def _selected(self):
        item = self.tree.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def _dest(self):
        p = self._selected()
        if not p:
            raise ValueError("Velg målmappe i pakkestrukturen.")
        e = self.plan.entries.get(p)
        if not e or not e.directory:
            raise ValueError("Velg en mappe, ikke en fil eller generert metadata.")
        return p

    def _sip(self):
        path = QFileDialog.getExistingDirectory(self, "Velg upakket SIP-rot")
        if path:
            self._attempt(lambda: self.plan.import_sip(path))

    def _files(self):
        def add():
            dest = self._dest()
            paths, _ = QFileDialog.getOpenFileNames(self, "Velg kildefiler")
            candidate = self.plan.clone()
            candidate.add_files([(path, dest + "/" + Path(path).name) for path in paths])
            self.plan = candidate
        self._attempt(add)

    def _folder(self):
        def add():
            dest = self._dest()
            path = QFileDialog.getExistingDirectory(self, "Velg kildemappe")
            if not path:
                return
            choice, ok = QInputDialog.getItem(self, "Importer mappe", "Legg inn:",
                ["Mappen som undermappe", "Innholdet direkte i valgt mappe"], 0, False)
            if ok:
                self.plan.add_folder(path, dest, contents=choice.startswith("Innholdet"))
        self._attempt(add)

    def _mkdir(self):
        def add():
            dest = self._dest()
            name, ok = QInputDialog.getText(self, "Ny virtuell mappe", "Mappenavn")
            if ok and name:
                self.plan.mkdir(dest + "/" + name)
        self._attempt(add)

    def _remove(self):
        def remove():
            p = self._selected()
            if p and QMessageBox.question(self, "Fjern fra pakkeplan", p + "\nIngen kildefiler slettes.") == QMessageBox.StandardButton.Yes:
                self.plan.remove(p)
        self._attempt(remove)

    def _move(self):
        def move():
            p = self._selected()
            if not p:
                return
            new, ok = QInputDialog.getText(self, "Endre pakkesti",
                "Ny relativ sti. Kontroller interne referanser (SIARD LOB, ADDML, Noark).", text=p)
            if ok:
                self.plan.move(p, new)
        self._attempt(move)

    def _refresh(self):
        self.issue_map = self.plan.issues()
        self._rebuild()
        self.status.setText("Valgte filreferanser kontrollert. Nye filer legges ikke til automatisk.")

    def _accept_change(self):
        def accept():
            p = self._selected()
            if p and QMessageBox.question(self, "Godta ny filversjon",
                "Godta nåværende fil på disk som nytt grunnlag? " + p) == QMessageBox.StandardButton.Yes:
                self.plan.accept_current(p)
                self.issue_map.pop(p, None)
        self._attempt(accept)

    def _suggest(self, candidates, title, caution):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(920, 550)
        layout = QVBoxLayout(dialog)
        label = QLabel(caution)
        label.setWordWrap(True)
        layout.addWidget(label)
        listing = QListWidget()
        layout.addWidget(listing)
        for p, dest in candidates:
            item = QListWidgetItem(f"{p.name} → {dest}")
            item.setToolTip(str(p))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            listing.addItem(item)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            def add():
                candidate = self.plan.clone()
                candidate.add_files([(p, dest) for i, (p, dest) in enumerate(candidates)
                                     if listing.item(i).checkState() == Qt.CheckState.Checked],
                                    origin="Valgt forslag")
                self.plan = candidate
            self._attempt(add)

    def _swm(self):
        p = QFileDialog.getExistingDirectory(self, "Velg SWM arbeids-/resultatmappe")
        if p:
            try:
                self._suggest(swm_suggestions(p), "SWM – velg filer",
                    "Velg original og/eller arkivversjon, riktig kjøring og dokumentasjon. "
                    "Tekstfiler er kun forslag. Behandlings-PREMIS beholdes uendret; "
                    "kontroller sjekksummer, snapshot, og nødvendige eksterne LOB-mapper.")
            except (OSError, ValueError) as exc:
                self._warn(exc)

    def _period(self):
        p = self._selected()
        e = self.plan.entries.get(p)
        if not e or not e.source.lower().endswith(".siard"):
            self._warn("Velg en SIARD-fil i treet først.")
            return
        try:
            period = siard_period(e.source)
            if not period:
                raise ValueError("Ingen entydig periode i SIARD-header.")
            old = " – ".join(self.fields[k].text() for k in ("period_start", "period_end"))
            if QMessageBox.question(self, "SIARD-periode",
                f"Nåværende: {old}\nSIARD: {' – '.join(period)}\nErstatt periodedatoene? Pakketittel endres ikke.") == QMessageBox.StandardButton.Yes:
                for k, v in zip(("period_start", "period_end"), period):
                    self.fields[k].setText(v)
        except Exception as exc:
            self._warn(exc)

    def _output(self):
        p = QFileDialog.getExistingDirectory(self, "Velg utdatamappe", self.output.text())
        if p:
            self.output.setText(p)

    def _meta(self):
        return {k: v.text().strip() for k, v in self.fields.items()}

    def _import(self):
        p, _ = QFileDialog.getOpenFileName(self, "Velg METS XML", "", "XML (*.xml)")
        if p:
            try:
                values = read_meta_from_mets(p)
                count = sum(bool(values.get(k)) for k in self.fields)
                if QMessageBox.question(self, "Importer metadata",
                    f"Fant {count}/16 felt. Erstatt pakkefeltene? Kilde-XML og 47-feltmodellen endres ikke.") == QMessageBox.StandardButton.Yes:
                    for k, field in self.fields.items():
                        field.setText(str(values.get(k, "")))
            except (OSError, ValueError) as exc:
                self._warn(exc)

    def _save_draft(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lagre nytt lokalt utkast", "", "DWM pakkeplan (*.diasplan.json)")
        if p:
            self._attempt(lambda: self.plan.save(p, self._meta(), self.output.text()))

    def _open_draft(self):
        p, _ = QFileDialog.getOpenFileName(self, "Åpne pakkeutkast", "", "DWM pakkeplan (*.diasplan.json);;JSON (*.json)")
        if p:
            if QMessageBox.question(self, "Åpne utkast", "Erstatt gjeldende pakkeplan i vinduet?") != QMessageBox.StandardButton.Yes:
                return
            try:
                plan, meta, output = PackagePlan.load(p)
                self.plan = plan
                for k, field in self.fields.items():
                    field.setText(str(meta.get(k, "")))
                self.output.setText(output)
                self._refresh()
            except (OSError, ValueError, TypeError, KeyError) as exc:
                self._warn(exc)

    def _start(self):
        if self.worker:
            return
        meta, output = self._meta(), self.output.text().strip()
        if any(not v for v in meta.values()) or not output:
            self._warn("Fyll alle 16 pakkefelt og velg utdatamappe.")
            return
        try:
            user = load_user_profile()
            if user is None or not user.registration_complete:
                raise ValueError("Komplett lokal DWM-brukerprofil kreves.")
        except (OSError, ValueError) as exc:
            self._warn(exc)
            return
        if QMessageBox.question(self, "Bekreft pakking",
            f"{meta['label']}\nMål: {output}\nUtførende: {user.username}\n"
            "Bekreft at valgt arkivversjon og dokumentasjon er korrekt. "
            "Lokal verifikasjon er ikke faglig godkjenning eller EPP-ingest.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self._launch(_PackageThread(self.plan, output, meta, {"_current_user_identity": user.log_identity()}, self))

    def _external(self):
        p = QFileDialog.getExistingDirectory(self, "Velg ekstern AIC-UUID-mappe")
        if p:
            self._launch(_PackageThread(self.plan, "", {}, {}, self, external=p))

    def _launch(self, worker):
        self.result_text.clear()
        self.progress.setValue(0)
        self.body.setEnabled(False)
        self.start_button.setEnabled(False)
        self.close_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.worker = worker
        worker.progress_changed.connect(self._progress)
        worker.phase.connect(self.status.setText)
        worker.finished.connect(self._finished)
        worker.start()

    def _progress(self, fraction, message):
        self.progress.setValue(round(fraction * 1000))
        self.status.setText(message)

    def _request_stop(self):
        if self.worker is not None:
            self.worker.stop_requested.set()
            self.stop_button.setEnabled(False)
            self.status.setText("Avbrudd forespurt …")

    def _finished(self):
        worker = self.worker
        if worker is None:
            return
        if worker.result is not None:
            data = worker.result
            v = data["verification"]
            self.status.setText(("Ekstern referansekontroll ferdig" if worker.external else "SIP/AIC ferdig – lokalt verifisert") +
                                ". EPP-ingest er ikke kontrollert.")
            self.result_text.setPlainText(f"{data['aic_path']}\nIP: {v['ip_uuid']}\n"
                f"TAR: {v['tar_files']} · METS: {v['mets_files']} · PREMIS: {v['premis_files']}\n"
                f"SHA-256: {v['tar_sha256']}\n" + "\n".join(v.get("profile_warnings", [])))
        else:
            self.status.setText("Kontroll/pakking ikke fullført. Ingen ny pakke publisert.")
            self.result_text.setPlainText(worker.failure or "Avsluttet uten resultat.")
        self.worker = None
        worker.deleteLater()
        self.body.setEnabled(True)
        self.start_button.setEnabled(True)
        self.close_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def reject(self):
        if self.worker is None:
            super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            event.ignore()
        else:
            super().closeEvent(event)


def open_package_dialog(parent, *, job=None, report=None):
    dialog = DiasPackageDialog(parent, job=job, report=report)
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()
