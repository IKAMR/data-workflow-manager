"""Step 7: existing A33 status, scope-bound navigation and existing decision/report editors."""
from pathlib import Path
from PySide6.QtCore import Qt, QSignalBlocker, QSettings, QTimer
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,
    QTabWidget,QTableWidgetItem,QMessageBox,QPlainTextEdit,QCheckBox,QHeaderView,QSplitter,QComboBox)
from app.combined_review_v031_a16 import restpoints, scope_part, preservation_counts, exact_scope_row, THEMES, theme_points, can_follow
from app.validation_workspace_v030_a1 import check_revision, count_rows
from app.review_context_v031_a15 import period_rows
from .professional_status_v027_a33 import ProfessionalStatusDialog, _label, _table
from .window_layout_v030_a17 import exec_guided,fit_table


def open_scope_decision(parent,snap,report_sha,part,guard,*,on_saved=None):
    from app.identity_provider import LocalUserProfileIdentityProvider
    from app.result_center_v018_a12 import ResultOverview
    from app.result_evidence_v018_a13 import WorkJob,WorkSnapshot
    from app.depot_review_v019_a2 import build_depot_review_rows
    from .depot_review_v019_a2 import DepotDecisionDialog, ReviewUserProfileDialog
    shot=WorkSnapshot(WorkJob(snap.job_id,snap.job_name,Path(snap.work),snap.job_uid),
                      ResultOverview(Path(snap.work),(),snap.report,snap.report_path,()))
    def fresh():
        if guard() is False:raise ValueError('Jobb eller Work er endret.')
        matches=[r for r in build_depot_review_rows((shot,)) if r.native_id==part and
                 r.editable and r.job_uid==snap.job_uid and
                 r.details.get('rapport_sha256')==report_sha]
        if len(matches)!=1:raise ValueError('Depotvurdering er ikke entydig bundet til rapporten.')
        return matches[0]
    from PySide6.QtWidgets import QApplication
    from .window_layout_v030_a17 import qt_valid,open_guided_geometry,remember_guided_size
    from .index_windows_v030_a17 import bring_forward
    app=QApplication.instance()
    editors=getattr(app,'_dwm_decision_editors',None)
    if editors is None:editors=app._dwm_decision_editors={}
    key=(str(Path(snap.work).resolve()),snap.job_uid,report_sha,part)
    existing=editors.get(key)
    if qt_valid(existing):
        bring_forward(existing)
        if on_saved is not None:existing._a32_saved_callbacks.append(on_saved)
        return existing
    row=fresh()
    provider=LocalUserProfileIdentityProvider()
    user=provider.current_identity()
    if user is None:
        if ReviewUserProfileDialog(parent).exec_policy()!=QDialog.DialogCode.Accepted:return
        user=provider.current_identity()
    if user is None:return
    class GuardedDecision(DepotDecisionDialog):
        def _save(self,text_only=False):
            try:
                actual=fresh()
                if actual.details.get('faglig_beslutning')!=self.row.details.get('faglig_beslutning'):
                    raise ValueError('Gjeldende depotvurdering er endret siden editoren ble åpnet. Kopier eventuell kladd, lukk og åpne på nytt.')
            except (OSError,ValueError,RuntimeError) as exc:
                QMessageBox.warning(self,'Depotvurdering',str(exc));return
            super()._save(text_only=text_only)
        def draft(self):
            controls=(self.ingress,self.reason,getattr(self,'authority',None),getattr(self,'journal',None),getattr(self,'conditions',None))
            return (self.status.currentData(),self.formal.currentData() if self.formal else '',
                tuple(x.toPlainText() if hasattr(x,'toPlainText') else x.text() if x is not None else '' for x in controls))
        def reject(self):
            if self.draft()!=self._a32_initial and QMessageBox.question(self,'Ulagret kladd',
                'Forkaste ulagrede endringer i denne depotvurderingen?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
            super().reject()
    # A separate top-level window, not a child of a suspended/modal step.
    # The scope and guard are immutable; do not follow the current row.
    dialog=GuardedDecision(row,user,None)
    dialog.setWindowFlag(Qt.WindowType.Window,True)
    dialog.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint,True)
    dialog.setWindowModality(Qt.WindowModality.NonModal)
    dialog.setStyleSheet(parent.styleSheet());dialog.setFont(parent.font())
    dialog._a32_initial=dialog.draft()
    dialog._a32_saved_callbacks=[on_saved] if on_saved is not None else []
    editors[key]=dialog
    open_guided_geometry(dialog,parent,'decision_detached',scroll=False)
    def finished(code):
        remember_guided_size(dialog,'decision_detached')
        editors.pop(key,None)
        callbacks=dialog._a32_saved_callbacks[:]
        dialog.deleteLater()
        if code==QDialog.DialogCode.Accepted and dialog.result:
            for callback in callbacks:callback()
    dialog.finished.connect(finished)
    dialog.show();bring_forward(dialog)
    return dialog


