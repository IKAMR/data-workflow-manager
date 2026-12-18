"""Shared job planning for both modes, using the existing worker/preflight.

The early inventory never starts an operation. The user's exact selected
plan is saved through the existing API before entering normal execution.
"""
from __future__ import annotations

from app import run_planning_v027_a58 as plan
from app import resource_survey_v027_a59 as survey
from app import resource_planning_v030_a19 as resource
from time import monotonic
from app.resource_survey_v027_a59 import START_REVIEW, START_AUTO, START_DIRECT
from app.index_policy_v027_a54 import DEFAULT, from_settings
from app.run_profiles_v022_a8 import available_profiles, save_custom_profile
from app.workflow_dependencies_v022_a7 import dependency_label


def _busy(window):
    from .navigation_v027_a45 import busy
    return busy(window)


def _selected(window):
    from .navigation_v027_a45 import selected
    return selected(window)


def _warning(parent, exc):
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.warning(parent, 'Kjøreplan og indekser', str(exc))


def _key(target, limits):
    return (resource.key(target),target.status,target.cursor,limits)


def _synchronize(window):
    """Project the saved plan into Basic's four existing engine controls."""
    if getattr(window, '_basic_active', False) and _selected(window):
        from app.basic_start_v0111_a1 import basic_options_for_operations
        details = window.api.job_details(window._active_id)
        chosen = set(basic_options_for_operations(op.operation_id for op in details.operations))
        previous = getattr(window, '_setting_basic_workflow', False)
        window._setting_basic_workflow = True
        try:
            for key, box in getattr(window, 'basic_option_checks', {}).items():
                box.setChecked(key in chosen)
        finally:
            window._setting_basic_workflow = previous
    window._render_key = None
    window._refresh(force=True)
    if callable(getattr(window, '_sync_basic_status', None)):
        window._sync_basic_status()


def apply(window, path, targets, proposals, *, owner=None):
    from .index_windows_v030_a17 import active
    if active(window) is not None and active(window) is not owner:
        raise ValueError("Avslutt åpent indeks- eller ressursvindu før kjøreplanen endres.")
    changes = [(t, proposals[t.job_id]) for t in targets if proposals[t.job_id] != t.operations]
    if not changes:
        return ()
    # The API validates all changes before any mutable job is touched.
    changed = window.api.apply_planned_workflows(path, changes)
    try:
        if path:
            window.api.save_job_list()
    finally:
        # On I/O failure the current in-memory plans remain dirty, visible and
        # retryable; never pretend the persistent save succeeded or start.
        _synchronize(window)
    return changed


def _snapshot(window):
    if _busy(window):
        raise ValueError('Avslutt kjøringen før kjøreplanen endres.')
    if (getattr(window, '_basic_active', False) and
            (getattr(window, '_v022_draft', False) or
             getattr(window, '_basic_selection_edited', False) or
             getattr(window, '_a2_pending_dirty', False))):
        raise ValueError('Lagre eller fullfør aktivt uttrekk i Enkel modus først.')
    return window.api.planning_targets()


def _edit_one(window, metadata, documents):
    if getattr(window, '_a16_pending_dialog', None) is not None:
        open_planner(window); return
    try:
        path, targets = _snapshot(window)
        selected = _selected(window)
        t = next((t for t in targets if t.job_id == selected), None)
        if t is None:
            raise ValueError('Velg en registrert jobb.')
        proposed = plan.index_choices(t.operations, metadata=metadata, documents=documents)
        apply(window, path, (t,), {t.job_id: proposed})
    except (ValueError, RuntimeError, OSError) as exc:
        _warning(window, exc)
    finally:
        refresh(window)


