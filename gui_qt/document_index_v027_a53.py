"""Ordinary-work-only document full-text search and resumable preparation.

Modal worker control prevents operational job selection changes while writing.
No separate mutable job, implicit indexing on open, or access to preserved Work.
"""
from __future__ import annotations

from .action_priority_v031_a20 import navigation as emphasize_navigation
from .index_windows_v030_a17 import open_dialog as open_index_dialog, active

from pathlib import Path
from PySide6.QtCore import QThread, Signal, Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout)

from app import document_index_v027_a53 as data
from app import insight_preparation_v027_a52 as prep
from .detail_viewer_v027_a48 import plain

LABELS = {'pending':'Venter','indexed':'Indeksert','limited':'Avgrenset tekst','empty':'Uten søkbar tekst',
          'unsupported':'Ikke støttet','protected':'Kryptert','too_large':'For stor',
          'error':'Fil-/ekstraksjonsfeil','timeout':'Tidsgrense','blocked':'Sperret oppføring'}
STATES = {'not_started':'Ikke startet','running':'Pågår','paused':'Stoppet / kan fortsettes',
          'failed':'Stoppet med feil / kan fortsettes','finished':'Behandling avsluttet',
          'recovery':'Kontrollpunkt må gjenopprettes'}


def _button(parent,layout,label,slot):
    button=QPushButton(label,parent); button.setAutoDefault(False); button.setDefault(False)
    button.clicked.connect(slot); layout.addWidget(button); return button


def _run(parent,title,task):
    from .portable_insight_v027_a52 import _run as run
    return run(parent,title,task)


def _mib(n):
    return '—' if n is None else f'{n/1048576:.2f} MiB'


def _num(n):
    return '—' if n is None else f'{n:,}'.replace(',',' ')


def _time(n):
    if n is None: return '—'
    if n<60: return f'{n:.1f} s'
    m,s=divmod(int(n),60); h,m=divmod(m,60)
    return f'{h} t {m} min {s} s' if h else f'{m} min {s} s'


def status_text(s, *, include_current=True):
    if s is None: return 'Status ikke tilgjengelig'
    c=s['counts']
    lines=[f"{STATES.get(s['state'],s['state'])} · {_num(s['done'])} / {_num(s['total'])} oppføringer behandlet · {_num(s['indexed'])} med søkbar tekst",
           f"Venter: {_num(s['pending'])} · Avgrenset tekst: {_num(c.get('limited',0) if s['done'] is not None else None)} · Aktiv tid: {_time(s['seconds'])}",
           f"Dokumentinventar: {_mib(s['source_bytes'])} · Lest: {_mib(s['read_bytes'])} · SQLite-indeks: {_mib(s['index_bytes'])} · Teksttegn: {_num(s['chars'])}"]
    if s['done'] is not None:
        lines.append(' · '.join(f'{LABELS[k]}: {_num(c.get(k,0))}' for k in ('empty','unsupported','protected','too_large','error','timeout','blocked')))
    from app.index_batch_v027_a54 import eta
    lines.append('Estimert gjenstående tid: '+eta(s))
    if include_current: lines.append('Aktuell fil: '+str(s['current']) if s.get('current') else '')
    if s.get('message'): lines.append(s['message'])
    return '\n'.join(lines)


class IndexWorker(QThread):
    advanced=Signal(object)
    def __init__(self,plan,parent,approved=None,runtime=None):
        super().__init__(parent); self.plan=plan; self.value=None; self.error=''
        self.approved=approved; self.runtime=runtime
    def run(self):
        try:
            if self.approved is None:
                # Legacy low-level dialog constructor (no registered Work selection).
                self.value=data.run(self.plan,cancelled=self.isInterruptionRequested,progress=self.advanced.emit)
            else:
                from app.index_execution_v027_a55 import A280,run_afterwork
                result=run_afterwork(self.approved,A280,settings=self.runtime,cancelled=self.isInterruptionRequested,
                    document_progress=self.advanced.emit)
                if not result.ok and not self.isInterruptionRequested(): raise ValueError(result.message)
                self.value=data.status(self.plan,deep=True)
        except data.Paused:
            # Cancellation during initial inventory preparation can precede the
            # first checkpoint. The GUI rereads actual durable status.
            pass
        except Exception as exc:
            self.error=str(exc) or type(exc).__name__


