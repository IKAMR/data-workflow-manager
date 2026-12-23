"""A46: scope-aware saved individual analysis, alongside the existing GUI."""
from __future__ import annotations

import json
from collections import Counter

from PySide6.QtCore import Qt, QThread, Signal, QSignalBlocker
from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QPlainTextEdit, QPushButton, QSplitter, QTabWidget, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QTableWidgetItem, QMessageBox,
)

from app.individual_analysis_v027_a46 import (
    AnalysisCancelled, LEVELS, LEVEL_CODES, load_individual_analysis,
)
from .workshop_v027_a37 import Noark5ControlWorkspaceV37
from app.metadata_distribution_v027_a47 import metric_label


STATES = {
    'available': 'Tilgjengelig', 'partial': 'Delvis', 'missing': 'Mangler',
    'outside_scope': 'Utenfor kartlagt omfang', 'unmapped': 'Ikke kartlagt',
    'not_run': 'Ikke i kjøringen', 'source_missing': 'Kildefil mangler',
    'evidence_error': 'Evidensfeil', 'unavailable': 'Ukjent / utilgjengelig',
    'error': 'Testfeil', 'disabled_by_legacy_source': 'Deaktivert i historisk kilde',
    'match': 'Samsvar', 'mismatch': 'Avvik', 'not_comparable': 'Ikke sammenlignbar',
    'review': 'Til vurdering', 'unknown': 'Ukjent',
    'ok': 'Gjennomført', 'saved_index': 'Lagret indeks', 'covered': 'Kartlagt',
}


def state(value):
    return STATES.get(value, str(value))


def plain(text, parent):
    label = QLabel(str(text), parent)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


class LoadWorker(QThread):
    progress = Signal(int, int, str)
    loaded = Signal(object)
    failed = Signal(str)

    def __init__(self, snapshot, part_id, meta, parent):
        super().__init__(parent)
        self.snapshot, self.part_id, self.meta = snapshot, part_id, meta

    def run(self):
        try:
            model = load_individual_analysis(self.snapshot, part_id=self.part_id,
                                             document_meta=self.meta,
                                             cancelled=self.isInterruptionRequested,
                                             progress=self.progress.emit)
            if not self.isInterruptionRequested():
                self.loaded.emit(model)
        except AnalysisCancelled:
            self.failed.emit('Innlasting avbrutt. Ingen nye resultater ble vist.')
        except Exception as exc:
            self.failed.emit(str(exc))


class AnalysisTable(QTreeWidget):
    def __init__(self, headers, parent):
        super().__init__(parent)
        self.setHeaderLabels(headers)
        self.setRootIsDecorated(False)
        self.setAlternatingRowColors(True)
        self.setUniformRowHeights(True)
        self.setSortingEnabled(True)
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.header().setStretchLastSection(True)
        for i, width in enumerate((125, 275, 245, 155, 155, 130)):
            if i < len(headers):
                self.setColumnWidth(i, width)

    def fill(self, rows):
        self.setUpdatesEnabled(False)
        self.setSortingEnabled(False)
        self.clear()
        for cells, payload in rows:
            item = QTreeWidgetItem([str(c) for c in cells])
            item.setData(0, Qt.ItemDataRole.UserRole, payload)
            for col, value in enumerate(cells):
                item.setToolTip(col, str(value))
            self.addTopLevelItem(item)
        self.setSortingEnabled(True)
        self.setUpdatesEnabled(True)
        if self.topLevelItemCount():
            self.setCurrentItem(self.topLevelItem(0))


