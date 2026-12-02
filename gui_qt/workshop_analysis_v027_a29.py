"""A29: strict file inventory, reconciliation and fixed annual chart controls."""
from __future__ import annotations

from html import escape
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QGridLayout, QLabel,
                               QHBoxLayout, QPushButton, QSizePolicy, QTextBrowser, QVBoxLayout)

from app.document_scope_v027_a29 import inventory_summary, format_notes, professional_display, count_or_none
from app.document_index_v027_a29 import build_document_index
from .knowledge_v027_a28 import AnalysisWorkspaceDialogV28, Noark5ControlWorkspaceV28
from .noark5_document_workbench_v027_a6 import DocumentWorker


def _n(value):
    return 'Ikke dokumentert' if value is None else f'{value:,}'.replace(',', ' ')


def _plain_label(text, parent):
    label = QLabel(text, parent)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def _summary(report, statistics):
    item = inventory_summary(report, statistics)
    text = ('Hele uttrekket | Dokumentobjekter: ' + _n(item.objects) +
            ' | Dokumentbeskrivelser: ' + _n(item.descriptions) +
            ' | Sum filer i dokumentinventar: ' + _n(item.files) +
            ' | Filer minus objekter: ' + _n(item.difference))
    return text + ('\n' + item.reason if item.reason else
                   '\nLagret statistikk (' + item.scope + '). Se PUID-oversikt for kildeverifisert avstemming.')


def _reconciliation_lines(meta, report):
    r = meta.get('reconciliation') or {}
    summary = report.get('summary') or {}
    verified = r.get('state') == 'work_sha256_verified'
    objects = r.get('document_objects') if verified else count_or_none(summary.get('document_object_count'))
    descriptions = r.get('document_descriptions') if verified else count_or_none(summary.get('document_description_count'))
    files = meta['files_total']
    rows = [('Sum fysiske filer i inventar', files),
            ('Dokumentbeskrivelser' if verified else 'Dokumentbeskrivelser (lagret rapport)', descriptions),
            ('Dokumentobjekter' if verified else 'Dokumentobjekter (lagret rapport)', objects),
            ('Divergens: filer minus dokumentobjekter', files - objects if objects is not None else None)]
    if verified:
        rows.extend((('Unike brukbare filreferanser i XML', r['unique_references']),
                     ('Ekstra objektforekomster med gjentatt referanse', r['repeated_object_references']),
                     ('Objekter uten entydig brukbar filreferanse', r['objects_without_usable_reference']),
                     ('Unike referanser funnet i inventaret', r['matched_references']),
                     ('Unike referanser ikke funnet i inventaret', r['missing_references']),
                     ('Filer uten gjenfunnet brukbar XML-referanse', r['files_without_usable_reference'])))
    rows.append(('Filer med entydig arkivdelkobling', meta['linked_files']))
    rows.append(('Filer uten entydig arkivdelkobling', meta['unlinked_files']))
    return rows


class DocumentWorkerV29(DocumentWorker):
    def run(self):
        try:
            self.success.emit(build_document_index(self.snapshot, cancelled=self.isInterruptionRequested,
                                                   progress=lambda n: self.progress.emit(n, 0)))
        except Exception as exc:
            self.failure.emit(str(exc))