class DocumentIndexDialog(QDialog):
    def __init__(self,plan,status,parent=None,live_selection=None):
        super().__init__(parent); self.live_selection=live_selection; self.plan=plan; self.state=status; self.worker=None; self.close_after=False
        self.setWindowTitle('Dokumentindeksering – '+plan.context.job_id+' – '+plan.context.job_name)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True); self.setSizeGripEnabled(True)
        self.resize(1000,690); self.setMinimumSize(630,420)
        layout=QVBoxLayout(self)
        layout.addWidget(plain('Valgfri dokumentfulltekst i ordinær Work. Ingen ny kontroll eller endring av Source. '
            'Internt autorisert innsyn: indeksert tekst kan inneholde skjermede opplysninger. Ikke en distribuert innsynskopi.',self))
        from app.index_policy_v027_a54 import DEFAULT
        limits=plan.limits or DEFAULT
        layout.addWidget(plain(f'PDF med tekstlag, DOCX og tekstfiler. Ingen OCR. Valgt policy: {limits.file_bytes//1048576} MiB per fil, {limits.pdf_pages} PDF-sider, {limits.text_chars:,} tegn, {limits.timeout} s per tekstprosess. Avbrudd beholder fullførte dokumenter.',self))
        self.bar=QProgressBar(self); self.bar.setRange(0,1000); layout.addWidget(self.bar)
        self.summary=plain('',self); layout.addWidget(self.summary)
        # A separate layout item with constant one-line height. Long paths
        # must not change the dialog's minimum width or wrap the footer.
        from .stable_file_line_v032_a34 import StableFileLine
        self.current_file=StableFileLine(self);layout.addWidget(self.current_file)
        actions=QHBoxLayout(); self.start=_button(self,actions,'Start dokumentindeksering…',self._start)
        self.pause=_button(self,actions,'Avbryt – behold kontrollpunkt',self._pause)
        self.refresh=_button(self,actions,'Oppdater status',self._refresh)
        actions.addStretch(1); layout.addLayout(actions)
        layout.addWidget(plain('Søk i allerede indekserte dokumenter, også fra en stoppet jobb. Treffantall gjelder bare lagret tekst.',self))
        row=QHBoxLayout(); self.query=QLineEdit(self); self.query.setMaxLength(240); self.query.setClearButtonEnabled(True)
        self.query.setPlaceholderText('Søk etter ord i dokumentinnhold…'); row.addWidget(self.query,2)
        self.phrase=QCheckBox('Eksakt ordfrase',self); row.addWidget(self.phrase)
        self.find=_button(self,row,'Søk',self._search); self.query.returnPressed.connect(self._search)
        self.coverage=_button(self,row,'Dokumentstatus…',self._coverage); layout.addLayout(row)
        self.hits=plain('',self); layout.addWidget(self.hits)
        split=QSplitter(Qt.Orientation.Vertical,self); split.setChildrenCollapsible(False)
        self.table=QTableWidget(0,3,split); self.table.setHorizontalHeaderLabels(('Dokumentfil','Status','Treffutdrag'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.verticalHeader().hide()
        self.table.setColumnWidth(0,310); self.table.setColumnWidth(1,130); self.table.horizontalHeader().setStretchLastSection(True)
        from .window_layout_v030_a17 import fit_window, fit_table
        fit_window(self,'document_index',width=1250,height=720)
        fit_table(self.table,'document_index',flexible=2,compact=(1,),limits={0:(240,470)})
        self.table.setObjectName('v027_a53_document_search_results'); split.addWidget(self.table)
        self.detail=QPlainTextEdit(split); self.detail.setReadOnly(True); split.addWidget(self.detail)
        split.setStretchFactor(0,3); split.setStretchFactor(1,2); layout.addWidget(split,1)
        self.rows=[]; self.page=0; self.pages=0; self.active_query=None
        nav=QHBoxLayout(); self.prev=_button(self,nav,'← Forrige side',lambda:self._page(-1))
        self.next=_button(self,nav,'Neste side →',lambda:self._page(1))
        emphasize_navigation(self.prev,self.next)
        self.read=_button(self,nav,'Les indeksert tekst…',self._read_text)
        self.open=_button(self,nav,'Vis dokument via arkivstruktur…',self._open_document)
        self.physical=_button(self,nav,'Åpne fysisk fil…',lambda:open_physical(self,self.plan,self._chosen()) if self._chosen() else None)
        nav.addStretch(1); _button(self,nav,'Lukk',self.reject); layout.addLayout(nav)
        self.table.itemSelectionChanged.connect(self._selected); self.table.cellDoubleClicked.connect(lambda *_:self._read_text())
        self.query.textChanged.connect(self._invalidate); self.phrase.toggled.connect(self._invalidate)
        self._render(status)

    def _render(self,s):
        self.state=s
        self.summary.setText(status_text(s,include_current=False))
        self.current_file.set_path(s.get("current") if s else None)
        if s and s['percent'] is not None:
            self.bar.setRange(0,1000); self.bar.setValue(round(s['percent']*10)); self.bar.setFormat('%p% behandlet')
        else:
            self.bar.setRange(0,1); self.bar.setValue(0); self.bar.setFormat('Ukjent fremdrift')
        self._buttons()

    def _buttons(self):
        busy=self.worker is not None
        state=self.state['state'] if self.state else ''
        can_read=not busy and bool(self.state and self.state.get('indexed')) and state!='recovery'
        self.start.setText('Start dokumentindeksering…' if state=='not_started' else 'Fortsett dokumentindeksering…')
        self.start.setEnabled(not busy and bool(self.state) and state!='finished')
        self.pause.setEnabled(busy and not self.worker.isInterruptionRequested())
        self.refresh.setEnabled(not busy)
        self.find.setEnabled(can_read); self.query.setEnabled(can_read); self.phrase.setEnabled(can_read)
        self.query.setToolTip('Søk i lagret tekst' if can_read else 'Klargjør dokumentindeksen først, eller vent til pågående jobb er avsluttet.')
        self.coverage.setEnabled(not busy and bool(self.state) and state not in ('not_started','recovery'))
        self.table.setEnabled(can_read); self.prev.setVisible(self.pages>1); self.next.setVisible(self.pages>1)
        self.prev.setEnabled(can_read and self.page>0); self.next.setEnabled(can_read and self.page+1<self.pages)
        chosen=self._chosen(); self.read.setEnabled(can_read and chosen is not None); self.open.setEnabled(can_read and chosen is not None); self.physical.setEnabled(can_read and chosen is not None)

    def _refresh(self):
        if self.worker is not None: return
        self._invalidate()
        result=_run(self,'Les dokumentindeksstatus',lambda c,p:data.status(self.plan,cancelled=c,deep=True))
        self._render(result)
        if result is None:
            self.summary.setText('Status kunne ikke leses. Åpne uttrekket på nytt. Ingen indeks ble slettet.')

    def _start(self):
        if self.worker is not None or not self.start.isEnabled() or active(self) is not self: return
        from app.index_preflight_v027_a54 import document_estimate
        estimate=document_estimate(self.plan.entries,self.state,self.plan.limits)
        import shutil,tempfile
        from app.index_policy_v027_a54 import DEFAULT
        reserve=(self.plan.limits or DEFAULT).reserve
        from pathlib import Path
        work=self.plan.context.work; temp_path=Path(tempfile.gettempdir())
        free=shutil.disk_usage(work).free; temp=shutil.disk_usage(temp_path).free
        shared=work.stat().st_dev==temp_path.stat().st_dev
        if free<reserve+estimate.extra_bytes[1]+(estimate.temp_bytes if shared else 0) or (estimate.temp_bytes and temp<reserve+estimate.temp_bytes):
            QMessageBox.warning(self,'Diskplass','For lite plass i Work eller temp etter valgt reserve og øvre ressursanslag.'); return
        extra=(f"Gjenstår: {self.state.get('pending') if self.state.get('pending') is not None else 'ukjent'} oppføringer. Anslått tid {estimate.seconds[0]/60:.1f}–{estimate.seconds[1]/60:.1f} min. Ekstra Work-plass opptil {_mib(estimate.extra_bytes[1])}, temp {_mib(estimate.temp_bytes)}. Ledig Work {_mib(free)}, temp {_mib(temp)}.\n{estimate.basis}\n\n")
        answer=QMessageBox.question(self,'Dokumentindeksering',extra+
            'Les dokumenter i den eksplisitt valgte dokumentmappen og lagre ekstrahert tekst i Work? '
            'Dette kan ta tid og kreve plass. Fullførte dokumenter gjenbrukes. Ingen OCR eller ny Noark-kontroll. '
            'Indeksen er for internt autorisert innsyn og kan inneholde skjermede opplysninger.',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes: return
        approved=None; runtime=None
        if self.live_selection is not None:
            from app.index_preflight_v027_a54 import inspect
            from settings import load_config
            approved=_run(self,'Kontroller godkjent dokumentinventar',lambda c,p:inspect(self.live_selection,
                metadata=False,documents=True,limits=self.plan.limits,cancelled=c,progress=p))
            if approved is None: return
            if (approved.blocked or approved.entries!=self.plan.entries
                    or (approved.document_status or {}).get('relative')!=self.plan.relative):
                QMessageBox.warning(self,'Dokumentindeksering','Inventar eller kapasitet endret. Åpne på nytt. '+ ' / '.join(approved.blocked)); return
            runtime=load_config()
        self._invalidate()
        self.worker=IndexWorker(self.plan,self,approved,runtime); self.worker.advanced.connect(self._advanced)
        self.worker.finished.connect(self._finished); self._buttons()
        self.summary.setText('Klargjør / verifiserer lagret kontrollpunkt…'); self.worker.start()

    def _advanced(self,s):
        if self.worker and not self.worker.isInterruptionRequested(): self._render(s)

    def _pause(self):
        if self.worker is not None:
            self.worker.requestInterruption(); self.pause.setEnabled(False)
            self.summary.setText('Stopper ved neste sikre kontrollpunkt. Fullførte dokumenter beholdes. '
                'En treg filoverføring kan måtte avsluttes før avbrudd registreres.')

    def _finished(self):
        worker=self.worker
        if worker is None: return
        worker.wait(); self.worker=None; error=worker.error; result=worker.value; worker.deleteLater()
        if self.close_after:
            super().reject(); return
        if error:
            QMessageBox.warning(self,'Dokumentindeksering stoppet',error+'\nFullførte transaksjoner beholdes. Oppdater status eller åpne uttrekket på nytt.')
        if result is None:
            # Always read durable status after cancellation or failed start.
            self._refresh()
        else:
            self._render(result)

    def _invalidate(self,*_):
        self.rows=[]; self.active_query=None; self.page=self.pages=0; self.table.setRowCount(0)
        self.detail.clear(); self.hits.clear(); self._buttons()

    def _search(self):
        if not self.find.isEnabled(): return
        self.active_query=(self.query.text(),self.phrase.isChecked()); self.page=0; self._load_hits()

    def _load_hits(self):
        if self.worker is not None or self.active_query is None: return
        query,phrase=self.active_query; page=self.page
        result=_run(self,'Søk i dokumenttekst',lambda c,p:data.search(self.plan,query,phrase=phrase,page=page,cancelled=c))
        if result is None:
            self._invalidate(); return
        self.rows=result['rows']; self.pages=result['pages']; self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            for col,value in enumerate((r['relative'],LABELS.get(r['status'],r['status']),r['snippet'])):
                item=QTableWidgetItem(str(value)); item.setToolTip(str(value)); self.table.setItem(i,col,item)
        scope='Behandling avsluttet' if result['status']['state']=='finished' else 'DELVIS indeks'
        self.hits.setText(f"{result['total']:,} dokumenttreff · side {page+1 if self.pages else 0}/{self.pages} · {scope} · kun ekstrahert tekst")
        self._render(result['status'])
        if self.rows: self.table.setCurrentCell(0,0); self.table.selectRow(0)
        self._selected()

    def _page(self,delta):
        if self.active_query is not None and 0<=self.page+delta<self.pages:
            self.page+=delta; self._load_hits()

    def _chosen(self):
        selected=self.table.selectionModel().selectedRows(0)
        i=selected[0].row() if len(selected)==1 else -1
        return self.rows[i] if 0<=i<len(self.rows) else None

    def _selected(self):
        r=self._chosen()
        self.detail.setPlainText((r['relative']+'\n'+r['snippet']+'\n\nSHA-256 ved indeksering: '+r['sha256']+'\nTeksttegn: '+_num(r['chars'])) if r else '')
        self._buttons()

    def _read_text(self):
        if self.worker or not self._chosen(): return
        ident=self._chosen()['id']
        value=_run(self,'Les lagret dokumenttekst',lambda c,p:data.text_for_file(self.plan,ident,c))
        if value is None: return
        dialog=QDialog(self); dialog.setWindowTitle('Lagret ekstrahert tekst – '+Path(value['relative']).name); dialog.resize(860,650)
        layout=QVBoxLayout(dialog); layout.addWidget(plain(value['relative']+' · '+LABELS[value['status']]+'\nEkstrahert tekst, ikke original layout eller ny kontroll.',dialog))
        text=QPlainTextEdit(dialog); text.setReadOnly(True); text.setPlainText(value['text']); layout.addWidget(text,1)
        _button(dialog,layout,'Lukk',dialog.reject); open_index_dialog(dialog)

    def _open_document(self):
        if self.worker or not self._chosen(): return
        ident=self._chosen()['id']
        rows=_run(self,'Verifiser dokument og arkivstrukturkobling',lambda c,p:data.linked_objects(self.plan,ident,c))
        if rows is None: return
        if not rows:
            QMessageBox.information(self,'Dokumentkobling','Ingen entydig lagret dokumentobjektreferanse. '
                'Teksttreffet er fortsatt en fysisk dokumentobservasjon; ikke åpnet automatisk.'); return
        chosen=rows[0]
        if len(rows)>1:
            labels=[f"#{r['id']} · {r['native_id']} · {r['title']}" for r in rows]
            label,ok=QInputDialog.getItem(self,'Velg dokumentobjekt','Flere objekter refererer til filen:',labels,0,False)
            if not ok: return
            chosen=rows[labels.index(label)]
        from .portable_insight_v027_a52 import show_document
        show_document(self,self.plan.context,chosen['id'])

    def _coverage(self):
        if not self.coverage.isEnabled(): return
        open_index_dialog(CoverageDialog(self.plan,self))
        self._refresh()

    def reject(self):
        if self.worker is not None:
            reply=QMessageBox.question(self,'Avbryt dokumentindeksering','Stopp og lukk? Lagrede kontrollpunkter beholdes.',
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
            if reply==QMessageBox.StandardButton.Yes:
                self.close_after=True; self._pause()
            return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:
            self.reject(); event.ignore()
        else: super().closeEvent(event)


class CoverageDialog(QDialog):
    def __init__(self,plan,parent=None,*,read_only=False,initial_filter=''):
        super().__init__(parent); self.plan=plan; self.page=0; self.pages=0; self.rows=[]; self.read_only=read_only
        self.setWindowTitle('Dokumentindeks – dekning og utelatelser'); self.resize(1020,590)
        layout=QVBoxLayout(self); layout.addWidget(plain('Fysiske dokumentoppføringer. Behandlet betyr ikke at teksten er indeksert; '
            'blokkerte mapper telles som egne utelatelser, ikke som antall ukjente dokumenter.',self))
        self.filter=QComboBox(self); self.filter.addItem('Alle oppføringer','')
        for key,label in LABELS.items(): self.filter.addItem(label,key)
        self.filter.setCurrentIndex(max(0,self.filter.findData(initial_filter)))
        layout.addWidget(self.filter)
        self.table=QTableWidget(0,5,self); self.table.setHorizontalHeaderLabels(('Fil','Status','Størrelse','Teksttegn','Årsak'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        from .window_layout_v030_a17 import fit_window, fit_table
        fit_window(self,'document_coverage',width=1250,height=590)
        fit_table(self.table,'document_coverage',flexible=4,compact=(1,2,3),numeric=(2,3),limits={0:(240,470)})
        layout.addWidget(self.table,1)
        nav=QHBoxLayout(); self.prev=_button(self,nav,'← Forrige side',lambda:self._step(-1)); self.next=_button(self,nav,'Neste side →',lambda:self._step(1))
        emphasize_navigation(self.prev,self.next)
        self.label=plain('',self); nav.addWidget(self.label,1); _button(self,nav,'Lukk',self.reject); layout.addLayout(nav)
        row=QHBoxLayout()
        self.open_file=_button(self,row,'Åpne verifisert fil…',self._open)
        self.retry=_button(self,row,'Klargjør nytt forsøk…',self._retry)
        self.export=_button(self,row,'Eksporter alle filtrerte sider…',self._export)
        self.history=_button(self,row,'Forsøkshistorikk…',self._history)
        row.addStretch(); layout.addLayout(row)
        self.table.itemSelectionChanged.connect(self._selection)
        self.table.cellDoubleClicked.connect(lambda *_: self._open())
        self.filter.currentIndexChanged.connect(self._reset)
        self._selection()
        QTimer.singleShot(0,self,lambda: self._load() if active(self) is self else None)
    def _reset(self,*_): self.page=0; self._load()
    def _step(self,n):
        if 0<=self.page+n<self.pages: self.page+=n; self._load()
    def _load(self):
        state=str(self.filter.currentData() or ''); page=self.page
        result=_run(self,'Les dokumentstatus',lambda c,p:data.file_page(self.plan,state=state,page=page,cancelled=c))
        self.table.setRowCount(0); self.pages=0; self.rows=[]
        self.export.setEnabled(result is not None)
        if result is not None:
            self.pages=result['pages']; self.rows=result['rows']; self.table.setRowCount(len(self.rows))
            for i,r in enumerate(result['rows']):
                for col,value in enumerate((r['relative'],LABELS[r['status']],_mib(r['size']),_num(r['chars']),r['detail'])):
                    item=QTableWidgetItem(str(value)); item.setToolTip(str(value)); self.table.setItem(i,col,item)
            self.label.setText(f"{result['total']:,} oppføringer i filter · side {page+1 if self.pages else 0}/{self.pages}")
        else: self.label.setText('Status ikke tilgjengelig')
        self.prev.setVisible(self.pages>1); self.next.setVisible(self.pages>1)
        self.prev.setEnabled(page>0); self.next.setEnabled(page+1<self.pages)
        self._selection()

    def _chosen(self):
        return [self.rows[item.row()] for item in self.table.selectionModel().selectedRows()
                if 0<=item.row()<len(self.rows)]

    def _selection(self):
        from app.document_coverage_v030_a20 import can_retry
        rows=self._chosen()
        self.open_file.setEnabled(len(rows)==1 and rows[0]['status']!='blocked')
        self.history.setEnabled(len(rows)==1)
        self.retry.setEnabled(not self.read_only and bool(rows) and all(can_retry(r['status'],r['sha256'],r['detail']) for r in rows))

    def _open(self):
        rows=self._chosen()
        if len(rows)!=1: return
        open_physical(self,self.plan,rows[0])

    def _retry(self):
        from app.document_coverage_v030_a20 import queue_retry
        rows=self._chosen()
        if not rows or not self.retry.isEnabled(): return
        if QMessageBox.question(self,'Klargjør nytt forsøk',
            f"Klargjør {len(rows)} valgte filer for nytt forsøk under samme policy? Tidligere utfall beholdes i indeksen. Start deretter Fortsett dokumentindeksering; eventuelle andre ventende oppføringer behandles også.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        result=_run(self,'Verifiser valgte utelatelser',lambda c,p:queue_retry(self.plan,[r['id'] for r in rows],cancelled=c,progress=p))
        if result is not None:
            self._reset()
            QMessageBox.information(self,'Nytt forsøk',f'{result} valgte oppføringer er satt til Venter. Lukk dekning og velg Fortsett.')

    def _export(self):
        from PySide6.QtWidgets import QFileDialog
        from app.document_coverage_v030_a20 import export
        if QMessageBox.question(self,'Eksporter dokumentdekning','Eksporten inneholder interne filreferanser og feilårsaker, ingen dokumenttekst. Fortsette?',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        target,_=QFileDialog.getSaveFileName(self,'Velg ny CSV utenfor Source og Work','dokumentdekning.csv','CSV (*.csv)')
        if not target: return
        state=self.filter.currentData() or ''
        result=_run(self,'Eksporter hele filteret',lambda c,p:export(self.plan,target,state=state,cancelled=c))
        if result is not None: QMessageBox.information(self,'Eksport',f'{result} oppføringer eksportert.')

    def _history(self):
        from app.document_coverage_v030_a20 import retry_history
        rows=self._chosen()
        if len(rows)!=1: return
        value=_run(self,'Les forsøkshistorikk',lambda c,p:retry_history(self.plan,rows[0]['id'],c))
        if value is None: return
        dialog=QDialog(self); dialog.setWindowTitle('Tidligere indeksforsøk'); dialog.resize(760,480)
        layout=QVBoxLayout(dialog); field=QPlainTextEdit(dialog); field.setReadOnly(True)
        field.setPlainText('\n\n'.join(' · '.join(str(x) for x in row) for row in value) or 'Ingen tidligere forsøk registrert.')
        layout.addWidget(field); _button(dialog,layout,'Lukk',dialog.reject); open_index_dialog(dialog)


def open_physical(parent, plan, row):
    from app.document_coverage_v030_a20 import prepare_copy
    from .portable_insight_v027_a52 import show_verified_copy
    from app.document_coverage_v030_a20 import entry_row
    def verify(c,p):
        record=entry_row(plan,row['id'],c)
        if record['sha256'] or record['status']=='blocked':
            return prepare_copy(plan,row['id'],c,p)
        # Preclassified and pending files may lack an A280 digest. Only an
        # exact registered document reference can supply alternative evidence.
        from app.insight_search_v027_a54 import document_context,SearchBasis
        from app.portable_insight_v027_a52 import prepare_document
        links=document_context(SearchBasis(plan.context,None,plan,{}),record,c)
        if len(links)!=1:
            raise ValueError('Mangler lagret filhash og entydig dokumentobjektreferanse.')
        return prepare_document(plan.context,links[0]['object_id'],cancelled=c,progress=p)
    copy=_run(parent,'Verifiser dokumentfil',verify)
    if copy is not None: show_verified_copy(parent,copy,plan.context)


def open_context(parent,ctx,live_selection):
    """Only an ordinary operational route may write derived fulltext to Work."""
    if live_selection is None:
        QMessageBox.information(parent,'Dokumentindeks','Klargjør dokumentfulltekst i ordinær Work, ikke i bevart innsynskopi.'); return
    # Rebind only the ordinary job's registered Source, not a manually chosen
    # alternate Source copy in the read-only viewer.
    result=_run(parent,'Verifiser registrert Source',lambda c,p:prep.bind_registered_source(ctx,cancelled=c,progress=p))
    if result is None: return
    attached,notice=result
    if notice or attached.source is None:
        QMessageBox.warning(parent,'Dokumentindeks',notice or 'Registrert Source mangler'); return
    def load(c,p):
        from app.index_policy_v027_a54 import current
        plan=data.make_plan(attached,limits=current(),cancelled=c,progress=p)
        return plan,data.status(plan,cancelled=c,deep=True)
    result=_run(parent,'Kartlegg dokumentinventar og kontrollpunkt',load)
    if result is not None:
        selection=prep.JobSelection(attached.work,attached.job_id,attached.job_uid,attached.job_name,
                                    attached.report.relative,attached.report.digest)
        open_index_dialog(DocumentIndexDialog(*result,parent=parent,live_selection=selection))


def open_selection(parent,selection):
    result=_run(parent,'Finn innsynsgrunnlag',lambda c,p:prep.prepare_job(selection,cancelled=c,progress=p))
    if result is None: return
    if result.context is None:
        if not result.can_build:
            QMessageBox.warning(parent,'Dokumentindeks',result.message); return
        from .index_batch_v027_a54 import approve_one
        approved=approve_one(parent,selection,metadata=False,documents=True)
        if approved is None: return
        selection=approved.selection
        result=_run(parent,'Klargjør arkivstruktur',lambda c,p:prep.prepare_job(selection,build=True,metadata=False,cancelled=c,progress=p))
        if result is None or result.context is None: return
    open_context(parent,result.context,selection)


def open_for_jobs(window,selected_ids=(),parent=None):
    from .insight_preparation_v027_a52 import _idle,_selected,_selection
    parent=parent or window
    if not _idle(window,parent): return
    views=tuple(window.api.workspace().jobs)
    if not views:
        QMessageBox.information(parent,'Dokumentindeks','Åpne en eksisterende jobbliste først.'); return
    preferred=tuple(selected_ids) or (_selected(window),)
    if len(preferred)==1 and any(v.job_id==preferred[0] for v in views):
        job_id=preferred[0]
    else:
        subset=[v for v in views if v.job_id in preferred] or list(views)
        labels=[f'{v.job_id} · {v.name or v.job_id}' for v in subset]
        label,ok=QInputDialog.getItem(parent,'Dokumentindeksering','Velg ett uttrekk (individuell oppgave):',labels,0,False)
        if not ok: return
        job_id=subset[labels.index(label)].job_id
    try: open_selection(parent,_selection(window,job_id))
    except (OSError,ValueError,RuntimeError,AttributeError) as exc: QMessageBox.warning(parent,'Dokumentindeks',str(exc))
