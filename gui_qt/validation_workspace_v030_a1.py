"""Native Qt workspace; no changes to execution or persistent review APIs."""
from __future__ import annotations

from pathlib import Path
import json
import traceback

from PySide6.QtCore import Qt, QThread, Signal, Slot, QSignalBlocker
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QListWidget,
    QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget,
    QTreeWidget, QTreeWidgetItem)

from app import validation_workspace_v030_a1 as data


class LoadTask(QThread):
    progress = Signal(str)

    def __init__(self, operation, parent):
        super().__init__(parent)
        self.operation = operation
        self.result = None
        self.error = ''

    def run(self):
        try:
            value = self.operation(self.isInterruptionRequested, self.progress.emit)
            if not self.isInterruptionRequested():
                self.result = value
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.error = str(exc) or type(exc).__name__
                traceback.print_exc()


def label(text, parent):
    widget = QLabel(str(text), parent)
    widget.setWordWrap(True)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def button(text, layout, parent, action):
    widget = QPushButton(text, parent)
    widget.setAutoDefault(False)
    widget.clicked.connect(action)
    layout.addWidget(widget)
    return widget


class Rows(QTreeWidget):
    """Only integer row keys cross the native item boundary (see a47)."""
    def __init__(self, columns, parent):
        super().__init__(parent)
        self.setHeaderLabels(columns)
        self.setRootIsDecorated(False)
        self.setAlternatingRowColors(True)
        self.setUniformRowHeights(True)
        self.setSortingEnabled(False)
        self._values = []

    def fill(self, items):
        with QSignalBlocker(self):
            self.clear(); self._values = []
            for cells, value in items:
                item = QTreeWidgetItem([str(cell) for cell in cells])
                item.setData(0, Qt.ItemDataRole.UserRole, len(self._values))
                self._values.append(value)
                self.addTopLevelItem(item)
            if self.topLevelItemCount():
                self.setCurrentItem(self.topLevelItem(0))

    def selected(self):
        item = self.currentItem()
        key = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        return self._values[key] if type(key) is int and 0 <= key < len(self._values) else None


