"""Common EPP package workspace, independent or explicitly selected-job seeded."""
from __future__ import annotations

import threading
from pathlib import Path, PurePosixPath

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea,
    QVBoxLayout, QWidget, QSplitter, QTreeWidget, QTreeWidgetItem,
    QInputDialog, QListWidget, QListWidgetItem, QDialogButtonBox, QAbstractItemView,
    QCheckBox,
)

from app.user_profile import load_user_profile
from noark5_workflow.operations.dias_mets import read_meta_from_mets
from noark5_workflow.operations.dias_package import create_standalone_package
from noark5_workflow.operations.dias_epp import inspect_external_package
from noark5_workflow.operations.dias_plan import PackagePlan, GENERATED, REPO, ROLES, fingerprint, swm_suggestions, siard_period
from noark5_workflow.operations.dias_evidence import evidence_suggestions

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


class _ImportTree(QTreeWidget):
    """OS file/folder drag-and-drop only; no implicit internal move."""
    paths_dropped = Signal(list, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDropIndicatorShown(False)

    @staticmethod
    def _paths(event):
        mime = event.mimeData()
        if not mime.hasUrls():
            return []
        urls = mime.urls()
        return [u.toLocalFile() for u in urls] if urls and all(u.isLocalFile() for u in urls) else []

    def dragEnterEvent(self, event):
        if self._paths(event):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        paths = self._paths(event)
        if not paths:
            event.ignore()
            return
        item = self.itemAt(event.position().toPoint())
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        self.paths_dropped.emit(paths, item)


class DiasPackageDialog(QDialog):
    def __init__(self, parent, *, job=None, report=None):
        super().__init__(parent)
        self.setWindowTitle("DIAS SIP/AIC til KDRS / EPP")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint
                            | Qt.WindowType.WindowSystemMenuHint | Qt.WindowType.WindowCloseButtonHint)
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
        for label, func in (("Importer SIP-rot …", self._sip), ("Importer hovedmapper …", self._roots),
                            ("Foreslå SWM-filer …", self._swm), ("DWM-historikk …", self._history)):
            self._button(bar, label, func)
        bar.addStretch()
        body.addLayout(bar)
        bar = QHBoxLayout()
        for label, func in (("Åpne utkast …", self._open_draft), ("Lagre nytt utkast …", self._save_draft),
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
        self.tree = _ImportTree()
        self.tree.paths_dropped.connect(self._drop_paths)
        self.tree.setToolTip("Dra filer og mapper hit fra Utforsker. DIAS-hovedmapper plasseres direkte; andre filer/mapper legges under valgt mål.")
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
        actions = QHBoxLayout()
        for label, func in (("Utvid alle", self._expand_all), ("Slå sammen alle", self.tree.collapseAll),
                            ("Rolle for valgt SIARD …", self._role)):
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

        selected = self._selected()
        expanded = set()
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        initial = not stack
        while stack:
            node = stack.pop()
            if node.isExpanded():
                expanded.add(node.data(0, Qt.ItemDataRole.UserRole))
            stack.extend(node.child(i) for i in range(node.childCount()))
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
            if initial and p in self.plan.entries and self.plan.entries[p].directory:
                expanded.add(p)
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        while stack:
            node = stack.pop()
            path = node.data(0, Qt.ItemDataRole.UserRole)
            if path in expanded or (selected and selected.startswith(path + "/")):
                self._expand(node)
                node.setExpanded(True)
                stack.extend(node.child(i) for i in range(node.childCount()))
            if path == selected:
                self.tree.setCurrentItem(node)
        count = sum(not e.directory for e in self.plan.entries.values())
        size = sum(e.stamp[0] for e in self.plan.entries.values() if e.stamp)
        self.summary.setText(f"{count} valgte filer · {size:,} byte · {len(self.issue_map)} kilder med avvik. "
            "Fem genererte TAR-filer kommer i tillegg. Ytre AIC: info.xml, IP/log.xml, content/IP.tar. "
            "Oppdater kontrollerer valgt grunnlag; nye filer må importeres eksplisitt.")

    def _item(self, p):
        e = self.plan.entries.get(p)
        item = QTreeWidgetItem([PurePosixPath(p).name + ("/" if e and e.directory else ""),
            (self.issue_map.get(p) or (e.origin + (" · " + e.role if e.role else ""))) if e else "Genereres / låst",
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
        self.detail.setText(p + (f" ← {e.source}" if e and e.source else "")
                            + (" · Rolle: " + e.role + " (valgt av bruker)" if e and e.role else ""))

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

    def _import_feedback(self, omitted):
        self.status.setText("Mappeutvalg importert i pakketre. Kildene er uendret."
                            + (" Utelatt fra ny pakke: " + ", ".join(omitted) if omitted else ""))

    def _skip_generated(self):
        return QMessageBox.question(self, "Import av upakket struktur",
            "DWM genererer egne METS/PREMIS/skjemaer og log.xml. "
            "Skal tidligere reserverte pakkefiler som ligger i hovedmappene utelates? "
            "Velg Nei for streng kollisjonskontroll. Originalene endres ikke.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    def _sip(self):
        path = QFileDialog.getExistingDirectory(self, "Velg upakket SIP-rot")
        if path:
            def add():
                try:
                    omitted = self.plan.import_sip(path)
                except ValueError as exc:
                    if "Reservert eller ugyldig pakkesti" not in str(exc) or not self._skip_generated():
                        raise
                    omitted = self.plan.import_sip(path, skip_generated=True)
                self._import_feedback(omitted)
            self._attempt(add)

    def _roots(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Importer DIAS-hovedmapper")
        dialog.resize(900, 300)
        layout = QVBoxLayout(dialog)
        label = QLabel("Velg én, to eller tre kildemapper. Innholdet, inkludert alle undermapper og tomme mapper, "
                       "plasseres direkte i tilsvarende DIAS-hovedmappe. Mapper kan ligge på forskjellige disker.")
        label.setWordWrap(True)
        layout.addWidget(label)
        form = QFormLayout()
        fields = {}
        for name in ("content", "administrative_metadata", "descriptive_metadata"):
            edit = QLineEdit()
            fields[name] = edit
            row = QHBoxLayout()
            row.addWidget(edit, 1)
            def choose(checked=False, field=edit, dest=name):
                p = QFileDialog.getExistingDirectory(dialog, "Velg kilde til " + dest, field.text())
                if p:
                    field.setText(p)
            self._button(row, "Velg …", choose)
            form.addRow(name + "/", row)
        layout.addLayout(form)
        skip = QCheckBox("Utelat reserverte tidligere pakke-metadata (DWM genererer nye)")
        layout.addWidget(skip)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            roots = {name: field.text().strip() for name, field in fields.items() if field.text().strip()}
            self._attempt(lambda: self._import_feedback(self.plan.import_roots(roots, skip_generated=skip.isChecked())))

    def _drop_paths(self, paths, item):
        if self.worker is not None:
            return
        # A file row means its containing directory; blank space uses current folder if explicit.
        if item is None:
            item = self.tree.currentItem()
        while item is not None:
            dest = item.data(0, Qt.ItemDataRole.UserRole)
            if dest in self.plan.entries and self.plan.entries[dest].directory:
                break
            item = item.parent()
        else:
            dest = None
        msg = ("Legg DIAS-hovedmapper direkte i riktig hovedmappe. "
               "En upakket SIP-rot importeres til de tre hovedmappene. "
               "Andre filer og mapper legges under " + (dest or "ingen valgt målmappe") + ".\n"
               "Kildene endres ikke. Fortsette?")
        if QMessageBox.question(self, "Importer fra Utforsker", msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self._attempt(lambda: self._import_feedback(self.plan.import_paths(paths, dest)))

    def _expand_all(self):
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            self._expand(item)
            item.setExpanded(True)
            stack.extend(item.child(i) for i in range(item.childCount()))

    def _role(self):
        def apply():
            p = self._selected()
            e = self.plan.entries.get(p)
            if not e or e.directory or not p.startswith("content/") or not p.lower().endswith(".siard"):
                raise ValueError("Velg en SIARD-fil i content.")
            options = ["Ikke angitt", *ROLES[1:]]
            value, ok = QInputDialog.getItem(self, "SIARD-rolle",
                "Manuell rolle i pakkeutkastet (ikke verifisert transformasjon):",
                options, ROLES.index(e.role), False)
            if ok:
                self.plan.set_role(p, "" if value == options[0] else value)
        self._attempt(apply)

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
            path = QFileDialog.getExistingDirectory(self, "Velg kildemappe")
            if not path:
                return
            name = Path(path).name.casefold()
            if name in ("content", "administrative_metadata", "descriptive_metadata"):
                if QMessageBox.question(self, "Importer hovedmappe",
                    "Importer alt innhold direkte i " + name + "/?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes) == QMessageBox.StandardButton.Yes:
                    self._import_feedback(self.plan.import_roots({name: path}))
                    return
            dest = self._dest()
            choice, ok = QInputDialog.getItem(self, "Importer mappe", "Legg inn:",
                ["Mappen som undermappe", "Innholdet direkte i valgt mappe"], 0, False)
            if ok:
                self._import_feedback(self.plan.add_folder(path, dest, contents=choice.startswith("Innholdet"),
                                                           reuse_exact=True))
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

    def _suggest(self, candidates, title, caution, *, stamps=None, origin="Valgt forslag"):
        if not candidates:
            self._warn(caution + "\nIngen forslag i valgt mappe.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(920, 550)
        layout = QVBoxLayout(dialog)
        label = QPlainTextEdit()
        label.setPlainText(caution)
        label.setReadOnly(True)
        label.setMaximumHeight(140)
        layout.addWidget(label)
        listing = QListWidget()
        layout.addWidget(listing)
        for p, dest in candidates:
            hint = (" · mulig arkivversjon" if p.name.lower().endswith("_konvertert.siard") else
                    " · SIARD (avklar rolle)" if p.suffix.lower() == ".siard" else "")
            item = QListWidgetItem(f"{p.name}{hint} → {dest}")
            item.setToolTip(str(p))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            listing.addItem(item)
        controls = QHBoxLayout()
        self._button(controls, "Velg alle", lambda: [listing.item(i).setCheckState(Qt.CheckState.Checked) for i in range(listing.count())])
        self._button(controls, "Fjern alle valg", lambda: [listing.item(i).setCheckState(Qt.CheckState.Unchecked) for i in range(listing.count())])
        layout.addLayout(controls)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            def add():
                candidate = self.plan.clone()
                selected = [(p, dest) for i, (p, dest) in enumerate(candidates)
                            if listing.item(i).checkState() == Qt.CheckState.Checked]
                if stamps is not None:
                    # Check the entire offered source set, even unselected ledger context.
                    for p, _ in candidates:
                        if fingerprint(p) != stamps[str(p)]:
                            raise ValueError("Evidens endret siden forslag. Gjenta importen.")
                candidate.add_files(selected, origin=origin, reuse_exact=True)
                if stamps is not None and any(candidate.entries[dest].stamp != stamps[str(p)] for p, dest in selected):
                    raise ValueError("Evidens endret under import. Gjenta importen.")
                self.plan = candidate
            self._attempt(add)

    def _swm(self):
        p = QFileDialog.getExistingDirectory(self, "Velg SWM arbeids-/resultatmappe")
        if p:
            try:
                layouts = ["Organiser SWM i egen undermappe", "SWM-referanseplassering (som a2)"]
                choice, ok = QInputDialog.getItem(self, "Plassering av SWM-dokumentasjon",
                    "Velg forslag til pakkestruktur. Du kan endre den i treet senere.", layouts, 0, False)
                if not ok:
                    return
                self._suggest(swm_suggestions(p, organized=choice == layouts[0]), "SWM – velg filer",
                    "Velg original og/eller arkivversjon, riktig kjøring og dokumentasjon. "
                    "Tekstfiler er kun forslag. Behandlings-PREMIS beholdes uendret; "
                    "kontroller sjekksummer, snapshot, og nødvendige eksterne LOB-mapper.")
            except (OSError, ValueError) as exc:
                self._warn(exc)

    def _history(self):
        p = QFileDialog.getExistingDirectory(self, "Velg mottak, uttrekkets repository_operations, Work eller overføringsforsøk")
        if p:
            try:
                candidates, notes, stamps = evidence_suggestions(p)
                self._suggest(candidates, "Velg DWM-evidens – riktig uttrekk", "\n".join(notes),
                              stamps=stamps, origin="DWM-evidens (valgt)")
            except (OSError, ValueError, TypeError) as exc:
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
