"""Shared index status and preparation dialog for both working modes."""
from PySide6.QtCore import Qt,QThread,Signal,QByteArray,Slot,QItemSelectionModel,QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,
    QAbstractItemView,QPlainTextEdit,QSplitter,QMessageBox,QWidget,QComboBox,QPushButton)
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
from app.index_session_v030_a31 import changes as binding_changes
from app.index_workflow_status_v030_a30 import index_states
from .index_activity_v030_a32 import ActivityPanel
from app.index_activity_v030_a32 import emit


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


class StatusWorker(QThread):
    message=Signal(str)
    def __init__(self,selections,limits,workflow,parent):
        super().__init__(parent)
        self.selections=tuple(selections); self.limits=limits; self.workflow=workflow
        self.value=None; self.error=''

    def run(self):
        try:
            self.value=status_data.inspect_all(self.selections,limits=self.limits,workflow=self.workflow,
                cancelled=self.isInterruptionRequested,progress=self.message.emit)
        except Exception as exc:
            self.error=str(exc) or type(exc).__name__


class PreflightWorker(QThread):
    message=Signal(str)
    def __init__(self,requests,limits,parent):
        super().__init__(parent)
        self.requests=requests; self.limits=limits; self.value=None; self.details={}; self.error=''

    def run(self):
        try:
            self.value=batch.estimate_batch(self.requests,limits=self.limits,
                cancelled=self.isInterruptionRequested,progress=self.message.emit)
            emit(self.message.emit,'format')
            from app.portable_insight_v027_a52 import _check
            for _,p in self.value:
                _check(self.isInterruptionRequested)
                self.details[p.selection.job_id]=preflight.format_estimate(p,cancelled=self.isInterruptionRequested,progress=self.message.emit)
            _check(self.isInterruptionRequested)
        except Exception as exc: self.error=str(exc) or type(exc).__name__


