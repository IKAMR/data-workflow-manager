"""Shared extension to the existing depot/report builder, and job overrides."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,
    QCheckBox,QListWidget,QListWidgetItem,QPushButton,QDialogButtonBox,QMessageBox)
from app import report_layout_v032_a27 as model
from app import report_text_resources_v032_a25 as resources
from .report_text_resources_v032_a25 import TextResourcesDialog


class LayoutDialog(QDialog):
    def __init__(self,parent,data,owner=''):
        super().__init__(parent)
        self.setWindowTitle('Rapportbygger – rekkefølge, tekster og mal')
        self.resize(850,700);self.setSizeGripEnabled(True)
        self.data=model.validate(data);self.owner=owner
        outer=QVBoxLayout(self)
        note=QLabel('Identitet, utkaststatus, samlet vurdering, register og manifest beholdes. Kapitler som deler grunnlag flyttes samlet. Dra for rekkefølge.',self)
        note.setWordWrap(True);outer.addWidget(note)
        self.template=QComboBox(self)
        for key,label in model.TEMPLATES.items():self.template.addItem(label,key)
        self.template.setCurrentIndex(self.template.findData(self.data['template']))
        outer.addWidget(QLabel('Presentasjonsmal',self));outer.addWidget(self.template)
        self.ordered=QCheckBox('Bruk tilpasset kapittelrekkefølge og plasser tekster ved R-gruppen',self)
        self.ordered.setChecked(bool(self.data['order']));outer.addWidget(self.ordered)
        self.chapters=QListWidget(self);self.chapters.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        for key in self.data['order'] or model.GROUPS:
            item=QListWidgetItem(key+' · '+model.GROUPS[key]);item.setData(Qt.ItemDataRole.UserRole,key)
            self.chapters.addItem(item)
        self.chapters.setEnabled(self.ordered.isChecked());self.ordered.toggled.connect(self.chapters.setEnabled)
        outer.addWidget(self.chapters,2)
        outer.addWidget(QLabel('Tekstressurser – eksakt revisjon, dra for rekkefølge innen valgt R-gruppe',self))
        self.refs=QListWidget(self);self.refs.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        outer.addWidget(self.refs,2)
        bar=QHBoxLayout();outer.addLayout(bar)
        choose=QPushButton('Velg fra tekstregister …',self);choose.clicked.connect(self.choose);bar.addWidget(choose)
        remove=QPushButton('Fjern valgt binding',self);remove.clicked.connect(self.remove);bar.addWidget(remove)
        bar.addStretch()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel,self)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Bruk oppsett')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
        buttons.accepted.connect(self.finish);buttons.rejected.connect(self.reject);outer.addWidget(buttons)
        self.reload(self.data['texts'])

    def refs_value(self):
        return [self.refs.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.refs.count())]

    def reload(self,refs):
        rows,missing=model.load_references(refs)
        by_id={r['data']['resource_id']:r for r in rows}
        self.refs.clear()
        for ref in refs:
            r=by_id.get(ref['resource_id'])
            label=(f"{r['name']} · {r['data']['module']} · rev. {ref['revision']}" if r else
                   f"Mangler eksakt revisjon: {ref['resource_id']} · rev. {ref['revision']}")
            item=QListWidgetItem(label);item.setData(Qt.ItemDataRole.UserRole,ref);self.refs.addItem(item)

    def choose(self):
        try:
            previous=self.refs_value()
            rows,missing=model.load_references(previous)
            dialog=TextResourcesDialog(self,self.owner,rows,selection_only=True)
            if dialog.exec()!=QDialog.DialogCode.Accepted:return
            # Preserve existing order. Missing bindings remain until explicit removal.
            chosen=model.references(dialog.selected)
            by_id={r['resource_id']:r for r in chosen}
            missing_ids={r['resource_id'] for r in missing}
            ordered=[]
            for ref in previous:
                rid=ref['resource_id']
                if rid in by_id:ordered.append(by_id.pop(rid))
                elif rid in missing_ids:ordered.append(ref)
            ordered+=list(by_id.values())
            self.reload(model.validate(dict(model.defaults(),texts=ordered))['texts'])
        except (OSError,ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Rapportoppsett',str(exc))

    def remove(self):
        i=self.refs.currentRow()
        if i>=0:self.refs.takeItem(i)

    def finish(self):
        try:
            self.data=model.validate({'template':self.template.currentData(),
                'order':[self.chapters.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.chapters.count())] if self.ordered.isChecked() else [],
                'texts':self.refs_value()})
        except ValueError as exc:QMessageBox.warning(self,'Rapportoppsett',str(exc));return
        self.accept()
