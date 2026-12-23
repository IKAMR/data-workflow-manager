"""Shared Analyse entry points and read-only full object navigation for a37."""
from __future__ import annotations

from html import escape
import sqlite3

from PySide6.QtCore import QObject, QEvent, QTimer, Qt, QUrl, QSignalBlocker
from PySide6.QtGui import QAction, QDesktopServices, QTextCursor
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTextBrowser,
    QVBoxLayout, QAbstractItemView,
)

from app.noark_object_browser_v027_a5 import build_object_index, object_page
from app.noark_navigation_v027_a37 import document_file, unlinked_files_page, preferred_left_width
from .noark_object_browser_v027_a5 import NoarkObjectBrowserDialog, ObjectIndexWorker, _type
from .collection_workspace_v027_a31 import Noark5ControlWorkspaceV31
from .workshop_analysis_v027_a29 import _reconciliation_lines, _n


class ExpandedObjectWorker(ObjectIndexWorker):
    def __init__(self, snapshot, parent=None, *, reuse=True):
        super().__init__(snapshot,parent)
        self.reuse=reuse

    def run(self):
        try:
            meta = build_object_index(self.snapshot, expanded=True, reuse=self.reuse,
                                      cancelled=self.isInterruptionRequested,
                                      progress=self.progressed.emit)
            self.succeeded.emit(meta)
        except (OSError, ValueError, RuntimeError) as error:
            self.failed.emit(str(error))


