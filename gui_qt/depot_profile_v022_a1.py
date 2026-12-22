"""Qt depot organization and document-header settings, v0.2.2-a1.

The built-in Test Depot is a read-only demo. Operator-created depot profiles
are independent of app startup profiles, the signed user identity and DIAS/METS.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox,
    QPushButton, QScrollArea, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from app.depot_profiles_v022_a1 import (
    DOCUMENT_KINDS, DOCUMENT_LABELS, SIZES, TEST_ID, DepotProfile,
    DepotProfileError, DepotProfileSet, activate_profile, delete_profile,
    document_header_context, header_preview_html, import_logo,
    load_depot_profiles, new_profile, resolve_logo, save_depot_profiles,
    upsert_profile, validate_profile,
)

_EDITABLE = (
    ("profile_name", "Profilnavn"),
    ("organization_name", "Depot / organisasjon"),
    ("organization_number", "Organisasjonsnummer"),
    ("department", "Avdeling / enhet"),
    ("sender_name", "Avsender i dokumenter"),
    ("address", "Besøks-/postadresse"),
    ("postal_code", "Postnummer"),
    ("city", "Poststed"),
    ("country", "Land"),
    ("telephone", "Telefon"),
    ("email", "E-post"),
    ("website", "Nettsted (https://)"),
    ("signature_name", "Navn i signaturfelt"),
    ("signature_title", "Stilling i signaturfelt"),
    ("reference_prefix", "Saks-/referanseprefiks"),
    ("footer_text", "Bunntekst"),
)


class DepotProfileDialog(QDialog):
    def __init__(self, parent=None, *, path: Path | None = None):
        super().__init__(parent)
        self._path = path
        self._store = load_depot_profiles(path=path)
        self._profile = self._store.active
        self._pending_logo: Path | None = None
        self._logo_override: str | None = None
        self._pending_compact = None
        self._compact_override = None
        self._selecting = False
        self.setWindowTitle("Depotprofil og dokumentoppsett")
        self.setMinimumSize(740, 570)
        self.resize(1020, 770)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)

        outer = QVBoxLayout(self)
        heading = QLabel("DEPOTPROFIL – AVSENDER OG DOKUMENTOPPSETT", self)
        heading.setStyleSheet("font-size:18px;font-weight:700;")
        outer.addWidget(heading)
        explanation = QLabel(
            "Depotidentitet er ikke DWM-brukerprofil eller Noark 5-kontrollprofil. "
            "Ingen originale arkivuttrekk eller eksisterende rapporter endres. "
            "Test Depot beholdes som demoprofil; rapportering bruker nøytral Default når ingen egen depotprofil er valgt.", self,
        )
        explanation.setWordWrap(True)
        outer.addWidget(explanation)

        picker = QHBoxLayout()
        picker.addWidget(QLabel("Velg depotprofil:", self))
        self.profile_choice = QComboBox(self)
        self.profile_choice.setObjectName("v022_a1_depot_profile_choice")
        picker.addWidget(self.profile_choice, 1)
        self.copy_button = QPushButton("Ny / lag kopi…", self)
        self.copy_button.clicked.connect(self._new)
        picker.addWidget(self.copy_button)
        self.delete_button = QPushButton("Slett profil…", self)
        self.delete_button.clicked.connect(self._delete)
        picker.addWidget(self.delete_button)
        outer.addLayout(picker)

        self.tabs = QTabWidget(self)
        outer.addWidget(self.tabs, 1)
        editor = QWidget(self.tabs)
        editor_layout = QVBoxLayout(editor)
        scroll = QScrollArea(editor)
        scroll.setWidgetResizable(True)
        editor_layout.addWidget(scroll)
        form_widget = QWidget(scroll)
        form = QFormLayout(form_widget)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.fields: dict[str, QLineEdit] = {}
        for key, label in _EDITABLE:
            value = QLineEdit(form_widget)
            value.setObjectName("v022_a1_" + key)
            if key == "footer_text":
                value.setPlaceholderText("Valgfri bunntekst på egne depotdokumenter")
            form.addRow(label + ":", value)
            self.fields[key] = value
            value.textChanged.connect(self._preview)
        scroll.setWidget(form_widget)
        self.tabs.addTab(editor, "Depot og avsender")

        documents = QWidget(self.tabs)
        docs_layout = QVBoxLayout(documents)
        intro = QLabel("Headerstørrelse velges separat for hver dokumenttype. "
                       "Small = kompakt, Medium = organisasjon og enhet, "
                       "Full = også adresse og kontaktinformasjon.", documents)
        intro.setWordWrap(True)
        docs_layout.addWidget(intro)
        formats = QFormLayout()
        self.size_choices: dict[str, QComboBox] = {}
        for kind in DOCUMENT_KINDS:
            picker_size = QComboBox(documents)
            picker_size.setObjectName("v022_a1_header_" + kind)
            for size in SIZES:
                picker_size.addItem(size, size)
            picker_size.currentIndexChanged.connect(self._preview)
            formats.addRow(DOCUMENT_LABELS[kind] + ":", picker_size)
            self.size_choices[kind] = picker_size
        docs_layout.addLayout(formats)
        logo_row = QHBoxLayout()
        self.logo_status = QLabel(documents)
        self.logo_status.setWordWrap(True)
        logo_row.addWidget(self.logo_status, 1)
        self.logo_button = QPushButton("Velg bred logo…", documents)
        self.logo_button.clicked.connect(self._pick_logo)
        logo_row.addWidget(self.logo_button)
        self.clear_logo_button = QPushButton("Fjern bred logo", documents)
        self.clear_logo_button.clicked.connect(self._clear_logo)
        logo_row.addWidget(self.clear_logo_button)
        docs_layout.addLayout(logo_row)
        self.logo_visual = QLabel(documents)
        self.logo_visual.setMinimumHeight(65)
        self.logo_visual.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        docs_layout.addWidget(self.logo_visual)
        compact_row=QHBoxLayout()
        self.compact_status=QLabel(documents);compact_row.addWidget(self.compact_status,1)
        self.compact_button=QPushButton("Velg smal logo …",documents)
        self.compact_button.clicked.connect(self._pick_compact);compact_row.addWidget(self.compact_button)
        self.compact_clear=QPushButton("Fjern smal logo",documents)
        self.compact_clear.clicked.connect(self._clear_compact);compact_row.addWidget(self.compact_clear)
        docs_layout.addLayout(compact_row)
        self.compact_visual=QLabel(documents);self.compact_visual.setMinimumHeight(65);docs_layout.addWidget(self.compact_visual)
        docs_layout.addStretch(1)
        self.tabs.addTab(documents, "Dokumenter og logo")
        from .report_builder_v032_a12 import ReportBuilder
        self.builder=ReportBuilder(self)
        self.tabs.addTab(self.builder,"Rapportbygger")
        exchange=QHBoxLayout();outer.addLayout(exchange)
        for title,callback in (("Importer depotprofil …",self._import_portable),("Eksporter depotprofil …",self._export_portable),("Kopier a11-rapportprofil …",self._migrate_legacy)):
            btn=QPushButton(title,self);btn.clicked.connect(callback);exchange.addWidget(btn)

        preview_page = QWidget(self.tabs)
        pv = QVBoxLayout(preview_page)
        kind_row = QHBoxLayout()
        kind_row.addWidget(QLabel("Forhåndsvis dokumenttype:", preview_page))
        self.preview_kind = QComboBox(preview_page)
        for kind in DOCUMENT_KINDS:
            self.preview_kind.addItem(DOCUMENT_LABELS[kind], kind)
        self.preview_kind.currentIndexChanged.connect(self._preview)
        kind_row.addWidget(self.preview_kind)
        kind_row.addStretch(1)
        pv.addLayout(kind_row)
        self.preview_html = QTextBrowser(preview_page)
        self.preview_html.setOpenExternalLinks(False)
        self.preview_html.setObjectName("v022_a1_depot_header_preview")
        pv.addWidget(self.preview_html, 1)
        preview_note = QLabel(
            "Forhåndsvisningen viser kun brev-/rapportheader. Eksisterende rapportmaler "
            "endres ikke automatisk i a1; samme profildata brukes i kommende sjekkliste og brev.",
            preview_page,
        )
        preview_note.setWordWrap(True)
        pv.addWidget(preview_note)
        self.tabs.addTab(preview_page, "Header – forhåndsvisning")

        self.status = QLabel(self)
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        controls = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                    QDialogButtonBox.StandardButton.Close, parent=self)
        controls.button(QDialogButtonBox.StandardButton.Save).setText("Lagre og bruk depotprofil")
        controls.accepted.connect(self._save)
        controls.rejected.connect(self.reject)
        outer.addWidget(controls)

        self.profile_choice.currentIndexChanged.connect(self._select)
        self._load_choices(self._profile.profile_id)

    def _load_choices(self, current: str) -> None:
        self._selecting = True
        try:
            self.profile_choice.clear()
            for profile in self._store.profiles:
                label = ("Default / Test Depot (låst)" if profile.is_template else profile.profile_name) + (" (aktiv)" if profile.profile_id == self._store.active_profile_id else "")
                self.profile_choice.addItem(label, profile.profile_id)
            if current not in [self.profile_choice.itemData(i) for i in range(self.profile_choice.count())]:
                # A newly created (not yet saved) profile is visible until Save/Close.
                self.profile_choice.addItem(self._profile.profile_name + " (ikke lagret)", current)
            self.profile_choice.setCurrentIndex(self.profile_choice.findData(current))
        finally:
            self._selecting = False
        self._show_profile()

    def _show_profile(self) -> None:
        is_demo = self._profile.is_template
        for key, field in self.fields.items():
            field.blockSignals(True)
            field.setText(str(getattr(self._profile, key)))
            field.setReadOnly(is_demo)
            field.blockSignals(False)
        for kind, picker in self.size_choices.items():
            picker.blockSignals(True)
            picker.setCurrentIndex(picker.findData(self._profile.header_sizes[kind]))
            picker.setEnabled(not is_demo)
            picker.blockSignals(False)
        self.logo_button.setEnabled(not is_demo)
        self.clear_logo_button.setEnabled(not is_demo)
        self.delete_button.setEnabled(not is_demo)
        self.compact_button.setEnabled(not is_demo);self.compact_clear.setEnabled(not is_demo)
        self.builder.load(self._profile)
        self._preview()

    def _draft(self) -> DepotProfile:
        if self._profile.is_template:
            return self._profile
        updates = {key: field.text().strip() for key, field in self.fields.items()}
        updates["header_sizes"] = {kind: str(picker.currentData()) for kind, picker in self.size_choices.items()}
        updates["report_variants"]=self.builder.rows
        if self._compact_override is not None:updates["compact_logo_ref"]=self._compact_override
        if self._logo_override is not None:
            updates["logo_ref"] = self._logo_override
        return replace(self._profile, **updates)

    def _dirty(self) -> bool:
        if self._pending_logo is not None or self._pending_compact is not None:
            return True
        if self._profile.profile_id not in {p.profile_id for p in self._store.profiles}:
            return True
        return self._draft() != self._store.get(self._profile.profile_id)

    def _discard_allowed(self) -> bool:
        if not self._dirty():
            return True
        answer = QMessageBox.question(
            self, "Ulagrede profilendringer",
            "Ulagrede endringer i depotprofilen vil gå tapt. Fortsette uten å lagre?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _select(self, _index: int) -> None:
        if self._selecting:
            return
        selected = str(self.profile_choice.currentData() or "")
        if selected == self._profile.profile_id:
            return
        if not self._discard_allowed():
            self._selecting = True
            self.profile_choice.setCurrentIndex(self.profile_choice.findData(self._profile.profile_id))
            self._selecting = False
            return
        self._profile = self._store.get(selected)
        self._pending_logo = None
        self._logo_override = None
        self._pending_compact=None;self._compact_override=None
        self._show_profile()

    def _new(self) -> None:
        if not self._discard_allowed():
            return
        name, accepted = QInputDialog.getText(self, "Ny depotprofil", "Navn på ny depotprofil:")
        if not accepted:
            return
        try:
            self._profile = new_profile(name=name, source=self._profile)
        except DepotProfileError as exc:
            QMessageBox.warning(self, "Ny depotprofil", str(exc))
            return
        self._pending_logo = None
        self._logo_override = None
        self._pending_compact=None;self._compact_override=None
        self._load_choices(self._profile.profile_id)
        self.tabs.setCurrentIndex(0)

    def _pick_logo(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self, "Velg depotlogo", str(Path.home()),
            "Bilder (*.png *.jpg *.jpeg *.webp);;Alle filer (*)",
        )
        if selected:
            file = Path(selected)
            if file.is_symlink() or not file.is_file() or file.stat().st_size > 2 * 1024 * 1024:
                QMessageBox.warning(self, "Logo", "Logo må være en vanlig bildefil på høyst 2 MiB.")
                return
            self._pending_logo = file
            self._logo_override = None
            self._preview()

    def _clear_logo(self) -> None:
        self._pending_logo = None
        if not self._profile.is_template:
            self._logo_override = ""
        self._preview()

    def _pick_compact(self):
        chosen,_=QFileDialog.getOpenFileName(self,"Velg smal depotlogo",str(Path.home()),"Bilder (*.png *.jpg *.jpeg *.webp)")
        if chosen:
            try:
                from noark5_workflow.reporting.report_composition_v032_a8 import logo_png
                logo_png(chosen)
                self._pending_compact=Path(chosen);self._compact_override=None;self._preview()
            except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,"Logo",str(exc))

    def _clear_compact(self):
        self._pending_compact=None;self._compact_override="";self._preview()

    def _report_preview_logo(self,style):
        from app.report_profiles_v032_a12 import select_logo,default_logo
        from noark5_workflow.reporting.report_composition_v032_a8 import logo_png
        if self._profile.is_template:return select_logo(style,default_logo(),b"")
        wide=self._pending_logo or resolve_logo(self._draft(),path=self._path)
        compact=self._pending_compact or resolve_logo(self._draft(),path=self._path,compact=True)
        return select_logo(style,logo_png(wide),logo_png(compact))

    def _import_portable(self):
        if not self._discard_allowed():return
        from app import reusable_profiles_v032_a11 as exchange
        from app.report_profiles_v032_a12 import import_portable
        chosen,_=QFileDialog.getOpenFileName(self,"Importer depotprofil","","JSON (*.json)")
        if not chosen:return
        try:
            row=exchange.read(chosen,'depot')
            profile=import_portable(row['data'],path=self._path)
            if profile.profile_id in {p.profile_id for p in self._store.custom_profiles}:
                answer=QMessageBox.question(self,"Profil finnes","Erstatte eksisterende depotprofil? Eksporterte rapporter endres ikke.")
                if answer!=QMessageBox.StandardButton.Yes:return
            self._profile=profile
            self._pending_logo=None;self._logo_override=None;self._pending_compact=None;self._compact_override=None
            # Keep the imported draft until explicit Save.
            self._load_choices(profile.profile_id)
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,"Import",str(exc))

    def _export_portable(self):
        from app import reusable_profiles_v032_a11 as exchange
        from app.report_profiles_v032_a12 import portable
        if self._profile.is_template or self._dirty():
            QMessageBox.information(self,"Eksport","Lagre egen depotprofil før eksport.");return
        chosen,_=QFileDialog.getSaveFileName(self,"Eksporter depotprofil","","JSON (*.json)")
        if not chosen:return
        try:exchange.write(chosen,exchange.envelope('depot',self._profile.profile_name,portable(self._profile,path=self._path)),'depot')
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,"Eksport",str(exc))

    def _migrate_legacy(self):
        from app import reusable_profiles_v032_a11 as exchange
        from app.report_profiles_v032_a12 import migrate_legacy
        if self._profile.is_template:
            QMessageBox.information(self,"Kopier a11-profil","Opprett eller velg egen depotprofil først.");return
        rows,errors=exchange.ReportProfiles().list()
        names={label:key for key,(label,_) in rows.items() if key.startswith('custom:')}
        if not names:
            QMessageBox.information(self,"a11-profiler","Ingen lesbare egne a11-profiler funnet.");return
        label,ok=QInputDialog.getItem(self,"Importer a11","Kopi til valgt rapporttype og omfang i Rapportbygger:",list(names),0,False)
        if not ok:return
        if QMessageBox.question(self,"Kopier variant","Kopier moduler og eventuell depotlogo til dette utkastet? Originalprofil beholdes.")!=QMessageBox.StandardButton.Yes:return
        try:
            self._profile=migrate_legacy(self._draft(),rows[names[label]][1],self.builder.scope.currentData(),self.builder.level.currentData(),path=self._path)
            self._pending_logo=None;self._logo_override=None
            self._show_profile()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,"a11-profil",str(exc))

    def _preview(self, *_ignored) -> None:
        try:
            profile = self._draft()
            kind = str(self.preview_kind.currentData() or "checklist")
            context = document_header_context(profile, kind, path=self._path)
            self.preview_html.setHtml(header_preview_html(context))
        except (ValueError, OSError) as exc:
            self.preview_html.setPlainText("Header kan ikke vises: " + str(exc))
        self.status.setText(
            ("DEMO: Test Depot kan brukes eller kopieres, men ikke overskrives. "
             if self._profile.is_template else
             "Egen depotprofil – lagres kun lokalt på denne maskinens brukerområde. ")
            + ("Ulagrede endringer." if self._dirty() else
               "Aktiv profil." if self._store.active_profile_id == self._profile.profile_id else
               "Velg Lagre og bruk for å aktivere profilen.")
        )
        try:
            source = self._pending_logo or resolve_logo(self._draft(), path=self._path)
            self.logo_status.setText(source.name if source else "Standardikon TD (ingen ekstern logo)")
            if source:
                image = QPixmap(str(source))
                if image.isNull():
                    self.logo_visual.setText("Logoen kunne ikke leses som bilde.")
                    self.logo_visual.setPixmap(QPixmap())
                else:
                    self.logo_visual.setPixmap(image.scaled(250, 60,
                        Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            else:
                self.logo_visual.setPixmap(QPixmap())
                self.logo_visual.setText("▣  TD – Test Depot / depotprofil")
        except (DepotProfileError, OSError) as exc:
            self.logo_visual.setText("Logofeil: " + str(exc))
            self.logo_status.setText("Logo må kontrolleres")

        try:
            source=self._pending_compact or resolve_logo(self._draft(),path=self._path,compact=True)
            self.compact_status.setText(source.name if source else "Ingen smal logo (bred brukes om valgt)")
            image=QPixmap(str(source)) if source else QPixmap()
            self.compact_visual.setPixmap(image.scaled(250,60,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation) if not image.isNull() else QPixmap())
            if self.builder.profile is not None:self.builder.render_preview(self.builder.current())
        except (ValueError,OSError,RuntimeError) as exc:self.compact_status.setText(str(exc))

    def _save(self) -> None:
        try:
            if self._profile.is_template:
                updated = activate_profile(self._store, TEST_ID)
            else:
                self.builder.current()  # reject invalid current edits instead of silently saving previous value
                profile = self._draft()
                if self._pending_logo is not None:
                    ref = import_logo(self._pending_logo, path=self._path)
                    profile = replace(profile, logo_ref=ref)
                if self._pending_compact is not None:
                    profile=replace(profile,compact_logo_ref=import_logo(self._pending_compact,path=self._path))
                validate_profile(profile)
                updated = upsert_profile(self._store, profile, activate=True)
            save_depot_profiles(updated, path=self._path)
        except (ValueError, OSError,RuntimeError) as exc:
            QMessageBox.warning(self, "Lagring av depotprofil", str(exc))
            return
        self._store = updated
        self._profile = updated.active
        self._pending_logo = None
        self._logo_override = None
        self._pending_compact=None;self._compact_override=None
        self._load_choices(self._profile.profile_id)
        self.accept()

    def _delete(self) -> None:
        if self._profile.is_template:
            return
        if self._profile.profile_id not in {p.profile_id for p in self._store.custom_profiles}:
            if not self._discard_allowed():
                return
            self._profile = self._store.active
            self._pending_logo = None
            self._logo_override=None;self._pending_compact=None;self._compact_override=None
            self._load_choices(self._profile.profile_id)
            return
        answer = QMessageBox.question(
            self, "Slett depotprofil",
            "Slette bare depotprofilen (ingen Source, Work eller rapporter slettes)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            store = delete_profile(self._store, self._profile.profile_id)
            save_depot_profiles(store, path=self._path)
        except (OSError, DepotProfileError) as exc:
            QMessageBox.warning(self, "Slett depotprofil", str(exc))
            return
        self._store = store
        self._profile = store.active
        self._pending_logo = None
        self._logo_override = None
        self._pending_compact=None;self._compact_override=None
        self._load_choices(self._profile.profile_id)

    def reject(self) -> None:
        if self._discard_allowed():
            super().reject()


def install_depot_profile_controls(window) -> bool:
    """Add an explicit profile action to the established Reporting workspace."""
    if getattr(window, "_v022_a1_depot_profile_button", None) is not None:
        return True
    reporting = window.findChild(QWidget, "v020_a4_reporting_page")
    if reporting is None or reporting.layout() is None:
        return False

    strip = QHBoxLayout()
    status = QLabel(reporting)
    status.setObjectName("v022_a1_active_depot_identity")
    status.setWordWrap(True)
    strip.addWidget(status, 1)
    action = QPushButton("Depotprofil / dokumentoppsett…", reporting)
    action.setObjectName("v022_a1_open_depot_profile")
    action.setMinimumHeight(37)
    action.setToolTip("Organisasjonsprofil og dokumentheader. Ikke Noark-profil eller brukeridentitet.")
    strip.addWidget(action)
    reporting.layout().insertLayout(0, strip)

    def refresh() -> None:
        try:
            selected = load_depot_profiles().active
            status.setText("Aktiv depotprofil: " + selected.profile_name +
                           (" [DEMO]" if selected.is_template else ""))
        except (DepotProfileError, OSError) as exc:
            status.setText("Depotprofil kunne ikke leses: " + str(exc))

    def show_profile(*_ignored) -> None:
        try:
            dialog = DepotProfileDialog(window)
        except (OSError, DepotProfileError) as exc:
            QMessageBox.warning(window, "Depotprofil", str(exc))
            return
        dialog.exec()
        refresh()

    action.clicked.connect(show_profile)
    window._v022_a1_depot_profile_button = action
    window._v022_a1_depot_profile_refresh = refresh
    refresh()
    return True
