"""Shared job planning for both modes, using the existing worker/preflight.

The early inventory never starts an operation. The user's exact selected
plan is saved through the existing API before entering normal execution.
"""
from __future__ import annotations

from app import run_planning_v027_a58 as plan
from app.index_policy_v027_a54 import from_settings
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
    return (target.uid, target.source, target.work, limits)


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


def apply(window, path, targets, proposals):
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


def _dialog(window, path, targets, *, selected_ids=(), run_targets=None):
    # Import Qt only when the real window opens the dialog. Older startup tests
    # intentionally exercise minimal Qt doubles.
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
        QTableWidgetItem, QAbstractItemView, QPushButton, QComboBox, QPlainTextEdit,
        QMessageBox, QInputDialog, QSplitter)
    from .portable_insight_v027_a52 import _run
    from .detail_viewer_v027_a48 import plain
    from app.operation_metadata import short_name

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(window)
            self.setWindowTitle('Kjøreplan og ressursbehov' if run_targets is None else 'Før kjøring – indeksvalg og ressursbehov')
            self.resize(1250, 750)
            self.setSizeGripEnabled(True)
            self.targets = tuple(targets)
            self.proposals = {t.job_id:t.operations for t in self.targets}
            self.editable = {}
            for t in self.targets:
                try:
                    plan.check_fresh(t)
                    self.editable[t.job_id] = ''
                except (ValueError, RuntimeError, OSError) as exc:
                    self.editable[t.job_id] = str(exc)
            self.limits = from_settings(window.api.settings)
            self.inventories = {}
            self.updating = False
            self.starting = run_targets is not None
            self.run_targets = {jid:(rerun, continuing) for jid,rerun,continuing in (run_targets or ())}
            layout = QVBoxLayout(self)
            layout.addWidget(plain('Velg jobber og A270/A280 individuelt eller samlet. Anslag beregnes fra fysisk XML-/dokumentinventar før rapportene finnes; ingen dokumenttekst leses. Historiske jobber endres ikke. Start krever eksplisitt godkjenning.', self))
            top = QHBoxLayout(); layout.addLayout(top)
            def button(row, label, fn):
                b=QPushButton(label,self); b.setAutoDefault(False); b.clicked.connect(fn); row.addWidget(b); return b
            if not self.starting:
                button(top,'Merk alle',lambda:self.mark(True)); button(top,'Fjern alle',lambda:self.mark(False))
            button(top,'Legg til A270',lambda:self.bulk_index(plan.A270,True))
            button(top,'Legg til A280',lambda:self.bulk_index(plan.A280,True))
            button(top,'Fjern A270',lambda:self.bulk_index(plan.A270,False))
            button(top,'Fjern A280',lambda:self.bulk_index(plan.A280,False))
            top.addStretch(1)
            if not self.starting:
                profile_row=QHBoxLayout(); layout.addLayout(profile_row)
                self.profile=QComboBox(self); self.profiles=available_profiles(window.api.settings)
                for p in self.profiles: self.profile.addItem(p.name,p.profile_id)
                profile_row.addWidget(QLabel('Kjøreprofil:',self)); profile_row.addWidget(self.profile,1)
                button(profile_row,'Bruk på valgte',self.use_profile)
                button(profile_row,'Lagre som egen profil…',self.save_template)
                edits=QHBoxLayout(); layout.addLayout(edits)
                self.operation=QComboBox(self)
                for op in plan.EDITABLE:
                    if op != 'run_noark5_xpath_tests_2026':
                        self.operation.addItem(dependency_label(op)+' · '+str(short_name(op)),op)
                edits.addWidget(QLabel('Deljobb:',self)); edits.addWidget(self.operation,1)
                button(edits,'Legg til for valgte',lambda:self.bulk_operation(True))
                button(edits,'Fjern fra valgte',lambda:self.bulk_operation(False))
            split=QSplitter(Qt.Orientation.Vertical,self); split.setChildrenCollapsible(False); layout.addWidget(split,1)
            self.table=QTableWidget(len(self.targets),10,self)
            self.table.setHorizontalHeaderLabels(('Velg','Jobb / uttrekk','Status','A270','A280','XML','Dokumenter','A270 tid / plass','A280 tid / plass','Deljobber'))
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
            split.addWidget(self.table)
            self.detail=QPlainTextEdit(self); self.detail.setReadOnly(True); split.addWidget(self.detail); split.setSizes([340,300])
            self.summary=plain('',self); layout.addWidget(self.summary)
            bottom=QHBoxLayout(); layout.addLayout(bottom)
            button(bottom,'Undersøk ressursbehov',self.inspect)
            self.accept_button=button(bottom,'Godkjenn plan og start' if self.starting else 'Lagre kjøreplan for valgte',self.finish)
            bottom.addStretch(1); button(bottom,'Avbryt / lukk',self.reject)
            self.table.itemChanged.connect(self.changed)
            self.table.itemSelectionChanged.connect(self._update_view)
            if self.targets:self.table.selectRow(0)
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
            if self.updating:return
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
                self.profiles=available_profiles(window.api.settings)
                self.profile.clear()
                for p in self.profiles:self.profile.addItem(p.name,p.profile_id)
                self.profile.setCurrentIndex(self.profile.count()-1)
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)

        def inspect(self):
            selected=self.selected()
            if not selected:
                _warning(self,'Merk jobber som skal undersøkes.');return False
            result=_run(self,'Tidlig inventar- og ressurskontroll',lambda c,p:plan.inspect_batch(selected,limits=self.limits,cancelled=c,progress=p))
            if result is None:return False
            self.updating=True
            try:
                for inv in result:
                    jid=inv.target.job_id;self.inventories[jid]=inv
                    window._a58_estimates[_key(inv.target,self.limits)]=inv
                    i=next(i for i,t in enumerate(self.targets) if t.job_id==jid)
                    values=('Ukjent' if inv.metadata_error else plan.size_text(inv.xml_bytes),
                            'Ukjent' if inv.document_error else f'{inv.files:,} / '+plan.size_text(inv.file_bytes),
                            plan.estimate_text(inv.metadata),plan.estimate_text(inv.documents))
                    for col,val in zip((5,6,7,8),values):
                        self.table.item(i,col).setText(val);self.table.item(i,col).setToolTip(plan.format_inventory(inv))
            finally:self.updating=False
            self._update_view();refresh(window);return True

        def cap(self):
            selected=self.selected(); actual={}
            for t in selected:
                ids=self.proposals[t.job_id]
                if self.starting and self.run_targets[t.job_id][1]:
                    # A continuation is not a fresh index. Its existing
                    # checkpoint-aware, report-bound runtime gate is authoritative.
                    ids=()
                actual[t.job_id]=ids
            return plan.capacity((self.inventories[t.job_id] for t in selected if t.job_id in self.inventories),actual,limits=self.limits)

        def _update_view(self):
            if self.updating:return
            rows=self.selected(); missing=sum(t.job_id not in self.inventories for t in rows)
            c=self.cap()
            self.summary.setText(f'{len(rows)} valgt · {missing} ikke undersøkt\n'+plan.format_capacity(c))
            i=self.table.currentRow()
            if 0<=i<len(self.targets):
                t=self.targets[i];inv=self.inventories.get(t.job_id)
                text=plan.format_inventory(inv) if inv else t.job_id+' · Ressursbehov ikke undersøkt.'
                text+='\n\nKjøreplan ('+str(len(self.proposals[t.job_id]))+' deljobber):\n'+'\n'.join(dependency_label(op)+' · '+op for op in self.proposals[t.job_id])
                if self.editable[t.job_id]:text+='\n\n'+self.editable[t.job_id]
                self.detail.setPlainText(text)
            else:self.detail.clear()
            self.accept_button.setEnabled(bool(rows) and (not self.starting or (not missing and not c.blocked)))
            if self.starting and any(v[1] for v in self.run_targets.values()):
                self.summary.setText(self.summary.text()+'\nFortsettelse: eksisterende indeks og kontrollpunkt verifiseres i ordinær kjøring.')

        def finish(self):
            try:
                rows=self.selected()
                if not rows:return
                if self.starting and (any(t.job_id not in self.inventories for t in rows) or self.cap().blocked):
                    raise ValueError('Undersøk ressursbehov og løs sperrene før start.')
                # A stale plan, replaced joblist or changed Setup policy must
                # not be executed under the earlier approval.
                current_path,current=window.api.planning_targets()
                lookup={t.job_id:t for t in current}
                if current_path!=path or any(lookup.get(t.job_id)!=t for t in rows) or from_settings(window.api.settings)!=self.limits:
                    raise ValueError('Jobbliste, kjøreplan eller indekspolicy er endret. Åpne dialogen på nytt.')
                changes=sum(self.proposals[t.job_id]!=t.operations for t in rows)
                if not self.starting and changes==0:
                    self.accept();return
                action='Godkjenne kjøreplan og fortsette til ordinær forhåndskontroll?' if self.starting else f'Lagre endret kjøreplan for {changes} valgte jobber? Ingen kjøring startes.'
                if QMessageBox.question(self,'Bekreft kjøreplan',action,
                    QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
                apply(window,path,rows,self.proposals)
                self.accept()
            except (ValueError,RuntimeError,OSError) as exc:_warning(self,exc)

    return Dialog()


def open_planner(window):
    try:
        path,targets=_snapshot(window)
        targets=tuple(t for t in targets if t.profile=='noark5')
        if not targets:raise ValueError('Ingen registrerte Noark 5-jobber.')
        dialog=_dialog(window,path,targets,selected_ids=(_selected(window),))
        dialog.exec()
    except (ValueError,RuntimeError,OSError) as exc:_warning(window,exc)


def before_start(window, jobs):
    """Called once on the actual single/batch workflow start, before worker."""
    from PySide6.QtWidgets import QDialog
    try:
        if _busy(window):return False
        path,all_targets=window.api.planning_targets()
        lookup={t.job_id:t for t in all_targets}
        if any(jid not in lookup for jid,_,_ in jobs):raise ValueError('Valgte jobber finnes ikke lenger.')
        targets=tuple(lookup[jid] for jid,_,_ in jobs if lookup[jid].profile=='noark5')
        if not targets:return True
        dialog=_dialog(window,path,targets,selected_ids=tuple(t.job_id for t in targets),run_targets=jobs)
        from PySide6.QtCore import QTimer
        # Show the owner first, then open the cancellable inventory worker.
        def inspect_first():
            if not dialog.inspect():
                dialog.reject()
        QTimer.singleShot(0,inspect_first)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return False
        approved_path,approved_targets=window.api.planning_targets()
        approved={t.job_id:t for t in approved_targets}
        window._a58_approved=(approved_path,tuple(approved[jid] for jid,_,_ in jobs),dialog.limits)
        return True
    except (ValueError,RuntimeError,OSError) as exc:
        _warning(window,exc);return False


def still_approved(window):
    approval=getattr(window,'_a58_approved',None)
    if approval is None:return True
    path,targets,limits=approval
    current_path,current=window.api.planning_targets()
    lookup={t.job_id:t for t in current}
    if path!=current_path or limits!=from_settings(window.api.settings):return False
    for t in targets:
        now=lookup.get(t.job_id)
        if now is None:return False
        # Provisioning can bind a new draft to its first real Work UUID.
        # All execution/resource inputs must otherwise remain unchanged.
        if (not t.uid.startswith('draft:') and now.uid!=t.uid) or (now.source,now.work,now.operations)!=(t.source,t.work,t.operations):
            return False
    return True


def refresh(window):
    if not getattr(window,'_a58_installed',False):return
    from PySide6.QtCore import Qt,QSignalBlocker
    busy=_busy(window)
    for widget in window._a58_actions:widget.setEnabled(not busy)
    for box in window._a58_checks:box.setEnabled(False)
    if busy:return
    try:
        _,targets=window.api.planning_targets();limits=from_settings(window.api.settings)
    except (AttributeError,ValueError,RuntimeError):return
    views={t.job_id:t for t in targets};selected=views.get(_selected(window))
    valid={_key(t,limits) for t in targets}
    for key in tuple(window._a58_estimates):
        if key not in valid:del window._a58_estimates[key]
    for op,box in zip((plan.A270,plan.A280),window._a58_checks):
        with QSignalBlocker(box):box.setChecked(bool(selected and op in selected.operations))
        box.setEnabled(bool(selected and selected.fresh))
    label=window._a58_label
    if label is not None:
        inv=window._a58_estimates.get(_key(selected,limits)) if selected else None
        label.setText(('Sist undersøkt (anslag): A270 '+plan.estimate_text(inv.metadata)+' · A280 '+plan.estimate_text(inv.documents)) if inv else 'Indeksressursbehov: ikke undersøkt. Beregnes før start.')
    tree=window.jobs_tree
    for i in range(tree.topLevelItemCount()):
        item=tree.topLevelItem(i);t=views.get(item.data(0,Qt.ItemDataRole.UserRole))
        inv=window._a58_estimates.get(_key(t,limits)) if t else None
        values=[('Valgt' if op in t.operations else 'Ikke valgt') if t else '' for op in (plan.A270,plan.A280)]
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
    for col,title,width in zip(window._a58_columns,('A270 plan','A280 plan','Indeksanslag – sist undersøkt'),(105,105,315)):
        tree.headerItem().setText(col,title);tree.header().setSectionResizeMode(col,QHeaderView.ResizeMode.Interactive);tree.setColumnWidth(col,width)
    window._a58_estimates={};window._a58_checks=[];window._a58_actions=[];window._a58_label=None
    action=QAction('Kjøreplan og indekser…',window);action.setToolTip('Endre deljobber og profil for valgte jobber; undersøk indeksressurser.')
    action.triggered.connect(lambda:open_planner(window));window._a58_actions.append(action)
    for a in window.menuBar().actions():
        if a.menu() and a.text().replace('&','').strip()=='Kjør':a.menu().addAction(action);break
    window._toolbar.addAction(action)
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