class ObjectBrowserV37(NoarkObjectBrowserDialog):
    """The same Source-bound index, paging, detail renderer and comment ledger."""
    def __init__(self, snapshot, parent=None, *, initial_kind='', archive_part='', repeated=False, initial_native_id='', initial_source_line=0, expected_source_sha=''):
        self._a37_ready = False
        self._a37_part = archive_part
        self._a37_initial_kind = initial_kind
        self._a37_first_load = True
        self._a32_native_id=initial_native_id
        self._a34_line=initial_source_line
        self._a34_expected_sha=expected_source_sha
        self._a37_global_entry = None
        super().__init__(snapshot, parent)
        self.setObjectName('dwm_noark_objects_v027_a37')
        note = self.layout().itemAt(0).widget()
        note.setText('Alle åtte XML-objektnivåer. Dobbeltklikk for å følge hierarkiet. '
                     'Forrige/Neste objektnivå viser alle objekter av typen i valgt omfang, også når en klasse er tom. '
                     'Dokumentobjekter viser filreferansen; originalen endres ikke.')
        with QSignalBlocker(self.kind):
            self.kind.clear()
            for title, kind in (
                    ('Alle', ''), ('Arkiv', 'arkiv'), ('Arkivdel', 'arkivdel'),
                    ('Klassifikasjonssystem', 'klassifikasjonssystem'), ('Klasse', 'klasse'),
                    ('Mappe / sak', 'mappe'), ('Registrering / journalpost', 'registrering'),
                    ('Dokumentbeskrivelse', 'dokumentbeskrivelse'), ('Dokumentobjekt', 'dokumentobjekt')):
                self.kind.addItem(title, kind)
            index = self.kind.findData(initial_kind)
            if index < 0:
                raise ValueError('Ukjent objektnivå: ' + str(initial_kind))
            self.kind.setCurrentIndex(index)
        self.search.setMaxLength(240)
        self.search.setClearButtonEnabled(True)
        row = QHBoxLayout()
        self.global_scope = QCheckBox('Hele valgt omfang', self)
        self.global_scope.setChecked(bool(initial_kind or archive_part or repeated or initial_native_id or initial_source_line))
        self.global_scope.setToolTip('Søk i alle objekter i valgt uttrekk/arkivdel, ikke bare direkte underobjekter.')
        self.prev_kind = QPushButton('← Forrige objektnivå', self)
        self.next_kind = QPushButton('Neste objektnivå →', self)
        self.prev_kind.clicked.connect(lambda: self._move_kind(-1))
        self.next_kind.clicked.connect(lambda: self._move_kind(1))
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev_kind,self.next_kind)
        self.repeat_refs = QCheckBox('Gjentatte dokumentfilreferanser', self)
        self.repeat_refs.setChecked(repeated)
        self.repeat_refs.setToolTip('Vis alle dokumentobjekter som deler en brukbar filreferanse, inkludert første forekomst.')
        row.addWidget(self.global_scope)
        row.addWidget(self.prev_kind)
        row.addWidget(self.next_kind)
        row.addWidget(self.repeat_refs)
        if archive_part:
            row.addWidget(QLabel('Arkivdel: ' + archive_part, self), 1)
        row.addStretch(1)
        self.layout().insertLayout(3, row)
        self.global_scope.toggled.connect(self._scope_changed)
        self.repeat_refs.toggled.connect(self._repeat_changed)
        self.search.textChanged.connect(self._search_changed)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(350)
        self._search_timer.timeout.connect(self._reset_page)
        self.open_folder_button = QPushButton('Åpne dokumentets mappe…', self)
        self.open_folder_button.setEnabled(False)
        self.open_folder_button.clicked.connect(self._open_document_folder)
        self.comment_button.parentWidget().layout().addWidget(self.open_folder_button)
        self.build_button.setText('Bygg objektindeksen på nytt …')
        self.build_button.clicked.disconnect(self._start)
        self.build_button.clicked.connect(self._rebuild)
        self._a37_ready = True
        self.kind.currentIndexChanged.connect(self._clear_line_filter)
        if initial_native_id:
            with QSignalBlocker(self.search):self.search.setText(initial_native_id)
            self.search.setToolTip('Eksakt rapportert system-ID. Endre søket for vanlig fritekstsøk.')
        self._buttons()

    def _start(self, *, reuse=True):
        if self._worker and self._worker.isRunning():
            return
        self.meta = None
        self._items = []
        self.table.setRowCount(0)
        self.status.setText('Åpner alle objektnivåer i valgt jobb…')
        worker = ExpandedObjectWorker(self.snapshot, self, reuse=reuse)
        self._worker = worker
        worker.progressed.connect(lambda n: self.status.setText(f'Indekserer Noark 5-objekter… {n:,}'))
        worker.succeeded.connect(self._completed)
        worker.failed.connect(self._failed)
        worker.finished.connect(self._finished)
        worker.start()
        self._buttons()

    def _rebuild(self):
        if self._worker and self._worker.isRunning():
            return
        if QMessageBox.question(self, 'Bygg objektindeks',
                'Les arkivstruktur.xml på nytt og bygg kun objektindeksen i Work? '
                'Eksisterende kontroller, merknader og Source endres ikke.') == QMessageBox.StandardButton.Yes:
            self._start(reuse=False)

    def _completed(self, meta):
        if self._a34_expected_sha and meta.get('source_sha256')!=self._a34_expected_sha:
            self._failed('Objektindeksen og valgt metadataforekomst har ulik XML-attest.')
            return
        if self._a37_first_load:
            # Preserve the explicit guided entry across asynchronous index loading.
            with QSignalBlocker(self.kind), QSignalBlocker(self.global_scope):
                self.kind.setCurrentIndex(self.kind.findData(self._a37_initial_kind))
                if self._a37_initial_kind:
                    self.global_scope.setChecked(True)
            self._a37_first_load = False
        self._a37_global_entry = None
        if self._a37_part and not self.global_scope.isChecked():
            with QSignalBlocker(self.global_scope):
                self.global_scope.setChecked(True)
        super()._completed(meta)
        ignored=meta.get('ignored_unanchored_elements') or {}
        if ignored:
            self.status.setText(self.status.text() + ' – Ikke alle XML-elementer har sikker plassering i objektindeksen.')
        self._buttons()

    def _kind_index(self):
        index=self.kind.currentIndex()
        if index==0:
            obj=self._chosen()
            if obj:
                index=max(0,self.kind.findData(obj['kind']))
        return index

    def _move_kind(self, direction):
        # Independent of whether the selected class has children: choose the
        # next XML type globally within the SAME explicit archive scope.
        index=self._kind_index()
        target=index+direction
        if not self.meta or not 1<=target<self.kind.count():
            return
        with QSignalBlocker(self.kind), QSignalBlocker(self.global_scope), QSignalBlocker(self.repeat_refs), QSignalBlocker(self.search):
            self.kind.setCurrentIndex(target)
            self.global_scope.setChecked(True)
            self.repeat_refs.setChecked(False)
            self.search.clear()
        self._search_timer.stop()
        self._parent_id=0
        self._parent_title='Uttrekk'
        self._a37_global_entry=None
        self._a32_native_id='';self._a34_line=0
        self.status.setText('Viser valgt objektnivå i lagret objektindeks – ikke ny kontroll.')
        self._reset_page()

    def _scope_changed(self, whole):
        self._a34_line=0
        if whole:
            self._a37_global_entry=None
        elif self._parent_id==0 and self._a37_part:
            # A selected archive part has no root-level objects in the
            # scoped projection. Stay global instead of showing an empty root.
            with QSignalBlocker(self.global_scope):
                self.global_scope.setChecked(True)
        elif self._parent_id==0:
            with QSignalBlocker(self.kind):
                self.kind.setCurrentIndex(0)
        self._reset_page()

    def _buttons(self):
        super()._buttons()
        if not self._a37_ready:
            return
        ready = bool(self.meta and not (self._worker and self._worker.isRunning()))
        self.global_scope.setEnabled(ready)
        self.repeat_refs.setEnabled(ready)
        index=self._kind_index()
        self.prev_kind.setEnabled(ready and index>1)
        self.next_kind.setEnabled(ready and 0<=index<self.kind.count()-1)
        obj = self._chosen()
        self.open_folder_button.setEnabled(ready and bool(obj and obj['kind'] == 'dokumentobjekt'))
        if ready and self.global_scope.isChecked() and self._parent_id:
            self.back_button.setEnabled(False)

    def _clear_line_filter(self,*_):
        if self._a34_line:
            self._a34_line=0;self._a32_native_id='';self._reset_page()

    def _search_changed(self, text):
        if text!=self._a32_native_id:self._a32_native_id=''
        self._a34_line=0
        if self._a37_ready:
            self._search_timer.start()

    def _repeat_changed(self, checked):
        self._a34_line=0
        if checked:
            with QSignalBlocker(self.global_scope), QSignalBlocker(self.kind):
                self.global_scope.setChecked(True)
                self.kind.setCurrentIndex(self.kind.findData('dokumentobjekt'))
        self._reset_page()

    def _refresh_page(self):
        if self.meta is None or not self._a37_ready:
            return
        whole = self.global_scope.isChecked() or self.repeat_refs.isChecked()
        self.search.setPlaceholderText('Søk i alle nivåer/felt i valgt omfang' if whole
                                       else 'Søk i direkte underobjekter – velg Hele valgt omfang for globalt søk')
        try:
            data = object_page(self.snapshot, self.meta,
                               parent_id=None if whole else self._parent_id,
                               page=self._page, page_size=100, search=self.search.text(),
                               kind=str(self.kind.currentData() or ''),
                               archive_part=self._a37_part,
                               repeated_reference=self.repeat_refs.isChecked(),
                               source_line=self._a34_line if whole else 0,
                               **({'native_id':self._a32_native_id} if whole and self._a32_native_id and self.search.text()==self._a32_native_id else {}))
        except (OSError, ValueError) as exc:
            self.status.setText('Kan ikke vise valgt objektutvalg: ' + str(exc))
            self._items = []
            self._has_next = False
            self.table.setRowCount(0)
            self.details.clear()
            self._buttons()
            return
        self._items = data['rows']
        self._has_next = self._page + 1 < data['pages']
        with QSignalBlocker(self.table):
            self.table.setRowCount(len(self._items))
            for i, obj in enumerate(self._items):
                values = (_type(obj), obj['native_id'] or '—', obj['title'] or '—',
                          obj['xsi_type'] or '—', obj['status'] or '—',
                          obj['line'] or '—', obj.get('children', 0))
                for c, value in enumerate(values):
                    cell = QTableWidgetItem(str(value))
                    cell.setToolTip(str(value))
                    self.table.setItem(i, c, cell)
            if self._items:
                self.table.selectRow(0)
        self.setWindowTitle('Noark 5-objekter – '+self.kind.currentText()+' – '+self.snapshot.job_id)
        self.breadcrumb.setText(('Hele valgt omfang' if whole else self._parent_title)
                                + ' · ' + self.kind.currentText())
        self.page_label.setText((f'XML-eierlinje {self._a34_line} · ' if whole and self._a34_line else '')+('Eksakt system-ID · ' if whole and self._a32_native_id and self.search.text()==self._a32_native_id else '')+f"{data['total']:,} treff · side {self._page + 1} av {max(1, data['pages'])} "
                                f"· {self.meta['row_count']:,} objekter i hele indeksen")
        self._selected()
        if not self._items:
            from app.noark_navigation_v027_a37 import empty_object_message
            self.details.setPlainText(empty_object_message(self.snapshot.report,self.meta,
                str(self.kind.currentData() or ''),self._a37_part,
                whole=whole,filtered=bool(self.search.text().strip() or self.repeat_refs.isChecked())))

    def _enter(self):
        obj = self._chosen()
        if not obj:
            return
        if obj.get('children'):
            if self.global_scope.isChecked() or self.repeat_refs.isChecked():
                self._a37_global_entry=(obj['id'], self.kind.currentIndex(), self.search.text(),
                                        self.repeat_refs.isChecked(), self._page,self._a32_native_id,self._a34_line)
            # Reset filters as one atomic navigation action. A class filter
            # must never constrain the class's direct child list.
            with QSignalBlocker(self.global_scope), QSignalBlocker(self.repeat_refs), QSignalBlocker(self.kind), QSignalBlocker(self.search):
                self.global_scope.setChecked(False)
                self.repeat_refs.setChecked(False)
                self.kind.setCurrentIndex(0)
                self.search.clear()
            self._search_timer.stop()
            self._a32_native_id='';self._a34_line=0
            self._parent_id=obj['id']
            self._parent_title=_type(obj)+': '+(obj['native_id'] or obj['title'] or str(obj['id']))
            self._page=0
            self._refresh_page()
        else:
            self._selected()
            if obj['kind'] != 'dokumentobjekt':
                self.status.setText('Valgt objekt har ingen indekserte underobjekter. '
                                    'Velg Neste objektnivå for alle objekter på neste nivå i samme omfang.')

    def _back(self):
        entry=self._a37_global_entry
        if entry and self._parent_id==entry[0]:
            _,kind,search,repeated,page,native,line=entry
            self._a32_native_id=native;self._a34_line=line
            self._a37_global_entry=None
            self._parent_id=0
            self._parent_title='Uttrekk'
            with QSignalBlocker(self.global_scope), QSignalBlocker(self.repeat_refs), QSignalBlocker(self.kind), QSignalBlocker(self.search):
                self.global_scope.setChecked(True)
                self.repeat_refs.setChecked(repeated)
                self.kind.setCurrentIndex(kind)
                self.search.setText(search)
            self._search_timer.stop()
            self._page=page
            self._refresh_page()
        else:
            super()._back()

    def _selected(self):
        super()._selected()
        if not self._a37_ready:
            return
        obj = self._chosen()
        if not (obj and self.meta):
            return
        cursor = self.details.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if obj.get('fields_truncated'):
            cursor.insertHtml('<p>Feltvisningen er avgrenset; se Source for alle XML-felt.</p>')
        if obj['kind'] == 'dokumentobjekt':
            try:
                info = document_file(self.snapshot, self.meta, obj['id'])
                body = '<hr><h4>Dokumentfil</h4><p>' + escape(info['status']) + '</p>'
                body += '<p>XML-referanse: ' + escape(info['reference'] or 'Ikke oppgitt') + '</p>'
                if info['path'] is not None:
                    body += '<p>Fil: ' + escape(str(info['path'])) + '<br>Størrelse: ' + str(info['size']) + ' byte</p>'
                cursor.insertHtml(body)
            except (OSError, ValueError, RuntimeError) as exc:
                cursor.insertHtml('<p>Filreferansen er ikke tilgjengelig: ' + escape(str(exc)) + '</p>')

    def _open_document_folder(self):
        obj = self._chosen()
        if not obj or not self.meta:
            return
        try:
            info = document_file(self.snapshot, self.meta, obj['id'])
            if info['path'] is None:
                QMessageBox.information(self, 'Dokumentfil', info['status'])
                return
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(info['path'].parent)))
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, 'Dokumentfil', str(exc))


