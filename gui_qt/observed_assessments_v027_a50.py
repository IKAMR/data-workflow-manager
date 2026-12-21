"""A50 review history and explicit editing over the existing Work ledger."""
from __future__ import annotations

import sqlite3
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout)

from app import observed_assessments_v027_a50 as review

from .window_layout_v030_a17 import exec_guided


def label(text,parent):
    result=QLabel(text,parent)
    result.setTextFormat(Qt.TextFormat.PlainText)
    result.setWordWrap(True)
    return result


def group_page(data,index,kind,field_id,part_id,page,cancelled):
    result=data.group_page(index,kind,field_id,part_id,page=page,cancelled=cancelled)
    try:
        result['review_old']=review.annotate_groups(index,kind,field_id,part_id,result['rows'],cancelled)
    except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
        data.cancel_check(cancelled)
        result['review_error']=str(exc)
        for row in result['rows']: row.update(status='Vurderingsgrunnlag utilgjengelig',badge='?')
    return result


def occurrence_page(data,index,kind,field_id,part_id,state,value,sample,page,cancelled):
    result=data.occurrence_page(index,kind,field_id,part_id,state=state,value=value,sample=sample,page=page,cancelled=cancelled)
    try:
        result['review_old']=review.annotate_owners(index,kind,result['rows'],cancelled)
    except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
        data.cancel_check(cancelled)
        result['review_error']=str(exc)
        for row in result['rows']: row.update(status='Vurderingsgrunnlag utilgjengelig',badge='?')
    return result