class IndividualAnalysisDialog(QDialog):
    """Read-only sibling of object/PUID inspection, preserving scope on entry."""
    def __init__(self, snapshot, parent=None, *, level=None, part_id='', document_meta=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.snapshot = snapshot
        self.document_meta = document_meta
        self.model = None
        self.worker = None
        self.close_later = False
        self.setObjectName('dwm_individual_analysis_v027_a46')
        self.setWindowTitle('Individuelle analyser – Noark 5 – ' + snapshot.job_id)
        self.resize(1330, 820)
        self.setMinimumSize(780, 530)
        outer = QVBoxLayout(self)
        outer.addWidget(plain(snapshot.job_id + ' | ' + str(snapshot.job_name or '') +
                              ' | Lagrede Work-resultater – ingen ny kjøring', self))
        bar = QHBoxLayout()
        bar.addWidget(QLabel('Nivå:', self))
        self.level = QComboBox(self)
        self.level.addItem('Alle nivåer', -1)
        for ident, label in sorted(LEVELS, key=lambda p: (p[0] == 0, p[0])):
            self.level.addItem((str(ident) + '  ' if ident else '') + label, ident)
        if level is not None:
            i = self.level.findData(level)
            if i >= 0:
                self.level.setCurrentIndex(i)
        bar.addWidget(self.level, 2)
        bar.addWidget(QLabel('Omfang:', self))
        self.scope = QComboBox(self)
        self.scope.addItem('Hele uttrekket', '')
        identities = [p.get('archive_part') or {} for p in snapshot.parts]
        counts = Counter(p.get('system_id') for p in identities if p.get('system_id'))
        unavailable_parts = 0
        for part in identities:
            ident = part.get('system_id')
            if not isinstance(ident, str) or not ident or counts[ident] != 1:
                unavailable_parts += 1
                continue
            self.scope.addItem(str(part.get('title') or 'Arkivdel') + ' | ' + ident, ident)
        self.scope.setToolTip('Velg entydig arkivdel via systemID; titler kan være like.')
        if part_id:
            index = self.scope.findData(part_id)
            if index >= 0:
                self.scope.setCurrentIndex(index)
            else:
                # Never silently widen an unavailable scope to whole extraction.
                self.scope.addItem('Valgt arkivdel – ikke entydig', part_id)
                self.scope.setCurrentIndex(self.scope.count() - 1)
        bar.addWidget(self.scope, 4)
        self.reload = QPushButton('Last på nytt', self)
        self.reload.clicked.connect(self.start_load)
        bar.addWidget(self.reload)
        self.cancel = QPushButton('Avbryt innlasting', self)
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(self.cancel_load)
        bar.addWidget(self.cancel)
        outer.addLayout(bar)
        if unavailable_parts:
            outer.addWidget(plain(f'{unavailable_parts} arkivdel(er) mangler entydig systemID og kan ikke velges separat.', self))
        self.summary = plain('Leser lagrede analyser og kontrollerer kildebinding…', self)
        outer.addWidget(self.summary)
        filters = QHBoxLayout()
        self.search = QLineEdit(self)
        self.search.setPlaceholderText('Søk i test-ID, navn, målefelt eller status…')
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.search, 3)
        self.filter = QComboBox(self)
        self.filter.addItem('Alle resultater', 'all')
        self.filter.addItem('Tilgjengelig / samsvar', 'available')
        self.filter.addItem('Gap / avvik / ikke tilgjengelig', 'gaps')
        filters.addWidget(self.filter, 2)
        outer.addLayout(filters)
        tools = QHBoxLayout()
        metadata = QPushButton('Metadata og verdier (XML)…', self)
        metadata.clicked.connect(self.open_metadata)
        metadata.setToolTip('Observerte XML-felt på nivå 1–8. Fysiske filer og PUID beholdes i Noark 5-kontroller.')
        metadata.setEnabled(self.level.currentData() != 9)
        self.level.currentIndexChanged.connect(lambda *_: metadata.setEnabled(self.level.currentData() != 9))
        tools.addWidget(metadata)
        self.technical = QPushButton('Tekniske detaljer', self)
        self.technical.setCheckable(True)
        self.technical.toggled.connect(self.show_detail)
        tools.addWidget(self.technical)
        self.a48_source = QPushButton('Vis lagret kildefil…', self)
        self.a48_source.setEnabled(False)
        self.a48_source.clicked.connect(self.open_source_file)
        tools.addWidget(self.a48_source)
        tools.addStretch(1)
        tools.addWidget(QLabel('Visning:', self))
        orientation = QComboBox(self)
        orientation.addItem('Detaljer under', 'below')
        orientation.addItem('Detaljer til høyre', 'right')
        tools.addWidget(orientation)
        reset = QPushButton('Standardoppsett', self)
        tools.addWidget(reset)
        outer.addLayout(tools)
        split = QSplitter(Qt.Orientation.Vertical, self)
        self.tabs = QTabWidget(split)
        self.metrics = AnalysisTable(('Test-ID', 'Individuell analyse', 'Målefelt', 'Lagret verdi', 'Tilgjengelighet', 'Teststatus'), self.tabs)
        self.coverage = AnalysisTable(('Historisk grunnlag', 'U1/U2-datapunkt', 'Dekningsstatus (historisk)', 'Målinger nå', 'Visningsdekning', 'Merknad'), self.tabs)
        self.reconciliation = AnalysisTable(('Test-ID', 'Avstemming', 'Målefelt', 'Status', 'Omfang'), self.tabs)
        self.tabs.addTab(self.metrics, 'Individuelle analyser')
        self.tabs.addTab(self.coverage, 'U1/U2-dekningskart')
        self.tabs.addTab(self.reconciliation, 'Avstemming')
        split.addWidget(self.tabs)
        self.detail = QPlainTextEdit(split)
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText('Velg en rad for lagret verdi, kildehenvisning og begrensninger.')
        split.addWidget(self.detail)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        outer.addWidget(split, 1)
        from .panel_orientation_v027_a47 import PanelOrientation
        self.panel_layout = PanelOrientation(split, orientation, reset, 'individual/a47', default='below')
        self.footer = plain('Avstemming gjelder hele uttrekket mot arkivdeler, ikke bare aktiv arkivdel. '
                            'Teknisk resultat og faglig vurdering er separate.', self)
        outer.addWidget(self.footer)
        close = QPushButton('Lukk', self)
        close.clicked.connect(self.reject)
        outer.addWidget(close)
        self.level.currentIndexChanged.connect(self.refresh)
        self.scope.currentIndexChanged.connect(self.start_load)
        self.search.textChanged.connect(self.refresh)
        self.filter.currentIndexChanged.connect(self.refresh)
        self.tabs.currentChanged.connect(self.show_detail)
        for table in (self.metrics, self.coverage, self.reconciliation):
            table.currentItemChanged.connect(self.show_detail)
        self.start_load()

    def start_load(self, *_):
        if self.worker is not None:
            return
        self.model = None
        self.refresh()
        self.scope.setEnabled(False)
        self.reload.setEnabled(False)
        self.cancel.setEnabled(True)
        self.summary.setText('Kontrollerer lagrede Work-kilder…')
        worker = LoadWorker(self.snapshot, str(self.scope.currentData() or ''), self.document_meta, self)
        self.worker = worker
        worker.progress.connect(self.on_progress)
        worker.loaded.connect(self.on_loaded)
        worker.failed.connect(self.on_failed)
        worker.finished.connect(self.on_finished)
        worker.start()

    def cancel_load(self):
        if self.worker is not None:
            self.worker.requestInterruption()
            self.cancel.setEnabled(False)
            self.summary.setText('Avbryter innlasting…')

    def on_progress(self, done, total, test_id):
        if self.worker and not self.worker.isInterruptionRequested():
            self.summary.setText(f'Leser lagrede individuelle analyser {done}/{total}: {test_id}')

    def on_loaded(self, model):
        if self.worker is not None and not self.worker.isInterruptionRequested():
            self.model = model
            self.refresh()

    def on_failed(self, message):
        self.model = None
        self.refresh()
        self.summary.setText('Grunnlag utilgjengelig: ' + message)
        self.detail.setPlainText(message + '\n\nIngen annen jobb eller nyere kjøring brukes som reserve. '
                                 'Eksisterende Resultatvisninger og Kvalitetssikring er uendret.')

    def on_finished(self):
        worker, self.worker = self.worker, None
        if worker is not None:
            if worker.isInterruptionRequested():
                self.model = None
                self.refresh()
                self.summary.setText('Innlasting avbrutt.')
            worker.deleteLater()
        self.scope.setEnabled(True)
        self.reload.setEnabled(True)
        self.cancel.setEnabled(False)
        if self.close_later:
            self.reject()

    def _matches(self, row, text):
        level = self.level.currentData()
        if level != -1 and level not in row.get('levels', ()):
            return False
        chosen = self.filter.currentData()
        available = row.get('status') in ('available', 'match')
        if chosen == 'available' and not available or chosen == 'gaps' and available:
            return False
        haystack = ' '.join(str(row.get(k, '')) for k in (
            'test_id', 'name', 'metric', 'label', 'id', 'legacy', 'status', 'value', 'reason', 'note'))
        haystack += ' ' + metric_label(row.get('test_id', ''), row.get('metric', ''))
        return not text or text in haystack.casefold()

    def refresh(self, *_):
        m = self.model
        if m is None:
            for table in (self.metrics, self.coverage, self.reconciliation):
                table.clear()
            self.detail.clear()
            self.a48_source.setEnabled(False)
            return
        text = self.search.text().strip().casefold()
        metrics = [r for r in m['metrics'] if self._matches(r, text)]
        coverage = [r for r in m['coverage'] if self._matches(r, text)]
        # These are whole-extraction comparisons even under a part filter.
        rec = [r for r in m['reconciliation'] if self._matches(r, text)]
        self.metrics.fill(((r['test_id'], r['name'], metric_label(r['test_id'], r['metric']), r['value'], state(r['status']), state(r['technical'])), r) for r in metrics)
        self.coverage.fill(((' / '.join(r['legacy']), r['label'], state(r['historical']),
                            f"{r['available']}/{r['expected']}" if r['expected'] else '–',
                            state(r['status']), r.get('note', '')), r) for r in coverage)
        self.reconciliation.fill(((r['test_id'], r['name'], metric_label(r['test_id'], r['metric']), state(r['status']), 'Hele uttrekket'), r) for r in rec)
        counts = Counter(r['status'] for r in coverage)
        scope = ('Arkivdel: ' + m['part_title'] + ' | ' + m['part_id']) if m['part_id'] else 'Hele uttrekket'
        level = self.level.currentText()
        self.summary.setText(f'{scope} | {level} | {len(metrics)} målefelt, '
                             f'{sum(r["status"] == "available" for r in metrics)} tilgjengelige. '
                             f'U1/U2: {counts["available"]} tilgjengelige, {counts["partial"]} delvise, '
                             f'{counts["missing"] + counts["unmapped"]} gap, {counts["outside_scope"]} utenfor kartlagt omfang.')
        self.footer.setText('A130: ' + m['master'] + ' | ' +
                            ('Kanonisk SHA-256 bekreftet av A230.' if m['canonical_audited'] else 'Kanonisk indeks ikke attestert av A230.') +
                            ' | Avstemming: hele uttrekket. Ingen automatisk godkjenning.')
        self.show_detail()

    def show_detail(self, *_):
        if self.model is None:
            return
        table = self.tabs.currentWidget()
        item = table.currentItem() if table else None
        row = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        from app.detail_viewer_v027_a48 import supported
        self.a48_source.setEnabled(bool(isinstance(row,dict) and supported(row.get('source')) and row.get('sha256') and table is not self.coverage))
        if not isinstance(row, dict):
            self.detail.setPlainText('Ingen rader i valgt filter.\n\n' + '\n'.join(self.model['limitations']))
            return
        text = []
        if table is self.coverage:
            text.extend([row['label'], 'Historisk kart: ' + str(row['historical']),
                         'Historiske test-ID-er: ' + ', '.join(row.get('historical_tests', [])),
                         'Historiske omfang: ' + ', '.join(row.get('historical_scopes', [])),
                         'Visningsdekning: ' + state(row['status']),
                         f"Tilgjengelige referansegrupper: {row['available']} av {row['expected']}",
                         row.get('note', ''), '', 'Tilgjengelige målinger:'])
            text.extend(' / '.join(g['available']) for g in row['evidence'])
            text.append('Manglende målinger:')
            text.extend(' eller '.join(g) for g in row['missing'])
        else:
            label = metric_label(row['test_id'], row['metric'])
            text.extend([label, row['name'],
                         'Omfang: ' + (self.scope.currentText() if table is self.metrics else 'Hele uttrekket'),
                         'Resultat: ' + str(row.get('value', state(row['status']))),
                         'Tilgjengelighet / avstemming: ' + state(row['status']),
                         'Teknisk status: ' + state(row.get('technical', '–'))])
            if row.get('reason'):
                text.append(row['reason'])
            if row.get('truncated'):
                text.append('Begrenset forhåndsvisning – ikke full liste eller full fordeling.')
            value = row.get('preview')
            if isinstance(value, dict) and value and all(isinstance(v, (str, int, float, bool)) or v is None for v in value.values()):
                text.extend(['', 'Lagret fordeling / verdier:'])
                text.extend(f'{k}: {v if v is not None else "Ukjent (null)"}' for k, v in value.items())
            elif isinstance(value, (dict, list)):
                text.append('Strukturert lagret verdi. Velg Tekniske detaljer for rå forhåndsvisning.')
            elif row['status'] == 'available' and value is not None:
                text.append('Lagret verdi: ' + str(value))
            if self.technical.isChecked():
                text.extend(['', 'Test-ID: ' + row['test_id'], 'Målefelt-ID: ' + row['metric'],
                             'XML-kildenavn: ' + row.get('source_xml', '–'),
                             'Work: ' + (row.get('source') or 'Ikke tilgjengelig'),
                             'SHA-256: ' + (row.get('sha256') or 'Ikke tilgjengelig'), '',
                             json.dumps(value, ensure_ascii=False, indent=2)])
        text.extend(['', 'Lagrede målinger – ikke automatisk faglig godkjenning. U1/U2-dekning er ikke normativ kravdekning.'])
        if self.technical.isChecked():
            text.extend(['', 'Rapport: ' + self.model['report'], 'Noark-versjon fra lagret avleveringskontroll: ' +
                         (self.model['version'] or 'Ukjent'), '', *self.model['limitations']])
        else:
            text.append('Kildehash, rådata og øvrige begrensninger: Tekniske detaljer.')
            if table is self.reconciliation:
                text.append('Avstemming gjelder alltid hele uttrekket mot arkivdelene.')
        self.detail.setPlainText('\n'.join(text))

    def open_source_file(self):
        if self.worker is not None or self.model is None:
            return
        table = self.tabs.currentWidget()
        item = table.currentItem() if table else None
        row = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if not isinstance(row, dict) or not row.get('source') or not row.get('sha256') or table is self.coverage:
            return
        from .detail_viewer_v027_a48 import open_work
        open_work(self, self.snapshot.work, row['source'], row['sha256'],
                  context=str(row.get('name') or row.get('test_id') or ''),
                  summary=metric_label(row['test_id'], row['metric']) + ' · ' + str(row.get('value', '')))

    def open_metadata(self):
        if self.worker is not None or self.level.currentData() == 9:
            return
        from .metadata_distribution_v027_a47 import MetadataDialog
        level = self.level.currentData()
        kind = LEVEL_CODES[level-1] if isinstance(level, int) and 1 <= level <= 8 else 'registrering'
        MetadataDialog(self.snapshot, self, kind=kind, part_id=str(self.scope.currentData() or '')).exec()

    def reject(self):
        if self.worker is not None:
            self.close_later = True
            self.cancel_load()
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            self.close_later = True
            self.cancel_load()
            event.ignore()
        else:
            super().closeEvent(event)