def _dialog(window, path, targets, *, selected_ids=(), run_targets=None, snapshot=None):
    # Import Qt only when the real window opens the dialog. Older startup tests
    # intentionally exercise minimal Qt doubles.
    from PySide6.QtCore import Qt, QThread, Signal, Slot, QTimer, QSettings
    from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
        QTableWidgetItem, QAbstractItemView, QPushButton, QComboBox, QPlainTextEdit,
        QMessageBox, QInputDialog, QSplitter, QProgressBar, QScrollArea, QWidget)
    from .detail_viewer_v027_a48 import plain
    from app.operation_metadata import short_name

    class SurveyWorker(QThread):
        progress = Signal(str)
        phase = Signal(str)
        row = Signal(object)

        def __init__(self, parent, scope, rows, plans, cached, mode, reuse):
            super().__init__(parent)
            self.scope, self.rows, self.plans = scope, rows, plans
            self.cached, self.mode, self.reuse = cached, mode, reuse
            self.result = None
            self.error = ''
            self.host_observation = None

        def run(self):
            try:
                from app.resource_host_v030_a27 import observe
                self.host_observation = observe(self.rows, self.isInterruptionRequested)
                self.result = resource.investigate(self.scope, self.rows, self.plans,
                    cache=self.cached, mode=self.mode, reuse=self.reuse,
                    cancelled=self.isInterruptionRequested, progress=self.progress.emit,
                    phase_changed=self.phase.emit, row_ready=self.row.emit)
            except Exception as exc:
                self.error = str(exc) or type(exc).__name__

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(window)
            self.setWindowTitle('Kjøreplan og ressursbehov' if run_targets is None else 'Før kjøring – indeksvalg og ressursbehov')
            screen = window.screen()
            available = screen.availableGeometry() if screen is not None else None
            self.resize(min(1250, max(1, available.width()-48)) if available else 1250,
                        min(750, max(1, available.height()-80)) if available else 750)
            from .window_layout_v030_a17 import fit_window, fit_table
            fit_window(self,'start_plan' if run_targets is not None else 'manual_plan',width=1500,height=750)
            self.setSizeGripEnabled(True)
            self.targets = tuple(targets)
            self.proposals = {t.job_id:t.operations for t in self.targets}
            self.editable = {}
            # Do not inspect slow Work/Source in the constructor. The API's
            # apply_planned_workflows still checks actual history before any
            # mutation, including a reset historical job with status Klar.
            for t in self.targets:
                self.editable[t.job_id] = '' if t.fresh and t.uid and t.work else 'Påbegynt/historisk eller ikke klar jobb: kjøreplanen er låst.'
            self.scope = snapshot or survey.Scope(path, self.targets,
                getattr(window.api,'_a59_generation',0), from_settings(window.api.settings),
                survey.auto_policy(window.api.settings))
            self.limits = self.scope.limits
            self.policy = self.scope.policy
            self.inventories = {}
            self.updating = False
            self.starting = run_targets is not None
            self.run_targets = {jid:(rerun, continuing) for jid,rerun,continuing in (run_targets or ())}
            for t in self.targets:
                if self.run_targets.get(t.job_id,(False,False))[1]:
                    self.editable[t.job_id] = 'Fortsettelse: eksisterende kjøreplan og kontrollpunkt beholdes.'
            self.worker = None
            self.pending = None
            self.phase = ''
            self.survey_attempted = False
            self.auto_pending = False
            self.simple_start = self.starting and len(self.targets) == 1 and bool(getattr(window, '_basic_active', False))
            self.start_mode = START_REVIEW
            self.survey_complete = False
            self.survey_records = ()
            self.host_observation = None
            self.last_progress = 0.
            self.closed = False
            self.confirming = False
            self.edit_widgets = []
            self.started_at = 0.
            # The decision buttons and content remain reachable at high DPI
            # and on laptop displays even when the natural layout is taller.
            outer = QVBoxLayout(self)
            area = QScrollArea(self)
            area.setWidgetResizable(True)
            body = QWidget(area)
            layout = QVBoxLayout(body)
            area.setWidget(body)
            outer.addWidget(area, 1)
            layout.addWidget(plain('A265 – Dokumentregister: planlagt etterarbeid fra Siegfried i nye relevante profiler. A270 – Metadataindekser: søk i XML og metadata. A280 – Dokumentfulltekst: søk i støttede dokumenter, uten OCR. Begge er valgfrie; ordinære kontroller er separate.', self))
            self.policy_label = plain('Setup: '+dict(survey.POLICY_CHOICES)[self.policy],self)
            layout.addWidget(self.policy_label)
            if self.starting:
                self.policy_label.setToolTip('Rask vurdering og full undersøkelse kan alltid velges manuelt.')
                self.start_choice = QComboBox(self)
                for key, label in survey.START_CHOICES:
                    self.start_choice.addItem(label, key)
                if path:
                    from hashlib import sha256
                    self.start_settings = QSettings('IKAMR', 'DWM-Qt')
                    self.start_key = 'a16/start-mode/' + sha256(str(path).encode('utf-8')).hexdigest()
                    previous = self.start_settings.value(self.start_key, START_REVIEW)
                    index = self.start_choice.findData(previous)
                    if index >= 0:
                        self.start_choice.setCurrentIndex(index)
                        self.start_mode = previous
                layout.addWidget(self.start_choice)
                self.start_choice.currentIndexChanged.connect(self.change_start_mode)
                self.edit_widgets.append(self.start_choice)
            if self.starting and len(self.run_targets)>len(self.targets):
                layout.addWidget(plain(str(len(self.run_targets)-len(self.targets))+' andre jobber starter med uendret ordinær kjøreplan.',self))
            self.progress_label=plain('Venter på start av ressursundersøkelsen.' if self.auto_pending else
                'Velg oppstartsmodus og indeksplan før ressursundersøkelsen.' if self.starting else
                'Velg jobber og undersøk ressursbehov.',self)
            layout.addWidget(self.progress_label)
            progress_row=QHBoxLayout();layout.addLayout(progress_row)
            self.progress_bar=QProgressBar(self);self.progress_bar.setRange(0,0);self.progress_bar.hide();progress_row.addWidget(self.progress_bar,1)
            self.elapsed_label=QLabel('',self);progress_row.addWidget(self.elapsed_label)
            self.timer=QTimer(self);self.timer.setInterval(250);self.timer.timeout.connect(self.tick)
            top = QHBoxLayout(); layout.addLayout(top)
            def button(row, label, fn):
                b=QPushButton(label,self); b.setAutoDefault(False); b.setDefault(False); b.clicked.connect(fn); row.addWidget(b); return b
            if not self.starting:
                self.edit_widgets.extend((button(top,'Merk alle',lambda:self.mark(True)),button(top,'Fjern alle',lambda:self.mark(False))))
            self.edit_widgets.extend((button(top,'Legg til A270',lambda:self.bulk_index(plan.A270,True)),
                button(top,'Legg til A280',lambda:self.bulk_index(plan.A280,True)),
                button(top,'Fjern A270',lambda:self.bulk_index(plan.A270,False)),
                button(top,'Fjern A280',lambda:self.bulk_index(plan.A280,False))))
            top.addStretch(1)
            if not self.starting:
                profile_row=QHBoxLayout(); layout.addLayout(profile_row)
                self.profile=QComboBox(self); self.profiles=available_profiles(window.api.settings)
                for p in self.profiles: self.profile.addItem(p.name,p.profile_id)
                profile_row.addWidget(QLabel('Kjøreprofil:',self)); profile_row.addWidget(self.profile,1)
                self.edit_widgets.extend((self.profile,button(profile_row,'Bruk på valgte',self.use_profile),button(profile_row,'Lagre som egen profil…',self.save_template)))
                edits=QHBoxLayout(); layout.addLayout(edits)
                self.operation=QComboBox(self)
                for op in plan.EDITABLE:
                    if op != 'run_noark5_xpath_tests_2026':
                        self.operation.addItem(dependency_label(op)+' · '+str(short_name(op)),op)
                edits.addWidget(QLabel('Deljobb:',self)); edits.addWidget(self.operation,1)
                self.edit_widgets.extend((self.operation,button(edits,'Legg til for valgte',lambda:self.bulk_operation(True)),button(edits,'Fjern fra valgte',lambda:self.bulk_operation(False))))
            split=QSplitter(Qt.Orientation.Vertical,self); split.setChildrenCollapsible(False); layout.addWidget(split,1)
            self.table=QTableWidget(len(self.targets),10,self)
            self.table.setHorizontalHeaderLabels(('Velg','Jobb / uttrekk','Status','A270 metadata','A280 fulltekst','XML','Dokumenter','A270 tid / plass','A280 tid / plass','Deljobber'))
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.table.setAlternatingRowColors(True)
            for col,width in enumerate((52,225,115,60,60,100,140,185,185,80)):
                self.table.setColumnWidth(col,width)
            ids=set(selected_ids)
            for i,t in enumerate(self.targets):
                choose=QTableWidgetItem(); choose.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable)
                choose.setCheckState(Qt.CheckState.Checked if self.starting or t.job_id in ids else Qt.CheckState.Unchecked)
                if self.starting: choose.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(i,0,choose)
                for col,val in ((1,t.job_id+' · '+t.name),(2,t.status),(5,'Ikke undersøkt'),(6,'Ikke undersøkt'),(7,'Ikke undersøkt'),(8,'Ikke undersøkt'),(9,str(len(t.operations)))):
                    item=QTableWidgetItem(val); item.setToolTip(val); self.table.setItem(i,col,item)
                for col,op in ((3,plan.A270),(4,plan.A280)):
                    box=QTableWidgetItem(); flags=Qt.ItemFlag.ItemIsEnabled
                    if not self.editable[t.job_id]: flags |= Qt.ItemFlag.ItemIsUserCheckable
                    box.setFlags(flags); box.setCheckState(Qt.CheckState.Checked if op in t.operations else Qt.CheckState.Unchecked)
                    box.setToolTip(self.editable[t.job_id] or 'Planlagt indeksjobb (ikke kjørt)'); self.table.setItem(i,col,box)
            fit_table(self.table,'start_plan' if self.starting else 'manual_plan',flexible=1,
                      compact=(0,2,3,4,5,6,9),numeric=(9,),limits={1:(200,380),7:(185,370),8:(185,370)})
            self.table.verticalHeader().hide()
            if self.simple_start:
                self.table.setMaximumHeight(self.table.horizontalHeader().height() +
                    self.table.verticalHeader().defaultSectionSize() + 28)
            split.addWidget(self.table)
            self.detail=QPlainTextEdit(self); self.detail.setReadOnly(True); split.addWidget(self.detail); split.setSizes([340,300])
            self.summary=plain('',self); layout.addWidget(self.summary)
            self.edit_widgets.append(self.table)
            control=QHBoxLayout(); layout.addLayout(control)
            self.quick_button=button(control,'Rask vurdering',lambda:self.start_survey(manual=True,mode=resource.QUICK))
            self.quick_button.setToolTip('Måler rot-XML og plass; gjenbruker bare signaturverifisert inventar. Ingen ny dokumentkartlegging.')
            self.inspect_button=button(control,'Full undersøkelse',self.inspect)
            self.inspect_button.setToolTip('Kartlegger valgte faser og verifiserer tidligere uendret grunnlag; ved påbegynt jobb kontrolleres A260-grunnlag og restarbeid.')
            self.stop_button=button(control,'Stopp undersøkelsen – behold ferdige anslag',self.stop_survey)
            control.addStretch(1)
            bottom=QHBoxLayout(); outer.addLayout(bottom)
            self.metadata_button=None; self.without_button=None
            if self.starting:
                self.accept_button=button(bottom,'Kjør med indeksering',lambda:self.request_start('with'))
                self.metadata_button=button(bottom,'Start kontroll med A270 (uten A280)',lambda:self.request_start('metadata'))
                self.without_button=button(bottom,'Kjør uten indeksering',lambda:self.request_start('without'))
            else:
                self.accept_button=button(bottom,'Lagre kjøreplan for valgte',self.finish)
            bottom.addStretch(1)
            cancel_row=bottom
            if available is not None and available.width()<1050 and self.starting:
                cancel_row=QHBoxLayout(); outer.addLayout(cancel_row); cancel_row.addStretch(1)
            self.cancel_button=button(cancel_row,'Avbryt hele oppstarten' if self.starting else 'Lukk',self.reject)
            self.table.itemChanged.connect(self.changed)
            self.table.itemSelectionChanged.connect(self._update_view)
            if self.targets:
                self.table.selectRow(next((i for i,t in enumerate(self.targets)
                                           if t.job_id in ids),0))
            self._update_view()
            if (self.simple_start and self.start_mode == START_REVIEW and self.policy != survey.NEVER
                    and set(self.targets[0].operations).intersection((plan.A270, plan.A280))):
                self.auto_pending = True
                self._update_view()
                QTimer.singleShot(0, self.begin_automatic)

        def change_start_mode(self, *_):
            self.start_mode = self.start_choice.currentData()
            if getattr(self, 'start_key', None):
                self.start_settings.setValue(self.start_key, self.start_mode)
            if self.starting:
                self.progress_label.setText(
                    'Start uten full ressursundersøkelse – obligatorisk preflight beholdes.' if self.start_mode == START_DIRECT
                    else 'Undersøk først – ' + ('starter automatisk hvis godkjent.' if self.start_mode == START_AUTO else 'venter på godkjenning.'))

            self._update_view()

        def selected(self):
            return tuple(t for i,t in enumerate(self.targets) if self.table.item(i,0).checkState()==Qt.CheckState.Checked)

        def mark(self,value):
            self.updating=True
            try:
                for i in range(len(self.targets)):
                    self.table.item(i,0).setCheckState(Qt.CheckState.Checked if value else Qt.CheckState.Unchecked)
            finally:self.updating=False
            self._update_view()

        def checked_proposal(self,t,ids):
            if ids!=t.operations and self.editable[t.job_id]:
                raise ValueError(self.editable[t.job_id])
            return ids

        def render_choices(self):
            self.updating=True
            try:
                for i,t in enumerate(self.targets):
                    ids=self.proposals[t.job_id]
                    for col,op in ((3,plan.A270),(4,plan.A280)):
                        self.table.item(i,col).setCheckState(Qt.CheckState.Checked if op in ids else Qt.CheckState.Unchecked)
                    self.table.item(i,9).setText(str(len(ids)))
            finally:self.updating=False
            self._update_view()

        def changed(self,item):
            if self.updating or self.worker is not None:return
            i,col=item.row(),item.column()
            if col in (3,4) and 0<=i<len(self.targets):
                t=self.targets[i]
                try:
                    new=plan.index_choices(self.proposals[t.job_id],metadata=self.table.item(i,3).checkState()==Qt.CheckState.Checked,
                        documents=self.table.item(i,4).checkState()==Qt.CheckState.Checked)
                    self.proposals[t.job_id]=self.checked_proposal(t,new)
                    # An individually edited row is explicitly included in the saved selection.
                    self.updating=True
                    self.table.item(i,0).setCheckState(Qt.CheckState.Checked)
                    self.updating=False
                except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)
                self.render_choices()
            else:self._update_view()

        def transform(self, fn):
            if self.worker is not None:return
            try:
                staged={t.job_id:self.checked_proposal(t,fn(self.proposals[t.job_id])) for t in self.selected()}
                if not staged:raise ValueError('Merk én eller flere jobber.')
                self.proposals.update(staged)
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)
            self.render_choices()

        def bulk_index(self,op,enable):
            self.transform(lambda ids:plan.change_operation(ids,op,add=enable))

        def bulk_operation(self,enable):
            self.transform(lambda ids:plan.change_operation(ids,self.operation.currentData(),add=enable))

        def use_profile(self):
            profile=next(p for p in self.profiles if p.profile_id==self.profile.currentData())
            self.transform(lambda ids:profile.operation_ids)

        def save_template(self):
            selected=self.selected()
            if len(selected)!=1:
                _warning(self,'Merk nøyaktig én jobb for å lagre dens plan som profil.'); return
            name,ok=QInputDialog.getText(self,'Lagre kjøreprofil','Navn på ny profil:')
            if not ok or not name.strip():return
            try:
                changes=save_custom_profile(window.api.settings,name,self.proposals[selected[0].job_id])
                window.api.save_setup(changes)
                self.scope=survey.scope(window.api)
                self.inventories.clear()
                self.clear_rows()
                self.progress_label.setText('Profil lagret; tidligere ressursgrunnlag er ikke lenger gyldig.')
                self.profiles=available_profiles(window.api.settings)
                self.profile.clear()
                for p in self.profiles:self.profile.addItem(p.name,p.profile_id)
                self.profile.setCurrentIndex(self.profile.count()-1)
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)

        def clear_rows(self):
            self.updating=True
            try:
                for i,t in enumerate(self.targets):
                    for col in (5,6,7,8):
                        item=self.table.item(i,col);item.setText('Ikke undersøkt');item.setToolTip('')
            finally:self.updating=False

        def tick(self):
            if self.worker is not None:
                self.elapsed_label.setText('Medgått '+plan.time_text(monotonic()-self.started_at) + (' · siste fremdrift '+plan.time_text(monotonic()-self.last_progress)+' siden' if self.last_progress else ''))

        @Slot(str)
        def set_phase(self, phase):
            if self.worker is None or self.sender() is not self.worker:return
            self.phase=phase
            if self.pending is None and not self.worker.isInterruptionRequested():
                title={survey.METADATA:'Undersøker metadata for alle aktuelle jobber…',
                       survey.DOCUMENTS:'Undersøker dokumentmapper…',survey.VERIFY:'Verifiserer manuelt ressursgrunnlag…',
                       survey.VERIFY_DOCUMENTS:'Kontrollerer manuelt dokumentgrunnlag…'}[phase]
                self.progress_label.setText(title)
            self._update_view()

        @Slot(str)
        def on_progress(self, message):
            if self.worker is not None and self.sender() is self.worker and not self.worker.isInterruptionRequested():
                self.last_progress = monotonic()
                self.progress_label.setText(message)

        @Slot(object)
        def on_row(self, inv):
            if self.worker is not None and self.sender() is self.worker:
                self.show_row(inv)

        def show_row(self, inv):
            jid=inv.target.job_id
            if jid not in self.proposals:return
            self.inventories[jid]=inv
            self.updating=True
            try:
                i=next(i for i,t in enumerate(self.targets) if t.job_id==jid)
                values=(inv.metadata_error or plan.size_text(inv.xml_bytes),
                        inv.document_error or f'{inv.files:,} / '+plan.size_text(inv.file_bytes),
                        plan.estimate_text(inv.metadata),plan.estimate_text(inv.documents))
                for col,val in zip((5,6,7,8),values):
                    self.table.item(i,col).setText(val);self.table.item(i,col).setToolTip(plan.format_inventory(inv))
            finally:self.updating=False
            self._update_view()

        def begin_automatic(self):
            if self.closed or not self.auto_pending:return
            self.auto_pending=False
            self.start_survey(manual=False, mode=resource.QUICK if self.simple_start else resource.FULL)

        def inspect(self):
            self.auto_pending=False
            return self.start_survey(manual=True)

        def start_survey(self, *, manual, mode=resource.FULL):
            if self.closed or self.worker is not None or self.confirming:return False
            selected=self.selected()
            # Remaining phases are estimated for resumed jobs without touching
            # the frozen plan or marking completed operations pending again.
            if not selected:
                self.progress_label.setText('Velg minst én jobb å undersøke.')
                self._update_view();return False
            try:
                if survey.scope(window.api)!=self.scope:
                    raise ValueError('Jobbliste eller Setup er endret. Åpne planleggeren på nytt.')
                self.survey_complete=False
                self.survey_records=()
                self.inventories.clear();self.clear_rows()
                estimates=getattr(window,'_a58_estimates',{})
                for t in selected:estimates.pop(_key(t,self.limits),None)
                self.survey_attempted=True;self.phase='';self.pending=None
                self.started_at=monotonic();self.last_progress=self.started_at
                plans=resource.selected_plans(selected,self.proposals,self.continuing())
                cache=dict(getattr(window,'_a19_resource_cache',{}))
                if not manual and self.policy==survey.NEVER:
                    self.progress_label.setText('Automatisk undersøkelse er av i Setup.')
                    self._update_view();return False
                self.worker=SurveyWorker(self,self.scope,selected,plans,cache,mode,
                                         reuse=self.policy!=survey.ALWAYS)
                self.worker.progress.connect(self.on_progress)
                self.worker.phase.connect(self.set_phase)
                self.worker.row.connect(self.on_row)
                self.worker.finished.connect(self.survey_finished)
                self.progress_label.setText('Undersøker – starter automatisk hvis godkjent…' if self.start_mode == START_AUTO and self.starting else 'Undersøker – venter på godkjenning…')
                self.progress_bar.show();self.timer.start();self.tick();self._update_view()
                self.worker.start();return True
            except (ValueError,RuntimeError,OSError) as exc:
                _warning(self,exc);self._update_view();return False

        def stop_survey(self):
            self.auto_pending=False
            if self.worker is None:
                self.progress_label.setText('Tidlig undersøkelse er utelatt for denne startforespørselen.')
                self._update_view();return
            self.worker.requestInterruption()
            self.progress_label.setText('Avbryter ved neste sikre kontrollpunkt (disk-/nettverks-I/O kan ta tid)…')
            self._update_view()

        @Slot()
        def survey_finished(self):
            worker=self.worker
            if worker is None or self.sender() is not worker:return
            # QThread.finished is emitted only after run returns. Wait for its
            # final cleanup before permitting the existing runner to start.
            worker.wait();self.timer.stop();self.progress_bar.hide();self.tick()
            interrupted=worker.isInterruptionRequested()
            result,error=worker.result,worker.error
            pending=self.pending;self.pending=None;self.worker=None
            worker.deleteLater()
            if result is not None:
                for record in result.records:self.show_row(record.inventory)
            if pending=='reject':
                self.closed=True;super().reject();return
            try:
                if survey.scope(window.api)!=self.scope:
                    raise ValueError('Jobblisten eller Setup ble endret under undersøkelsen. Resultatet forkastes.')
                if error:
                    self.inventories.clear();self.clear_rows()
                    self.progress_label.setText('Undersøkelse feilet: '+error)
                elif result is not None:
                    self.host_observation = getattr(worker, "host_observation", None)
                    window._a19_resource_cache=result.cache
                    if not hasattr(window,'_a58_estimates'):
                        window._a58_estimates={}
                    window._a59_estimate_scope=self.scope
                    for inv in self.inventories.values():window._a58_estimates[_key(inv.target,self.limits)]=inv
                    if result.cancelled:
                        self.progress_label.setText('Undersøkelse avbrutt. Bare fullførte faseanslag er beholdt.')
                    elif result.quick:
                        self.progress_label.setText('Rask vurdering ferdig. Ukjente faser krever full undersøkelse eller eksplisitt direkte start.')
                    elif result.reused:
                        self.progress_label.setText('Gyldige delanslag gjenbrukt; endrede faser undersøkt på nytt.')
                    else:
                        self.progress_label.setText('Ressursundersøkelse fullført. Neste steg: velg kjøring; se eventuelle sperrer.')
                    self.survey_complete = not result.cancelled and not result.quick
                    self.survey_records = result.records
                refresh(window)
            except (ValueError,RuntimeError,OSError) as exc:
                self.inventories.clear();self.clear_rows();self.progress_label.setText(str(exc))
                _warning(self,exc);pending=None
            self.phase='';self._update_view()
            if (pending is None and not interrupted and self.starting and self.start_mode == START_AUTO and self.survey_complete
                    and not error and self.permitted('with')):
                self.finish_start('with', automatic=True)
                return
            if pending in ('with','metadata','without'):
                # A queued choice remains explicit; no new scan is scheduled.
                self.finish_start(pending)

        def continuing(self):
            if not self.starting:
                return tuple(t.job_id for t in self.targets if t.cursor>0 and t.cursor<len(t.operations))
            return tuple(jid for jid,(_,cont) in self.run_targets.items() if cont)

        def candidate(self, action):
            if action == 'with' and not any(set(self.proposals[t.job_id]).intersection((plan.A270,plan.A280)) for t in self.selected()):
                action = 'unchanged'
            return survey.start_plan(self.selected(), self.proposals, action,
                    locked=tuple(jid for jid,reason in self.editable.items() if reason))

        def cap(self, proposals=None):
            rows=self.selected()
            chosen=resource.selected_plans(rows,proposals if proposals is not None else self.proposals,self.continuing())
            return resource.capacity(rows,chosen,self.inventories,limits=self.limits)[0]

        def missing(self, proposals=None):
            rows=self.selected()
            chosen=resource.selected_plans(rows,proposals if proposals is not None else self.proposals,self.continuing())
            return resource.missing_phases(rows,chosen,self.inventories)

        def permitted(self, action, *, working=False):
            if not self.selected() or self.confirming or self.pending is not None:return False
            try: proposed=self.candidate(action)
            except (ValueError,RuntimeError):return False
            if working and action=='with':return False
            if working and action=='metadata' and self.phase not in (survey.DOCUMENTS,survey.VERIFY_DOCUMENTS):return False
            missing=self.missing(proposed)
            c=self.cap(proposed)
            if c.blocked:return False
            if missing:
                # Only direct start can proceed with unknown planning totals.
                # Exact report-bound preflight remains mandatory.
                return self.start_mode == START_DIRECT and not working
            return True

        def _update_view(self):
            if self.updating or self.closed:return
            rows=self.selected(); missing=self.missing(); c=self.cap()
            examined=sum(t.job_id in self.inventories and self.inventories[t.job_id].metadata is not None for t in rows)
            text=f'{len(rows)} valgt · metadata undersøkt for {examined}\n'
            if missing:
                text+='Samlet indeksanslag: UKJENT (mangler '+', '.join(missing)+').\nKjente delanslag, ikke komplett totalsum:\n'
            if missing and not c.volumes:
                text+='Ingen målte delanslag er tilgjengelige ennå.'
                text+=''.join('\nSPERRET: '+reason for reason in c.blocked)
            else:
                text+=plan.format_capacity(c)
            if self.starting and self.continuing():
                text+='\nFortsettelse: anslaget omfatter resterende faser fra lagret kontrollpunkt. Planen beholdes; obligatorisk preflight gjelder.'
            if self.starting and any(self.editable[t.job_id] and set(self.proposals[t.job_id]).intersection((plan.A270,plan.A280)) for t in rows):
                text+='\nHistoriske/påbegynte indeksvalg kan ikke fjernes her.'
            self.summary.setText(text)
            i=self.table.currentRow()
            if 0<=i<len(self.targets):
                t=self.targets[i];inv=self.inventories.get(t.job_id)
                detail=plan.format_inventory(inv) if inv else t.job_id+' · Ressursbehov ikke undersøkt.'
                if self.host_observation is not None:
                    from app.resource_host_v030_a27 import format_observation
                    detail += '\n\n' + format_observation(self.host_observation, t.job_id)
                detail+='\n\nForhåndskontroll: ressursanslag er ikke kjøre- eller skrivetillatelse. Obligatorisk preflight kontrollerer Source, Work og valgt plan ved start.'
                detail+='\n\nKjøreplan ('+str(len(self.proposals[t.job_id]))+' deljobber):\n'+'\n'.join(dependency_label(op)+' · '+short_name(op,op)+' ('+op+')' for op in self.proposals[t.job_id])
                if self.editable[t.job_id]:detail+='\n\n'+self.editable[t.job_id]
                self.detail.setPlainText(detail)
            else:self.detail.clear()
            working=self.worker is not None or self.auto_pending
            stopping=bool(self.worker is not None and self.worker.isInterruptionRequested())
            for widget in self.edit_widgets:widget.setEnabled(not working and not self.confirming)
            if self.starting and self.start_mode==START_AUTO:
                self.inspect_button.setText('Undersøk og start godkjent plan')
            else:
                self.inspect_button.setText('Full undersøkelse på nytt' if self.survey_complete else 'Full undersøkelse')
            self.inspect_button.setEnabled(bool(rows) and not working and not self.confirming)
            self.quick_button.setEnabled(bool(rows) and not working and not self.confirming)
            self.stop_button.setEnabled(self.worker is not None and not stopping and self.pending is None)
            self.cancel_button.setEnabled(not self.confirming and self.pending!='reject')
            if self.starting:
                selected_indices = set().union(*(set(self.proposals[t.job_id]).intersection((plan.A270,plan.A280)) for t in rows))
                if len(rows) == 1:
                    ids = self.proposals[rows[0].job_id]
                    continuing = rows[0].job_id in self.continuing()
                    if continuing:
                        ids = resource.remaining_plan(rows[0], ids, True)
                    codes = ' + '.join(code for op,code in ((plan.A270,'A270'),(plan.A280,'A280')) if op in ids)
                    if continuing:
                        self.accept_button.setText('Fortsett jobb' + (' med '+codes if codes else '') +
                            f' ({len(ids)} gjenstående deljobb' + ('er' if len(ids)!=1 else '') + ')')
                    else:
                        self.accept_button.setText('Start kontroll' + (' med '+codes if codes else '') + f' ({len(ids)} deljobber)')
                    self.metadata_button.setVisible(not continuing and plan.A270 in selected_indices and plan.A280 in selected_indices)
                    self.without_button.setVisible(not continuing and bool(selected_indices))
                    try:
                        without = self.candidate('without')[rows[0].job_id]
                        self.without_button.setText(f'Kjør uten indeksering ({len(without)} deljobber)')
                    except ValueError:
                        self.without_button.setText('Kjør uten indeksering')
                else:
                    self.accept_button.setText('Start kontroll med valgte indekser' if selected_indices else 'Start valgt kjøreplan')
                    self.metadata_button.setVisible(True)
                    self.without_button.setVisible(True)
                self.accept_button.setEnabled(not stopping and self.permitted('with',working=working))
                self.metadata_button.setEnabled(not stopping and self.permitted('metadata',working=working))
                self.without_button.setEnabled(not stopping and self.permitted('without',working=working))
            else:self.accept_button.setEnabled(bool(rows) and not working and not self.confirming)

        def validate_scope(self):
            from .index_windows_v030_a17 import active
            if active(window) is not self or _busy(window):
                raise ValueError('Denne ressursvurderingen er ikke lenger aktiv. Ingen kontroll er startet.')
            current = survey.scope(window.api)
            if current != self.scope:
                changes = approval_changes(self.scope.path, self.scope.targets, self.scope.limits, self.scope.policy,
                                           current.path, current.targets, current.limits, current.policy)
                if self.scope.generation != current.generation:
                    changes.append('Jobbgrunnlaget ble oppdatert i denne økten.')
                raise ValueError('\n'.join(changes) + '\nÅpne kjøreplanen for en ny ressursvurdering.')

        def request_start(self, action):
            working=self.worker is not None or self.auto_pending
            if not self.permitted(action,working=working):return
            was_pending=self.auto_pending
            self.auto_pending=False
            if self.worker is not None:
                self.pending=action;self.stop_survey();return
            if was_pending:self.progress_label.setText('Tidlig undersøkelse er utelatt for denne startforespørselen.')
            self.finish_start(action)

        def finish_start(self, action, *, automatic=False):
            if self.worker is not None or self.confirming or self.closed:return
            try:
                rows=self.selected();proposed=self.candidate(action)
                self.validate_scope()
                # Check measured root/XML signatures again immediately before start.
                # Actual document-index preflight still validates full inventory.
                if self.start_mode != START_DIRECT:
                    for record in self.survey_records:
                        if (record.metadata_complete and record.metadata_proof and not survey.verify_proof(
                                record.inventory.target, record.metadata_proof)):
                            self.survey_complete=False
                            self.inventories.clear()
                            self.clear_rows()
                            self._update_view()
                            self.survey_records=()
                            self.progress_label.setText(record.inventory.target.job_id +
                                ': Fil- eller mappesignatur i XML-grunnlaget avviker. Dette er ikke bevis på endret filinnhold.')
                            if QMessageBox.question(self, 'Ressursgrunnlaget må kontrolleres',
                                record.inventory.target.job_id + ': XML-grunnlagets fil- eller mappesignatur avviker. '
                                'Ingen kjøring startet. Gjør en ny ressursundersøkelse nå?',
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.Yes) == QMessageBox.StandardButton.Yes:
                                if self.start_mode == START_AUTO:
                                    self.start_choice.setCurrentIndex(self.start_choice.findData(START_REVIEW))
                                self.start_survey(manual=True, mode=resource.FULL)
                            return
                if self.start_mode == START_DIRECT:
                    for t in rows:
                        if not set(resource.remaining_plan(t,proposed[t.job_id],t.job_id in self.continuing())).intersection((plan.A270,plan.A280)):
                            continue
                        inv = plan.refresh_volumes(plan.Inventory(t))
                        if inv.volume_error or inv.work is None or inv.temp is None:
                            raise ValueError(t.job_id+': '+(inv.volume_error or 'Lagringskapasitet ukjent'))
                        if min(inv.work.free, inv.temp.free) < (self.limits or DEFAULT).reserve:
                            raise ValueError(t.job_id+': ledig plass under reservegrensen')
                else:
                    for jid, inv in tuple(self.inventories.items()):
                        self.inventories[jid] = plan.refresh_volumes(inv)
                if not self.permitted(action):
                    raise ValueError('Fullfør undersøkelsen eller velg direkte start. Løs eventuelle sperrer først.')
                changes=[]; lines=[]
                for t in rows:
                    before=t.operations;after=proposed[t.job_id]
                    def codes(ids):return ' + '.join(code for op,code in ((plan.A270,'A270'),(plan.A280,'A280')) if op in ids) or 'ingen indekser'
                    continuing=t.job_id in self.continuing()
                    remaining=resource.remaining_plan(t,after,continuing)
                    if continuing:
                        phase=codes(remaining) if set(remaining).intersection((plan.A270,plan.A280)) else 'ordinære deljobber'
                        lines.append(f'{t.job_id}: Fortsett med {phase} – {len(remaining)} gjenstående deljobb(er) av {len(after)} totalt')
                    else:
                        lines.append(f'{t.job_id}: {codes(after)} · {len(after)} deljobber')
                    if before!=after:changes.append(t.job_id+': '+codes(before)+' → '+codes(after))
                message=('Fortsett jobb(er) fra lagret kontrollpunkt?' if all(t.job_id in self.continuing() for t in rows) else 'Start / fortsett ordinær kjøring med denne planen?' if any(t.job_id in self.continuing() for t in rows) else 'Start ordinær kjøring med denne planen?')+'\n\n'+'\n'.join(lines)
                if self.missing(proposed):message+='\n\nTidlig ressursanslag er ukjent. Obligatorisk kapasitet og sikkerhet kontrolleres ved faktisk indeksstart.'
                if changes:message+='\n\nFølgende endringer lagres i de valgte jobbene før ordinær preflight (også om denne senere avbrytes):\n'+'\n'.join(changes)
                message+='\n\nUtelatte indekser kan kjøres senere. Profilmaler, øvrige jobber og historikk endres ikke. Ordinær preflight beholdes.'
                self.confirming=True;self._update_view()
                try:
                    answer=QMessageBox.StandardButton.Yes if automatic else QMessageBox.question(self,'Bekreft kjøring',message,
                        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
                    if answer!=QMessageBox.StandardButton.Yes:return
                    self.validate_scope()
                    apply(window,path,rows,proposed,owner=self)
                    self.proposals.update(proposed)
                    self.closed=True
                    self.accept()
                finally:
                    self.confirming=False
                    if not self.closed:self._update_view()
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)

        def finish(self):
            if self.worker is not None or self.confirming or self.closed:return
            try:
                rows=self.selected()
                if not rows:return
                self.validate_scope()
                changes=sum(self.proposals[t.job_id]!=t.operations for t in rows)
                if changes:
                    if QMessageBox.question(self,'Bekreft kjøreplan',f'Lagre endret kjøreplan for {changes} valgte jobber? Ingen kjøring startes.',
                        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
                    self.validate_scope()
                    apply(window,path,rows,self.proposals,owner=self)
                self.closed=True;self.accept()
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)

        def reject(self):
            self.auto_pending=False
            if self.worker is not None:
                self.pending='reject';self.stop_survey();return
            self.closed=True;super().reject()

        def closeEvent(self,event):
            if self.starting and not self.closed:
                self.hide();event.ignore();return
            if self.worker is not None:
                self.reject();event.ignore();return
            self.auto_pending=False;self.closed=True;super().closeEvent(event)

    return Dialog()


