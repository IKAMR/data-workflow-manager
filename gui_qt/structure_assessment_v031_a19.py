"""Shared editor for explicit structure annotations (not KS or depot decisions)."""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPlainTextEdit,
    QComboBox, QDialogButtonBox, QMessageBox)
from app.structure_assessment_v031_a19 import STATES, MAX_COMMENT


def edit(parent, title, details, events, *, initial_state=''):
    dialog = QDialog(parent)
    dialog.setWindowTitle('Faglig vurdering – '+title)
    dialog.resize(780, 650)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel('Vurdering av valgt element, ikke teknisk godkjenning eller depotvedtak.', dialog))
    evidence = QPlainTextEdit(dialog); evidence.setReadOnly(True)
    evidence.setPlainText(details); layout.addWidget(evidence, 1)
    status = QComboBox(dialog); status.addItem('Velg faglig status', '')
    for state, text in STATES.items():
        status.addItem(text, state)
    status.setCurrentIndex(max(0, status.findData(initial_state)))
    layout.addWidget(status)
    comment = QPlainTextEdit(dialog); comment.setPlaceholderText('Begrunnelse (påkrevd)')
    if events: comment.setPlainText(events[-1].get('text', ''))
    layout.addWidget(comment, 1)
    layout.addWidget(QLabel('Historikk (nyeste nederst)', dialog))
    history = QPlainTextEdit(dialog); history.setReadOnly(True)
    history.setPlainText('\n\n'.join(
        str(e.get('created_at',''))+' · '+str((e.get('user') or {}).get('name',''))+' · '+
        STATES.get((e.get('assessment') or {}).get('status'),str(e.get('annotation_type','')))+
        '\n'+str(e.get('text','')) for e in events) or 'Ingen tidligere vurderinger.')
    layout.addWidget(history, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel, dialog)
    from .action_priority_v031_a20 import emphasize
    emphasize(buttons.button(QDialogButtonBox.StandardButton.Save),'primary')
    layout.addWidget(buttons)
    def confirm():
        if not status.currentData() or not comment.toPlainText().strip() or len(comment.toPlainText()) > MAX_COMMENT:
            QMessageBox.warning(dialog, 'Faglig vurdering', f'Velg status og skriv begrunnelse (maks {MAX_COMMENT} tegn).')
            return
        dialog.accept()
    buttons.accepted.connect(confirm); buttons.rejected.connect(dialog.reject)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return status.currentData(), comment.toPlainText()
