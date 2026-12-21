"""A28: advisory status, composable filters and explicitly scoped reuse.

Extend the A27 surfaces; leave A9 file index/copy and A4 review rules intact.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton,
    QTableWidgetItem, QVBoxLayout,
)

from app.knowledge_v027_a27 import KnowledgeError, analysis_target, format_target
from app.knowledge_v027_a28 import (
    FILTERS, MAX_REUSE_TARGETS, Availability, KnowledgeView, known_version, matches_status,
    save_reuse,
)
from app.analysis_annotations_v027_a4 import comment_matches, control_context, make_target, save_comment
from settings import load_config
from .knowledge_v027_a27 import (
    AnalysisWorkspaceDialogV27, Noark5ControlWorkspaceV27, KnowledgeCommentDialog, PSEUDO,
    _label, save_format_annotation,
)

from .window_layout_v030_a17 import exec_guided


def _combo(parent, options):
    combo = QComboBox(parent)
    for label, key in options:
        combo.addItem(label, key)
    return combo


def _button(parent, label, action):
    button = QPushButton(label, parent)
    button.clicked.connect(action)
    return button


def _view(prior=None, *, force=False):
    current = KnowledgeView(load_config(), force=force)
    if not force and prior is not None and current.stamp == prior.stamp:
        return prior
    return current


def _report_version(snapshot):
    # Use the same persisted delivery-control version as a27; do not guess.
    return known_version((snapshot.report.get('delivery_validation') or {}).get('version'))


def _status_cell(status):
    item = QTableWidgetItem(status.label)
    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    item.setToolTip(status.reason or status.label)
    return item


def _append_status(browser, status, view):
    cursor = browser.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    cursor.insertHtml('<hr><h4>DAKM – standardtekst</h4><p>'
                      + escape(status.label) + '<br>' + escape(view.status_text)
                      + ('<br>' + escape(status.reason) if status.reason else '')
                      + '</p><p>Faglig støtte, ikke kontrollstatus eller vedtak.</p>')


class KnowledgeCatalogueDialog(QDialog):
    """Reference-only browser: no automatic binding of catalogue rows to Work."""
    DATASET_NAMES = {
        'pronom': 'PRONOM / PUID', 'metadata': 'Noark-metadata',
        'tests': 'Tester og kontroller', 'valuesets': 'Verdisett',
        'values': 'Verdier', 'review': 'Vurderingstemaer',
        'requirements': 'Krav', 'workflow': 'Arbeidsflyt',
        'concepts': 'Begreper', 'identification': 'Identifikasjon',
        'policies': 'Retningslinjer',
    }

    def __init__(self, snapshot, parent=None):
        super().__init__(parent)
        self.view = None
        self.setWindowTitle('DAKM – kunnskapskatalog')
        self.resize(900, 700)
        layout = QVBoxLayout(self)
        layout.addWidget(_label('Oppslag i felles katalog. Kun lesing; et katalogtreff er ikke '
                                'et funn eller en faglig vurdering av uttrekket.'))
        self.status = _label('')
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.dataset = QComboBox(self)
        row.addWidget(self.dataset, 2)
        self.search = QLineEdit(self)
        self.search.setPlaceholderText('Søk i eksakt referanse-ID eller navn')
        row.addWidget(self.search, 3)
        row.addWidget(_button(self, 'Last inn på nytt', self._reload))
        layout.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel('Oppslagsversjon:'))
        self.version = _combo(self, [('Uavklart / generelle referanser', ''),
                                     ('Noark 5 v3.1', 'noark.5.3.1'),
                                     ('Noark 5 v4.0', 'noark.5.4.0'),
                                     ('Noark 5 v5.0', 'noark.5.5.0')])
        self.version.setCurrentIndex(max(0, self.version.findData(_report_version(snapshot) or '')))
        row.addWidget(self.version, 2)
        self.filter = _combo(self, FILTERS)
        row.addWidget(self.filter, 2)
        layout.addLayout(row)
        self.rows = QListWidget(self)
        layout.addWidget(self.rows, 2)
        self.preview = QPlainTextEdit(self)
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview, 3)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        self.dataset.currentIndexChanged.connect(self._fill)
        self.search.textChanged.connect(self._fill)
        self.version.currentIndexChanged.connect(self._fill)
        self.filter.currentIndexChanged.connect(self._fill)
        self.rows.currentItemChanged.connect(self._preview)
        self._reload()

    def _reload(self, *_):
        self.view = _view(force=True)
        dataset = self.dataset.currentData() or ''
        with QSignalBlocker(self.dataset):
            self.dataset.clear()
            self.dataset.addItem('Alle datasett', '')
            if self.view.bundle is not None:
                keys = sorted({r['dataset'] for r in self.view.bundle.refs.values()})
                for key in keys:
                    self.dataset.addItem(self.DATASET_NAMES.get(key, key), key)
            self.dataset.setCurrentIndex(max(0, self.dataset.findData(dataset)))
        self._fill()

    def _lookup(self, ref):
        try:
            target = self.view.target_for_reference(ref, self.version.currentData())
            return target, self.view.availability(target)
        except KnowledgeError as exc:
            return None, Availability('version', reason=str(exc))

    def _fill(self, *_):
        if self.view is None:
            return
        selected = self.rows.currentItem()
        prior = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        selected_row = -1
        with QSignalBlocker(self.rows):
            self.rows.clear()
            for r in self.view.rows(self.dataset.currentData() or '', self.search.text()):
                ref = r['reference']
                _, status = self._lookup(ref)
                if not matches_status(status.status, self.filter.currentData()):
                    continue
                item = QListWidgetItem(f'{ref}  |  {r["name"]}  |  {status.label}')
                item.setData(Qt.ItemDataRole.UserRole, ref)
                self.rows.addItem(item)
                if ref == prior:
                    selected_row = self.rows.count() - 1
            if self.rows.count():
                self.rows.setCurrentRow(max(0, selected_row))
        self.status.setText(self.view.status_text + f' · {self.rows.count()} referanser')
        self._preview(self.rows.currentItem())

    def _preview(self, item, *_):
        if item is None or self.view.bundle is None:
            self.preview.setPlainText(self.view.status_text)
            return
        ref = item.data(Qt.ItemDataRole.UserRole)
        data = self.view.bundle.refs[ref]
        target, status = self._lookup(ref)
        lines = [ref, data['name'], 'Kilde-ID: ' + ', '.join(data['sources']),
                 'Tilgjengelige Noark-versjoner: ' + (', '.join(data['available_versions']) or 'Generell'),
                 status.label]
        if status.reason:
            lines.append(status.reason)
        if target is not None:
            try:
                result = self.view.result(target)
                definition = result.get('definition') or {}
                if definition.get('description'):
                    lines.append(str(definition['description']))
                for choice in self.view.choices(target):
                    lines.extend(('', choice.item.text, choice.item.provenance))
            except KnowledgeError as exc:
                lines.append(str(exc))
        self.preview.setPlainText('\n'.join(lines))


class ReuseDialog(QDialog):
    """Select one approved assessment and explicitly mark each actual target."""

    def __init__(self, view, source, candidates, scope_text, parent=None):
        super().__init__(parent)
        self.view = view
        self.candidates = candidates
        self.sources = view.choices(source)
        self.compatible = {}
        self.selected = ()
        self._target_keys = []
        self.setWindowTitle('Bruk standardtekst som felles merknad')
        self.resize(820, 660)
        layout = QVBoxLayout(self)
        layout.addWidget(_label(scope_text + '\nKun merknader; ingen automatisk faglig aksept. '
                                'Bare referanser som samme godkjente DAKM-vurdering uttrykkelig omfatter.'))
        self.source = QComboBox(self)
        for i, choice in enumerate(self.sources):
            self.source.addItem(f'{i+1}. {" ".join(choice.item.text.split())[:120]}', i)
        layout.addWidget(self.source)
        self.provenance = _label('')
        layout.addWidget(self.provenance)
        layout.addWidget(_label('Merk eksplisitt målene som skal få merknaden (maks 50).'))
        self.targets = QListWidget(self)
        layout.addWidget(self.targets, 2)
        self.text = QPlainTextEdit(self)
        self.text.setPlaceholderText('Tilpass merknaden før lagring')
        layout.addWidget(self.text, 2)
        self.count = _label('')
        layout.addWidget(self.count)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.rejected.connect(self.reject)
        save = buttons.addButton('Lagre merknader…', QDialogButtonBox.ButtonRole.AcceptRole)
        save.clicked.connect(self._validate)
        layout.addWidget(buttons)
        self.source.currentIndexChanged.connect(self._fill)
        self.targets.itemChanged.connect(self._update_count)
        self._fill()

    def _fill(self, *_):
        with QSignalBlocker(self.targets):
            self.targets.clear()
            self._target_keys = []
            i = self.source.currentIndex()
            if not 0 <= i < len(self.sources):
                self.compatible = {}
                self.text.clear()
                self.provenance.setText('Ingen godkjente standardtekster på valgt målform.')
            else:
                choice = self.sources[i]
                self.compatible = self.view.compatible(choice, self.candidates)
                self.provenance.setText(choice.item.provenance)
                self.text.setPlainText(choice.item.text)
                for target in self.compatible:
                    item = QListWidgetItem(self.candidates[target])
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Unchecked)
                    self._target_keys.append(target)
                    self.targets.addItem(item)
        self._update_count()

    def _checked(self):
        return tuple(self._target_keys[i]
                     for i in range(self.targets.count())
                     if self.targets.item(i).checkState() == Qt.CheckState.Checked)

    def _update_count(self, *_):
        self.count.setText(f'{len(self._checked())} valgt av {self.targets.count()} kompatible mål')

    def _validate(self):
        selected = self._checked()
        if not 1 <= len(selected) <= MAX_REUSE_TARGETS or not self.text.toPlainText().strip():
            QMessageBox.information(self, 'Felles merknad', 'Velg 1–50 mål og skriv en merknad.')
            return
        answer = QMessageBox.question(self, 'Bekreft felles merknad',
                                      f'Lagre {len(selected)} separate Work-merknader til følgende mål?\n\n'
                                      + '\n'.join(self.candidates[t] for t in selected),
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.selected = selected
            self.accept()

    def values(self):
        return self.sources[self.source.currentIndex()], self.selected, self.text.toPlainText()


def _reuse(parent, view, source, candidates, scope_text, user_provider, writer):
    if source is None or view.availability(source).status != 'available':
        QMessageBox.information(parent, 'Felles merknad', 'Velg et delresultat med godkjent standardtekst.')
        return False
    try:
        editor = ReuseDialog(view, source, candidates, scope_text, parent)
        if exec_guided(editor,"review_reuse_note",owner=parent) != QDialog.DialogCode.Accepted:
            return False
        choice, targets, text = editor.values()
        user = user_provider()
        if user is None:
            return False
        # Recheck after the modal dialog. Never substitute a new revision,
        # language or even identical wording from a different assessment.
        latest = _view(force=True)
        if latest.stamp != view.stamp:
            raise KnowledgeError('Kunnskapspakke eller språk er endret. Ingen merknader lagret. Last inn på nytt.')
        result = save_reuse(latest, choice, targets, text,
                            lambda target, note: writer(target, note, user))
    except (KnowledgeError, OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        QMessageBox.warning(parent, 'Felles merknad', str(exc))
        return False
    if result.failed is not None:
        QMessageBox.warning(parent, 'Delvis lagring – ingen automatisk gjentakelse',
                            'Lagret: ' + (', '.join(candidates[t] for t in result.saved) or 'ingen')
                            + '\nFeil ved: ' + candidates[result.failed] + '\n' + result.error
                            + '\nIkke forsøkt: ' + (', '.join(candidates[t] for t in result.remaining) or 'ingen')
                            + '\nKontroller Work-historikken før eventuell ny lagring.')
    else:
        QMessageBox.information(parent, 'Felles merknad', f'{len(result.saved)} separate merknader lagret i Work.')
    return bool(result.saved) or result.failed is not None


class KnowledgeCommentDialogV28(KnowledgeCommentDialog):
    """A27's single-reference advice must not become an inherited area note."""

    def _select_knowledge(self):
        if self.level.currentData() == 'area':
            QMessageBox.information(self, 'Standardtekster',
                                    'Velg delresultat, verdigruppe eller enkeltforekomst. '
                                    'En referansespesifikk tekst gjelder ikke automatisk hele hovedområdet.')
            return
        super()._select_knowledge()

    def _validate(self):
        if self._knowledge_sources and self.level.currentData() == 'area':
            QMessageBox.information(self, 'Standardtekster',
                                    'Standardteksten kan ikke lagres som arvet hovedområdemerknad. '
                                    'Velg et konkret delresultat eller avbryt.')
            return
        super()._validate()


