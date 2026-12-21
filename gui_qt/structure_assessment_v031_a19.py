"""Shared editor for explicit structure annotations (not KS or depot decisions)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPlainTextEdit,
    QComboBox, QDialogButtonBox, QMessageBox, QSplitter, QWidget,
    QCheckBox, QTreeWidget, QTreeWidgetItem, QHBoxLayout, QPushButton)
from app.structure_assessment_v031_a19 import STATES, MAX_COMMENT, NO_REMARK, NO_REMARK_TEXT

from .window_layout_v030_a17 import exec_guided


def edit(parent, title, details, events, *, initial_state='', allow_no_remark=False):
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
        if state != NO_REMARK or allow_no_remark:
            status.addItem(text, state)
    status.setCurrentIndex(max(0, status.findData(initial_state)))
    fields.addWidget(status)
    comment = QPlainTextEdit(dialog); comment.setPlaceholderText('Begrunnelse (påkrevd)')
    if events and initial_state != NO_REMARK: comment.setPlainText(events[-1].get('text', ''))
    fields.addWidget(comment, 1);split.addWidget(form)
    def sync_comment():
        no_remark = status.currentData() == NO_REMARK
        comment.setEnabled(not no_remark)
        comment.setPlaceholderText('Ingen merknad kreves' if no_remark else 'Begrunnelse (påkrevd)')
    status.currentIndexChanged.connect(sync_comment);sync_comment()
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
        if not status.currentData() or (status.currentData()!=NO_REMARK and
                (not comment.toPlainText().strip() or len(comment.toPlainText()) > MAX_COMMENT)):
            QMessageBox.warning(dialog, 'Faglig vurdering', f'Velg status og skriv begrunnelse (maks {MAX_COMMENT} tegn).')
            return
        dialog.accept()
    buttons.accepted.connect(confirm); buttons.rejected.connect(dialog.reject)
    if exec_guided(dialog,'review_structure_editor',owner=parent) != QDialog.DialogCode.Accepted:
        return None
    return status.currentData(), '' if status.currentData()==NO_REMARK else comment.toPlainText()



def choose_no_remarks(parent, scope, level_label, candidates):
    """Explicitly check each direct target; nothing is preselected or inherited."""
    dialog=QDialog(parent);dialog.setWindowTitle('Vurdert – ingen merknad');dialog.resize(1000,660)
    layout=QVBoxLayout(dialog)
    hint=QLabel(scope+' · '+level_label+'\nVelg kun målinger du faktisk har gjennomgått. '
                'Ikke teknisk godkjenning, kravdekning eller depotvedtak. '
                'Tidligere vurderinger og avvik endres ikke.',dialog)
    hint.setWordWrap(True);hint.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(hint)
    level=next((t for t,r in candidates if r is None),None)
    level_choice=QCheckBox('Registrer også nivået som vurdert – ingen merknad',dialog)
    level_choice.setEnabled(level is not None);layout.addWidget(level_choice)
    table=QTreeWidget(dialog);table.setHeaderLabels(('Velg målerad','Verdi','Kilde'))
    table.setRootIsDecorated(False);table.setAlternatingRowColors(True);layout.addWidget(table,1)
    for target,row in candidates:
        if row is None:continue
        item=QTreeWidgetItem([target['label'],row.value,target['source']])
        item.setData(0,Qt.ItemDataRole.UserRole,target['id'])
        item.setCheckState(0,Qt.CheckState.Unchecked)
        for column in range(3):item.setToolTip(column,item.text(column))
        item.setToolTip(2,target['source']+'\nSHA-256: '+target['source_sha256'])
        table.addTopLevelItem(item)
    table.setColumnWidth(0,350);table.setColumnWidth(1,230)
    controls=QHBoxLayout();layout.addLayout(controls)
    all_rows=QPushButton('Velg alle viste rader',dialog);none=QPushButton('Fjern radvalg',dialog)
    controls.addWidget(all_rows);controls.addWidget(none);controls.addStretch(1)
    counter=QLabel('',dialog);layout.addWidget(counter)
    buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,dialog)
    save=buttons.button(QDialogButtonBox.StandardButton.Save);save.setText('Lagre valgte')
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
    from .action_priority_v031_a20 import emphasize
    emphasize(save,'primary');layout.addWidget(buttons)
    def selected():
        ids=[table.topLevelItem(i).data(0,Qt.ItemDataRole.UserRole) for i in range(table.topLevelItemCount())
             if table.topLevelItem(i).checkState(0)==Qt.CheckState.Checked]
        if level is not None and level_choice.isChecked():ids.insert(0,level['id'])
        return ids
    def sync(*_):
        n=len(selected());counter.setText(f'{n} valgt · hvert valg får egen direkte vurdering')
        save.setEnabled(bool(n))
    def toggle(checked):
        for i in range(table.topLevelItemCount()):
            table.topLevelItem(i).setCheckState(0,Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        sync()
    all_rows.clicked.connect(lambda:toggle(True));none.clicked.connect(lambda:toggle(False))
    table.itemChanged.connect(sync);level_choice.toggled.connect(sync)
    buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);sync()
    if exec_guided(dialog,'review_structure_no_remarks',owner=parent)!=QDialog.DialogCode.Accepted:return None
    return selected()
