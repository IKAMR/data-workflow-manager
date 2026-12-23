"""Internal, read-only professional status on Analyse and the A32 KS workspace.

Qt worker owns verification/aggregation. Native widgets are only touched on
Qt's GUI thread. The existing review editors and report choices remain owners
of all writes. This dialog neither registers nor changes any decision.
"""
from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt, QThread, Signal, QSignalBlocker
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout,
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSplitter,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from noark5_workflow.reporting.professional_status_v027_a33 import (
    EXTRACT, UNASSIGNED, REVIEW_LABELS, build_status, status_for_analysis, records_for_scope,
)

PAGE_SIZE = 100


def _label(text, parent):
    value = QLabel(text, parent)
    value.setTextFormat(Qt.TextFormat.PlainText)
    value.setWordWrap(True)
    return value


def _num(value):
    return '–' if value is None else f'{value:,}'.replace(',', ' ')


def _assessment(value):
    if not value:
        return 'Ikke registrert'
    return 'Ikke verifisert' if value.get('blocked') else value['status']


def _scope_assessment(bucket, field):
    if bucket['scope_id'] == UNASSIGNED:
        return 'Ikke aktuelt'
    if not bucket['identity_verified']:
        return 'Ikke verifisert'
    if bucket[field] is None and bucket['scope_id'] != EXTRACT:
        return 'Ikke registrert for arkivdelen'
    return _assessment(bucket[field])


