"""Explicit per-proposal review in the calling report dialog."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QPlainTextEdit,
    QDialogButtonBox,QMessageBox)
from app import report_text_resolution_v032_a26 as resolution


class ProposalDialog(QDialog):
    def __init__(self,parent,proposal,position,total):
        super().__init__(parent)
        self.proposal=proposal;self.result_decision=None
        self.setWindowTitle(f'Standardtekst – forslag {position} av {total}')
        self.resize(780,620);self.setSizeGripEnabled(True)
        layout=QVBoxLayout(self)
        title=QLabel(self)
        title.setTextFormat(Qt.TextFormat.PlainText)
        row=proposal['resource']
        title.setText(f"{row['name']} · {row['data']['module']} · revisjon {row['data']['revision']}")
        layout.addWidget(title)
        note=QLabel('Kontroller felt og kilde, rediger teksten ved behov og bekreft eller utelat. '
                    'Dette er rapporttekst, ikke en ny faglig beslutning. Ved inkludering lagres også opprinnelig forslag og feltverdier i manifestet. Utelatt forslag lagres uten tekst eller feltverdier.',self)
        note.setWordWrap(True);layout.addWidget(note)
        details=QPlainTextEdit(self);details.setReadOnly(True)
        states={'match':'Treff / ingen regel','no_match':'Ikke treff – kan bare utelates',
                'unknown':'Uavklart regel – kan bare utelates'}
        lines=['Regelutfall: '+states[proposal['rule_result']]]
        rule=row['data'].get('rule')
        if rule:lines.append(f"Regel: {rule['field']} · {rule['operator']} · {rule['value']}")
        lines.extend(f"{k}: {f['value'] if f['value'] is not None else 'Uavklart / mangler'}\n  Kilde: {f['source']}"
                     for k,f in proposal['fields'].items())
        if proposal['missing_fields']:lines.append('Manglende tekstfelt: '+', '.join(proposal['missing_fields']))
        lines.append('Rapport-ID: '+proposal['binding']['report_id'])
        details.setPlainText('\n'.join(lines));layout.addWidget(details,1)
        layout.addWidget(QLabel('Tekst som foreslås tatt med',self))
        self.body=QPlainTextEdit(self);layout.addWidget(self.body,2)
        possible=proposal['suggested_text'] is not None
        self.body.setPlainText(proposal['suggested_text'] or 'Ingen tekst kan foreslås. Utelat eller avbryt og kontroller rapportparametrene.')
        self.body.setReadOnly(not possible)
        buttons=QDialogButtonBox(self)
        include=buttons.addButton('Bekreft og ta med',QDialogButtonBox.ButtonRole.AcceptRole)
        omit=buttons.addButton('Utelat teksten',QDialogButtonBox.ButtonRole.ActionRole)
        cancel=buttons.addButton('Avbryt rapportgenerering',QDialogButtonBox.ButtonRole.RejectRole)
        include.setEnabled(possible)
        include.clicked.connect(lambda:self.choose('include'))
        omit.clicked.connect(lambda:self.choose('omit'))
        cancel.clicked.connect(self.reject)
        cancel.setDefault(True)
        layout.addWidget(buttons)

    def choose(self,action):
        try:
            self.result_decision=resolution.decision(self.proposal,action,
                self.body.toPlainText() if action=='include' else '')
        except ValueError as exc:
            QMessageBox.warning(self,'Bekreft tekst',str(exc));return
        self.accept()


def confirm_proposals(parent,proposals):
    decisions=[]
    for i,proposal in enumerate(proposals,1):
        dialog=ProposalDialog(parent,proposal,i,len(proposals))
        if dialog.exec()!=QDialog.DialogCode.Accepted:return None
        decisions.append(dialog.result_decision)
    return decisions