def open_planner(window, *, selected_ids=None, inspect=False):
    """Open the same planner from either mode; optional exact preselection.

    Advanced's marked-job entry point is independent of the active row.
    Explicit empty/stale selections are rejected, not replaced by another job.
    """
    from .advanced_planning_v027_a61 import planner_ids
    from .index_windows_v030_a17 import blocked, open_dialog
    if blocked(window):return
    try:
        if selected_ids is None and not getattr(window,'_basic_active',False):
            controller=getattr(window,'_a61_advanced',None)
            if controller is not None:
                selected_ids=controller.marked_ids() or None
        path,targets=_snapshot(window)
        snapshot=survey.scope(window.api)
        if (path,tuple(targets))!=(snapshot.path,snapshot.targets):raise ValueError('Jobblisten ble endret.')
        targets=tuple(t for t in targets if t.profile=='noark5')
        if not targets:raise ValueError('Ingen registrerte Noark 5-jobber.')
        ids=planner_ids(targets,_selected(window),selected_ids)
        dialog=_dialog(window,path,targets,selected_ids=ids,snapshot=snapshot)
        # Start inspection only once the dialog owns its reservation.
        open_dialog(dialog, started=dialog.inspect if inspect else None)
    except (ValueError,RuntimeError,OSError) as exc:_warning(window,exc)
    finally:
        refresh(window)
        controller=getattr(window,'_a61_advanced',None)
        if controller is not None:controller.refresh()


