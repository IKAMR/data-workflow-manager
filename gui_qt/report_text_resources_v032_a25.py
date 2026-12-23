"""Report text resource management using the existing portable profile format."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QListWidget, QListWidgetItem, QLabel, QLineEdit, QComboBox, QPlainTextEdit,
    QPushButton, QDialogButtonBox, QFileDialog, QMessageBox)
from app import reusable_profiles_v032_a11 as profiles
from app import report_text_resources_v032_a25 as resources


class TextEditor(QDialog):
    def __init__(self,parent,owner,previous=None):
        super().__init__(parent)
        self.setWindowTitle('Ny tekstressurs' if previous is None else 'Ny revisjon av tekstressurs')
        self.resize(740,600)
        self.previous=previous
        data=previous['data'] if previous else {}
        layout=QVBoxLayout(self);form=QFormLayout();layout.addLayout(form)
        self.title=QLineEdit(previous['name'] if previous else '',self)
        self.owner=QLineEdit(data.get('owner',owner),self)
        self.module=QComboBox(self);self.module.addItems(resources.MODULES)
        self.module.setCurrentText(data.get('module','R05'))
        self.language=QComboBox(self);self.language.addItems(resources.LANGUAGES)
        self.language.setCurrentText(data.get('language','nb-NO'))
        self.category=QComboBox(self)
        for key,label in zip(resources.CATEGORIES,('Standardtekst','Systemtekst','Depottekst','Brevtekst')):
            self.category.addItem(label,key)
        self.category.setCurrentIndex(max(0,self.category.findData(data.get('category','standard'))))
        self.body=QPlainTextEdit(data.get('body',''),self)
        for title,w in (('Navn',self.title),('Eier/organisasjon',self.owner),('R-modul',self.module),('Språk',self.language),('Kategori',self.category),('Tekst',self.body)):
            form.addRow(title,w)
        rule=data.get('rule',{})
        self.rule_op=QComboBox(self)
        for key,label in (('', 'Ingen regel'),('present','Feltet er oppgitt'),('missing','Feltet mangler'),
                          ('equals','Feltet er lik'),('not_equals','Feltet er ulik')):
            self.rule_op.addItem(label,key)
        self.rule_field=QComboBox(self);self.rule_field.addItems(resources.FIELDS)
        self.rule_field.setCurrentText(rule.get('field',resources.FIELDS[0]))
        self.rule_value=QLineEdit(rule.get('value',''),self)
        self.rule_op.setCurrentIndex(max(0,self.rule_op.findData(rule.get('operator',''))))
        form.addRow('Ta med når',self.rule_op);form.addRow('Regelfelt',self.rule_field)
        form.addRow('Eksakt verdi',self.rule_value)
        def update_rule(*_):
            op=self.rule_op.currentData()
            self.rule_field.setEnabled(bool(op))
            self.rule_value.setEnabled(op in ('equals','not_equals'))
        self.rule_op.currentIndexChanged.connect(update_rule);update_rule()
        note=QLabel('Ren standardtekst, ikke et vedtak. Bruk {{felt}} for dynamiske felt. Regelen styrer bare tekstforslaget. Lik/ulik sammenlignes eksakt og skiller store/små bokstaver. Manglende grunnlag gir ikke treff på lik/ulik. Tillatte felt: '+', '.join(resources.FIELDS),self)
        note.setWordWrap(True);layout.addWidget(note)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,self)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText('Lagre revisjon')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)

    def values(self):
        return dict(label=self.title.text(), owner=self.owner.text(), body=self.body.toPlainText(),
                    module=self.module.currentText(),language=self.language.currentText(),
                    category=self.category.currentData(),
                    rule=(dict(field=self.rule_field.currentText(),operator=self.rule_op.currentData(),
                               value=self.rule_value.text() if self.rule_op.currentData() in ('equals','not_equals') else '')
                          if self.rule_op.currentData() else None))


class TextResourcesDialog(QDialog):
    def __init__(self,parent,owner,selected=(),*,selection_only=False):
        super().__init__(parent)
        self.setWindowTitle('Standardtekster – ressursregister')
        self.resize(860,570);self.setSizeGripEnabled(True)
        self.store=resources.TextResources();self.owner=owner;self.rows={}
        self.selected=list(selected)
        self.selected_keys={resources.key(row) for row in selected}
        layout=QVBoxLayout(self)
        note=QLabel('Velg de konkrete tekstrevisjonene du vil ta med i dette utkastet. Tidligere revisjoner beholdes. Dynamiske felt og regler gir forslag som må kontrolleres og bekreftes før rapportgenerering.',self)
        note.setWordWrap(True);layout.addWidget(note)
        self.items=QListWidget(self);layout.addWidget(self.items,2)
        self.preview=QPlainTextEdit(self);self.preview.setReadOnly(True);layout.addWidget(self.preview,1)
        self.items.currentItemChanged.connect(self.show_text)
        bar=QHBoxLayout();layout.addLayout(bar)
        for title,fn in (() if selection_only else (('Ny tekst …',self.new),('Ny revisjon …',self.revise),('Importer …',self.import_row),('Eksporter valgt …',self.export_row))):
            b=QPushButton(title,self);b.clicked.connect(fn);bar.addWidget(b)
        bar.addStretch()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel,self)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Bruk valgte tekster')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Avbryt')
        buttons.accepted.connect(self.accept_selection);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.reload(self.selected_keys)

    def checked(self):
        return {self.items.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.items.count())
                if self.items.item(i).checkState()==Qt.CheckState.Checked}

    def reload(self,checked):
        rows,errors=self.store.list()
        self.rows=rows
        self.items.clear()
        for key,row in sorted(rows.items(),key=lambda item:(item[1]['name'].casefold(),-item[1]['data']['revision'],item[0])):
            d=row['data']
            item=QListWidgetItem(f"{row['name']} · {d['module']} · {d['language']} · rev. {d['revision']}"+(' · forslag' if resources.needs_resolution(row) else ''),self.items)
            item.setData(Qt.ItemDataRole.UserRole,key)
            item.setCheckState(Qt.CheckState.Checked if key in checked else Qt.CheckState.Unchecked)
        if errors:QMessageBox.warning(self,'Tekstressurser','Enkelte revisjoner kunne ikke leses. De er ikke endret.')
        if self.items.count():self.items.setCurrentRow(0)

    def current(self):
        item=self.items.currentItem()
        return self.rows.get(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def show_text(self,*_):
        row=self.current()
        if row:
            d=row['data']
            self.preview.setPlainText(d['owner']+' · '+d['language']+' · '+d['category']+'\n'+
                ('Regel: '+str(d['rule'])+'\n' if 'rule' in d else '')+'\n'+d['body'])
        else:self.preview.clear()

    def edit(self,previous=None):
        editor=TextEditor(self,self.owner,previous)
        if editor.exec()!=QDialog.DialogCode.Accepted:return
        values=editor.values()
        try:
            checked=self.checked()
            if previous:row=self.store.revise(previous,**values)
            else:
                row=resources.make(**values);self.store.save(row)
            self.reload(checked)
            for i in range(self.items.count()):
                if self.items.item(i).data(Qt.ItemDataRole.UserRole)==resources.key(row):
                    self.items.setCurrentRow(i);break
        except (OSError,ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Tekstressurs',str(exc))

    def new(self):
        self.edit()

    def revise(self):
        row=self.current()
        if row:self.edit(row)

    def import_row(self):
        try:
            path,_=QFileDialog.getOpenFileName(self,'Importer tekstressurs','','DWM-profil (*.json)')
            if not path:return
            row=profiles.read(path,resources.KIND)
            if QMessageBox.question(self,'Importer tekstressurs','Lagre denne eksakte revisjonen? Eksisterende revisjoner overskrives ikke.')!=QMessageBox.StandardButton.Yes:return
            checked=self.checked();self.store.save(row);self.reload(checked)
        except (OSError,ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Import',str(exc))

    def export_row(self):
        row=self.current()
        if not row:return
        try:
            path,_=QFileDialog.getSaveFileName(self,'Eksporter tekstressurs','','DWM-profil (*.json)')
            if not path:return
            if Path(path).suffix.lower()!='.json':path+='.json'
            from noark5_workflow.reporting.qa_complete_report_v023_a13 import _safe_destination
            target=_safe_destination(Path(self.parent().work).resolve(),path)
            if target.is_relative_to(self.store.directory.resolve()):
                raise ValueError('Eksport må lagres utenfor tekstressursregisteret.')
            if target.exists() or target.is_symlink():
                raise ValueError('Velg et nytt filnavn; eksport overskriver ikke eksisterende filer.')
            from tempfile import TemporaryDirectory
            from hashlib import sha256
            from app.user_data_v032_a13 import _copy_new
            with TemporaryDirectory(prefix='.dwm-text-export-',dir=target.parent) as tmp:
                source=Path(tmp)/'resource.json'
                profiles.write(source,row,resources.KIND)
                _copy_new(source,target,sha256(source.read_bytes()).hexdigest())
            QMessageBox.information(self,'Eksport','Revisjonen er eksportert. Kontroller teksten før deling.')
        except (OSError,ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Eksport',str(exc))

    def accept_selection(self):
        try:
            selected=[self.rows[self.items.item(i).data(Qt.ItemDataRole.UserRole)] for i in range(self.items.count())
                if self.items.item(i).checkState()==Qt.CheckState.Checked]
            resources.validate_selection(selected)
            self.selected=selected
            self.accept()
        except (ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Standardtekster',str(exc))
