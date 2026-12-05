"""Shared index status and preparation dialog for both working modes."""
from PySide6.QtCore import Qt,QThread,Signal,QByteArray
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,
    QAbstractItemView,QPlainTextEdit,QSplitter,QMessageBox,QWidget)
from app import index_batch_v027_a54 as batch
from app import index_preflight_v027_a54 as preflight
from app.index_policy_v027_a54 import current
from .detail_viewer_v027_a48 import plain,settings
from .portable_insight_v027_a52 import _button,_run


def confirm(parent,title,text):
    box=QMessageBox(QMessageBox.Icon.Question,title,text,QMessageBox.StandardButton.NoButton,parent)
    box.setTextFormat(Qt.TextFormat.PlainText)
    yes=box.addButton('Ja',QMessageBox.ButtonRole.YesRole); no=box.addButton('Nei',QMessageBox.ButtonRole.NoRole)
    box.setDefaultButton(no); box.exec(); return box.clickedButton() is yes


def approve_one(parent,selection,*,metadata=True,documents=False):
    p=_run(parent,'Forhåndskontroll',lambda c,p:preflight.inspect(selection,metadata=metadata,documents=documents,limits=current(),cancelled=c,progress=p))
    if p is None: return None
    if p.blocked:
        QMessageBox.warning(parent,'Indeksjobb sperret',preflight.format_estimate(p)); return None
    if not confirm(parent,'Klargjør indekser / fortsett?',preflight.format_estimate(p)+'\n\nAvledede indekser lagres i Work. Ingen ny kontroll. Dokumenttekst kan inneholde skjermet informasjon.'):
        return None
    return p


class Worker(QThread):
    advanced=Signal(str,str); message=Signal(str)
    def __init__(self,approved,parent):
        super().__init__(parent); self.approved=approved; self.value=None; self.error=''
    def run(self):
        try: self.value=batch.run_batch(self.approved,cancelled=self.isInterruptionRequested,progress=self.message.emit,on_status=self.advanced.emit)
        except Exception as exc: self.error=str(exc)