class IndexBatchDialog(QDialog):
    def __init__(self,window,selected_ids=(),parent=None):
        super().__init__(parent or window); self.window=window; self.jobs=tuple(window.api.workspace().jobs); self.approved=(); self.worker=None; self._cancel_requested=False; self._start_error=''; self.basis=scope(window.api); self._status_read=False; self._close_pending=False; self._preflight_read=False; self._preflight_failed=False
        self.setWindowTitle('Indeksstatus og klargjøring – valgfritt etterarbeid'); self.setSizeGripEnabled(True)
        from .window_layout_v030_a17 import fit_window, fit_table
        fit_window(self,'index_batch',width=1450,height=850)
        layout=QVBoxLayout(self); layout.addWidget(plain('Radvalg viser detaljer. Kryss bare av for ønsket etterarbeid. Historisk status er ikke nyverifisert; oppdater status for full kontroll.',self))
        self.activity=ActivityPanel(self); layout.addWidget(self.activity)
        self.table=QTableWidget(len(self.jobs),5,self); self.table.setHorizontalHeaderLabels(('Uttrekk','Velg A270','Velg A280','A270 Metadatasøk','A280 Dokumentfulltekst'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setColumnWidth(0,245); self.table.setColumnWidth(1,90); self.table.setColumnWidth(2,90); self.table.setColumnWidth(3,245); self.table.horizontalHeader().setStretchLastSection(True)
        self.by_id={}; ids=set(selected_ids)
        for i,v in enumerate(self.jobs):
            self.by_id[v.job_id]=i; self.table.setItem(i,0,QTableWidgetItem(f'{v.job_id} · {v.name or v.job_id}'))
            for j in (1,2):
                item=QTableWidgetItem(); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsSelectable)
                item.setCheckState(Qt.CheckState.Unchecked); self.table.setItem(i,j,item)
            for j in (3,4): self.table.setItem(i,j,QTableWidgetItem('Ikke undersøkt'))
        self.table.verticalHeader().hide()
        fit_table(self.table,'index_batch',flexible=0,compact=(1,2),limits={3:(220,450),4:(220,450)})
        self.split=QSplitter(Qt.Orientation.Vertical,self); self.split.setChildrenCollapsible(False); self.split.addWidget(self.table)
        from .index_summary_v031_a33 import SummaryPanel
        detail_page=QWidget(self); detail_layout=QVBoxLayout(detail_page)
        detail_layout.setContentsMargins(0,0,0,0)
        self.summary_panel=SummaryPanel(detail_page,self.coverage_errors); detail_layout.addWidget(self.summary_panel,2)
        self.details_toggle=QPushButton('Tekniske detaljer og kjørehistorikk',detail_page)
        self.details_toggle.setCheckable(True); self.details_toggle.setAutoDefault(False)
        detail_layout.addWidget(self.details_toggle)
        self.details=QPlainTextEdit(detail_page); self.details.setReadOnly(True); self.details.hide()
        self.details_toggle.toggled.connect(self.details.setVisible); detail_layout.addWidget(self.details,2)
        self.split.addWidget(detail_page); self.split.setSizes([180,480]); layout.addWidget(self.split,1)
        state=settings().value('insight/a54/batch_split')
        if isinstance(state,QByteArray): self.split.restoreState(state)
        self.split.splitterMoved.connect(lambda *_:settings().setValue('insight/a54/batch_split',self.split.saveState()))
        self.status=plain('Indeksstatus ikke undersøkt. Ingen etterarbeid valgt.',self); layout.addWidget(self.status)
        self.mode=QComboBox(self)
        for key,label in ((START_REVIEW,'Forhåndskontroll – gjennomgå før start'),
                          (START_AUTO,'Forhåndskontroll alle – start godkjente automatisk'),
                          (START_DIRECT,'Direkte – obligatorisk forhåndskontroll per jobb')):
            self.mode.addItem(label,key)
        self.mode.setCurrentIndex(max(0,self.mode.findData(settings().value('insight/a19/start_mode',START_REVIEW))))
        layout.addWidget(self.mode)
        row=QHBoxLayout(); self.refresh_btn=_button(self,row,'Oppdater status alle',self.refresh_all); self.inspect_btn=_button(self,row,'Forhåndskontroll valgte',self.inspect); self.start=_button(self,row,'Start / fortsett valgte',self.start_jobs); self.start.setEnabled(False)
        self.coverage_btn=_button(self,row,'Dokumentdekning…',self.coverage)
        self.insight_btn=_button(self,row,'Åpne Innsyn',self.open_insight)
        layout.addLayout(row)
        row=QHBoxLayout()
        self.diagnostic_btn=_button(self,row,'Indekskvitteringer…',self.diagnostics)
        self.session_btn=_button(self,row,'Eksporter øktdiagnostikk…',self.session_diagnostics)
        self.app_log_btn=_button(self,row,'Applogg',self.open_app_log)
        self.diagnostic_btn.setToolTip('Les historiske A270-kvitteringer. Ved aktiv indeksarbeider vises hvorfor lesing er sperret.')
        self.stop=_button(self,row,'Avbryt – behold kontrollpunkt',self.pause); self.stop.setEnabled(False); row.addStretch(); self.close_btn=_button(self,row,'Lukk',self.reject); layout.addLayout(row)
        self.table.itemChanged.connect(self.changed); self.table.itemSelectionChanged.connect(self.detail_for_row)
        self.saved_details={}; self.observations={}; self.histories={}
        self.mode.currentIndexChanged.connect(self.mode_changed)
        self.start.setEnabled(self.has_selection())
        cache=getattr(window,'_a55_index_cache',{})
        cached_history=getattr(window,'_a32_index_histories',{})
        for v in self.jobs:
            old=cached_history.get(status_data.identity(v))
            if old: self.histories[v.job_id]='Tidligere lest historikk (ikke oppdatert nå)\n'+old
            for op in (A270,A280):
                obs=cache.get((status_data.identity(v),op))
                if obs:
                    from dataclasses import replace
                    self.update_row(v.job_id,op,replace(obs,historical=True),save=False)
        if self.jobs:
            self.table.setCurrentCell(next((i for i,v in enumerate(self.jobs) if v.job_id in ids),0),0,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
            self.detail_for_row()

    def changed(self,item):
        if item.column() not in (1,2) or self.worker: return
        self._preflight_failed=False
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(self.has_selection()); self.status.setText('Valg endret – ny forhåndskontroll kreves før kjøring.'); self.detail_for_row()

    def has_selection(self):
        return any(self.table.item(i,j).checkState()==Qt.CheckState.Checked for i in range(len(self.jobs)) for j in (1,2))

    def mode_changed(self,*_):
        if self.worker: return
        self._preflight_failed=False
        settings().setValue('insight/a19/start_mode',self.mode.currentData())
        self.approved=(); self.saved_details.clear(); self.start.setEnabled(self.has_selection())
        self.status.setText('Startmodus endret – ny forhåndskontroll kreves.'); self.detail_for_row()

    def valid_basis(self):
        try:
            if active(self.window) is not self:
                reasons=('indeksvinduet er ikke aktivt',)
            else:
                reasons=binding_changes(self.basis,scope(self.window.api),writing=True)
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            reasons=(str(exc) or 'grunnlaget kunne ikke leses',)
        if reasons:
            self.approved=()
            self.start.setEnabled(False)
            self.status.setText('Kjøring sperret – endret grunnlag: '+', '.join(reasons)+'. Oppdater status og velg etterarbeid på nytt.')
        return not reasons

    def _refresh_binding(self):
        """Snapshot current rows, discarding approval on a real binding change."""
        latest=scope(self.window.api)
        reasons=binding_changes(self.basis,latest,writing=True)
        views=tuple(self.window.api.workspace().jobs)
        old_ids=[(v.job_id,v.job_uid) for v in self.jobs]
        new_ids=[(v.job_id,v.job_uid) for v in views]
        if reasons or old_ids!=new_ids:
            selected=self.table.selectionModel().selectedRows(0)
            uid=self.jobs[selected[0].row()].job_uid if len(selected)==1 else None
            self.observations.clear(); self.histories.clear(); self.details.clear()
            self.table.blockSignals(True)
            try:
                self.jobs=views
                self.table.clearContents(); self.table.setRowCount(len(views)); self.by_id={}
                for i,v in enumerate(views):
                    self.by_id[v.job_id]=i
                    self.table.setItem(i,0,QTableWidgetItem(f'{v.job_id} · {v.name or v.job_id}'))
                    for j in (1,2):
                        item=QTableWidgetItem()
                        item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsSelectable)
                        item.setCheckState(Qt.CheckState.Unchecked); self.table.setItem(i,j,item)
                    for j in (3,4): self.table.setItem(i,j,QTableWidgetItem('Ikke undersøkt'))
                if views:
                    self.table.setCurrentCell(next((i for i,v in enumerate(views) if v.job_uid==uid),0),0,
                        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
            finally:
                self.table.blockSignals(False)
        else:
            self.jobs=views
            for i,v in enumerate(views):
                item=self.table.item(i,0)
                label=f'{v.job_id} · {v.name or v.job_id}'
                if item.text()!=label: item.setText(label)
        self.basis=latest
        return reasons

    def _selection_snapshot(self,v):
        # Snapshot GUI-owned data only; no network path resolution here.
        from dataclasses import replace
        from app.insight_preparation_v027_a52 import selection_from_view
        if v.job_id in getattr(self.window.api,'_unavailable_work_ids',()):
            raise ValueError('Valgt Work er frakoblet')
        selected=selection_from_view(v)
        refs=getattr(self.window.api,'_work_references',{})
        if refs:
            ref=refs.get(v.job_id)
            if ref is None: raise ValueError('Work-identiteten stemmer ikke med valgt jobb')
            selected=replace(selected,work_reference=str(ref))
        return selected

    def requests(self):
        if not self.valid_basis(): raise ValueError('Indeksgrunnlaget er endret.')
        requests=[]
        for i,v in enumerate(self.jobs):
            m,d=(self.table.item(i,j).checkState()==Qt.CheckState.Checked for j in (1,2))
            if m or d:
                reason=''
                try: selection=self._selection_snapshot(v)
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

    def initial_status(self):
        # Never promote a persisted or in-memory observation to current proof.
        states={t.job_id:index_states(t) for t in self.basis.targets}
        for i,v in enumerate(self.jobs):
            offline=v.job_id in getattr(self.window.api,'_unavailable_work_ids',()) or str(getattr(v,'status','')).startswith('Frakoblet')
            for op,col in ((A270,3),(A280,4)):
                item=self.table.item(i,col)
                if offline:
                    self.observations.pop((v.job_id,op),None)
                    from PySide6.QtGui import QBrush
                    item.setForeground(QBrush(self.table.palette().text().color()))
                    item.setText('Work frakoblet – ikke verifisert'); item.setToolTip('Work frakoblet; verifisering ikke utført.')
                elif (v.job_id,op) not in self.observations:
                    state=states.get(v.job_id,{}).get(op,'Ukjent')
                    item.setText('Ikke undersøkt · '+state)
                    item.setToolTip('Ingen lagret verifisert observasjon for denne jobb-/Work-identiteten. Kjøremarkør er historisk.')
        self.detail_for_row()
        self.status.setText('Viser lagret historisk status. Oppdater status alle for full verifisering.')

    def inspect(self):
        if self.worker: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        self.activity.begin('preflight')
        try: requests=self.requests()
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            self.approved=(); self._preflight_failed=True; self.start.setEnabled(False)
            self.activity.finish('blocked'); self.status.setText('Forhåndskontroll sperret: '+str(exc)); return
        self.approved=(); self.saved_details.clear(); self._preflight_failed=False
        self._cancel_requested=False; self._close_pending=False; self._preflight_read=True
        worker=PreflightWorker(requests,self.basis.limits,self)
        self.worker=worker
        worker.message.connect(self.status_message,Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(self.on_preflight_finished,Qt.ConnectionType.QueuedConnection)
        self._set_running(True)
        self.status.setText('Forhåndskontroll pågår – ingen indeks bygges.')
        self.detail_for_row()
        try: worker.start()
        except Exception as exc:
            worker.error=str(exc) or type(exc).__name__
            if worker.isRunning():
                self.pause()
            else:
                self._finish_preflight(worker)

    @Slot()
    def on_preflight_finished(self):
        worker=self.worker
        if worker is not None and self.sender() is worker and self._preflight_read:
            self._finish_preflight(worker)

    def _finish_preflight(self,worker):
        if self.worker is not worker: return
        if not worker.wait(0):
            QTimer.singleShot(25,self,lambda: self._finish_preflight(worker)); return
        self.worker=None; self._preflight_read=False
        try:
            if self._cancel_requested or worker.error:
                self._preflight_failed=True
                self.activity.finish('cancelled' if self._cancel_requested else 'failed')
                self.status.setText('Forhåndskontroll avbrutt. Ingen godkjenning.' if self._cancel_requested else
                                    'Forhåndskontroll feilet: '+worker.error)
            elif not self.valid_basis():
                self._preflight_failed=True; self.activity.finish('blocked')
            else:
                self.approved=worker.value or ()
                self.saved_details.update(worker.details)
                self.details_toggle.setChecked(True)
                self._preflight_failed=not self.approved or any(p.blocked for _,p in self.approved)
                self.activity.finish('blocked' if self._preflight_failed else 'finished')
                if self.approved and len(self.table.selectionModel().selectedRows(0))!=1:
                    i=self.by_id[self.approved[0][1].selection.job_id]
                    self.table.setCurrentCell(i,0,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
                self.status.setText('Forhåndskontroll ferdig. Se anslag og eventuelle sperrer før start.')
            self.detail_for_row()
        finally:
            self._set_running(False)
            worker.deleteLater()
            if self._close_pending: super().reject()

    def open_insight(self):
        if self.worker or not self.valid_basis(): return
        selected=self.table.selectionModel().selectedRows(0)
        if len(selected)!=1:
            QMessageBox.information(self,'Innsyn','Velg én rad.'); return
        from .insight_preparation_v027_a52 import _selection,_idle
        from app import insight_preparation_v027_a52 as prep
        from .portable_insight_v027_a52 import AccessDialog
        from .index_windows_v030_a17 import open_dialog
        if not _idle(self.window,self): return
        try: selection=self._selection_snapshot(self.jobs[selected[0].row()])
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            QMessageBox.warning(self,'Innsyn',str(exc)); return
        result=_run(self,'Verifiserer grunnlag for Innsyn',lambda c,p:prep.prepare_job(selection,cancelled=c,progress=p))
        if result is None: return
        if result.context is None:
            QMessageBox.information(self,'Innsyn',result.message); return
        if result.context.source is None:
            QMessageBox.information(self,'Historisk innsyn',result.message+'\nDokumenttilgang er ikke verifisert.')
        open_dialog(AccessDialog(result.context,self,live_selection=selection))

    def session_diagnostics(self):
        if not self.activity.records:
            QMessageBox.information(self,'Øktdiagnostikk','Ingen indeksoperasjon i denne økten.'); return
        from PySide6.QtWidgets import QFileDialog
        from app.index_session_v030_a31 import export_diagnostic
        path,_=QFileDialog.getSaveFileName(self,'Lagre øktdiagnostikk','DWM-indeksokt.json','JSON (*.json)')
        if not path: return
        try:
            export_diagnostic(path,self.activity.payload(),self.basis.targets)
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            QMessageBox.warning(self,'Øktdiagnostikk',str(exc))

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

    def coverage_errors(self):
        if self.worker or not self.valid_basis(): return
        selected=self.table.selectionModel().selectedRows(0)
        if len(selected)!=1: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        try: selection=self._selection_snapshot(self.jobs[selected[0].row()])
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            QMessageBox.warning(self,'Dokumentdekning',str(exc)); return
        from app.document_coverage_v030_a20 import inspect_jobs
        rows=_run(self,'Undersøk dokumentdekning',lambda c,p:inspect_jobs((selection,),limits=self.basis.limits,cancelled=c,progress=p))
        if not rows: return
        _,plan,stat,error=rows[0]
        if plan is None or error:
            QMessageBox.warning(self,'Dokumentdekning',error or 'Ingen verifisert dokumentindeks'); return
        from .document_index_v027_a53 import CoverageDialog
        from .index_windows_v030_a17 import open_dialog
        open_dialog(CoverageDialog(plan,self,read_only=True,initial_filter='error'))

    def open_app_log(self):
        from .context_log_v030_a18 import open_app_log
        open_app_log(self.window,self.window.api,parent=self,operation_id='INDEX_RECEIPTS',
                     run_id=getattr(self,'_receipt_run_id',''))

    @Slot()
    def diagnostics(self):
        # Make each click observable, including lazy-import errors and gates.
        # Do not invalidate existing approved A280 requests for a read.
        self.status.setText('Åpner indekskvitteringer…')
        title='Indekskvitteringer'
        journal=getattr(self.window,'_a18_diagnostic',None)
        try:
            from app.index_receipt_feedback_v030_a34 import ReceiptTrace, exception_fields, describe_error, exception_details
        except Exception as exc:
            message='Kunne ikke laste kvitteringsdiagnostikk: '+type(exc).__name__
            try:
                logged=journal is not None and journal.record('index_receipts.import_error',status='error',
                    operation_id='INDEX_RECEIPTS',message=message)
            except Exception:
                logged=False
            if not logged: message+=' Lokal applogg kunne ikke skrives.'
            self.status.setText(message)
            QMessageBox.warning(self,title,message+'\n'+str(exc)[:500]); return
        trace=ReceiptTrace(journal)
        self._receipt_run_id=trace.run_id
        trace.event('clicked','started','Knappen ble trykket')
        try:
            trace.phase='guard'
            if self.worker is not None:
                self.status.setText(trace.finish('blocked','Indekskvitteringer er sperret mens indeksarbeideren kjører. Avvent avslutning.'))
                return
            from .insight_preparation_v027_a52 import _idle
            if not _idle(self.window,self):
                self.status.setText(trace.finish('blocked','Indekskvitteringer er sperret av pågående operasjon eller et åpent undervindu.'))
                return
            selected=self.table.selectionModel().selectedRows(0)
            if len(selected)!=1:
                message=trace.finish('blocked','Marker nøyaktig én jobbrad for indekskvitteringer.')
                self.status.setText(message)
                QMessageBox.information(self,title,message)
                return
            trace.phase='selection'
            selection=self._selection_snapshot(self.jobs[selected[0].row()])
            trace.bind(selection)
            trace.event('selected','started','Valgt registrert jobb; ingen Source-kontroll')
            trace.phase='import'
            from .index_receipts_v030_a33 import read_dialog
            trace.phase='reader_dialog'
            self.status.setText('Starter isolert kvitteringsleser…')
            history,error=read_dialog(self,selection,trace=trace)
            if error:
                message=trace.finish('error',error)
                self.status.setText(message)
                QMessageBox.warning(self,title,message+'\nForsøks-ID: '+trace.run_id+'\nSe Applogg for detaljer.')
                return
            if history is None:
                self.status.setText(trace.finish('cancelled','Lesing av indekskvitteringer avbrutt.'))
                return
            trace.phase='history'
            self._receipt_history_dialog(history,trace)
        except Exception as exc:
            technical=describe_error(exception_fields(exc))
            details=exception_details(exc,local_message=trace.phase=='reader_dialog' and isinstance(exc,TypeError))
            message=trace.finish('error','Feil i fase '+trace.phase+': '+technical+'.',diagnostics=details)
            self.status.setText(message)
            QMessageBox.warning(self,title,message+'\n'+details['exceptions'][0]['message']+
                                '\nForsøks-ID: '+trace.run_id+'\nSe Applogg for detaljer.')

    def _receipt_history_dialog(self,history,trace):
        from PySide6.QtWidgets import QInputDialog,QFileDialog
        from app.index_session_v030_a31 import export_diagnostic
        receipts=history['receipts']
        counts=history['issues']
        reasons=' · '.join(f'{counts.get(k,0)} {label}' for k,label in (
            ('invalid','uleselige/ugyldige'),('legacy','uten a30-diagnostikk'),
            ('other_operation','andre indeksoperasjoner'),('foreign','annen jobb'),
            ('other_revision','annen rapportrevisjon')) if counts.get(k,0))
        trace.event('history_read','finished',f'Historiske kvitteringer: {len(receipts)}. {reasons}')
        if not receipts:
            message=('Ingen mappe for lagrede indekskvitteringer i valgt Work.' if history['folder_missing']
                     else 'Ingen lesbar A270-kvittering med a30-diagnostikk for valgt jobb.')
            message=trace.finish('finished',message+('\n'+reasons if reasons else ''))
            self.status.setText(message)
            QMessageBox.information(self,'Indekskvitteringer',message+'\nIngen ny indeks ble startet.');return
        self.status.setText(trace.notice(f'{len(receipts)} historiske A270-kvitteringer lest. Velg kvittering.'))
        trace.phase='choose_receipt'
        labels=[f'{stamp or "Ukjent tidspunkt"} · {name}' for stamp,name,_,_ in receipts]
        label,ok=QInputDialog.getItem(self,'Historiske A270-kvitteringer',
            'Velg lagret kjøring (ikke nyverifisert status). '+reasons,labels,0,False)
        if not ok:
            self.status.setText(trace.finish('finished','Historiske indekskvitteringer lest; visning lukket.')); return
        _,_,payload,report=receipts[labels.index(label)]
        trace.phase='preview'
        preview=QDialog(self); preview.setWindowTitle('Lokal teknisk diagnostikk – forhåndsvisning')
        layout=QVBoxLayout(preview)
        layout.addWidget(plain('Historisk kvittering – ikke nyverifisert status. Rapport SHA-256 i lagret kvittering: '+(report or 'ikke oppgitt')+'. Kun tillatte tekniske felt eksporteres. Ingen automatisk oversending. Velg lagringssted utenfor Source og Work.',preview))
        editor=QPlainTextEdit(preview);editor.setReadOnly(True);editor.setPlainText(payload);layout.addWidget(editor)
        row=QHBoxLayout();_button(preview,row,'Lagre som…',preview.accept);_button(preview,row,'Avbryt',preview.reject);layout.addLayout(row)
        from .window_layout_v030_a17 import fit_window
        from .index_windows_v030_a17 import open_dialog
        fit_window(preview,'index_diagnostics',width=760,height=520)
        if open_dialog(preview)!=QDialog.DialogCode.Accepted:
            self.status.setText(trace.finish('finished','Historisk kvittering vist; ingen eksport.')); return
        trace.phase='export'
        path,_=QFileDialog.getSaveFileName(self,'Lagre teknisk diagnostikk','DWM-indeksdiagnostikk.json','JSON (*.json)')
        if not path:
            self.status.setText(trace.finish('finished','Historisk kvittering vist; eksport avbrutt.')); return
        export_diagnostic(path,payload,scope(self.window.api).targets)
        message=trace.finish('finished','Lokal JSON-fil lagret.')
        self.status.setText(message)
        QMessageBox.information(self,'Indekskvitteringer',message)

    def refresh_all(self):
        if self.worker or active(self.window) is not self: return
        from .insight_preparation_v027_a52 import _idle
        if not _idle(self.window,self): return
        self.approved=(); self.saved_details.clear(); self._preflight_failed=False
        try:
            reasons=self._refresh_binding()
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            self.status.setText('Kan ikke lese aktuelt grunnlag: '+str(exc)); self.start.setEnabled(False); return
        from dataclasses import replace
        for (jid,op),obs in tuple(self.observations.items()):
            self.update_row(jid,op,replace(obs,historical=True),save=False)
        selections=[]; self.histories.clear(); self.start.setEnabled(False)
        for v in self.jobs:
            try: selections.append(self._selection_snapshot(v))
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                for op in (A270,A280): self.update_row(v.job_id,op,status_data.Observation('Utilgjengelig',str(exc),status_data.now()))
        self._status_read=True; self._close_pending=False; self._cancel_requested=False
        workflow={t.job_id:index_states(t) for t in self.basis.targets}
        worker=StatusWorker(selections,self.basis.limits,workflow,self)
        self.worker=worker
        worker.message.connect(self.status_message,Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(self.on_status_finished,Qt.ConnectionType.QueuedConnection)
        self.activity.begin('status')
        self._set_running(True)
        for selection in selections:
            i=self.by_id[selection.job_id]
            for j in (3,4):
                item=self.table.item(i,j); item.setText('Undersøker… · '+item.text())
        self.status.setText(('Grunnlag oppdatert ('+', '.join(reasons)+'). ' if reasons else '')+
                          'Leser indeksstatus – ingen ny kjøring…')
        try: worker.start()
        except Exception as exc:
            if worker.isRunning():
                worker.error=str(exc) or type(exc).__name__
                self.pause(); self.status.setText('Oppstartsfeil – avventer sikker avslutning: '+str(exc))
            else:
                self.worker=None; self._status_read=False; self.activity.finish('failed'); worker.deleteLater(); self._set_running(False)
                self.status.setText('Status kunne ikke startes: '+str(exc))

    @Slot(str)
    def status_message(self,message):
        if self.sender() is self.worker:
            self.activity.update_message(message)

    @Slot()
    def on_status_finished(self):
        worker=self.worker
        if worker is None or self.sender() is not worker or not self._status_read: return
        self._finish_status(worker)

    def _finish_status(self,worker):
        if self.worker is not worker: return
        if not worker.wait(0):
            QTimer.singleShot(25,self,lambda:self._finish_status(worker)); return
        self.worker=None; self._status_read=False
        try:
            self._set_running(False)
            for i in range(len(self.jobs)):
                for j in (3,4):
                    item=self.table.item(i,j); label=item.text()
                    if label.startswith('Undersøker… · '): item.setText(label[len('Undersøker… · '):])
            if self._close_pending:
                self.activity.finish('cancelled' if self._cancel_requested else 'failed' if worker.error else 'finished')
                super().reject()
                return
            if self._cancel_requested:
                self.activity.finish('cancelled')
                self.status.setText('Statuskontroll avbrutt. Tidligere observasjoner er ikke nyverifisert.')
                return
            if worker.error:
                self.activity.finish('failed')
                self.status.setText('Statuskontroll feilet: '+worker.error)
                return
            try:
                latest=scope(self.window.api)
                reasons=binding_changes(self.basis,latest)
            except (OSError,ValueError,RuntimeError,AttributeError) as exc:
                reasons=(str(exc) or 'grunnlaget kunne ikke leses',)
            if reasons:
                self.activity.finish('blocked')
                self.status.setText('Resultat ikke tatt i bruk – endret grunnlag: '+', '.join(reasons)+'. Oppdater status alle.')
                self.start.setEnabled(False)
                return
            self.basis=latest
            if not hasattr(self.window,'_a32_index_histories'): self.window._a32_index_histories={}
            for jid,observations,history in worker.value or ():
                self.histories[jid]=history
                if jid in self.by_id:
                    self.window._a32_index_histories[status_data.identity(self.jobs[self.by_id[jid]])]=history
                for op,observation in observations.items(): self.update_row(jid,op,observation)
            self.detail_for_row()
            self.activity.finish('finished'); self.activity.hide()
            self.status.setText('Statuskontroll ferdig – '+format_run_timestamp(status_data.now())+'. Ingen ny indeks bygget.')
        finally:
            worker.deleteLater()

    def detail_for_row(self):
        selected=self.table.selectionModel().selectedRows(0)
        # The current cell can survive a cleared selection. Only an explicit
        # single-row selection may determine the displayed job's evidence.
        i=selected[0].row() if len(selected)==1 else -1
        if 0<=i<len(self.jobs):
            jid=self.jobs[i].job_id
            sections=['Markert jobb: '+jid]
            for op,code in ((A270,'A270 Metadatasøk'),(A280,'A280 Dokumentfulltekst')):
                obs=self.observations.get((jid,op))
                if obs:
                    from app.index_observation_v030_a19 import display
                    from .index_projection_v027_a55 import current_key
                    sections.append(code+' · '+display(obs,current_key(self.window))+' · '+format_run_timestamp(obs.checked_at)+' (lokal tid)\n'+
                        'Rapport SHA-256: '+(obs.report_sha256 or 'ukjent')+'\nIndeksrevisjon: '+(obs.revision or 'ukjent')+'\n'+obs.detail)
            if jid in self.saved_details: sections.append('Godkjenningsgrunnlag (siste forhåndskontroll)\n'+self.saved_details[jid])
            if jid in self.histories: sections.append('Siste registrerte indekskjøringer\n'+self.histories[jid])
            self.details.setPlainText('\n\n'.join(sections))
            if hasattr(self,'summary_panel'):
                from .index_projection_v027_a55 import current_key
                self.summary_panel.update_rows(jid,self.observations.get((jid,A270)),self.observations.get((jid,A280)),current_key(self.window),
                    (self.table.item(i,3).text(),self.table.item(i,4).text()),bool(self.worker))
        else:
            self.details.clear()
            if hasattr(self,'summary_panel'):self.summary_panel.update_rows('',None,None)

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
            from .index_summary_v031_a33 import ink
            from app.index_summary_v031_a33 import status_role
            from PySide6.QtGui import QBrush
            item.setForeground(QBrush(ink(self.table,status_role(observation,current_key(self.window)))))
            from .index_projection_v027_a55 import remember
            if save:remember(self.window,self.jobs[i],operation,observation)
            selected=self.table.selectionModel().selectedRows(0)
            if len(selected)==1 and selected[0].row()==i: self.detail_for_row()

    def start_jobs(self):
        if self.worker or self._preflight_failed or not self.valid_basis(): return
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
        requested=tuple(x[0] for x in selected) if mode==START_REVIEW else selected
        if any(r.metadata and (obs:=self.observations.get((r.selection.job_id,A270))) is not None
               and obs.label.startswith(('Tilgjengelig','Klargjort')) for r in requested):
            if not confirm(self,'A270 er tidligere klargjort / verifisert',
                'Valgt A270 har tidligere klargjort eller verifisert indeks. Gjeldende grunnlag kontrolleres først. Identisk grunnlag gjenbrukes; nytt grunnlag kan kreve ny indeks. Fortsette?'):
                return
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
            worker.advanced.connect(self.worker_observation, Qt.ConnectionType.QueuedConnection)
            worker.message.connect(self.status_message, Qt.ConnectionType.QueuedConnection)
            # QDialog.finished(int) is a native signal. Never use that name
            # for a callback receiving QThread.finished().
            worker.finished.connect(self.on_worker_finished, Qt.ConnectionType.QueuedConnection)
            self.worker=worker
            self._close_pending=False
            self.activity.begin('execution')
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
                self.activity.finish('failed')
                if worker is not None: worker.deleteLater()
                self._set_running(False)
                self.status.setText('Kunne ikke starte indeksjobb: '+reason)
            QMessageBox.warning(self,'Indeksjobb – oppstartsfeil',reason)

    @Slot(str,str,object)
    def worker_observation(self,jid,operation,observation):
        if self.sender() is self.worker:
            self.update_row(jid,operation,observation)

    def _set_running(self,running):
        # Keep selectable rows and details available; freeze run choices only.
        self.table.blockSignals(True)
        try:
            for i in range(self.table.rowCount()):
                for j in (1,2):
                    item=self.table.item(i,j)
                    flags=item.flags()
                    item.setFlags(flags & ~Qt.ItemFlag.ItemIsUserCheckable if running else flags | Qt.ItemFlag.ItemIsUserCheckable)
        finally: self.table.blockSignals(False)
        self.refresh_btn.setEnabled(not running)
        self.inspect_btn.setEnabled(not running)
        self.mode.setEnabled(not running)
        self.coverage_btn.setEnabled(not running)
        if running:self.summary_panel.errors.setEnabled(False)
        else:self.detail_for_row()
        # The button remains clickable for explicit busy feedback only.
        # diagnostics() never launches a reader while a worker is owned.
        self.diagnostic_btn.setEnabled(True)
        self.insight_btn.setEnabled(not running)
        self.start.setEnabled(not running and self.has_selection() and not self._preflight_failed and not any(p.blocked for _,p in self.approved))
        self.stop.setEnabled(running)
        self.close_btn.setEnabled(True)

    def pause(self):
        if self.worker is not None and self.worker.isRunning():
            self._cancel_requested=True
            self.worker.requestInterruption()
            self.activity.cancel()
            self.stop.setEnabled(False)
            self.status.setText('Avbrudd bedt om – avventer sikkert kontrollpunkt. I/O kan fortsatt pågå.')

    @Slot()
    def on_worker_finished(self):
        worker=self.worker
        if worker is None or self.sender() is not worker:return
        self._finish_execution(worker)

    def _finish_execution(self,worker):
        if self.worker is not worker:return
        if not worker.wait(0):
            QTimer.singleShot(25,self,lambda:self._finish_execution(worker));return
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
            self.activity.finish('failed' if self._start_error or worker.error else 'cancelled' if self._cancel_requested else 'finished' if complete==expected and expected else 'incomplete')
            self.status.setText(message+' Oppdater status alle for verifisert dekning og historikk.')
            refresh=getattr(self.window,'_a11_refresh_operation_history',None)
            if callable(refresh): refresh()
            if worker.error and not self._close_pending: QMessageBox.warning(self,'Indeksjobb',worker.error)
        finally:
            worker.deleteLater()
            if self._close_pending: super().reject()

    def accept(self):
        if self.worker:
            self.reject(); return
        super().accept()

    def reject(self):
        if self.worker:
            self._close_pending=True
            self.pause(); return
        super().reject()

    def closeEvent(self,event):
        if self.worker: self.reject(); event.ignore(); return
        super().closeEvent(event)