def before_start(window, jobs):
    """Called once on the actual single/batch workflow start, before worker."""
    from PySide6.QtWidgets import QDialog
    from .index_windows_v030_a17 import blocked, wait_dialog
    try:
        if blocked(window) or _busy(window):return False
        snapshot=survey.scope(window.api)
        path,all_targets=snapshot.path,snapshot.targets
        lookup={t.job_id:t for t in all_targets}
        if any(jid not in lookup for jid,_,_ in jobs):raise ValueError('Valgte jobber finnes ikke lenger.')
        targets=tuple(lookup[jid] for jid,_,_ in jobs if lookup[jid].profile=='noark5')
        if not targets:return True
        # No optional indexing requested: keep the exact approved snapshot,
        # but skip the optional resource planner, not ordinary preflight.
        if not any(set(t.operations).intersection((plan.A270, plan.A280)) for t in targets):
            window._a58_approved=(path,snapshot.targets,snapshot.limits,snapshot.policy)
            return True
        dialog=_dialog(window,path,targets,selected_ids=tuple(t.job_id for t in targets),run_targets=jobs,snapshot=snapshot)
        from PySide6.QtCore import QTimer
        # Non-modal window; retain synchronous caller contract without QDialog.exec.
        if getattr(window,'_a16_pending_dialog',None) is not None:
            return False
        window._a16_pending_dialog=dialog
        reopen = getattr(window, '_a16_reopen', None)
        if reopen is not None:
            reopen.setVisible(True)
        window._a8_waiting_for_plan = True
        try:
            if callable(getattr(window, '_sync_basic_status', None)):
                window._sync_basic_status()
            accepted = wait_dialog(dialog) == QDialog.DialogCode.Accepted
        finally:
            window._a8_waiting_for_plan = False
            window._a16_pending_dialog = None
            if reopen is not None:
                reopen.setVisible(False)
            # No persistent modal window or delayed survey callback may survive
            # into the ordinary worker/preflight path.
            dialog.hide()
            dialog.deleteLater()
            if callable(getattr(window, '_sync_basic_status', None)):
                window._sync_basic_status()
        if not accepted:return False
        window.raise_()
        window.activateWindow()
        approved=survey.scope(window.api)
        window._a58_approved=(approved.path,approved.targets,approved.limits,approved.policy)
        return True
    except (ValueError,RuntimeError,OSError) as exc:
        _warning(window,exc);return False


