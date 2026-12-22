"""A32 professional report choices on the existing Guided KS workspace.

No global Qt hooks, no new reviewer ledger, and no new validation engine.
A12 navigation and A13 report worker lifecycle remain the owners of KS.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QSignalBlocker
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from noark5_workflow.reporting.professional_report_v027_a32 import (
    Selection, load_catalog, select_rows, preview_professional_summary,
    export_professional_reports, default_depot_choices,
)

PAGE = 100

from .window_layout_v030_a17 import exec_guided


def _label(text, parent=None):
    widget = QLabel(text, parent)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    return widget


class _CatalogWorker(QThread):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, work, snapshot, index, parent):
        super().__init__(parent)
        self.work, self.snapshot, self.index = work, snapshot, index

    def run(self):
        try:
            catalog = load_catalog(self.work, self.snapshot, self.index,
                                   cancelled=self.isInterruptionRequested)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
            self.failed.emit(str(exc))
        else:
            if not self.isInterruptionRequested():
                self.ready.emit(catalog)


class ReportSelectionDialog(QDialog):
    """Recipient choices are explicit per export; all rows are paged/searchable.

    Old selections may be restored only for the identical catalogue revision.
    Existing KS individual and checklist choices are not overwritten here.
    """
    def __init__(self, work, snapshot, index, previous=None, parent=None):
        super().__init__(parent)
        self.catalog = None
        self.selection = None
        self.previous = previous
        self.chosen = {'ks': set(), 'depot': set()}
        self._page = 0
        self._visible = []
        self.setWindowTitle('Velg faglige vurderinger og merknader til rapporten')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setSizeGripEnabled(True)
        self.resize(1150, 750)
        self.setMinimumSize(720, 490)
        outer = QVBoxLayout(self)
        outer.addWidget(_label('Her vises lagrede faglige vurderinger, inklusive avviksvurderinger. Teknisk kontrollgrunnlag og komplett funnregister følger rapporten separat. Depotrapporten har også arkivstatistikk, arkivdeler og periodevedlegg der grunnlaget finnes.\n\n'
                               'Velg hvilke lagrede merknader og vurderinger som skal følge KS-rapporten '
                               'til arkivskaper, depotrapporten eller begge. Nye rapportvalg foreslår alle verifiserte '
                               'valgfrie fagposter for depot; ingen for arkivskaper. KS-avvik og sjekklisten beholder sine mottakervalg.', self))
        self.status = _label('Kontrollerer valgt rapport, faglige registre og samlingsgrunnlag…', self)
        outer.addWidget(self.status)
        controls = QHBoxLayout()
        self.family = QComboBox(self)
        self.family.addItem('Alle kilder', '')
        controls.addWidget(self.family)
        self.search = QLineEdit(self)
        self.search.setPlaceholderText('Søk i mål, merknad, omfang eller vurdering')
        self.search.setClearButtonEnabled(True)
        controls.addWidget(self.search, 1)
        self.language = QComboBox(self)
        self.language.addItem('Faglig seksjon: bokmål', 'nb-NO')
        self.language.addItem('Fagleg seksjon: nynorsk', 'nn-NO')
        if previous is not None:
            self.language.setCurrentIndex(max(0, self.language.findData(previous.language)))
        controls.addWidget(self.language)
        outer.addLayout(controls)
        self.table = QTableWidget(0, 7, self)
        self.table.setObjectName('v027_a32_professional_choices')
        self.table.setHorizontalHeaderLabels(('KS', 'Depot', 'Kilde', 'Mål', 'Omfang', 'Antall', 'Vurdering'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        for col, width in enumerate((50, 65, 150, 290, 175, 70, 240)):
            self.table.setColumnWidth(col, width)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().hide()
        self.table.itemChanged.connect(self._changed)
        self.table.currentCellChanged.connect(self._detail)
        outer.addWidget(self.table, 3)
        nav = QHBoxLayout()
        self.prev = QPushButton('← Forrige', self)
        self.prev.clicked.connect(lambda: self._step(-1))
        nav.addWidget(self.prev)
        self.pages = _label('', self)
        nav.addWidget(self.pages, 1)
        self.next = QPushButton('Neste →', self)
        self.next.clicked.connect(lambda: self._step(1))
        nav.addWidget(self.next)
        self.mark_depot = QPushButton('Merk siden for depot', self)
        self.mark_depot.clicked.connect(self._mark_depot)
        nav.addWidget(self.mark_depot)
        self.clear = QPushButton('Fjern egne valg', self)
        self.clear.clicked.connect(self._clear)
        nav.addWidget(self.clear)
        outer.addLayout(nav)
        self.detail = QPlainTextEdit(self)
        self.detail.setReadOnly(True)
        outer.addWidget(self.detail, 2)
        self.counts = _label('', self)
        outer.addWidget(self.counts)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        self.use = buttons.addButton('Bruk valget', QDialogButtonBox.ButtonRole.AcceptRole)
        from .action_priority_v031_a20 import emphasize
        emphasize(self.prev,'navigation'); emphasize(self.next,'navigation'); emphasize(self.use,'primary')
        self.use.setEnabled(False)
        self.use.clicked.connect(self._accept)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.family.currentIndexChanged.connect(self._reset)
        self.search.textChanged.connect(self._reset)
        self.worker = _CatalogWorker(work, snapshot, index, self)
        self.worker.ready.connect(self._loaded)
        self.worker.failed.connect(self._failed)
        self.worker.start()
        self._fill()

    def _loaded(self, catalog):
        self.catalog = catalog
        changed = self.previous is not None and self.previous.revision != catalog.revision
        if self.previous is not None and not changed:
            self.chosen = {scope: set(getattr(self.previous, scope)) for scope in ('ks', 'depot')}
        else:
            self.chosen = {'ks': set(), 'depot': set(default_depot_choices(catalog))}
        with QSignalBlocker(self.family):
            for name in sorted({r['family'] for r in (*catalog.rows,*catalog.qa_review_rows)}):
                self.family.addItem(name, name)
        blocked = sum(bool(r['blocked']) for r in catalog.rows)
        self.status.setText(f'{len(catalog.rows)} faglige registreringer · {blocked} uten verifiserbart grunnlag (sperret). '
                            f'{len(catalog.qa_review_rows)} avviksvurderinger vises med lagrede mottakervalg. '
                            + ('Grunnlaget er endret; depotforslaget er fornyet. KS-valg er nullstilt.' if changed else
                               'Avkryssing gjelder alle sider; målform endrer bare overskrifter i den nye seksjonen.'))
        self.use.setEnabled(True)
        self._fill()

    def _failed(self, error):
        self.status.setText('Faglig rapportgrunnlag kunne ikke leses: ' + error)
        self.use.setEnabled(False)

    def _filtered(self):
        if self.catalog is None:
            return []
        family, text = self.family.currentData(), self.search.text().strip().casefold()
        return [r for r in sorted((*self.catalog.rows,*self.catalog.qa_review_rows),key=lambda r: {'Depotvurdering':0,'Arkivdelvurdering':1,'Avviksvurdering':2}.get(r['family'],3)) if (not family or r['family'] == family)
                and (not text or text in ' '.join(str(r[k]) for k in
                     ('target', 'text', 'scope', 'family', 'status', 'author')).casefold())]

    def _reset(self, *_):
        self._page = 0
        self._fill()

    def _step(self, delta):
        self._page = max(0, self._page + delta)
        self._fill()

    def _fill(self):
        rows = self._filtered()
        n = max(1, (len(rows) + PAGE - 1) // PAGE)
        self._page = min(self._page, n - 1)
        self._visible = rows[self._page * PAGE:(self._page + 1) * PAGE]
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(self._visible))
            for i, row in enumerate(self._visible):
                for col, scope in enumerate(('ks', 'depot')):
                    item = QTableWidgetItem('')
                    fixed = row['fixed_recipients']
                    enabled = not row['blocked'] and fixed is None
                    flags = item.flags() & ~Qt.ItemFlag.ItemIsEditable
                    if enabled:
                        flags |= Qt.ItemFlag.ItemIsUserCheckable
                    else:
                        flags &= ~Qt.ItemFlag.ItemIsUserCheckable
                    item.setFlags(flags)
                    checked = scope in fixed if fixed is not None else row['id'] in self.chosen[scope]
                    item.setCheckState(Qt.CheckState.Checked if checked and not row['blocked'] else Qt.CheckState.Unchecked)
                    item.setToolTip(row['blocked'] or ('Lagret mottakervalg; endres i opprinnelig vurdering' if fixed is not None else 'Velg mottaker'))
                    self.table.setItem(i, col, item)
                for col, text in enumerate((row['family'], row['target'], row['scope'],
                    '–' if row['member_count'] is None else str(row['member_count']),
                    ('SPERRET: ' + row['blocked']) if row['blocked'] else row['status']), 2):
                    item = QTableWidgetItem(text)
                    item.setToolTip(text)
                    self.table.setItem(i, col, item)
            if self._visible:
                self.table.selectRow(0)
        self.pages.setText(f'{len(rows)} registreringer · side {self._page + 1} av {n}')
        self.prev.setEnabled(self._page > 0)
        self.next.setEnabled(self._page + 1 < n)
        self.mark_depot.setEnabled(any(not r['blocked'] and r['fixed_recipients'] is None for r in self._visible))
        self.clear.setEnabled(self.catalog is not None)
        self._detail()
        self._counts()

    def _detail(self, *_):
        i = self.table.currentRow()
        if not 0 <= i < len(self._visible):
            self.detail.clear()
            return
        r = self._visible[i]
        structure = r['evidence'].get('structure_assessment') or {}
        structure_lines = []
        if structure:
            for key, label in (('source', 'Strukturkilde'), ('source_sha256', 'SHA-256'),
                               ('observed_value', 'Observert verdi'),
                               ('observed_status', 'Målestatus'),
                               ('history_count', 'Tidligere revisjoner')):
                if structure.get(key) is not None:
                    structure_lines.append(f'{label}: {structure[key]}')
        self.detail.setPlainText('\n'.join([r['family'] + ' – ' + r['target'], r['scope'], r['status'],
            r['author'] + ' · ' + r['recorded_at'], r['source'], r['reference'],
            str(r['evidence'].get('note') or ''),
            *structure_lines,
            r['blocked'], '', r['text']]))

    def _changed(self, item):
        if item.column() not in (0, 1) or not 0 <= item.row() < len(self._visible):
            return
        row = self._visible[item.row()]
        if row['blocked'] or row['fixed_recipients'] is not None:
            return
        scope = ('ks', 'depot')[item.column()]
        if item.checkState() == Qt.CheckState.Checked:
            self.chosen[scope].add(row['id'])
        else:
            self.chosen[scope].discard(row['id'])
        self._counts()

    def _counts(self):
        if self.catalog is None:
            self.counts.clear()
            return
        totals = {scope: len(self.chosen[scope]) + sum(scope in (r['fixed_recipients'] or ()) and not r['blocked']
                    for r in self.catalog.rows) for scope in ('ks', 'depot')}
        self.counts.setText(f'KS: {totals["ks"]} øvrige faglige registreringer + {self.catalog.qa_counts["ks"]} vurderte kildeposter · '
                            f'Depot: {totals["depot"]} øvrige faglige registreringer + {self.catalog.qa_counts["depot"]} vurderte kildeposter. '
                            'Medlemstall summeres ikke.')

    def _mark_depot(self):
        self.chosen['depot'].update(r['id'] for r in self._visible if not r['blocked'] and r['fixed_recipients'] is None)
        self._fill()

    def _clear(self):
        self.chosen = {'ks': set(), 'depot': set()}
        self._fill()

    def _accept(self):
        if self.catalog is None:
            return
        selection = Selection(self.catalog.revision, tuple(sorted(self.chosen['ks'])),
                              tuple(sorted(self.chosen['depot'])), self.language.currentData())
        try:
            for scope in ('ks', 'depot'):
                select_rows(self.catalog, selection, scope)
        except ValueError as exc:
            QMessageBox.warning(self, 'Rapportvalg', str(exc))
            return
        self.selection = selection
        self.accept()

    def done(self, result):
        worker = getattr(self, 'worker', None)
        if worker is not None and worker.isRunning():
            worker.requestInterruption()
            worker.wait()
        super().done(result)


class _PreviewWorker(QThread):
    ready = Signal(str)
    failed = Signal(str)

    def __init__(self, work, snapshot, index, selection, options, parent):
        super().__init__(parent)
        self.args = work, snapshot, index, selection
        self.options = options

    def run(self):
        try:
            value = preview_professional_summary(*self.args, **self.options,
                                                cancelled=self.isInterruptionRequested)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
            self.failed.emit(str(exc))
        else:
            if not self.isInterruptionRequested():
                self.ready.emit(value)


class _PreviewWait(QDialog):
    def __init__(self, work, snapshot, index, selection, options, parent):
        super().__init__(parent)
        self.setWindowTitle('Forhåndsvisning av faglig rapportinnhold')
        self.result_html = None
        self.error = ''
        layout = QVBoxLayout(self)
        layout.addWidget(_label('Kontrollerer lagrede faglige registreringer og kildegrunnlag…', self))
        cancel = QPushButton('Avbryt', self)
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.worker = _PreviewWorker(work, snapshot, index, selection, options, self)
        self.worker.ready.connect(self._ready)
        self.worker.failed.connect(self._failed)
        self.worker.start()

    def _ready(self, html):
        self.result_html = html
        self.accept()

    def _failed(self, error):
        self.error = error
        self.reject()

    def done(self, result):
        if self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        super().done(result)


class _ProfessionalExportWorker(QThread):
    complete = Signal(dict)
    failed = Signal(str)
    advanced = Signal(int)

    def __init__(self, work, snapshot, index, target, selection, options, parent):
        super().__init__(parent)
        self.args = work, snapshot, index, target
        self.selection, self.options = selection, options

    def run(self):
        try:
            result = export_professional_reports(*self.args, selection=self.selection,
                **self.options, cancelled=self.isInterruptionRequested, progress=self.advanced.emit)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
            self.failed.emit(str(exc))
        else:
            self.complete.emit(result)


def extend_ks_workshop(base):
    """Add explicit report selection to the real A12 class on opening KS only."""
    class KsWorkshopDialogV32(base):
        def _build_ui(self):
            self._a32_selection = None
            super()._build_ui()
            row = QHBoxLayout()
            choose = QPushButton('Velg faglig rapportinnhold…', self)
            choose.setObjectName('v027_a32_professional_report_choices')
            choose.clicked.connect(self._a32_choose)
            row.addWidget(choose)
            self.recommendation_note.setToolTip('Innstilling og begrunnelse kan inngå i begge mottakeres hovedrapport. Ikke skriv interne opplysninger her dersom KS-rapport skal deles.')
            correspondence = QPushButton('Arkiveiers innholdskontroll …', self)
            correspondence.clicked.connect(self._a23_owner)
            row.addWidget(correspondence)
            self._a23_last_folder = None
            self.a32_scope = QComboBox(self)
            self.a32_scope.addItem('Forhåndsvis KS', 'ks')
            self.a32_scope.addItem('Forhåndsvis depot', 'depot')
            row.addWidget(self.a32_scope)
            self.a32_choices = _label('Faglig tilleggsinnhold ikke valgt', self)
            row.addWidget(self.a32_choices, 1)
            page = self.preview_browser.parentWidget()
            page.layout().insertLayout(page.layout().indexOf(self.preview_browser), row)

        def _reload(self, *, select_key=''):
            if not getattr(self, '_a13_export_busy', False):
                self._a32_selection = None
                if hasattr(self, 'a32_choices'):
                    self.a32_choices.setText('Faglig tilleggsinnhold ikke valgt')
            return super()._reload(select_key=select_key)

        def _a32_allowed(self):
            if not self._a12_info or self._a13_export_busy:
                QMessageBox.warning(self, 'Rapportgrunnlag ikke klart',
                    'Komplett A12-indeks må være klar, og ingen eksport kan pågå.')
                return False
            if self._guided_dirty or self._unsaved:
                QMessageBox.warning(self, 'Ulagrede endringer',
                    'Lagre eller forkast faglige endringer før rapportvalg, forhåndsvisning og eksport.')
                return False
            return True

        def _a32_choose(self, _checked=False):
            if not self._a32_allowed():
                return False
            dialog = ReportSelectionDialog(self.work, self.snapshot, self._a12_info,
                                           self._a32_selection, self)
            if exec_guided(dialog,'report_selection',owner=self) != QDialog.DialogCode.Accepted:
                return False
            self._a32_selection = dialog.selection
            counts = {scope: len(select_rows(dialog.catalog, dialog.selection, scope)) for scope in ('ks', 'depot')}
            self.a32_choices.setText(f'Faglige tillegg: KS {counts["ks"]} · Depot {counts["depot"]}')
            return True

        def _a32_options(self):
            return dict(sections=self._report_sections(), recommendation=str(self.recommendation.currentData() or 'pending'),
                        recommendation_note=self.recommendation_note.toPlainText())

        def _a23_owner(self):
            if not self._a32_allowed():
                return
            from app.identity_provider import LocalUserProfileIdentityProvider
            from .depot_review_v019_a2 import ReviewUserProfileDialog
            from .report_process_v030_a23 import OwnerExchangeDialog
            user = LocalUserProfileIdentityProvider().current_identity()
            if user is None:
                if ReviewUserProfileDialog(self).exec_policy() != QDialog.DialogCode.Accepted:
                    return
                user = LocalUserProfileIdentityProvider().current_identity()
            if user is None:
                return
            try:
                dialog = OwnerExchangeDialog(self, self.work, self.snapshot, self._a12_info, user)
                if exec_guided(dialog,'review_owner_exchange',owner=self) == QDialog.DialogCode.Accepted:
                    self._a32_selection = None
                    self.a32_choices.setText('Arkiveierregistrering lagret – velg rapportinnhold på nytt')
            except (OSError, ValueError, RuntimeError) as exc:
                QMessageBox.warning(self, 'Arkiveiers innholdskontroll', str(exc))

        def _preview(self):
            if not self._a32_allowed():
                return
            if self.recommendation.currentData() != 'pending' and not self._recommendation_saved:
                QMessageBox.warning(self, 'Innstilling er ikke lagret',
                    'Lagre innstillingen som dokumentert KS-observasjon før rapportprosessen.')
                return
            if self._a32_selection is None and not self._a32_choose():
                return
            from .report_process_v030_a23 import FrozenReportDialog
            dialog = FrozenReportDialog(self, self.work, self.snapshot, self._a12_info,
                self._a32_selection, self._a32_options(), self.a32_scope.currentData(), self._a23_last_folder)
            exec_guided(dialog,'report_preview',owner=self)
            self._a23_last_folder = dialog.last_folder
            if dialog.published:
                self.a13_export_status.setText('Frosset rapportutkast eksportert: ' + str(dialog.published))

        def _export(self):
            self._preview()

        def _a13_report_ready(self, report):
            super()._a13_report_ready(report)
            self.a13_export_status.setText(self.a13_export_status.text() +
                f' Faglige tillegg: KS {report["professional_in_ks"]}, depot {report["professional_in_depot"]}.')

        def _a13_report_failed(self, error):
            self._a32_selection = None
            self.a32_choices.setText('Kontroller faglig rapportvalg på nytt')
            super()._a13_report_failed(error)

    return KsWorkshopDialogV32
