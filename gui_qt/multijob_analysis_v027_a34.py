"""Read-only, paged comparisons across explicit job-list selections."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sqlite3

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QDialog, QFileDialog,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTabWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.multijob_analysis_v027_a34 import (
    ComparisonCancelled, JobRequest, MAX_JOBS, compare_jobs,
    comparison_tables, request_from_job,
)

PAGE = 200


def _label(text, parent=None):
    label = QLabel(text, parent)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def _text(value):
    return '–' if value is None else str(value)



def _item(value, *, identity=None):
    item = QTableWidgetItem()
    if type(value) is int:
        item.setData(Qt.ItemDataRole.DisplayRole, value)
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    else:
        item.setText(_text(value))
    item.setToolTip(_text(value))
    if identity is not None:
        item.setData(Qt.ItemDataRole.UserRole, identity)
    return item


def _table(parent):
    table = QTableWidget(parent)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.setWordWrap(False)
    table.verticalHeader().hide()
    table.horizontalHeader().setStretchLastSection(False)
    return table


class _Page(QWidget):
    """Sort/filter the complete logical table, render at most PAGE rows."""
    def __init__(self, description, parent=None):
        super().__init__(parent)
        self.headers, self.rows, self.visible = (), (), ()
        self.page = 0
        self.sort_column = None
        self.descending = False
        self.filtered = ()
        layout = QVBoxLayout(self)
        layout.addWidget(_label(description, self))
        tools = QHBoxLayout()
        self.search = QLineEdit(self)
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('Søk i hele tabellen (Enter)')
        self.search.returnPressed.connect(self._refilter)
        self.search.editingFinished.connect(self._refilter)
        tools.addWidget(self.search, 1)
        find = QPushButton('Søk', self)
        find.clicked.connect(self._refilter)
        tools.addWidget(find)
        self.previous = QPushButton('« Forrige', self)
        self.previous.clicked.connect(lambda: self._move(-1))
        tools.addWidget(self.previous)
        self.next = QPushButton('Neste »', self)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.previous,self.next)
        self.next.clicked.connect(lambda: self._move(1))
        tools.addWidget(self.next)
        self.counter = _label('0 rader', self)
        tools.addWidget(self.counter)
        self.copy = QPushButton('Kopier side', self)
        self.copy.clicked.connect(self._copy)
        tools.addWidget(self.copy)
        layout.addLayout(tools)
        self.table = _table(self)
        self.table.horizontalHeader().sectionClicked.connect(self._sort)
        layout.addWidget(self.table, 1)
        self._render()

    def set_rows(self, headers, rows):
        self.headers = tuple(headers)
        self.rows = tuple(tuple(row) for row in rows)
        if any(len(row) != len(self.headers) for row in self.rows):
            raise ValueError('Sammenligningstabell har motstridende kolonnetall')
        self.sort_column = None
        self.descending = False
        self.table.clear()
        self.table.setColumnCount(len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.horizontalHeader().setSortIndicatorShown(False)
        for col, name in enumerate(self.headers):
            self.table.setColumnWidth(col, min(280, max(105, len(name) * 7 + 24)))
        self._refilter()

    def _sort(self, column):
        self.descending = not self.descending if column == self.sort_column else False
        self.sort_column = column
        self.table.horizontalHeader().setSortIndicatorShown(True)
        self.table.horizontalHeader().setSortIndicator(column, Qt.SortOrder.DescendingOrder
                                                        if self.descending else Qt.SortOrder.AscendingOrder)
        self._refilter()

    def _refilter(self, *_):
        needle = self.search.text().strip().casefold()
        rows = [row for row in self.rows if not needle or any(needle in _text(v).casefold() for v in row)]
        if self.sort_column is not None:
            col = self.sort_column
            known = [row for row in rows if row[col] is not None]
            missing = [row for row in rows if row[col] is None]
            known.sort(key=lambda row: (0, row[col]) if type(row[col]) is int else (1, _text(row[col]).casefold()),
                       reverse=self.descending)
            rows = known + missing
        self.filtered = tuple(rows)
        self.page = 0
        self._render()

    def _move(self, delta):
        self.page = max(0, self.page + delta)
        self._render()

    def _render(self):
        pages = max(1, (len(self.filtered) + PAGE - 1) // PAGE)
        self.page = min(self.page, pages - 1)
        self.visible = self.filtered[self.page * PAGE:(self.page + 1) * PAGE]
        self.table.setRowCount(len(self.visible))
        for i, row in enumerate(self.visible):
            for j, value in enumerate(row):
                self.table.setItem(i, j, _item(value))
        self.previous.setEnabled(self.page > 0)
        self.next.setEnabled(self.page + 1 < pages)
        self.copy.setEnabled(bool(self.visible))
        self.counter.setText(f'{len(self.filtered)} / {len(self.rows)} rader · side {self.page+1}/{pages}')

    def _copy(self, *_):
        # Spreadsheet-safe, TSV for the current (filtered/sorted) visible page.
        from noark5_workflow.reporting.qa_complete_report_v023_a13 import _csv_cell
        def line(values):
            return '\t'.join(_csv_cell('' if value is None else value).replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')
                             for value in values)
        QApplication.clipboard().setText('\n'.join([line(self.headers), *(line(row) for row in self.visible)]))


class _Worker(QThread):
    ready = Signal(object)
    failed = Signal(str)
    advanced = Signal(int, int, str, str, int)

    def __init__(self, requests, professional, formats, parent):
        super().__init__(parent)
        self.requests, self.professional, self.formats = requests, professional, formats

    def run(self):
        try:
            data = compare_jobs(self.requests, include_professional=self.professional,
                                include_formats=self.formats,
                                cancelled=self.isInterruptionRequested, progress=self.advanced.emit)
        except ComparisonCancelled:
            return
        except (OSError, ValueError, TypeError, KeyError, RuntimeError, sqlite3.Error) as exc:
            if not self.isInterruptionRequested():
                self.failed.emit(str(exc))
        else:
            if not self.isInterruptionRequested():
                self.ready.emit(data)


class MultiJobAnalysisDialog(QDialog):
    def __init__(self, requests, parent=None):
        super().__init__(parent)
        self.requests = list(requests)
        self.worker = None
        self.model = None
        self.setObjectName('dwm_multijob_analysis_v027_a34')
        self.setWindowTitle('Flerjobb-analyse og sammenligning')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setSizeGripEnabled(True)
        self.resize(1490, 900)
        self.setMinimumSize(790, 560)
        layout = QVBoxLayout(self)
        layout.addWidget(_label('Velg uttrekk fra gjeldende jobbliste. Sammenlign lagrede Work-resultater, '
                                'uten nye kontroller eller felles godkjenning. – betyr ikke dokumentert.', self))
        self.jobs = _table(self)
        self.jobs.setObjectName('v027_a34_job_selection')
        self.jobs.setColumnCount(5)
        self.jobs.setHorizontalHeaderLabels(('Velg', 'Jobb', 'Uttrekk', 'Work', 'Valgt originalrapport'))
        self.jobs.setRowCount(len(self.requests))
        self.jobs.setMaximumHeight(215)
        for col, size in enumerate((55, 105, 270, 390, 350)):
            self.jobs.setColumnWidth(col, size)
        for i, request in enumerate(self.requests):
            checked = _item('', identity=i)
            checked.setFlags(checked.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            checked.setCheckState(Qt.CheckState.Checked if len(self.requests) <= MAX_JOBS else Qt.CheckState.Unchecked)
            self.jobs.setItem(i, 0, checked)
            for col, value in enumerate((request.job_id, request.name, request.work,
                                        request.report_relative or 'Automatisk: entydig / valgt A250'), 1):
                self.jobs.setItem(i, col, _item(value))
        if self.requests:
            self.jobs.selectRow(0)
        layout.addWidget(self.jobs)
        controls = QHBoxLayout()
        self.mark = QPushButton('Merk alle', self)
        self.mark.clicked.connect(lambda: self._mark(True))
        controls.addWidget(self.mark)
        self.clear = QPushButton('Fjern alle', self)
        self.clear.clicked.connect(lambda: self._mark(False))
        controls.addWidget(self.clear)
        self.choose_report = QPushButton('Velg originalrapport…', self)
        self.choose_report.clicked.connect(self._choose_report)
        controls.addWidget(self.choose_report)
        self.auto_report = QPushButton('Automatisk rapportvalg', self)
        self.auto_report.clicked.connect(self._auto_report)
        controls.addWidget(self.auto_report)
        controls.addStretch(1)
        self.professional = QCheckBox('KS og faglig status', self)
        self.professional.setChecked(True)
        controls.addWidget(self.professional)
        self.formats = QCheckBox('Filformater', self)
        self.formats.setChecked(True)
        controls.addWidget(self.formats)
        self.start = QPushButton('Sammenlign / oppdater', self)
        self.start.clicked.connect(self._start)
        controls.addWidget(self.start)
        self.cancel = QPushButton('Avbryt', self)
        self.cancel.setEnabled(False)
        self.cancel.clicked.connect(self._cancel)
        controls.addWidget(self.cancel)
        layout.addLayout(controls)
        self.status = _label('Velg minst to jobber og trykk Sammenlign / oppdater.', self)
        layout.addWidget(self.status)
        self.tabs = QTabWidget(self)
        self.tabs.setObjectName('v027_a34_comparison_tabs')
        self.pages = {}
        for key, title, description in (
                ('summary', 'Uttrekk', 'Lagrede hovedtall per uttrekk. Filinventar er fysisk dokumentfilantall; dokumentobjekter er XML-objekter. Differansen er ikke automatisk et avvik.'),
                ('parts', 'Arkivdeler', 'Rapporterte strukturtall per arkivdel, med lokal system-ID. Ingen kobling på tvers av uttrekk etter navn.'),
                ('professional', 'Faglig status', 'A33: direkte KS-vurderinger og samlingskoblinger kan overlappe. Ingen arv av depotvurdering til arkivdeler. Funn uten sikker arkivdel vises separat.'),
                ('periods', 'Perioder', 'Oppgitt periode og observerte ytterår fra separate datoserier, med eventuelt lagret, kildebundet periodevurdering.'),
                ('metadata', 'Metadataavvik', 'Antall avvik per Noark-versjon og metadata-ID. Versjoner holdes adskilt. – betyr ukjent eller ikke samme versjon; ikke null.'),
                ('rules', 'Metadatagrunnlag', 'Rapporterte observerte verdier og avvik fra samme kontroll. Ingen normalisering av Noark-versjoner eller nye testtolkninger.'),
                ('formats', 'PUID-sammenligning', 'Én fysisk fil per PUID / identifikasjonsstatus. Null bare når komplett dokumentinventar er tilgjengelig. Ulike signaturer kan påvirke identifikasjonen.'),
                ('sources', 'Kilder og begrensninger', 'Eksakte rapport-/kjøringsreferanser og diagnostikk. Hver jobb er et separat øyeblikksbilde; manglende evidens blokkerer ikke de andre jobbene.')):
            page = _Page(description, self.tabs)
            self.pages[key] = page
            self.tabs.addTab(page, title)
        layout.addWidget(self.tabs, 1)
        close = QPushButton('Lukk', self)
        close.clicked.connect(self.reject)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        self.jobs.itemChanged.connect(self._selection_changed)
        self.professional.toggled.connect(self._selection_changed)
        self.formats.toggled.connect(self._selection_changed)
        # No automatic comparison on opening: large Work inventories may be slow.

    def _selection_changed(self, *_):
        if self.model is not None:
            self.model = None
            for page in self.pages.values():
                page.set_rows((), ())
            self.status.setText('Utvalg endret. Trykk Sammenlign / oppdater for nye tall.')

    def _mark(self, checked):
        if checked and len(self.requests) > MAX_JOBS:
            QMessageBox.information(self, 'Flerjobb-analyse', f'Velg inntil {MAX_JOBS} jobber manuelt.')
            return
        for i in range(self.jobs.rowCount()):
            self.jobs.item(i, 0).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)

    def _set_report(self, index, relative):
        self.requests[index] = replace(self.requests[index], report_relative=relative)
        self.jobs.setItem(index, 4, _item(relative or 'Automatisk: entydig / valgt A250'))

    def _choose_report(self, *_):
        row = self.jobs.currentRow()
        if not 0 <= row < len(self.requests):
            return
        request = self.requests[row]
        try:
            root = Path(request.work).resolve(strict=True)
            if not request.work or not root.is_dir():
                raise ValueError('Work er ikke tilgjengelig')
            filename, _ = QFileDialog.getOpenFileName(self, 'Velg original depotrapport',
                    str(root / 'noark5_reports' / 'depot_validation'), 'Depotrapport (depot_validation_report.json)')
            if not filename:
                return
            path = Path(filename)
            relative = path.absolute().relative_to(root).as_posix()
            if path.name != 'depot_validation_report.json' or not relative.startswith('noark5_reports/depot_validation/'):
                raise ValueError('Velg original depotvalideringsrapport i denne jobbens Work')
            # Full link, job-manifest and report checks run in the worker.
            self._set_report(row, relative)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Rapportvalg', str(exc))

    def _auto_report(self, *_):
        row = self.jobs.currentRow()
        if 0 <= row < len(self.requests):
            self._set_report(row, '')

    def _busy(self, value):
        for widget in (self.jobs, self.mark, self.clear, self.choose_report, self.auto_report,
                       self.professional, self.formats, self.start):
            widget.setEnabled(not value)
        self.cancel.setEnabled(value)

    def _start(self, *_):
        if self.worker is not None:
            return
        requests = tuple(request for i, request in enumerate(self.requests)
                         if self.jobs.item(i, 0).checkState() == Qt.CheckState.Checked)
        if not 2 <= len(requests) <= MAX_JOBS:
            QMessageBox.information(self, 'Flerjobb-analyse', f'Velg mellom 2 og {MAX_JOBS} jobber.')
            return
        self.model = None
        for page in self.pages.values():
            page.set_rows((), ())
        self.status.setText('Kontrollerer lagret Work-grunnlag jobb for jobb…')
        self._busy(True)
        self.worker = _Worker(requests, self.professional.isChecked(), self.formats.isChecked(), self)
        self.worker.ready.connect(self._ready)
        self.worker.failed.connect(self._failed)
        self.worker.advanced.connect(self._progress)
        self.worker.finished.connect(self._finished)
        self.worker.start()

    def _progress(self, number, total, jid, stage, count):
        self.status.setText(f'Jobb {number}/{total} · {jid} · {stage} · {count:,} behandlet'.replace(',', ' '))

    def _cancel(self, *_):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.status.setText('Avbryter ved neste kontrollpunkt…')

    def _failed(self, message):
        self.status.setText('Sammenligning feilet: ' + message)

    def _finished(self):
        worker, self.worker = self.worker, None
        if worker is not None:
            if worker.isInterruptionRequested() and self.model is None:
                self.status.setText('Sammenligning avbrutt; ingen gamle tall vises.')
            worker.deleteLater()
        self._busy(False)

    def _ready(self, model):
        if self.worker is not None and self.worker.isInterruptionRequested():
            return
        self.model = model
        jobs = model['jobs']
        for key, (headers, rows) in comparison_tables(model).items():
            self.pages[key].set_rows(headers, rows)
        count = sum(j['state'] == 'complete' for j in jobs)
        partial = sum(j['state'] == 'partial' for j in jobs)
        self.status.setText(f'{len(jobs)} jobber · {count} tilgjengelige · {partial} delvis tilgjengelige · '
                            f'{len(jobs)-count-partial} utilgjengelige. Kilder og begrensninger viser årsaker. '
                            'Ingen felles summer eller automatisk godkjenning.')

    def done(self, result):
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        super().done(result)


def install_analysis_workspace_v34(window):
    """Add the comparison to Rapport and to the actual A33 Analyse factory."""
    if not getattr(window, '_analysis_v027_a33_installed', False):
        return False
    if getattr(window, '_analysis_v027_a34_installed', False):
        return True
    base = getattr(window, '_analysis_dialog_class', None)
    if base is None or not callable(getattr(window, 'menuBar', None)):
        return False

    def open_comparison(parent=None, analysis=None):
        parent = parent or window
        if (getattr(window, '_worker', None) is not None or window.api.running
                or getattr(window, '_job_controls_running', False)):
            QMessageBox.information(parent, 'Flerjobb-analyse', 'Avslutt pågående jobb før sammenligning.')
            return
        try:
            workspace = window.api.workspace()
            requests = []
            for item in workspace.jobs:
                jid = str(item.job_id)
                try:
                    request = request_from_job(window.api.job_details(jid).job)
                    if request.job_id != jid:
                        raise ValueError('Jobbdetaljer gjelder en annen jobb')
                    if analysis is not None and request.job_uid and request.job_uid == analysis.job_uid:
                        root = Path(request.work).resolve(strict=True)
                        if root == Path(analysis.work).resolve(strict=True):
                            rel = Path(analysis.report_path).absolute().relative_to(root).as_posix()
                            request = replace(request, report_relative=rel)
                except (OSError, ValueError, AttributeError, KeyError, RuntimeError) as exc:
                    request = JobRequest(jid, '', str(getattr(item, 'name', '') or ''), '', selection_error=str(exc))
                requests.append(request)
            if len(requests) < 2:
                QMessageBox.information(parent, 'Flerjobb-analyse', 'Legg minst to jobber i gjeldende jobbliste.')
                return
            MultiJobAnalysisDialog(requests, parent).exec()
        except (OSError, ValueError, AttributeError, RuntimeError) as exc:
            QMessageBox.warning(parent, 'Flerjobb-analyse', str(exc))

    class AnalysisWorkspaceDialogV34(base):
        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            button = QPushButton('Flerjobb-analyse…', self)
            button.setObjectName('v027_a34_analysis_compare')
            button.clicked.connect(lambda _checked=False: open_comparison(self, self.snapshot))
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            self.layout().insertLayout(self.layout().indexOf(self.content_split), row)

    # Lazy native QtGui import only after the real Analyse installer chain.
    menu = next((action.menu() for action in window.menuBar().actions()
                 if action.menu() and action.menu().title().replace('&', '') == 'Rapport'), None)
    if menu is not None:
        from PySide6.QtGui import QAction
        action = QAction('Flerjobb-analyse…', window)
        action.setObjectName('v027_a34_compare_action')
        action.triggered.connect(lambda _checked=False: open_comparison())
        menu.addAction(action)
        window._analysis_action_v027_a34 = action
    window._analysis_dialog_class = AnalysisWorkspaceDialogV34
    window._analysis_v027_a34_installed = True
    return True