class Noark5ControlWorkspaceV46(Noark5ControlWorkspaceV37):
    def __init__(self, snapshot, settings=None, parent=None, *, initial_puid='', initial_part=''):
        super().__init__(snapshot, settings, parent, initial_puid=initial_puid)
        self._a34_all_pending=False
        self._a34_all_button=QPushButton('Vis alle fysiske filer',self)
        self._a34_all_button.clicked.connect(self._drill_all_files)
        for i in range(self.layout().count()):
            bar=self.layout().itemAt(i).layout()
            if bar is not None and bar.indexOf(self.show_files)>=0:
                bar.insertWidget(bar.indexOf(self.show_files)+1,self._a34_all_button);break
        else:self.layout().addWidget(self._a34_all_button)
        self._a34_all_button.setEnabled(bool(self.meta))
        self._a18_version_column=self.group_table.columnCount()
        self.group_table.setColumnCount(self._a18_version_column+1)
        self.group_table.setHorizontalHeaderItem(self._a18_version_column,QTableWidgetItem('Formatversjon'))
        self.group_table.horizontalHeaderItem(self._a18_version_column).setToolTip('Lagret Siegfried-versjon; ikke en formatgodkjenning.')
        self.group_table.setColumnWidth(self._a18_version_column,140)
        header=self.group_table.horizontalHeader()
        header.moveSection(header.visualIndex(self._a18_version_column),header.visualIndex(4)+1)
        self.a46_button = QPushButton('Individuelle analyser / U1/U2 – valgt nivå og omfang…', self)
        self.a46_button.setObjectName('a46_individual_analysis')
        self.a46_button.setToolTip('Leser lagrede måleverdier, dekningsgap og avstemming. Ingen ny kontrollkjøring.')
        self.a46_button.clicked.connect(self.open_individual)
        self.a47_metadata_button = QPushButton('Metadata og verdier (XML)…', self)
        self.a47_metadata_button.clicked.connect(self.open_metadata)
        self.a47_metadata_button.setToolTip('Velg et XML-nivå 1–8. PUID og dokumentfiler beholdes i denne arbeidsflaten.')
        self.a47_metadata_button.setEnabled(self.level.currentData() in LEVEL_CODES[:-1])
        self.level.currentIndexChanged.connect(lambda *_: self.a47_metadata_button.setEnabled(self.level.currentData() in LEVEL_CODES[:-1]))
        self.a46_button.setText('Individuelle analyser / U1/U2…')
        row = QHBoxLayout()
        row.addWidget(self.a46_button)
        row.addWidget(self.a47_metadata_button)
        self.layout().insertLayout(2, row)
        if initial_part:
            index = self.scope.findData(initial_part)
            if index >= 0:
                self.scope.setCurrentIndex(index)
            else:
                # Keep the unavailable selection explicit; do not widen it.
                self.scope.addItem('Valgt arkivdel – ikke entydig', initial_part)
                self.scope.setCurrentIndex(self.scope.count() - 1)
        if self.meta and self.level.currentData()=='dokumentfil':self._show_groups()

    def bind_review_objects(self,session,guard):
        self._a34_review_session=session;self._a34_review_guard=guard
        self.files.cellDoubleClicked.connect(lambda *_:self._open_file_object())

    def _open_file_object(self):
        if not self.meta or self._worker_running():return
        index=self.files.currentRow()
        if not 0<=index<len(self._rows):return
        row=self._rows[index];mapping=self.meta.get('xml_mapping') or {}
        if mapping.get('state')!='work_sha256_verified' or not row.get('doc_id') or not row.get('xml_line'):
            QMessageBox.information(self,'Dokumentfil','Ingen entydig kildeverifisert dokumentobjektkobling. Se dokumentavstemming og filmetadata.');return
        session=self._a34_review_session;guard=self._a34_review_guard
        if not guard():QMessageBox.warning(self,'Dokumentinnsyn','Jobb eller Work er endret.');return
        try:
            from app.validation_workspace_v030_a1 import check_revision
            from .professional_review_v031_a6 import review_operation
            from .structure_review_v031_a8 import ObjectBrowserA8
            from .window_layout_v030_a17 import exec_guided
            review_operation(self,lambda c,p:(check_revision(session,c),True)[1],title='Dokumentobjekt')
            view=ObjectBrowserA8(session,self,guard=guard,initial_kind='dokumentobjekt',
                        archive_part=self._part(),initial_native_id=row['doc_id'],
                        initial_source_line=row['xml_line'],expected_source_sha=mapping['xml_sha256'])
            exec_guided(view,'objects',owner=self);view.deleteLater()
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
            QMessageBox.warning(self,'Dokumentinnsyn',str(exc))

    def request_all_files(self):
        self._a34_all_pending=True
        if self.meta and not self._worker_running():self._drill_all_files()

    def _drill_all_files(self):
        if not self.meta or self._worker_running() or self.level.currentData()!='dokumentfil':return
        self._a34_all_pending=False
        self._file_puid=None  # explicit all-PUID *read-only* page, never a copy selector
        self._format_mode='files';self._file_cursors=[0];self._file_page=0
        with QSignalBlocker(self.search):self.search.clear()
        self._show_file_page();self._buttons()

    def _finished(self):
        super()._finished()
        if getattr(self,'_a34_all_pending',False) and self.meta and not self._close_later:
            self._drill_all_files()

    def _back_to_groups(self):
        super()._back_to_groups()
        if hasattr(self,'_a34_all_button'):self._buttons()

    def _show_file_page(self):
        super()._show_file_page()
        if hasattr(self,'_a34_all_button'):self._buttons()

    def _copy_selected(self):
        if self._format_mode=='files' and self._file_puid is None:
            QMessageBox.information(self,'Filkopiering','Velg PUID-grupper eksplisitt før kopiering.')
            return
        return super()._copy_selected()

    def configure_guided_entry(self):
        """Keep structural navigation in the owning step-6 review."""
        self.setWindowTitle('DWM – Dokumentfil / PUID og formatprofil – ' + self.snapshot.job_id)
        self.level.setCurrentIndex(self.level.findData('dokumentfil'))
        self.intro.setText('Filformater fra lagret Siegfried-evidens, valgt formatprofil og eksisterende faglige vurderinger.')
        self.level.setEnabled(False)
        self.level_up.hide()
        self.level_down.hide()
        self.level_path.hide()
        self.a46_button.hide()
        self.a47_metadata_button.hide()
        self.close_button.setText('Tilbake til faglig gjennomgang')
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.close_button)
        self.close_button.setToolTip('Tilbake til samme område og omfang; ikke forrige Noark-nivå.')

    def attach_guided_ks(self, rows, error, *, editor):
        """Extend the established PUID table only for the guided entry route."""
        self._guided_ks_rows=rows
        self._guided_ks_error=error
        self._guided_ks_editor=editor
        self._guided_ks_column=self.group_table.columnCount()
        self.group_table.setColumnCount(self._guided_ks_column+1)
        self.group_table.setHorizontalHeaderItem(self._guided_ks_column,QTableWidgetItem('KS-status (hele uttrekket)'))
        controls=QHBoxLayout()
        self._guided_ks_filter=QComboBox(self)
        self._guided_ks_filter.setToolTip('Avgrenser PUID-grupper og utvalg for filutkopiering; gjelder bare helt uttrekk og valgt profil.')
        for title,key in (('Alle KS-statuser','all'),('Ikke vurdert','new'),
                          ('Krever avklaring','clarification'),('Vurdert','reviewed'),
                          ('Grunnlag mangler','unavailable')):
            self._guided_ks_filter.addItem(title,key)
        controls.addWidget(self._guided_ks_filter)
        self._guided_ks_button=QPushButton('Vurder KS-funn …',self)
        controls.addWidget(self._guided_ks_button)
        self._guided_ks_note=plain('',self);controls.addWidget(self._guided_ks_note,1)
        self.layout().insertLayout(self.layout().indexOf(self.splitter),controls)
        self._guided_ks_filter.currentIndexChanged.connect(self._guided_ks_changed)
        self._guided_ks_button.clicked.connect(self._guided_ks_edit)
        self.group_table.itemSelectionChanged.connect(self._guided_ks_actions)
        self.view_stack.currentChanged.connect(self._guided_ks_actions)
        self.scope.currentIndexChanged.connect(self._guided_ks_actions)
        self.authority.currentIndexChanged.connect(self._guided_ks_actions)
        self.level.currentIndexChanged.connect(self._guided_ks_actions)
        self._show_groups()
        self._guided_ks_actions()

    def _guided_ks_row(self,puid):
        from app.document_workflow_v031_a7 import linked_format_review
        return linked_format_review(self._guided_ks_rows,puid,
                    part=self._part(),profile=self.authority.currentData())

    def _guided_ks_scope(self):
        from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET
        return (not self._part() and self.authority.currentData()==FORMAT_SOURCE_NASJONALARKIVET
                and self.level.currentData()=='dokumentfil')

    def _buttons(self):
        result=super()._buttons()
        if hasattr(self,'_a34_all_button'):
            at_files=self.level.currentData()=='dokumentfil'
            self._a34_all_button.setVisible(at_files)
            self._a34_all_button.setEnabled(at_files and bool(self.meta) and not self._worker_running())
            if self._format_mode=='files' and self._file_puid is None:self.copy_button.setEnabled(False)
        if hasattr(self,'_guided_ks_button'):self._guided_ks_actions()
        return result

    def _guided_ks_changed(self,*_):
        self._group_page=0
        if self.meta and self.view_stack.currentWidget() is self.group_table:self._show_groups()

    def _selected_formats(self):
        groups=super()._selected_formats()
        if not hasattr(self,'_guided_ks_filter') or not self._guided_ks_scope():
            return groups
        key=self._guided_ks_filter.currentData()
        if key=='all':return groups
        def matches(puid):
            row=self._guided_ks_row(puid)
            if row is None:return key=='unavailable'
            status=row['review_status']
            return {'new':bool(row['key'] and not status),
                    'clarification':status=='requires_clarification',
                    'reviewed':bool(row['key'] and status),
                    'unavailable':status=='unavailable'}[key]
        return tuple(puid for puid in groups if matches(puid))

    def _sort_main(self,column):
        if column in (getattr(self,'_guided_ks_column',-1),getattr(self,'_a18_version_column',-2)):
            return # Original numeric/text sort keys remain unchanged.
        return super()._sort_main(column)

    def _show_groups(self):
        result=super()._show_groups()
        if hasattr(self,'_a18_version_column') and self.meta and self.level.currentData()=='dokumentfil':
            with QSignalBlocker(self.group_table):
                for i,group in enumerate(self._group_rows):
                    value=group.get('version') or 'Ikke dokumentert'
                    cell=QTableWidgetItem(str(value))
                    cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    cell.setData(Qt.ItemDataRole.UserRole,group['puid'])
                    cell.setToolTip(str(value))
                    self.group_table.setItem(i,self._a18_version_column,cell)
        if not hasattr(self,'_guided_ks_column'):return result
        if self.meta and self.level.currentData()=='dokumentfil':
            from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
            with QSignalBlocker(self.group_table):
                for i,group in enumerate(self._group_rows):
                    row=self._guided_ks_row(group['puid']) if self._guided_ks_scope() else None
                    status=row['review_status'] if row else 'unavailable'
                    title={'not_required':'Ikke KS-funn','unavailable':'Grunnlag mangler','':'Ikke vurdert'}.get(status,STATUSES.get(status,status))
                    if not self._guided_ks_scope():title='Utenfor KS-omfang'
                    cell=QTableWidgetItem(title)
                    cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    cell.setData(Qt.ItemDataRole.UserRole,group['puid'])
                    if row:
                        cell.setToolTip(f"Lagret Arkade PRONOM: {row['count']} filobservasjoner (ikke unike filer).\n"
                                        +row['explanation']+'\n'+row.get('review_comment',''))
                    else:cell.setToolTip(self._guided_ks_error or 'Ingen eksakt kobling i valgt KS-grunnlag.')
                    self.group_table.setItem(i,self._guided_ks_column,cell)
        self._guided_ks_actions()
        return result

    def _guided_ks_actions(self,*_):
        if not hasattr(self,'_guided_ks_button'):return
        scope=self._guided_ks_scope()
        in_groups=self.view_stack.currentWidget() is self.group_table
        self._guided_ks_filter.setEnabled(scope and in_groups)
        idx=self.group_table.currentRow()
        row=self._guided_ks_row(self._group_rows[idx]['puid']) if scope and in_groups and 0<=idx<len(self._group_rows) else None
        self._guided_ks_button.setEnabled(bool(self.meta and row and row['key'] and not self._worker_running()))
        note='KS: Arkade-observasjoner; ikke samme antallsgrunnlag som Siegfried-filer.'
        if not scope:note='KS-profilfunn gjelder hele uttrekket og Nasjonalarkivets valgte profil.'
        elif self._guided_ks_error:note='KS-grunnlag utilgjengelig: '+self._guided_ks_error
        elif self.meta:
            register={g['puid'] for g in self._a7_groups}
            missing=sum(1 for r in self._guided_ks_rows if r['key'] and
                        ('__unidentified__' if r['puid']=='unknown' else r['puid']) not in register)
            if missing:note+=f' {missing} KS-grupper uten PUID-treff i filregisteret; bruk Funn og vurderinger.'
        self._guided_ks_note.setText(note)

    def _guided_ks_edit(self):
        if self._worker_running() or not self._guided_ks_scope() or self.view_stack.currentWidget() is not self.group_table:return
        idx=self.group_table.currentRow()
        if not 0<=idx<len(self._group_rows):return
        row=self._guided_ks_row(self._group_rows[idx]['puid'])
        if not row or not row['key']:return
        try:
            updated=self._guided_ks_editor(row)
            if updated is not None:self._guided_ks_rows=updated
        except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
            self._guided_ks_rows=[];self._guided_ks_error=str(exc)
            QMessageBox.warning(self,'KS-vurdering','KS-status må oppdateres: '+str(exc))
        self._show_groups()

    def open_metadata(self):
        from .metadata_distribution_v027_a47 import MetadataDialog
        code = self.level.currentData()
        MetadataDialog(self.snapshot, self, kind=code if code in LEVEL_CODES[:-1] else 'registrering',
                       part_id=str(self.scope.currentData() or '')).exec()

    def open_individual(self):
        code = self.level.currentData()
        level = LEVEL_CODES.index(code) + 1 if code in LEVEL_CODES else None
        IndividualAnalysisDialog(self.snapshot, self, level=level,
                                 part_id=str(self.scope.currentData() or ''),
                                 document_meta=self.meta).exec()