class CombinedReview(ProfessionalStatusDialog):
    def __init__(self, parent, session, *, part='', guard, route, return_label='← Tilbake til uttrekksoversikt',initial_records=False):
        self.session=session;self.guard=guard;self.route=route;self._close_result=None;self._rest_anchor=None
        super().__init__(parent,work=session.snapshot.work,snapshot=session.qa_snapshot,
                         index=session.qa_index,initial_scope='part:'+part if part else 'extract',
                         fallback=(session.snapshot.work,session.report_rel,session.report_sha,
                                   getattr(session.snapshot, "job_id", ""),getattr(session.snapshot, "job_uid", ""),getattr(session.snapshot, "job_name", "")))
        self.setObjectName('v031_a16_combined_review')
        self.setWindowTitle('DWM – 7. Samlet faglig vurdering')
        self.heading.setText('7. Samlet faglig vurdering')
        self.return_button.setText(return_label)
        self.binding_note=_label(session.report_rel+' · SHA-256: '+session.report_sha,self)
        self.layout().insertWidget(2,self.binding_note)
        self.full_columns=QCheckBox('Vis alle statuskolonner',self)
        self.full_columns.toggled.connect(self._set_columns)
        self.layout().insertWidget(self.layout().indexOf(self.findChild(QSplitter)),self.full_columns)
        self.blocked_only=QCheckBox('Kun sperrede',self)
        self.blocked_only.toggled.connect(self._reset_records)
        self.record_controls.insertWidget(1,self.blocked_only)
        self.structure_filter=QComboBox(self)
        for label,key in (('Alle vurderinger',''),('Struktur: åpne','open'),('Struktur: sperrede','blocked')):
            self.structure_filter.addItem(label,key)
        self.structure_filter.currentIndexChanged.connect(self._reset_records)
        self.record_controls.insertWidget(2,self.structure_filter)
        fit_table(self.summary,'combined_summary_a31',numeric=(2,3,4,5,6,7,8,9,10,11),exact_numeric=True,compact=(2,3,4,5,6,7,8,9,10,11,12),responsive=True)
        self._set_columns(False)
        scope_buttons=QHBoxLayout()
        self.whole_btn=QPushButton('Hele uttrekket',self)
        self.whole_btn.clicked.connect(lambda:self.select_scope('extract'))
        self.unassigned_btn=QPushButton('Ingen sikker arkivdeltilordning',self)
        self.unassigned_btn.clicked.connect(lambda:self.select_scope('unassigned'))
        scope_buttons.addWidget(self.whole_btn);scope_buttons.addWidget(self.unassigned_btn)
        self.whole_status=_label('Hovedvurdering: leser lagret grunnlag …',self)
        scope_buttons.addWidget(self.whole_status,1)
        self.whole_review=QPushButton('Vis hovedvurdering …',self)
        self.whole_review.clicked.connect(self.show_whole_review)
        scope_buttons.addWidget(self.whole_review)
        self.whole_review.setEnabled(False)
        self.layout().insertLayout(self.layout().indexOf(self.findChild(QSplitter)),scope_buttons)
        self.summary.cellDoubleClicked.connect(self._open_scope)
        tabs=self.findChild(QTabWidget)
        split=self.findChild(QSplitter)
        split.setStretchFactor(0,1);split.setStretchFactor(1,3)
        split.setSizes([220,620])
        page=QWidget(tabs);layout=QVBoxLayout(page)
        controls=QHBoxLayout()
        self.rest_title=_label('Velg omfang i tabellen over.',page);controls.addWidget(self.rest_title,1)
        self.info_position=QComboBox(page)
        self.info_position.addItem('Info til høyre','right')
        self.info_position.addItem('Info nederst','bottom')
        self._info_settings=QSettings('IKAMR','DWM-Qt')
        saved=str(self._info_settings.value('a21/combined/info_position','right'))
        self.info_position.setCurrentIndex(1 if saved=='bottom' else 0)
        controls.addWidget(self.info_position)
        self.fit_panels=QPushButton('Tilpass paneler',page)
        self.fit_panels.setToolTip('Tilbakestill manuelt panelskille og tilpass innhold og vindusbredde.')
        self.fit_panels.clicked.connect(self._reset_info_sizes)
        controls.addWidget(self.fit_panels);layout.addLayout(controls)
        self.theme=QComboBox(page)
        for i,(title,_) in enumerate(THEMES):self.theme.addItem(title,i)
        self.theme.setCurrentIndex(6)
        self.theme.currentIndexChanged.connect(self._scope_changed)
        layout.addWidget(self.theme)
        self.metrics=_label('',page);self.metrics.setStyleSheet('font-weight: 600;')
        layout.addWidget(self.metrics)
        self.rest=_table(page,('Restpunkt / grunnlag','Verdi','Betydning'))
        self.rest.horizontalHeader().setStretchLastSection(True)
        self.rest.setColumnWidth(0,300);self.rest.setColumnWidth(1,150)
        fit_table(self.rest,'combined_rest_a31',flexible=2,responsive=True,limits={0:(160,740),1:(90,850),2:(110,850)})
        fit_table(self.records,'combined_records_a31',flexible=1,compact=(4,6),responsive=True)
        self.rest.cellDoubleClicked.connect(lambda row,col:self.open_point(row))
        self.rest.itemSelectionChanged.connect(self._point_changed)
        self.info_split=QSplitter(page);self.info_split.setChildrenCollapsible(False)
        self.info_split.addWidget(self.rest)
        self.content=QPlainTextEdit(page);self.content.setReadOnly(True);self.info_split.addWidget(self.content)
        self.info_split.setHandleWidth(9);layout.addWidget(self.info_split,1)
        self.info_position.currentIndexChanged.connect(self._info_layout)
        self.info_split.splitterMoved.connect(self._remember_info_sizes)
        self._info_layout()
        self._info_timer=QTimer(self);self._info_timer.setSingleShot(True)
        self._info_timer.timeout.connect(self._restore_info_sizes);self._info_timer.start(0)

        tabs.insertTab(0,page,'Restpunkter og hovedtall');tabs.setCurrentIndex(2 if initial_records else 0)
        bar=QHBoxLayout();self.layout().insertLayout(self.layout().count()-1,bar)
        self.open_btn=QPushButton('Åpne valgt restpunkt',self);self.open_btn.clicked.connect(lambda:self.open_point(self.rest.currentRow()))
        self.decision=QPushButton('Registrer depotvurdering …',self);self.decision.clicked.connect(self.open_decision)
        self.report_btn=QPushButton('Faglig rapport – hele uttrekket …',self);self.report_btn.clicked.connect(self.open_report)
        self.checklist_btn=QPushButton('Sjekkliste / METS …',self);self.checklist_btn.clicked.connect(self.open_checklist)
        for b in (self.open_btn,self.checklist_btn,self.decision,self.report_btn):bar.addWidget(b)
        from .action_priority_v031_a20 import emphasize
        for b,role in ((self.previous,'navigation'),(self.next,'navigation'),
                       (self.open_btn,'navigation'),(self.report_btn,'primary')):
            emphasize(b,role)
        self._clear_actions()

    def _info_layout(self,*_):
        mode=self.info_position.currentData()
        self._info_settings.setValue('a21/combined/info_position',mode)
        self.info_split.setOrientation(Qt.Orientation.Horizontal if mode=='right' else Qt.Orientation.Vertical)
        self.info_split.setStretchFactor(0,1)
        self.info_split.setStretchFactor(1,1)
        self._restore_info_sizes()

    def _info_size_key(self):
        return 'a31/combined/info_sizes/'+self.info_position.currentData()

    def _restore_info_sizes(self):
        mode=self.info_position.currentData()
        total=self.info_split.width() if mode=='right' else self.info_split.height()
        if total<=0:return
        try:
            values=[int(x) for x in self._info_settings.value(self._info_size_key(),[])]
            if len(values)!=2 or min(values)<=0:raise ValueError()
            first=round(total*values[0]/sum(values))
        except (ValueError,TypeError):
            if mode=='right':
                # Fit the actual displayed text, while reserving useful
                # detail width. A narrow screen can still scroll the table.
                fm=self.rest.fontMetrics()
                natural=0
                for col in range(self.rest.columnCount()):
                    texts=[self.rest.horizontalHeaderItem(col).text()]
                    texts.extend(self.rest.item(row,col).text() for row in range(self.rest.rowCount())
                                 if self.rest.item(row,col) is not None)
                    natural+=min(850,max(fm.horizontalAdvance(t) for t in texts)+28)
                first=min(round(total*.74),max(round(total*.57),natural+24))
            else:first=round(total*.64)
        self.info_split.setSizes([first,max(1,total-first)])

    def _remember_info_sizes(self,*_):
        values=self.info_split.sizes()
        if len(values)==2 and min(values)>0:
            self._info_settings.setValue(self._info_size_key(),values)

    def _reset_info_sizes(self):
        self._info_settings.remove(self._info_size_key())
        self._restore_info_sizes()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'_info_timer'):self._info_timer.start(0)

    def show_whole_review(self):
        # Explicit action clears part filters and preserves the exact scope.
        self.select_scope('extract')
        pos=self.theme.findText('Samlet faglig konklusjon')
        if pos>=0:self.theme.setCurrentIndex(pos)
        self._scope_changed()

    def select_scope(self,key):
        # Explicit buttons may clear the detail filter; passive refresh cannot.
        if self.model is None or self.worker is not None:return
        self._clear_actions();self._rest_anchor=None
        self.scope_id=key
        with QSignalBlocker(self.filter),QSignalBlocker(self.search_scope):
            self.filter.setCurrentIndex(0);self.search_scope.clear()
        self._fill_summary()
        item=self.summary.item(self.summary.currentRow(),0)
        if item is not None:self.summary.scrollToItem(item)
        self.findChild(QTabWidget).setCurrentIndex(0)

    def _point_changed(self):
        if not hasattr(self,'open_btn'):return
        item=self.rest.item(self.rest.currentRow(),0)
        route=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        b=self.bucket()
        self.open_btn.setEnabled(self.worker is None and self._close_result is None
                                 and item is not None and item.isSelected()
                                 and route is not None and can_follow(b,route))
        self.open_btn.setToolTip('Åpne eksisterende arbeidsflate for valgt restpunkt.' if self.open_btn.isEnabled()
                                 else 'Velg et tilgjengelig, entydig restpunkt i dette omfanget.')

    def _set_columns(self, full):
        # Keep A33's complete data, with a narrower default presentation.
        header=self.summary.horizontalHeader()
        with QSignalBlocker(header):
            for col in range(self.summary.columnCount()):
                self.summary.setColumnHidden(col,not full and col not in (0,1,2,6,7,12,14))
            header.setSectionResizeMode(0,QHeaderView.ResizeMode.Interactive)
            fit=getattr(self.summary,'_a17_fit',None)
            if fit is not None and fit.manual:
                for col,width in enumerate(fit.widths):
                    if not self.summary.isColumnHidden(col):self.summary.setColumnWidth(col,width)
        if fit is not None:fit.queue()
        item=self.summary.item(self.summary.currentRow(),0)
        if item is not None:self.summary.scrollToItem(item)

    def _summary_selection(self, desired):
        return exact_scope_row(
            [self.summary.item(i,0).data(Qt.ItemDataRole.UserRole)
             for i in range(self.summary.rowCount())],desired)

    def _include_record(self,row):
        if hasattr(self,'blocked_only') and self.blocked_only.isChecked() and not row.get('blocked'):
            return False
        mode=self.structure_filter.currentData() if hasattr(self,'structure_filter') else ''
        if not mode:return True
        if not (row.get('evidence') or {}).get('structure_assessment'):return False
        return bool(row.get('blocked')) if mode=='blocked' else (
            not row.get('blocked') and row.get('status_code') in ('requires_clarification','follow_up'))

    def _open_scope(self, row, column):
        if self.summary.item(row,0) is not None:
            self.summary.selectRow(row)
            self.findChild(QTabWidget).setCurrentIndex(0)

    def _clear_actions(self):
        if not hasattr(self,'rest'):return
        with QSignalBlocker(self.rest):self.rest.setRowCount(0)
        self.content.clear()
        self.rest_title.setText('Velg omfang eksplisitt. Ingen verifisert status for valgt rad.')
        self.metrics.clear()
        self.whole_review.setEnabled(False)
        self.whole_status.setText('Hovedvurdering: leser / velg omfang …')
        for b in (self.open_btn,self.decision,self.report_btn,self.whole_btn,self.unassigned_btn,self.checklist_btn):b.setEnabled(False)

    def _start(self,*args):
        if self.worker is not None or self._close_result is not None:return
        item=self.rest.item(self.rest.currentRow(),0) if hasattr(self,'rest') else None
        if item is not None:self._rest_anchor=(self.scope_id,item.data(Qt.ItemDataRole.UserRole))
        self._clear_actions()
        self.session.professional={}
        super()._start(*args)

    def _failed(self,error):
        self.session.professional={}
        super()._failed(error);self._clear_actions()

    def _ready(self,model):
        if self._close_result is not None:return
        if (model.get('depot_sha256')!=self.session.report_sha or
                model.get('depot_report_relative')!=self.session.report_rel or
                model.get('job_uid')!=self.session.snapshot.job_uid):
            self._failed('Rapport eller Work-identitet endret');return
        if self.worker is not None and self.worker.isInterruptionRequested():
            return
        # Publish only a status verified against the same report/job.
        self.session.professional=model
        self.session.assessment_status={b['scope_id']: {field:b[field] for field in ('depot_assessment','period_assessment')}
                                        for b in model['scopes'] if b['identity_verified']}
        super()._ready(model)
        self.setWindowTitle('DWM – 7. Samlet faglig vurdering')
        self.heading.setText('7. Samlet faglig vurdering – '+model['job_id']+' – '+model['job_name'])

    def bucket(self):
        if self.model is None:return None
        item=self.summary.item(self.summary.currentRow(),0)
        if item is None or not item.isSelected():return None
        key=item.data(Qt.ItemDataRole.UserRole)
        matches=[b for b in self.model['scopes'] if b['scope_id']==key]
        return matches[0] if len(matches)==1 else None

    def _scope_changed(self):
        if self._close_result is not None:return
        previous_scope=self.scope_id
        super()._scope_changed()
        if not hasattr(self,'rest') or self._building:return
        item=self.rest.item(self.rest.currentRow(),0)
        if item is not None and self.bucket() is not None:
            self._rest_anchor=(previous_scope,item.data(Qt.ItemDataRole.UserRole))
        self._clear_actions()
        b=self.bucket()
        scope_ready=self.model is not None and self.worker is None and self._close_result is None
        self.whole_btn.setEnabled(scope_ready);self.unassigned_btn.setEnabled(scope_ready)
        from .professional_status_v027_a33 import _assessment
        whole=next((x for x in self.model['scopes'] if x['scope_id']=='extract'),None) if self.model else None
        self.whole_review.setEnabled(scope_ready and whole is not None)
        if whole is not None:
            self.whole_status.setText('Hovedvurdering – hele uttrekket: '+_assessment(whole['depot_assessment']))
        if not b:return
        part=scope_part(b)
        from .professional_status_v027_a33 import _assessment
        self.rest_title.setText(b['title']+' · Teknisk: '+b['technical_status']+
            ' · Depotvurdering: '+('Ikke aktuelt for denne funngruppen' if b['scope_id']=='unassigned' else _assessment(b['depot_assessment']))+
            ' · Ingen automatisk godkjenning.')
        def count(key):
            n=b.get(key)
            return 'Ukjent' if n is None else f'{n:,}'.replace(',',' ')
        self.metrics.setText('KS-funn: '+count('finding_count')+
            '  |  Direkte vurdert: '+count('direct_reviewed_count')+
            '  |  Uten direkte vurdering: '+count('direct_unreviewed_count')+
            '  |  Krever avklaring: '+count('clarification_count'))
        points=theme_points(b,self.theme.currentData());self.rest.setRowCount(len(points))
        for i,(caption,value,status,route) in enumerate(points):
            for col,txt in enumerate((caption,value,status)):
                item=QTableWidgetItem(txt)
                if col==0:item.setData(Qt.ItemDataRole.UserRole,route)
                self.rest.setItem(i,col,item)
        if hasattr(self,'_info_timer') and not self._info_settings.value(self._info_size_key(),[]):
            self._info_timer.start(0)
        if points:
            anchor=self._rest_anchor
            row=next((i for i,p in enumerate(points) if anchor==(b['scope_id'],p[3])),0)
            self.rest.setCurrentCell(row,0);self.rest.selectRow(row)
        structure=b.get('structure_assessments')
        if structure is not None:
            self.metrics.setText(self.metrics.text()+'\nStruktur: '+str(structure['done'])+
                ' ferdige · '+str(structure['open'])+' åpne · '+str(structure['blocked'])+
                ' sperrede vurderingsmål (ikke dekningsgrad)')
        ready=self.worker is None and self._close_result is None
        self.report_btn.setEnabled(ready and part=='' and self.model.get('complete'))
        self.decision.setEnabled(ready and part is not None);self.checklist_btn.setEnabled(ready and part is not None);self._point_changed()
        if part is None:
            self.content.setPlainText('Omfang uten entydig identitet. Ingen automatisk overgang til hele uttrekket. '
                + ('Åpne KS-restpunkter for å vurdere entydige kildebundne enkeltfunn. '
                   'Arkivdelvurdering og rapport er sperret.' if b['scope_id']=='unassigned' else
                   'Faglig vurdering og rapport er sperret.'))
            return
        rows=count_rows(self.session.snapshot.report,part,[],self.session.report_rel,self.session.report_sha)
        theme=self.theme.currentData()
        lines=[]
        if theme in (0,1,6):
            lines.extend(r.label+': '+r.value for r in rows if r.target not in (7,8,9))
        if theme in (0,5,6,8):
            lines.append('Sjekkliste: '+count('checklist_direct_control_count')+' / '+count('checklist_total')+' direkte kontrollpunkter')
            lines.append('Kildestatus og KS-behandling: '+b['review_state'])
        # Inventory is separate from document objects and must be scope-verified.
        from app.document_workflow_v031_a7 import chain_summary
        if theme in (3,6):lines.append(chain_summary(self.session,part))
        if theme in (3,6) and not part and self.session.inventory:
            lines.append('PUID-/identifikasjonsgrupper (lagret): '+str(len(self.session.inventory.get('groups',[]))))
        if theme in (4,6):lines.extend(label+': '+('Ikke dokumentert' if n is None else str(n))
                     for label,n in preservation_counts(self.session.snapshot.report,part))
        if theme in (2,6):lines.extend(r.label+': '+r.value for r in period_rows(self.session,part) if r.group in ('Deklarert / oppgitt','Arkivdel – objektdatoer og status'))
        if theme in (2,6):
            from app.journal_period_v031_a31 import rows as journal_rows
            lines.extend(r.group+' · '+r.label+': '+r.value+' · '+r.status
                         for r in journal_rows(getattr(self.session,'journal_diagnostics',{}),part))
            from app.review_context_v031_a15 import period_comparisons,period_assessment_label
            for comparison in period_comparisons(self.session,part):
                lines.append(comparison['title']+' · deklarert: '+str(comparison['start'] or 'Ikke dokumentert')+
                             ' – '+str(comparison['end'] or 'Ikke dokumentert')+
                             ' · observerte år: '+str(comparison['first'] or '–')+' – '+str(comparison['last'] or '–')+
                             ' · '+comparison['status']+' · Periodevurdering: '+period_assessment_label(comparison))
                if comparison['scope']!='extract':
                    lines.append('  OpprettetDato: '+str(comparison.get('created') or 'Ikke dokumentert')+
                                 ' · AvsluttetDato: '+str(comparison.get('closed') or 'Ikke dokumentert')+
                                 ' · Arkivdelstatus: '+str(comparison.get('archive_part_status') or 'Ikke dokumentert'))
                for metric in comparison['items']:
                    lines.append('  '+metric['label']+': '+str(metric['first'] or '–')+' – '+str(metric['last'] or '–')+' · '+metric['status']+
                                 (' ('+', '.join(metric['outside'])+')' if metric['outside'] else ''))
            lines.append('Åpne Periodevurdering for stolpediagram, periodeavstemming og faglig registrering.')
        if theme in (6,7,8):
            current=b.get('depot_assessment')
            lines.append('Lagret depotvurdering: '+_assessment(current))
            if current and not current.get('blocked'):
                matches=[r for r in self.model['records'] if r.get('id')==current.get('id')]
                if len(matches)==1:
                    record=matches[0]
                    ev=record.get('evidence') or {}
                    lines.extend(('Ingress: '+str(ev.get('ingress') or 'Ikke registrert'),
                                  '', 'Hovedtekst / begrunnelse:', str(record.get('text') or ''),
                                  '', 'Registrert: '+str(current.get('recorded_at') or '')))
                    from noark5_workflow.reporting.professional_report_v027_a32 import decision_text_warning
                    if decision_text_warning(record):
                        lines.append('Kontroller beslutning og begrunnelse: mulig motstrid.')
                    formal=(record.get('evidence') or {}).get('formal_decision')
                    if formal:
                        lines.extend(('Formell beslutning: '+str(current['status']),
                                      'Myndighet: '+formal['authority'],
                                      'Journalreferanse: '+formal['journal_reference'],
                                      'Vilkår: '+(formal['conditions'] or 'Ikke oppgitt')))
            lines.append('Faglig vurdering og formell beslutning krever eksplisitt registrering.')
        if theme==8:lines.append('Rapport velges for hele uttrekket; endret grunnlag krever ny forhåndsvisning.')
        from app.document_workflow_v031_a7 import coverage_summary
        if theme in (0,1,5,6,8):lines.append(coverage_summary(self.session))
        self.content.setPlainText('\n'.join(lines))

    def _advanced(self,count):
        if self._close_result is None and self.worker is not None and not self.worker.isInterruptionRequested():
            super()._advanced(count)

    def _finished(self):
        worker=self.worker
        if worker is None or (self.sender() is not None and self.sender() is not worker):return
        # The finished signal, not a GUI-thread wait, owns final cleanup.
        self.worker=None
        worker.deleteLater()
        if self._close_result is not None:
            return super().done(self._close_result)
        super()._finished()
        self._scope_changed()
        if getattr(self,'_a32_decision_refresh',False):
            self._a32_decision_refresh=False;self._start()

    def done(self,result):
        if self.worker is not None:
            self._close_result=result
            self.worker.requestInterruption()
            self._clear_actions()
            self.refresh.setEnabled(False);self.cancel_load.setEnabled(False)
            self.status.setText('Avventer avslutning av innlasting. Vinduet lukkes når arbeideren er ferdig.')
            return
        super().done(result)

    def reject(self):
        self.done(QDialog.DialogCode.Rejected)

    def closeEvent(self,event):
        if self.worker is not None:
            event.ignore();self.reject();return
        super().closeEvent(event)

    def checked_part(self, *, expected=None):
        b=self.bucket();part=scope_part(b)
        if self.worker is not None or self._close_result is not None or part is None or not self.guard():
            raise ValueError('Valgt omfang er ikke entydig, innlasting pågår eller jobben er endret.')
        if expected is not None and expected!=part:
            raise ValueError('Valgt omfang er endret siden handlingen ble åpnet.')
        check_revision(self.session)
        return part

    def open_point(self,row):
        item=self.rest.item(row,0)
        if item is None:return
        try:
            route=item.data(Qt.ItemDataRole.UserRole)
            b=self.bucket()
            if not can_follow(b,route):raise ValueError('Handlingen er sperret for dette omfanget.')
            unassigned=b['scope_id']=='unassigned'
            if unassigned:
                if self.worker is not None or self._close_result is not None or not self.guard():
                    raise ValueError('Innlasting pågår eller jobb endret.')
                check_revision(self.session)
                part=None
            else:part=self.checked_part()
            if route=='report':return self.open_report()
            if route=='decision':return self.open_decision()
            if route in ('records','checklist') or route.startswith('structure-'):
                tabs=self.findChild(QTabWidget)
                tabs.setCurrentIndex(tabs.count()-1)
                from noark5_workflow.reporting.structure_assessment_projection_v031_a20 import FAMILIES
                family='Depotets sjekkliste' if route=='checklist' else FAMILIES.get(route.removeprefix('structure-'),'')
                filter_mode={'structure-open':'open','structure-blocked':'blocked'}.get(route,'')
                if self.record_family.findData(family)<0:
                    self.record_family.addItem(family,family)
                with QSignalBlocker(self.record_family), QSignalBlocker(self.blocked_only), QSignalBlocker(self.search_records), QSignalBlocker(self.structure_filter):
                    self.record_family.setCurrentIndex(self.record_family.findData(family))
                    self.blocked_only.setChecked(route=='records')
                    self.structure_filter.setCurrentIndex(self.structure_filter.findData(filter_mode))
                    self.search_records.clear()
                self._reset_records()
                return
            if unassigned:
                self.route(route,'',unassigned=True)
            else:self.route(route,part)
            self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Samlet faglig vurdering',str(exc))

    def open_checklist(self):
        try:
            part=self.checked_part()
            from .checklist_v021_a15 import open_bound_checklist
            open_bound_checklist(self,self.session,part,lambda:self.checked_part(expected=part))
            self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Depotets sjekkliste',str(exc))

    def open_decision(self):
        try:
            part=self.checked_part()
            # Capture the session/omfang, not the later selection in step 7.
            session=self.session;job_guard=self.guard
            def pinned():
                if not job_guard():raise ValueError('Jobb eller Work er endret.')
                check_revision(session)
                if part and part not in dict(session.choices):raise ValueError('Arkivdel er ikke entydig.')
                return True
            import weakref
            from .window_layout_v030_a17 import qt_valid
            ref=weakref.ref(self)
            def saved():
                owner=ref()
                if qt_valid(owner) and owner.isVisible() and owner._close_result is None:
                    if owner.worker is None:owner._start()
                    else:owner._a32_decision_refresh=True
            open_scope_decision(self,session.snapshot,session.report_sha,part,pinned,on_saved=saved)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Depotvurdering',str(exc))

    def open_report(self):
        try:
            if not self.model or not self.model.get('complete'):raise ValueError('Rapport krever komplett verifisert faglig status.')
            if self.checked_part()!='':raise ValueError('Rapportprosessen gjelder hele uttrekket. Velg hele uttrekket eksplisitt.')
            from .professional_workshop_v027_a32 import ReportSelectionDialog
            from .report_process_v030_a23 import FrozenReportDialog
            work=self.session.snapshot.work;qa=self.session.qa_snapshot;index=self.session.qa_index
            choose=ReportSelectionDialog(work,qa,index,None,self)
            if exec_guided(choose,'report_selection',owner=self)!=QDialog.DialogCode.Accepted:return
            self.checked_part(expected='')
            # Report generation already validates catalogue/review revisions.
            # This entry does not set a new recommendation or formal decision.
            exec_guided(FrozenReportDialog(self,work,qa,index,choose.selection,dict(recommendation='pending'),
                               initial_scope='faglig'),'report_preview',owner=self)
            self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Rapportprosess',str(exc))
