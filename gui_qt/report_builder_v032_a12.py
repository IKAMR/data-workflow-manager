"""Report LEGO editor used by the existing depot-profile dialog."""
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QComboBox,QCheckBox,
                               QListWidget,QListWidgetItem,QPushButton,QPlainTextEdit,QTextBrowser,QLabel,QSplitter,QScrollArea)
from PySide6.QtCore import Qt
from app import report_profiles_v032_a12 as model
from noark5_workflow.reporting.report_composition_v032_a8 import MODULES,DETAIL_MODULES
from html import escape
from copy import deepcopy


class ReportBuilder(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.profile=None;self.rows={};self.loading=True;self.host=parent
        outer=QVBoxLayout(self)
        row=QHBoxLayout();outer.addLayout(row)
        self.scope=QComboBox(self);self.level=QComboBox(self)
        for key,title in [('ks','KS-rapport'),('depot','Depotrapport'),('internal','Intern pakke')]:self.scope.addItem(title,key)
        for key in model.LEVELS:self.level.addItem(model.LEVEL_LABELS[key],key)
        self.scope.setCurrentIndex(1);self.level.setCurrentIndex(1)
        row.addWidget(QLabel('Rapporttype'));row.addWidget(self.scope,1)
        row.addWidget(QLabel('Omfang'));row.addWidget(self.level,1)
        self.reset=QPushButton('Tilbakestill variant til Default',self);row.addWidget(self.reset)
        self.reset.clicked.connect(self.reset_variant)
        split=QSplitter(Qt.Orientation.Horizontal,self);outer.addWidget(split,1)
        scroll=QScrollArea(split);scroll.setWidgetResizable(True);body=QWidget(scroll);scroll.setWidget(body);form=QFormLayout(body)
        self.header=QComboBox();self.logo=QComboBox();self.term=QComboBox()
        for key,title in [('small','Kompakt'),('medium','Normal'),('full','Detaljert')]:self.header.addItem(title,key)
        for key,title in [('wide','Bred logo'),('compact','Smal logo'),('none','Ingen logo')]:self.logo.addItem(title,key)
        for key,title in model.TERMS.items():self.term.addItem(title,key)
        form.addRow('Rapporthode',self.header);form.addRow('Logo på førsteside',self.logo);form.addRow('Begrep i rapporthode',self.term)
        form.addRow(QLabel('Ingress – teknisk status og utkaststatus følger alltid.'))
        self.top=QListWidget();self.top.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.top.setMinimumHeight(150);form.addRow('Vis / dra for rekkefølge',self.top)
        self.intro=QPlainTextEdit();self.intro.setMaximumHeight(85)
        self.intro.setPlaceholderText('Valgfri generell innledning. Ikke en beslutning eller jobbsærskilt tekst.')
        form.addRow('Standard ingress',self.intro)
        self.sections={};self.details={};self.formats={};self.annexes={}
        form.addRow(QLabel('Hoveddokument – kapitler'))
        for key,(title,annex) in MODULES.items():
            cb=QCheckBox(title);self.sections[key]=cb;form.addRow(cb)
        form.addRow(QLabel('Detaljmoduler'))
        for key,title in DETAIL_MODULES.items():
            cb=QCheckBox(title);self.details[key]=cb;form.addRow(cb)
        form.addRow(QLabel('Vedlegg i leveransen (uavhengig av hovedkapitler)'))
        for key,title in model.ANNEXES.items():
            cb=QCheckBox('Vedlegg '+key+' – '+title);self.annexes[key]=cb;form.addRow(cb)
        form.addRow(QLabel('Utdata / vedlegg E – komplett register følger alltid maskinlesbart'))
        for key,title in [('pdf','PDF'),('docx','Word'),('odt','LibreOffice (ODT)')]:
            cb=QCheckBox(title);self.formats[key]=cb;form.addRow(cb)
        self.pdf_e=QCheckBox('Vedlegg E i PDF');self.edit_e=QCheckBox('Vedlegg E i Word/ODT')
        form.addRow(self.pdf_e);form.addRow(self.edit_e)
        self.preview=QTextBrowser(split);self.preview.setOpenExternalLinks(False);self.preview.setOpenLinks(False)
        self.preview.setStyleSheet('QTextBrowser {background:white;color:#20313e;}')
        split.addWidget(scroll);split.addWidget(self.preview);split.setSizes([500,500])
        self.scope.currentIndexChanged.connect(self.show_variant);self.level.currentIndexChanged.connect(self.show_variant)
        for box in (self.header,self.logo,self.term):box.currentIndexChanged.connect(self.changed)
        for box in (*self.sections.values(),*self.details.values(),*self.annexes.values(),*self.formats.values(),self.pdf_e,self.edit_e):box.toggled.connect(self.changed)
        self.intro.textChanged.connect(self.changed);self.top.itemChanged.connect(self.changed)
        self.top.model().rowsMoved.connect(self.changed)

    def key(self):
        return model.variant_key(self.scope.currentData(),self.level.currentData())

    def load(self,profile):
        self.profile=profile
        self.rows=deepcopy(profile.report_variants)
        for w in (self.header,self.logo,self.term,self.top,self.intro,self.reset,self.pdf_e,self.edit_e,*self.sections.values(),*self.details.values(),*self.annexes.values(),*self.formats.values()):w.setEnabled(not profile.is_template)
        self.show_variant()

    def show_variant(self,*_):
        self.loading=True
        try:
            data=self.rows.get(self.key(),model.defaults(self.level.currentData()))
            for widget,key in ((self.header,'header'),(self.logo,'logo_style'),(self.term,'term')):
                widget.setCurrentIndex(widget.findData(data[key]))
            for widgets,key in ((self.sections,'sections'),(self.details,'detail_modules'),(self.annexes,'annexes'),(self.formats,'formats')):
                for k,w in widgets.items():w.setChecked(k in data[key])
            self.pdf_e.setChecked(data['pdf_full_findings']);self.edit_e.setChecked(data['editable_full_findings'])
            self.intro.setPlainText(data['intro'])
            self.top.clear()
            for k in data['top']+[k for k in model.TOP if k not in data['top']]:
                item=QListWidgetItem(model.TOP[k]);item.setData(Qt.ItemDataRole.UserRole,k)
                item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsDragEnabled)
                item.setCheckState(Qt.CheckState.Checked if k in data['top'] else Qt.CheckState.Unchecked)
                self.top.addItem(item)
        finally:self.loading=False
        self.render_preview(data)

    def current(self):
        return model.validate_variant(dict(header=self.header.currentData(),logo_style=self.logo.currentData(),
            term=self.term.currentData(),intro=self.intro.toPlainText(),
            top=[self.top.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.top.count()) if self.top.item(i).checkState()==Qt.CheckState.Checked],
            annexes=[k for k,w in self.annexes.items() if w.isChecked()],sections=[k for k,w in self.sections.items() if w.isChecked()],detail_modules=[k for k,w in self.details.items() if w.isChecked()],
            formats=[k for k,w in self.formats.items() if w.isChecked()],
            pdf_full_findings=self.pdf_e.isChecked() and self.formats['pdf'].isChecked(),
            editable_full_findings=self.edit_e.isChecked() and (self.formats['docx'].isChecked() or self.formats['odt'].isChecked())))

    def changed(self,*_):
        if self.loading or self.profile is None or self.profile.is_template:return
        try:
            data=self.current();self.rows[self.key()]=data;self.render_preview(data)
        except ValueError as exc:self.preview.setPlainText(str(exc))

    def reset_variant(self):
        self.rows.pop(self.key(),None);self.show_variant()

    def render_preview(self,data):
        # Purely illustrative. Actual report previews remain in FrozenReportDialog.
        from noark5_workflow.reporting.report_composition_v032_a8 import logo_html
        try:
            logo=self.host._report_preview_logo(data['logo_style'])
        except (AttributeError,ValueError,OSError,RuntimeError):logo=b''
        top=''.join('<p><b>'+escape(model.TOP[k])+':</b> Eksempel – fra valgt jobb</p>' for k in data['top'])
        self.preview.setHtml('<html><body>'+logo_html(logo,'Depotlogo')+
            '<h2>'+escape(self.scope.currentText())+' – UTKAST</h2><p><b>EKSEMPEL – ikke faktiske kontrollresultater</b></p>'+
            '<p><b>'+escape(model.TERMS[data['term']])+':</b> lagret teknisk status · valgt fagstatus</p>'+
            '<p>'+escape(data['intro']).replace('\n','<br>')+'</p>'+top+'<hr><h3>Hoveddokument</h3>'+
            ''.join('<p>'+escape(MODULES[k][0])+'</p>' for k in data['sections'])+
            '<h3>Detaljer / vedlegg</h3>'+''.join('<p>'+escape(DETAIL_MODULES[k])+'</p>' for k in data['detail_modules'])+
            '<h3>Valgte vedlegg</h3>'+''.join('<p>'+escape(k+' – '+model.ANNEXES[k])+'</p>' for k in data['annexes'])+'<p>HTML og komplett maskinlesbart register følger alltid.</p></body></html>')