class Noark5ControlWorkspaceV28(Noark5ControlWorkspaceV27):
    def __init__(self, snapshot, settings=None, parent=None):
        self._a28_ready = False
        self._a28_view = None
        super().__init__(snapshot, settings, parent)
        self.setObjectName('dwm_noark5_controls_v027_a28')
        self.status_filter.addItem('Med faglig vurdering', 'reviewed')
        self.group_table.setColumnCount(11)
        self.group_table.setHorizontalHeaderItem(10, QTableWidgetItem('Standardtekst'))
        self.group_table.horizontalHeaderItem(10).setToolTip('Godkjente DAKM-tekster på valgt målform; bruk eget filter.')
        self.group_table.setColumnWidth(10, 190)
        bar = QHBoxLayout()
        bar.addWidget(QLabel('Standardtekst:'))
        self.a28_filter = _combo(self, FILTERS)
        self.a28_filter.setToolTip('Gjelder PUID-grupper, også ved kopiering av filtrert utvalg.')
        bar.addWidget(self.a28_filter, 1)
        bar.addWidget(_button(self, 'Felles merknad…', self._reuse_current))
        bar.addWidget(_button(self, 'Kunnskapskatalog…', self._catalogue))
        bar.addWidget(_button(self, 'Oppdater DAKM', self._reload_dakm))
        self.layout().insertLayout(self.layout().indexOf(self.splitter), bar)
        self.a28_status = _label('')
        self.layout().insertWidget(self.layout().indexOf(self.splitter), self.a28_status)
        self.a28_filter.currentIndexChanged.connect(self._change_knowledge_filter)
        self._a28_ready = True
        self._reload_dakm()

    def _load_dakm(self, *, force=False):
        self._a28_view = _view(self._a28_view, force=force)
        self.a28_status.setText(self._a28_view.status_text)

    def _reload_dakm(self, *_):
        self._load_dakm(force=True)
        self._update_page()
        self._show_details()

    def _change_knowledge_filter(self, *_):
        self._group_page = 0
        if self._format_mode == 'files':
            self._back_to_groups()
        else:
            self._show_groups()

    def _selected_formats(self):
        chosen = super()._selected_formats()
        if not self._a28_ready:
            return chosen
        if self.status_filter.currentData() == 'reviewed':
            chosen = tuple(p for p in chosen if self._assessment_cache.get(p) in ('accepted', 'deviation', 'clarify'))
        if self._a28_view is not None:
            key = self.a28_filter.currentData()
            if key != 'all':
                chosen = tuple(p for p in chosen if matches_status(self._a28_view.format_status(p).status, key))
        return chosen

    def _sort_main(self, column):
        if self._a28_ready and column == 10:
            # Existing A9 sorter has exactly ten columns. Do not pass an invalid index.
            self.a28_filter.showPopup()
            return
        return super()._sort_main(column)

    def _show_groups(self):
        if self._a28_ready:
            self._load_dakm()
        super()._show_groups()
        if not self._a28_ready or not self.meta or self.level.currentData() != 'dokumentfil':
            return
        with QSignalBlocker(self.group_table):
            for row, group in enumerate(self._group_rows):
                cell = _status_cell(self._a28_view.format_status(group['puid']))
                cell.setData(Qt.ItemDataRole.UserRole, group['puid'])
                self.group_table.setItem(row, 10, cell)

    def _show_details(self):
        super()._show_details()
        if self._a28_ready and self._a28_view is not None and self.meta and self.level.currentData() == 'dokumentfil':
            _append_status(self.details, self._a28_view.format_status(self._active_puid()), self._a28_view)

    def _catalogue(self, *_):
        KnowledgeCatalogueDialog(self.snapshot, self).exec()
        self._reload_dakm()

    def _reuse_current(self, *_):
        if self._worker_running() or not self.meta or self.level.currentData() != 'dokumentfil' or self._format_mode != 'groups':
            QMessageBox.information(self, 'Felles merknad', 'Velg en PUID-gruppe i PUID-oversikten først.')
            return
        from app.identity_provider import LocalUserProfileIdentityProvider
        source = format_target(self._active_puid())
        ids, labels = {}, {}
        for group in self._filtered_groups():
            puid = group['puid']
            target = format_target(puid)
            if target is not None:
                ids[target] = puid
                labels[target] = PSEUDO.get(puid, puid) + ' – ' + str(group['format'])
        if source not in ids:
            return

        def identity():
            user = LocalUserProfileIdentityProvider().current_identity()
            if user is None:
                QMessageBox.information(self, 'Brukerprofil', 'Registrer brukerprofil i Depotvurdering først.')
            return user

        def writer(target, note, user):
            save_format_annotation(self.snapshot, self.meta, ids[target], assessment='', kind='note', text=note, user=user)

        if _reuse(self, self._a28_view, source, labels,
                  'PUID-merknader gjelder filformatet i hele uttrekket. Kandidater fra gjeldende filter (alle sider).',
                  identity, writer):
            self._load_assessment_cache()
            self._show_groups()


