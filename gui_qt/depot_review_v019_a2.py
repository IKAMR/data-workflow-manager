"""Qt presentation for explicit whole-extraction and archive-part depot reviews.

Reuses core decisions and the existing Qt period review. No analysis, Source
writes or implicit approvals are performed by this module.
"""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QSizePolicy, QSplitter, QScrollArea, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QTabWidget,
)

from app.depot_review_v019_a2 import (
    STATUS_LABELS, DepotReviewRow, build_depot_review_rows, record_depot_review,
)

from .window_layout_v030_a17 import exec_guided


def _render(data, *, limit=100_000) -> str:
    try:
        value = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    except (ValueError, TypeError):
        value = str(data)
    return value if len(value) <= limit else value[:limit] + "\n[Visningen er forkortet]"


def _dialog_size(parent, preferred_width: int, preferred_height: int) -> tuple[int, int]:
    """Give review dialogs substantial room without exceeding a laptop desktop."""
    screen = parent.screen() if parent is not None else QApplication.primaryScreen()
    if screen is None:
        return preferred_width, preferred_height
    area = screen.availableGeometry()
    return (
        min(preferred_width, max(640, int(area.width() * 0.92))),
        min(preferred_height, max(490, int(area.height() * 0.88))),
    )


def _review_payload(row: DepotReviewRow) -> dict:
    """The same traceable evidence is available in both compact and large views."""
    return {
        "omfang": row.scope,
        "uttrekk": row.job_name,
        "jobb_id": row.job_id,
        "system_id": row.native_id if row.scope == "arkivdel" else None,
        "teknisk_status": row.technical_status,
        "depotvurdering": row.professional_status,
        "periodevurdering": row.period_status,
        "historiske_depotbeslutninger": row.history_count,
        "sist_vurdert": row.updated_at or None,
        "mangler_eller_avvik": row.warning or None,
        "faglig_grunnlag": row.details,
    }


