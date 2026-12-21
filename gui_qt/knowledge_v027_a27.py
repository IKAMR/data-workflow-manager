"""DAKM advisory lookup, using existing Setup and Analyse review surfaces."""
from __future__ import annotations

from pathlib import Path
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QMessageBox, QPlainTextEdit, QPushButton,
    QVBoxLayout, QWidget,
)

from app.knowledge_v027_a27 import (
    CACHE, LANGUAGE_KEY, PATH_KEY, KnowledgeError, LookupTarget,
    analysis_target, bundle_summary, format_target, lookup,
    note_with_provenance, preferences, suggestion,
)
from settings import load_config
from . import analysis_workspace_v027_a4 as a4
from .noark5_document_workbench_v027_a6 import PSEUDO, save_format_annotation
from .noark5_format_overview_v027_a9 import (
    AnalysisWorkspaceDialogV9, Noark5ControlWorkspaceV9,
)

from .window_layout_v030_a17 import exec_guided


def _label(text, parent=None):
    label = QLabel(text, parent)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


class KnowledgeDialog(QDialog):
    """Explicit, context-bound, read-only lookup. No automatic note or decision."""

    def __init__(self, target: LookupTarget, parent=None, *, insert=False):
        super().__init__(parent)
        self.target = target
        self.result = None
        self.chosen = None
        self._insert = insert
        self.setWindowTitle('Standardtekster - ' + target.reference)
        self.resize(810, 660)
        layout = QVBoxLayout(self)
        layout.addWidget(_label('Felles kunnskapsbase (DAKM) - ' + target.reference))
        layout.addWidget(_label('Faglige forslag. Ingen endring av kontrollresultat, '
                                'regelgrunnlag eller depotgodkjenning.'))
        row = QHBoxLayout()
        self.status = _label('')
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row.addWidget(self.status, 1)
        reload_button = QPushButton('Last inn på nytt', self)
        reload_button.clicked.connect(lambda: self._load(force=True))
        row.addWidget(reload_button)
        layout.addLayout(row)
        self.reference = QPlainTextEdit(self)
        self.reference.setReadOnly(True)
        self.reference.setMaximumHeight(125)
        layout.addWidget(self.reference)
        self.entries = QListWidget(self)
        self.entries.setMaximumHeight(150)
        layout.addWidget(self.entries)
        self.preview = QPlainTextEdit(self)
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        buttons.rejected.connect(self.reject)
        self.use = None
        if insert:
            self.use = buttons.addButton('Sett inn valgt tekst', QDialogButtonBox.ButtonRole.AcceptRole)
            self.use.clicked.connect(self._choose)
            self.use.setEnabled(False)
        layout.addWidget(buttons)
        self.entries.currentRowChanged.connect(self._show_entry)
        self._load()

    def _load(self, *, force=False):
        self.result = None
        self.chosen = None
        self.entries.clear()
        self.reference.clear()
        self.preview.clear()
        if self.use is not None:
            self.use.setEnabled(False)
        try:
            self.result = lookup(self.target, load_config(), force=force)
        except KnowledgeError as exc:
            self.status.setText('Kunnskapsbase utilgjengelig: ' + str(exc))
            return
        result = self.result
        self.status.setText('Språk: ' + result['requested_language'] + ' | Noark: '
                            + (result['noark_version'] or 'ikke relevant')
                            + '\nPakkerevisjon: ' + result['bundle_revision'])
        if not result['found']:
            self.reference.setPlainText('Referansen finnes ikke i den valgte kunnskapspakken.')
            return
        if not result.get('applicable'):
            self.reference.setPlainText('Referansen gjelder ikke valgt Noark-versjon.')
            return
        data = result.get('reference_data') or {}
        definition = result.get('definition') or {}
        self.reference.setPlainText('\n'.join(x for x in (
            result['reference'], str(definition.get('name') or data.get('name') or ''),
            str(definition.get('description') or ''),
            'Kilde-ID: ' + ', '.join(data.get('sources') or []),
        ) if x))
        for i, entry in enumerate(result['entries']):
            text = suggestion(result, i).text
            short = ' '.join(text.split())[:90] or '(Ingen tekst)'
            self.entries.addItem(f'{i + 1}. {short} [{entry["language"]}]')
        if self.entries.count():
            self.entries.setCurrentRow(0)
        else:
            self.preview.setPlainText('Ingen godkjente standardtekster for denne referansen, '
                                      'versjonen og målformen. Utkast finnes ikke i kunnskapspakken.')

    def _show_entry(self, index):
        if self.result is None or not 0 <= index < len(self.result['entries']):
            if self.use is not None:
                self.use.setEnabled(False)
            return
        item = suggestion(self.result, index)
        self.preview.setPlainText(item.text + '\n\n' + item.provenance)
        if self.use is not None:
            self.use.setEnabled(bool(item.text))

    def _choose(self):
        index = self.entries.currentRow()
        if self.result is not None and 0 <= index < len(self.result['entries']):
            chosen = suggestion(self.result, index)
            if chosen.text:
                self.chosen = chosen
                self.accept()