def approval_changes(path, targets, limits, policy, current_path, current, current_limits,
                     current_policy, *, allow_path=False, bound_draft=None):
    """Describe actual differences; never equate a changed path with Source bytes."""
    changes = []
    if path != current_path and not allow_path:
        changes.append(f'Jobblistesti: {path or "(ikke lagret)"} → {current_path or "(ikke lagret)"}')
    if limits != current_limits or policy != current_policy:
        changes.append('Indekspolicy eller ressursinnstillinger er endret i Setup.')
    if tuple(t.job_id for t in targets) != tuple(t.job_id for t in current):
        changes.append('Jobbene eller rekkefølgen i jobblisten er endret.')
    lookup = {t.job_id: t for t in current}
    for t in targets:
        now = lookup.get(t.job_id)
        if now is None:
            changes.append(t.job_id + ': jobben finnes ikke lenger.')
            continue
        if t.uid != now.uid and not (bound_draft and bound_draft(t, now)):
            changes.append(t.job_id + ': jobbidentiteten er endret.')
        for field, label in (('source', 'Source-sti'), ('work', 'Work-sti'),
                             ('name', 'Jobbnavn'), ('profile', 'Jobbprofil'),
                             ('status', 'Status'), ('cursor', 'Kontrollpunkt'),
                             ('progress', 'Fremdrift')):
            old, new = getattr(t, field), getattr(now, field)
            if old != new:
                changes.append(f'{t.job_id}: {label}: {old or "(tom)"} → {new or "(tom)"}')
        if t.operations != now.operations:
            changes.append(t.job_id + ': kjøreplan: ' + ', '.join(t.operations) +
                           ' → ' + ', '.join(now.operations))
    return changes


