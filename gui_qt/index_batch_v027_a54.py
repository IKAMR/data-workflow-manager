"""Shared index status and preparation dialog for both working modes."""
from PySide6.QtCore import Qt,QThread,Signal,QByteArray,Slot,QItemSelectionModel
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,
    QAbstractItemView,QPlainTextEdit,QSplitter,QMessageBox,QWidget,QComboBox)
from app import index_batch_v027_a54 as batch
from app import index_preflight_v027_a54 as preflight
from app.index_policy_v027_a54 import current
from app import index_status_v027_a55 as status_data
from app.index_execution_v027_a55 import A270,A280
from app.subjob_history_v018_a9 import format_run_timestamp
from .detail_viewer_v027_a48 import plain,settings
from .portable_insight_v027_a52 import _button,_run
from app.resource_survey_v027_a59 import scope, START_REVIEW, START_AUTO, START_DIRECT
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
        super().__init__(parent); self.approved=approved; self.runtime=runtime; self.value=None; self.error=''; self.mode=START_REVIEW
    def run(self):
        try:
            kwargs=dict(settings=self.runtime,cancelled=self.isInterruptionRequested,progress=self.message.emit,on_status=self.advanced.emit)
            if self.mode==START_REVIEW:self.value=batch.run_logged_batch(self.approved,**kwargs)
            else:self.value=batch.run_requested(self.approved,mode=self.mode,**kwargs)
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
        self.mode=QComboBox(self)
        for key,label in ((START_REVIEW,'Forhåndskontroll – gjennomgå før start'),
                          (START_AUTO,'Forhåndskontroll alle – start godkjente automatisk'),
                          (START_DIRECT,'Direkte – obligatorisk forhåndskontroll per jobb')):
            self.mode.addItem(label,key)
        self.mode.setCurrentIndex(max(0,self.mode.findData(settings().value('insight/a19/start_mode',START_REVIEW))))
        layout.addWidget(self.mode)
        row=QHBoxLayout(); self.refresh_btn=_button(self,row,'Oppdater status alle',self.refresh_all); self.inspect_btn=_button(self,row,'Forhåndskontroll valgte',self.inspect); self.start=_button(self,row,'Start / fortsett valgte',self.start_jobs); self.start.setEnabled(False)
        self.coverage_btn=_button(self,row,'Dokumentdekning…',self.coverage)
        self.stop=_button(self,row,'Avbryt – behold kontrollpunkt',self.pause); self.stop.setEnabled(False); row.addStretch(); self.close_btn=_button(self,row,'Lukk',self.reject); layout.addLayout(row)
        self.table.itemChanged.connect(self.changed); self.table.itemSelectionChanged.connect(self.detail_for_row)
        self.saved_details={}; self.observations={}; self.histories={}
        self.mode.currentIndexChanged.connect(self.mode_changed)
        self.start.setEnabled(self.has_selection())
        cache=getattr(window,'_a55_index_cache',{})
        for v in self.jobs:
            for op in (A270,A280):
                obs=cache.get((status_data.identity(v),op))
                if obs: self.update_row(v.job_id,op,obs,save=False)
        if self.jobs:
            self.table.setCurrentCell(0,0,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
            self.detail_for_row()

    def changed(self,item):
        if item.column() not in (1,2): return
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(self.has_selection()); self.status.setText('Valg endret – ny forhåndskontroll kreves før kjøring.')

    def has_selection(self):
        return any(self.table.item(i,j).checkState()==Qt.CheckState.Checked for i in range(len(self.jobs)) for j in (1,2))

    def mode_changed(self,*_):
        settings().setValue('insight/a19/start_mode',self.mode.currentData())
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(self.has_selection())
        self.status.setText('Startmodus endret – ny forhåndskontroll kreves.')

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
            if m or d:
                reason=''
                try: selection=_selection(self.window,v.job_id)
                except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                    reason=str(exc) or type(exc).__name__
                    if self.mode.currentData()==START_REVIEW:raise
                    from app.insight_preparation_v027_a52 import JobSelection
                    from pathlib import Path
                    # Never substitute a different Work or a current directory.
                    selection=JobSelection(Path(v.effective_work_operations or '__dwm_unavailable_work__'),v.job_id,v.job_uid,v.name)
                requests.append(batch.Request(selection,m,d,blocked_reason=reason))
        if not requests: raise ValueError('Velg minst én indeksjobb')
        return tuple(requests)

    def inspect(self):
        if self.worker: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        try: requests=self.requests()
        except (OSError,ValueError,RuntimeError,AttributeError) as exc: QMessageBox.warning(self,'Indeksvalg',str(exc)); return
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        value=_run(self,'Forhåndskontroll av valgte jobber',lambda c,p:batch.estimate_batch(requests,limits=self.basis.limits,cancelled=c,progress=p))
        if not self.valid_basis(): return
        if value is None:
            self.start.setEnabled(self.has_selection())
            return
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
        self.start.setEnabled(self.mode.currentData()!=START_REVIEW or not any(p.blocked for _,p in value)); self.status.setText('Forhåndskontroll ferdig. Se anslag og eventuelle sperrer før start.')

    def coverage(self):
        if self.worker or not self.valid_basis(): return
        from PySide6.QtWidgets import QInputDialog
        from .insight_preparation_v027_a52 import _selection,_idle
        if not _idle(self.window,self): return
        labels=('Markert rad / rader','Avkryssede A280-jobber','Hele jobblisten')
        choice,ok=QInputDialog.getItem(self,'Omfang for dekning','Velg jobbutvalg',labels,0,False)
        if not ok: return
        if choice==labels[0]:
            indices=[x.row() for x in self.table.selectionModel().selectedRows(0)]
        elif choice==labels[1]:
            indices=[i for i in range(len(self.jobs)) if self.table.item(i,2).checkState()==Qt.CheckState.Checked]
        else: indices=range(len(self.jobs))
        selected=[self.jobs[i] for i in indices]
        if not selected:
            QMessageBox.information(self,'Dokumentdekning','Velg minst én jobb.');return
        jobs=[]; errors=[]
        for v in selected:
            try: jobs.append(_selection(self.window,v.job_id))
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                errors.append((v.job_id,None,None,str(exc)))
        from .document_coverage_v030_a20 import show_batch
        show_batch(self,jobs,errors,limits=self.basis.limits)

    def refresh_all(self):
        if self.worker or not self.valid_basis(): return
        from .insight_preparation_v027_a52 import _idle,_selection
        if not _idle(self.window,self): return
        selections=[]; self.approved=(); self.saved_details.clear(); self.start.setEnabled(False)
        for v in self.jobs:
            try: selections.append(_selection(self.window,v.job_id))
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                for op in (A270,A280): self.update_row(v.job_id,op,status_data.Observation('Utilgjengelig',str(exc),status_data.now()))
        value=_run(self,'Kontroller indeksstatus for alle jobber',lambda c,p:status_data.inspect_all(selections,limits=self.basis.limits,cancelled=c,progress=p))
        if not self.valid_basis(): return
        if value is None:
            self.start.setEnabled(self.has_selection())
            return
        for jid,observations,history in value:
            self.histories[jid]=history
            for op,observation in observations.items(): self.update_row(jid,op,observation)
        self.start.setEnabled(self.has_selection()); self.detail_for_row(); self.status.setText('Status er sist kontrollert nå. Ny forhåndskontroll kreves før start.')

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
                if obs:
                    from app.index_observation_v030_a19 import display
                    from .index_projection_v027_a55 import current_key
                    sections.append(code+' · '+display(obs,current_key(self.window))+' · '+format_run_timestamp(obs.checked_at)+' (lokal tid)\n'+
                        'Rapport SHA-256: '+(obs.report_sha256 or 'ukjent')+'\nIndeksrevisjon: '+(obs.revision or 'ukjent')+'\n'+obs.detail)
            if jid in self.saved_details: sections.append('Godkjenningsgrunnlag (siste forhåndskontroll)\n'+self.saved_details[jid])
            if jid in self.histories: sections.append('Siste registrerte indekskjøringer\n'+self.histories[jid])
            self.details.setPlainText('\n\n'.join(sections))
        else:
            self.details.clear()

    def update_row(self,jid,operation,observation,save=True):
        i=self.by_id.get(jid)
        if i is not None:
            old=self.observations.get((jid,operation))
            if old and save and observation.report_sha256 and old.report_sha256:
                from dataclasses import replace
                changes=[]
                if observation.report_sha256!=old.report_sha256:changes.append('rapport')
                if observation.revision and old.revision and observation.revision!=old.revision:changes.append('indeksrevisjon')
                if observation.policy_key!=old.policy_key:changes.append('policy')
                if changes:
                    observation=replace(observation,detail='Endret siden forrige observasjon: '+', '.join(changes)+'\n'+observation.detail)
            self.observations[jid,operation]=observation
            item=self.table.item(i,3 if operation==A270 else 4)
            from app.index_observation_v030_a19 import display
            from .index_projection_v027_a55 import current_key
            item.setText(display(observation,current_key(self.window))); item.setToolTip('Sist kontrollert (lokal tid): '+format_run_timestamp(observation.checked_at)+'\nLagret: '+observation.checked_at+'\n'+observation.detail)
            from .index_projection_v027_a55 import remember
            if save:remember(self.window,self.jobs[i],operation,observation)
            selected=self.table.selectionModel().selectedRows(0)
            if len(selected)==1 and selected[0].row()==i: self.detail_for_row()

    def start_jobs(self):
        if self.worker or not self.valid_basis(): return
        mode=self.mode.currentData()
        if mode==START_REVIEW and not self.approved:
            self.inspect()
            return
        if mode==START_REVIEW and any(p.blocked for _,p in self.approved):return
        if mode==START_REVIEW:
            selected=self.approved
            description='Se forhåndskontrollen for anslag.'
        else:
            try:selected=self.requests()
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                QMessageBox.warning(self,'Indeksvalg',str(exc));return
            description=('Alle valgte jobber kontrolleres først.' if mode==START_AUTO else 'Hver jobb kontrolleres før start.')
            description+=' Sperrede jobber hoppes over; andre valgte jobber fortsetter. Ved feil stoppes neste indeksoperasjon for samme jobb.'
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        if not confirm(self,'Start / fortsett valgte indeksjobber?',f'{len(selected)} uttrekk. Metadata og dokumenttekst lagres bare i ordinær Work. Fullførte filer gjenbrukes. {description} Ingen ny kontroll.'): return
        if not self.valid_basis(): return
        worker=None
        self._cancel_requested=False;self._start_error=''
        try:
            from copy import deepcopy
            runtime=dict(self.window.api.settings)
            if 'noark5_document_index_limits' in runtime:
                runtime['noark5_document_index_limits']=deepcopy(runtime['noark5_document_index_limits'])
            worker=Worker(selected,runtime,self)
            worker.mode=mode
            self._expected=sum(int(r.metadata)+int(r.documents) for r in ((x[0] for x in selected) if mode==START_REVIEW else selected))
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
        self.mode.setEnabled(not running)
        self.coverage_btn.setEnabled(not running)
        self.start.setEnabled(not running and self.has_selection() and not any(p.blocked for _,p in self.approved))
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
            expected=getattr(self,'_expected',sum(int(r.metadata)+int(r.documents) for r,_ in approved))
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