def _initial_part(dialog):
    index = dialog._part_index()
    if index is None:
        return ''
    if isinstance(index, int) and 0 <= index < len(dialog.snapshot.parts):
        return str((dialog.snapshot.parts[index].get('archive_part') or {}).get('system_id') or '__a46_unavailable_scope__')
    return '__a46_unavailable_scope__'


def install_individual_analysis_v46(window):
    if not getattr(window, '_analysis_v027_a37_installed', False) or getattr(window, '_analysis_v027_a46_installed', False):
        return False
    base = window._analysis_dialog_class

    class AnalysisWorkspaceDialogV46(base):
        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            self.a46_individual_button = QPushButton('Individuelle analyser / U1/U2…', self)
            self.a46_individual_button.setObjectName('a46_individual_from_analysis')
            self.a46_individual_button.clicked.connect(self._open_individual)
            self.layout().insertWidget(self.layout().count()-1, self.a46_individual_button)
            self.a47_metadata_button = QPushButton('Metadata og verdifordelinger…', self)
            self.a47_metadata_button.setObjectName('a47_metadata_from_analysis')
            self.a47_metadata_button.setToolTip('Fordel observerte metadata per XML-nivå og arkivdel; ingen ny kontrollkjøring.')
            self.a47_metadata_button.clicked.connect(self._open_metadata)
            self.layout().insertWidget(self.layout().count()-1, self.a47_metadata_button)

        def _open_metadata(self):
            from .metadata_distribution_v027_a47 import MetadataDialog
            MetadataDialog(self.snapshot, self, part_id=_initial_part(self)).exec()

        def _open_individual(self):
            IndividualAnalysisDialog(self.snapshot, self, part_id=_initial_part(self)).exec()

        def _open_controls(self, initial_puid=''):
            settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
            Noark5ControlWorkspaceV46(self.snapshot, settings, self,
                                      initial_puid=initial_puid if isinstance(initial_puid, str) else '',
                                      initial_part=_initial_part(self)).exec()
            self._read_annotations(self.snapshot)
            self._reload_dakm()

    window._analysis_dialog_class = AnalysisWorkspaceDialogV46
    window._analysis_v027_a46_installed = True
    return True
