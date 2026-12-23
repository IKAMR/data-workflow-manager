"""Report LEGO editor used by the existing depot-profile dialog."""
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QComboBox,QCheckBox,
                               QListWidget,QListWidgetItem,QPushButton,QPlainTextEdit,QTextBrowser,QLabel,QSplitter,QScrollArea,QInputDialog)
from PySide6.QtCore import Qt
from app import report_profiles_v032_a12 as model
from app import report_layout_v032_a27 as layout_model
from noark5_workflow.reporting.report_composition_v032_a8 import MODULES,DETAIL_MODULES
from html import escape
from copy import deepcopy


class ReportBuilder(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.profile=None;self.rows={};self.loading=True;self.host=parent;self.layout_data=layout_model.defaults()
        outer=QVBoxLayout(self)
        row=QHBoxLayout();outer.addLayout(row)
        self.level=QComboBox(self)
        self.legacy_copy=QPushButton('Kopier tidligere oppsett …',self);row.addWidget(self.legacy_copy)
        self.legacy_copy.clicked.connect(self.copy_legacy)
        for key in model.LEVELS:self.level.addItem(model.LEVEL_LABELS[key],key)
        self.level.setCurrentIndex(1)
        row.addWidget(QLabel('Omfang'));row.addWidget(self.level,1)
        self.reset=QPushButton('Tilbakestill variant til Default',self);row.addWidget(self.reset)
        self.reset.clicked.connect(self.reset_variant)
        self.legacy_status=QLabel(self);self.legacy_status.setWordWrap(True);outer.addWidget(self.legacy_status)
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
        self.layout_button=QPushButton('Kapittelrekkefølge, tekster og mal …',self)
        self.layout_button.clicked.connect(self.edit_layout);form.addRow(self.layout_button)
        self.layout_status=QLabel(self);self.layout_status.setWordWrap(True);form.addRow(self.layout_status)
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
        form.addRow(QLabel('Utdata – HTML og maskinlesbart register følger alltid. PDF, DOCX og ODT er valgfrie.'))
        for key,title in [('pdf','PDF'),('docx','Word'),('odt','LibreOffice (ODT)')]:
            cb=QCheckBox(title);self.formats[key]=cb;form.addRow(cb)
        self.pdf_e=QCheckBox('Vedlegg E i PDF');self.edit_e=QCheckBox('Vedlegg E i Word/ODT')
        form.addRow(self.pdf_e);form.addRow(self.edit_e)
        self.preview=QTextBrowser(split);self.preview.setOpenExternalLinks(False);self.preview.setOpenLinks(False)
        self.preview.setStyleSheet('QTextBrowser {background:white;color:#20313e;}')
        split.addWidget(scroll);split.addWidget(self.preview);split.setSizes([500,500])
        self.level.currentIndexChanged.connect(self.show_variant)
        for box in (self.header,self.logo,self.term):box.currentIndexChanged.connect(self.changed)
        for box in (*self.sections.values(),*self.details.values(),*self.annexes.values(),*self.formats.values(),self.pdf_e,self.edit_e):box.toggled.connect(self.changed)
        self.intro.textChanged.connect(self.changed);self.top.itemChanged.connect(self.changed)
        self.top.model().rowsMoved.connect(self.changed)

    def key(self):
        return model.variant_key(model.REPORT_SCOPE,self.level.currentData())

    def load(self,profile):
        self.profile=profile
        self.rows=deepcopy(profile.report_variants)
        for w in (self.header,self.logo,self.term,self.top,self.intro,self.reset,self.layout_button,self.pdf_e,self.edit_e,*self.sections.values(),*self.details.values(),*self.annexes.values(),*self.formats.values()):w.setEnabled(not profile.is_template)
        self.show_variant()

    def show_variant(self,*_):
        self.loading=True
        try:
            from dataclasses import replace
            profile=replace(self.profile,report_variants=self.rows) if self.profile else None
            level=self.level.currentData()
            candidates=model.legacy_variants(profile,level)
            self.legacy_copy.setEnabled(bool(candidates) and not (profile and profile.is_template))
            self.legacy_status.setText('Ulike tidligere oppsett. Velg eksplisitt hvilket du vil kopiere; Default brukes inntil da.' if model.legacy_conflict(profile,level) else '')
            data=model.variant(profile,model.REPORT_SCOPE,level)
            for widget,key in ((self.header,'header'),(self.logo,'logo_style'),(self.term,'term')):
                widget.setCurrentIndex(widget.findData(data[key]))
            for widgets,key in ((self.sections,'sections'),(self.details,'detail_modules'),(self.annexes,'annexes'),(self.formats,'formats')):
                for k,w in widgets.items():w.setChecked(k in data[key])
            self.pdf_e.setChecked(data['pdf_full_findings']);self.edit_e.setChecked(data['editable_full_findings'])
            self.intro.setPlainText(data['intro'])
            self.layout_data=deepcopy(data.get('layout',layout_model.defaults()))
            self.update_layout_status()
            self.top.clear()
            for k in data['top']+[k for k in model.TOP if k not in data['top']]:
                item=QListWidgetItem(model.TOP[k]);item.setData(Qt.ItemDataRole.UserRole,k)
                item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsDragEnabled)
                item.setCheckState(Qt.CheckState.Checked if k in data['top'] else Qt.CheckState.Unchecked)
                self.top.addItem(item)
        finally:self.loading=False
        self.render_preview(data)

    def current(self):
        data=dict(header=self.header.currentData(),logo_style=self.logo.currentData(),
            term=self.term.currentData(),intro=self.intro.toPlainText(),
            top=[self.top.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.top.count()) if self.top.item(i).checkState()==Qt.CheckState.Checked],
            annexes=[k for k,w in self.annexes.items() if w.isChecked()],sections=[k for k,w in self.sections.items() if w.isChecked()],detail_modules=[k for k,w in self.details.items() if w.isChecked()],
            formats=[k for k,w in self.formats.items() if w.isChecked()],
            pdf_full_findings=self.pdf_e.isChecked() and self.formats['pdf'].isChecked(),
            editable_full_findings=self.edit_e.isChecked() and (self.formats['docx'].isChecked() or self.formats['odt'].isChecked()))
        if self.layout_data!=layout_model.defaults() or 'layout' in self.rows.get(self.key(),{}):data['layout']=self.layout_data
        return model.validate_variant(data)

    def update_layout_status(self):
        data=self.layout_data
        self.layout_status.setText(layout_model.TEMPLATES[data['template']]+' · '+str(len(data['texts']))+' tekstrevisjoner · '+('Tilpasset rekkefølge' if data['order'] else 'Standardrekkefølge'))

    def edit_layout(self):
        if self.profile is None or self.profile.is_template:return
        from .report_layout_v032_a27 import LayoutDialog
        from PySide6.QtWidgets import QDialog,QMessageBox
        try:
            dialog=LayoutDialog(self,self.layout_data,self.profile.organization_name)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                self.layout_data=dialog.data;self.update_layout_status();self.changed()
        except (OSError,ValueError,RuntimeError) as exc:QMessageBox.warning(self,'Rapportoppsett',str(exc))

    def changed(self,*_):
        if self.loading or self.profile is None or self.profile.is_template:return
        try:
            data=self.current();self.rows[self.key()]=data;self.render_preview(data)
        except ValueError as exc:self.preview.setPlainText(str(exc))

    def reset_variant(self):
        self.rows[self.key()]=model.defaults(self.level.currentData());self.show_variant()

    def copy_legacy(self):
        if self.profile is None or self.profile.is_template:return
        from dataclasses import replace
        candidates=model.legacy_variants(replace(self.profile,report_variants=self.rows),self.level.currentData())
        labels={'ks':'Tidligere KS-oppsett','depot':'Tidligere depotoppsett','internal':'Tidligere internt oppsett'}
        options={labels[k]:v for k,v in candidates.items()}
        if not options:return
        label,ok=QInputDialog.getItem(self,'Kopier tidligere oppsett','Velg LEGO-oppsett (originalen beholdes):',list(options),0,False)
        if ok:
            self.rows[self.key()]=deepcopy(options[label]);self.show_variant()

    def render_preview(self,data):
        # Purely illustrative. Actual report previews remain in FrozenReportDialog.
        from noark5_workflow.reporting.report_composition_v032_a8 import logo_html
        try:
            logo=self.host._report_preview_logo(data['logo_style'])
        except (AttributeError,ValueError,OSError,RuntimeError):logo=b''
        top=''.join('<p><b>'+escape(model.TOP[k])+':</b> Eksempel – fra valgt jobb</p>' for k in data['top'])
        layout=data.get('layout',layout_model.defaults())
        chapter_preview=(''.join('<p>'+escape(layout_model.GROUPS[k])+'</p>' for k in layout['order']) if layout['order'] else '')
        self.preview.setHtml('<html><body>'+logo_html(logo,'Depotlogo')+
            '<h2>'+escape(layout_model.TEMPLATES[layout['template']])+' – UTKAST</h2><p><b>EKSEMPEL – ikke faktiske kontrollresultater</b></p>'+
            '<p><b>'+escape(model.TERMS[data['term']])+':</b> lagret teknisk status · valgt fagstatus</p>'+
            '<p>'+escape(data['intro']).replace('\n','<br>')+'</p>'+top+'<hr><h3>Hoveddokument</h3>'+
            ''.join('<p>'+escape(MODULES[k][0])+'</p>' for k in data['sections'])+
            chapter_preview+'<p>Bundne tekstrevisjoner: '+str(len(layout['texts']))+'</p><h3>Detaljer / vedlegg</h3>'+''.join('<p>'+escape(DETAIL_MODULES[k])+'</p>' for k in data['detail_modules'])+
            '<h3>Valgte vedlegg</h3>'+''.join('<p>'+escape(k+' – '+model.ANNEXES[k])+'</p>' for k in data['annexes'])+'<p>HTML og komplett maskinlesbart register følger alltid.</p></body></html>')