class UnlinkedFileDialog(QDialog):
    def __init__(self, snapshot, meta, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Dokumentfiler uten entydig arkivdelkobling')
        self.resize(900, 560)
        self.snapshot, self.meta, self.page = snapshot, meta, 0
        outer = QVBoxLayout(self)
        note = QLabel('Lagret, kildeverifisert dokumentinventar. Manglende entydig arkivdel betyr ikke nødvendigvis at filen er ureferert.', self)
        note.setWordWrap(True)
        outer.addWidget(note)
        self.table = QTableWidget(0, 3, self)
        self.table.setHorizontalHeaderLabels(('Relativ filsti', 'PUID', 'Byte'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0, 560)
        outer.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.caption = QLabel('', self)
        row.addWidget(self.caption, 1)
        self.prev = QPushButton('Forrige', self)
        self.next = QPushButton('Neste', self)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        self.prev.clicked.connect(lambda: self._move(-1))
        self.next.clicked.connect(lambda: self._move(1))
        row.addWidget(self.prev)
        row.addWidget(self.next)
        close = QPushButton('Lukk', self)
        close.clicked.connect(self.reject)
        row.addWidget(close)
        outer.addLayout(row)
        self._move(0)

    def _move(self, offset):
        self.page = max(0, self.page + offset)
        try:
            total, rows = unlinked_files_page(self.snapshot, self.meta, self.page)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            self.caption.setText(str(exc))
            self.table.setRowCount(0)
            self.prev.setEnabled(False)
            self.next.setEnabled(False)
            return
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value or ''))
                item.setToolTip(str(value or ''))
                self.table.setItem(row, col, item)
        self.caption.setText(f'{total:,} filer · side {self.page+1}')
        self.prev.setEnabled(self.page > 0)
        self.next.setEnabled((self.page + 1) * 100 < total)