def approval_issues(window):
    approval = getattr(window, '_a58_approved', None)
    if approval is None:
        return []
    path, targets, limits, policy = approval
    current_path, current = window.api.planning_targets()

    def bound_draft(old, new):
        # Only the originally approved in-memory object may gain its first
        # persistent Work identity through obligatory provisioning.
        require = getattr(window.api, '_require_job', None)
        if not old.uid.startswith('draft:') or not callable(require):
            return False
        job = require(old.job_id)
        ref = getattr(window.api, '_work_references', {}).get(old.job_id)
        return (old.uid == f'draft:{id(job)}' and bool(new.uid)
                and str(getattr(job, 'job_uid', '')) == new.uid and ref is not None
                and str(ref.parent) == new.work)

    return approval_changes(path, targets, limits, policy, current_path, current,
        from_settings(window.api.settings), survey.auto_policy(window.api.settings),
        bound_draft=bound_draft)


def still_approved(window):
    return not approval_issues(window)


def refresh(window):
    if not getattr(window,'_a58_installed',False):return
    from PySide6.QtCore import Qt,QSignalBlocker
    busy=_busy(window)
    from app.work_registration_v030_a26 import set_enabled
    for widget in window._a58_actions:set_enabled(widget,not busy)
    if busy:
        for box in window._a58_checks:set_enabled(box,False)
        return
    try:
        snapshot=survey.scope(window.api);targets=snapshot.targets;limits=snapshot.limits
        # Display previous estimates for unchanged job inputs, but never
        # treat display cache as approval. Worker revalidates per phase.
    except (AttributeError,OSError,ValueError,RuntimeError):
        for box in window._a58_checks:set_enabled(box,False)
        return
    views={t.job_id:t for t in targets};selected=views.get(_selected(window))
    valid={_key(t,limits) for t in targets}
    for key in tuple(window._a58_estimates):
        if key not in valid:del window._a58_estimates[key]
    for op,box in zip((plan.A270,plan.A280),window._a58_checks):
        with QSignalBlocker(box):box.setChecked(bool(selected and op in selected.operations))
        set_enabled(box,bool(selected and selected.fresh))
    label=window._a58_label
    if label is not None:
        inv=window._a58_estimates.get(_key(selected,limits)) if selected else None
        from .index_projection_v027_a55 import completed_index_operations
        view = next((v for v in window.api.workspace().jobs if selected and v.job_id == selected.job_id), None)
        done = completed_index_operations(window, view)
        completed = ' · '.join(code+' fullført' for op,code in ((plan.A270,'A270'),(plan.A280,'A280')) if op in done)
        estimate = ('Sist undersøkt (anslag): A270 '+plan.estimate_text(inv.metadata)+' · A280 '+plan.estimate_text(inv.documents)) if inv else 'Ressursanslag ikke tilgjengelig.'
        if not done and not inv:
            estimate += ' '+('Automatikk av i Setup.' if snapshot.policy==survey.NEVER else 'Kontrolleres før start.')
        from app.index_workflow_status_v030_a30 import summary
        workflow = summary(selected)
        text = ' '.join(x for x in (workflow, (completed+' (lagret deljobbstatus).') if completed else '', estimate) if x)
        if label.text()!=text: label.setText(text)
        tooltip = plan.format_inventory(inv) if inv else dict(survey.POLICY_CHOICES)[snapshot.policy]
        if selected and selected.status in ('Feil','Avbrutt') and selected.cursor < len(selected.operations) and selected.operations[selected.cursor] in (plan.A270,plan.A280):
            try:
                msg = window.api.job_details(selected.job_id).message
                if msg: tooltip = str(msg)+'\n'+tooltip
            except (AttributeError,KeyError,ValueError,RuntimeError): pass
        label.setToolTip(tooltip)
    tree=window.jobs_tree
    for i in range(tree.topLevelItemCount()):
        item=tree.topLevelItem(i);t=views.get(item.data(0,Qt.ItemDataRole.UserRole))
        inv=window._a58_estimates.get(_key(t,limits)) if t else None
        from app.index_workflow_status_v030_a30 import index_states
        states=index_states(t)
        values=[states.get(op,'') for op in (plan.A270,plan.A280)]
        values.append(('A270 '+plan.estimate_text(inv.metadata)+' | A280 '+plan.estimate_text(inv.documents)) if inv else 'Ikke undersøkt')
        for col,value in zip(window._a58_columns,values):
            if item.text(col)!=value:item.setText(col,value)
            item.setToolTip(col,plan.format_inventory(inv) if inv else value)


