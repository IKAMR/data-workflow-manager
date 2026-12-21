"""A31: one shared professional annotation for a source-bound collection."""
from __future__ import annotations

from collections import Counter
from html import escape
import sqlite3

from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.analysis_annotations_v027_a4 import comment_matches, part_scope
from app.collection_annotations_v027_a31 import (
    CollectionError, FilePopulation, MAX_SELECTED, MetadataPopulation, PAGE_SIZE,
    REVIEW_TYPES, collection_export_rows, describe_collection, file_collection_applies_to_part, file_collection_contains,
    file_collection_current, metadata_member_marks, open_metadata_population,
    save_collection, scope_text,
)
from app.knowledge_v027_a27 import KnowledgeError, analysis_target, format_target
from .knowledge_v027_a27 import _insert_into, _label
from .workshop_analysis_v027_a29 import AnalysisWorkspaceDialogV29, Noark5ControlWorkspaceV29

from .window_layout_v030_a17 import exec_guided


class CollectionDialog(QDialog):
    """A bounded page browser; checkmarks survive pagination and search.

    Search locates rows, but never silently changes an all/value selector.
    The final count and scope are shown before a single explicit save.
    """
    def __init__(self, population, lookup_target, parent=None, *, initial_ids=()):
        super().__init__(parent)
        self.pop, self.lookup_target = population, lookup_target
        self.sources = []
        self.descriptor = None
        self._checked = set(initial_ids)
        self._page = 0
        self._total = 0
        self._rendering = False
        self._page_ok = False
        self._rows = []
        self._metadata = isinstance(population, MetadataPopulation)
        self.setWindowTitle('Felles samlingsmerknad – ' + population.key)
        self.setSizeGripEnabled(True)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1040, 760)
        self.setMinimumSize(690, 520)
        layout = QVBoxLayout(self)
        scope = scope_text(population.scope)
        if not self._metadata and population.scope != 'extract':
            scope += ' (bare entydig XML-koblede filer)'
        layout.addWidget(_label(f'{population.key} · {scope} · {population.count} '
                                + ('lagrede avviksforekomster' if self._metadata else 'filer i inventaret'), self))
        layout.addWidget(_label('Én merknad lagres for samlingen. Ingen nye tekniske funn eller depotgodkjenning. '
                                'Søk og sidebytte endrer ikke samlingens omfang.', self))
        row = QHBoxLayout()
        row.addWidget(QLabel('Utvalg:', self))
        self.mode = QComboBox(self)
        self.mode.addItem('Alle avviksforekomster' if self._metadata else 'Alle filer i PUID-gruppen', 'all')
        if self._metadata and population.groups:
            self.mode.addItem('Én verdigruppe', 'value')
        self.mode.addItem('Avmerkede enkeltforekomster' if self._metadata else 'Avmerkede enkeltfiler', 'selected')
        self.mode.setCurrentIndex(self.mode.findData('selected') if initial_ids else 0)
        row.addWidget(self.mode, 1)
        self.group = QComboBox(self)
        for value, n in population.groups:
            self.group.addItem((value or '(tom verdi)') + f' ({n})', value)
        row.addWidget(self.group, 1)
        layout.addLayout(row)
        split = QSplitter(Qt.Orientation.Vertical, self)
        list_panel = QWidget(split)
        browser = QVBoxLayout(list_panel)
        browser.setContentsMargins(0, 0, 0, 0)
        searchrow = QHBoxLayout()
        self.search = QLineEdit(list_panel)
        self.search.setPlaceholderText('Søk i dokumentsti, verdi, objekt eller arkivdel')
        self.search.setClearButtonEnabled(True)
        self.search.setMaxLength(240)
        self.search.returnPressed.connect(self._restart)
        self.search.editingFinished.connect(self._restart)
        searchrow.addWidget(self.search, 1)
        search = QPushButton('Søk', list_panel)
        search.clicked.connect(self._restart)
        searchrow.addWidget(search)
        self.mark_page = QPushButton('Merk siden', list_panel)
        self.mark_page.clicked.connect(self._mark_page)
        searchrow.addWidget(self.mark_page)
        self.clear = QPushButton('Fjern alle merker', list_panel)
        self.clear.clicked.connect(self._clear)
        searchrow.addWidget(self.clear)
        browser.addLayout(searchrow)
        self.table = QTableWidget(0, 5, list_panel)
        self.table.setObjectName('v027_a31_collection_members')
        self.table.setHorizontalHeaderLabels(('Velg', 'Verdi' if self._metadata else 'Relativ dokumentsti',
                                               'Objekt-ID', 'Arkivdel', 'Kilde / format'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        for i, width in enumerate((56, 320, 180, 155, 240)):
            self.table.setColumnWidth(i, width)
        self.table.itemChanged.connect(self._changed)
        browser.addWidget(self.table, 1)
        nav = QHBoxLayout()
        self.prev = QPushButton('← Forrige side', list_panel)
        self.prev.clicked.connect(lambda: self._step(-1))
        nav.addWidget(self.prev)
        self.page_info = _label('', list_panel)
        nav.addWidget(self.page_info, 1)
        self.next = QPushButton('Neste side →', list_panel)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        self.next.clicked.connect(lambda: self._step(1))
        nav.addWidget(self.next)
        browser.addLayout(nav)
        split.addWidget(list_panel)
        edit_panel = QWidget(split)
        edit = QVBoxLayout(edit_panel)
        edit.setContentsMargins(0, 0, 0, 0)
        reviewrow = QHBoxLayout()
        reviewrow.addWidget(QLabel('Faglig vurdering:', edit_panel))
        self.review = QComboBox(edit_panel)
        for label, code, _kind in REVIEW_TYPES:
            self.review.addItem(label, code)
        reviewrow.addWidget(self.review, 1)
        standard = QPushButton('Sett inn standardtekst fra DAKM…', edit_panel)
        standard.setEnabled(lookup_target is not None)
        standard.clicked.connect(self._standardtext)
        reviewrow.addWidget(standard)
        edit.addLayout(reviewrow)
        self.text = QPlainTextEdit(edit_panel)
        self.text.setPlaceholderText('Skriv én felles merknad eller begrunnelse for valgte forekomster')
        edit.addWidget(self.text, 1)
        self.summary = _label('', edit_panel)
        self.summary.setStyleSheet('font-weight: 600;')
        edit.addWidget(self.summary)
        split.addWidget(edit_panel)
        split.setChildrenCollapsible(False)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        layout.addWidget(split, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        buttons.rejected.connect(self.reject)
        self.save = buttons.addButton('Lagre én samlingsmerknad…', QDialogButtonBox.ButtonRole.AcceptRole)
        self.save.clicked.connect(self._validate)
        layout.addWidget(buttons)
        self.mode.currentIndexChanged.connect(self._restart)
        self.group.currentIndexChanged.connect(self._restart)
        self.review.currentIndexChanged.connect(self._update_summary)
        self.text.textChanged.connect(self._update_summary)
        self._restart()

    def _standardtext(self):
        _insert_into(self, self.lookup_target, self.text, self.sources)

    def _mode(self):
        return self.mode.currentData()

    def _value(self):
        return self.group.currentData() if self._mode() == 'value' else None

    def _selected_count(self):
        mode = self._mode()
        if mode == 'selected':
            return len(self._checked)
        if mode == 'value':
            return dict(self.pop.groups).get(self._value(), 0)
        return self.pop.count

    def _restart(self, *_):
        self._page = 0
        self._fill()

    def _step(self, delta):
        self._page = max(0, self._page + delta)
        self._fill()

    def _fill(self):
        self.group.setVisible(self._mode() == 'value')
        selected_mode = self._mode() == 'selected'
        self.mark_page.setEnabled(selected_mode)
        self.clear.setEnabled(selected_mode)
        self._page_ok = False
        try:
            self._rows, self._total = self.pop.page(self._page, search=self.search.text().strip(), value=self._value())
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            self._rows, self._total = [], 0
            self.page_info.setText('Kan ikke lese samlingsgrunnlag: ' + str(exc))
            self.table.setRowCount(0)
            self.save.setEnabled(False)
            return
        self._rendering = True
        try:
            with QSignalBlocker(self.table):
                self.table.setRowCount(len(self._rows))
                for i, row in enumerate(self._rows):
                    mark = QTableWidgetItem('')
                    if selected_mode:
                        mark.setFlags(mark.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                        mark.setCheckState(Qt.CheckState.Checked if row['id'] in self._checked else Qt.CheckState.Unchecked)
                    else:
                        mark.setFlags(mark.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
                        mark.setText('✓')
                    mark.setData(Qt.ItemDataRole.UserRole, row['id'])
                    self.table.setItem(i, 0, mark)
                    for col, value in enumerate((row['value'], row['context'], row['part'], row['source']), 1):
                        item = QTableWidgetItem(str(value or '–'))
                        item.setToolTip(str(value or '–'))
                        self.table.setItem(i, col, item)
        finally:
            self._rendering = False
        self._page_ok = True
        pages = max(1, (self._total+PAGE_SIZE-1)//PAGE_SIZE)
        self.page_info.setText(f'{self._total} treff · side {self._page+1} av {pages}')
        self.prev.setEnabled(self._page > 0)
        self.next.setEnabled(self._page+1 < pages)
        self._update_summary()

    def _changed(self, item):
        if self._rendering or item.column() != 0 or self._mode() != 'selected':
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if item.checkState() == Qt.CheckState.Checked:
            if key not in self._checked and len(self._checked) >= MAX_SELECTED:
                with QSignalBlocker(self.table):
                    item.setCheckState(Qt.CheckState.Unchecked)
                QMessageBox.information(self, 'Utvalg', f'Maks {MAX_SELECTED} håndplukkede forekomster. Bruk hele gruppen for større samlinger.')
            else:
                self._checked.add(key)
        else:
            self._checked.discard(key)
        self._update_summary()

    def _mark_page(self):
        keys = {row['id'] for row in self._rows}
        if len(self._checked | keys) > MAX_SELECTED:
            QMessageBox.information(self, 'Utvalg', f'Maks {MAX_SELECTED} håndplukkede forekomster.')
            return
        self._checked.update(keys)
        self._fill()

    def _clear(self):
        self._checked.clear()
        self._fill()

    def _update_summary(self, *_):
        n = self._selected_count()
        text = f'{n} berørte ' + ('forekomster' if self._metadata else 'filer') + ' · én lagret merknad'
        if self._mode() == 'selected':
            text += ' · merker beholdes ved søk og sidebytte'
        else:
            text += ' · søk er bare navigasjon'
        if not self._metadata and (self.pop.scope != 'extract' or self._mode() != 'all'):
            text += '\nAvgrenset samling – endrer ikke faglig status for hele PUID-gruppen.'
        self.summary.setText(text)
        self.save.setEnabled(self._page_ok and n > 0 and bool(self.text.toPlainText().strip()))

    def _validate(self):
        try:
            descriptor = self.pop.select(self._mode(), value=self._value(), ids=tuple(self._checked))
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Samlingsmerknad', str(exc))
            return
        if not self.text.toPlainText().strip():
            return
        details = describe_collection({'collection': {**descriptor, 'review': self.review.currentData()}})
        answer = QMessageBox.question(self, 'Bekreft omfang',
            f'Lagre én felles merknad for {self.pop.key}?\n\n{details}\n\n'
            'Kildegrunnlaget og tidligere kommentarer beholdes. Ingen formell godkjenning.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.descriptor = descriptor
            self.accept()

    def save_with_user(self, user):
        return save_collection(self.pop, self.descriptor, review=self.review.currentData(),
                               text=self.text.toPlainText(), user=user, sources=self.sources)


def _append_html(browser, html):
    cursor = browser.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    cursor.insertHtml(html)


def _add_cross_reference_action(window, anchor, old_action):
    # Keep A28's separate cross-reference operation, but label it as such.
    # The original Felles merknad button now calls the A31 virtual method.
    for button in window.findChildren(QPushButton):
        if button.text() == 'Felles merknad…':
            button.setText('Samlingsmerknad…')
            button.setToolTip('Én felles merknad for forekomster eller filer i valgt kontroll/PUID.')
    action = QPushButton('Gjenbruk standardtekst på flere referanser…', window)
    action.setToolTip('A28: separate merknader på flere kompatible referanser; ikke én samling.')
    action.clicked.connect(lambda _checked=False: old_action())
    row = QHBoxLayout()
    row.addWidget(action)
    row.addStretch(1)
    window.layout().insertLayout(window.layout().indexOf(anchor), row)


class Noark5ControlWorkspaceV31(Noark5ControlWorkspaceV29):
    def __init__(self, snapshot, settings=None, parent=None, *, initial_puid=''):
        self._a31_ready = False
        self._a31_initial_puid = initial_puid
        self._a31_records = ()
        super().__init__(snapshot, settings, parent)
        self.setObjectName('dwm_noark5_controls_v027_a31')
        _add_cross_reference_action(self, self.splitter, super()._reuse_current)
        self._a31_ready = True

    def _finished(self):
        super()._finished()
        if self._a31_initial_puid and self.meta and not self._copy_mode and not self._close_later:
            puid, self._a31_initial_puid = self._a31_initial_puid, ''
            self._preferred_puid = puid
            self.search.setText(puid)
            self._show_groups()

    def _load_assessment_cache(self):
        super()._load_assessment_cache()
        from noark5_workflow.analysis.depot_annotations import list_depot_annotations
        self._a31_records = tuple(list_depot_annotations(self.snapshot.report_path, view_id='analysis'))
        self._scope_collection_cache()

    def _scope_collection_cache(self):
        from app.document_scope_v027_a29 import format_notes
        if not self.meta:
            return
        # Legacy records retain their existing whole-PUID semantics. New
        # scoped records count only for the evidence/part they cover.
        part = self._part()
        visible = []
        for record in self._a31_records:
            data = record.get('collection')
            if isinstance(data, dict) and data.get('domain') == 'format':
                if not file_collection_applies_to_part(record, self.meta, part):
                    continue
            visible.append(record)
        self._a29_notes = format_notes(visible, self.meta['run_raw_sha256'])
        self._assessment_cache = {puid: state['decision'] for puid, state in self._a29_notes.items()
                                  if state['decision']}

    def _scope_changed(self, *_):
        if self._a31_ready and self.meta:
            self._scope_collection_cache()
        super()._scope_changed(*_)

    def _reuse_current(self, *_):
        self._edit_review()

    def _edit_review(self, *_):
        puid = self._active_puid()
        if self._worker_running() or not puid or not self.meta or self.level.currentData() != 'dokumentfil':
            QMessageBox.information(self, 'Samlingsmerknad', 'Velg en filtype eller dokumentfil i PUID-oversikten.')
            return
        part = self._part()
        scope = 'part:' + part if part else 'extract'
        try:
            pop = FilePopulation(self.snapshot, self.meta, puid, scope)
            initial_ids = ()
            if self._format_mode == 'files':
                at = self.files.currentRow()
                if not 0 <= at < len(self._rows):
                    raise CollectionError('Velg en konkret dokumentfil eller gå tilbake til PUID-gruppene.')
                initial_ids = (self._rows[at]['id'],)
            editor = CollectionDialog(pop, format_target(puid), self, initial_ids=initial_ids)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Samlingsmerknad', str(exc))
            return
        if exec_guided(editor,"review_collection",owner=self) != QDialog.DialogCode.Accepted:
            return
        from app.identity_provider import LocalUserProfileIdentityProvider
        user = LocalUserProfileIdentityProvider().current_identity()
        if user is None:
            QMessageBox.information(self, 'Brukerprofil', 'Registrer brukerprofil i Depotvurdering før du lagrer faglig vurdering.')
            return
        try:
            editor.save_with_user(user)
            self._load_assessment_cache()
            self._show_details()
            self._apply_filter()
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Samlingsmerknad', str(exc))

    def _show_details(self):
        super()._show_details()
        if not self._a31_ready or not self.meta or self.level.currentData() != 'dokumentfil':
            return
        puid = self._active_puid()
        if not puid:
            return
        from app.noark5_document_workbench_v027_a6 import format_annotations
        try:
            records = collection_export_rows(format_annotations(self.snapshot, self.meta, puid))
        except (ValueError, OSError):
            return
        if not records:
            return
        row = None
        if self._format_mode == 'files' and 0 <= self.files.currentRow() < len(self._rows):
            row = self._rows[self.files.currentRow()]
        from app.document_scope_v027_a29 import professional_display
        html = ('<hr><h4>Samlinger – presist omfang</h4><p><b>Gjeldende faglig status i valgt omfang:</b> ' +
                escape(professional_display(self._assessment_cache.get(puid, ''), self._a29_notes.get(puid))) + '</p>')
        for record in records[-30:]:
            current = file_collection_current(record, self.meta)
            label = describe_collection(record)
            state = 'Historisk grunnlag – må vurderes på nytt' if not current else 'Lagret samlingsvurdering'
            if current and row is not None:
                state = 'Gjelder valgt fil' if file_collection_contains(record, self.meta, row) else 'Gjelder ikke valgt fil'
            elif current and self._part() and not file_collection_applies_to_part(record, self.meta, self._part()):
                state = 'Gjelder annen arkivdel'
            html += ('<p><b>' + escape(label) + '</b><br>' + escape(state) + ' · ' +
                     escape(str(record.get('created_at') or '')) + '<br>' +
                     escape(str(record.get('text') or '')[:180]) + '</p>')
        _append_html(self.details, html)


class AnalysisWorkspaceDialogV31(AnalysisWorkspaceDialogV29):
    def __init__(self, snapshot, parent=None):
        self._a31_ready = False
        self._a31_marks = Counter()
        super().__init__(snapshot, parent)
        self.setObjectName('dwm_analysis_v027_a31')
        _add_cross_reference_action(self, self.content_split, super()._reuse_current)
        self._a31_ready = True
        self._refresh()

    def _open_controls(self, initial_puid=''):
        settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
        Noark5ControlWorkspaceV31(self.snapshot, settings, self,
                                  initial_puid=initial_puid if isinstance(initial_puid, str) else '').exec()
        self._read_annotations(self.snapshot)
        self._reload_dakm()

    def _reuse_current(self, *_):
        selection = self._selection()
        if selection is None or self._a4_error:
            QMessageBox.information(self, 'Samlingsmerknad', 'Velg en metadatakontroll eller PUID med tilgjengelig evidens.')
            return
        kind, payload = selection
        if kind == 'format':
            self._open_controls(str(payload.get('puid') or ''))
            return
        if kind != 'metadata':
            QMessageBox.information(self, 'Samlingsmerknad', 'Samlingsvalg gjelder metadatakontroller og dokumentfiler. Bruk Kommentarer for andre delresultater.')
            return
        try:
            part_index = self._part_index()
            scope = 'extract' if part_index is None else part_scope(self.snapshot, part_index)
            if not scope:
                raise CollectionError('Valgt arkivdel mangler entydig ID. Ingen utvidelse til hele uttrekket.')
            pop = open_metadata_population(self.snapshot, payload['metadata_id'], scope)
            try:
                target = analysis_target('metadata', payload)
            except KnowledgeError:
                target = None  # Fritekst is independent of DAKM availability.
            editor = CollectionDialog(pop, target, self)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Samlingsmerknad', str(exc))
            return
        if exec_guided(editor,"review_collection",owner=self) != QDialog.DialogCode.Accepted:
            return
        user = self._identity()
        if user is None:
            return
        try:
            editor.save_with_user(user)
            self._read_annotations(self.snapshot)
            self._refresh()
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Samlingsmerknad', str(exc))

    def _detail_changed(self):
        self._a31_marks = Counter()
        selection = self._selection() if self._a31_ready else None
        scope = None
        if selection and selection[0] == 'metadata' and not self._a4_error:
            part_index = self._part_index()
            scope = 'extract' if part_index is None else part_scope(self.snapshot, part_index)
            if scope:
                try:
                    self._a31_marks = metadata_member_marks(self.snapshot, self._a4_comments,
                                                           selection[1]['metadata_id'], scope)
                except (ValueError, TypeError, KeyError):
                    pass
        super()._detail_changed()
        if not scope or not selection:
            return
        matches = comment_matches(self.snapshot, selection[0], selection[1], self._part_index(), self._a4_comments)
        records = collection_export_rows(note for _, note in matches)
        if records:
            html = '<hr><h4>Samlinger – presist omfang</h4>'
            for record in records[-30:]:
                html += ('<p><b>' + escape(describe_collection(record)) + '</b><br>' +
                         escape(str(record.get('created_at') or '')) + ' · ' +
                         escape(str(record.get('text') or '')[:180]) + '</p>')
            _append_html(self.detail, html)
            self._sync_popup()

    def _item_marker(self, kind, payload, finding):
        marker = super()._item_marker(kind, payload, finding)
        n = self._a31_marks.get(str(finding.get('finding_uid') or ''), 0)
        if n:
            marker += (' · ' if marker else '') + f'↳ 💬 {n} samling' + ('er' if n != 1 else '')
        return marker


def install_analysis_workspace_v31(window):
    if not getattr(window, '_analysis_v027_a29_installed', False):
        return False
    window._analysis_dialog_class = AnalysisWorkspaceDialogV31
    window._analysis_v027_a31_installed = True
    return True
