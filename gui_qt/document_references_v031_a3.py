"""A29 diagnostic browser; human observations use the existing KS ledger."""
import sqlite3
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTreeWidget, QTreeWidgetItem, QPlainTextEdit, QPushButton, QMessageBox,
    QFormLayout, QDialogButtonBox)
from PySide6.QtCore import Qt
from app.document_index_v027_a29 import reference_page, observation_fields, reference_database
from app.document_scope_v027_a29 import REFERENCE_LABELS
from app.validation_workspace_v030_a1 import check_revision
from app.ks_workshop_v022_a12 import actor_from_profile, save_observation
from app.user_profile import load_user_profile
from noark5_workflow.reporting.qa_workflow_v022_a3 import build_review_snapshot_v022_a3


class ReferenceDialog(QDialog):
    def __init__(self, parent, session, part, meta, db, *, counts=None):
        super().__init__(parent)
        self.session, self.part, self.meta, self.db = session, part, meta, db
        self.saved = False
        self.offset = 0
        self.rows = []
        self.setWindowTitle('A29 – Dokumentreferanser')
        self.resize(1100, 650)
        layout = QVBoxLayout(self)
        explanation = QLabel('Lagrede observasjoner fra XML og dokumentinventar. Ingen ny filkontroll. '
            'Gjentatte referanser er ikke automatisk avvik. Manuelt registrerte funn går i eksisterende KS for hele uttrekket, med objektkontekst.')
        explanation.setWordWrap(True);layout.addWidget(explanation)
        scope_label=QLabel('Omfang: '+(part or 'Hele uttrekket'))
        scope_label.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(scope_label)
        self.category = QComboBox(self)
        self.category.addItem('Alle observasjoner' + (f' ({sum(counts.values())})' if counts is not None else ''),'')
        for key,label in REFERENCE_LABELS.items():
            self.category.addItem(label + (f' ({counts.get(key,0)})' if counts is not None else ''),key)
        if counts is not None:
            info=QLabel(' · '.join(f'{REFERENCE_LABELS[k]}: {counts[k]}' for k in
                ('absolute','missing_file','missing','shared'))+
                '\nAntall lagrede observasjoner; manglende match er ikke bevis for slettet fil. Ingen full kravdekning.')
            info.setWordWrap(True);layout.addWidget(info)
        layout.addWidget(self.category)
        self.table=QTreeWidget(self); self.table.setHeaderLabels(
            ['Kategori','Filreferanse (fra XML)','Dokumentobjekt-ID','XML-linje'])
        self.table.setRootIsDecorated(False);self.table.setColumnWidth(0,260);self.table.setColumnWidth(1,360)
        layout.addWidget(self.table, 1)
        self.detail=QPlainTextEdit(self); self.detail.setReadOnly(True);layout.addWidget(self.detail)
        nav=QHBoxLayout();layout.addLayout(nav)
        self.prev=QPushButton('Forrige',self);self.next=QPushButton('Neste',self)
        self.counter=QLabel(self);self.register=QPushButton('Registrer merknad / avvik ...',self)
        close=QPushButton('Lukk',self)
        for w in (self.prev,self.counter,self.next,self.register,close):
            if isinstance(w,QPushButton):w.setAutoDefault(False);w.setDefault(False)
            nav.addWidget(w)
        self.prev.clicked.connect(lambda:self.load(max(0,self.offset-100)))
        self.next.clicked.connect(lambda:self.load(self.offset+100))
        self.category.currentIndexChanged.connect(lambda:self.load(0))
        self.table.currentItemChanged.connect(self.selection)
        self.register.clicked.connect(self.add_observation)
        close.clicked.connect(self.accept)
        self.load(0)

    def load(self,offset):
        try:
            total,rows=reference_page(self.db,self.part,self.category.currentData(),offset)
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Dokumentreferanser',str(exc));return
        self.offset,self.rows=offset,rows
        self.table.clear()
        for row in rows:
            self.table.addTopLevelItem(QTreeWidgetItem([REFERENCE_LABELS[row['category']],
                row['reference'][:250],row['object_id'],str(row['line'])]))
        self.counter.setText(f'{offset+1 if rows else 0}–{offset+len(rows)} av {total}')
        self.prev.setEnabled(offset>0);self.next.setEnabled(offset+len(rows)<total)
        self.selection()
        if rows:self.table.setCurrentItem(self.table.topLevelItem(0))

    def selected(self):
        item=self.table.currentItem()
        i=self.table.indexOfTopLevelItem(item) if item is not None else -1
        return self.rows[i] if 0<=i<len(self.rows) else None

    def selection(self,*_):
        row=self.selected()
        self.register.setEnabled(row is not None)
        if not row:self.detail.clear();return
        from app.validation_findings_v031_a4 import field_reference
        ctx=field_reference('referanseDokumentfil',getattr(self.session,'version',''))
        metadata=('Kontrollfelt: referanseDokumentfil / '+ctx['field_metadata_id']+
                  ' (Noark '+ctx['version']+'; XSD '+ctx['schema_path']+' @ '+ctx['schema_commit']+')\n'
                  if ctx['field_metadata_id'] else 'Kontrollfelt: referanseDokumentfil (versjonskobling ikke verifisert)\n')
        self.detail.setPlainText(metadata+
            f"{REFERENCE_LABELS[row['category']]}\n"
            f"Arkivdel: {row['part_id'] or '(ukjent)'}\nDokumentbeskrivelse: {row['description_id'] or '(ukjent)'}\n"
            f"Dokumentobjekt: {row['object_id'] or '(ukjent)'}\narkivstruktur.xml, linje {row['line']}\n"
            f"Antall referanseelementer: {row['reference_count']} (første vist)\n"
            f"Referanse: {row['reference']!r}"+(' [forkortet]' if row['truncated'] else ''))

    def add_observation(self):
        row=self.selected()
        if not row:return
        dialog=QDialog(self);dialog.setWindowTitle('Registrer manuelt KS-funn')
        dialog.resize(720,350);form=QFormLayout(dialog)
        severity=QComboBox(dialog)
        for code,label in (('NOTE','Merknad'),('REVIEW','Krever vurdering'),('WARNING','Advarsel'),
                           ('ERROR','Feil – manuelt observert'),('INFORMATION','Informasjon')):
            severity.addItem(label,code)
        form.addRow('Nivå',severity)
        message,context=observation_fields(row,self.meta)
        comment=QPlainTextEdit(dialog);comment.setPlaceholderText('Din faglige kommentar / begrunnelse')
        evidence=QPlainTextEdit(dialog);evidence.setReadOnly(True);evidence.setPlainText(message+'\n'+context)
        form.addRow('Kontekst / observasjon',evidence);form.addRow('Kommentar',comment)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,dialog)
        form.addRow(buttons);buttons.rejected.connect(dialog.reject)
        def save():
            try:
                profile=load_user_profile()
                if profile is None or not profile.is_complete:
                    from gui_qt.depot_review_v019_a2 import ReviewUserProfileDialog
                    if ReviewUserProfileDialog(dialog).exec()!=QDialog.DialogCode.Accepted:return
                    profile=load_user_profile()
                actor=actor_from_profile(profile)
                from .portable_insight_v027_a52 import _run
                def verify(cancelled,progress):
                    progress('Verifiserer rapport og referanseregister')
                    check_revision(self.session,cancelled)
                    reference_database(self.session.snapshot,self.meta)
                    if cancelled():return None
                    progress('Leser eksisterende KS-grunnlag')
                    qa=build_review_snapshot_v022_a3(work=self.session.snapshot.work,depot_report=self.session.report_rel)
                    check_revision(self.session,cancelled)
                    return qa
                qa=_run(dialog,'Verifiser KS-grunnlag',verify)
                if qa is None:return
                save_observation(self.session.snapshot.work,qa,severity=severity.currentData(),
                    message=message+'\n'+comment.toPlainText(),context=context,file='arkivstruktur.xml',user=actor)
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                QMessageBox.warning(dialog,'KS-funn',str(exc));return
            self.saved=True;dialog.accept()
            QMessageBox.information(self,'KS-funn','Registrert i eksisterende KS-avviksregister for hele uttrekket.')
        buttons.accepted.connect(save)
        dialog.exec()