class ReviewUserProfileDialog(QDialog):
    """Edit the established local identity; never invent an anonymous approver."""

    def __init__(self, parent=None, *, startup=False):
        from app.user_profile import load_user_profile
        super().__init__(parent)
        self.saved = None
        profile = load_user_profile()
        self.setWindowTitle("DWM – Brukerregistrering" if startup else "Brukerprofil")
        self.resize(640, 340)
        layout = QVBoxLayout(self)
        intro = QLabel(
            "Registrer eller kompletter brukerprofilen før du starter DWM. "
            "Alle fem felt er obligatoriske. Avbryt avslutter DWM."
            if startup else
            "Brukerprofil for DWM-kontroller, faglige vurderinger og rapporter. "
            "Bruker-ID beholdes ved endring av profil.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        form = QFormLayout()
        self.name = QLineEdit(str(profile.name) if profile else "")
        self.username = QLineEdit(str(profile.username) if profile else "")
        self.email = QLineEdit(str(profile.email) if profile else "")
        self.organization = QLineEdit(profile.organization if profile else "")
        self.organization_short_name = QLineEdit(profile.organization_short_name if profile else "")
        form.addRow("Navn", self.name)
        form.addRow("Brukernavn", self.username)
        form.addRow("E-post", self.email)
        form.addRow("Organisasjon", self.organization)
        form.addRow("Organisasjon kortnavn", self.organization_short_name)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lagre brukerprofil")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def exec_policy(self):
        return exec_guided(self,"review_profile",owner=self.parentWidget())

    def _save(self):
        from app.user_profile import save_user_profile
        try:
            self.saved = save_user_profile(self.name.text(), self.username.text(), self.email.text(),
                organization=self.organization.text(), organization_short_name=self.organization_short_name.text())
        except (ValueError, OSError, RuntimeError) as exc:
            QMessageBox.warning(self, "Brukerprofil", str(exc))
            return
        self.accept()


class ReviewEvidenceDialog(QDialog):
    """A large, resizable read-only evidence window for the selected review."""

    def __init__(self, row: DepotReviewRow, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Vurderingsgrunnlag – " + row.title)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setMinimumSize(660, 490)
        self.resize(*_dialog_size(parent, 1180, 900))
        layout = QVBoxLayout(self)
        note = QLabel(
            row.job_id + " – " + row.job_name + " / " + row.title + "\n"
            "Lesbar evidens fra lagret Work. Kildene er ikke automatisk faglig godkjent."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self.evidence = QPlainTextEdit(self)
        self.evidence.setReadOnly(True)
        self.evidence.setPlainText(_render(_review_payload(row), limit=250_000))
        layout.addWidget(self.evidence, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Lukk")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class DepotDecisionDialog(QDialog):
    """A recorded decision for the selected scope, never a suggested status."""

    def __init__(self, row: DepotReviewRow, user, parent=None):
        super().__init__(parent)
        self.row = row
        self.user = user
        self.result = None
        self.setWindowTitle("Faglig depotvurdering – " + row.title)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setMinimumSize(660, 510)
        self.resize(*_dialog_size(parent, 1180, 900))
        layout = QVBoxLayout(self)
        introduction = QLabel(
            ("Hele uttrekket" if row.scope == "uttrekk" else "Arkivdel med system-ID: " + row.native_id)
            + "  |  " + row.job_id + " – " + row.job_name + "\n"
            "Teknisk gjennomf\u00f8rt er ikke faglig godkjent. Beslutningen gjelder kun "
            "denne rapportversjonen. Originalen og eksisterende historikk bevares."
        )
        introduction.setWordWrap(True)
        layout.addWidget(introduction)
        # One expanding reader, not a one-child splitter that can starve the form.
        evidence = QPlainTextEdit(self)
        evidence.setReadOnly(True)
        evidence.setMinimumHeight(170)
        evidence.setPlainText(_render(_review_payload(row), limit=250_000))
        evidence.setPlaceholderText("Lagret Work-evidens")
        tabs=QTabWidget(self)
        readable=QPlainTextEdit(tabs);readable.setReadOnly(True)
        details=row.details
        labels=(('archive_count','Arkiv'),('archive_part_count','Arkivdeler'),
                ('classification_system_count','Klassifikasjonssystemer'),('class_count','Klasser'),
                ('folder_count','Mapper'),('registration_count','Registreringer'),
                ('journalpost_count','Journalposter'),('document_description_count','Dokumentbeskrivelser'),
                ('document_object_count','Dokumentobjekter'))
        summary=details.get('rapportert_oversikt') or {}
        readable.setPlainText('Teknisk status: '+row.technical_status+'\nGjeldende depotvurdering: '+row.professional_status+
            '\nPeriodevurdering: '+row.period_status+'\nOppgitt periode: '+str(details.get('periode_oppgitt') or 'Ikke dokumentert')+
            '\n\n'+'\n'.join(label+': '+str(summary.get(k) if summary.get(k) is not None else 'Ikke dokumentert') for k,label in labels)+
            '\n\nLagret rapportgrunnlag – ingen ny kontroll. Arkivdeler kan leses i neste fane mens begrunnelsen beholdes.')
        tabs.addTab(readable,'Oversikt')
        part_table=QTreeWidget(tabs);part_table.setRootIsDecorated(False)
        part_table.setHeaderLabels(('Arkivdel','Status','Deklarert start','Deklarert slutt','Opprettet','Avsluttet','Mapper','Journalposter','Dok.beskr.','Dok.obj.'))
        parts=details.get('arkivdeler_lesegrunnlag') or []
        if row.scope=='arkivdel':parts=[details.get('arkivdel') or {}]
        for part in parts:
            if not isinstance(part,dict):continue
            ident=part.get('archive_part') or {}
            vals=[ident.get(k) for k in ('title','status','archive_period_start_date','archive_period_end_date','created_date','closed_date')]
            vals += [part.get(k) for k in ('folder_count','journalpost_count','document_description_count','document_object_count')]
            item=QTreeWidgetItem([str(v if v is not None and v!='' else 'Ikke dokumentert') for v in vals])
            for col,v in enumerate(vals):item.setToolTip(col,str(v if v is not None else 'Ikke dokumentert'))
            part_table.addTopLevelItem(item)
        part_table.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        part_table.header().resizeSection(0,230)
        tabs.addTab(part_table,'Arkivdeler (lesetilgang)')
        tabs.addTab(evidence,'Teknisk kildegrunnlag (JSON)')
        corrections=QPlainTextEdit(tabs);corrections.setReadOnly(True)
        corrections.setPlainText(_render(details.get('tekstkorreksjoner') or []))
        tabs.addTab(corrections,'Teksthistorikk')
        layout.addWidget(tabs, 1)
        form = QFormLayout()
        self.status = QComboBox()
        self.status.addItem("Velg faglig vurdering", "")
        for code, label in STATUS_LABELS.items():
            self.status.addItem(label, code)
        form.addRow("Beslutning", self.status)
        form.addRow("Signeres av", QLabel(user.name + " (" + user.username + ")"))
        self.ingress = None
        if row.scope == "uttrekk":
            self.ingress = QPlainTextEdit(self)
            self.ingress.setPlaceholderText("Kort faglig oppsummering til rapportens topp (valgfri)")
            self.ingress.setMinimumHeight(65)
            self.ingress.setMaximumHeight(110)
            form.addRow("Ingress (valgfri)", self.ingress)
        self.reason = QPlainTextEdit()
        self.reason.setPlaceholderText("Dokumenter grunnlaget, avvik, manglende evidens og begrunnelse for beslutningen")
        self.reason.setMinimumHeight(100)
        
        form.addRow("Hovedtekst / begrunnelse (påkrevd)" if self.ingress is not None else "Begrunnelse (påkrevd)", self.reason)
        self.formal = None
        if row.scope == "uttrekk":
            from noark5_workflow.analysis.depot_assessment import FORMAL_OUTCOMES
            self.formal = QComboBox(self)
            self.formal.addItem("Faglig vurdering – ikke formelt vedtak", "")
            for key, (_status, title) in FORMAL_OUTCOMES.items():
                self.formal.addItem(title, key)
            self.authority = QLineEdit(self)
            self.journal = QLineEdit(self)
            self.conditions = QPlainTextEdit(self)
            self.conditions.setMinimumHeight(65)
            form.addRow("Formell beslutning (valgfri)", self.formal)
            form.addRow("Myndighet / fullmakt", self.authority)
            form.addRow("Journalreferanse", self.journal)
            form.addRow("Vilkår / restavvik", self.conditions)
            def sync_formal():
                outcome = self.formal.currentData()
                if outcome:
                    self.status.setCurrentIndex(self.status.findData(FORMAL_OUTCOMES[outcome][0]))
                self.status.setEnabled(not bool(outcome))
                for control in (self.authority, self.journal, self.conditions):
                    control.setEnabled(bool(outcome))
            self.formal.currentIndexChanged.connect(sync_formal)
            sync_formal()

        # Existing exact-scope decision is editable as a new history entry,
        # never a silent replacement. Preserve old text and default empty ingress.
        saved = row.details.get("faglig_beslutning") or {}
        if saved:
            self.status.setCurrentIndex(max(0,self.status.findData(saved.get("status"))))
            self.reason.setPlainText(str(saved.get("reason") or ""))
            if self.ingress is not None:
                self.ingress.setPlainText(str(saved.get("ingress") or ""))
                formal = saved.get("formal_decision") or {}
                self.formal.setCurrentIndex(max(0,self.formal.findData(formal.get("outcome"))))
                self.authority.setText(str(formal.get("authority") or ""))
                self.journal.setText(str(formal.get("journal_reference") or ""))
                self.conditions.setPlainText(str(formal.get("conditions") or ""))
        from noark5_workflow.reporting.professional_report_v027_a32 import decision_text_warning
        self.decision_warning=QLabel('Kontroller beslutning og begrunnelse: teksten omtaler aksept, mens status krever avklaring eller nytt uttrekk.',self)
        self.decision_warning.setWordWrap(True)
        self.decision_warning.setStyleSheet('color: #b87822; font-weight: bold;')
        def check_reason():
            self.decision_warning.setVisible(decision_text_warning({'status_code':self.status.currentData(),'text':self.reason.toPlainText(),'evidence':{'ingress':self.ingress.toPlainText() if self.ingress is not None else ''}}))
        if self.ingress is not None:self.ingress.textChanged.connect(check_reason)
        self.reason.textChanged.connect(check_reason)
        self.status.currentIndexChanged.connect(check_reason)
        form.addRow(self.decision_warning);check_reason()
        panel=QWidget(self);panel.setLayout(form)
        split=QSplitter(Qt.Orientation.Vertical,self);split.setChildrenCollapsible(False)
        layout.removeWidget(tabs);split.addWidget(tabs)
        panel_scroll=QScrollArea(split);panel_scroll.setWidgetResizable(True);panel_scroll.setWidget(panel)
        split.addWidget(panel_scroll);split.setSizes([300,430]);layout.addWidget(split,1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Revurder faglig / lagre beslutning" if saved else "Lagre faglig beslutning")
        self.correct_text_btn=buttons.addButton("Lagre tekstkorreksjon",QDialogButtonBox.ButtonRole.ActionRole)
        self.correct_text_btn.setVisible(bool(saved.get("assessment_id")))
        self.correct_text_btn.setToolTip("Kun ingress og hovedtekst. Opprinnelig status, vurderingsdato, ansvarlig og vedtak beholdes.")
        self.correct_text_btn.clicked.connect(lambda:self._save(text_only=True))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self, text_only=False):
        code = str(self.status.currentData() or "")
        note = self.reason.toPlainText().strip()
        if not code:
            QMessageBox.warning(self, "Depotvurdering", "Velg en faglig vurderingsstatus.")
            return
        if not note:
            QMessageBox.warning(self, "Depotvurdering", "Skriv en faglig begrunnelse.")
            return
        ingress_kwargs = {}
        if self.ingress is not None:
            from noark5_workflow.analysis.depot_assessment import validate_ingress
            try:
                ingress_kwargs["ingress"] = validate_ingress(self.ingress.toPlainText())
            except ValueError as exc:
                QMessageBox.warning(self, "Ingress", str(exc));return
        ingress_kwargs["expected_current"]=self.row.details.get("faglig_beslutning") or {}
        formal = None
        if self.formal is not None and self.formal.currentData():
            from noark5_workflow.analysis.depot_assessment import validate_formal_decision
            try:
                formal = validate_formal_decision({"outcome": self.formal.currentData(),
                    "authority": self.authority.text(), "journal_reference": self.journal.text(),
                    "conditions": self.conditions.toPlainText()}, code)
            except ValueError as exc:
                QMessageBox.warning(self, "Formell beslutning", str(exc))
                return
        from noark5_workflow.reporting.professional_report_v027_a32 import decision_text_warning
        if text_only:
            saved=self.row.details.get("faglig_beslutning") or {}
            if (not saved.get("assessment_id") or code!=saved.get("status") or formal!=saved.get("formal_decision")):
                QMessageBox.warning(self,"Tekstkorreksjon","Du har endret beslutning/status eller formelle felt. Velg faglig revurdering, eller tilbakestill disse feltene før tekstkorreksjon.")
                return
            warning=(" Verifiser at korrigert tekst samsvarer med vedtaket." if decision_text_warning({"status_code":code,"text":note,"evidence":ingress_kwargs}) else "")
            if QMessageBox.question(self,"Bekreft tekstkorreksjon","Lagre kun endret ingress/hovedtekst? Opprinnelig vurdering, dato, ansvarlig og vedtak beholdes."+warning,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
            from app.depot_review_v019_a2 import correct_depot_review_text
            try:
                self.result=correct_depot_review_text(self.row,reason=note,ingress=ingress_kwargs.get("ingress"),user=self.user)
            except (OSError,ValueError,TypeError,RuntimeError) as exc:
                QMessageBox.warning(self,"Tekstkorreksjon",str(exc));return
            if self.result.get("materialization_warning"):
                QMessageBox.warning(self,"Tekstkorreksjon",self.result["materialization_warning"])
            self.accept();return
        contradiction = decision_text_warning({"status_code":code,"text":note,"evidence":ingress_kwargs})
        warning = "\n\nBegrunnelsen omtaler aksept, mens status krever avklaring. Kontroller at teksten og beslutningen samsvarer." if contradiction else ""
        reply = QMessageBox.question(
            self, "Bekreft faglig beslutning",
            f"Registrere {self.formal.currentText() if formal else STATUS_LABELS[code]} for {self.row.title}?\n\n"
            "Beslutningen lagres med tidspunkt, bruker og historikk. "
            "Eksisterende vurderinger blir ikke slettet." + warning,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            if formal:
                self.result = record_depot_review(self.row, status=code, reason=note,
                                                  user=self.user, formal_decision=formal, **ingress_kwargs)
            else:
                self.result = record_depot_review(self.row, status=code, reason=note, user=self.user, **ingress_kwargs)
        except (OSError, ValueError, TypeError, json.JSONDecodeError, RuntimeError) as exc:
            QMessageBox.warning(self, "Depotvurdering", str(exc))
            return
        self.accept()


class DepotReviewPanel(QWidget):
    """A multi-job review index inside the existing result center."""

    def __init__(self, result_center, parent=None):
        super().__init__(parent)
        self._center = result_center
        self._rows: tuple[DepotReviewRow, ...] = ()
        self._items: dict[tuple[str, str], QTreeWidgetItem] = {}
        self._initial_split_applied = False
        self._matching_keys: set[tuple[str, str]] = set()
        layout = QVBoxLayout(self)
        note = QLabel("Depotvurdering per uttrekk og per arkivdel. "
                      "DWM, Arkade 5 og KDRS Query er separate evidenskilder. "
                      "En ferdig arbeidsflyt betyr ikke at arkivuttrekket er godkjent.")
        note.setWordWrap(True)
        layout.addWidget(note)
        options = QHBoxLayout()
        options.addWidget(QLabel("Vis:"))
        self.filter = QComboBox()
        self.filter.addItem("Alle uttrekk og arkivdeler", "all")
        self.filter.addItem("Trenger faglig vurdering", "pending")
        self.filter.addItem("Faglig vurderte", "reviewed")
        self.filter.addItem("Manglende eller usikkert grunnlag", "missing")
        self.filter.setToolTip("Manglende rapport, advarsel, ukjent teknisk status eller ukjent antall vurderingspunkter. Ingen status beregnes på nytt.")
        self.filter.currentIndexChanged.connect(self._apply_filter)
        options.addWidget(self.filter)
        options.addWidget(QLabel("S\u00f8k:"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Uttrekk, arkivdel, status, system-ID")
        self.search.textChanged.connect(self._apply_filter)
        options.addWidget(self.search, 1)
        layout.addLayout(options)
        self.summary = QLabel("Velg uttrekk med tilgjengelige Work-resultater.")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.splitter = QSplitter(Qt.Orientation.Vertical, self)
        splitter = self.splitter
        splitter.setChildrenCollapsible(False)
        self.tree = QTreeWidget(splitter)
        self.tree.setMinimumHeight(230)
        self.tree.setHeaderLabels([
            "Uttrekk / arkivdel", "Faglig depotstatus", "Teknisk status", "Periodevurdering",
            "Vurderingspunkter", "Sist vurdert",
        ])
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # Keep the status columns legible at 930 px; give remaining width
        # to the archive-part name. Manual header resizing remains available.
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 155), (2, 105), (3, 140), (4, 105), (5, 125)):
            self.tree.header().setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
            self.tree.setColumnWidth(column, width)
        self.tree.itemSelectionChanged.connect(self._selection_changed)
        # Row activation is read-only. Decisions remain behind the explicit
        # review button, with the existing confirmation and identity guards.
        self.tree.itemDoubleClicked.connect(lambda *_: self._open_large_details())
        from .navigation_v027_a45 import enter_shortcut
        enter_shortcut(self.tree, self._open_large_details)
        splitter.addWidget(self.tree)
        self.detail = QPlainTextEdit(splitter)
        self.detail.setMinimumHeight(130)
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText("Velg uttrekk eller arkivdel for vurderingsgrunnlag, kilder og historikk.")
        splitter.addWidget(self.detail)
        splitter.setStretchFactor(0, 6)
        splitter.setStretchFactor(1, 4)
        splitter.setSizes([630, 370])
        layout.addWidget(splitter, 1)
        # Use the same local per-view/per-orientation settings as other detail
        # views; never rebuild rows or change the review target on a switch.
        from .panel_orientation_v027_a47 import PanelOrientation
        orientation_row = QHBoxLayout()
        orientation_row.addWidget(QLabel("Paneler:"))
        orientation = QComboBox(self)
        orientation.addItem("Detaljer under", "below")
        orientation.addItem("Detaljer til høyre", "right")
        orientation_row.addWidget(orientation)
        reset_orientation = QPushButton("Standardoppsett", self)
        orientation_row.addWidget(reset_orientation)
        orientation_row.addStretch(1)
        layout.insertLayout(layout.indexOf(splitter), orientation_row)
        self._a57_orientation = PanelOrientation(splitter, orientation, reset_orientation,
                                                 'depot_review/a57/panel')
        # The old one-time layout timer must not replace a stored splitter ratio.
        self._initial_split_applied = True
        # Compact buttons with natural width, not full-width grid columns.
        self.detail_button = QPushButton("Vis grunnlag i stort vindu...")
        self.detail_button.clicked.connect(self._open_large_details)
        self.review_button = QPushButton("Vurder valgt uttrekk / arkivdel...")
        self.review_button.clicked.connect(self._review_selected)
        self.period_button = QPushButton("Vurder periode...")
        self.period_button.clicked.connect(self._period_selected)
        self.report_button = report = QPushButton("Åpne kilde-rapport")
        report.clicked.connect(self._open_report)
        profile = QPushButton("Brukerprofil...")
        profile.clicked.connect(self._edit_profile)
        refresh = QPushButton("Oppdater")
        refresh.clicked.connect(result_center.refresh)
        for items in ((self.review_button, self.period_button, self.detail_button),
                      (report, profile, refresh)):
            row = QHBoxLayout()
            row.setSpacing(6)
            for button in items:
                button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                row.addWidget(button)
            row.addStretch(1)
            layout.addLayout(row)
        self.detail_button.setEnabled(False)
        self.review_button.setEnabled(False)
        self.period_button.setEnabled(False)
        self.report_button.setEnabled(False)

    def showEvent(self, event):
        super().showEvent(event)
        # Apply once after Qt has measured the visible tab. Later manual drags
        # of the splitter must never be overwritten by tab changes or refresh.
        if not self._initial_split_applied:
            self._initial_split_applied = True
            QTimer.singleShot(0, self._allocate_initial_space)

    def _allocate_initial_space(self):
        available = self.splitter.height()
        if available > 0:
            self.splitter.setSizes([int(available * 0.62), int(available * 0.38)])

    def set_snapshots(self, snapshots, *, sources=()):
        had_rows = bool(self._rows)
        previous = self.current_row()
        selected_key = previous.key if previous else None
        rows = build_depot_review_rows(snapshots, sources=sources)
        # Clear the old selection before changing its row-index authority.
        self._matching_keys.clear()
        self.tree.clear()
        self._rows = rows
        self._items.clear()
        parent_by_uid = {}
        for index, row in enumerate(self._rows):
            status = str(row.professional_status)
            count = "Ukjent" if row.deviation_count is None else str(row.deviation_count)
            name = (row.job_id + " – " + row.job_name if row.scope == "uttrekk"
                    else (row.title + " [" + (row.native_id if row.editable else "system-ID mangler") + "]"))
            item = QTreeWidgetItem((name, status, row.technical_status, row.period_status,
                                    count, row.updated_at[:19].replace("T", " ")))
            for column in range(item.columnCount()):
                item.setToolTip(column, item.text(column))
            item.setData(0, Qt.ItemDataRole.UserRole, index)
            if row.scope == "uttrekk":
                self.tree.addTopLevelItem(item)
                parent_by_uid[row.job_uid] = item
            else:
                root = parent_by_uid.get(row.job_uid)
                if root is not None:
                    root.addChild(item)
                else:
                    self.tree.addTopLevelItem(item)
            self._items[row.key] = item
        self.tree.expandAll()
        self._apply_filter()
        if selected_key in self._matching_keys:
            self.tree.setCurrentItem(self._items[selected_key])
        elif not had_rows:
            # Initial load selects the first actual match, never a context-only parent.
            first = next((self._items[row.key] for row in self._rows
                          if row.key in self._matching_keys), None)
            if first is not None:
                self.tree.setCurrentItem(first)
        self._selection_changed()

    def current_row(self) -> DepotReviewRow | None:
        item = self.tree.currentItem()
        if item is None or item.isHidden() or not item.isSelected():
            return None
        index = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(index, int) or not 0 <= index < len(self._rows):
            return None
        row = self._rows[index]
        # A parent retained solely to expose matching children is not a hit.
        return row if row.key in self._matching_keys and self._items.get(row.key) is item else None

    def _apply_filter(self, _unused=None):
        kind = str(self.filter.currentData() or "all")
        needle = self.search.text().strip().casefold()
        previous = self.current_row()
        selected_key = previous.key if previous else None
        matching = set()
        for row in self._rows:
            item = self._items.get(row.key)
            if item is None:
                continue
            checked = row.professional_status in ("Akseptert", "Akseptert med avvik",
                    "Krever avklaring", "Nytt uttrekk kreves") and row.history_count > 0
            matches = (kind == "all" or kind == "reviewed" and checked
                       or kind == "pending" and not checked
                       or kind == "missing" and bool(
                           row.warning or not row.report_path
                           or row.technical_status.strip().casefold() in ("", "ukjent")
                           or row.deviation_count is None))
            matches = matches and (not needle or any(needle in value.casefold() for value in (
                row.job_name, row.job_id, row.native_id, row.title, row.professional_status,
                row.technical_status, row.period_status,
            )))
            if matches:
                matching.add(row.key)
        # Publish matching authority before Qt can emit selection signals.
        self._matching_keys = matching
        for row in self._rows:
            item = self._items.get(row.key)
            if item is not None:
                item.setHidden(row.key not in matching)
        # Keep extraction-level parent visible if a matching child is visible.
        for idx in range(self.tree.topLevelItemCount()):
            parent = self.tree.topLevelItem(idx)
            if any(not parent.child(i).isHidden() for i in range(parent.childCount())):
                parent.setHidden(False)
        # Do not silently move an assessment target when a filter changes.
        if selected_key in matching:
            self.tree.setCurrentItem(self._items[selected_key])
        else:
            self.tree.clearSelection()
            self.tree.setCurrentItem(None)
        self._selection_changed()
        self.summary.setText(
            f"{len(matching)} av {len(self._rows)} vurderingsomfang. "
            "Et manglende funn er ukjent, ikke automatisk null eller godkjent."
        )

    def _selection_changed(self):
        row = self.current_row()
        self.detail_button.setEnabled(bool(row))
        self.review_button.setEnabled(bool(row and row.editable))
        self.period_button.setEnabled(bool(row and row.report_path))
        self.report_button.setEnabled(bool(row and row.report_path))
        if not row:
            self.detail.clear()
            return
        self.detail.setPlainText(_render(_review_payload(row)))

    def _open_large_details(self):
        row = self.current_row()
        if row is not None:
            exec_guided(ReviewEvidenceDialog(row,self),"review_depot_evidence",owner=self)

    def _identity(self):
        from app.identity_provider import LocalUserProfileIdentityProvider
        value = LocalUserProfileIdentityProvider().current_identity()
        if value is not None:
            return value
        reply = QMessageBox.question(
            self, "Brukerprofil mangler",
            "Faglig depotvurdering krever registrert brukerprofil. Opprette profil n\u00e5?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return None
        if ReviewUserProfileDialog(self).exec_policy() != QDialog.DialogCode.Accepted:
            return None
        return LocalUserProfileIdentityProvider().current_identity()

    def _edit_profile(self):
        ReviewUserProfileDialog(self).exec_policy()

    def _review_selected(self):
        row = self.current_row()
        if not row or not row.editable:
            QMessageBox.information(self, "Depotvurdering", "Velg et omfang med entydig, lesbar rapport.")
            return
        user = self._identity()
        if user is None or self.current_row() is not row:
            return
        dialog = DepotDecisionDialog(row, user, self)
        if exec_guided(dialog,"decision",owner=self) == QDialog.DialogCode.Accepted:
            self._center.refresh()

    def _period_selected(self):
        row = self.current_row()
        if row is None or not row.report_path:
            return
        center = self._center
        if center._report_api is None:
            QMessageBox.information(self, "Periodevurdering",
                "Periodevurdering trenger jobben tilkoblet en jobbliste. "
                "Den lagrede evidensen er fortsatt synlig her.")
            return
        key = (row.job_uid, row.native_id if row.scope == "arkivdel" else "")
        table = center._trees.get("Periodevurdering")
        if table is not None:
            for index in range(table.topLevelItemCount()):
                item = table.topLevelItem(index)
                identity = item.data(0, Qt.ItemDataRole.UserRole + 2)
                if isinstance(identity, (list, tuple)) and tuple(identity) == key:
                    table.setCurrentItem(item)
                    center.tabs.setCurrentWidget(center._pages["Periodevurdering"])
                    center._open_period_review()
                    return
        QMessageBox.information(self, "Periodevurdering",
            "Fant ikke tilsvarende periodegrunnlag. Velg en rad i fanen Periodevurdering.")

    def _open_report(self):
        row = self.current_row()
        if row and row.report_path and row.report_path.is_file():
            self._center._open_file_path(str(row.report_path))
        else:
            QMessageBox.warning(self, "Depotrapport", "Rapporten er ikke tilgjengelig.")