class ValidationDialog(QDialog):
    """One pinned job/Work session, all filters and scope remain in this window."""
    def __init__(self, work, job_id, job_name, uid, parent=None, *, legacy=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.args = (Path(work), str(job_id), str(job_name), str(uid))
        self.legacy = legacy
        self.session = None
        self.rows = {}
        self.worker = None
        self._result_callback = None
        self._closing = False
        self._part = ''
        self._page = 0
        self._total = 0
        self.setObjectName('dwm_validation_v030_a1')
        self.setWindowTitle('DWM - Faglig validering')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1260, 800); self.setMinimumSize(760, 500); self.setSizeGripEnabled(True)
        outer = QVBoxLayout(self)
        self.identity = label(f'{job_id} | {job_name}', self); outer.addWidget(self.identity)
        controls = QHBoxLayout()
        controls.addWidget(QLabel('Omfang:', self)); self.scope = QComboBox(self)
        self.scope.addItem('Hele uttrekket', ''); controls.addWidget(self.scope, 2)
        controls.addWidget(QLabel('Vis:', self)); self.filter = QComboBox(self)
        for name, key in data.FILTERS: self.filter.addItem(name, key)
        controls.addWidget(self.filter, 1)
        self.reload_button = button('Oppdater grunnlag', controls, self, self.reload)
        self.cancel_button = button('Avbryt innlasting', controls, self, self.cancel_load)
        outer.addLayout(controls)
        self.status = label('Leser lagrede resultater ...', self); outer.addWidget(self.status)
        self.notice = label('Teknisk OK er ikke faglig godkjenning. Filtre er visningsvalg, ikke nye vurderingsstatuser.', self)
        outer.addWidget(self.notice)
        self.phases = QTabWidget(self); outer.addWidget(self.phases, 1)
        # Explicitly staged phases: existing workspaces remain available via
        # the buttons below. Do not represent unimplemented phases as complete.
        content = QWidget(self.phases)
        for name in ('Leveranse', 'Innhold', 'Sammenheng', 'Periode', 'Godkjenning', 'Rapporter'):
            page = content if name == 'Innhold' else QWidget(self.phases)
            index = self.phases.addTab(page, name)
            if page is not content:
                self.phases.setTabEnabled(index, False)
                self.phases.setTabToolTip(index, 'Integreres senere. Bruk eksisterende arbeidsflater.')
        self.phases.setCurrentWidget(content)
        layout = QVBoxLayout(content)
        split = QSplitter(Qt.Orientation.Horizontal, content); split.setChildrenCollapsible(False)
        self.levels = QListWidget(split)
        for i, name in enumerate(data.LEVELS): self.levels.addItem(f'{i}. {name}')
        self.levels.setMinimumWidth(165)
        right = QWidget(split); rl = QVBoxLayout(right)
        self.heading = label('0. Oversikt', right); self.heading.setStyleSheet('font-weight: 600'); rl.addWidget(self.heading)
        self.tabs = QTabWidget(right); rl.addWidget(self.tabs, 1)
        measurements = QWidget(self.tabs); ml = QVBoxLayout(measurements)
        self.table = Rows(('Omr\u00e5de / kontroll', 'Egenskap', 'Verdi', 'Status'), measurements)
        for i, width in enumerate((225,260,145,200)): self.table.setColumnWidth(i,width)
        self.measure_count = label('', measurements); ml.addWidget(self.measure_count)
        ml.addWidget(self.table, 1)
        self.tabs.addTab(measurements, 'Oversikt og m\u00e5leverdier')
        findings = QWidget(self.tabs); fl = QVBoxLayout(findings)
        fl.addWidget(label('KS-funn i valgt omfang. Omfatter alle kontrollkilder; niv\u00e5binding er ikke antatt.', findings))
        self.findings = Rows(('Alvorlighet', 'Kilde / test-ID', 'Melding', 'Faglig vurdering'), findings)
        for i, width in enumerate((90,230,320,170)): self.findings.setColumnWidth(i,width)
        fl.addWidget(self.findings, 1)
        paging = QHBoxLayout(); self.find_prev = button('Forrige side', paging, findings, lambda: self.load_findings(self._page-1))
        self.find_count = label('', findings); paging.addWidget(self.find_count, 1)
        self.find_next = button('Neste side', paging, findings, lambda: self.load_findings(self._page+1))
        fl.addLayout(paging); self.tabs.addTab(findings, 'KS-funn (omfang)')
        self.detail = QPlainTextEdit(right); self.detail.setReadOnly(True); self.detail.setMinimumHeight(90)
        v = QSplitter(Qt.Orientation.Vertical, right); rl.removeWidget(self.tabs); v.addWidget(self.tabs); v.addWidget(self.detail)
        v.setSizes([430,180]); rl.addWidget(v, 1)
        actions = QHBoxLayout()
        self.source_button = button('\u00c5pne evidens ...', actions, right, self.open_source)
        self.target_button = button('G\u00e5 til niv\u00e5', actions, right, self.open_target)
        self.meta_button = button('Metadata / vurderinger ...', actions, right, self.open_metadata)
        rl.addLayout(actions)
        split.addWidget(self.levels); split.addWidget(right); split.setSizes([220,1040]); split.setStretchFactor(1,1); layout.addWidget(split,1)
        nav = QHBoxLayout(); self.prev = button('Forrige', nav, self, lambda: self.step(-1))
        nav.addStretch(1); self.next = button('Neste', nav, self, lambda: self.step(1)); outer.addLayout(nav)
        bottom = QHBoxLayout()
        self.catalogue_button = button('Noark 5 - katalog / krav ...', bottom, self, self.open_catalogue)
        self.status_button = button('Samlet faglig status ...', bottom, self, self.open_professional)
        self.ks_button = button('Kvalitetssikring ...', bottom, self, lambda: self.open_legacy('ks'))
        self.classic_button = button('Resultatvisninger ...', bottom, self, lambda: self.open_legacy('classic'))
        bottom.addStretch(1); button('Lukk', bottom, self, self.reject); outer.addLayout(bottom)
        self.levels.setCurrentRow(0)
        self.levels.currentRowChanged.connect(self.refresh_rows)
        self.scope.currentIndexChanged.connect(self.change_scope)
        self.filter.currentIndexChanged.connect(self.change_filter)
        self.tabs.currentChanged.connect(self.change_tab)
        self.table.currentItemChanged.connect(self.show_detail)
        self.findings.currentItemChanged.connect(self.show_detail)
        self.table.itemDoubleClicked.connect(lambda *_: self.open_source())
        self.findings.itemDoubleClicked.connect(lambda *_: self.open_source())
        self.reload()

    def _busy(self, busy):
        for widget in (self.scope, self.filter, self.levels, self.tabs, self.reload_button):
            widget.setEnabled(not busy)
        self.cancel_button.setEnabled(busy)
        self.update_actions()

    def _run(self, operation, callback):
        if self.worker is not None or self._closing:
            return
        self._result_callback = callback
        self.worker = LoadTask(operation, self)
        self._busy(True)
        self.worker.progress.connect(self.status.setText, Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        self.worker.start()

    @Slot()
    def _finished(self):
        worker = self.worker
        if worker is None or self.sender() is not worker:
            return
        worker.wait(); self.worker = None
        callback, self._result_callback = self._result_callback, None
        result, error = worker.result, worker.error
        cancelled = worker.isInterruptionRequested()
        worker.deleteLater()
        if self._closing:
            super().reject(); return
        self._busy(False)
        if cancelled or result is None:
            self.status.setText('Innlasting avbrutt.' if cancelled else 'Grunnlag utilgjengelig: ' + (error or 'Ingen resultatdata'))
        else:
            try:
                callback(result)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
                self.status.setText('Kunne ikke vise grunnlag: ' + str(exc))
                traceback.print_exc()
        self.update_actions()

    def reload(self, *_):
        if self.worker is not None: return
        previous = str(self.scope.currentData() or '')
        self.session = None; self.rows = {}; self._part = ''; self.clear_findings(); self.refresh_rows()
        self.status.setText('Leser valgt jobb og lagret rapport ...')
        def operation(cancelled, progress):
            session = data.load_session(*self.args, cancelled=cancelled, progress=progress)
            chosen = previous if previous in dict(session.choices) else ''
            return session, chosen, data.load_scope(session, chosen, cancelled=cancelled, progress=progress)
        self._run(operation, self.loaded)

    def loaded(self, result):
        self.session, self._part, self.rows = result
        s = self.session
        with QSignalBlocker(self.scope):
            self.scope.clear(); self.scope.addItem('Hele uttrekket', '')
            for ident, name in s.choices: self.scope.addItem(name + ' | ' + ident, ident)
            self.scope.setCurrentIndex(max(0, self.scope.findData(self._part)))
        self.identity.setText(f'{self.args[1]} | {self.args[2]} | Noark {s.version or "ukjent"}\n'
                              f'Rapport: {s.report_rel}\nSHA-256: {s.report_sha}')
        self.status.setText('Lagret grunnlag lest. Ingen ny kontrollkj\u00f8ring.' +
                            (' Deler av KS/kontrolldekning er utilgjengelige; se Oversikt.' if s.qa_error or s.coverage_error else ''))
        self.refresh_rows()
        if self.tabs.currentIndex() == 1: self.load_findings(0)

    def change_scope(self, *_):
        if self.worker is not None or self.session is None: return
        part = str(self.scope.currentData() or '')
        self._part = part; self.rows = {}; self.clear_findings(); self.refresh_rows()
        self.status.setText('Leser valgt omfang ...')
        session = self.session
        self._run(lambda c,p: data.load_scope(session, part, cancelled=c, progress=p), self.scope_loaded)

    def scope_loaded(self, rows):
        self.rows = rows; self.status.setText('Lagret omfang lest. Ingen heluttrekkstall arves som arkivdeltall.')
        self.refresh_rows()
        if self.tabs.currentIndex() == 1: self.load_findings(0)

    def selected_filter(self):
        return str(self.filter.currentData() or 'all')

    def level(self):
        return max(0, self.levels.currentRow())

    def refresh_rows(self, *_):
        level = self.level(); selected = self.selected_filter()
        self.heading.setText(f'{level}. {data.LEVELS[level]}')
        rows = data.filtered(self.rows.get(level, ()), selected)
        self.table.fill([((r.group, r.label, r.value, r.status), r) for r in rows])
        self.measure_count.setText(f'{len(rows)} av {len(self.rows.get(level, ()))} visningsrader. '
                                   'M\u00e5leverdier, kontrollposter og funn telles separat.')
        # On level change, the scope-level KS tab must not be mistaken for a
        # level-specific view. Only level 0 exposes the scope-wide finding page.
        with QSignalBlocker(self.tabs):
            self.tabs.setTabEnabled(1, level == 0)
            if level != 0: self.tabs.setCurrentIndex(0)
        self.show_detail()

    def change_filter(self, *_):
        self.clear_findings(); self.refresh_rows()
        if self.tabs.currentIndex() == 1: self.load_findings(0)

    def change_tab(self, index):
        if index == 1 and self.session is not None: self.load_findings(0)
        else: self.show_detail()

    def clear_findings(self):
        self._page = self._total = 0; self.findings.fill([]); self.find_count.setText('Ikke innlastet')

    def load_findings(self, page):
        if page < 0 or self.worker is not None or self.session is None or self.level() != 0:
            return
        self.findings.fill([]); self.find_count.setText('Leser KS-side ...'); self.detail.clear()
        self.status.setText('Leser sidevis fra eksisterende KS-indeks ...')
        session, part, selected = self.session, self._part, self.selected_filter()
        self._run(lambda c,p: data.finding_page(session, part, selected, page, cancelled=c), self.findings_loaded)

    def findings_loaded(self, result):
        from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
        self._page, self._total = result['page'], result['total']
        self.findings.fill([((r.get('severity',''), str(r.get('source','')) + ' | ' + str(r.get('test_id','')),
            str(r.get('message',''))[:300], STATUSES.get(r.get('review_status'), r.get('review_status') or 'Ikke vurdert')), r)
            for r in result['rows']])
        self.find_count.setText(f'{self._page*100+1 if self._total else 0}-{min((self._page+1)*100,self._total)} av {self._total} funn')
        self.status.setText('KS-funn i valgt omfang og filter. Ikke faglig godkjenning.')
        self.show_detail()

    def current(self):
        return self.findings.selected() if self.tabs.currentIndex() == 1 else self.table.selected()

    def current_source(self):
        row = self.current()
        if isinstance(row, data.Row): return row.source, row.sha
        if isinstance(row, dict) and self.session:
            rel = str(row.get('source_ref') or '')
            return rel, self.session.evidence.get(rel, '')
        return '', ''

    def current_target(self):
        row = self.current()
        if isinstance(row, data.Row): return row.target
        if isinstance(row, dict) and self.session:
            # Only a uniquely mapped existing test ID; no heuristic inference
            # from text, line number, metadata value or Arkade test names.
            if str(row.get('source') or '') != 'DWM avleveringskontroll':
                levels = set(self.session.mapping.get(row.get('test_id'), ())) - {0}
                return next(iter(levels)) if len(levels) == 1 else None
        return None

    def show_detail(self, *_):
        row = self.current()
        if isinstance(row, data.Row):
            self.detail.setPlainText('\n'.join((row.group, row.label, row.value, row.status, row.detail,
                                                row.source, ('SHA-256: ' + row.sha) if row.sha else '')))
        elif isinstance(row, dict):
            self.detail.setPlainText(json.dumps(row, ensure_ascii=False, indent=2, default=str))
        else: self.detail.clear()
        self.update_actions()

    def update_actions(self):
        idle = self.worker is None and not self._closing
        loaded = idle and self.session is not None and bool(self.rows)
        self.prev.setEnabled(bool(loaded and self.navigation_target(-1) is not None))
        self.next.setEnabled(bool(loaded and self.navigation_target(1) is not None))
        rel, digest = self.current_source()
        self.source_button.setEnabled(bool(loaded and rel and digest and Path(rel).suffix.lower() in ('.json','.jsonl','.xml','.txt','.xsd','.log')))
        target = self.current_target(); self.target_button.setEnabled(bool(loaded and target is not None and target != self.level()))
        self.meta_button.setEnabled(bool(loaded and 1 <= self.level() <= 8))
        self.status_button.setEnabled(bool(loaded)); self.catalogue_button.setEnabled(idle)
        self.ks_button.setEnabled(bool(loaded and self.legacy)); self.classic_button.setEnabled(bool(loaded and self.legacy))
        self.find_prev.setEnabled(bool(loaded and self._page > 0))
        self.find_next.setEnabled(bool(loaded and (self._page+1)*100 < self._total))

    def navigation_target(self, direction):
        # Work through the visible properties first, then cross to the next
        # nonempty level. Finding pages have their own paging controls.
        item = self.table.currentItem()
        position = self.table.indexOfTopLevelItem(item) if item is not None else -1
        if self.tabs.currentIndex() == 0 and 0 <= position + direction < self.table.topLevelItemCount():
            return self.level(), position + direction
        level = data.next_level(self.level(), direction, self.rows, self.selected_filter())
        if level is None: return None
        return level, 0 if direction > 0 else -1

    def step(self, direction):
        target = self.navigation_target(direction)
        if target is None: return
        level, position = target
        self.levels.setCurrentRow(level)
        self.tabs.setCurrentIndex(0)
        count = self.table.topLevelItemCount()
        if count:
            self.table.setCurrentItem(self.table.topLevelItem(count-1 if position < 0 else position))

    def open_target(self):
        target = self.current_target()
        if target is not None: self.levels.setCurrentRow(target)

    def open_source(self):
        if self.worker is not None or self.session is None: return
        rel, digest = self.current_source()
        if not rel or not digest: return
        from .detail_viewer_v027_a48 import open_work
        open_work(self, self.session.snapshot.work, rel, digest, context='Faglig validering - valgt lagret evidens')

    def open_metadata(self):
        if self.worker is not None or self.session is None or not 1 <= self.level() <= 8: return
        from .metadata_distribution_v027_a47 import MetadataDialog
        try:
            data.check_revision(self.session)
            MetadataDialog(self.session.snapshot, self, kind=data.CODES[self.level()-1], part_id=self._part).exec()
            self.status.setText('Metadata/vurdering lukket. Velg Oppdater grunnlag for nye faglige registreringer.')
        except (OSError, ValueError, RuntimeError) as exc: QMessageBox.warning(self,'Metadata',str(exc))

    def open_catalogue(self):
        if self.worker is not None: return
        open_catalogue(self, self.session.version if self.session else '')

    def open_professional(self):
        if self.worker is not None or self.session is None: return
        from .professional_status_v027_a33 import ProfessionalStatusDialog
        try:
            data.check_revision(self.session)
            ProfessionalStatusDialog(self, analysis=self.session.snapshot).exec()
        except (OSError, ValueError, RuntimeError) as exc: QMessageBox.warning(self,'Faglig status',str(exc))

    def open_legacy(self, key):
        if self.worker is not None or self.session is None or not self.legacy: return
        # Legacy entry selects its own report revision. Do not promise that
        # it inherits the currently selected part or filter.
        if QMessageBox.question(self,'Eksisterende arbeidsflate',
            '\u00c5pner eksisterende arbeidsflate for valgt jobb. Omfang/filter og rapportvalg gj\u00f8res der. Fortsette?') == QMessageBox.StandardButton.Yes:
            self.legacy(key)
            self.status.setText('Bruk Oppdater grunnlag etter endringer i faglige vurderinger.')

    def cancel_load(self):
        if self.worker is not None:
            self.worker.requestInterruption(); self.cancel_button.setEnabled(False)
            self.status.setText('Avventer kontrollert avslutning av innlasting ...')

    def reject(self):
        if self.worker is not None:
            self._closing = True; self.cancel_load(); return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            self._closing = True; self.cancel_load(); event.ignore(); return
        super().closeEvent(event)


def open_catalogue(parent, version=''):
    """Reference-only lookup independent of Work; not normative approval."""
    from app.metadata_reference_v027_a49 import ReferenceContext
    from .metadata_reference_v027_a49 import CatalogueDialog
    try:
        reference = ReferenceContext(version if version in ('3.1','4.0','5.0') else '5.0')
        dialog = CatalogueDialog(reference, parent)
        dialog.setWindowTitle('Noark 5 - oppl\u00e6ring og oppslag (referanse)')
        # The a49 class labels its supplied context as a job version. This
        # entry supplies a pure reference, so correct that label in place.
        intro = dialog.layout().itemAt(0).widget()
        if isinstance(intro, QLabel):
            intro.setText('Jobb-uavhengig referanseoppslag. Velg Noark-versjon. Ingen ny kontrollkj\u00f8ring eller faglig godkjenning.')
        dialog.exec()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        QMessageBox.warning(parent,'Noark 5-oppslag',str(exc))


def install(window):
    """Add read routes after established a48-a64 startup hooks have run."""
    if getattr(window, '_v030_a1_installed', False) or not getattr(window,'_a45_navigation_installed',False):
        return False
    from . import navigation_v027_a45 as nav
    from .appearance_v0110_a3 import stylesheet_for
    def launch(_checked=False):
        jid = nav.selected(window)
        if not jid or nav.busy(window):
            return nav.info(window, 'Velg en registrert jobb og avslutt aktiv kj\u00f8ring f\u00f8r faglig validering.')
        try:
            binding = data.validation_target(window.api, jid)
            _, target = binding
            def legacy(key):
                if (not nav.busy(window) and nav.selected(window) == target.job_id
                        and data.same_validation_target(window.api, binding)):
                    return nav.open_workspace(window, key)
                return nav.info(window, 'Jobb eller kj\u00f8restatus er endret. Lukk og velg jobb p\u00e5 nytt.')
            dialog = ValidationDialog(target.work, target.job_id, target.name,
                                      target.uid, window, legacy=legacy)
            dialog.setStyleSheet(stylesheet_for(window.api.settings)); dialog.setFont(window.font()); dialog.exec()
        except (OSError, ValueError, RuntimeError, AttributeError, KeyError) as exc:
            QMessageBox.warning(window, 'Faglig validering', str(exc))
    action = QAction('Faglig validering ...', window); action.setObjectName('v030_a1_validation_action')
    action.triggered.connect(launch)
    window._toolbar.addAction(action)
    menu = next((a.menu() for a in window.menuBar().actions() if a.menu() and a.menu().title().replace('&','') == 'Rapport'), None)
    if menu is not None: menu.addAction(action)
    catalogue = QAction('Noark 5 - oppl\u00e6ring og oppslag ...',window)
    catalogue.triggered.connect(lambda _checked=False: open_catalogue(window))
    if menu is not None: menu.addAction(catalogue)
    else: window._toolbar.addAction(catalogue)
    overview = getattr(window,'_a2_overview_page',None)
    if overview is not None and overview.layout() is not None:
        entry = QPushButton('Faglig validering ...',overview); entry.setObjectName('v030_a1_validation_basic')
        entry.setAutoDefault(False); entry.clicked.connect(launch)
        overview.layout().addWidget(entry)
    window._v030_a1_installed = True
    return True
