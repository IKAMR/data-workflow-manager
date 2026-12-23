"""Paged exact XML structure search, inside the existing A48 viewer."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QLineEdit,
    QComboBox,QCheckBox,QPushButton,QTreeWidget,QTreeWidgetItem,QPlainTextEdit)
from app import xml_insight_v032_a35 as data


class XmlSearch(QWidget):
    def __init__(self, dialog, *, version='',scope_id=''):
        super().__init__(dialog)
        self.dialog=dialog;self.params=None;self.result=None
        outer=QVBoxLayout(self)
        hint=QLabel('Kombiner element, verdi, M-ID og eksakt system-ID for arkivobjektet. M-ID gjelder valgt XSD-versjon, ikke historisk testdekning. Treff er XML-elementer, ikke feil.',self)
        hint.setWordWrap(True);outer.addWidget(hint)
        grid=QGridLayout();outer.addLayout(grid)
        self.element=QLineEdit(self);self.element.setPlaceholderText('f.eks. arkivdelstatus')
        self.value=QLineEdit(self);self.value.setPlaceholderText('f.eks. Aktiv periode')
        self.mid=QLineEdit(self);self.mid.setPlaceholderText('f.eks. M053');self.mid.setMaxLength(4)
        self.scope=QLineEdit(self);self.scope.setPlaceholderText('Eksakt system-ID for arkivdel eller annet objekt');self.scope.setText(scope_id)
        for i,(label,w) in enumerate((('XML-element',self.element),('Verdi',self.value),('M-ID',self.mid),('Avgrens til system-ID',self.scope))):
            grid.addWidget(QLabel(label,self),i//2,(i%2)*2);grid.addWidget(w,i//2,(i%2)*2+1)
            w.returnPressed.connect(self.search)
        self.version=QComboBox(self);self.version.addItem('Velg Noark-versjon','')
        for v in ('3.1','4.0','5.0'):self.version.addItem(v,v)
        self.version.setCurrentIndex(max(0,self.version.findData(version)))
        self.kind=QComboBox(self);self.kind.addItem('Alle objektnivåer','')
        for name in data.KINDS:self.kind.addItem(name,name)
        self.exact=QCheckBox('Eksakt verdi (store/små bokstaver)',self)
        grid.addWidget(self.version,2,0);grid.addWidget(self.kind,2,1);grid.addWidget(self.exact,2,2)
        go=QPushButton('Søk i XML',self);grid.addWidget(go,2,3);go.clicked.connect(self.search)
        self.table=QTreeWidget(self);self.table.setRootIsDecorated(False);self.table.setAlternatingRowColors(True)
        self.table.setHeaderLabels(('Element','Verdi (forhåndsvisning)','Objektsti','Kildelinje'))
        for i,w in enumerate((170,260,460,90)):self.table.setColumnWidth(i,w)
        outer.addWidget(self.table,1)
        self.detail=QPlainTextEdit(self);self.detail.setReadOnly(True);self.detail.setMaximumHeight(100);outer.addWidget(self.detail)
        self.table.currentItemChanged.connect(self.selected)
        self.table.itemDoubleClicked.connect(self.open)
        nav=QHBoxLayout();outer.addLayout(nav)
        self.prev=QPushButton('← Forrige side',self);self.next=QPushButton('Neste side →',self)
        self.count=QLabel('',self);self.count.setWordWrap(True)
        self.open_btn=QPushButton('Vis valgt element i XML-kontekst …',self)
        for w in (self.prev,self.count,self.next,self.open_btn):nav.addWidget(w)
        self.prev.clicked.connect(lambda:self.load(self.result['page']-1))
        self.next.clicked.connect(lambda:self.load(self.result['page']+1))
        self.open_btn.clicked.connect(self.open)
        self.prev.setEnabled(False);self.next.setEnabled(False);self.open_btn.setEnabled(False)

    def search(self):
        self.params=dict(element=self.element.text().strip(),value=self.value.text(),exact=self.exact.isChecked(),
            system_id=self.scope.text().strip(),scope_kind=self.kind.currentData(),mid=self.mid.text().strip(),version=self.version.currentData())
        self.result=None;self.table.clear();self.detail.clear();self.count.setText('Søker …')
        self.prev.setEnabled(False);self.next.setEnabled(False)
        self.load(0)

    def load(self,page):
        index=self.dialog.index;params=dict(self.params)
        self.dialog._run(lambda c,p:data.search_page(index,**params,page=page,cancelled=c),self.display)

    def display(self,result):
        self.result=result;self.table.clear()
        for row in result['rows']:
            item=QTreeWidgetItem([row['label'],row['value'],row['path'],str(row['line'])])
            item.setData(0,Qt.ItemDataRole.UserRole,row)
            self.table.addTopLevelItem(item)
        self.count.setText(f"{result['total']:,} elementer · side {result['page']+1} av {max(1,(result['total']+data.PAGE-1)//data.PAGE)}")
        self.prev.setEnabled(result['page']>0);self.next.setEnabled((result['page']+1)*data.PAGE<result['total'])
        if self.table.topLevelItemCount():self.table.setCurrentItem(self.table.topLevelItem(0))

    def selected(self,*_):
        item=self.table.currentItem();row=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        self.open_btn.setEnabled(bool(row));self.detail.setPlainText(row['path']+'\n'+row['value'] if row else '')

    def open(self,*_):
        item=self.table.currentItem()
        if item:self.dialog.show_xml_node(item.data(0,Qt.ItemDataRole.UserRole)['id'])