class Noark5ControlWorkspaceV37(Noark5ControlWorkspaceV31):
    def __init__(self, snapshot, settings=None, parent=None, *, initial_puid=''):
        self._a37_ready = False
        self._a37_object_counts = None
        super().__init__(snapshot, settings, parent, initial_puid=initial_puid)
        self.setObjectName('dwm_noark5_controls_v027_a37')
        self._a37_ready = True
        self._a37_search_timer = QTimer(self)
        self._a37_search_timer.setSingleShot(True)
        self._a37_search_timer.setInterval(300)
        self._a37_search_timer.timeout.connect(self._a37_search)
        self.search.textChanged.connect(lambda _text: self._a37_search_timer.start())
        self.search.setClearButtonEnabled(True)
        self._shell()
        for button in self.findChildren(QPushButton):
            if button.text().startswith('Samlingsmerknad'):
                button.setToolTip('Én merknad / vurdering for alle filer i valgt PUID-gruppe eller et eksplisitt utvalg.')

    def _a37_search(self):
        if self.level.currentData() == 'dokumentfil' and not self._worker_running():
            self._reset_page()

    def _shell(self):
        super()._shell()
        if not self._a37_ready or self.level.currentData() == 'dokumentfil':
            return
        title = self.level.currentText()
        code = self.level.currentData()
        self.object_bridge.setText('Vis objekter og søk – ' + title)
        self.status.setText(title + ' – kildebasert objektvisning, ikke en ny kravkontroll.')
        counts = self._a37_object_counts
        count = ('<p>Indeksert i hele uttrekket: ' + str(counts.get(code, 0)) + '</p>') if counts is not None else ''
        self.level_help.setHtml('<h3>' + escape(title) + '</h3>' + count +
                               '<p>Åpne de faktiske XML-objektene på dette nivået i valgt uttrekk/arkivdel. '
                               'Søk i felt og verdier, les underobjekter, lagre objektmerknader, '
                               'og følg dokumentobjektets filreferanse.</p>'
                               '<p>Objektvisningen er ikke en ny normativ kontroll. '
                               'Bruk Analyse / Metadata og verdier for samlingsmerknad til lagrede avviksforekomster.</p>')

    def _open_object_browser(self):
        dialog = ObjectBrowserV37(self.snapshot, self, initial_kind=str(self.level.currentData() or ''),
                                  archive_part=str(self._part() or ''))
        dialog.exec()
        if dialog.meta:
            self._a37_object_counts = dialog.meta.get('counts_by_kind', {})
            self._shell()

    def _open_reconciliation(self):
        if not self.meta:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle('Dokumentavstemming – ' + self.snapshot.job_id)
        dialog.resize(800, 600)
        outer = QVBoxLayout(dialog)
        browser = QTextBrowser(dialog)
        browser.setOpenExternalLinks(False)
        html = '<h3>Dokumentavstemming – hele uttrekket</h3><table cellspacing="6">'
        for label, value in _reconciliation_lines(self.meta, self.snapshot.report):
            html += '<tr><td>' + escape(label) + '</td><td align="right">' + escape(_n(value)) + '</td></tr>'
        r = self.meta.get('reconciliation') or {}
        html += ('</table><p>En gjentatt dokumentfilreferanse er ikke en manglende fil. '
                 'Filer uten entydig arkivdelkobling er ikke nødvendigvis urefererte. '
                 'Avstemming endrer ikke faglig status eller originaluttrekk.</p>')
        if r.get('state') != 'work_sha256_verified':
            html += '<p>Detaljert XML-avstemming ikke tilgjengelig: ' + escape(str(r.get('reason', r.get('state', 'Ukjent')))) + '</p>'
        else:
            html += '<p>Avstemt mot kildehash for arkivstruktur.xml. Omfanget er hele uttrekket, ikke aktivt PUID-filter.</p>'
        browser.setHtml(html)
        outer.addWidget(browser, 1)
        row = QHBoxLayout()
        repeat = QPushButton('Vis gjentatte filreferanser…', dialog)
        unlinked = QPushButton('Vis filer uten entydig arkivdel…', dialog)
        verified = r.get('state') == 'work_sha256_verified' and self.meta.get('xml_mapping', {}).get('state') == 'work_sha256_verified'
        repeat.setEnabled(verified)
        unlinked.setEnabled(verified)
        repeat.clicked.connect(lambda: ObjectBrowserV37(self.snapshot, dialog,
                               initial_kind='dokumentobjekt', repeated=True).exec())
        unlinked.clicked.connect(lambda: UnlinkedFileDialog(self.snapshot, self.meta, dialog).exec())
        row.addWidget(repeat)
        row.addWidget(unlinked)
        outer.addLayout(row)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, dialog)
        close.button(QDialogButtonBox.StandardButton.Close).setText('Lukk')
        close.rejected.connect(dialog.reject)
        outer.addWidget(close)
        dialog.exec()


