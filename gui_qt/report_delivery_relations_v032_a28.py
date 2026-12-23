"""Job-local delivery context editor. No discovery/import of other packages."""
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QHBoxLayout,QLabel,QComboBox,
    QLineEdit,QPushButton,QTableWidget,QTableWidgetItem,QDialogButtonBox,QMessageBox,QHeaderView)
from PySide6.QtCore import Qt
from app import report_delivery_relations_v032_a28 as model


class DeliveryRelationsDialog(QDialog):
    def __init__(self,parent,data):
        super().__init__(parent)
        self.setWindowTitle('Leveransekontekst – migrering, relasjoner og dokumentversjoner')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        self.setSizeGripEnabled(True);self.resize(1050,700)
        self.data=None
        layout=QVBoxLayout(self)
        info=QLabel('Registrer bare dokumenterte opplysninger. Kildehenvisning kan være journal-ID, leveransedokument eller annen entydig referanse. DWM leser ikke andre uttrekk og kontrollerer ikke disse referansene automatisk. Lagre offentliggjør ingenting.',self)
        info.setWordWrap(True);layout.addWidget(info)
        form=QFormLayout();layout.addLayout(form)
        self.base=self.combo(model.BASES,data['base'])
        self.base_reference=QLineEdit(data['base_reference'],self)
        form.addRow('Kildebase',self.base);form.addRow('Kildehenvisning',self.base_reference)
        self.migration={}
        for key,title in [('method','Migrering / uttrekksmetode'),('actor','Aktør / leverandør'),('date','Dato (ÅÅÅÅ-MM-DD)'),('reference','Kildehenvisning')]:
            field=QLineEdit(data['migration'][key],self);field.setMaxLength(10 if key=='date' else 500)
            self.migration[key]=field;form.addRow(title,field)
        self.related=self.table(layout,'Relaterte uttrekk (Noark, HIST, SIARD m.m.)',
            ('Type','Leveranse-/uttrekks-ID (ev. Work-UID)','Relasjon til dette uttrekket','Kildehenvisning'),
            ('kind','identity','relation','reference'),{0:model.KINDS,2:model.RELATIONS},data['related'])
        self.versions=self.table(layout,'Dokumentversjoner (ikke filopptelling)',
            ('Rolle','Beskrivelse','Kildehenvisning'),('role','description','reference'),{0:model.VERSIONS},data['versions'])
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,self)
        buttons.accepted.connect(self.finish);buttons.rejected.connect(self.reject);layout.addWidget(buttons)

    def combo(self,choices,current):
        widget=QComboBox(self)
        for k,title in choices.items():widget.addItem(title,k)
        if current:widget.setCurrentIndex(widget.findData(current))
        return widget

    def table(self,layout,title,headers,keys,choices,rows):
        layout.addWidget(QLabel(title,self))
        table=QTableWidget(0,len(headers),self);table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table,1)
        def add(row=None):
            if table.rowCount()>=50:return
            n=table.rowCount();table.insertRow(n)
            for c,k in enumerate(keys):
                value=(row or {}).get(k,'')
                if c in choices:table.setCellWidget(n,c,self.combo(choices[c],value))
                else:table.setItem(n,c,QTableWidgetItem(value))
        for row in rows:add(row)
        bar=QHBoxLayout();layout.addLayout(bar)
        a=QPushButton('Legg til rad',self);a.clicked.connect(lambda:add());bar.addWidget(a)
        r=QPushButton('Fjern valgt rad',self);r.clicked.connect(lambda:table.removeRow(table.currentRow()) if table.currentRow()>=0 else None);bar.addWidget(r)
        bar.addStretch()
        return table

    def rows(self,table,keys):
        rows=[]
        for r in range(table.rowCount()):
            rows.append({k:table.cellWidget(r,c).currentData() if table.cellWidget(r,c) else table.item(r,c).text()
                         for c,k in enumerate(keys)})
        return rows

    def finish(self):
        try:
            self.data=model.validate({'base':self.base.currentData(),'base_reference':self.base_reference.text(),
                'migration':{k:w.text() for k,w in self.migration.items()},
                'related':self.rows(self.related,('kind','identity','relation','reference')),
                'versions':self.rows(self.versions,('role','description','reference'))})
        except ValueError as exc:
            QMessageBox.warning(self,'Leveransekontekst',str(exc));return
        self.accept()
