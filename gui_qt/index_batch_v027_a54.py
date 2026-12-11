"""Shared index status and preparation dialog for both working modes."""
from PySide6.QtCore import Qt,QThread,Signal,QByteArray,Slot,QItemSelectionModel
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
from app.resource_survey_v027_a59 import scope
from .index_windows_v030_a17 import active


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
        except Exception as exc: self.error=str(exc) or type(exc).__name__


class IndexBatchDialog(QDialog):
    def __init__(self,window,selected_ids=(),parent=None):
        super().__init__(parent or window); self.window=window; self.jobs=tuple(window.api.workspace().jobs); self.approved=(); self.worker=None; self._cancel_requested=False; self._start_error=''; self.basis=scope(window.api)
        self.setWindowTitle('Indeksstatus og klargjøring – valgfritt etterarbeid'); self.setSizeGripEnabled(True)
        from .window_layout_v030_a17 import fit_window, fit_table
        fit_window(self,'index_batch',width=1320,height=680)
        layout=QVBoxLayout(self); layout.addWidget(plain('Velg indeksjobb per uttrekk. Forhåndskontroll leser inventar og status, ikke dokumenttekst. Start krever uttrykkelig valg. Ferdige kontroller endres ikke.',self))
        self.table=QTableWidget(len(self.jobs),5,self); self.table.setHorizontalHeaderLabels(('Uttrekk','Velg A270','Velg A280','A270 metadata','A280 dokumentfulltekst'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0,245); self.table.setColumnWidth(1,90); self.table.setColumnWidth(2,90); self.table.setColumnWidth(3,245); self.table.horizontalHeader().setStretchLastSection(True)
        self.by_id={}; ids=set(selected_ids)
        for i,v in enumerate(self.jobs):
            self.by_id[v.job_id]=i; self.table.setItem(i,0,QTableWidgetItem(f'{v.job_id} · {v.name or v.job_id}'))
            for j in (1,2):
                item=QTableWidgetItem(); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsSelectable)
                item.setCheckState(Qt.CheckState.Checked if j==1 and v.job_id in ids else Qt.CheckState.Unchecked); self.table.setItem(i,j,item)
            for j in (3,4): self.table.setItem(i,j,QTableWidgetItem('Ikke undersøkt'))
        self.table.verticalHeader().hide()
        fit_table(self.table,'index_batch',flexible=0,compact=(1,2),limits={3:(220,450),4:(220,450)})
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
        if self.jobs:
            self.table.setCurrentCell(0,0,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
            self.detail_for_row()

    def changed(self,item):
        if item.column() not in (1,2): return
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(False); self.status.setText('Valg endret – kjør forhåndskontroll på nytt.')

    def valid_basis(self):
        try:
            valid = active(self.window) is self and scope(self.window.api)==self.basis
        except (OSError,ValueError,RuntimeError,AttributeError):
            valid = False
        if not valid:
            self.approved=()
            self.start.setEnabled(False)
            self.status.setText('Jobbliste, Source, Work, kjøreplan eller policy endret. Lukk og åpne indeksvinduet på nytt.')
        return valid

    def requests(self):
        if not self.valid_basis(): raise ValueError('Indeksgrunnlaget er endret.')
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
        if not _idle(self.window,self): return
        try: requests=self.requests()
        except (OSError,ValueError,RuntimeError,AttributeError) as exc: QMessageBox.warning(self,'Indeksvalg',str(exc)); return
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        value=_run(self,'Forhåndskontroll av valgte jobber',lambda c,p:batch.estimate_batch(requests,limits=current(),cancelled=c,progress=p))
        if value is None or not self.valid_basis(): return
        self.approved=value
        for r,p in value:
            jid=p.selection.job_id
            self.saved_details[jid]=preflight.format_estimate(p)
            for operation,enabled in ((A270,r.metadata),(A280,r.documents)):
                if enabled: self.update_row(jid,operation,status_data.observe(p,operation))
        if value and len(self.table.selectionModel().selectedRows(0)) != 1:
            i=self.by_id[value[0][1].selection.job_id]
            self.table.setCurrentCell(i,0,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
        self.detail_for_row()
        self.start.setEnabled(not any(p.blocked for _,p in value)); self.status.setText('Forhåndskontroll ferdig. Se anslag og eventuelle sperrer før start.')

    def refresh_all(self):
        if self.worker or not self.valid_basis(): return
        from .insight_preparation_v027_a52 import _idle,_selection
        if not _idle(self.window,self): return
        selections=[]; self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        for v in self.jobs:
            try: selections.append(_selection(self.window,v.job_id))
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                for op in (A270,A280): self.update_row(v.job_id,op,status_data.Observation('Utilgjengelig',str(exc),status_data.now()))
        value=_run(self,'Kontroller indeksstatus for alle jobber',lambda c,p:status_data.inspect_all(selections,limits=current(),cancelled=c,progress=p))
        if value is None or not self.valid_basis(): return
        for jid,observations,history in value:
            self.histories[jid]=history
            for op,observation in observations.items(): self.update_row(jid,op,observation)
        self.detail_for_row(); self.status.setText('Status er sist kontrollert nå. Ny forhåndskontroll kreves før start.')

    def detail_for_row(self):
        selected=self.table.selectionModel().selectedRows(0)
        # The current cell can survive a cleared selection. Only an explicit
        # single-row selection may determine the displayed job's evidence.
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
            selected=self.table.selectionModel().selectedRows(0)
            if len(selected)==1 and selected[0].row()==i: self.detail_for_row()

    def start_jobs(self):
        if not self.approved or self.worker or not self.valid_basis(): return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        if not confirm(self,'Start / fortsett valgte indeksjobber?',f'{len(self.approved)} uttrekk. Metadata og dokumenttekst lagres bare i ordinær Work. Fullførte filer gjenbrukes. Se forhåndskontrollen for anslag. Ingen ny kontroll.'): return
        if not self.valid_basis(): return
        worker=None
        self._cancel_requested=False;self._start_error=''
        try:
            runtime=dict(self.window.api.settings)
            worker=Worker(self.approved,runtime,self)
            worker.advanced.connect(self.update_row, Qt.ConnectionType.QueuedConnection)
            worker.message.connect(self.status.setText, Qt.ConnectionType.QueuedConnection)
            # QDialog.finished(int) is a native signal. Never use that name
            # for a callback receiving QThread.finished().
            worker.finished.connect(self.on_worker_finished, Qt.ConnectionType.QueuedConnection)
            self.worker=worker
            self._set_running(True)
            self.status.setText('Starter valgte indeksjobber…')
            worker.start()
        except Exception as exc:
            # If an exceptional start actually launched a thread, retain its
            # ownership and await a safe checkpoint instead of deleting it.
            reason=str(exc) or type(exc).__name__
            if worker is not None and worker.isRunning():
                self._start_error=reason
                worker.requestInterruption()
                self.status.setText('Oppstartsfeil – avventer sikkert kontrollpunkt: '+reason)
                self.stop.setEnabled(False)
            else:
                self.worker=None
                if worker is not None: worker.deleteLater()
                self._set_running(False)
                self.status.setText('Kunne ikke starte indeksjobb: '+reason)
            QMessageBox.warning(self,'Indeksjobb – oppstartsfeil',reason)

    def _set_running(self,running):
        self.table.setEnabled(not running)
        self.refresh_btn.setEnabled(not running)
        self.inspect_btn.setEnabled(not running)
        self.start.setEnabled(not running and bool(self.approved) and not any(p.blocked for _,p in self.approved))
        self.stop.setEnabled(running)
        self.close_btn.setEnabled(not running)

    def pause(self):
        if self.worker is not None and self.worker.isRunning():
            self._cancel_requested=True
            self.worker.requestInterruption()
            self.stop.setEnabled(False)
            self.status.setText('Avbryter ved sikkert kontrollpunkt…')

    @Slot()
    def on_worker_finished(self):
        worker=self.worker
        if worker is None or self.sender() is not worker:return
        worker.wait()
        self.worker=None
        approved=self.approved
        self.approved=()
        self._set_running(False)
        try:
            for (jid,op),obs in tuple(self.observations.items()):
                if obs.label=='Pågår':
                    self.update_row(jid,op,status_data.Observation('Ikke bekreftet – oppdater status',obs.detail,status_data.now()))
            self.histories.clear()
            # Keep the previous preflight details, labelled as historical,
            # until an explicit refresh/selection change replaces them.
            self.detail_for_row()
            expected=sum(int(r.metadata)+int(r.documents) for r,_ in approved)
            values=worker.value or ()
            complete=sum(bool(ok) for _,_,ok in values)
            summary=f'{complete} av {expected} valgte indeksoperasjoner rapportert fullført.'
            if self._start_error or worker.error:
                message='Indeksarbeider feilet: '+(self._start_error or worker.error)
            elif self._cancel_requested:
                message='Avbrutt – beholdte kontrollpunkter må verifiseres. '+summary
            elif complete!=expected or not expected:
                message='Indekskjøring avsluttet med ufullstendig resultat. '+summary
            else:
                message='Indekskjøring avsluttet. '+summary
            self.status.setText(message+' Oppdater status alle for verifisert dekning og historikk.')
            refresh=getattr(self.window,'_a11_refresh_operation_history',None)
            if callable(refresh): refresh()
            if worker.error: QMessageBox.warning(self,'Indeksjobb',worker.error)
        finally:
            worker.deleteLater()

    def reject(self):
        if self.worker: self.pause(); return
        super().reject()

    def closeEvent(self,event):
        if self.worker: self.pause(); event.ignore(); return
        super().closeEvent(event)
