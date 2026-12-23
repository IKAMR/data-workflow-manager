"""Native Qt workspace; no changes to execution or persistent review APIs."""
from __future__ import annotations

from .action_priority_v031_a20 import navigation as emphasize_navigation
from .window_layout_v030_a17 import exec_guided
from pathlib import Path
from dataclasses import asdict, replace
from types import SimpleNamespace
import json
import traceback
from time import monotonic

from PySide6.QtCore import Qt, QThread, Signal, Slot, QSignalBlocker, QTimer
from PySide6.QtGui import QAction, QColor, QBrush
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QListWidget, QHeaderView,
    QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget, QProgressBar,
    QTreeWidget, QTreeWidgetItem, QDialogButtonBox)

from app import validation_workspace_v030_a1 as data
from app import validation_presentation_v030_a2 as presentation


class LoadTask(QThread):
    progress = Signal(str)

    def __init__(self, operation, parent):
        super().__init__(parent)
        self.operation = operation
        self.result = None
        self.error = ''
        self.cancelled=False

    def run(self):
        try:
            value = self.operation(self.isInterruptionRequested, self.progress.emit)
            if not self.isInterruptionRequested():
                self.result = value
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.error = str(exc) or type(exc).__name__
                traceback.print_exc()
        finally:
            self.cancelled=self.isInterruptionRequested()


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
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.header().setStretchLastSection(True)
        self._values = []

    def fill(self, items):
        with QSignalBlocker(self):
            self.clear(); self._values = []
            for cells, value in items:
                item = QTreeWidgetItem([str(cell) for cell in cells])
                item.setData(0, Qt.ItemDataRole.UserRole, len(self._values))
                self._values.append(value)
                for col,cell in enumerate(cells):
                    item.setToolTip(col,str(cell))
                category = value.category if isinstance(value,data.Row) else data.SEVERITY.get(value.get('severity'),'') if isinstance(value,dict) else ''
                # A written status always accompanies colour. Theme text
                # remains the default for informational and unknown rows.
                tone = {'ok':'#359b68','error':'#dd706e','warning':'#d6a448','review':'#c7a45c'}.get(category)
                if tone: item.setForeground(0,QBrush(QColor(tone)))
                self.addTopLevelItem(item)
            if self.topLevelItemCount():
                self.setCurrentItem(self.topLevelItem(0))

    def selected(self):
        item = self.currentItem()
        key = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        return self._values[key] if type(key) is int and 0 <= key < len(self._values) else None


