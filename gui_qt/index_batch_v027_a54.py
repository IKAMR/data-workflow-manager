"""Shared index status and preparation dialog for both working modes."""
from PySide6.QtCore import Qt,QThread,Signal,QByteArray
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,
    QAbstractItemView,QPlainTextEdit,QSplitter,QMessageBox,QWidget)
from app import index_batch_v027_a54 as batch
from app import index_preflight_v027_a54 as preflight
from app.index_policy_v027_a54 import current
from app import index_status_v027_a55 as status_data
from app.index_execution_v027_a55 import A270,A280
from app.subjob_history_v018_a9 import format_run_timestamp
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
    advanced=Signal(str,str,object); message=Signal(str)
    def __init__(self,approved,runtime,parent):
        super().__init__(parent); self.approved=approved; self.runtime=runtime; self.value=None; self.error=''
    def run(self):
        try: self.value=batch.run_logged_batch(self.approved,settings=self.runtime,cancelled=self.isInterruptionRequested,progress=self.message.emit,on_status=self.advanced.emit)
        except Exception as exc: self.error=str(exc)


class IndexBatchDialog(QDialog):
    def __init__(self,window,selected_ids=(),parent=None):
        super().__init__(parent or window); self.window=window; self.jobs=tuple(window.api.workspace().jobs); self.approved=(); self.worker=None
        self.setWindowTitle('Indeksstatus og klargjøring – valgfritt etterarbeid'); self.resize(1120,720); self.setSizeGripEnabled(True)
        layout=QVBoxLayout(self); layout.addWidget(plain('Velg indeksjobb per uttrekk. Forhåndskontroll leser inventar og status, ikke dokumenttekst. Start krever uttrykkelig valg. Ferdige kontroller endres ikke.',self))
        self.table=QTableWidget(len(self.jobs),5,self); self.table.setHorizontalHeaderLabels(('Uttrekk','Velg A270','Velg A280','A270 metadata','A280 dokumentfulltekst'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0,245); self.table.setColumnWidth(1,90); self.table.setColumnWidth(2,90); self.table.setColumnWidth(3,245); self.table.horizontalHeader().setStretchLastSection(True)
        self.by_id={}; ids=set(selected_ids)
        for i,v in enumerate(self.jobs):
            self.by_id[v.job_id]=i; self.table.setItem(i,0,QTableWidgetItem(f'{v.job_id} · {v.name or v.job_id}'))
            for j in (1,2):
                item=QTableWidgetItem(); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if j==1 and v.job_id in ids else Qt.CheckState.Unchecked); self.table.setItem(i,j,item)
            for j in (3,4): self.table.setItem(i,j,QTableWidgetItem('Ikke undersøkt'))
        self.split=QSplitter(Qt.Orientation.Vertical,self); self.split.setChildrenCollapsible(False); self.split.addWidget(self.table)
        self.details=QPlainTextEdit(self); self.details.setReadOnly(True); self.split.addWidget(self.details); self.split.setSizes([300,320]); layout.addWidget(self.split,1)
        state=settings().value('insight/a54/batch_split')
        if isinstance(state,QByteArray): self.split.restoreState(state)
        self.split.splitterMoved.connect(lambda *_:settings().setValue('insight/a54/batch_split',self.split.saveState()))
        self.status=plain('Velg ett eller flere uttrekk og indeksvalg.',self); layout.addWidget(self.status)
        row=QHBoxLayout(); self.refresh_btn=_button(self,row,'Oppdater status alle',self.refresh_all); self.inspect_btn=_button(self,row,'Forhåndskontroll valgte',self.inspect); self.start=_button(self,row,'Start / fortsett valgte',self.start_jobs); self.start.setEnabled(False)
        self.stop=_button(self,row,'Avbryt – behold kontrollpunkt',self.pause); self.stop.setEnabled(False); row.addStretch(); self.close_btn=_button(self,row,'Lukk',self.reject); layout.addLayout(row)
        self.table.itemChanged.connect(self.changed); self.table.itemSelectionChanged.connect(self.detail_for_row)
        self.saved_details={}; self.observations={}; self.histories={}
        cache=getattr(window,'_a55_index_cache',{})
        for v in self.jobs:
            for op in (A270,A280):
                obs=cache.get((status_data.identity(v),op))
                if obs: self.update_row(v.job_id,op,obs)
        if self.jobs: self.table.selectRow(0)

    def changed(self,item):
        if item.column() not in (1,2): return
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(False); self.status.setText('Valg endret – kjør forhåndskontroll på nytt.')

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
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        value=_run(self,'Forhåndskontroll av valgte jobber',lambda c,p:batch.estimate_batch(requests,limits=current(),cancelled=c,progress=p))
        if value is None: return
        self.approved=value
        for r,p in value:
            jid=p.selection.job_id
            self.saved_details[jid]=preflight.format_estimate(p)
            for operation,enabled in ((A270,r.metadata),(A280,r.documents)):
                if enabled: self.update_row(jid,operation,status_data.observe(p,operation))
        self.detail_for_row()
        self.start.setEnabled(not any(p.blocked for _,p in value)); self.status.setText('Forhåndskontroll ferdig. Se anslag og eventuelle sperrer før start.')

    def refresh_all(self):
        if self.worker: return
        from .insight_preparation_v027_a52 import _idle,_selection
        if not _idle(self.window): return
        selections=[]; self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        for v in self.jobs:
            try: selections.append(_selection(self.window,v.job_id))
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                for op in (A270,A280): self.update_row(v.job_id,op,status_data.Observation('Utilgjengelig',str(exc),status_data.now()))
        value=_run(self,'Kontroller indeksstatus for alle jobber',lambda c,p:status_data.inspect_all(selections,limits=current(),cancelled=c,progress=p))
        if value is None: return
        for jid,observations,history in value:
            self.histories[jid]=history
            for op,observation in observations.items(): self.update_row(jid,op,observation)
        self.detail_for_row(); self.status.setText('Status er sist kontrollert nå. Ny forhåndskontroll kreves før start.')

    def detail_for_row(self):
        selected=self.table.selectionModel().selectedRows(0)
        i=selected[0].row() if len(selected)==1 else -1
        if 0<=i<len(self.jobs):
            jid=self.jobs[i].job_id
            sections=[]
            for op,code in ((A270,'A270'),(A280,'A280')):
                obs=self.observations.get((jid,op))
                if obs: sections.append(code+' · '+obs.label+' · '+format_run_timestamp(obs.checked_at)+' (lokal tid)\n'+obs.detail)
            if jid in self.saved_details: sections.append('Godkjenningsgrunnlag (siste forhåndskontroll)\n'+self.saved_details[jid])
            if jid in self.histories: sections.append('Siste registrerte indekskjøringer\n'+self.histories[jid])
            self.details.setPlainText('\n\n'.join(sections))
        else:
            self.details.clear()

    def update_row(self,jid,operation,observation):
        i=self.by_id.get(jid)
        if i is not None:
            self.observations[jid,operation]=observation
            item=self.table.item(i,3 if operation==A270 else 4)
            item.setText(observation.label); item.setToolTip('Sist kontrollert (lokal tid): '+format_run_timestamp(observation.checked_at)+'\nLagret: '+observation.checked_at+'\n'+observation.detail)
            from .index_projection_v027_a55 import remember
            remember(self.window,self.jobs[i],operation,observation)
            if self.table.currentRow()==i: self.detail_for_row()

    def start_jobs(self):
        if not self.approved or self.worker: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window): return
        if not confirm(self,'Start / fortsett valgte indeksjobber?',f'{len(self.approved)} uttrekk. Metadata og dokumenttekst lagres bare i ordinær Work. Fullførte filer gjenbrukes. Se forhåndskontrollen for anslag. Ingen ny kontroll.'): return
        runtime=dict(self.window.api.settings)
        self.worker=Worker(self.approved,runtime,self); self.worker.advanced.connect(self.update_row); self.worker.message.connect(self.status.setText); self.worker.finished.connect(self.finished)
        self.table.setEnabled(False); self.refresh_btn.setEnabled(False); self.inspect_btn.setEnabled(False); self.start.setEnabled(False); self.stop.setEnabled(True); self.close_btn.setEnabled(False); self.worker.start()

    def pause(self):
        if self.worker: self.worker.requestInterruption(); self.stop.setEnabled(False); self.status.setText('Avbryter ved sikkert kontrollpunkt…')

    def finished(self):
        worker=self.worker; worker.wait(); self.worker=None; self.approved=(); self.table.setEnabled(True); self.refresh_btn.setEnabled(True); self.inspect_btn.setEnabled(True); self.stop.setEnabled(False); self.close_btn.setEnabled(True)
        for (jid,op),obs in tuple(self.observations.items()):
            if obs.label=='Pågår':
                self.update_row(jid,op,status_data.Observation('Ikke bekreftet – oppdater status',obs.detail,status_data.now()))
        self.histories.clear(); self.saved_details.clear(); self.detail_for_row()
        self.status.setText('Avsluttet. Oppdater status alle for verifisert dekning og siste historikk, eller velg ny forhåndskontroll.')
        refresh=getattr(self.window,'_a11_refresh_operation_history',None)
        if callable(refresh): refresh()
        if worker.error: QMessageBox.warning(self,'Indeksjobb',worker.error)
        worker.deleteLater()

    def reject(self):
        if self.worker: self.pause(); return
        super().reject()

    def closeEvent(self,event):
        if self.worker: self.pause(); event.ignore(); return
        super().closeEvent(event)
