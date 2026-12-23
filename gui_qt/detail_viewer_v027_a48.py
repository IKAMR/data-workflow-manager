"""Shared Qt evidence viewer. Only explicit, pre-authorized files are opened."""
from __future__ import annotations

from .action_priority_v031_a20 import navigation as emphasize_navigation
from pathlib import Path
import traceback

from PySide6.QtCore import QProcess, QRegularExpression, QSettings, Qt, QThread, Signal, Slot
from PySide6.QtGui import QColor, QFontDatabase, QSyntaxHighlighter, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QTabWidget,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QTextBrowser)

from app import detail_viewer_v027_a48 as data

SETTINGS_PREFIX = 'detail_viewer/a48/'


def settings():
    return QSettings('IKAMR', 'Data Workflow Manager')


def plain(text, parent):
    label = QLabel(str(text), parent)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def button(text, callback, layout, parent):
    b = QPushButton(text, parent)
    b.clicked.connect(callback)
    layout.addWidget(b)
    return b


class Task(QThread):
    progress = Signal(str)

    def __init__(self, task, parent):
        super().__init__(parent)
        self.task = task
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = self.task(self.isInterruptionRequested, self.progress.emit)
        except data.Cancelled as exc:
            self.error = str(exc)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
            traceback.print_exc()


class Highlight(QSyntaxHighlighter):
    """Lightweight presentation, not a syntax validator."""
    def __init__(self, document, kind, dark):
        super().__init__(document)
        self.rules = []
        colors = ('#87baf0', '#e4bd79', '#92cda4') if dark else ('#19559b','#875500','#17603b')
        patterns = [(r'^\s*\d+(?:\.\d+)?\s*\|', colors[2])]
        if kind == 'xml':
            patterns += [(r'</?[\w:.-]+|/?>', colors[0]), (r'"[^"\n]*"|\'[^\'\n]*\'', colors[1])]
        elif kind in ('json','jsonl'):
            patterns += [(r'"(?:\\.|[^"\\])*"\s*:', colors[0]),
                         (r'\b(?:true|false|null)\b', colors[1])]
        for pattern,color in patterns:
            fmt = QTextCharFormat(); fmt.setForeground(QColor(color))
            self.rules.append((QRegularExpression(pattern),fmt))

    def highlightBlock(self, text):
        # Bound regex work on pathological long text segments.
        for regex, fmt in self.rules:
            matches = regex.globalMatch(text)
            while matches.hasNext():
                match = matches.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), fmt)