def _identity(parent):
    from app.identity_provider import LocalUserProfileIdentityProvider
    value=LocalUserProfileIdentityProvider().current_identity()
    if value is not None: return value
    if QMessageBox.question(parent,'Brukerprofil','En lagret faglig vurdering krever registrert brukerprofil. Opprette profil nå?',
           QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
        return None
    from .depot_review_v019_a2 import ReviewUserProfileDialog
    if ReviewUserProfileDialog(parent).exec_policy()!=QDialog.DialogCode.Accepted: return None
    return LocalUserProfileIdentityProvider().current_identity()


def lookup_target(metadata_id,version):
    from app.knowledge_v027_a27 import analysis_target
    return analysis_target('metadata',dict(metadata_id=metadata_id,version=version))


class ReviewDialog(QDialog):
    def __init__(self,index,target_factory,parent,*,metadata_id=''):
        super().__init__(parent,Qt.WindowType.Window)
        self.index=index; self.target_factory=target_factory; self.metadata_id=metadata_id
        self.target=None; self.worker=None; self.sources=[]; self.changed=False; self._saving=False
        self.setWindowTitle('Faglige vurderinger – '+str(index.binding.job_id))
        self.resize(850,670); self.setMinimumSize(570,430)
        layout=QVBoxLayout(self)
        self.context=label('Kontrollerer valgt omfang og kildegrunnlag…',self); layout.addWidget(self.context)
        self.summary=label('',self); layout.addWidget(self.summary)
        self.history=QPlainTextEdit(self); self.history.setReadOnly(True); layout.addWidget(self.history,2)
        layout.addWidget(label('Ny faglig registrering – ingen endring av teknisk kontroll eller depotvedtak.',self))
        self.kind=QComboBox(self); self.kind.addItem('Velg vurderingstype','')
        for code,(title,_) in review.TYPES.items(): self.kind.addItem(title,code)
        layout.addWidget(self.kind)
        self.text=QPlainTextEdit(self); self.text.setPlaceholderText('Skriv faglig begrunnelse…'); layout.addWidget(self.text,1)
        row=QHBoxLayout(); self.knowledge=QPushButton('Sett inn standardtekst…',self); self.knowledge.clicked.connect(self._knowledge); row.addWidget(self.knowledge)
        self.save_button=QPushButton('Lagre vurdering',self); self.save_button.clicked.connect(self._save); row.addWidget(self.save_button)
        row.addStretch(1); self.close_button=QPushButton('Lukk',self); self.close_button.clicked.connect(self.reject); row.addWidget(self.close_button)
        layout.addLayout(row)
        self.kind.currentIndexChanged.connect(self._buttons); self.text.textChanged.connect(self._buttons)
        self._start(self._read,False)

    def _read(self,cancelled,_notice):
        target=self.target_factory(cancelled)
        matches,old=review.history(self.index,target,cancelled)
        return target,matches,old

    def _start(self,task,saving):
        if self.worker is not None: return
        from .metadata_distribution_v027_a47 import Worker
        self._saving=saving
        self.worker=Worker(task,self)
        self.worker.finished.connect(self._finished,Qt.ConnectionType.QueuedConnection)
        self._buttons(); self.worker.start()

    def _buttons(self,*_):
        ready=self.worker is None and self.target is not None
        self.kind.setEnabled(ready); self.text.setEnabled(ready)
        self.knowledge.setEnabled(ready and bool(self.metadata_id) and self.index.binding.version in ('3.1','4.0','5.0'))
        self.save_button.setEnabled(ready and bool(self.kind.currentData()) and bool(self.text.toPlainText().strip()))
        self.close_button.setEnabled(self.worker is None)

    @Slot()
    def _finished(self):
        worker=self.worker
        if worker is None or self.sender() is not worker: return
        worker.wait(); self.worker=None
        value,error=worker.result,worker.error; worker.deleteLater()
        if error or value is None:
            self.summary.setText('Vurderingsgrunnlag utilgjengelig: '+str(error or 'Ingen data'))
            self.target=None; self._buttons(); return
        if self._saving:
            self.changed=True; self.text.clear(); self.kind.setCurrentIndex(0); self.sources.clear()
            self.summary.setText('Lagret i Work. Oppdaterer historikken…')
            self._start(self._read,False); return
        try:
            self.target,matches,old=value
            self.context.setText(review.label(self.target))
            stats=review.marks(matches)
            self.summary.setText(f"{stats['direct']} direkte · {stats['related']} relaterte registreringer. "
                + (f'{len(old)} historiske/ikke verifiserte registreringer i dette registeret. ' if old else '')+
                'Relaterte vurderinger overføres ikke til objektets status.')
            lines=[]
            for relation,record in reversed(matches):
                a=record['assessment']; actor=record.get('user') or {}
                lines.extend(('DIREKTE' if relation=='direct' else 'RELATERT (verifisert medlemskap)',
                    review.TYPES[a['review']][0]+' · '+str(record.get('status') or ''),
                    str(record.get('created_at') or '')+' · '+str(actor.get('username') or actor.get('user_id') or ''),
                    review.label(a['target']),str(record.get('text') or ''),''))
            if old:
                lines.append('HISTORISKE / IKKE VERIFISERTE (ikke koblet til valgt mål):')
                for record,reason in reversed(old):
                    lines.extend((str((record.get('target') or {}).get('target_label') or ''),reason,
                                  str(record.get('created_at') or '')+' · '+str((record.get('user') or {}).get('username') or ''),
                                  str(record.get('text') or ''),''))
            self.history.setPlainText('\n'.join(lines) or 'Ingen faglige registreringer for valgt mål.')
        except Exception as exc:
            self.target=None; self.summary.setText('Kan ikke vise vurderingshistorikken: '+str(exc))
        self._buttons()

    def _knowledge(self,*_):
        from .knowledge_v027_a27 import _insert_into
        try: _insert_into(self,lookup_target(self.metadata_id,self.index.binding.version),self.text,self.sources)
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'Standardtekster',str(exc))

    def _save(self,*_):
        if self.worker or self.target is None: return
        user=_identity(self)
        if user is None: return
        target=self.target; kind=self.kind.currentData(); text=self.text.toPlainText(); sources=tuple(self.sources)
        if QMessageBox.question(self,'Bekreft faglig registrering','Lagre én registrering for:\n\n'+review.label(target)+'\n\nOriginale data og tidligere registreringer beholdes.',
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
            return
        self.summary.setText('Verifiserer original XML, indeks og rapport før lagring…')
        self._start(lambda c,_: review.save(self.index,target,review=kind,text=text,user=user,sources=sources,cancelled=c),True)

    def reject(self):
        # Joining / deleting a running worker in a nested modal callback can
        # crash native Qt. Wait for completion; never interrupt a ledger write.
        if self.worker is not None: return
        if self.text.toPlainText().strip() and QMessageBox.question(self,'Ulagret vurdering','Forkaste den ulagrede teksten?',
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        super().reject()

    def closeEvent(self,event):
        event.ignore(); self.reject()


def open_group(parent,index,kind,field_id,part_id,state,sample,metadata_id=''):
    dialog=ReviewDialog(index,lambda c:review.group_target(index,kind,field_id,part_id,state,sample,c),parent,metadata_id=metadata_id)
    exec_guided(dialog,"review_observed_group",owner=parent); return dialog.changed


def open_owner(parent,index,kind,owner_id,metadata_id=''):
    dialog=ReviewDialog(index,lambda c:review.owner_target(index,kind,owner_id,c),parent,metadata_id=metadata_id)
    exec_guided(dialog,"review_observed_owner",owner=parent); return dialog.changed