class IndexBatchDialog(QDialog):
    def __init__(self,window,selected_ids=(),parent=None):
        super().__init__(parent or window); self.window=window; self.jobs=tuple(window.api.workspace().jobs); self.approved=(); self.worker=None
        self.setWindowTitle('Indeksstatus og klargjøring – valgfritt etterarbeid'); self.resize(1120,720); self.setSizeGripEnabled(True)
        layout=QVBoxLayout(self); layout.addWidget(plain('Velg indeksjobb per uttrekk. Forhåndskontroll leser inventar og status, ikke dokumenttekst. Start krever uttrykkelig valg. Ferdige kontroller endres ikke.',self))
        self.table=QTableWidget(len(self.jobs),4,self); self.table.setHorizontalHeaderLabels(('Uttrekk','A270 metadata','A280 dokumenter','Indeksstatus / restarbeid'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0,270); self.table.setColumnWidth(1,125); self.table.setColumnWidth(2,135); self.table.horizontalHeader().setStretchLastSection(True)
        self.by_id={}; ids=set(selected_ids)
        for i,v in enumerate(self.jobs):
            self.by_id[v.job_id]=i; self.table.setItem(i,0,QTableWidgetItem(f'{v.job_id} · {v.name or v.job_id}'))
            for j in (1,2):
                item=QTableWidgetItem(); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if j==1 and v.job_id in ids else Qt.CheckState.Unchecked); self.table.setItem(i,j,item)
            self.table.setItem(i,3,QTableWidgetItem('Ikke undersøkt'))
        self.split=QSplitter(Qt.Orientation.Vertical,self); self.split.setChildrenCollapsible(False); self.split.addWidget(self.table)
        self.details=QPlainTextEdit(self); self.details.setReadOnly(True); self.split.addWidget(self.details); self.split.setSizes([300,320]); layout.addWidget(self.split,1)
        state=settings().value('insight/a54/batch_split')
        if isinstance(state,QByteArray): self.split.restoreState(state)
        self.split.splitterMoved.connect(lambda *_:settings().setValue('insight/a54/batch_split',self.split.saveState()))
        self.status=plain('Velg ett eller flere uttrekk og indeksvalg.',self); layout.addWidget(self.status)
        row=QHBoxLayout(); self.inspect_btn=_button(self,row,'Forhåndskontroll / oppdater status',self.inspect); self.start=_button(self,row,'Start / fortsett valgte',self.start_jobs); self.start.setEnabled(False)
        self.stop=_button(self,row,'Avbryt – behold kontrollpunkt',self.pause); self.stop.setEnabled(False); row.addStretch(); self.close_btn=_button(self,row,'Lukk',self.reject); layout.addLayout(row)
        self.table.itemChanged.connect(self.changed); self.table.itemSelectionChanged.connect(self.detail_for_row)
        self.saved_details={}

    def changed(self,item):
        if item.column() not in (1,2): return
        self.approved=(); self.start.setEnabled(False); self.status.setText('Valg endret – kjør forhåndskontroll på nytt.')

    def requests(self):
        from .insight_preparation_v027_a52 import _selection
        requests=[]
        for i,v in enumerate(self.jobs):
            m,d=(self.table.item(i,j).checkState()==Qt.CheckState.Checked for j in (1,2))
            if m or d: requests.append(batch.Request(_selection(self.window,v.job_id),m,d))
        if not requests: raise ValueError('Velg minst én indeksjobb')
        return tuple(requests)

    def inspect(self):
        if self.worker: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window): return
        try: requests=self.requests()
        except (OSError,ValueError,RuntimeError,AttributeError) as exc: QMessageBox.warning(self,'Indeksvalg',str(exc)); return
        self.approved=(); self.start.setEnabled(False)
        value=_run(self,'Forhåndskontroll av valgte jobber',lambda c,p:batch.estimate_batch(requests,limits=current(),cancelled=c,progress=p))
        if value is None: return
        self.approved=value; self.saved_details={}
        for r,p in value:
            jid=r.selection.job_id; self.saved_details[jid]=preflight.format_estimate(p)
            meta='Metadata: '+('gjenbruk' if p.metadata and p.metadata.extra_bytes==(0,0) else 'klargjøres') if r.metadata else ''
            doc='Dokumenter: '+batch.status_label(p.document_status) if r.documents else ''
            self.update_row(jid,'Sperret' if p.blocked else ' · '.join(v for v in (meta,doc) if v))
        self.details.setPlainText('\n\n'.join(jid+'\n'+t for jid,t in self.saved_details.items()))
        self.start.setEnabled(not any(p.blocked for _,p in value)); self.status.setText('Forhåndskontroll ferdig. Se anslag og eventuelle sperrer før start.')

    def detail_for_row(self):
        i=self.table.currentRow()
        if 0<=i<len(self.jobs):
            jid=self.jobs[i].job_id
            if jid in self.saved_details: self.details.setPlainText(self.saved_details[jid])

    def update_row(self,jid,message):
        i=self.by_id.get(jid)
        if i is not None: self.table.item(i,3).setText(message); self.table.item(i,3).setToolTip(message)

    def start_jobs(self):
        if not self.approved or self.worker: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window): return
        if not confirm(self,'Start / fortsett valgte indeksjobber?',f'{len(self.approved)} uttrekk. Metadata og dokumenttekst lagres bare i ordinær Work. Fullførte filer gjenbrukes. Se forhåndskontrollen for anslag. Ingen ny kontroll.'): return
        self.worker=Worker(self.approved,self); self.worker.advanced.connect(self.update_row); self.worker.message.connect(self.status.setText); self.worker.finished.connect(self.finished)
        self.table.setEnabled(False); self.inspect_btn.setEnabled(False); self.start.setEnabled(False); self.stop.setEnabled(True); self.close_btn.setEnabled(False); self.worker.start()

    def pause(self):
        if self.worker: self.worker.requestInterruption(); self.stop.setEnabled(False); self.status.setText('Avbryter ved sikkert kontrollpunkt…')

    def finished(self):
        worker=self.worker; worker.wait(); self.worker=None; self.approved=(); self.table.setEnabled(True); self.inspect_btn.setEnabled(True); self.stop.setEnabled(False); self.close_btn.setEnabled(True)
        self.status.setText('Avsluttet. Bruk forhåndskontroll for ny status eller fortsettelse.')
        if worker.error: QMessageBox.warning(self,'Indeksjobb',worker.error)
        worker.deleteLater()

    def reject(self):
        if self.worker: self.pause(); return
        super().reject()

    def closeEvent(self,event):
        if self.worker: self.pause(); event.ignore(); return
        super().closeEvent(event)