class _DockFit(QObject):
    """Only expand cramped left panels on wide-screen/maximize transitions."""
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(180)
        self.timer.timeout.connect(self.fit)
        self.last_width = 0
        window.installEventFilter(self)
        self.timer.start()

    def eventFilter(self, obj, event):
        if obj is self.window and event.type() in (QEvent.Type.Show, QEvent.Type.Resize, QEvent.Type.WindowStateChange):
            if abs(self.window.width() - self.last_width) > 100 or event.type() == QEvent.Type.WindowStateChange:
                self.timer.start()
        return False

    def fit(self, force=False):
        w = self.window
        self.last_width = w.width()
        if getattr(w, '_basic_active', False) or not w.isVisible() or w.width() < 1200:
            return
        docks = [d for d in (getattr(w, 'dock_jobs', None), getattr(w, 'dock_workflow', None))
                 if d is not None and d.isVisible() and not d.isFloating()
                 and w.dockWidgetArea(d) == Qt.DockWidgetArea.LeftDockWidgetArea]
        target = preferred_left_width(w.width())
        if docks and (force or any(d.width() < target - 40 for d in docks)):
            w.resizeDocks(docks, [target] * len(docks), Qt.Orientation.Horizontal)


def _install_setup_width():
    from . import setup_format_v0111_a2 as setup_module
    base = setup_module.DwmSetupDialog
    if getattr(base, '_a37_width', False):
        return

    class SetupWithWidth(base):
        _a37_width = True

        def showEvent(self, event):
            super().showEvent(event)
            if not getattr(self, '_a37_width_fitted', False):
                self._a37_width_fitted = True
                QTimer.singleShot(20, self._a37_fit_width)

        def _a37_fit_width(self):
            if not self.isVisible() or self.isMaximized() or self.isFullScreen():
                return
            tabs = self.tabs.tabBar()
            tabs.setUsesScrollButtons(True)
            screen = self.screen() or QApplication.primaryScreen()
            if screen is None:
                return
            bounds = screen.availableGeometry()
            extra = max(0, self.frameGeometry().width() - self.width())
            available = max(480, bounds.width() - extra - 16)
            target = min(available, max(self.width(), 1100, tabs.sizeHint().width() + 60))
            if target < self.minimumWidth():
                self.setMinimumWidth(target)
            if target > self.maximumWidth():
                self.setMaximumWidth(16777215)
            self.resize(target, self.height())
            frame = self.frameGeometry()
            if frame.right() > bounds.right():
                self.move(max(bounds.left(), self.x() - (frame.right() - bounds.right())), self.y())

    setup_module.DwmSetupDialog = SetupWithWidth