class AnalysisWorkspaceDialogV28(AnalysisWorkspaceDialogV27):
    def __init__(self, snapshot, parent=None):
        self._a28_ready = False
        self._a28_view = None
        super().__init__(snapshot, parent)
        self.setObjectName('dwm_analysis_v027_a28')
        row = QHBoxLayout()
        row.addWidget(QLabel('Standardtekst:'))
        self.a28_filter = _combo(self, FILTERS)
        row.addWidget(self.a28_filter, 2)
        row.addWidget(QLabel('Merknader:'))
        self.a28_comments = _combo(self, [('Alle', 'all'), ('Med merknad', 'yes'),
                                         ('Uten merknad', 'no'), ('Utilgjengelig', 'unknown')])
        self.a28_comments.setToolTip('Direkte, arvede og underordnede Analyse-kommentarer, ikke faglig vedtak.')
        row.addWidget(self.a28_comments, 1)
        row.addWidget(_button(self, 'Felles merknad…', self._reuse_current))
        row.addWidget(_button(self, 'Kunnskapskatalog…', self._catalogue))
        row.addWidget(_button(self, 'Oppdater DAKM', self._reload_dakm))
        self.layout().insertLayout(self.layout().indexOf(self.content_split), row)
        self.a28_status = _label('')
        self.layout().insertWidget(self.layout().indexOf(self.content_split), self.a28_status)
        self.a28_filter.currentIndexChanged.connect(self._refresh)
        self.a28_comments.currentIndexChanged.connect(self._refresh)
        self._a28_ready = True
        self._reload_dakm()

    def _load_dakm(self, *, force=False):
        self._a28_view = _view(self._a28_view, force=force)
        self.a28_status.setText(self._a28_view.status_text)

    def _reload_dakm(self, *_):
        self._load_dakm(force=True)
        self._refresh()

    def _catalogue(self, *_):
        KnowledgeCatalogueDialog(self.snapshot, self).exec()
        self._reload_dakm()

    def _comment_state(self, kind, payload):
        if self._a4_error:
            return 'unknown'
        try:
            return 'yes' if comment_matches(self.snapshot, kind, payload, self._part_index(), self._a4_comments) else 'no'
        except ValueError:
            return 'unknown'

    def _rows(self, headers, data, payloads):
        prior = self._selection() if self._a28_ready else None
        if self._a28_ready:
            self._load_dakm()
        super()._rows(headers, data, payloads)
        if not self._a28_ready:
            return
        # A4 owns technical filters, comments, period additions and payload
        # identity. Decorate the final rows without reimplementing those rules.
        col = self.table.columnCount()
        visible = []
        with QSignalBlocker(self.table):
            self.table.setColumnCount(col + 1)
            self.table.setHorizontalHeaderItem(col, QTableWidgetItem('Standardtekst'))
            for row, (kind, payload) in enumerate(self._table_payloads):
                state = self._a28_view.analysis_status(kind, payload)
                self.table.setItem(row, col, _status_cell(state))
                cfilter = self.a28_comments.currentData()
                show = (matches_status(state.status, self.a28_filter.currentData()) and
                        (cfilter == 'all' or self._comment_state(kind, payload) == cfilter))
                self.table.setRowHidden(row, not show)
                if show:
                    visible.append(row)
            self.table.setColumnWidth(col, 190)
            if visible:
                preferred = next((r for r in visible if self._table_payloads[r] == prior), None)
                if preferred is not None:
                    self.table.selectRow(preferred)
                elif self.table.currentRow() not in visible:
                    self.table.selectRow(visible[0])
            else:
                self.table.clearSelection()
                self.table.setCurrentCell(-1, -1)
        self._detail_changed()
        if not visible:
            self.detail.setHtml('<p>Ingen delresultater samsvarer med de kombinerte filtrene.</p>')
            self._sync_popup()
        self.a28_status.setText(self._a28_view.status_text + f' · {len(visible)} av {len(self._table_payloads)} delresultater')

    def _selection(self):
        if self._a28_ready and (self.table.currentRow() < 0 or self.table.isRowHidden(self.table.currentRow())):
            return None
        return super()._selection()

    def _detail_changed(self):
        super()._detail_changed()
        if not self._a28_ready or self._a28_view is None:
            return
        selection = self._selection()
        if selection is not None:
            _append_status(self.detail, self._a28_view.analysis_status(*selection), self._a28_view)
            self._sync_popup()
        else:
            self.comment_button.setEnabled(False)
            self.favorite.setEnabled(False)
            self.top_favorite.setEnabled(False)

    def _edit_comments(self, *_args, **kwargs):
        super()._edit_comments(*_args, **kwargs)
        if self._a28_ready and self._selection() is None:
            # Existing save may reselect a now-hidden row after a filter change.
            self._refresh()

    def _reuse_current(self, *_):
        selected = self._selection()
        if selected is None or self._a4_error:
            QMessageBox.information(self, 'Felles merknad', 'Velg et delresultat med lesbart merknadsregister.')
            return
        kind, payload = selected
        try:
            source = analysis_target(kind, payload)
        except KnowledgeError as exc:
            QMessageBox.information(self, 'Felles merknad', str(exc))
            return
        ids, labels = {}, {}
        for row, (candidate_kind, candidate) in enumerate(self._table_payloads):
            if candidate_kind != kind or self.table.isRowHidden(row):
                continue
            try:
                target = analysis_target(candidate_kind, candidate)
                if target is None:
                    continue
                area, control, scope = control_context(self.snapshot, candidate_kind, candidate, self._part_index())
                if candidate_kind == 'metadata' and self._part_index() is not None and scope == 'extract':
                    # Never silently broaden a requested archive-part scope.
                    continue
                ids[target] = make_target('control', scope, area, control)
                labels[target] = target.reference + ' / ' + scope
            except (KnowledgeError, ValueError):
                continue
        if source is None or source not in ids:
            QMessageBox.information(self, 'Felles merknad', 'Ingen entydig støttet referanse i valgt omfang.')
            return

        def writer(target, note, user):
            save_comment(self.snapshot, ids[target], labels[target], note, 'note', user)

        if _reuse(self, self._a28_view, source, labels,
                  'Separate Analyse-merknader på delresultatnivå, innenfor dokumentert omfang. Ingen vedtak.',
                  self._identity, writer):
            self._read_annotations(self.snapshot)
            self._refresh()

    def _open_controls(self):
        settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
        Noark5ControlWorkspaceV28(self.snapshot, settings, self).exec()
        self._reload_dakm()


def install_analysis_workspace_v28(window):
    if not getattr(window, '_analysis_v027_a27_installed', False):
        return False
    from . import analysis_workspace_v027_a4 as a4
    a4.AnalyseCommentDialog = KnowledgeCommentDialogV28
    window._analysis_dialog_class = AnalysisWorkspaceDialogV28
    window._analysis_v027_a28_installed = True
    return True