class Noark5ControlWorkspaceV29(Noark5ControlWorkspaceV28):
    def __init__(self, snapshot, settings=None, parent=None):
        self._a29_notes = {}
        self._a29_ready = False
        super().__init__(snapshot, settings, parent)
        self.setObjectName('dwm_noark5_controls_v027_a29')
        self.a29_summary = _plain_label('Venter p\u00e5 dokumentinventar...', self)
        self.a29_summary.setStyleSheet('font-weight: 600;')
        self.a29_details = QPushButton('Dokumentavstemming...', self)
        self.a29_details.clicked.connect(self._open_reconciliation)
        self.a29_details.setEnabled(False)
        row = QHBoxLayout()
        row.addWidget(self.a29_summary, 1)
        row.addWidget(self.a29_details)
        self.layout().insertLayout(self.layout().indexOf(self.splitter), row)
        self.status_filter.addItem('Med merknad (uavhengig av vurdering)', 'has_note')
        self.status_filter.addItem('Uten merknad', 'no_note')
        self._a29_ready = True
        self._inventory_summary()

    def _start_index(self):
        if self._worker_running():
            return
        self.meta = None
        self._a29_notes = {}
        self._assessment_cache = {}
        self._groups = []
        self._a7_groups = ()
        self._group_rows = []
        self._rows = []
        for table in (self.types, self.group_table, self.files):
            with QSignalBlocker(table):
                table.setRowCount(0)
        self.details.clear()
        self._preferred_puid = ''
        self._format_mode = 'groups'
        self.status.setText('Bygger eller gjenbruker kildeverifisert dokumentavstemming i Work...')
        self._inventory_summary()
        self._launch(DocumentWorkerV29(self.snapshot, parent=self), copying=False)

    def _load_assessment_cache(self):
        super()._load_assessment_cache()
        from noark5_workflow.analysis.depot_annotations import list_depot_annotations
        self._a29_notes = format_notes(list_depot_annotations(self.snapshot.report_path, view_id='analysis'),
                                       self.meta['run_raw_sha256'])

    def _completed(self, value):
        super()._completed(value)
        if not self._copy_mode:
            self._inventory_summary()

    def _failed(self, message):
        if not self._copy_mode and self._a29_ready:
            self.a29_summary.setText('Dokumentinventar utilgjengelig: ' + message)
            self.a29_details.setEnabled(False)
        super()._failed(message)

    def _shell(self):
        super()._shell()
        if self._a29_ready:
            self._inventory_summary()

    def _inventory_summary(self):
        if not self._a29_ready:
            return
        visible = self.level.currentData() == 'dokumentfil'
        self.a29_summary.setVisible(visible)
        self.a29_details.setVisible(visible)
        self.a29_details.setEnabled(bool(self.meta))
        if not self.meta:
            self.a29_summary.setText('Ingen kildeverifisert dokumentavstemming lastet.')
            return
        rows = _reconciliation_lines(self.meta, self.snapshot.report)
        self.a29_summary.setText('Hele uttrekket (' + self.meta['source_scope'] + '): ' +
                                 ' | '.join(label + ': ' + _n(n) for label, n in (rows[0], rows[2], rows[3])))

    def _open_reconciliation(self):
        if not self.meta:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle('Dokumentavstemming - ' + self.snapshot.job_id)
        dialog.resize(850, 520)
        dialog.setSizeGripEnabled(True)
        layout = QVBoxLayout(dialog)
        browser = QTextBrowser(dialog)
        rows = _reconciliation_lines(self.meta, self.snapshot.report)
        html = '<h3>Hele uttrekket: ' + escape(self.meta['source_scope']) + '</h3><table cellspacing="8">'
        for label, value in rows:
            html += '<tr><td>' + escape(label) + '</td><td align="right">' + escape(_n(value)) + '</td></tr>'
        html += '</table><p>Fysiske filer, dokumentobjekter og unike filreferanser er forskjellige mengder. '
        html += 'En gjentatt referanse er ikke en manglende fil. Ikke alle filer uten entydig arkivdelkobling er urefererte.</p>'
        r = self.meta['reconciliation']
        if r['state'] != 'work_sha256_verified':
            html += '<p>Detaljert XML-avstemming ikke tilgjengelig: ' + escape(r.get('reason', r['state'])) + '</p>'
        else:
            html += '<p>Avstemt mot kildehash for arkivstruktur.xml. Ubrukbare eller flertydige referanser er vist separat; '
            html += 'ingen automatisk godkjenning. Omfanget er hele uttrekket, ikke aktivt PUID-filter.</p>'
        browser.setHtml(html)
        layout.addWidget(browser, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, dialog)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def _selected_formats(self):
        chosen = super()._selected_formats()
        if not self._a29_ready:
            return chosen
        code = self.status_filter.currentData()
        if code in ('has_note', 'no_note'):
            return tuple(p for p in chosen if bool(self._a29_notes.get(p, {}).get('notes')) == (code == 'has_note'))
        return chosen

    def _show_groups(self):
        super()._show_groups()
        if not self._a29_ready or not self.meta or self.level.currentData() != 'dokumentfil':
            return
        with QSignalBlocker(self.group_table):
            for row, group in enumerate(self._group_rows):
                puid = group['puid']
                state = self._a29_notes.get(puid)
                cell = self.group_table.item(row, 9)
                if cell is not None:
                    cell.setText(professional_display(self._assessment_cache.get(puid, ''), state))
                    cell.setToolTip('Merknader endrer ikke tidligere faglig beslutning. '
                                    + str((state or {}).get('notes', 0)) + ' separate merknader.')

    def _show_details(self):
        super()._show_details()
        if self._a29_ready and self.meta and self.level.currentData() == 'dokumentfil':
            puid = self._active_puid()
            state = self._a29_notes.get(puid)
            if state and state['notes']:
                cursor = self.details.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.End)
                cursor.insertHtml('<p><b>Merknadsstatus:</b> ' + escape(professional_display(
                    self._assessment_cache.get(puid, ''), state)) + '</p>')