def install(window):
    if getattr(window,'_a58_installed',False) or not getattr(window,'_a55_index_installed',False):return
    if not callable(getattr(window.api,'planning_targets',None)):return
    from PySide6.QtWidgets import QGroupBox,QHBoxLayout,QVBoxLayout,QCheckBox,QPushButton,QLabel,QHeaderView
    from PySide6.QtGui import QAction
    tree=window.jobs_tree
    first=tree.columnCount();tree.setColumnCount(first+3)
    window._a58_columns=(first,first+1,first+2)
    for col,title,width in zip(window._a58_columns,('A270 status','A280 status','Indeksanslag – sist undersøkt'),(150,150,315)):
        tree.headerItem().setText(col,title);tree.header().setSectionResizeMode(col,QHeaderView.ResizeMode.Interactive);tree.setColumnWidth(col,width)
    window._a58_estimates={};window._a59_manual=None;window._a59_estimate_scope=None;window._a58_checks=[];window._a58_actions=[];window._a58_label=None
    action=QAction('Kjøreplan og indekser…',window);action.setToolTip('Endre deljobber og profil for valgte jobber; undersøk indeksressurser.')
    action.triggered.connect(lambda:open_planner(window));window._a58_actions.append(action)
    for a in window.menuBar().actions():
        if a.menu() and a.text().replace('&','').strip()=='Kjør':a.menu().addAction(action);break
    window._toolbar.addAction(action)
    reopen=QAction('Vis indeks-/ressursvindu',window)
    from .index_windows_v030_a17 import active, bring_forward
    reopen.triggered.connect(lambda:bring_forward(active(window)))
    reopen.setVisible(False);window._toolbar.addAction(reopen);window._a16_reopen=reopen
    group=getattr(window,'_a2_step_groups',{}).get('run')
    if group is not None and group.layout() is not None:
        panel=QGroupBox('Innsyn og indeksering – valgfrie deljobber',group)
        layout=QVBoxLayout(panel);row=QHBoxLayout();layout.addLayout(row)
        for op,title in ((plan.A270,'A270 – Metadataindekser'),(plan.A280,'A280 – Dokumentfulltekst')):
            box=QCheckBox(title,panel);row.addWidget(box);window._a58_checks.append(box)
        row.addStretch(1)
        label=QLabel(panel);label.setWordWrap(True);layout.addWidget(label);window._a58_label=label
        buttons=QHBoxLayout();layout.addLayout(buttons)
        edit=QPushButton('Kjøreplan og indekser…',panel);edit.clicked.connect(lambda:open_planner(window));buttons.addWidget(edit)
        from .insight_preparation_v027_a52 import open_prepare
        after=QPushButton('Indeksstatus og etterarbeid…',panel);after.clicked.connect(lambda:open_prepare(window));buttons.addWidget(after)
        buttons.addStretch(1);window._a58_actions.extend((edit,after))
        for box in window._a58_checks:
            box.toggled.connect(lambda _checked=False:_edit_one(window,window._a58_checks[0].isChecked(),window._a58_checks[1].isChecked()))
        # Add to the existing run group; no second job list or runner.
        group.layout().insertWidget(1,panel)
    window._a58_installed=True;refresh(window)
