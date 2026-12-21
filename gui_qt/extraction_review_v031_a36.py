"""Explicit, report-bound note entry and original ledger history."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QLabel,QComboBox,QPlainTextEdit,
                               QDialogButtonBox,QMessageBox)
from app.extraction_review_v031_a36 import note_target

from .window_layout_v030_a17 import exec_guided


def _scope(snap,part):
    from app.validation_workspace_v030_a1 import part_choices
    return dict(part_choices(snap.report)[0])[part] if part else 'Hele uttrekket'


def open_note(parent,snap,sha,part,guard):
    from app.identity_provider import LocalUserProfileIdentityProvider
    from .depot_review_v019_a2 import ReviewUserProfileDialog
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation
    provider=LocalUserProfileIdentityProvider();user=provider.current_identity()
    if user is None:
        if ReviewUserProfileDialog(parent).exec_policy()!=QDialog.DialogCode.Accepted:return
        user=provider.current_identity()
    if user is None:return
    scope=_scope(snap,part)
    dialog=QDialog(parent);dialog.setWindowTitle('Registrer merknad – '+scope)
    dialog.resize(620,350);layout=QVBoxLayout(dialog)
    label=QLabel(scope,dialog);label.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(label)
    kind=QComboBox(dialog)
    for title,key in (('Merknad','note'),('Avvik','deviation'),('Spørsmål / avklaring','question'),('Oppfølging','follow_up')):
        kind.addItem(title,key)
    layout.addWidget(kind)
    body=QPlainTextEdit(dialog);body.setPlaceholderText('Faglig merknad (ikke depotgodkjenning)');layout.addWidget(body)
    box=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,dialog)
    box.button(QDialogButtonBox.StandardButton.Save).setText("Lagre");box.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
    layout.addWidget(box);box.rejected.connect(dialog.reject)
    def save():
        try:
            current=guard()
            record_depot_annotation(current.report_path,annotation_type=kind.currentData(),text=body.toPlainText(),
                user=user,view_id='analysis',target_type='analysis_area',target_id=note_target(part),
                target_label=scope,expected_report_sha256=sha)
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
            QMessageBox.warning(dialog,'Merknad',str(exc));return
        dialog.accept()
    box.accepted.connect(save);body.setFocus()
    try:return exec_guided(dialog,"review_note",owner=parent)
    finally:dialog.deleteLater()


def history_records(store,part):
    """Raw original ledger events; do not imply current or verified assessment."""
    from app.analysis_annotations_v027_a4 import parse_target
    scope='part:'+part if part else 'extract'
    for item in reversed(store['annotations']):
        target=item.get('target') or {}; parsed=parse_target(target.get('target_id'))
        assessment=item.get('assessment') or {}
        collection=item.get('collection') or {}
        if part and not ((parsed and parsed.scope==scope) or
                         (target.get('target_type')=='archive_part' and target.get('target_id')==part) or
                         assessment.get('part')==part or collection.get('scope')==scope):
            continue
        yield item


def open_history(parent,snap,part):
    from noark5_workflow.analysis.depot_annotations import load_depot_annotations
    store=load_depot_annotations(snap.report_path)
    dialog=QDialog(parent);dialog.setWindowTitle('Merknadshistorikk – '+_scope(snap,part))
    dialog.resize(800,600);layout=QVBoxLayout(dialog)
    label=QLabel('Opprinnelige hendelser i rapportbundet merknadsregister, også lukkede. Ikke gjeldende vedtak.',dialog)
    label.setWordWrap(True);layout.addWidget(label)
    body=QPlainTextEdit(dialog);body.setReadOnly(True)
    rows=[]
    for event in history_records(store,part):
        target=event.get('target') or {};user=event.get('user') or {}
        rows.append(f"{event.get('created_at','')} · {event.get('annotation_type','')} · {event.get('status','')}\n"
                    f"{target.get('target_label','')} · {user.get('display_name') or user.get('name','')}\n{event.get('text','')}")
    body.setPlainText('\n\n'.join(rows) if rows else 'Ingen lagrede hendelser i valgt omfang.')
    layout.addWidget(body)
    buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Close,dialog);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText("Lukk")
    try:return exec_guided(dialog,"review_note_history",owner=parent)
    finally:dialog.deleteLater()