def _install_advanced_actions(window):
    anchor = getattr(window, 'progress_label', None)
    if anchor is None or anchor.parentWidget() is None:
        return
    layout = anchor.parentWidget().layout()
    if layout is None or not hasattr(layout, 'insertLayout'):
        return

    from .navigation_v027_a45 import workspace_grid
    layout.insertLayout(layout.indexOf(anchor) + 1,
                        workspace_grid(window, anchor.parentWidget()))


def install_workshop_v37(window):
    if not getattr(window, '_analysis_v027_a34_installed', False) or getattr(window, '_analysis_v027_a37_installed', False):
        return False
    base = window._analysis_dialog_class

    class AnalysisWorkspaceDialogV37(base):
        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            self.object_button.setText('Åpne arkivstruktur – alle objektnivåer og dokumentfilreferanser…')
            for button in self.findChildren(QPushButton):
                if button.text().startswith('Samlingsmerknad'):
                    button.setToolTip('Én merknad for alle lagrede avviksforekomster eller én valgt verdigruppe. '
                                      'Velg f.eks. journalstatus under Metadata og verdier.')

        def _open_objects(self):
            ObjectBrowserV37(self.snapshot, self).exec()
            self._read_annotations(self.snapshot)

        def _open_controls(self, initial_puid=''):
            settings = getattr(getattr(self.parent(), 'api', None), 'settings', None)
            Noark5ControlWorkspaceV37(self.snapshot, settings, self,
                                      initial_puid=initial_puid if isinstance(initial_puid, str) else '').exec()
            self._read_annotations(self.snapshot)
            self._reload_dakm()

    window._analysis_dialog_class = AnalysisWorkspaceDialogV37
    window._analysis_v027_a37_installed = True
    _install_setup_width()
    _install_advanced_actions(window)
    window._a37_dock_fit = _DockFit(window)
    for action in window.menuBar().actions():
        if action.menu() is not None and action.menu().title().replace('&', '') == 'Vis':
            fit = QAction('Tilpass panelbredder', window)
            fit.triggered.connect(lambda _checked=False: window._a37_dock_fit.fit(force=True))
            action.menu().addAction(fit)
            break
    return True