class DetailDialog(QDialog):
    def __init__(self, ref, parent=None, *, line=0, context='', summary='', protected=(), version='', scope_id='', existing_index=None, initial_node=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.ref, self.initial_line = ref, line
        self.borrowed_index=existing_index is not None; self.initial_node=initial_node
        self.protected = (ref.root,*protected)
        # QDialog.done() is a Qt lifecycle method, not a callback slot.
        self.index = None; self.worker = None; self._task_done_callback = None; self.closing = False; self.aborted = False
        self.segment = 1; self.tree_parent = self.tree_no = 0; self.tree_data = None
        self.needle = ''; self.match = 0; self.match_total = 0
        self.setWindowTitle('Detaljer – ' + Path(ref.relative).name)
        self.resize(1180, 780); self.setMinimumSize(640, 440)
        outer = QVBoxLayout(self)
        outer.addWidget(plain(ref.label + ' · ' + Path(ref.relative).name + ('\n' + context if context else ''), self))
        self.status = plain('Leser fil og kontrollerer kilde…', self); outer.addWidget(self.status)
        self.summary = plain(summary or 'Skrivebeskyttet innsyn. Originalfilen endres ikke.', self)
        outer.addWidget(self.summary)
        self.tabs = QTabWidget(self); outer.addWidget(self.tabs, 1)
        raw = QWidget(self.tabs); rl = QVBoxLayout(raw)
        tools = QHBoxLayout(); self.query = QLineEdit(raw); self.query.setMaxLength(data.MAX_QUERY)
        self.query.setPlaceholderText('Søk i hele originalteksten…'); self.query.setClearButtonEnabled(True)
        self.query.returnPressed.connect(self._new_search); tools.addWidget(self.query, 2)
        button('Søk', self._new_search, tools, raw)
        self.match_buttons = []
        for name, command in (('Første',0),('Forrige',-1),('Neste',1),('Siste',2)):
            self.match_buttons.append(button(name, lambda _=False,k=command: self._find(k), tools, raw))
            emphasize_navigation(self.match_buttons[-1])
        self.match_label = plain('', raw); tools.addWidget(self.match_label); rl.addLayout(tools)
        nav = QHBoxLayout(); self.raw_prev = button('← Forrige side', lambda: self._raw(self.segment-data.PAGE), nav, raw)
        self.raw_label = plain('', raw); nav.addWidget(self.raw_label,1)
        self.raw_next = button('Neste side →', lambda: self._raw(self.segment+data.PAGE), nav, raw)
        emphasize_navigation(self.raw_prev,self.raw_next)
        self.line = QLineEdit(raw); self.line.setPlaceholderText('Linjenummer'); self.line.setMaximumWidth(110)
        self.line.returnPressed.connect(self._goto); nav.addWidget(self.line); button('Gå til linje',self._goto,nav,raw)
        rl.addLayout(nav)
        self.text = QPlainTextEdit(raw); self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.highlight = Highlight(self.text.document(), data.kind_for(ref.relative), self.palette().base().color().lightness()<128)
        rl.addWidget(self.text,1)
        self.tabs.addTab(raw,'Originaltekst')
        self.structured = QWidget(self.tabs); sl = QVBoxLayout(self.structured)
        self.trail = plain('Struktur', self.structured); sl.addWidget(self.trail)
        tree_nav = QHBoxLayout(); self.up = button('← Ett nivå opp',self._up,tree_nav,self.structured)
        emphasize_navigation(self.up)
        self.tree_prev = button('Forrige side',lambda: self._tree(self.tree_parent,self.tree_no-1),tree_nav,self.structured)
        self.tree_label = plain('',self.structured); tree_nav.addWidget(self.tree_label,1)
        self.tree_next = button('Neste side',lambda: self._tree(self.tree_parent,self.tree_no+1),tree_nav,self.structured)
        emphasize_navigation(self.tree_prev,self.tree_next)
        sl.addLayout(tree_nav)
        options = QHBoxLayout(); options.addWidget(QLabel('Visning:',self.structured))
        orient = QComboBox(self.structured); orient.addItem('Detaljer under','below'); orient.addItem('Detaljer til høyre','right')
        options.addWidget(orient); reset = QPushButton('Standardoppsett',self.structured); options.addWidget(reset); options.addStretch(1)
        sl.addLayout(options)
        split = QSplitter(self.structured); split.setChildrenCollapsible(False)
        self.tree = QTreeWidget(split); self.tree.setRootIsDecorated(False); self.tree.setAlternatingRowColors(True)
        self.tree.setHeaderLabels(('Element / nøkkel','Type','Verdi','Barn','Linje'))
        for i,w in enumerate((260,100,300,65,80)): self.tree.setColumnWidth(i,w)
        self.node_detail = QPlainTextEdit(split); self.node_detail.setReadOnly(True)
        split.addWidget(self.tree); split.addWidget(self.node_detail); sl.addWidget(split,1)
        from .panel_orientation_v027_a47 import PanelOrientation
        self.panel_layout = PanelOrientation(split,orient,reset,'detail_viewer/a48',default='right')
        self.tree.itemDoubleClicked.connect(self._enter); self.tree.currentItemChanged.connect(self._selected)
        row = QHBoxLayout(); self.open_node = button('Åpne undernivå',self._enter,row,self.structured)
        self.open_line = button('Vis i originaltekst',self._node_line,row,self.structured); sl.addLayout(row)
        self.tabs.addTab(self.structured,'Struktur')
        self.xml_search=None
        if data.kind_for(ref.relative)=='xml':
            from .xml_search_v032_a35 import XmlSearch
            self.xml_search=XmlSearch(self,version=version,scope_id=scope_id)
            self.tabs.addTab(self.xml_search,'XML-søk og avgrensning')
        self.technical = QPlainTextEdit(self.tabs); self.technical.setReadOnly(True)
        self.tabs.addTab(self.technical,'Kilde og integritet')
        self.html_report=None
        if Path(ref.relative).suffix.lower() in ('.html','.htm'):
            class PassiveBrowser(QTextBrowser):
                def loadResource(self,kind,name):
                    return None
            self.html_report=PassiveBrowser(self.tabs)
            self.html_report.setOpenLinks(False);self.html_report.setOpenExternalLinks(False)
            self.tabs.addTab(self.html_report,'Rapport (passiv)')

        bottom = QHBoxLayout(); self.cancel = button('Avbryt innlasting',self._cancel,bottom,self)
        self.external = button('Åpne kopi i valgt editor…',self._external,bottom,self)
        self.choose_editor = button('Åpne med…',lambda:self._external(choose=True),bottom,self)
        button('Kopier sti',self._copy_path,bottom,self)
        button('Filplassering',self._folder,bottom,self)
        bottom.addStretch(1); button('Lukk',self.reject,bottom,self); outer.addLayout(bottom)
        if existing_index is None:
            self._run(lambda c,p: data.prepare(ref,cancelled=c,progress=p,protected=self.protected),self._prepared)
        else:self._prepared(existing_index)

    def _busy(self, busy):
        self.tabs.setEnabled(not busy and self.index is not None)
        self.cancel.setEnabled(busy); self.external.setEnabled(not busy and self.index is not None)
        self.choose_editor.setEnabled(not busy and self.index is not None)
        if Path(self.ref.relative).suffix.lower() in ('.html','.htm'):
            self.external.setEnabled(False); self.choose_editor.setEnabled(False)

    def _run(self, task, callback):
        if self.worker is not None:
            return
        self._busy(True); self._task_done_callback = callback; self.aborted = False
        worker = Task(task,self); self.worker = worker
        worker.progress.connect(self.status.setText,Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(self._finished,Qt.ConnectionType.QueuedConnection); worker.start()

    @Slot()
    def _finished(self):
        worker = self.worker
        if worker is None or self.sender() is not worker:
            return
        worker.wait(); self.worker = None
        callback, self._task_done_callback = self._task_done_callback, None
        result, error = worker.result, worker.error
        worker.deleteLater()
        if self.closing:
            if isinstance(result,data.Inspection): result.close()
            self._dispose(); super().reject(); return
        self._busy(False)
        if self.aborted:
            if isinstance(result,data.Inspection): result.close()
            elif isinstance(result,Path): result.unlink(missing_ok=True)
            self.status.setText('Innlasting avbrutt.')
            if self.xml_search is not None and self.tabs.currentWidget() is self.xml_search:self.xml_search.count.setText('Søk avbrutt.')
            return
        if error:
            self.status.setText(error)
            if self.xml_search is not None and self.tabs.currentWidget() is self.xml_search:self.xml_search.count.setText('Søk ikke fullført – se status øverst.')
            return
        try:
            if callback: callback(result)
        except Exception as exc:
            self.status.setText('Kan ikke vise detaljene: '+str(exc)); traceback.print_exc()
        self._busy(self.worker is not None)

    def _prepared(self, index):
        self.index = index
        self.status.setText(f'{index.lines:,} linjer · '+('SHA-256 samsvarer med lagret attest' if self.ref.expected else 'SHA-256 beregnet ved åpning; historisk attest ikke oppgitt'))
        self.technical.setPlainText(f'Fil: {self.ref.path}\nSHA-256: {index.digest}\nForventet: {self.ref.expected or "Ikke oppgitt"}\nTegnsett: {index.encoding}\n{index.structure_status}\n'
                                    'Originaltekst viser dekodet tekst med linjenummer, ikke byteeksport. Lang linje deles i segmenter.\n'
                                    'Struktur er lesemodell, ikke XSD-validering eller depotgodkjenning.\n'
                                    'Midlertidig lokal lesemodell slettes ved normal lukking.')
        self.tabs.setTabEnabled(1,bool(index.nodes))
        self._raw(1)
        if index.nodes: self._tree(0,0)
        if self.xml_search is not None:
            self.tabs.setTabEnabled(self.tabs.indexOf(self.xml_search),bool(index.nodes))
        if self.initial_node is not None and index.nodes:
            self.show_xml_node(self.initial_node)
        elif self.initial_line:
            self.line.setText(str(self.initial_line)); self._goto()
        elif index.nodes:
            self.tabs.setCurrentIndex(1)
        self._match_controls()
        if self.html_report is not None:
            if index.signature[0] <= data.SMALL_JSON:
                def render(c,p):
                    path=index.copy_for_editor(c)
                    try: return path.read_text(encoding=index.encoding)
                    finally: path.unlink(missing_ok=True)
                def display(value):
                    self.html_report.setHtml(value)
                    self.tabs.setCurrentWidget(self.html_report)
                self._run(render,display)
            else:
                self.html_report.setPlainText('Rapporten er for stor for passiv HTML-visning. Bruk originaltekst.')

    def show_xml_node(self, ident):
        from app.xml_insight_v032_a35 import node_location
        parent,page=node_location(self.index,ident)
        self._tree(parent,page)
        for i in range(self.tree.topLevelItemCount()):
            item=self.tree.topLevelItem(i)
            if item.data(0,Qt.ItemDataRole.UserRole)==ident:
                self.tree.setCurrentItem(item);self.tree.scrollToItem(item);break
        self.tabs.setCurrentWidget(self.structured)

    def _raw(self, segment):
        if not self.index: return
        r = data.raw_page(self.index,segment); self.segment = r['selected']
        rows = r['rows']
        self.text.setPlainText('\n'.join(f'{x["line"]:>8}'+(f'.{x["piece"]+1}' if x['piece'] else '')+' | '+x['text'] for x in rows))
        offset = next((i for i,x in enumerate(rows) if x['id']==self.segment),0)
        cursor = QTextCursor(self.text.document().findBlockByNumber(offset)); cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        self.text.setTextCursor(cursor); self.text.centerCursor()
        self.raw_label.setText(f'Linje {rows[0]["line"] if rows else 0}–{rows[-1]["line"] if rows else 0} av {r["lines"]:,}')
        self.raw_prev.setEnabled(r['start']>1); self.raw_next.setEnabled(r['start']+data.PAGE<=r['total'])

    def _goto(self):
        if not self.index: return
        try:
            self._raw(data.line_segment(self.index,int(self.line.text()))); self.tabs.setCurrentIndex(0)
        except (ValueError, OSError) as exc: self.status.setText(str(exc))

    def _new_search(self):
        self.needle = self.query.text(); self.match = self.match_total = 0
        if not self.needle: self._match_controls(); return
        self._search(0)

    def _find(self, command):
        if not self.match_total or self.query.text()!=self.needle:
            return self._new_search()
        pos = {0:0,-1:self.match-1,1:self.match+1,2:self.match_total-1}[command]
        self._search(pos)

    def _search(self, pos):
        if not self.index: return
        needle,index = self.needle,self.index
        self._run(lambda c,p: data.search(index,needle,pos,cancelled=c),self._found)

    def _found(self, r):
        self.match,self.match_total = r['position'],r['total']; self._match_controls()
        if r['segment'] is not None:
            self._raw(r['segment']); self.tabs.setCurrentIndex(0)
        self.status.setText('Søk i hele filens dekodede originaltekst. Treff telles per tekstsegment.')

    def _match_controls(self):
        self.match_label.setText(f'{self.match+1 if self.match_total else 0} av {self.match_total:,} treffsegmenter')
        for b, enabled in zip(self.match_buttons,(self.match>0,self.match>0,self.match+1<self.match_total,self.match+1<self.match_total)):
            b.setEnabled(enabled)

    def _tree(self,parent,page):
        if not self.index or not self.index.nodes: return
        r = data.tree_page(self.index,parent,page); self.tree_data = r
        self.tree_parent,self.tree_no = parent,r['page']
        self.trail.setText(' / '.join(x['label'] for x in r['trail']) or 'Rot')
        self.tree.clear()
        for row in r['rows']:
            item = QTreeWidgetItem([row['label'],row['kind'],row['value'],str(row['children']),str(row['line'] or '–')])
            item.setData(0,Qt.ItemDataRole.UserRole,row['id']); self.tree.addTopLevelItem(item)
        self.tree_label.setText(f'{r["total"]:,} noder · side {self.tree_no+1} av {max(1,(r["total"]+data.TREE_PAGE-1)//data.TREE_PAGE)}')
        self.up.setEnabled(bool(parent)); self.tree_prev.setEnabled(self.tree_no>0); self.tree_next.setEnabled((self.tree_no+1)*data.TREE_PAGE<r['total'])
        if self.tree.topLevelItemCount(): self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self._selected()

    def _row(self):
        item = self.tree.currentItem()
        ident = item.data(0,Qt.ItemDataRole.UserRole) if item else None
        return next((r for r in (self.tree_data or {}).get('rows',[]) if r['id']==ident),None)

    def _selected(self,*_):
        row = self._row()
        self.open_node.setEnabled(bool(row and row['children'])); self.open_line.setEnabled(bool(row and row['line']))
        if row and data.kind_for(self.ref.relative)=='xml':
            from app.xml_insight_v032_a35 import readable_context
            try:self.node_detail.setPlainText(readable_context(self.index,row['id']))
            except (ValueError,OSError,RuntimeError) as exc:self.node_detail.setPlainText(str(exc))
            return
        self.node_detail.setPlainText('' if not row else f'{row["label"]}\nType: {row["kind"]}\n{row["value"]}\nUnderordnede noder: {row["children"]}\n'+
                                     ('Kildelinje: '+str(row['line']) if row['line'] else 'Ingen eksakt linjekobling i strukturvisningen'))

    def _enter(self,*_):
        row = self._row()
        if row and row['children']: self._tree(row['id'],0)
        elif row and row['line']: self._node_line()

    def _up(self):
        trail = (self.tree_data or {}).get('trail',[])
        if trail: self._tree(trail[-1]['parent'],0)

    def _node_line(self):
        row = self._row()
        if row and row['line']: self.line.setText(str(row['line'])); self._goto()

    def _copy_path(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(str(self.ref.root / self.ref.relative))

    def _folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.ref.path.parent)))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self,'Filplassering',str(exc))

    def _external(self, choose=False):
        if not self.index: return
        if Path(self.ref.relative).suffix.lower() in ('.html','.htm'):
            QMessageBox.information(self,'HTML','HTML vises som passiv originaltekst i denne versjonen.'); return
        key = SETTINGS_PREFIX+'editor/'+data.kind_for(self.ref.relative)
        exe = str(settings().value(key,'') or '')
        if choose:
            exe,_ = QFileDialog.getOpenFileName(self,'Velg betrodd editor',exe or str(Path.home()),
                                                'Programfiler (*.exe);;Alle filer (*)')
            if not exe: return
        from app.file_insight_v030_a20 import viewer_command
        if exe:
            try: viewer_command(exe,Path(self.index.folder.name)/'copy',self.protected)
            except (ValueError,OSError) as exc:
                QMessageBox.warning(self,'Ekstern editor',str(exc)); return
        if QMessageBox.question(self,'Åpne lokal kopi','En verifisert lokal kopi åpnes i valgt editor eller systemstandard. Endringer i kopien lagres ikke tilbake. Bruk betrodd program, og lukk kopien før dette vinduet lukkes.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        index=self.index
        def launch(path):
            if exe:
                cmd=viewer_command(exe,path,self.protected)
                ok,pid=QProcess.startDetached(cmd[0],cmd[1:],str(path.parent))
            else:
                from PySide6.QtCore import QUrl
                from PySide6.QtGui import QDesktopServices
                ok=QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            if not ok: raise data.DetailError('Kunne ikke starte valgt editor')
            if choose: settings().setValue(key,exe)
            self.status.setText('Kopi åpnet i ekstern editor: '+str(path))
        self._run(lambda c,p:index.copy_for_editor(c),launch)

    def _cancel(self):
        if self.worker: self.aborted=True; self.worker.requestInterruption(); self.cancel.setEnabled(False)

    def _dispose(self):
        if self.index:
            try:
                if not self.borrowed_index:self.index.close()
            except OSError as exc: QMessageBox.warning(self,'Midlertidige filer', 'Kunne ikke fjerne lokal visningskopi: '+str(exc))
            self.index=None

    def reject(self):
        if self.worker:
            self.closing=True; self._cancel(); return
        self._dispose(); super().reject()

    def closeEvent(self,event):
        if self.worker: self.closing=True; self._cancel(); event.ignore()
        else: self._dispose(); super().closeEvent(event)


def open_ref(parent,ref,**kwargs):
    from .index_windows_v030_a17 import open_dialog,allowed,active,bring_forward
    if not allowed(parent):
        bring_forward(active(parent)); return
    open_dialog(DetailDialog(ref,parent,**kwargs))


def open_work(parent,work,relative,expected='',**kwargs):
    try:
        open_ref(parent,data.work_ref(work,relative,expected),**kwargs)
    except (OSError,ValueError,RuntimeError) as exc:
        QMessageBox.warning(parent,'Detaljviser',str(exc))


def open_source(parent,work,expected,line,*,context=''):
    try:
        open_ref(parent,data.source_ref(work,'arkivstruktur.xml',expected),line=line,context=context)
    except (OSError,ValueError,RuntimeError) as exc:
        QMessageBox.warning(parent,'XML-innsyn',str(exc))
