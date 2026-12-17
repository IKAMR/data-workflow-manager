"""Separate read-only Noark insight session; no operational job or writable API."""
from __future__ import annotations

from .action_priority_v031_a20 import navigation as emphasize_navigation
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QProcess, QSignalBlocker, QSize, QTimer, Qt
from PySide6.QtGui import QAction, QImageReader, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
    QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QPushButton, QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QTabWidget)

from app import portable_insight_v027_a52 as access
from app import detail_viewer_v027_a48 as detail
from .detail_viewer_v027_a48 import Task, DetailDialog, plain, settings
from .index_windows_v030_a17 import open_dialog as open_index_dialog

KIND_LABELS = dict(zip(access.KINDS, ('Arkiv', 'Arkivdel', 'Klassifikasjonssystem', 'Klasse',
    'Mappe / sak', 'Registrering / journalpost', 'Dokumentbeskrivelse', 'Dokumentobjekt')))
FIELD_LABELS = (('Alle indekserte felt', 'all'), ('System-ID', 'native'), ('Mappe-ID / saksnummer', 'case'),
                ('Registrerings-ID', 'registration'), ('Journalpostnummer', 'journalpost'),
                ('Tittel', 'title'), ('Filreferanse', 'file'), ('Status', 'status'), ('XML-type', 'type'))
SCOPES = (('Hele uttrekket', 'all'), ('Direkte barn av nivå', 'children'), ('Hele underhierarkiet', 'descendants'))


def _button(parent, row, text, callback):
    button = QPushButton(text, parent)
    # A search field handles Return itself. Never let QDialog promote
    # an unrelated action (Source selection, index build, close) to default.
    button.setAutoDefault(False)
    button.setDefault(False)
    button.clicked.connect(callback)
    row.addWidget(button)
    return button


class IndexWaitTask(Task):
    """Expected cooperative cancellation is not an uncaught console traceback."""
    def run(self):
        try:
            self.result=self.task(self.isInterruptionRequested,self.progress.emit)
        except Exception as exc:
            self.error=str(exc) or type(exc).__name__


class WaitDialog(QDialog):
    """One cancellable task with a protected origin, not a modal main window."""
    def __init__(self, parent, title, task):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(760, 235)
        self.result_value = None
        self.error = ''
        self.cancelled = False
        self._done = False
        outer = QVBoxLayout(self)
        from .index_activity_v030_a32 import ActivityPanel
        self.activity=ActivityPanel(self); outer.addWidget(self.activity)
        self.activity.begin('insight')
        self.cancel_button = _button(self, outer, 'Avbryt', self.reject)
        self.worker = IndexWaitTask(task, self)
        self.worker.progress.connect(self.activity.update_message,Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self._ready)
        # Start only after the non-modal ownership reservation is established.

    def _ready(self):
        if not self.worker.wait(0):
            QTimer.singleShot(25,self,self._ready); return
        self._done = True
        self.activity.finish('cancelled' if self.cancelled else 'failed' if self.worker.error else 'finished')
        self.error = self.worker.error or ''
        self.result_value = self.worker.result
        if self.cancelled and isinstance(self.result_value, access.DocumentCopy):
            try:
                self.result_value.close()
            except OSError as exc:
                self.error = 'Kunne ikke rydde avbrutt lokal kopi: ' + str(exc)
            self.result_value = None
        self.done(QDialog.DialogCode.Rejected if self.cancelled or self.error else QDialog.DialogCode.Accepted)

    def reject(self):
        if self._done:
            super().reject()
        else:
            self.cancelled = True
            self.worker.requestInterruption()
            self.cancel_button.setEnabled(False)
            self.activity.cancel()

    def accept(self):
        if not self._done:
            self.reject(); return
        super().accept()

    def closeEvent(self, event):
        if not self._done:
            self.reject(); event.ignore()
        else:
            super().closeEvent(event)


def _run(parent, title, task):
    from .index_windows_v030_a17 import allowed, active, bring_forward, wait_dialog
    if not allowed(parent):
        bring_forward(active(parent))
        return None
    dialog = WaitDialog(parent, title, task)
    result = wait_dialog(dialog, started=dialog.worker.start)
    dialog.deleteLater()
    if dialog.error and not dialog.cancelled:
        QMessageBox.warning(parent, title, dialog.error)
    elif dialog.error and dialog.error.startswith('Kunne ikke rydde'):
        QMessageBox.warning(parent, title, dialog.error)
    return dialog.result_value if result == QDialog.DialogCode.Accepted else None


def _open_context(parent, work, report_rel, manifest_rel):
    return _run(parent, 'Åpne skrivebeskyttet innsyn', lambda c,p: access.open_context(
        work, report_rel, manifest_rel, cancelled=c, progress=p))