class ValidationDialog(QDialog):
    """One pinned job/Work session, all filters and scope remain in this window."""
    def __init__(self, work, job_id, job_name, uid, parent=None, *, legacy=None, format_source=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.args = (Path(work), str(job_id), str(job_name), str(uid))
        self.legacy = legacy
        if format_source is None and hasattr(getattr(parent,"api",None),"settings"):
            from app.format_assessment_v0111_a2 import chosen_format_source
            format_source=chosen_format_source(parent.api.settings)
        self.format_source = format_source
        self.session = None
        self.rows = {}
        self.worker = None
        self._saving_review = False
        self._result_callback = None
        self._closing = False
        self._part = ''
        self._page = 0
        self._total = 0
        self._group = None
        self._last_level=0;self._tabs_by_level={}
        self._doc_started=None;self._doc_count=None;self._doc_total=None;self._doc_phase='';self._doc_terminal=''
        self._doc_timer=QTimer(self);self._doc_timer.setInterval(1000);self._doc_timer.timeout.connect(self.document_progress)
        self.setObjectName('dwm_validation_v030_a1')
        self.setWindowTitle('DWM - Faglig validering')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1260, 800); self.setMinimumSize(760, 500); self.setSizeGripEnabled(True)
        outer = QVBoxLayout(self)
        self.identity = label(f'{job_id} | {job_name}', self); outer.addWidget(self.identity)
        controls = QHBoxLayout()
        controls.addWidget(QLabel('Omfang:', self)); self.scope = QComboBox(self)
        self.scope.addItem('Hele uttrekket', ''); self.scope.setMaximumWidth(650); controls.addWidget(self.scope, 2)
        controls.addWidget(QLabel('Vis:', self)); self.filter = QComboBox(self)
        for name, key in data.FILTERS: self.filter.addItem(name, key)
        self.filter.setMaximumWidth(245); controls.addWidget(self.filter, 1)
        controls.addStretch(1)
        self.info_button=button('Rapportgrunnlag ...',controls,self,self.show_report_info)
        self.reload_button = button('Oppdater grunnlag', controls, self, self.reload)
        self.cancel_button = button('Avbryt innlasting', controls, self, self.cancel_load)
        outer.addLayout(controls)
        self.status = label('Leser lagrede resultater ...', self); outer.addWidget(self.status)
        self.notice = label('Teknisk OK er ikke faglig godkjenning. Filtre er visningsvalg, ikke nye vurderingsstatuser.', self)
        outer.addWidget(self.notice)
        layout_controls=QHBoxLayout();outer.addLayout(layout_controls)
        self.phases = QTabWidget(self); outer.addWidget(self.phases, 1)
        # Explicitly staged phases: existing workspaces remain available via
        # the buttons below. Do not represent unimplemented phases as complete.
        content = QWidget(self.phases)
        for name in ('Leveranse', 'Innhold', 'Sammenheng', 'Periode', 'Godkjenning', 'Rapporter'):
            page = content if name == 'Innhold' else QWidget(self.phases)
            index = self.phases.addTab(page, name)
            if page is not content:
                page_layout=QVBoxLayout(page)
                if name == 'Rapporter':
                    page_layout.addWidget(label('Rapportprosess i Kvalitetssikring: mottaker, frosset forhåndsvisning, arkiveiers korrespondanse og eksplisitt eksport. Ingen ny kontroll.',page))
                else:
                    page_layout.addWidget(label(name+' – planlagt integrasjon. Denne fasen har foreløpig ingen ny valideringsmodell.',page))
                button('Åpne eksisterende Resultatvisninger ...',page_layout,page,lambda: self.open_legacy('classic'))
                button('Åpne eksisterende Kvalitetssikring ...',page_layout,page,lambda: self.open_legacy('ks'))
                page_layout.addStretch(1)
                self.phases.setTabToolTip(index, 'Planlagt fase; eksisterende arbeidsflater beholdes.')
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
        for i, width in enumerate((260,340,270,210)): self.table.setColumnWidth(i,width)
        self.measure_count = label('', measurements); ml.addWidget(self.measure_count)
        ml.addWidget(self.table, 1)
        self.tabs.addTab(measurements, 'Måleverdier (alle)')
        findings = QWidget(self.tabs); fl = QVBoxLayout(findings)
        self.find_scope_note=label('Kildebundne KS-funn. Oversikt omfatter alle nivåer; funn kan vises på flere nivåer.',findings)
        fl.addWidget(self.find_scope_note)
        self.find_all_levels=QCheckBox('Vis alle hovedområder i valgt omfang',findings)
        fl.addWidget(self.find_all_levels)
        self.a29_note=label('',findings);fl.addWidget(self.a29_note)
        modes=QHBoxLayout(); self.find_mode=QComboBox(findings)
        self.find_mode.addItem('Alle funnposter','rows');self.find_mode.addItem('Grupper per kilde / test / verdi','groups')
        modes.addWidget(self.find_mode)
        self.group_open=button('Vis valgt gruppes funn',modes,findings,self.open_group)
        self.group_reset=button('Vis alle funn',modes,findings,self.reset_group)
        self.group_info=label('',findings);modes.addWidget(self.group_info,1);fl.addLayout(modes)
        self.findings = Rows(('Alvorlighet', 'Kilde / test-ID', 'Melding', 'Faglig vurdering'), findings)
        for i, width in enumerate((100,275,445,230)): self.findings.setColumnWidth(i,width)
        fl.addWidget(self.findings, 1)
        paging = QHBoxLayout(); self.find_prev = button('Forrige side', paging, findings, lambda: self.load_findings(self._page-1))
        self.find_count = label('', findings); paging.addWidget(self.find_count, 1)
        self.find_next = button('Neste side', paging, findings, lambda: self.load_findings(self._page+1))
        emphasize_navigation(self.find_prev,self.find_next)
        fl.addLayout(paging); self.tabs.addTab(findings, 'Avvik / KS-funn')
        overview=QWidget(self.tabs);ol=QVBoxLayout(overview)
        ol.addWidget(label('Konsentrert oversikt. Alle opprinnelige måleverdier ligger i Måleverdier (alle).',overview))
        self.overview=Rows(('Område','Egenskap','Verdi','Status'),overview)
        for i,width in enumerate((245,340,230,240)):self.overview.setColumnWidth(i,width)
        ol.addWidget(self.overview,1)
        self.part_table=Rows(('Arkivdel','Mapper','Registreringer','Dok.beskr.','Dok.obj.','Status fra rapport'),overview)
        for i,width in enumerate((280,90,120,100,100,160)):self.part_table.setColumnWidth(i,width)
        self.part_table.setMaximumHeight(210);ol.addWidget(self.part_table)
        self.part_table.hide()
        self.tabs.addTab(overview,'Helhetsoversikt')
        years=QWidget(self.tabs);yl=QVBoxLayout(years)
        self.year_note=label('Årsfordelinger fra valgt rapport og omfang. Datoegenskapene holdes adskilt.',years);yl.addWidget(self.year_note)
        self.year_table=Rows(('År','Mapper','Registreringer','Journalposter','Dok.beskr.','Dok.obj.'),years)
        year_split=QSplitter(Qt.Orientation.Vertical,years);year_split.setChildrenCollapsible(False)
        year_split.addWidget(self.year_table)
        # Keep the lazy import, but do not put the whole chart in a scroll area.
        self.chart_scroll=QWidget(year_split);chart_layout=QVBoxLayout(self.chart_scroll)
        chart_layout.setContentsMargins(0,0,0,0)
        self.chart_scroll.setMinimumHeight(150);year_split.addWidget(self.chart_scroll);year_split.setSizes([260,360]);yl.addWidget(year_split,1);self.chart=None
        self.tabs.addTab(years,'Årsfordelinger')
        # Additive navigation: the full metadata editor and assessment dialogs
        # remain available. No duplicated observation or annotation stores.
        meta=QWidget(self.tabs);mal=QVBoxLayout(meta)
        self.meta_note=label('',meta);mal.addWidget(self.meta_note)
        self.meta_tab_button=button('Åpne metadata og verdier for valgt nivå ...',mal,meta,self.open_metadata)
        self.doc_tab_button=button('Åpne eksisterende Analyse / PUID ...',mal,meta,lambda:self.open_legacy('analysis'))
        self.prepare_doc_button=button('Klargjør lagret dokumentregister (A29) ...',mal,meta,self.prepare_documents)
        self.doc_status=label('Dokumentregister: ikke undersøkt',meta);mal.addWidget(self.doc_status)
        self.doc_progress=QProgressBar(meta);self.doc_progress.setRange(0,1);self.doc_progress.setValue(0);self.doc_progress.hide();mal.addWidget(self.doc_progress)
        self.doc_table=Rows(('PUID / identifisert format','Antall','Status'),meta)
        mal.addWidget(self.doc_table,1);self.doc_table.hide()
        mal.addStretch(1);self.meta_layout=mal;self.tabs.addTab(meta,'Metadata')
        assess=QWidget(self.tabs);asl=QVBoxLayout(assess)
        asl.addWidget(label('Samlet faglig status for valgt omfang – ikke avgrenset til valgt objektnivå.',assess))
        self.assess_table=Rows(('Område','Egenskap','Verdi','Status'),assess);asl.addWidget(self.assess_table,1)
        self.assess_button=button('Åpne eksisterende faglige vurderinger ...',asl,assess,self.open_professional)
        self.tabs.addTab(assess,'Vurderinger')
        from .analysis_overview_v030_a22 import OverviewPanel
        self.entry_overview=OverviewPanel(self)
        self.entry_tab=self.tabs.addTab(self.entry_overview,'Faglig inngangsoversikt')
        self.tabs.setCurrentIndex(self.entry_tab)
        self.detail = QPlainTextEdit(right); self.detail.setReadOnly(True); self.detail.setMinimumHeight(90)
        details=QWidget(right);dl=QVBoxLayout(details);dl.setContentsMargins(0,0,0,0)
        self.raw_toggle=QCheckBox('Vis rå funn-/rad-JSON (original evidens åpnes separat)',details);dl.addWidget(self.raw_toggle);dl.addWidget(self.detail,1)
        v = QSplitter(Qt.Orientation.Vertical, right); rl.removeWidget(self.tabs); v.addWidget(self.tabs); v.addWidget(details)
        v.setSizes([430,180]); rl.addWidget(v, 1)
        actions = QHBoxLayout()
        self.source_button = button('\u00c5pne evidens ...', actions, right, self.open_source)
        self.target_button = button('G\u00e5 til niv\u00e5', actions, right, self.open_target)
        self.meta_button = button('Metadata / vurderinger ...', actions, right, self.open_metadata)
        self.reference_button = button('Dokumentreferanser ...', actions, right, self.open_references)
        self.review_finding_button=button('Vurder valgt KS-funn ...',actions,right,self.review_finding)
        rl.addLayout(actions)
        split.addWidget(self.levels); split.addWidget(right); split.setSizes([220,1040]); split.setStretchFactor(1,1); layout.addWidget(split,1)
        nav = QHBoxLayout(); self.prev = button('Forrige', nav, self, lambda: self.step(-1))
        nav.addStretch(1); self.next = button('Neste', nav, self, lambda: self.step(1)); outer.addLayout(nav)
        emphasize_navigation(self.prev,self.next)
        bottom = QHBoxLayout()
        self.catalogue_button = button('Noark 5 - katalog / krav ...', bottom, self, self.open_catalogue)
        self.status_button = button('Samlet faglig status ...', bottom, self, self.open_professional)
        self.ks_button = button('Kvalitetssikring ...', bottom, self, lambda: self.open_legacy('ks'))
        self.classic_button = button('Resultatvisninger ...', bottom, self, lambda: self.open_legacy('classic'))
        bottom.addStretch(1); close = button('Lukk / tilbake', bottom, self, self.reject); outer.addLayout(bottom)
        emphasize_navigation(close)
        self.levels.setCurrentRow(0)
        self.levels.currentRowChanged.connect(self.change_level)
        self.scope.currentIndexChanged.connect(self.change_scope)
        self.filter.currentIndexChanged.connect(self.change_filter)
        self.tabs.currentChanged.connect(self.change_tab)
        self.table.currentItemChanged.connect(self.show_detail)
        self.findings.currentItemChanged.connect(self.show_detail)
        self.overview.currentItemChanged.connect(self.show_detail)
        self.assess_table.currentItemChanged.connect(self.show_detail)
        self.raw_toggle.toggled.connect(self.show_detail)
        self.find_mode.currentIndexChanged.connect(self.mode_changed)
        self.find_all_levels.toggled.connect(self.mode_changed)
        self.phases.currentChanged.connect(lambda *_:self.update_actions())
        self.year_table.currentItemChanged.connect(self.show_detail)
        self.doc_table.currentItemChanged.connect(self.show_detail)
        self.doc_table.itemDoubleClicked.connect(lambda *_:self.open_source())
        self.part_table.itemDoubleClicked.connect(self.choose_part)
        self.table.itemDoubleClicked.connect(lambda *_: self.activate_measurement())
        self.findings.itemDoubleClicked.connect(lambda *_: self.open_group() if self.find_mode.currentData()=='groups' else self.open_source())
        self.overview.itemDoubleClicked.connect(lambda *_: self.activate_measurement(overview=True))
        from .working_surface_layout_v030_a3 import LayoutController
        self.surface_layout=LayoutController(self,split,v,year_split,layout_controls,{
            'measurements':self.table,'findings':self.findings,'overview':self.overview,'parts':self.part_table,
            'years':self.year_table,'documents':self.doc_table,'assessments':self.assess_table})
        self.reload()

    def _busy(self, busy):
        for widget in (self.scope, self.filter, self.levels, self.tabs, self.phases, self.reload_button):
            widget.setEnabled(not busy)
        self.cancel_button.setEnabled(busy)
        self.update_actions()

    def _run(self, operation, callback):
        if self.worker is not None or self._closing:
            return
        self._result_callback = callback
        self.worker = LoadTask(operation, self)
        self._busy(True)
        self.worker.progress.connect(self.on_progress, Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        try:
            self.worker.start()
        except (RuntimeError,TypeError) as exc:
            worker=self.worker
            if worker.isRunning():
                worker.requestInterruption()
                self.status.setText('Oppstartsfeil – avventer avslutning: '+str(exc))
            else:
                self.worker=None;self._result_callback=None;worker.deleteLater();self._busy(False)
                self.status.setText('Kunne ikke starte innlasting: '+str(exc))
                self.end_document_progress('Feilet før start: '+str(exc))

    @Slot(str)
    def on_progress(self,message):
        self.status.setText(message)
        if self._doc_started is not None:
            if message.startswith('A29 filer: '):
                try:self._doc_count=int(message.split(': ',1)[1])
                except ValueError:pass
                self._doc_phase='Leser filinventar / avsluttende verifisering'
            else:self._doc_phase=message
            self.document_progress()

    @Slot()
    def _finished(self):
        worker = self.worker
        if worker is None or self.sender() is not worker:
            return
        worker.wait(); self.worker = None
        self._saving_review = False
        callback, self._result_callback = self._result_callback, None
        result, error = worker.result, worker.error
        cancelled = worker.cancelled or worker.isInterruptionRequested()
        worker.deleteLater()
        if self._closing:
            self.end_document_progress('Avbrutt ved lukking. Kontroller registerstatus ved ny åpning.')
            super().reject(); return
        self._busy(False)
        if cancelled or result is None:
            self.status.setText('Innlasting avbrutt.' if cancelled else 'Grunnlag utilgjengelig: ' + (error or 'Ingen resultatdata'))
            self.end_document_progress('Avbrutt – oppdater grunnlag før ny klargjøring.' if cancelled else 'Feilet: '+(error or 'Ingen resultatdata'))
        else:
            try:
                callback(result)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
                self.status.setText('Kunne ikke vise grunnlag: ' + str(exc))
                traceback.print_exc()
                self.end_document_progress('Feilet ved visning: '+str(exc))
        self.update_actions()

    def reload(self, *_):
        if self.worker is not None: return
        previous = str(self.scope.currentData() or '')
        self.session = None; self.rows = {}; self._part = ''; self._group=None; self.clear_findings(); self.refresh_rows()
        self.status.setText('Leser valgt jobb og lagret rapport ...')
        def operation(cancelled, progress):
            session = data.load_session(*self.args, cancelled=cancelled, progress=progress,
                                        **({"format_source": self.format_source} if self.format_source else {}))
            chosen = previous if previous in dict(session.choices) else ''
            return session, chosen, data.load_scope(session, chosen, cancelled=cancelled, progress=progress)
        self._run(operation, self.loaded)

    def loaded(self, result):
        self.session, self._part, self.rows = result
        s = self.session
        with QSignalBlocker(self.scope):
            self.scope.clear(); self.scope.addItem('Hele uttrekket', '')
            # Title is the primary UI label; exact ID remains attached and
            # visible in the tooltip, and disambiguates duplicate titles.
            titles=[n for _,n in s.choices]
            for ident,name in s.choices:
                self.scope.addItem(name if titles.count(name)==1 else name+' | '+ident,ident)
                self.scope.setItemData(self.scope.count()-1,ident,Qt.ItemDataRole.ToolTipRole)
            self.scope.setCurrentIndex(max(0, self.scope.findData(self._part)))
        self.identity.setText(f'{self.args[1]} | {self.args[2]} | Noark {s.version or "ukjent"}')
        profile = (s.qa_index or {}).get("format_assessment") or {}
        if profile:
            self.identity.setText(self.identity.text() + " | Formatprofil: " + profile["label"] +
                                  (" (PRONOM-grunnlag mangler)" if not profile.get("available") else ""))
        self.identity.setToolTip(f'Rapport: {s.report_rel}\nSHA-256: {s.report_sha}')
        # Explicitly accessible, not removed from the workspace.
        self.notice.setToolTip(self.identity.toolTip())
        self.status.setText('Lagret grunnlag lest. Ingen ny kontrollkj\u00f8ring.' +
                            (' Deler av KS/kontrolldekning er utilgjengelige; se Oversikt.' if s.qa_error or s.coverage_error else ''))
        self.refresh_rows()
        if self.tabs.currentIndex() == 1: self.load_findings(0)

    def show_report_info(self):
        if self.session:
            s=self.session
            info=self.identity.toolTip()+'\n\nOpprinnelig Noark-versjon: '+str(s.version or 'Ukjent')
            report=getattr(s.snapshot,'report',{}) or {}
            if isinstance(report,dict):
                for key,title in (('app_version','Lagret appversjon'),('format_version','Lagret rapportformat')):
                    info+='\n'+title+': '+str(report.get(key) or 'Ikke oppgitt i rapporten')
            for title,error in (('KS-grunnlag',s.qa_error),('Ekstern kontrollavstemming',s.coverage_error),('Siegfried-statistikk',s.inventory_error)):
                if error:info+='\n\n'+title+': '+str(error)
            info+='\n\nEldre grunnlag beholdes. Manglende eller ikke verifiserte felt betyr ikke at kontrollen feilet eller aldri ble kjørt.'
            QMessageBox.information(self,'Rapportgrunnlag',info)

    def change_scope(self, *_):
        if self.worker is not None or self.session is None: return
        part = str(self.scope.currentData() or '')
        self._part = part; self.rows = {}; self._group=None; self.clear_findings(); self.refresh_rows()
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
        from app.validation_findings_v031_a4 import GROUP
        for n in range(len(data.LEVELS)):
            item=self.levels.item(n)
            summary=next((r for r in self.rows.get(n,()) if r.group==GROUP and r.label=='Funnposter'),None)
            item.setText(f'{n}. {data.LEVELS[n]}'+(f' ({summary.value})' if summary else ''))
            item.setToolTip('Antall kildeposter i valgt omfang; ikke summer nivåer.' if summary else '')
        self.find_scope_note.setText('KS-funn i '+('hele valgt omfang' if level==0 or self.find_all_levels.isChecked() else data.LEVELS[level])+
            ' · kildeutfall og faglig vurdering er separate.')
        a29=[r for r in self.rows.get(level,()) if r.group=='Dokumentreferanser (A29)']
        self.a29_note.setVisible(bool(a29))
        self.a29_note.setText('A29: '+('ikke verifisert' if any(r.category=='missing' for r in a29) else
            (' · '.join(r.label+': '+r.value for r in a29 if r.value not in ('0','')) or 'ingen registrerte referanseobservasjoner')) +
            ' – operative observasjoner, ikke KS-funnposter. Åpne Dokumentreferanser for detaljer.' if a29 else '')
        rows = data.filtered(self.rows.get(level, ()), selected)
        self.table.fill([((r.group, r.label, r.value, r.status), r) for r in rows])
        self.measure_count.setText(f'{len(rows)} av {len(self.rows.get(level, ()))} visningsrader. '
                                   'M\u00e5leverdier, kontrollposter og funn telles separat.')
        compact=presentation.overview_rows(self.rows.get(level,()),level) if selected=='all' else rows
        self.overview.fill([((r.group,r.label,r.value,r.status),r) for r in compact])
        self.part_table.setVisible(level==2)
        self.refresh_parts()
        self.refresh_years()
        status_rows=[r for r in self.rows.get(0,()) if r.group=='Faglig status' or r.group.startswith('KS-funn (inkl.')]
        self.assess_table.fill([((r.group,r.label,r.value,r.status),r) for r in data.filtered(status_rows,selected)])
        self.meta_note.setText(f'{level}. {data.LEVELS[level]} – valgt omfang. Eksisterende metadataarbeidsflate åpnes med samme nivå og arkivdel.' if 1<=level<=8 else 'Metadata for XML-objektene ligger på nivå 1–8. Dokumentfil/PUID undersøkes i eksisterende Analyse.')
        self.refresh_document_panel()
        self.entry_overview.refresh(self.session,self.rows,self._part)
        self.show_detail()
        if hasattr(self,'surface_layout'):self.surface_layout.schedule()

    def change_level(self,*_):
        level=self.level()
        if self._last_level!=level:
            self._group=None;self.clear_findings()
            self._tabs_by_level[self._last_level]=self.tabs.currentIndex()
            self._last_level=level
            with QSignalBlocker(self.tabs):self.tabs.setCurrentIndex(self._tabs_by_level.get(level,self.entry_tab if level==0 else 2 if level in (2,9) else 0))
        self.refresh_rows()
        if self.tabs.currentIndex()==1 and self.session is not None:self.load_findings(0)

    def refresh_document_panel(self):
        relevant=self.level()==9
        self.doc_table.setVisible(relevant);self.doc_status.setVisible(relevant)
        self.meta_layout.setStretch(self.meta_layout.count()-1,0 if relevant else 1)
        rows=self.rows.get(9,())
        register=next((r for r in rows if r.group=='Dokumentregister (A29)'),None)
        self.prepare_doc_button.setText('Verifiser / oppdater dokumentregister (A29) ...' if register and register.value=='Tilgjengelig' else 'Klargjør lagret dokumentregister (A29) ...')
        groups=[r for r in data.filtered(rows,self.selected_filter()) if r.group.startswith('Siegfried – PUID-fordeling')]
        self.doc_table.fill([((r.label,r.value,r.status),r) for r in groups] if relevant else [])
        if self._doc_started is None:
            text='Dokumentregister: '+(register.value if register else 'Ikke undersøkt')
            if self._doc_terminal:text+=' | Siste klargjøring (hele uttrekket): '+self._doc_terminal
            self.doc_status.setText(text)

    def refresh_parts(self):
        s=self.session; parts=[]
        if s and s.snapshot is not None and self.level()==2:
            parts=[p for p in s.snapshot.parts if not self._part or (p.get('archive_part') or {}).get('system_id')==self._part]
        self.part_table.fill([((str((p.get('archive_part') or {}).get('title') or 'Uten tittel'),
            *(data.text(p.get(k)) for k in ('folder_count','registration_count','document_description_count','document_object_count')),
            data.text(p.get('status'))),p) for p in parts] if self.selected_filter()=='all' else [])

    def choose_part(self,*_):
        row=self.part_table.selected()
        if isinstance(row,dict):
            idx=self.scope.findData((row.get('archive_part') or {}).get('system_id'))
            if idx>=0:self.scope.setCurrentIndex(idx)

    def refresh_years(self):
        # Lazy chart import only when the new years tab is active. This also
        # preserves the established native startup isolation.
        if self.tabs.currentIndex()!=3:return
        s=self.session
        if not s or s.snapshot is None or not self.rows or self.selected_filter()!='all':
            self.year_table.fill([])
            if self.chart is not None:self.chart.hide()
            self.year_note.setText('Årsfordeling vises med Alle-filter og tilgjengelig rapportgrunnlag.');return
        from app.analysis_workspace_v027_a3 import annual_chart_data
        from .result_center_v018_a13 import YearBarChart
        idx=next((i for i,p in enumerate(s.snapshot.parts) if (p.get('archive_part') or {}).get('system_id')==self._part),None) if self._part else None
        if self._part and idx is None:
            self.year_table.fill([])
            if self.chart is not None:self.chart.hide()
            self.year_note.setText('Arkivdel ikke entydig.');return
        rows=annual_chart_data(s.snapshot,idx)
        self.year_table.fill([((r['year'],*(data.text(r.get(k)) for k in ('folder','registration','journal','document_description','document_object'))),r) for r in rows])
        if self.chart is None:
            self.chart=YearBarChart(self.chart_scroll);self.chart_scroll.layout().addWidget(self.chart)
        self.chart.set_data(SimpleNamespace(rows=rows),('folder','registration','journal','document_description','document_object'))
        self.chart.show()
        self.year_note.setText('Lagrede årsserier for valgt omfang (ikke fysisk filår). Alle fem årsserier beholdes; journalår er en egen datoegenskap.')

    def change_filter(self, *_):
        self._group=None; self.clear_findings(); self.refresh_rows()
        if self.tabs.currentIndex() == 1: self.load_findings(0)

    def change_tab(self, index):
        if index == 1 and self.session is not None: self.load_findings(0)
        elif index == 3:self.refresh_years();self.show_detail()
        else: self.show_detail()
        if hasattr(self,'surface_layout'):self.surface_layout.schedule()

    def mode_changed(self,*_):
        self._group=None
        self.clear_findings()
        self.refresh_rows()
        if self.tabs.currentIndex()==1 and self.session is not None:self.load_findings(0)

    def open_group(self):
        row=self.findings.selected()
        if self.worker is not None or not isinstance(row,dict) or '_validation_group' not in row:return
        self._group=row['_validation_group']
        with QSignalBlocker(self.find_mode):self.find_mode.setCurrentIndex(0)
        self.load_findings(0)

    def reset_group(self):
        self._group=None
        with QSignalBlocker(self.find_mode):self.find_mode.setCurrentIndex(0)
        if self.tabs.currentIndex()==1:self.load_findings(0)

    def clear_findings(self):
        self._page = self._total = 0; self.findings.fill([]); self.find_count.setText('Ikke innlastet')

    def load_findings(self, page):
        if page < 0 or self.worker is not None or self.session is None:
            return
        self.findings.fill([]); self.find_count.setText('Leser KS-side ...'); self.detail.clear()
        self.status.setText('Leser sidevis fra eksisterende KS-indeks ...')
        session, part, selected = self.session, self._part, self.selected_filter()
        group=self._group;grouped=self.find_mode.currentData()=='groups'
        level=0 if self.find_all_levels.isChecked() else self.level()
        self.group_info.setText('Valgt gruppe: '+' | '.join(x for x in group[:4] if x) if group else 'Alle grupper/funn i valgt omfang')
        self._run(lambda c,p: data.finding_page(session, part, selected, page, cancelled=c, group=group, grouped=grouped, level=level), self.findings_loaded)

    def findings_loaded(self, result):
        from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
        self._page, self._total = result['page'], result['total']
        if result.get('grouped'):
            self.findings.setColumnCount(4)
            self.findings.setHeaderLabels(('Alvorlighet','Kilde / test-ID','M-ID / verdi eller melding','Funnposter'))
            self.findings.fill([((r['_validation_group'][4], ' | '.join(r['_validation_group'][:2]),
                ' | '.join(x for x in (*r['_validation_group'][2:4],r['_validation_group'][5]) if x),r['count']),r) for r in result['rows']])
        else:
            self.findings.setColumnCount(6)
            self.findings.setHeaderLabels(('Alvorlighet','Kilde / test-ID','Melding','Faglig vurdering','Kontrolltype','M-ID'))
            from app.validation_findings_v031_a4 import context
            items=[]
            for r in result['rows']:
                ctx=r.get('_a4_context') or context(r,self.session.version,self.session.mapping)
                mid=ctx['source_metadata_id'] or (ctx['field_metadata_id']+' (felt)' if ctx['field_metadata_id'] else '')
                items.append(((r.get('severity',''),str(r.get('source',''))+' | '+str(r.get('test_id','')),
                    str(r.get('message',''))[:300],STATUSES.get(r.get('review_status'),r.get('review_status') or 'Ikke vurdert'),
                    ctx['kind'],mid),r))
            self.findings.fill(items)
        self.find_count.setText(f'{self._page*100+1 if self._total else 0}-{min((self._page+1)*100,self._total)} av {self._total} '+('grupper ('+str(result['finding_total'])+' funnposter)' if result.get('grouped') else 'funn'))
        self.status.setText('KS-funn i valgt omfang, hovedområde og filter. Ikke faglig godkjenning.')
        self.show_detail()
        if hasattr(self,'surface_layout'):self.surface_layout.schedule()

    def current(self):
        index=self.tabs.currentIndex()
        if index==getattr(self,'entry_tab',-1):return None
        return {0:self.table,1:self.findings,2:self.overview,3:self.year_table,4:self.doc_table,5:self.assess_table}.get(index,self.table).selected() if index!=4 or self.level()==9 else None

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
            from app.validation_findings_v031_a4 import levels
            targets=levels(row,self.session.mapping,self.session.version)
            return next((n for n in targets if n and n!=self.level()),None)
        return None

    def show_detail(self, *_):
        row = self.current()
        if row is not None and self.raw_toggle.isChecked():
            self.detail.setPlainText(json.dumps(asdict(row) if isinstance(row,data.Row) else row,ensure_ascii=False,indent=2,default=str))
        elif isinstance(row, data.Row):
            self.detail.setPlainText('\n'.join((row.group, row.label, row.value, row.status, row.detail,
                                                row.source, ('SHA-256: ' + row.sha) if row.sha else '')))
        elif isinstance(row, dict):
            if '_validation_group' in row:
                self.detail.setPlainText('Gruppe av kildefunn: '+' | '.join(x for x in row['_validation_group'] if x)+'\nFunnposter: '+str(row['count'])+'\nÅpne gruppen for enkeltfunn og deres eksisterende vurderinger. Ingen tverrkilde-dobbelttelling er forsøkt.')
            elif 'finding_key' in row:
                from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
                from app.validation_findings_v031_a4 import context
                ctx=row.get('_a4_context') or context(row,self.session.version,self.session.mapping)
                extra=['Kontrolltype: '+ctx['kind'],'Noark-versjon (valgt rapport): '+ctx['version'],
                       'Hovedområde: '+', '.join(data.LEVELS[n] for n in ctx['levels']),
                       'XPath (fra kilde): '+str(row.get('xpath') or 'Ikke oppgitt'),
                       'Dokument-/objekt-ID (fra kilde): '+str(row.get('object_id') or 'Ikke oppgitt'),
                       'Arkivdel-ID (fra kilde/kontekst): '+str(row.get('_validation_part_id') or 'Ikke entydig')]
                if ctx['catalog_name']:extra.append('Arkade-katalog: '+ctx['catalog_name'])
                if ctx['field_metadata_id']:
                    extra.append('Kontrollfelt (katalogkobling, ikke funnets opprinnelige M-ID): '+ctx['field']+' / '+ctx['field_metadata_id']+
                                 '\nXSD-kilde: '+ctx['schema_path']+' @ '+ctx['schema_commit'])
                rel,digest=self.current_source()
                if digest:extra.append('Evidens-SHA-256: '+digest)
                extra.append('Ingen automatisk normativ konklusjon eller faglig godkjenning.')
                self.detail.setPlainText(presentation.finding_detail(row,STATUSES)+'\n\n'+'\n'.join(extra))
            else:self.detail.setPlainText(presentation.readable(row))
        else: self.detail.clear()
        self.update_actions()

    def update_actions(self):
        idle = self.worker is None and not self._closing
        loaded = idle and self.session is not None and bool(self.rows)
        self.prev.setEnabled(bool(loaded and self.phases.currentIndex()==1 and self.navigation_target(-1) is not None))
        self.next.setEnabled(bool(loaded and self.phases.currentIndex()==1 and self.navigation_target(1) is not None))
        rel, digest = self.current_source()
        self.source_button.setEnabled(bool(loaded and rel and digest and Path(rel).suffix.lower() in ('.json','.jsonl','.xml','.txt','.xsd','.log')))
        target = self.current_target(); self.target_button.setEnabled(bool(loaded and target is not None and target != self.level()))
        self.meta_button.setEnabled(bool(loaded and 1 <= self.level() <= 8))
        self.meta_tab_button.setEnabled(self.meta_button.isEnabled())
        self.doc_tab_button.setEnabled(bool(loaded and self.legacy))
        self.assess_button.setEnabled(bool(loaded))
        self.info_button.setEnabled(bool(loaded))
        self.review_finding_button.setEnabled(bool(loaded and self.tabs.currentIndex()==1 and isinstance(self.current(),dict) and self.current().get("finding_key")))
        self.find_all_levels.setEnabled(bool(loaded))
        self.prepare_doc_button.setEnabled(bool(loaded and self.level() in (0,8,9)))
        self.reference_button.setEnabled(bool(loaded and self.level() in (0,8,9)))
        self.find_mode.setEnabled(bool(loaded));self.group_open.setEnabled(bool(loaded and self.find_mode.currentData()=='groups' and self.findings.selected()))
        self.group_reset.setEnabled(bool(loaded and (self._group or self.find_mode.currentData()=='groups')))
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
        self.select_measurement_level(level)
        count = self.table.topLevelItemCount()
        if count:
            self.table.setCurrentItem(self.table.topLevelItem(count-1 if position < 0 else position))

    def activate_measurement(self, overview=False):
        row=self.current()
        if isinstance(row,data.Row) and row.group in ('Dokumentreferanser (A29)','Dokumentregister (A29)'):
            self.open_references()
        elif overview and self.current_target() is not None and self.current_target()!=self.level():
            self.open_target()
        else:self.open_source()

    def open_target(self):
        row=self.current()
        if isinstance(row,data.Row) and row.group in ('Dokumentreferanser (A29)','Dokumentregister (A29)'):
            self.open_references();return
        target = self.current_target()
        if target is not None:self.select_measurement_level(target)

    def select_measurement_level(self,level):
        self._tabs_by_level[self.level()]=self.tabs.currentIndex()
        self._group=None;self.clear_findings()
        self._last_level=level
        with QSignalBlocker(self.levels),QSignalBlocker(self.tabs):
            self.levels.setCurrentRow(level);self.tabs.setCurrentIndex(0)
        self.refresh_rows()

    def document_progress(self):
        if self._doc_started is None:return
        seconds=int(monotonic()-self._doc_started)
        total,count=self._doc_total,self._doc_count
        if type(total) is int and total>0 and count is not None:
            self.doc_progress.setRange(0,total);self.doc_progress.setValue(min(count,total))
            self.doc_progress.setFormat('%v / %m filer (%p %)')
        else:
            self.doc_progress.setRange(0,0)
        count_text=f' · {count:,} filer lest'.replace(',',' ') if count is not None else ' · antall ennå ikke målt'
        self.doc_status.setText(f'A29 pågår: {self._doc_phase}{count_text} · {seconds} s. Fullført først etter verifisering.')

    def end_document_progress(self,message):
        if self._doc_started is None:return
        seconds=int(monotonic()-self._doc_started)
        self._doc_timer.stop();self._doc_started=None
        self._doc_terminal=message+f' ({seconds} s)'
        self.doc_progress.hide()
        self.refresh_document_panel()
        self.status.setText('Dokumentregister: '+self._doc_terminal)

    def review_finding(self):
        row=self.current()
        if self.worker is not None or not self.session or not isinstance(row,dict) or not row.get('finding_key'):return
        from app.validation_findings_v031_a4 import save_existing
        from app.ks_workshop_v022_a12 import actor_from_profile
        from app.user_profile import load_user_profile
        from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
        dialog=QDialog(self);dialog.setWindowTitle('Faglig vurdering av eksisterende KS-funn')
        dialog.resize(900,650);layout=QVBoxLayout(dialog)
        layout.addWidget(label('Vurder samme KS-funn – ingen ny funnpost opprettes.',dialog))
        evidence=QPlainTextEdit(dialog);evidence.setReadOnly(True)
        evidence.setPlainText(str(row.get('source'))+' | '+str(row.get('test_id'))+'\n'+str(row.get('message')))
        split=QSplitter(Qt.Orientation.Vertical,dialog);split.setChildrenCollapsible(False);split.addWidget(evidence)
        form=QWidget(split);fields=QVBoxLayout(form);fields.setContentsMargins(0,0,0,0)
        status=QComboBox(dialog);status.addItem('Velg faglig vurdering','')
        for code,title in STATUSES.items():status.addItem(title,code)
        status.setCurrentIndex(max(0,status.findData(row.get('review_status',''))));fields.addWidget(status)
        comment=QPlainTextEdit(dialog);comment.setPlainText(row.get('review_comment') or '')
        comment.setPlaceholderText('Faglig kommentar / begrunnelse (påkrevd)');fields.addWidget(comment,1)
        split.addWidget(form);split.setSizes([300,180]);layout.addWidget(split,1)
        ks=QCheckBox('Ta med i rapport',dialog);ks.setChecked(row.get('include_in_ks',True) or row.get('include_in_depot',True));layout.addWidget(ks)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,dialog)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lagre");buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        layout.addWidget(buttons);buttons.rejected.connect(dialog.reject)
        def confirmed():
            if not status.currentData() or not comment.toPlainText().strip():
                QMessageBox.warning(dialog,'Faglig vurdering','Velg status og skriv begrunnelse.');return
            dialog.accept()
        buttons.accepted.connect(confirmed)
        if exec_guided(dialog,"review_finding_editor",owner=self)!=QDialog.DialogCode.Accepted:return
        try:
            profile=load_user_profile()
            if profile is None or not profile.is_complete:
                from gui_qt.depot_review_v019_a2 import ReviewUserProfileDialog
                if ReviewUserProfileDialog(self).exec_policy()!=QDialog.DialogCode.Accepted:return
                profile=load_user_profile()
            actor=actor_from_profile(profile)
        except (OSError,ValueError,RuntimeError) as exc:
            QMessageBox.warning(self,'Faglig vurdering',str(exc));return
        session=self.session
        values=dict(status=status.currentData(),comment=comment.toPlainText(),user=actor,
                    include_in_ks=ks.isChecked(),include_in_depot=ks.isChecked())
        # The existing paged writer is atomic. Do not turn a completed write
        # into a silent cancellation; cancel/reload after the write settles.
        def operation(c,p):
            p('Verifiserer og lagrer eksisterende KS-vurdering')
            if c():raise ValueError('Lagring avbrutt før start')
            return save_existing(session,row,**values)
        def completed(event):
            self.status.setText('KS-vurdering lagret – oppdaterer grunnlaget')
            self.reload()
        self._saving_review=True
        self._run(operation,completed)
        if self.worker is not None:self.cancel_button.setEnabled(False)
        else:self._saving_review=False

    def open_references(self):
        if self.worker is not None or self.session is None:return
        from app.document_workflow_v031_a7 import reference_summary, reference_controls
        from .document_references_v031_a3 import ReferenceDialog
        session, part = self.session, self._part
        row=self.current()
        category=(row.raw_preview or {}).get('reference_category','') if isinstance(row,data.Row) and row.group=='Dokumentreferanser (A29)' else ''
        def operation(cancelled, progress):
            controls,issues=reference_controls(session,part,cancelled=cancelled,progress=progress)
            result=reference_summary(session,part,cancelled=cancelled,progress=progress)
            if result is None:
                _,_,reason=data.document_register_status(session,cancelled=cancelled)
                issues=list(issues)+['A29: '+reason]
            return result,controls,issues
        def completed(value):
            result,controls,issues=value
            meta,db,counts=result if result is not None else (None,None,None)
            dialog=ReferenceDialog(self,session,part,meta,db,counts=counts,controls=controls,issues=issues,
                                   initial_category=category)
            dialog.exec()
            if dialog.saved:self.reload()
        self._run(operation,completed)

    def prepare_documents(self):
        if self.worker is not None or self.session is None or self.level() not in (0,8,9):return
        from .index_batch_v027_a54 import confirm
        if not confirm(self,'Dokumentregister',
            'Klargjør eller verifiser A29-register for hele uttrekket fra lagret Siegfried-evidens og verifisert XML. '
            'Gyldig register med referansedetaljer gjenbrukes. Eldre register beholdes. Ingen ny Siegfried- eller A280-kjøring. Fortsette?'):return
        session=self.session;part=self._part
        self._doc_terminal='';self._doc_started=monotonic();self._doc_count=None
        # A210 inventory can describe a different historical run than A29.
        # Do not use it as the denominator without a verified common run.
        self._doc_total=None;self._doc_phase='Kontrollerer lagret grunnlag og XML'
        self.doc_progress.show();self.document_progress();self._doc_timer.start()
        self.status.setText('Klargjør dokumentregister (A29) ...')
        def operation(cancelled,progress):
            from app.document_index_v027_a29 import build_document_index
            data.check_revision(session,cancelled)
            progress('Verifiserer XML og lagret filinventar for hele uttrekket')
            meta=build_document_index(session.snapshot,inventory=session.inventory,cancelled=cancelled,progress=lambda n:progress(f'A29 filer: {n}'))
            data.check_revision(session,cancelled)
            progress('Register lest / klargjort – kontrollerer valgt omfang')
            new_session=replace(session,document_meta=meta)
            rows=data.load_scope(new_session,part,cancelled=cancelled,progress=progress)
            return meta,rows
        def completed(result):
            meta,rows=result
            self.session.document_meta=meta
            self.scope_loaded(rows)
            status=next((r for r in rows.get(9,()) if r.group=='Dokumentregister (A29)'),None)
            if status and status.value=='Tilgjengelig':
                self.end_document_progress('Ferdig / verifisert. Hele uttrekkets register: '+str(meta.get('files_total','ukjent'))+
                    ' filer, '+str(meta.get('linked_files','ukjent'))+' entydig arkivdelkoblet.')
            else:self.end_document_progress('Register lest / klargjort, men valgt omfang er ikke verifisert. Se måleverdier.')
        self._run(operation,completed)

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
            ProfessionalStatusDialog(self, analysis=self.session.snapshot, initial_scope='part:'+self._part if self._part else 'extract',
                                     **({"format_source":self.format_source} if self.format_source else {})).exec()
        except (OSError, ValueError, RuntimeError) as exc: QMessageBox.warning(self,'Faglig status',str(exc))

    def open_legacy(self, key):
        if self.worker is not None or self.session is None or not self.legacy: return
        # Legacy entry selects its own report revision. Do not promise that
        # it inherits the currently selected part or filter.
        if QMessageBox.question(self,'Eksisterende arbeidsflate',
            '\u00c5pner eksisterende arbeidsflate for valgt jobb. Omfang/filter og rapportvalg gj\u00f8res der. Fortsette?') == QMessageBox.StandardButton.Yes:
            self.legacy(key)
            if key=='ks':
                # The established KS dialog returns on close. Re-read its
                # existing Work ledger; never keep the old counts as current.
                self.reload()
            else:
                self.status.setText('Bruk Oppdater grunnlag etter endringer i faglige vurderinger.')

    def cancel_load(self):
        if self._saving_review:return
        if self.worker is not None:
            self.worker.requestInterruption(); self.cancel_button.setEnabled(False)
            self.status.setText('Avventer kontrollert avslutning av innlasting ...')

    def reject(self):
        if self._saving_review:
            self.status.setText("Avventer bekreftet avslutning av KS-lagring ...");return
        if self.worker is not None:
            self._closing = True; self.cancel_load(); return
        super().reject()

    def closeEvent(self, event):
        if self._saving_review:
            self.status.setText("Avventer bekreftet avslutning av KS-lagring ...");event.ignore();return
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
    from .working_surface_layout_v030_a3 import install_setup
    install_setup()
    def launch(_checked=False, *, expected=None):
        jid = nav.selected(window)
        if not jid or nav.busy(window):
            return nav.info(window, 'Velg en registrert jobb og avslutt aktiv kj\u00f8ring f\u00f8r faglig validering.')
        try:
            binding = data.validation_target(window.api, jid)
            _, target = binding
            if expected is not None and (target.job_id != expected.job_id or target.uid != expected.job_uid
                    or Path(target.work).resolve() != Path(expected.work).resolve()):
                return nav.info(window, 'Jobbvalget i hovedvinduet samsvarer ikke med Analyse. Velg samme jobb først.')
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
    from app.format_assessment_v0111_a2 import chosen_format_source, FORMAT_SOURCES
    overview = getattr(window,'_a2_overview_page',None)
    if overview is not None and overview.layout() is not None:
        entry = QPushButton('Faglig validering ...',overview); entry.setObjectName('v030_a1_validation_basic')
        entry.setAutoDefault(False); entry.clicked.connect(launch)
        overview.layout().addWidget(entry)
    # Basic starts from the extraction rather than a list of specialist
    # results. The existing validation entry remains callable, and Advanced
    # actions are intentionally unchanged.
    if overview is not None and overview.layout() is not None:
        from .extraction_home_v031_a5 import ExtractionHome
        from app.format_assessment_v0111_a2 import chosen_format_source, FORMAT_SOURCES
        def home_context():
            jid=nav.selected(window)
            if not jid or nav.busy(window):
                raise ValueError('Velg en registrert jobb og avslutt aktiv kjøring.')
            binding=data.validation_target(window.api,jid)
            mode=chosen_format_source(window.api.settings)
            profile=next(label for key,label,_ in FORMAT_SOURCES if key==mode)
            return binding,profile

        def thematic_analysis(snapshot, part_id='', *, binding=None, model=None, from_review=False, theme=None, owner=None):
            # Resolve the actual installed class at invocation (including
            # DAKM, detail integration and PUID/export wrappers).
            from app.review_overview_v031_a13 import analysis_part_index
            idx=analysis_part_index(snapshot,part_id)
            dialog=window._analysis_dialog_class(snapshot,window)
            dialog.setStyleSheet(stylesheet_for(window.api.settings));dialog.setFont(window.font())
            if idx is not None:
                dialog.part.setCurrentIndex(dialog.part.findData(idx))
            if theme:
                for i in range(dialog.areas.count()):
                    if dialog.areas.item(i).text()==theme:
                        dialog.areas.setCurrentRow(i)
                        break
            # KS is not an Analyse annotation. Open the same revision-bound
            # guided ledger, never infer a KS decision from a thematic row.
            go_to_ks=[False]
            ks=QPushButton('KS-funn og vurderinger …' if not from_review else 'Tilbake til KS-funn i faglig gjennomgang',dialog)
            emphasize_navigation(ks)
            ks.setAutoDefault(False)
            ks.setToolTip('Samme KS-register som faglig gjennomgang. Årsfilter gjelder ikke KS-funn.'+
                (' Går tilbake til opprinnelig omfang.' if from_review else ' Bruker valgt entydig arkivdel.'))
            def open_ks():
                if from_review:
                    go_to_ks[0]=True;dialog.accept();return
                ordinal=dialog.part.currentData()
                selected=''
                if ordinal is not None:
                    if type(ordinal) is not int or not 0<=ordinal<len(snapshot.parts):
                        return nav.info(window,'Arkivdel er ikke entydig.')
                    selected=(snapshot.parts[ordinal].get('archive_part') or {}).get('system_id') or ''
                    if not selected:return nav.info(window,'Arkivdel er ikke entydig.')
                    try:analysis_part_index(snapshot,selected)
                    except ValueError as exc:return nav.info(window,str(exc))
                guided_review('findings',selected,expected=binding,model=model,initial_level=0)
            ks.clicked.connect(open_ks)
            dialog.layout().addWidget(ks)
            try:exec_guided(dialog,'analysis',owner=owner or window)
            finally:dialog.deleteLater()
            return go_to_ks[0]

        def guided_review(mode=None, part_id='', expected=None, model=None, initial_level=None, initial_theme=None, from_combined=False, unassigned=False, expected_index=None, bound_session=None, from_home_period=False, owner=None):
            try:
                if nav.busy(window) or not nav.selected(window):
                    return nav.info(window,'Velg en registrert jobb og avslutt aktiv kjøring.')
                binding=data.validation_target(window.api,nav.selected(window))
                if expected is not None and binding!=expected:
                    return nav.info(window,'Valgt jobb er endret. Oppdater uttrekksoversikten.')
                target=binding[1]
                from . import parallel_review_v032_a35 as parallel
                existing=parallel.current(window)
                if owner is None and existing is not None:
                    if existing._a35_binding!=binding:
                        return nav.info(window,'En faglig gjennomgang for en annen jobb er åpen. Lukk den før du bytter grunnlag.')
                    if from_home_period:
                        # Keep the active step 6 selection/kladd unchanged.
                        session=existing.session
                        if session is None:raise ValueError('Vent til faglig gjennomgang har lastet grunnlaget.')
                        data.check_revision(session)
                        if not model or model.get('report_sha')!=session.report_sha or (part_id and part_id not in dict(session.choices)):
                            raise ValueError('Rapport eller arkivdel er endret.')
                        return parallel.open_period_insight(window,session,part_id)
                    from .index_windows_v030_a17 import bring_forward
                    bring_forward(existing)
                    return existing
                def guard():
                    valid=(not nav.busy(window) and nav.selected(window)==target.job_id
                           and data.same_validation_target(window.api,binding))
                    if not valid:nav.info(window,'Jobb eller Work er endret; ingen vurdering lagres.')
                    return valid
                if part_id:
                    # Keep the exact a5 report/part binding before opening a scoped review.
                    from app.analysis_workspace_v027_a2 import load_analysis
                    from app import individual_analysis_v027_a46 as a46
                    snap=load_analysis(target.work,target.job_id,target.name,target.uid)
                    if (not model or not model.get('report_rel') or
                        snap.report_path.resolve()!=a46.work_file(Path(target.work).resolve(),model['report_rel']).resolve() or
                        a46._digest(snap.report_path)!=model.get('report_sha') or
                        part_id not in dict(data.part_choices(snap.report)[0])):
                        return nav.info(window,'Rapport eller arkivdel er endret. Oppdater uttrekksoversikten.')
                def open_review_analysis(session,part,*,theme=None):
                    if not guard():return
                    from app.validation_workspace_v030_a1 import check_revision
                    check_revision(session)
                    return thematic_analysis(session.snapshot,part,from_review=True,theme=theme,owner=dialog)
                def open_period(parent,session,part):
                    from noark5_workflow.reporting.period_assessment_a16 import assessment_path, work_assessment_path
                    from .result_center_v018_a13 import PeriodReviewDialog
                    def verify():
                        if not guard():raise ValueError('Jobb eller Work er endret.')
                        data.check_revision(session)
                        if part and part not in dict(session.choices):raise ValueError('Arkivdel er ikke entydig.')
                        jobs=window.api.selected_report_jobs((target.job_id,))
                        if len(jobs)!=1:raise ValueError('Jobben er ikke entydig.')
                        job=jobs[0]
                        actual=assessment_path(job).resolve()
                        expected=work_assessment_path(session.snapshot.work,target.job_id).resolve()
                        if actual!=expected:raise ValueError('Periodevurderingens Work er ikke entydig.')
                        return job
                    job=verify()
                    class GuardedPeriod(PeriodReviewDialog):
                        def _save(self):
                            try:verify()
                            except (OSError,ValueError,RuntimeError) as exc:
                                QMessageBox.warning(self,'Periodevurdering',str(exc));return
                            super()._save()
                    return exec_guided(GuardedPeriod(job,session.snapshot.report,native_id=part,parent=parent),'period',owner=parent)==QDialog.DialogCode.Accepted
                def open_unassigned(session):
                    if not guard():return
                    data.check_revision(session)
                    guided_review('findings',expected=binding,
                        model={'report_rel':session.report_rel,'report_sha':session.report_sha},
                        initial_level=0,unassigned=True,bound_session=session,
                        expected_index=tuple(session.qa_index.get(k) for k in ('index_sha256','fingerprint')),owner=dialog)
                from .professional_review_v031_a6 import GuidedReview
                dialog=GuidedReview(target,chosen_format_source(window.api.settings),window,
                                    guard=guard,mode=mode,part=part_id,settings=window.api.settings,
                                    initial_level=initial_level,open_analysis=open_review_analysis,open_period=open_period,
                                    initial_theme=initial_theme,unassigned=unassigned,open_unassigned=open_unassigned,expected_index=expected_index,bound_session=bound_session,open_combined=None if from_combined else lambda session,part:open_combined(session=session,part=part,binding=binding,
                                        return_label='← Tilbake til faglig gjennomgang',owner=dialog),
                                    expected_report_sha=model.get('report_sha','') if (part_id or initial_level is not None) and model else '')
                if from_combined:dialog.close_btn.setText('← Tilbake til samlet faglig vurdering')
                elif from_home_period:dialog.close_btn.setText('← Tilbake til uttrekksoversikt')
                dialog.setStyleSheet(stylesheet_for(window.api.settings));dialog.setFont(window.font())
                if owner is None:
                    try:return parallel.open_review(window,dialog,binding)
                    except BaseException:
                        dialog.start_timer.stop();dialog.deleteLater();raise
                try:exec_guided(dialog,'review',owner=owner)
                finally:dialog.deleteLater()
            except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
                QMessageBox.warning(window,'Faglig gjennomgang',str(exc))

        def open_combined(*,session=None,part='',binding=None,model=None,
                          return_label='← Tilbake til uttrekksoversikt',initial_records=False,owner=None):
            try:
                current=data.validation_target(window.api,nav.selected(window))
                if binding is not None and current!=binding:
                    raise ValueError('Valgt jobb eller Work er endret.')
                target=current[1]
                def guard():
                    return (not nav.busy(window) and nav.selected(window)==target.job_id
                            and data.same_validation_target(window.api,current))
                if not guard():raise ValueError('Avslutt aktiv kjøring og velg riktig jobb.')
                from .professional_review_v031_a6 import review_operation
                if session is None:
                    session=review_operation(window,lambda cancelled,progress:data.load_session(
                        target.work,target.job_id,target.name,target.uid,cancelled=cancelled,progress=progress,
                        format_source=chosen_format_source(window.api.settings)))
                if not guard() or session.snapshot.job_uid!=target.uid:
                    raise ValueError('Jobbidentitet endret under innlasting.')
                if model and model.get('report_sha') and model['report_sha']!=session.report_sha:
                    raise ValueError('Rapporten er endret. Oppdater uttrekksoversikten.')
                data.check_revision(session)
                if part and part not in dict(session.choices):
                    raise ValueError('Arkivdel er ikke entydig.')
                def route(key,scope,*,unassigned=False):
                    from .parallel_review_v032_a35 import current as current_review
                    if current_review(window) is not None and owner is None:
                        raise ValueError('Faglig gjennomgang er allerede åpen. Lukk steg 7 for å fortsette i den.')
                    if not guard():raise ValueError('Jobb eller Work er endret.')
                    data.check_revision(session)
                    guided_review('findings' if unassigned or key in ('new','clarification','findings') else 'structure',scope,
                        expected=current,model={'report_rel':session.report_rel,'report_sha':session.report_sha},
                        initial_level=0 if unassigned or key in ('new','clarification','findings') else 9 if key=='formats' else 8 if key=='references' else 1,
                        initial_theme={'period':'period','preservation':'thematic','formats':'formats','references':'references','new':'new','clarification':'clarification','findings':'all'}.get(key),from_combined=True,unassigned=unassigned,
                        expected_index=tuple(session.qa_index.get(k) for k in ('index_sha256','fingerprint')) if unassigned else None,
                        bound_session=session if unassigned else None,owner=dialog)
                from .combined_review_v031_a16 import CombinedReview
                dialog=CombinedReview(owner or window,session,part=part,guard=guard,route=route,return_label=return_label,initial_records=initial_records)
                dialog.setStyleSheet(stylesheet_for(window.api.settings));dialog.setFont(window.font())
                try:
                    exec_guided(dialog,'combined',owner=owner or window)
                    if initial_records and guard():return dialog.model
                finally:dialog.deleteLater()
            except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
                QMessageBox.warning(window,'Samlet faglig vurdering',str(exc))

        def home_route(binding,key,part_id='',model=None):
            try:
                target=binding[1]
                if nav.busy(window) or nav.selected(window)!=target.job_id or not data.same_validation_target(window.api,binding):
                    return nav.info(window,'Jobb eller Work er endret. Oppdater uttrekksoversikten.')
                from .parallel_review_v032_a35 import current as current_review
                if current_review(window) is not None and (key=='structure' or key in {f'level:{n}' for n in range(1,9)}):
                    from .structure_review_v031_a8 import ObjectBrowserA8
                    def verify():
                        return (not nav.busy(window) and nav.selected(window)==target.job_id and data.same_validation_target(window.api,binding))
                    existing=current_review(window)
                    session=existing.session
                    if session is None or existing._a35_binding!=binding:raise ValueError('Faglig gjennomgang har ikke lastet samme grunnlag.')
                    data.check_revision(session)
                    if not verify() or not model or model.get('report_sha')!=session.report_sha or (part_id and part_id not in dict(session.choices)):
                        raise ValueError('Rapport eller arkivdel er endret.')
                    kind=data.CODES[int(key.split(':')[1])-1] if key.startswith('level:') else ('arkivdel' if part_id else 'arkiv')
                    specialist=ObjectBrowserA8(session,window,guard=verify,initial_kind=kind,archive_part=part_id)
                    try:exec_guided(specialist,'objects',owner=window)
                    finally:specialist.deleteLater()
                    return
                if key in {f'level:{n}' for n in range(1,10)}:
                    level=int(key.split(':')[1])
                    if not model or not model.get('report_sha'):
                        return nav.info(window,'Rapportgrunnlag mangler. Oppdater uttrekksoversikten.')
                    if level!=9:
                        return guided_review('structure',expected=binding,model=model,initial_level=level)
                    # File inventory uses exactly the established format workspace.
                    key='formats'
                if key in ('review_note','review_decision','review_records','review_history'):
                    from app.analysis_workspace_v027_a2 import load_analysis
                    from app import individual_analysis_v027_a46 as a46
                    def guard():
                        if nav.busy(window) or nav.selected(window)!=target.job_id or not data.same_validation_target(window.api,binding):
                            raise ValueError('Jobb eller Work er endret.')
                        snap=load_analysis(target.work,target.job_id,target.name,target.uid)
                        if (not model or not model.get('report_rel') or not model.get('report_sha') or
                                snap.report_path.resolve()!=a46.work_file(Path(target.work).resolve(),model['report_rel']).resolve() or
                                a46._digest(snap.report_path)!=model['report_sha']):
                            raise ValueError('Rapportgrunnlaget er endret. Oppdater uttrekksoversikten.')
                        if part_id and part_id not in dict(data.part_choices(snap.report)[0]):
                            raise ValueError('Valgt arkivdel er ikke entydig.')
                        return snap
                    snap=guard()
                    if key=='review_records':return open_combined(part=part_id,binding=binding,model=model,initial_records=True)
                    if key=='review_decision':
                        from .combined_review_v031_a16 import open_scope_decision
                        def saved():
                            from .window_layout_v030_a17 import qt_valid
                            panel=getattr(window,'_a5_extraction_panel',None)
                            if qt_valid(panel) and panel.active and panel.binding==binding:
                                panel.refresh_assessments()
                        return open_scope_decision(window,snap,model['report_sha'],part_id,guard,on_saved=saved)
                    from .extraction_review_v031_a36 import open_note,open_history
                    if key=='review_note':return open_note(window,snap,model['report_sha'],part_id,guard)
                    return open_history(window,snap,part_id)
                if key=='validation':return launch()
                if key=='legacy_findings':return window._a3_open_qa()
                if key in ('quality','findings'):return guided_review('findings',part_id,expected=binding,model=model,initial_level=0)
                if key=='structure':return guided_review('structure',part_id,expected=binding,model=model)
                if key=='period':return guided_review('structure',part_id,expected=binding,model=model,initial_level=0,initial_theme='period',from_home_period=True)
                if key=='xml':
                    from app.analysis_workspace_v027_a2 import load_analysis
                    from app.xml_insight_v032_a35 import archive_ref
                    from .professional_review_v031_a6 import review_operation
                    from .detail_viewer_v027_a48 import open_ref
                    snap=load_analysis(target.work,target.job_id,target.name,target.uid)
                    if not model or not model.get('report_sha'):raise ValueError('Rapportgrunnlag mangler.')
                    ref,version=review_operation(window,lambda c,p:archive_ref(snap,model['report_sha'],c),title='XML-innsyn')
                    return open_ref(window,ref,version=version,scope_id=part_id,protected=(target.work,))
                if key=='analysis':
                    from app.analysis_workspace_v027_a2 import load_analysis
                    from app import individual_analysis_v027_a46 as a46
                    snap=load_analysis(target.work,target.job_id,target.name,target.uid)
                    if (not model or not model.get('report_rel') or not model.get('report_sha') or
                            snap.report_path.resolve()!=a46.work_file(Path(target.work).resolve(),model['report_rel']).resolve() or
                            a46._digest(snap.report_path)!=model['report_sha']):
                        return nav.info(window,'Rapportgrunnlaget er endret eller mangler. Oppdater uttrekksoversikten.')
                    return thematic_analysis(snap,part_id,binding=binding,model=model)
                if key=='formats':
                    from app.analysis_workspace_v027_a2 import load_analysis
                    from . import individual_analysis_v027_a46 as individual
                    snap=load_analysis(target.work,target.job_id,target.name,target.uid)
                    if model and model.get('report_sha'):
                        from app import individual_analysis_v027_a46 as a46
                        if (not model.get('report_rel') or
                                snap.report_path.resolve()!=a46.work_file(Path(target.work).resolve(),model['report_rel']).resolve() or
                                a46._digest(snap.report_path)!=model['report_sha']):
                            return nav.info(window,'Rapporten er endret. Oppdater uttrekksoversikten.')
                    from .professional_review_v031_a6 import review_operation
                    from app.document_index_v027_a29 import selected_inventory
                    def inventory(c,p):
                        try:return selected_inventory(snap,cancelled=c),''
                        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
                            if c():raise InterruptedError('Avbrutt')
                            return {},str(exc)
                    saved,error=review_operation(window,inventory,title='PUID – lagret grunnlag',
                                                initial_message='Verifiserer lagret A210/Siegfried …')
                    if nav.busy(window) or nav.selected(window)!=target.job_id or not data.same_validation_target(window.api,binding):
                        return nav.info(window,'Jobb eller Work er endret.')
                    if part_id and part_id not in dict(data.part_choices(snap.report)[0]):
                        return nav.info(window,'Valgt arkivdel er ikke entydig.')
                    dialog=individual.Noark5ControlWorkspaceV46(snap,window.api.settings,window,initial_part=part_id)
                    dialog.configure_guided_entry()
                    dialog.attach_saved_inventory(saved,error)
                    dialog.close_button.setText('← Tilbake til uttrekksoversikt')
                    dialog.setStyleSheet(stylesheet_for(window.api.settings))
                    try:exec_guided(dialog,'formats')
                    finally:dialog.deleteLater()
                    return
                return nav.open_workspace(window,{'reports':'ks','classic':'classic'}[key])
            except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
                QMessageBox.warning(window,'Uttrekksoversikt',str(exc))

        def open_home(_checked=False):
            # Compatibility for hosts without the actual Basic navigation.
            if not nav.selected(window) or nav.busy(window):
                return nav.info(window,'Velg en registrert jobb og avslutt aktiv kjøring.')
            try:
                binding,profile=home_context()
                home=ExtractionHome(binding[1],profile,window)
                home.setStyleSheet(stylesheet_for(window.api.settings))
                home.setFont(window.font());exec_guided(home,'extraction',owner=window)
                if home.choice:
                    home_route(binding,home.choice,getattr(home,'part_id',''),getattr(home,'model',None))
            except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
                QMessageBox.warning(window,'Uttrekksoversikt',str(exc))
        from .extraction_navigation_v031_a5 import install_basic_home
        install_basic_home(window, overview, entry, open_home, launch,
                           context=home_context,route=home_route,review=guided_review,combined=open_combined)
    window._a22_open_validation_from_analysis = lambda snapshot: launch(expected=snapshot)
    window._v030_a1_installed = True
    return True