class AnalysisWorkspaceDialogV29(AnalysisWorkspaceDialogV28):
    def __init__(self, snapshot, parent=None):
        self._a29_ready = False
        super().__init__(snapshot, parent)
        self.setObjectName('dwm_analysis_v027_a29')
        self.a29_inventory = _plain_label('', self.result_panel)
        self.a29_inventory.setStyleSheet('font-weight: 600;')
        self.result_panel.layout().insertWidget(self.result_panel.layout().indexOf(self.chart_controls), self.a29_inventory)
        self._fixed_chart_controls()
        self._a29_ready = True
        self._refresh()

    def _fixed_chart_controls(self):
        # Preserve the existing checkboxes/signals. Only the diagram canvas
        # scrolls horizontally; the controls wrap into a fixed grid outside it.
        layout = self.chart_controls.layout()
        widgets = []
        while layout.count():
            item = layout.takeAt(0)
            if item.widget() is not None:
                widgets.append(item.widget())
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        title = widgets[0] if widgets else QLabel('Stolpediagram:', self.chart_controls)
        grid.addWidget(title, 0, 0)
        grid.addWidget(self.chart_mode, 0, 1)
        for n, (check, _metrics) in enumerate(self.family_checks):
            grid.addWidget(check, 1 + n // 2, n % 2)
        layout.addLayout(grid, 1)
        self.chart_controls.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.chart_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def _rows(self, headers, data, payloads):
        # Never present historical whole-extraction counts as document counts.
        pairs = list(zip(data, payloads))
        result = inventory_summary(self.snapshot.report, self.snapshot.format_statistics)
        if result.files is None:
            pairs = [(row, payload) for row, payload in pairs if payload[0] != 'format']
        return super()._rows(headers, [x[0] for x in pairs], [x[1] for x in pairs])

    def _refresh(self, *_args):
        super()._refresh(*_args)
        if self._a29_ready:
            is_formats = self._area_index() == 3
            self.a29_inventory.setVisible(is_formats)
            if is_formats:
                self.a29_inventory.setText(_summary(self.snapshot.report, self.snapshot.format_statistics))

    def _open_controls(self):
        settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
        Noark5ControlWorkspaceV29(self.snapshot, settings, self).exec()
        self._reload_dakm()


def install_analysis_workspace_v29(window):
    if not getattr(window, '_analysis_v027_a28_installed', False):
        return False
    window._analysis_dialog_class = AnalysisWorkspaceDialogV29
    window._analysis_v027_a29_installed = True
    return True