def _open_lookup(parent, target, *, insert=False):
    if target is None:
        QMessageBox.information(parent, 'Standardtekster',
                                'Velg en konkret PUID eller et metadatafelt med kjent Noark-versjon.')
        return None
    dialog = KnowledgeDialog(target, parent, insert=insert)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.chosen
    return None


def _insert_into(parent, target, editor, sources):
    item = _open_lookup(parent, target, insert=True)
    if item is not None:
        # Do not overwrite an existing manually drafted note.
        if editor.toPlainText().strip():
            editor.appendPlainText('\n' + item.text)
        else:
            editor.setPlainText(item.text)
        sources.append(item)


class KnowledgeCommentDialog(a4.AnalyseCommentDialog):
    """Retain scope, type, exact target, identity and original annotation save."""

    def __init__(self, *args, **kwargs):
        self._knowledge_sources = []
        super().__init__(*args, **kwargs)
        button = QPushButton('Sett inn standardtekst...', self)
        button.clicked.connect(self._select_knowledge)
        self.layout().insertWidget(self.layout().indexOf(self.text), button)

    def _select_knowledge(self):
        try:
            target = analysis_target(self.kind, self.payload)
        except KnowledgeError as exc:
            QMessageBox.information(self, 'Standardtekster', str(exc))
            return
        _insert_into(self, target, self.text, self._knowledge_sources)

    def annotation(self):
        target, text, kind = super().annotation()
        return target, note_with_provenance(text, self._knowledge_sources), kind


class FormatReviewDialog(QDialog):
    """The existing review categories and ledger, with explicit text insertion."""
    CHOICES = (
        ('Faglig akseptert som arkivformat i dette uttrekket', 'accepted', 'note'),
        ('Avvik - må beskrives', 'deviation', 'deviation'),
        ('Krever nærmere avklaring', 'clarify', 'question'),
        ('Merknad', '', 'note'), ('Spørsmål', '', 'question'),
        ('Oppfølging', '', 'follow_up'), ('Akseptabelt avvik', '', 'accepted_deviation'),
    )

    def __init__(self, puid, parent=None):
        super().__init__(parent)
        self._knowledge_sources = []
        self.setWindowTitle('Faglig vurdering - ' + PSEUDO.get(puid, puid))
        self.resize(740, 510)
        layout = QVBoxLayout(self)
        layout.addWidget(_label('Velg vurderingstype og skriv eller tilpass begrunnelsen. '
                                'Standardtekst endrer ikke vurderingstype automatisk.'))
        self.kind = QComboBox(self)
        for label, assessment, note_type in self.CHOICES:
            self.kind.addItem(label, (assessment, note_type))
        # Start on a neutral note, not an acceptance.
        self.kind.setCurrentIndex(3)
        layout.addWidget(self.kind)
        button = QPushButton('Sett inn standardtekst...', self)
        layout.addWidget(button)
        self.text = QPlainTextEdit(self)
        self.text.setPlaceholderText('Begrunnelse / merknad')
        layout.addWidget(self.text, 1)
        button.clicked.connect(lambda: _insert_into(self, format_target(puid), self.text,
                                                     self._knowledge_sources))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
        buttons.rejected.connect(self.reject)
        save = buttons.addButton('Lagre vurdering', QDialogButtonBox.ButtonRole.AcceptRole)
        save.clicked.connect(self._validate)
        layout.addWidget(buttons)

    def _validate(self):
        if not self.text.toPlainText().strip():
            QMessageBox.information(self, 'Faglig vurdering', 'Skriv en begrunnelse før lagring.')
            return
        self.accept()

    def values(self):
        assessment, kind = self.kind.currentData()
        return assessment, kind, note_with_provenance(self.text.toPlainText(), self._knowledge_sources)


