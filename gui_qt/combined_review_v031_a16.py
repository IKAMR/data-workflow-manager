"""Step 7: existing A33 status, scope-bound navigation and existing decision/report editors."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,
    QTabWidget,QTableWidgetItem,QMessageBox,QPlainTextEdit)
from app.combined_review_v031_a16 import restpoints, scope_part, preservation_counts
from app.validation_workspace_v030_a1 import check_revision, count_rows
from app.review_context_v031_a15 import period_rows
from .professional_status_v027_a33 import ProfessionalStatusDialog, _label, _table


class CombinedReview(ProfessionalStatusDialog):
    def __init__(self, parent, session, *, part='', guard, route):
        self.session=session;self.guard=guard;self.route=route
        super().__init__(parent,work=session.snapshot.work,snapshot=session.qa_snapshot,
                         index=session.qa_index,initial_scope='part:'+part if part else 'extract')
        self.setObjectName('v031_a16_combined_review')
        self.setWindowTitle('DWM – 7. Samlet faglig vurdering')
        self.heading.setText('7. Samlet faglig vurdering')
        self.binding_note=_label(session.report_rel+' · SHA-256: '+session.report_sha,self)
        self.layout().insertWidget(2,self.binding_note)
        tabs=self.findChild(QTabWidget)
        page=QWidget(tabs);layout=QVBoxLayout(page)
        self.rest_title=_label('Velg omfang i tabellen over.',page);layout.addWidget(self.rest_title)
        self.rest=_table(page,('Restpunkt / grunnlag','Verdi','Betydning'))
        self.rest.horizontalHeader().setStretchLastSection(True)
        self.rest.setColumnWidth(0,260);self.rest.setColumnWidth(1,130)
        self.rest.cellDoubleClicked.connect(lambda row,col:self.open_point(row))
        layout.addWidget(self.rest,2)
        self.content=QPlainTextEdit(page);self.content.setReadOnly(True);layout.addWidget(self.content,1)
        tabs.insertTab(0,page,'Restpunkter og hovedtall');tabs.setCurrentWidget(page)
        bar=QHBoxLayout();self.layout().insertLayout(self.layout().count()-1,bar)
        self.open_btn=QPushButton('Åpne valgt restpunkt',self);self.open_btn.clicked.connect(lambda:self.open_point(self.rest.currentRow()))
        self.decision=QPushButton('Registrer depotvurdering …',self);self.decision.clicked.connect(self.open_decision)
        self.report_btn=QPushButton('KS-/depotrapport – hele uttrekket …',self);self.report_btn.clicked.connect(self.open_report)
        for b in (self.open_btn,self.decision,self.report_btn):bar.addWidget(b)
        self._clear_actions()

    def _clear_actions(self):
        if not hasattr(self,'rest'):return
        self.rest.setRowCount(0);self.content.clear()
        self.rest_title.setText('Ingen verifisert status for valgt omfang.')
        for b in (self.open_btn,self.decision,self.report_btn):b.setEnabled(False)

    def _start(self,*args):
        if self.worker is not None and self.worker.isRunning():return
        self._clear_actions()
        super()._start(*args)

    def _failed(self,error):
        super()._failed(error);self._clear_actions()

    def _ready(self,model):
        if (model.get('depot_sha256')!=self.session.report_sha or
                model.get('depot_report_relative')!=self.session.report_rel or
                model.get('job_uid')!=self.session.snapshot.job_uid):
            self._failed('Rapport eller Work-identitet endret');return
        super()._ready(model)
        self.setWindowTitle('DWM – 7. Samlet faglig vurdering')
        self.heading.setText('7. Samlet faglig vurdering – '+model['job_id']+' – '+model['job_name'])

    def bucket(self):
        if self.model is None:return None
        item=self.summary.item(self.summary.currentRow(),0)
        if item is None:return None
        key=item.data(Qt.ItemDataRole.UserRole)
        return next((b for b in self.model['scopes'] if b['scope_id']==key),None)

    def _scope_changed(self):
        super()._scope_changed()
        if not hasattr(self,'rest') or self._building:return
        self._clear_actions()
        b=self.bucket()
        if not b:return
        part=scope_part(b)
        self.rest_title.setText(b['title']+' · '+b['review_state']+' · Ingen automatisk godkjenning.')
        points=restpoints(b);self.rest.setRowCount(len(points))
        for i,(caption,value,status,route) in enumerate(points):
            for col,txt in enumerate((caption,value,status)):
                item=QTableWidgetItem(txt)
                if col==0:item.setData(Qt.ItemDataRole.UserRole,route)
                self.rest.setItem(i,col,item)
        if points:self.rest.selectRow(0)
        self.report_btn.setEnabled(part=='')
        self.open_btn.setEnabled(part is not None);self.decision.setEnabled(part is not None)
        if part is None:
            self.content.setPlainText('Omfang uten entydig identitet. Ingen automatisk overgang til hele uttrekket.')
            return
        rows=count_rows(self.session.snapshot.report,part,[],self.session.report_rel,self.session.report_sha)
        lines=[r.label+': '+r.value for r in rows if r.target not in (7,8,9)]
        # Inventory is separate from document objects and must be scope-verified.
        from app.document_workflow_v031_a7 import chain_summary
        lines.append(chain_summary(self.session,part))
        if not part and self.session.inventory:
            lines.append('PUID-/identifikasjonsgrupper (lagret): '+str(len(self.session.inventory.get('groups',[]))))
        lines.extend(label+': '+('Ikke dokumentert' if n is None else str(n))
                     for label,n in preservation_counts(self.session.snapshot.report,part))
        lines.extend(r.label+': '+r.value for r in period_rows(self.session,part) if r.group=='Deklarert / oppgitt')
        lines.append('Åpne strukturgjennomgangen for fullstendige måleverdier, kravdekning og skjerming/bevaring.')
        from app.document_workflow_v031_a7 import coverage_summary
        lines.append(coverage_summary(self.session))
        self.content.setPlainText('\n'.join(lines))

    def checked_part(self):
        b=self.bucket();part=scope_part(b)
        if part is None or not self.guard():raise ValueError('Valgt omfang er ikke entydig eller jobben er endret.')
        check_revision(self.session)
        return part

    def open_point(self,row):
        item=self.rest.item(row,0)
        if item is None:return
        try:
            part=self.checked_part();route=item.data(Qt.ItemDataRole.UserRole)
            if route=='decision':return self.open_decision()
            if route in ('records','checklist'):
                tabs=self.findChild(QTabWidget)
                tabs.setCurrentIndex(tabs.count()-1)
                self.record_family.setCurrentIndex(max(0,self.record_family.findData(
                    'Depotets sjekkliste' if route=='checklist' else '')))
                return
            self.route(route,part)
            self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Samlet faglig vurdering',str(exc))

    def open_decision(self):
        try:
            part=self.checked_part()
            from app.identity_provider import LocalUserProfileIdentityProvider
            from app.result_center_v018_a12 import ResultOverview
            from app.result_evidence_v018_a13 import WorkJob,WorkSnapshot
            from app.depot_review_v019_a2 import build_depot_review_rows
            from .depot_review_v019_a2 import DepotDecisionDialog, ReviewUserProfileDialog
            snap=self.session.snapshot
            shot=WorkSnapshot(WorkJob(snap.job_id,snap.job_name,Path(snap.work),snap.job_uid),
                              ResultOverview(Path(snap.work),(),snap.report,snap.report_path,()))
            matches=[r for r in build_depot_review_rows((shot,)) if r.native_id==part and
                     r.editable and r.job_uid==snap.job_uid and
                     r.details.get('rapport_sha256')==self.session.report_sha]
            if len(matches)!=1:raise ValueError('Depotvurdering er ikke entydig bundet til rapporten.')
            provider=LocalUserProfileIdentityProvider()
            user=provider.current_identity()
            if user is None:
                if ReviewUserProfileDialog(self).exec()!=QDialog.DialogCode.Accepted:return
                user=provider.current_identity()
            if user is None:return
            parent=self
            class GuardedDecision(DepotDecisionDialog):
                def _save(self):
                    try:parent.checked_part()
                    except (OSError,ValueError,RuntimeError) as exc:
                        QMessageBox.warning(self,'Depotvurdering',str(exc));return
                    super()._save()
            if GuardedDecision(matches[0],user,self).exec()==QDialog.DialogCode.Accepted:self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Depotvurdering',str(exc))

    def open_report(self):
        try:
            if self.checked_part()!='':raise ValueError('Rapportprosessen gjelder hele uttrekket. Velg hele uttrekket eksplisitt.')
            from .professional_workshop_v027_a32 import ReportSelectionDialog
            from .report_process_v030_a23 import FrozenReportDialog
            work=self.session.snapshot.work;qa=self.session.qa_snapshot;index=self.session.qa_index
            choose=ReportSelectionDialog(work,qa,index,None,self)
            if choose.exec()!=QDialog.DialogCode.Accepted:return
            if self.checked_part()!='':return
            # Report generation already validates catalogue/review revisions.
            # This entry does not set a new recommendation or formal decision.
            QMessageBox.information(self,'Rapportinnstilling',
                'Dette er et rapportutkast uten ny KS-innstilling. Lagrede observasjoner og beslutninger følger det eksisterende rapportgrunnlaget. Bruk KS-arbeidsflaten for å registrere en ny innstilling.')
            FrozenReportDialog(self,work,qa,index,choose.selection,dict(recommendation='pending')).exec()
            self._start()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Rapportprosess',str(exc))