class PortableDetail(DetailDialog):
    """Reuse A48's internal viewer; portable sessions do not invoke its editor."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.external.hide(); self.external.setEnabled(False); self.choose_editor.hide(); self.choose_editor.setEnabled(False)

    def _busy(self,busy):
        super()._busy(busy)
        self.external.setEnabled(False); self.choose_editor.setEnabled(False)

    def _external(self, choose=False):
        return None


def open_ref(parent,ref,**kwargs):
    from .index_windows_v030_a17 import allowed, active, bring_forward
    if not allowed(parent):
        bring_forward(active(parent)); return
    open_index_dialog(PortableDetail(ref,parent,**kwargs))


class CopyDialog(QDialog):
    """A private verified PDF/image copy. No active links or original-file launch."""
    def __init__(self, parent, copy, ctx):
        super().__init__(parent)
        self.copy = copy
        self.ctx = ctx
        self.pdf = None
        self.page = 0
        self.setWindowTitle('Verifisert dokumentkopi – skrivebeskyttet')
        self.resize(950, 780)
        outer = QVBoxLayout(self)
        outer.addWidget(plain(f'Lokal kopi · {copy.size:,} byte · {copy.algorithm.upper()} · '+('samsvar med lagret attest' if copy.attested else 'hash beregnet ved åpning; historisk attest mangler')+'\n'+copy.digest, self))
        if copy.origin: outer.addWidget(plain(str(copy.origin),self))
        outer.addWidget(plain('Kontroll av kopiens bytes, ikke en garanti for trygt innhold eller en ny depotgodkjenning.', self))
        self.status = plain('', self); outer.addWidget(self.status)
        row = QHBoxLayout()
        self.previous = _button(self, row, '← Forrige side', lambda: self._pdf_page(self.page-1))
        self.next = _button(self, row, 'Neste side →', lambda: self._pdf_page(self.page+1))
        emphasize_navigation(self.previous,self.next)
        row.addStretch(1)
        _button(self, row, 'Åpne med…', lambda: self._external(choose=True))
        _button(self, row, 'Standard visningsprogram', self._external)
        _button(self, row, 'Kopier originalsti', self._copy_path)
        _button(self, row, 'Filplassering (kopi)', self._folder)
        _button(self, row, 'Lukk', self.reject)
        outer.addLayout(row)
        self.scroll = QScrollArea(self); self.scroll.setWidgetResizable(False)
        self.image = QLabel(self.scroll); self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.image); outer.addWidget(self.scroll, 1)
        self.previous.hide(); self.next.hide()
        if copy.path.suffix.lower() in access.OFFICE_SUFFIXES:
            self.status.setText('Kontrollert Office-container. Ingen intern Office-renderer. Åpne lokal kopi i betrodd program ved behov.')
        elif copy.path.suffix.lower() == '.pdf':
            try:
                from PySide6.QtPdf import QPdfDocument
                self.pdf = QPdfDocument(self)
                self.pdf.load(str(copy.path))
                if self.pdf.pageCount() < 1:
                    raise ValueError('Ingen lesbar PDF-side')
                self._pdf_page(0)
            except (ImportError, AttributeError, TypeError, RuntimeError, ValueError, OSError) as exc:
                self.status.setText('Intern PDF-visning utilgjengelig. Velg eventuelt et betrodd visningsprogram: ' + str(exc))
        else:
            try:
                reader = QImageReader(str(copy.path)); reader.setAutoTransform(True)
                size = reader.size()
                if not size.isValid() or size.width() < 1 or size.height() < 1 or size.width()*size.height() > 80_000_000:
                    raise ValueError('Ukjent eller for stor bildestørrelse for intern visning')
                reader.setScaledSize(size.scaled(QSize(1500, 1500), Qt.AspectRatioMode.KeepAspectRatio))
                image = reader.read()
                if image.isNull():
                    raise ValueError(reader.errorString())
                self._show_image(image)
                self.status.setText('Forhåndsvisning av første bilde; originalfilen er uendret.')
            except (RuntimeError, ValueError, OSError) as exc:
                self.status.setText('Intern bildevisning utilgjengelig: ' + str(exc))

    def _show_image(self, image):
        self.image.setPixmap(QPixmap.fromImage(image)); self.image.resize(image.size())

    def _pdf_page(self, page):
        if self.pdf is None or not 0 <= page < self.pdf.pageCount():
            return
        try:
            points = self.pdf.pagePointSize(page)
            if points.width() <= 0 or points.height() <= 0:
                raise ValueError('Ugyldig PDF-sidestørrelse')
            factor = min(2.0, 1500/max(points.width(), points.height()))
            size = QSize(max(1, round(points.width()*factor)), max(1, round(points.height()*factor)))
            image = self.pdf.render(page, size)
            if image.isNull():
                raise ValueError('PDF-siden kan ikke gjengis')
            self.page = page; self._show_image(image)
            self.status.setText(f'PDF · side {page+1} av {self.pdf.pageCount()} · lenker er ikke aktive')
            for widget, enabled in ((self.previous, page>0), (self.next, page+1<self.pdf.pageCount())):
                widget.setVisible(self.pdf.pageCount()>1); widget.setEnabled(enabled)
        except (ValueError, TypeError, AttributeError, OverflowError, RuntimeError, OSError) as exc:
            self.status.setText('PDF-forhåndsvisning feilet: ' + str(exc))

    def _copy_path(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(str(self.copy.origin or self.copy.path))

    def _folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.copy.path.parent)))

    def _external(self, choose=False):
        key = 'portable_insight/a52/viewer/' + self.copy.path.suffix.lower()[1:]
        initial = str(settings().value(key, '') or '')
        exe = initial
        if choose:
            exe, _ = QFileDialog.getOpenFileName(self, 'Velg betrodd visningsprogram', initial or str(Path.home()),
                                                 'Programfiler (*.exe);;Alle filer (*)')
            if not exe:
                return
        answer = QMessageBox.question(self, 'Åpne lokal kopi',
            'Bare den verifiserte lokale kopien sendes til valgt program. Programmet kan lage egne lokale filer. '
            'Dokumentinnhold kan være utrygt; bruk kun betrodd visningsprogram. Lukk programmet før innsynsdialogen lukkes. Fortsette?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            from app.file_insight_v030_a20 import viewer_command
            # Reverify the private copy immediately before external handoff.
            from hashlib import new as hash_new
            with self.copy.path.open('rb') as stream:
                digest = hash_new(self.copy.algorithm)
                for block in iter(lambda: stream.read(access.BLOCK), b''):
                    digest.update(block)
            if digest.hexdigest() != self.copy.digest:
                raise ValueError('Lokal kopi er endret – åpne en ny verifisert kopi')
            if exe:
                command = viewer_command(exe,self.copy.path,(self.ctx.work,self.ctx.source_root))
                launched = QProcess.startDetached(command[0], command[1:], str(self.copy.path.parent))
                ok = launched[0] if isinstance(launched, tuple) else launched
            else:
                from PySide6.QtCore import QUrl
                from PySide6.QtGui import QDesktopServices
                ok = QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.copy.path)))
            if not ok:
                raise ValueError('Kunne ikke starte valgt visningsprogram')
            if choose: settings().setValue(key, exe)
            self.status.setText('Lokal kopi åpnet eksternt. Lukk visningsprogrammet før denne dialogen.')
        except (ValueError, OSError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Dokumentinnsyn', str(exc))

    def done(self, result):
        if self.pdf is not None:
            self.pdf.close()
        super().done(result)


def show_document(parent, ctx, ident):
    copy = _run(parent, 'Kontroller dokumentkopi', lambda c,p: access.prepare_document(ctx, ident, cancelled=c, progress=p))
    if copy is None:
        return
    show_verified_copy(parent, copy, ctx)


def show_verified_copy(parent, copy, ctx):
    """One lifecycle for verified physical and object-bound copies."""
    try:
        if copy.path.suffix.lower() in access.TEXT_SUFFIXES:
            # The copy is already verified against the indexed document digest.
            # A48 reads the immutable local copy; compute SHA-256 if the original
            # uses SHA-512. The expected digest is never taken from a live path.
            digest = copy.digest if copy.algorithm == 'sha256' else access._fingerprint(copy.path.parent, copy.path.name).digest
            ref = detail.work_ref(copy.path.parent, copy.path.name, digest, label='Verifisert dokumentkopi')
            if ctx.source_attested:
                from .detail_viewer_v027_a48 import open_ref as open_text
                open_text(parent,ref,context='Verifisert lokal kopi',protected=(ctx.work,ctx.source_root))
            else:
                open_ref(parent,ref,context='Verifisert lokal kopi; originalfilen endres ikke.')
        else:
            open_index_dialog(CopyDialog(parent, copy, ctx))
    finally:
        try:
            copy.close()
        except OSError as exc:
            QMessageBox.warning(parent, 'Midlertidig dokumentkopi',
                'Kunne ikke fjerne lokal visningskopi. Lukk visningsprogrammet og fjern mappen etterpå:\n' +
                str(copy.path.parent) + '\n' + str(exc))


class AccessDialog(QDialog):
    """Only read methods. Filter/page/selection stack is local to this dialog."""
    def __init__(self, ctx, parent=None, *, initial_object=0, live_selection=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.ctx = ctx
        self.live_selection = live_selection
        self.spec = access.Search()
        self.anchor = 0
        self.stack = []
        self.rows = {}
        self.current = None
        self.doc_info = None
        self.result_data = None
        self._filling = True
        self._pending = False
        self.setObjectName('dwm_portable_insight_v027_a52')
        self.setWindowTitle('Innsyn – ' + (ctx.job_name or ctx.job_id or ctx.job_uid) + ' – skrivebeskyttet')
        self.resize(1350, 800); self.setMinimumSize(760, 500); self.setSizeGripEnabled(True)
        outer = QVBoxLayout(self)
        outer.addWidget(plain('Skrivebeskyttet innsyn · ' + (ctx.job_id or ctx.job_uid) + ' · intern autorisert kopi', self))
        outer.addWidget(plain('Internt autorisert innsyn. Ingen ny kontroll eller lagring av vurderinger.',self))
        source_row = QHBoxLayout()
        self.source_status = plain(ctx.source_status, self); source_row.addWidget(self.source_status, 1)
        _button(self, source_row, 'Velg Source (XML)…', self._source)
        self.detach = _button(self, source_row, 'Koble fra Source', self._detach)
        _button(self, source_row, 'Kilde og integritet…', self._integrity)
        _button(self, source_row, 'Lagret depotrapport…', self._report)
        _button(self, source_row, 'Søk i XML-metadata…', self._metadata_search)
        if self.live_selection is not None:
            _button(self, source_row, 'Dokumentfulltekst…', self._document_text_search)
        outer.addLayout(source_row)
        self.tabs=QTabWidget(self); outer.addWidget(self.tabs,1)
        self.hierarchy_tab=QWidget(self.tabs); outer=QVBoxLayout(self.hierarchy_tab)
        from .insight_search_v027_a54 import SearchPanel
        self.common=SearchPanel(self); self.tabs.addTab(self.common,'Søk'); self.tabs.addTab(self.hierarchy_tab,'Arkivstruktur')
        self.tabs.setCurrentWidget(self.hierarchy_tab if initial_object or live_selection is None else self.common)
        filters = QHBoxLayout()
        self.field = QComboBox(self)
        for label, key in FIELD_LABELS: self.field.addItem(label, key)
        filters.addWidget(self.field)
        self.query = QLineEdit(self); self.query.setMaxLength(240); self.query.setClearButtonEnabled(True)
        self.query.setPlaceholderText('Søk i indekserte felt – Enter eller Søk'); filters.addWidget(self.query, 2)
        self.exact = QCheckBox('Eksakt', self); filters.addWidget(self.exact)
        self.kind = QComboBox(self); self.kind.addItem('Alle nivåer', '')
        for k in access.KINDS: self.kind.addItem(KIND_LABELS[k], k)
        filters.addWidget(self.kind)
        self.part = QComboBox(self); self.part.addItem('Alle arkivdeler', 0)
        for p in access.parts(ctx):
            title = p['title'] or p['native_id'] or 'Uten tittel'
            self.part.addItem(f"{title} [#{p['id']}]", p['id'])
        self.part.setMinimumContentsLength(14); self.part.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        filters.addWidget(self.part)
        _button(self, filters, 'Søk', self._apply)
        _button(self, filters, 'Tøm', self._clear)
        outer.addLayout(filters)
        navigation = QHBoxLayout()
        self.back = _button(self, navigation, '← Tilbake til søk', self._back)
        self.scope = QComboBox(self)
        for label,key in SCOPES: self.scope.addItem(label,key)
        navigation.addWidget(self.scope)
        self.crumb = plain('Hele uttrekket', self); navigation.addWidget(self.crumb, 1)
        self.up = _button(self, navigation, 'Ett nivå opp', self._up)
        emphasize_navigation(self.back,self.up)
        self.prev = _button(self, navigation, '« Forrige side', lambda: self._page(-1))
        self.page_label = plain('', self); navigation.addWidget(self.page_label)
        self.next = _button(self, navigation, 'Neste side »', lambda: self._page(1))
        emphasize_navigation(self.prev,self.next)
        outer.addLayout(navigation)
        self.results_status = plain('', self); outer.addWidget(self.results_status)
        split = QSplitter(Qt.Orientation.Horizontal, self); split.setChildrenCollapsible(False)
        self.table = QTableWidget(0, 6, split)
        self.table.setObjectName('v027_a52_search_results')
        self.table.setHorizontalHeaderLabels(('Nivå', 'System-ID', 'Tittel / filreferanse', 'Status', 'XML-linje', 'Direkte barn'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide()
        self.table.setSortingEnabled(False)
        for i,w in enumerate((160, 225, 290, 125, 80, 95)): self.table.setColumnWidth(i,w)
        header = self.table.horizontalHeader(); header.setSectionsClickable(True)
        header.sectionClicked.connect(self._sort)
        split.addWidget(self.table)
        self.details = QPlainTextEdit(split); self.details.setReadOnly(True); split.addWidget(self.details)
        split.setStretchFactor(0, 3); split.setStretchFactor(1, 2); outer.addWidget(split, 1)
        actions = QHBoxLayout()
        self.hierarchy = _button(self, actions, 'Vis i arkivstruktur', self._locate)
        self.children = _button(self, actions, 'Vis underobjekter', self._drill)
        self.xml = _button(self, actions, 'Vis XML-linje…', self._xml)
        self.document = _button(self, actions, 'Vis dokument…', self._document)
        self.history = _button(self, actions, 'Vurderingshistorikk…', self._history)
        actions.addStretch(1); _button(self, actions, 'Lukk', self.reject); outer.addLayout(actions)
        outer.addWidget(plain('Objektsøk gjelder A37s første direkte skalarfelt. Bruk «Søk i XML-metadata» for gjentatte/nøstede felt og journal/endringslogg. '
                              'Dokumentfulltekst er et separat, valgfritt oppslag i ordinær Work. Sortering gjelder hele treffutvalget.', self))
        self.query.returnPressed.connect(self._apply)
        self.query.textChanged.connect(self._changed)
        self.exact.toggled.connect(self._changed)
        for combo in (self.field, self.kind, self.part, self.scope): combo.currentIndexChanged.connect(self._changed)
        self.table.itemSelectionChanged.connect(self._selected)
        self.table.cellDoubleClicked.connect(lambda *_: self._activate())
        enter = QAction('Vis valgt objekt / underobjekter', self.table)
        enter.setShortcut('Return'); enter.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        enter.triggered.connect(self._activate); self.table.addAction(enter)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        for label, slot in (('Vis i arkivstruktur', self._locate), ('Vis underobjekter', self._drill),
                            ('Vis XML-linje', self._xml), ('Vis dokument', self._document), ('Vurderingshistorikk', self._history)):
            action = QAction(label, self.table); action.triggered.connect(slot); self.table.addAction(action)
        self._filling = False
        self._source_state()
        QTimer.singleShot(0, lambda: self._initial(initial_object))
        self.tabs.currentChanged.connect(self._tab_changed)

    def _tab_changed(self, _index):
        if self.tabs.currentWidget() is self.hierarchy_tab and self.result_data is None:
            self._load(access.Search())

    def _initial(self, ident):
        if self.tabs.currentWidget() is self.common and not ident:
            self.common.show_historical(); return
        if ident:
            try:
                spec = access.locate(self.ctx, ident)
                self._load(spec, selected=ident)
                return
            except (OSError, ValueError, RuntimeError) as exc:
                QMessageBox.warning(self, 'Innsyn', str(exc))
        self._load(access.Search())

    def _source_state(self):
        self.source_status.setText(self.ctx.source_status)
        self.detach.setEnabled(self.ctx.source is not None)
        if hasattr(self,'common'): self.common.invalidate()

    def _source(self):
        filename, _ = QFileDialog.getOpenFileName(self, 'Velg arkivstruktur.xml fra autorisert Source-kopi', str(Path.home()), 'XML (arkivstruktur.xml);;XML (*.xml)')
        if not filename: return
        # A failed rebind MUST NOT quietly retain the old Source.
        self.ctx = access.detach_source(self.ctx); self._source_state(); self._selected()
        result = _run(self, 'Kontroller XML-kopi', lambda c,p: access.bind_source(self.ctx, filename, cancelled=c, progress=p))
        if result is not None: self.ctx = result
        self._source_state(); self._selected()

    def _detach(self):
        self.ctx = access.detach_source(self.ctx); self._source_state(); self._selected()

    def _integrity(self):
        QMessageBox.information(self,'Kilde og integritet', 'Lagret rapport: '+self.ctx.report.relative+'\nSHA-256: '+self.ctx.report.digest+'\nIndeks: '+self.ctx.index.relative+'\nSHA-256: '+self.ctx.index.digest+'\n'+self.ctx.source_status+'\nIkke et tilgangsfilter for distribuert innsyn.')

    def _report(self):
        try: open_ref(self, self.ctx.report_ref(), context='Eksakt bevart depotrapport; ingen ny kontroll eller godkjenning.')
        except (OSError, ValueError, RuntimeError) as exc: QMessageBox.warning(self, 'Depotrapport', str(exc))

    def _document_text_search(self):
        if self.live_selection is not None:
            from .document_index_v027_a53 import open_context
            open_context(self, self.ctx, self.live_selection)

    def _metadata_search(self):
        from .insight_preparation_v027_a52 import open_metadata_search
        open_metadata_search(self, self.ctx, self.live_selection)

    def _changed(self, *_):
        if self._filling: return
        allow_exact = self.field.currentData() != 'all'
        if not allow_exact:
            with QSignalBlocker(self.exact): self.exact.setChecked(False)
        self.exact.setEnabled(allow_exact)
        self._pending = True
        self.current = None; self.doc_info = None; self.details.clear()
        self.results_status.setText('Filter endret – trykk Søk. Tabellen viser forrige søk.')
        self._buttons()

    def _controls(self, spec):
        self._filling = True
        try:
            self.query.setText(spec.text)
            for combo, key in ((self.field, spec.field), (self.kind, spec.kind), (self.part, spec.part), (self.scope, spec.scope)):
                combo.setCurrentIndex(max(0, combo.findData(key)))
            self.exact.setChecked(spec.exact); self.exact.setEnabled(spec.field != 'all')
            keys=('kind','native','title','status','line')
            header=self.table.horizontalHeader(); header.setSortIndicatorShown(spec.sort in keys)
            if spec.sort in keys: header.setSortIndicator(keys.index(spec.sort), Qt.SortOrder.DescendingOrder if spec.descending else Qt.SortOrder.AscendingOrder)
        finally: self._filling = False

    def _apply(self):
        spec = replace(self.spec, text=self.query.text(), field=str(self.field.currentData()), exact=self.exact.isChecked(),
            kind=str(self.kind.currentData()), part=int(self.part.currentData()), scope=str(self.scope.currentData()),
            anchor=0 if self.scope.currentData()=='all' else self.anchor, page=0)
        self._load(spec)

    def _clear(self): self._load(access.Search())

    def _load(self, spec, *, selected=0):
        def task(cancelled, progress):
            progress('Søker i valgt lagret indeks…')
            result = access.search_page(self.ctx, spec, cancelled=cancelled)
            anchor = access.object_detail(self.ctx, spec.anchor, cancelled=cancelled) if spec.anchor and spec.scope!='all' else None
            return result, anchor
        result = _run(self, 'Søk i lagret arkivstruktur', task)
        if result is None:
            self._filling = True
            try:
                self.table.setRowCount(0); self.rows = {}; self.current = None; self.details.clear(); self.result_data=None
                self.page_label.setText('–'); self.doc_info=None
                self.results_status.setText('Søk avbrutt eller grunnlag utilgjengelig. Ingen nye treff attestert.')
            finally: self._filling = False
            self._buttons(); return False
        data, anchor = result
        self.result_data = data; self.spec = replace(spec, page=data['page']); self.anchor = spec.anchor
        self._pending = False; self._controls(self.spec)
        if anchor is None:
            self.crumb.setText('Hele uttrekket' if spec.scope=='all' else 'Rotnivå')
        else:
            trail = ' / '.join(str(o['title'] or o['native_id'] or KIND_LABELS.get(o['kind'],o['kind'])) for o in (*anchor['ancestors'],anchor))
            self.crumb.setText(trail)
        self.rows = {row['id']: row for row in data['rows']}
        self._filling = True
        try:
            with QSignalBlocker(self.table):
                self.table.setRowCount(len(data['rows']))
                chosen = 0
                for n,o in enumerate(data['rows']):
                    values = (KIND_LABELS.get(o['kind'],o['kind']), o['native_id'] or '–', o['title'] or '–', o['status'] or '–', o['line'], o['children'])
                    for col, value in enumerate(values):
                        item = QTableWidgetItem(str(value)); item.setToolTip(str(value)); item.setData(Qt.ItemDataRole.UserRole,o['id']); self.table.setItem(n,col,item)
                    if o['id']==selected: chosen=n
                if data['rows']: self.table.setCurrentCell(chosen,0); self.table.selectRow(chosen)
            self.page_label.setText(f"Side {data['page']+1 if data['pages'] else 0} / {data['pages']}")
            self.results_status.setText(f"{data['total']:,} treff · {data['row_count_all']:,} objekter i hele lagrede indeksen")
        finally: self._filling=False
        self._selected(); return True

    def _selected_id(self):
        row = self.table.currentRow()
        item = self.table.item(row,0) if row>=0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else 0

    def _selected(self):
        if self._filling: return
        self.current=None; self.doc_info=None; self.details.clear()
        ident=self._selected_id()
        if self._pending or ident not in self.rows:
            self._buttons(); return
        try:
            obj=access.object_detail(self.ctx,ident); self.current=obj
            lines=[KIND_LABELS.get(obj['kind'],obj['kind'])+' · #'+str(ident), str(obj['title'] or ''),
                'System-ID: '+(obj['native_id'] or '(mangler)')+(' (ikke entydig)' if obj['native_id'] and not obj['id_is_unique'] else ''),
                'XML-linje: '+str(obj['line']), 'Direkte barn: '+str(obj['children']),
                'Hierarki: '+' / '.join(str(x['title'] or x['native_id'] or x['kind']) for x in (*obj['ancestors'],obj)), '', 'Indekserte felt:']
            lines.extend(str(k)+': '+str(v) for k,v in obj['fields'].items())
            if obj.get('fields_truncated'): lines.append('Feltprojeksjonen er avkortet; bruk original XML for mer.')
            if obj['kind']=='dokumentobjekt':
                info=access.document_info(self.ctx,ident); self.doc_info=info
                lines+=['','Dokumenttilgang: '+info['status']]
                if info['size'] is not None: lines.append('Aktuell størrelse: '+str(info['size'])+' byte')
                if info['available'] and not info['supported']: lines.append('Filtypen støttes ikke av pilotens kopiviser.')
            self.details.setPlainText('\n'.join(lines))
        except (OSError, ValueError, RuntimeError) as exc:
            self.current=None; self.details.setPlainText('Objektgrunnlag utilgjengelig: '+str(exc))
        self._buttons()

    def _buttons(self):
        obj=self.current if not self._pending else None
        valid=bool(self.result_data is not None and not self._pending)
        pages=self.result_data['pages'] if valid else 0
        self.prev.setVisible(pages>1); self.next.setVisible(pages>1)
        self.prev.setEnabled(valid and self.spec.page>0); self.next.setEnabled(valid and self.spec.page+1<pages)
        self.table.setEnabled(valid)
        self.back.setEnabled(bool(self.stack)); self.up.setEnabled(valid and self.spec.scope!='all' and self.anchor>0)
        self.hierarchy.setEnabled(bool(obj)); self.children.setEnabled(bool(obj and obj['children']))
        self.xml.setEnabled(bool(obj and obj['line'] and self.ctx.source)); self.document.setEnabled(bool(obj and self.doc_info and self.doc_info['can_open']))
        self.history.setEnabled(bool(obj))

    def _page(self, delta):
        if self.result_data and not self._pending: self._load(replace(self.spec,page=max(0,self.spec.page+delta)))

    def _sort(self, col):
        keys=('kind','native','title','status','line')
        if not self.result_data or self._pending or not 0<=col<len(keys): return
        key=keys[col]; descending=(not self.spec.descending) if self.spec.sort==key else False
        self._load(replace(self.spec, sort=key, descending=descending, page=0))

    def _push(self, spec, selected=0):
        old=(self.spec,self._selected_id())
        if self._load(spec, selected=selected): self.stack.append(old); self._buttons()

    def _back(self):
        if self.stack:
            spec, ident=self.stack[-1]
            if self._load(spec, selected=ident): self.stack.pop(); self._buttons()

    def _up(self):
        if not self.anchor or self._pending: return
        try:
            spec=access.locate(self.ctx,self.anchor); self._push(spec, self.anchor)
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'Innsyn',str(exc))

    def _locate(self):
        if not self.current or self._pending: return
        try:
            ident=self.current['id']; self._push(access.locate(self.ctx, ident),ident)
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'Innsyn',str(exc))

    def _drill(self):
        if self.current and self.current['children'] and not self._pending:
            self._push(access.Search(scope='children',anchor=self.current['id']))

    def _activate(self):
        # Row activation never opens a document externally or saves anything.
        if self.current and self.current['children']: self._drill()
        else: self._selected(); self.details.setFocus()

    def _xml(self):
        if not self.current or self._pending or not self.xml.isEnabled(): return
        try: open_ref(self,self.ctx.xml_ref(),line=self.current['line'],context='Objekt #'+str(self.current['id'])+' · original XML-kopi')
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'XML-innsyn',str(exc))

    def _document(self):
        if self.current and not self._pending and self.document.isEnabled(): show_document(self,self.ctx,self.current['id'])

    def _history(self):
        if not self.current or self._pending: return
        obj=self.current
        result=_run(self,'Les lagret vurderingshistorikk',lambda c,p: access.object_history(self.ctx,obj,c,related=True))
        if result is None: return
        rows,status=result
        dialog=QDialog(self); dialog.setWindowTitle('Objektmerknader – direkte og overordnet historikk'); dialog.resize(820,570)
        outer=QVBoxLayout(dialog); outer.addWidget(plain(status,dialog))
        text=QPlainTextEdit(dialog); text.setReadOnly(True)
        lines=[]
        for record in rows:
            user=record.get('user') or {}
            lines.extend((str(record.get('insight_relation','Direkte'))+' · '+str(record.get('created_at',''))+' · '+str(user.get('name') or user.get('username') or ''),
                          str(record.get('annotation_type',''))+' · '+str(record.get('status','')),
                          str(record.get('text','')), ''))
        text.setPlainText('\n'.join(lines) if lines else 'Ingen direkte A5/A37-merknader funnet i valgt register. Ikke bevis på at objektet er vurdert eller ikke vurdert.')
        outer.addWidget(text,1); _button(dialog,outer,'Lukk',dialog.reject); open_index_dialog(dialog)


def open_preserved(parent):
    work=QFileDialog.getExistingDirectory(parent,'Velg bevart Work-kopi (med job.json)',str(Path.home()))
    if not work: return
    root=Path(work)
    if not (root/'job.json').is_file():
        QMessageBox.warning(parent,'Innsyn','Velg Work-mappen som inneholder job.json. Ingen jobb importeres.'); return
    report,_=QFileDialog.getOpenFileName(parent,'Velg eksakt depotrapport',str(root/access.REPORT_DIR),'Depotrapport (depot_validation_report.json);;JSON (*.json)')
    if not report: return
    folder=root/access.INDEX_DIR
    if not folder.is_dir():
        QMessageBox.warning(parent,'Innsyn','Ingen bevart A37-indeks. Bygg først Arkivstruktur på en ordinær arbeidsjobb; kopier deretter avsluttet Work. Piloten oppretter ikke indeks i bevart Work.'); return
    try:
        report_rel=access.relative_selection(root,Path(report))
        choices=_run(parent,'Finn indeks for valgt rapport',lambda c,p: access.index_choices(root,report_rel,cancelled=c,progress=p))
        if choices is None: return
        if not choices:
            QMessageBox.warning(parent,'Innsyn','Ingen kompatibel komplett A37-indeks for eksakt valgt rapport. Velg annen bevart rapport eller bygg Arkivstruktur på ordinær arbeidsjobb før ny kopi.'); return
        if len(choices)==1:
            manifest_rel=choices[0]['relative']
        else:
            labels=[f"{Path(row['relative']).stem} · {row['rows']:,} objekter · SHA {row['sha256'][:12]}" for row in choices]
            label,ok=QInputDialog.getItem(parent,'Velg lagret objektindeks','Flere indekser gjelder valgt rapport. Velg eksakt grunnlag:',labels,0,False)
            if not ok: return
            manifest_rel=choices[labels.index(label)]['relative']
        ctx=_open_context(parent,root,report_rel,manifest_rel)
        if ctx is not None: open_index_dialog(AccessDialog(ctx,parent))
    except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(parent,'Innsyn',str(exc))


def open_browser(parent):
    """Use the exact loaded A37 manifest/report; never find a newer one."""
    meta=getattr(parent,'meta',None)
    if not meta or getattr(parent,'_worker',None): return
    try:
        obj=parent._chosen(); snap=parent.snapshot
        rel=access.relative_selection(snap.work,Path(snap.report_path).absolute())
        ctx=_open_context(parent,snap.work,rel,meta['index_relative_path'][:-7]+'.json')
        if ctx is not None:
            if ctx.index.digest!=meta.get('index_sha256') or ctx.job_uid!=meta.get('job_uid'):
                raise access.AccessError('Valgt objektindeks ble endret; åpne arkivstruktur på nytt')
            from app.insight_preparation_v027_a52 import JobSelection, bind_registered_source
            selection=JobSelection(Path(snap.work), str(snap.job_id), str(snap.job_uid or ''), str(snap.job_name or ''))
            # Ordinary Analyse is already bound to an operational Work job.
            # Reuse its exact selected report/index; never reselect latest.
            attached=_run(parent,'Koble til jobbens registrerte Source',lambda c,p: bind_registered_source(ctx,cancelled=c,progress=p))
            if attached is None: return
            attached_ctx,notice=attached
            if notice: QMessageBox.information(parent,'Lagret innsyn',notice+'\nViser lagret indeks uten dokumenttilgang.')
            open_index_dialog(AccessDialog(attached_ctx,parent,initial_object=obj['id'] if obj else 0,live_selection=selection))
    except (OSError,ValueError,RuntimeError,KeyError) as exc: QMessageBox.warning(parent,'Innsyn',str(exc))


def install(window):
    """One shared start/navigation entry, plus an action in existing A37 search."""
    if getattr(window,'_a52_insight_installed',False): return
    from . import workshop_v027_a37 as module
    base=module.ObjectBrowserV37
    if not getattr(base,'_a52_insight_installed',False):
        class BrowserWithInsight(base):
            _a52_insight_installed=True
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs)
                self.a52_insight=QPushButton('Søk og dokumentinnsyn…',self)
                self.a52_insight.clicked.connect(lambda: open_browser(self))
                def find(layout):
                    if layout.indexOf(self.search)>=0: return layout
                    for i in range(layout.count()):
                        child=layout.itemAt(i).layout()
                        if child is not None:
                            result=find(child)
                            if result is not None: return result
                    return None
                row=find(self.layout())
                if row is None: self.layout().insertWidget(2,self.a52_insight)
                else: row.addWidget(self.a52_insight)
                self._buttons()
            def _buttons(self):
                super()._buttons()
                if hasattr(self,'a52_insight'):
                    self.a52_insight.setEnabled(bool(self.meta and not self._worker))
        module.ObjectBrowserV37=BrowserWithInsight
    from .insight_preparation_v027_a52 import open_selector, install_afterwork
    install_afterwork(window)
    def launch():
        open_selector(window)
    home=getattr(window,'v020_home_button',None)
    if home is not None:
        host=home.parentWidget(); row=host.layout()
        button=QPushButton('Innsyn…',host); button.setObjectName('v027_a52_open_insight')
        button.setToolTip('Åpne valgt jobb, klargjør metadataindekser, eller åpne en eksisterende eller bevart Work-kopi')
        button.clicked.connect(launch); row.insertWidget(row.indexOf(home)+1,button)
        window.a52_insight_button=button
    else:
        action=QAction('Åpne skrivebeskyttet innsyn…',window); action.triggered.connect(launch)
        window._toolbar.addAction(action); window.a52_insight_action=action
    window._a52_insight_installed=True