class Noark5ControlWorkspaceV27(Noark5ControlWorkspaceV9):
    def __init__(self, snapshot, settings=None, parent=None):
        super().__init__(snapshot, settings, parent)
        button = QPushButton('Standardtekster...', self)
        button.setToolTip('Se standardtekster for valgt PUID i den felles kunnskapsbasen.')
        button.clicked.connect(self._open_knowledge)
        # Keep this entry visible even in the A9 compact mode.
        bar = self.layout().itemAt(self.layout().indexOf(self.splitter) - 1).layout()
        if bar is not None:
            bar.insertWidget(max(0, bar.count() - 1), button)
        else:
            self.layout().insertWidget(self.layout().indexOf(self.splitter), button)

    def _open_knowledge(self):
        if not self.meta or self.level.currentData() != 'dokumentfil':
            QMessageBox.information(self, 'Standardtekster', 'Velg dokumentfil / filformat først.')
            return
        _open_lookup(self, format_target(self._active_puid()))

    def _edit_review(self):
        puid = self._active_puid()
        if not puid or not self.meta or self.level.currentData() != 'dokumentfil':
            QMessageBox.information(self, 'Filformat', 'Velg en filtype først.')
            return
        from app.identity_provider import LocalUserProfileIdentityProvider
        user = LocalUserProfileIdentityProvider().current_identity()
        if user is None:
            QMessageBox.information(self, 'Brukerprofil',
                                    'Registrer brukerprofil i Depotvurdering før du vurderer filformat.')
            return
        editor = FormatReviewDialog(puid, self)
        if exec_guided(editor,'review_format',owner=self) != QDialog.DialogCode.Accepted:
            return
        assessment, kind, text = editor.values()
        try:
            save_format_annotation(self.snapshot, self.meta, puid, assessment=assessment,
                                   kind=kind, text=text, user=user)
            self._load_assessment_cache()
            self._show_details()
            self._apply_filter()
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.warning(self, 'Filformatvurdering', str(exc))


class AnalysisWorkspaceDialogV27(AnalysisWorkspaceDialogV9):
    def __init__(self, snapshot, parent=None):
        super().__init__(snapshot, parent)
        self.setObjectName('dwm_analysis_v027_a27')
        button = QPushButton('Standardtekster...', self)
        button.setToolTip('Se felles standardtekster for valgt M-nummer eller PUID.')
        button.clicked.connect(self._open_knowledge)
        self.layout().insertWidget(self.layout().count() - 1, button)

    def _open_knowledge(self):
        selection = self._selection()
        try:
            target = analysis_target(*selection) if selection is not None else None
        except KnowledgeError as exc:
            QMessageBox.information(self, 'Standardtekster', str(exc))
            return
        _open_lookup(self, target)

    def _open_controls(self):
        settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
        Noark5ControlWorkspaceV27(self.snapshot, settings, self).exec()