def _table(parent, headers):
    widget = QTableWidget(0, len(headers), parent)
    widget.setHorizontalHeaderLabels(headers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setAlternatingRowColors(True)
    widget.setWordWrap(False)
    widget.verticalHeader().hide()
    widget.horizontalHeader().setStretchLastSection(True)
    return widget


def _item(value, *, identity=None, numeric=False):
    item = QTableWidgetItem()
    if numeric and type(value) is int:
        item.setData(Qt.ItemDataRole.DisplayRole, value)
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        item.setToolTip(_num(value))
    else:
        text = str(value) if value is not None else '–'
        item.setText(text)
        item.setToolTip(text)
    if identity is not None:
        item.setData(Qt.ItemDataRole.UserRole, identity)
    return item


class _StatusWorker(QThread):
    ready = Signal(object)
    failed = Signal(str)
    advanced = Signal(int)

    def __init__(self, parent, *, work=None, snapshot=None, index=None, analysis=None, format_source=None, fallback=None):
        super().__init__(parent)
        self.work, self.snapshot, self.index, self.analysis = work, snapshot, index, analysis
        self.format_source=format_source
        self.fallback=fallback

    def run(self):
        try:
            options = dict(cancelled=self.isInterruptionRequested, progress=self.advanced.emit)
            if self.analysis is not None:
                model = status_for_analysis(self.analysis, **options,
                                            **({"format_source":self.format_source} if self.format_source else {}))
            else:
                model = build_status(self.work, self.snapshot, self.index, **options)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
            if not self.isInterruptionRequested():
                if self.fallback:
                    try:
                        from noark5_workflow.reporting.assessment_status_v031_a24 import partial_model
                        model=partial_model(*self.fallback, error=exc, cancelled=self.isInterruptionRequested)
                    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as fallback_error:
                        self.failed.emit(str(fallback_error))
                    else:
                        if not self.isInterruptionRequested():self.ready.emit(model)
                else:self.failed.emit(str(exc))
        else:
            if not self.isInterruptionRequested():
                self.ready.emit(model)


class ProfessionalStatusDialog(QDialog):
    """One exact Work job, with complete register counts and scoped details."""
    def __init__(self, parent=None, *, work=None, snapshot=None, index=None, analysis=None,
                 initial_scope=EXTRACT, format_source=None, fallback=None):
        super().__init__(parent)
        self.args = dict(work=work, snapshot=snapshot, index=index, analysis=analysis)
        if format_source:self.args["format_source"]=format_source
        if fallback:self.args["fallback"]=fallback
        self.initial_scope = initial_scope
        self.model = None
        self.worker = None
        self.scope_id = initial_scope
        self._visible_records = ()
        self._page = 0
        self._building = False
        self.setObjectName('dwm_professional_status_v027_a33')
        self.setWindowTitle('Samlet faglig status')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setSizeGripEnabled(True)
        self.resize(1370, 860)
        self.setMinimumSize(760, 520)
        outer = QVBoxLayout(self)
        self.heading = _label('Samlet faglig status per uttrekk og arkivdel', self)
        self.heading.setStyleSheet('font-weight: 600; font-size: 17px;')
        outer.addWidget(self.heading)
        outer.addWidget(_label('Intern, kildebundet arbeidsoversikt. Teknisk status, direkte KS-vurdering, '
                   'samlingsmerknader og lagret depotvurdering er separate. Ingen automatisk godkjenning.', self))
        self.status = _label('Kontrollerer lagret Work-grunnlag…', self)
        outer.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addWidget(QLabel('Vis:'))
        self.filter = QComboBox(self)
        for label, key in (('Alle omfang', ''), ('Arkivdeler', 'parts'),
                           ('Funn uten direkte KS-vurdering', 'unreviewed'),
                           ('Direkte KS krever avklaring', 'clarify'),
                           ('Sperrede faglige registreringer', 'blocked')):
            self.filter.addItem(label, key)
        self.filter.currentIndexChanged.connect(self._fill_summary)
        actions.addWidget(self.filter)
        self.search_scope = QLineEdit(self)
        self.search_scope.setClearButtonEnabled(True)
        self.search_scope.setPlaceholderText('Søk arkivdel, system-ID eller status')
        self.search_scope.textChanged.connect(self._fill_summary)
        actions.addWidget(self.search_scope, 1)
        self.refresh = QPushButton('Oppdater fra Work', self)
        self.refresh.clicked.connect(self._start)
        actions.addWidget(self.refresh)
        self.cancel_load = QPushButton('Avbryt innlasting', self)
        self.cancel_load.clicked.connect(self._cancel_load)
        actions.addWidget(self.cancel_load)
        outer.addLayout(actions)
        split = QSplitter(Qt.Orientation.Vertical, self)
        split.setChildrenCollapsible(False)
        self.summary = _table(split, ('Omfang', 'Kildestatus', 'KS-funn', 'FEIL', 'WARNING', 'Direkte KS-vurdert',
                    'Uten direkte KS', 'Til avklaring (KS)', 'Samlingskoblet', 'Uten påvist kobling',
                    'Faglige poster', 'Sperret', 'Sjekkliste', 'Periodevurdering', 'Depotvurdering'))
        self.summary.setSortingEnabled(True)
        self.summary.itemSelectionChanged.connect(self._scope_changed)
        for column, width in enumerate((220, 155, 82, 70, 86, 122, 116, 130, 110, 130, 100, 72, 104, 180, 230)):
            self.summary.setColumnWidth(column, width)
        self.summary.setMinimumHeight(135)
        split.addWidget(self.summary)
        tabs = QTabWidget(split)
        self.scope_detail = QPlainTextEdit(tabs)
        self.scope_detail.setReadOnly(True)
        tabs.addTab(self.scope_detail, 'Statusdetaljer')
        records_page = QWidget(tabs)
        records_layout = QVBoxLayout(records_page)
        controls = self.record_controls = QHBoxLayout()
        self.record_family = QComboBox(records_page)
        self.record_family.addItem('Alle faglige kilder', '')
        self.record_family.currentIndexChanged.connect(self._reset_records)
        controls.addWidget(self.record_family)
        self.search_records = QLineEdit(records_page)
        self.search_records.setClearButtonEnabled(True)
        self.search_records.setPlaceholderText('Søk i lagrede faglige registreringer')
        self.search_records.textChanged.connect(self._reset_records)
        controls.addWidget(self.search_records, 1)
        self.previous = QPushButton('« Forrige', records_page)
        self.previous.clicked.connect(lambda: self._step(-1))
        self.next = QPushButton('Neste »', records_page)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.previous,self.next)
        self.next.clicked.connect(lambda: self._step(1))
        self.page_label = _label('', records_page)
        controls.addWidget(self.previous)
        controls.addWidget(self.page_label)
        controls.addWidget(self.next)
        records_layout.addLayout(controls)
        self.records = _table(records_page, ('Kilde', 'Mål', 'Lagret omfang', 'Status', 'Medlemmer', 'Kobling', 'Registrert'))
        self.records.itemSelectionChanged.connect(self._record_changed)
        for col, width in enumerate((148, 220, 180, 200, 88, 160, 190)):
            self.records.setColumnWidth(col, width)
        records_layout.addWidget(self.records, 3)
        self.record_detail = QPlainTextEdit(records_page)
        self.record_detail.setReadOnly(True)
        records_layout.addWidget(self.record_detail, 2)
        tabs.addTab(records_page, 'Lagrede faglige registreringer')
        split.addWidget(tabs)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 4)
        outer.addWidget(split, 1)
        outer.addWidget(_label('Samlingskoblet = unike, eksakt kildekoblede metadataavvik. Filgrupper og '
                   'øvrige merknader telles som egne registreringer, aldri som tekniske funn. '
                   '«Uten påvist kobling» er ikke en depotbeslutning.', self))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        self.return_button = buttons.button(QDialogButtonBox.StandardButton.Close)
        self.return_button.setText('Lukk / tilbake')
        emphasize_navigation(self.return_button)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self._start()

    def _start(self, *_):
        if self.worker is not None and self.worker.isRunning():
            return
        # A failed/cancelled refresh must not leave old totals looking current.
        self.model = None
        self._visible_records = ()
        self.summary.setRowCount(0)
        self.records.setRowCount(0)
        self.scope_detail.clear()
        self.record_detail.clear()
        self.status.setText('Kontrollerer rapport, komplett KS-indeks og faglige registre…')
        self.refresh.setEnabled(False)
        self.cancel_load.setEnabled(True)
        self.worker = _StatusWorker(self, **self.args)
        self.worker.ready.connect(self._ready, Qt.ConnectionType.QueuedConnection)
        self.worker.failed.connect(self._failed, Qt.ConnectionType.QueuedConnection)
        self.worker.advanced.connect(self._advanced, Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        self.worker.start()

    def _advanced(self, count):
        self.status.setText(f'Avstemmer kildebundne KS-funn: {_num(count)} lest…')

    def _cancel_load(self, *_):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.status.setText('Avbryter innlasting ved neste sikre kontrollpunkt…')
            self.cancel_load.setEnabled(False)

    def _finished(self):
        self.refresh.setEnabled(True)
        self.cancel_load.setEnabled(False)
        if self.model is None and self.status.text().startswith('Avbryter'):
            self.status.setText('Innlasting avbrutt. Ingen gamle tall vises.')

    def _failed(self, error):
        self.model = None
        self.status.setText('Faglig status utilgjengelig: ' + error + '. Oppdater Work-grunnlaget, ikke nullstill jobben.')
        self.summary.setRowCount(0)
        self.records.setRowCount(0)
        self.scope_detail.clear()
        self.record_detail.clear()

    def _ready(self, model):
        self.model = model
        self.setWindowTitle('Samlet faglig status – ' + model['job_id'] + ' – ' + model['job_name'])
        self.heading.setText('Samlet faglig status – ' + model['job_id'] + ' – ' + model['job_name'])
        self.status.setText(('Kildeverifisert øyeblikksbilde' if model.get('complete') else 'DELVIS STATUS – KS / øvrige faglige registre utilgjengelige') + ' · ' + model['created_utc'] + ' · Ingen vedtak opprettet.')
        with QSignalBlocker(self.record_family):
            self.record_family.clear()
            self.record_family.addItem('Alle faglige kilder', '')
            for family in sorted({row['family'] for row in model['records']}):
                self.record_family.addItem(family, family)
        self._fill_summary()

    def _summary_selection(self, desired):
        """Legacy default: first visible row when previous scope disappears."""
        return next((i for i in range(self.summary.rowCount())
                     if self.summary.item(i, 0).data(Qt.ItemDataRole.UserRole) == desired),
                    0 if self.summary.rowCount() else -1)

    def _fill_summary(self, *_):
        if self.model is None:
            return
        desired = self.scope_id
        mode = self.filter.currentData()
        term = self.search_scope.text().strip().casefold()
        rows = []
        for b in self.model['scopes']:
            if mode == 'parts' and b['scope_id'] in (EXTRACT, UNASSIGNED):
                continue
            if mode == 'unreviewed' and not b['direct_unreviewed_count']:
                continue
            if mode == 'clarify' and not b['clarification_count']:
                continue
            if mode == 'blocked' and not b['blocked_record_count']:
                continue
            if term and term not in ' '.join((b['title'], b['native_id'], b['review_state'],
                                      _assessment(b['depot_assessment']), _assessment(b['period_assessment']))).casefold():
                continue
            rows.append(b)
        self._building = True
        try:
            with QSignalBlocker(self.summary):
                self.summary.setSortingEnabled(False)
                self.summary.setRowCount(len(rows))
                for i, b in enumerate(rows):
                    checklist = b['checklist_direct_control_count']
                    label = _num(checklist) + (' / ' + _num(b['checklist_total']) if b['checklist_total'] is not None else '')
                    total = b['finding_count']
                    vals = (b['title'], b['technical_status'], total, b['severity_counts'].get('ERROR', 0) if total is not None else None,
                            b['severity_counts'].get('WARNING', 0) if total is not None else None,
                            b['direct_reviewed_count'], b['direct_unreviewed_count'], b['clarification_count'],
                            b['collection_linked_count'], b['without_known_link_count'], b['professional_record_count'],
                            b['blocked_record_count'], label, _scope_assessment(b,'period_assessment'), _scope_assessment(b,'depot_assessment'))
                    for col, value in enumerate(vals):
                        item = _item(value, identity=b['scope_id'] if col == 0 else None, numeric=2 <= col <= 11)
                        if col == 0:
                            item.setToolTip(b['title'] + '\n' + b['native_id'] + '\n' + b['identity_warning'])
                        self.summary.setItem(i, col, item)
                self.summary.setSortingEnabled(True)
                selected = self._summary_selection(desired)
                if selected >= 0:
                    self.summary.setCurrentCell(selected, 0)
                    self.summary.selectRow(selected)
                else:
                    self.summary.setCurrentCell(-1, -1)
                    self.summary.clearSelection()
        finally:
            self._building = False
        self._scope_changed()

    def _scope_changed(self):
        if self._building or self.model is None:
            return
        item = self.summary.item(self.summary.currentRow(), 0)
        if item is None or not item.isSelected():
            self.scope_detail.clear()
            self.records.setRowCount(0)
            self.record_detail.clear()
            self._visible_records = ()
            self.page_label.setText('Ingen valgt rad')
            self.previous.setEnabled(False)
            self.next.setEnabled(False)
            return
        self.scope_id = item.data(Qt.ItemDataRole.UserRole)
        b = next(v for v in self.model['scopes'] if v['scope_id'] == self.scope_id)
        text = [b['title'], 'System-ID: ' + (b['native_id'] or '–'),
                'Kildestatus: ' + b['technical_status'], 'KS-behandling: ' + b['review_state']]
        if b['identity_warning']:
            text.append(b['identity_warning'])
        text += ['', 'KS-funn: ' + _num(b['finding_count']),
                 'Direkte KS-vurdert: ' + _num(b['direct_reviewed_count']),
                 'Uten direkte KS-vurdering: ' + _num(b['direct_unreviewed_count']),
                 'Samlingskoblet (unike metadataavvik): ' + _num(b['collection_linked_count']),
                 'Både direkte KS og samlingskoblet: ' + _num(b['direct_and_collection_count']),
                 'Uten påvist direkte KS-/samlingskobling: ' + _num(b['without_known_link_count']),
                 'Direkte vurderinger valgt til KS / depot: ' + _num(b['direct_in_ks']) + ' / ' + _num(b['direct_in_depot']),
                 '', 'Direkte KS-status per type:']
        text += ['  ' + REVIEW_LABELS.get(k, k) + ': ' + _num(n) for k, n in b['direct_status_counts'].items()]
        text += ['', 'KS-funn per kildenivå:'] + ['  ' + k + ': ' + _num(n) for k, n in b['severity_counts'].items()]
        text += ['', 'KS-funn per kildefamilie:'] + ['  ' + k + ': ' + _num(n) for k, n in b['source_counts'].items()]
        text += ['', 'Faglige registreringer (ikke funn): ' + _num(b['professional_record_count']),
                 'Sperrede registreringer: ' + _num(b['blocked_record_count']),
                 'Samlingsregistreringer koblet fra annet omfang: ' + _num(b['linked_collection_record_count'])]
        text += ['  ' + k + ': ' + _num(n) for k, n in b['professional_family_counts'].items()]
        text += ['', 'Sjekkliste – direkte kontrollpunkter: ' + _num(b['checklist_direct_control_count']) +
                 (' / ' + _num(b['checklist_total']) if b['checklist_total'] is not None else ''),
                 'Kontrollpunkter totalt i vist omfang: ' + _num(b['checklist_control_count']),
                 'Sjekklistefritekst: ' + _num(b['checklist_note_count']),
                 'Periodevurdering: ' + _assessment(b['period_assessment']),
                 'Depotvurdering: ' + _scope_assessment(b,'depot_assessment'),
                 'Sjekkliste per svar: ' + ', '.join(k + ': ' + _num(n) for k, n in b['checklist_status_counts'].items())]
        if self.scope_id == EXTRACT:
            text += ['', 'Uttrekksraden summerer alle KS-funn og registreringer. '
                     'Direkte periode-/depotvurdering gjelder bare uttrekket selv.',
                     'Historiske/endret sjekklistehendelser: ' + _num(self.model['checklist_historical_count']),
                     'Metadatasamlinger uten entydig KS-kildebinding: ' + _num(len(self.model['unlinked_metadata_collections']) if self.model.get('complete') else None)]
        text += ['', 'Rapport: ' + self.model['depot_report_relative'], 'SHA-256: ' + self.model['depot_sha256'], '', *self.model['limitations']]
        self.scope_detail.setPlainText('\n'.join(text))
        self._reset_records()

    def _reset_records(self, *_):
        self._page = 0
        self._fill_records()

    def _step(self, delta):
        self._page = max(0, self._page + delta)
        self._fill_records()

    def _include_record(self, row):
        return True

    def _fill_records(self):
        selected = self.summary.item(self.summary.currentRow(), 0)
        if self.model is None or selected is None or not selected.isSelected():
            self.records.setRowCount(0)
            self._visible_records = ()
            self.page_label.setText('Ingen valgt rad')
            self.previous.setEnabled(False)
            self.next.setEnabled(False)
            self.record_detail.clear()
            return
        family = self.record_family.currentData()
        term = self.search_records.text().strip().casefold()
        rows = [r for r in records_for_scope(self.model, self.scope_id)
                if self._include_record(r) and (not family or r['family'] == family) and (not term or term in ' '.join(str(r.get(k) or '')
                    for k in ('target', 'scope', 'status', 'text', 'author', 'blocked')).casefold())]
        pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
        self._page = min(self._page, pages-1)
        self._visible_records = tuple(rows[self._page*PAGE_SIZE:(self._page+1)*PAGE_SIZE])
        with QSignalBlocker(self.records):
            self.records.setRowCount(len(self._visible_records))
            for i, r in enumerate(self._visible_records):
                relation = 'Direkte' if r['direct_scope'] == self.scope_id else 'Koblet samling' if self.scope_id in r['linked_parts'] else 'Underordnet / annet mål'
                vals = (r['family'], r['target'], r['scope'], 'Sperret' if r['blocked'] else r['status'],
                        r['member_count'], relation, r['recorded_at'])
                for col, value in enumerate(vals):
                    self.records.setItem(i, col, _item(value, numeric=col == 4))
            if self._visible_records:
                self.records.selectRow(0)
        self.previous.setEnabled(self._page > 0)
        self.next.setEnabled(self._page+1 < pages)
        self.page_label.setText(f'{_num(len(rows))} · {self._page+1}/{pages}')
        self._record_changed()

    def _record_changed(self):
        idx = self.records.currentRow()
        if not 0 <= idx < len(self._visible_records):
            self.record_detail.clear()
            return
        r = self._visible_records[idx]
        recipient = r.get('fixed_recipients')
        text = [r['target'], r['scope'] + ' · ' + r['status'],
                'Medlemmer: ' + _num(r['member_count']),
                'Bruker / tidspunkt: ' + r['author'] + ' · ' + r['recorded_at'],
                'Mottakere: ' + (', '.join(recipient).upper() or 'Ingen valgte' if recipient is not None else 'Velges i Rapportutkast'),
                'Kilde: ' + r['source'], 'SHA-256: ' + r['source_sha256'], 'Registrerings-ID: ' + r['id']]
        if r['blocked']:
            text.append('SPERRET: ' + r['blocked'])
        if r.get('collection_ks_binding_missing'):
            text.append('Samlingen har ikke entydig binding til valgt KS-indeks; ikke medregnet som samlingskoblet KS-funn.')
        collection = (r.get('evidence') or {}).get('collection') or {}
        if collection:
            text.append('Samling: ' + str(collection.get('domain')) + ' · ' + str(collection.get('key')) + ' · ' + str((collection.get('selection') or {}).get('mode')))
            if self.scope_id.startswith('part:') and collection.get('domain') == 'metadata' and not r['blocked']:
                text.append('Medlemmer med valgt arkivdel-ID: ' + _num((collection.get('part_counts') or {}).get(self.scope_id[5:], 0)))
        structure = (r.get('evidence') or {}).get('structure_assessment')
        if structure:
            text.extend(['Målekilde: '+str(structure.get('source') or 'Ikke verifisert'),
                'Kilde-SHA-256: '+str(structure.get('source_sha256') or 'Ikke verifisert'),
                'Lagret måleverdi: '+str(structure.get('observed_value') if structure.get('observed_value') is not None else '–'),
                'Tidligere revisjoner: '+str(structure.get('history_count',0)),
                str(r['evidence'].get('note') or '')])
        years = (r.get('evidence') or {}).get('selected_years')
        if years:
            text.append('Valgte ytterår: ' + '–'.join(str(n) for n in years))
        if r.get('evidence',{}).get('ingress'):
            text += ['', 'Ingress:', r['evidence']['ingress'], 'Hovedtekst / begrunnelse:']
        text += ['', r['text']]
        self.record_detail.setPlainText('\n'.join(text))

    def done(self, result):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        super().done(result)


def extend_ks_status(base):
    """Extend the existing A32 class, keep its report and review workflows."""
    class KsWorkshopDialogV33(base):
        def _build_ui(self):
            super()._build_ui()
            page = self.preview_browser.parentWidget()
            button = QPushButton('Samlet faglig status…', page)
            button.setObjectName('v027_a33_ks_professional_status')
            button.clicked.connect(self._a33_status)
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            page.layout().insertLayout(page.layout().indexOf(self.preview_browser), row)

        def _a33_status(self, _checked=False):
            if not self._a32_allowed():
                return
            ProfessionalStatusDialog(self, work=self.work, snapshot=self.snapshot, index=self._a12_info).exec()

    return KsWorkshopDialogV33


def install_analysis_workspace_v33(window):
    if not getattr(window, '_analysis_v027_a31_installed', False):
        return False
    from gui_qt.collection_workspace_v027_a31 import AnalysisWorkspaceDialogV31

    class AnalysisWorkspaceDialogV33(AnalysisWorkspaceDialogV31):
        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            self.setObjectName('dwm_analysis_v027_a33')
            button = QPushButton('Samlet faglig status…', self)
            button.setObjectName('v027_a33_analysis_professional_status')
            button.clicked.connect(self._a33_status)
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            self.layout().insertLayout(self.layout().indexOf(self.content_split), row)

        def _a33_status(self, _checked=False):
            scope = EXTRACT
            part = self._part_index()
            if part is not None and 0 <= part < len(self.snapshot.parts):
                ids = [str((p.get('archive_part') or {}).get('system_id') or '') for p in self.snapshot.parts]
                native = ids[part]
                scope = 'part:' + native if native and ids.count(native) == 1 else 'unresolved-part:' + str(part + 1)
            ProfessionalStatusDialog(self, analysis=self.snapshot, initial_scope=scope).exec()

    window._analysis_dialog_class = AnalysisWorkspaceDialogV33
    window._analysis_v027_a33_installed = True
    return True
