"""Shared editor for explicit structure annotations (not KS or depot decisions)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPlainTextEdit,
    QComboBox, QDialogButtonBox, QMessageBox, QSplitter, QWidget)
from app.structure_assessment_v031_a19 import STATES, MAX_COMMENT

from .window_layout_v030_a17 import exec_guided


def edit(parent, title, details, events, *, initial_state=''):
    dialog = QDialog(parent)
    dialog.setWindowTitle('Faglig vurdering – '+title)
    dialog.resize(780, 650)
    layout = QVBoxLayout(dialog)
    hint=QLabel('Vurdering av valgt element, ikke teknisk godkjenning eller depotvedtak.', dialog);hint.setWordWrap(True);layout.addWidget(hint)
    split=QSplitter(Qt.Orientation.Vertical,dialog);split.setChildrenCollapsible(False)
    evidence = QPlainTextEdit(dialog); evidence.setReadOnly(True)
    evidence.setPlainText(details); split.addWidget(evidence)
    form=QWidget(split);fields=QVBoxLayout(form);fields.setContentsMargins(0,0,0,0)
    status = QComboBox(dialog); status.addItem('Velg faglig status', '')
    for state, text in STATES.items():
        status.addItem(text, state)
    status.setCurrentIndex(max(0, status.findData(initial_state)))
    fields.addWidget(status)
    comment = QPlainTextEdit(dialog); comment.setPlaceholderText('Begrunnelse (påkrevd)')
    if events: comment.setPlainText(events[-1].get('text', ''))
    fields.addWidget(comment, 1);split.addWidget(form)
    history_panel=QWidget(split);history_layout=QVBoxLayout(history_panel);history_layout.setContentsMargins(0,0,0,0)
    history_layout.addWidget(QLabel('Historikk (nyeste nederst)', dialog))
    history = QPlainTextEdit(dialog); history.setReadOnly(True)
    history.setPlainText('\n\n'.join(
        str(e.get('created_at',''))+' · '+str((e.get('user') or {}).get('name',''))+' · '+
        STATES.get((e.get('assessment') or {}).get('status'),str(e.get('annotation_type','')))+
        '\n'+str(e.get('text','')) for e in events) or 'Ingen tidligere vurderinger.')
    history_layout.addWidget(history, 1);split.addWidget(history_panel)
    split.setSizes([180,180,150]);layout.addWidget(split,1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel, dialog)
    from .action_priority_v031_a20 import emphasize
    save=buttons.button(QDialogButtonBox.StandardButton.Save);save.setText('Lagre');emphasize(save,'primary')
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
    layout.addWidget(buttons)
    def confirm():
        if not status.currentData() or not comment.toPlainText().strip() or len(comment.toPlainText()) > MAX_COMMENT:
            QMessageBox.warning(dialog, 'Faglig vurdering', f'Velg status og skriv begrunnelse (maks {MAX_COMMENT} tegn).')
            return
        dialog.accept()
    buttons.accepted.connect(confirm); buttons.rejected.connect(dialog.reject)
    if exec_guided(dialog,'review_structure_editor',owner=parent) != QDialog.DialogCode.Accepted:
        return None
    return status.currentData(), comment.toPlainText()