def install_knowledge_setup():
    # Extend the final Setup decorator, preserving all existing pages and Save.
    module = sys.modules.get('gui_qt.setup_format_v0111_a2')
    if module is None:
        return False
    base = module.DwmSetupDialog
    if getattr(base, '_a27_knowledge_setup', False):
        return True

    class SetupWithKnowledge(base):
        _a27_knowledge_setup = True

        def __init__(self, api, parent=None):
            super().__init__(api, parent)
            _content, form = self._tab('Kunnskapsbase')
            host = QWidget(self)
            stack = QVBoxLayout(host)
            form.addRow(host)
            stack.addWidget(_label('Felles faglige standardtekster fra Digital Archive Knowledge Manager. '
                                   'DWM leser en lokal JSON-pakke; redigering og godkjenning gjøres i DAKM.'))
            row = QHBoxLayout()
            self.knowledge_path = QLineEdit(str(self.settings.get(PATH_KEY, '') or ''), self)
            self.knowledge_path.setPlaceholderText('Velg knowledge-common.json (valgfritt)')
            row.addWidget(self.knowledge_path, 1)
            browse = QPushButton('Velg...', self)
            row.addWidget(browse)
            browse.clicked.connect(self._knowledge_browse)
            clear = QPushButton('Fjern', self)
            clear.clicked.connect(self.knowledge_path.clear)
            row.addWidget(clear)
            stack.addLayout(row)
            self.knowledge_language = QComboBox(self)
            self.knowledge_language.addItem('Bokmål', 'NO-BM')
            self.knowledge_language.addItem('Nynorsk', 'NO-NN')
            idx = self.knowledge_language.findData(self.settings.get(LANGUAGE_KEY, 'NO-BM'))
            self.knowledge_language.setCurrentIndex(max(0, idx))
            stack.addWidget(self.knowledge_language)
            self.knowledge_status = _label('Kontroller pakken før du lagrer Setup.')
            self.knowledge_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            stack.addWidget(self.knowledge_status)
            test = QPushButton('Kontroller / last inn på nytt', self)
            test.clicked.connect(self._knowledge_test)
            stack.addWidget(test)
            stack.addWidget(_label('Tom filsti deaktiverer oppslag. Bare godkjente tekster i valgt '
                                   'målform kan brukes. Manglende pakke hindrer ikke teknisk kontroll.'))
            stack.addStretch(1)
            self.knowledge_path.textChanged.connect(self._knowledge_dirty)
            self.knowledge_language.currentIndexChanged.connect(self._knowledge_dirty)

        def _knowledge_dirty(self, *_):
            self.knowledge_status.setText('Valg endret. Kontroller pakken og lagre Setup.')

        def _knowledge_browse(self):
            current = self.knowledge_path.text().strip()
            if not current:
                sibling = Path(__file__).resolve().parents[2] / 'digital-archive-knowledge-base' / 'local'
                current = str(sibling) if sibling.is_dir() else str(Path.home())
            chosen, _ = QFileDialog.getOpenFileName(self, 'Velg felles kunnskapspakke', current, 'JSON (*.json)')
            if chosen:
                self.knowledge_path.setText(chosen)
                self._knowledge_test()

        def _knowledge_test(self):
            try:
                path, language = preferences({PATH_KEY: self.knowledge_path.text(),
                                              LANGUAGE_KEY: self.knowledge_language.currentData()})
                if not path:
                    self.knowledge_status.setText('Ingen kunnskapspakke valgt.')
                    return
                self.knowledge_status.setText(bundle_summary(CACHE.load(path, force=True), language))
            except KnowledgeError as exc:
                self.knowledge_status.setText('Kunnskapspakke utilgjengelig: ' + str(exc))

        def _updates(self):
            values = super()._updates()
            values.update({PATH_KEY: self.knowledge_path.text().strip(),
                           LANGUAGE_KEY: self.knowledge_language.currentData()})
            return values

    module.DwmSetupDialog = SetupWithKnowledge
    return True


def install_analysis_workspace_v27(window):
    if not getattr(window, '_analysis_v027_a9_installed', False):
        return False
    # The A4 save action resolves this editor at click time; its persistence
    # and target validation are unchanged. This also covers existing links.
    a4.AnalyseCommentDialog = KnowledgeCommentDialog
    window._analysis_dialog_class = AnalysisWorkspaceDialogV27
    window._analysis_v027_a27_installed = True
    return True
