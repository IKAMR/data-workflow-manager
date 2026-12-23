"""Frozen A32 report preview, explicit export, and archive-owner correspondence."""
from pathlib import Path
from datetime import datetime, date
import json
import base64

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSettings, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,
    QLineEdit,QPlainTextEdit,QTextBrowser,QPushButton,QFileDialog,QMessageBox,QDialogButtonBox,QCheckBox,QStackedWidget,QProgressBar,QWidget,QScrollArea,QInputDialog,QCompleter,QSplitter,QGridLayout)
from noark5_workflow.reporting import report_process_v030_a23 as core
from app import reusable_profiles_v032_a11 as profiles
from app import report_profiles_v032_a12 as depot_reports


def label(text,parent):
    w=QLabel(text,parent);w.setWordWrap(True);w.setTextFormat(Qt.TextFormat.PlainText);return w

class _Worker(QThread):
    ready=Signal(object);failed=Signal(str);progress=Signal(int)
    def __init__(self,parent,operation):
        super().__init__(parent);self.operation=operation;self.result=None
    def run(self):
        try:
            self.result=self.operation(self.isInterruptionRequested,self.progress.emit)
            self.ready.emit(self.result)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            self.failed.emit(str(exc))

class FrozenReportDialog(QDialog):
    def __init__(self,parent,work,snapshot,index,selection,options,initial_scope=core.REPORT_SCOPE,last_folder=None):
        super().__init__(parent)
        self.work,self.snapshot,self.index,self.selection=work,snapshot,index,selection
        self.options=dict(options);self.prepared=None;self.worker=None;self.published=None;self.last_folder=last_folder
        self._direct=False;self._profile_logo=b'';self._compact_logo=b'';self._applying_profile=False;self._variant_data=None;self._depot_profiles={} 
        self.setWindowTitle('Rapportprosess – faktisk forhåndsvisning og eksport')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True);self.setSizeGripEnabled(True)
        self.resize(1150,780);self.setMinimumSize(690,480)
        layout=QVBoxLayout(self)
        layout.addWidget(label('Velg innhold, rapportprofil, formater og mål. Forhåndsvis eller generer og eksporter med bekreftelse. Ingen automatisk deling eller depotvedtak.',self))
        self.parameter_toggle=QPushButton('Skjul rapportparametere',self)
        self.parameter_toggle.setCheckable(True);self.parameter_toggle.setChecked(True);layout.addWidget(self.parameter_toggle)
        self.parameter_area=QScrollArea(self);self.parameter_area.setWidgetResizable(True)
        parameter_body=QWidget(self.parameter_area);form=QFormLayout(parameter_body)
        self.parameter_area.setWidget(parameter_body)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.split=QSplitter(Qt.Orientation.Vertical,self)
        self.split.setChildrenCollapsible(False);self.split.setHandleWidth(9)
        self.split.addWidget(self.parameter_area)
        preview=QWidget(self.split);preview_layout=QVBoxLayout(preview)
        preview_layout.setContentsMargins(0,0,0,0)
        self.split.addWidget(preview);layout.addWidget(self.split,1)
        self.parameter_toggle.toggled.connect(self.toggle_parameters)
        self.depot=QLineEdit(self);self.depot.setPlaceholderText('Navn på arkivdepot')
        from app.report_context_v032_a21 import read_delivery_context, depot_context
        from app.user_profile import load_user_profile
        self.delivery_context=read_delivery_context(work,snapshot)
        try:self.user_profile=load_user_profile()
        except (OSError,ValueError,RuntimeError):self.user_profile=None
        self.archive_creator=QLineEdit(self.delivery_context['archive_creator'],self)
        self.archive_owner=QLineEdit(self.delivery_context['archive_owner'],self)
        self.reviewer=QLineEdit(self.user_profile.name if self.user_profile else '',self)
        for field in (self.archive_creator,self.archive_owner):
            field.setPlaceholderText('Oppgi eller kontroller identitet')
        self.reviewer.setReadOnly(True)
        self.reviewer.setPlaceholderText('Utførende elarkivar / rådgiver digitalt arkiv')
        from hashlib import sha256
        self.settings=QSettings('IKAMR','DWM-Qt')
        try:self._parameter_fraction=max(.15,min(.85,float(self.settings.value('a9/report_parameter_fraction',.65))))
        except (ValueError,TypeError):self._parameter_fraction=.65
        self.split.splitterMoved.connect(self._remember_split)
        QTimer.singleShot(0,self._restore_split)
        self.pref_key='a23/report/'+sha256(str(Path(work).resolve()).encode()).hexdigest()
        self.depot.setText(depot_context(self.delivery_context,self.user_profile))
        self.header=QComboBox(self)
        for key,label_text in (('small','Kompakt'),('medium','Normal'),('full','Detaljert')):self.header.addItem(label_text,key)
        self.header.setCurrentIndex(1)
        joblist=None
        host=parent
        while host is not None:
            if hasattr(host,'api'):
                try:joblist=host.api.workspace().job_list_path
                except (AttributeError,RuntimeError):pass
                break
            host=host.parentWidget()
        remembered=self.settings.value(self.pref_key,'')
        confirmed=self.settings.value(self.pref_key+'/a21','')
        confirmed=Path(str(confirmed)) if confirmed else None
        if confirmed is not None and (not confirmed.is_absolute() or not confirmed.is_dir()):confirmed=None
        from app.report_context_v032_a21 import repository_report_parent
        # The per-delivery canonical default replaces a19/a20's unsafe remembered Work parent.
        standard_target=repository_report_parent(work)
        self.folder=QLineEdit(str(confirmed or standard_target or last_folder or remembered or core.report_target_suggestion(work,joblist)),self)
        browse=QPushButton('Velg …',self);browse.clicked.connect(self.choose)
        pathrow=QHBoxLayout();pathrow.addWidget(self.folder,1);pathrow.addWidget(browse)
        self.profile_store=profiles.ReportProfiles()
        self.depot_profile=QComboBox(self)
        self.depot_profile.setToolTip('Default er skrivebeskyttet. Egen depotprofil forvaltes under Depotprofil / dokumentoppsett.')
        dp_bar=QHBoxLayout();dp_bar.addWidget(self.depot_profile,1)
        self.depot_setup=QPushButton('Depotprofil / rapportbygger …',self);dp_bar.addWidget(self.depot_setup)
        self.depot_setup.clicked.connect(self.edit_depot_profile)
        form.addRow('Depotprofil',dp_bar)
        self.load_depot_choices()
        self.depot.setText(depot_context(self.delivery_context,self.user_profile,self._depot_profiles.get(self.depot_profile.currentData())))
        self.report_profile=QComboBox(self)
        profile_bar=QHBoxLayout();profile_bar.addWidget(self.report_profile,1)
        self.profile_apply=QPushButton('Bruk',self);self.profile_apply.clicked.connect(self.apply_selected_profile)
        self.profile_save=QPushButton('Lagre i depotprofil …',self);self.profile_save.clicked.connect(self.save_depot_variant)
        self.profile_manage=QPushButton('Profiler …',self);self.profile_manage.clicked.connect(self.manage_report_profiles)
        for b in (self.profile_apply,self.profile_save,self.profile_manage):profile_bar.addWidget(b)
        form.addRow('Rapportomfang',profile_bar)
        self.profile_status=label('Velg standard eller egen profil. Endringer kan lagres som ny profil.',self)
        form.addRow('',self.profile_status)
        from app import report_layout_v032_a27 as layout_model
        self._layout_data=layout_model.defaults()
        self.front_template=QComboBox(self)
        for key,title in layout_model.TEMPLATES.items():self.front_template.addItem(title,key)
        self.front_template.setToolTip('Forside og mal endrer ikke faggrunnlag eller vedlegg. Ingen automatisk godkjenning.')
        form.addRow('Presentasjon',self.front_template)
        from noark5_workflow.reporting.report_assessment_text_v032_a31 import POSITIONS
        self.assessment_ingress=QCheckBox('Vis lagret ingress øverst i rapporten',self)
        self.assessment_ingress.setChecked(True)
        self.assessment_main=QComboBox(self)
        for key,title in POSITIONS.items():self.assessment_main.addItem(title,key)
        form.addRow('Hovedvurdering – ingress',self.assessment_ingress)
        form.addRow('Hovedvurdering – hovedtekst',self.assessment_main)
        self.assessment_main.setToolTip('Gjelder bare valgt depotvurdering for hele uttrekket. Ikke ta med utelater teksten også fra faglig register i rapportpakken. Beslutningen beholdes.')
        from app.report_letter_v032_a29 import FIELDS
        self.letter_fields={}
        for key,title in FIELDS.items():
            field=QLineEdit(self.delivery_context.get(key,''),self)
            field.setPlaceholderText('ÅÅÅÅ-MM-DD' if key=='received_date' else 'Valgfritt – kontroller mot leveransen')
            form.addRow(title,field);self.letter_fields[key]=field
        def show_letter_fields(*_):
            for field in self.letter_fields.values():
                form.setRowVisible(field,self.front_template.currentData()=='letter')
        self.front_template.currentIndexChanged.connect(show_letter_fields)
        show_letter_fields()
        self.layout_button=QPushButton('Kapittelrekkefølge og tekstbindinger …',self)
        self.layout_button.clicked.connect(self.edit_report_layout);form.addRow('Rapportbygger',self.layout_button)
        self.text_resources=[]
        self.text_resource_button=QPushButton('Standardtekster …',self)
        self.text_resource_button.clicked.connect(self.manage_text_resources)
        self.text_resource_status=label('Ingen ekstra standardtekster valgt.',self)
        textrow=QHBoxLayout();textrow.addWidget(self.text_resource_button);textrow.addWidget(self.text_resource_status,1)
        form.addRow('Gjenbrukbar rapporttekst',textrow)
        from app import report_delivery_relations_v032_a28 as relations
        self.delivery_relations=None;self.relations_error=''
        try:self.delivery_relations=relations.load(work,index,allow_previous=True)
        except (ValueError,OSError,TypeError) as exc:self.relations_error=str(exc)
        self.relations_button=QPushButton('Registrer / rediger …',self)
        self.relations_button.clicked.connect(self.edit_delivery_relations)
        self.relations_include=QCheckBox('Ta med leveransekontekst i rapport',self)
        self.relations_include.toggled.connect(self.invalidate)
        self.relations_status=label('',self)
        rr=QHBoxLayout();rr.addWidget(self.relations_button);rr.addWidget(self.relations_include);rr.addWidget(self.relations_status,1)
        form.addRow('Migrering, uttrekk og dokumentversjoner',rr)
        self.refresh_delivery_relations()

        form.addRow('Arkivskaper',self.archive_creator);form.addRow('Arkiveier',self.archive_owner)
        form.addRow('Arkivdepot',self.depot)
        userrow=QHBoxLayout();userrow.addWidget(self.reviewer,1)
        self.edit_user=QPushButton('Brukerprofil …',self);self.edit_user.clicked.connect(self.edit_report_user)
        userrow.addWidget(self.edit_user);form.addRow('Utførende',userrow)
        self.context_status=label('',self);form.addRow('',self.context_status)

        form.addRow('Rapportheader',self.header);form.addRow('Overordnet målmappe',pathrow)
        self.pdf=QCheckBox('PDF',self);self.word=QCheckBox('Word (DOCX)',self)
        self.odt=QCheckBox('LibreOffice (ODT)',self)
        self.odt.setToolTip('Krever lokal eller portabel LibreOffice Writer (DWM_LIBREOFFICE). Ingen automatisk installasjon.')
        self.full_findings=QCheckBox('PDF: alle tekniske kildeposter (vedlegg E)',self)
        self.editable_e=QCheckBox('Word/ODT: komplett vedlegg E',self)
        self.full_findings.setEnabled(False)
        self.system_description=QPlainTextEdit(self);self.system_description.setMaximumHeight(85);self.system_description.setPlaceholderText('Generell systembeskrivelse (kan gjenbrukes, uten lokale opplysninger)')
        form.addRow('Generell systembeskrivelse',self.system_description)
        self.local_history=QPlainTextEdit(self);self.local_history.setMaximumHeight(65)
        self.local_history.setPlaceholderText('Lokal bruk, periode, migrasjoner – ikke lagret i systemprofil')
        self.local_history.setPlainText(self.delivery_context['local_history'])
        form.addRow('Lokal systemhistorikk',self.local_history)
        self.system_profile=QLineEdit(self);self.system_profile.setPlaceholderText('Egen systemprofil, f.eks. system-ID / systemversjon')
        profile_row=QHBoxLayout();profile_row.addWidget(self.system_profile,1)
        self.load_profile=QPushButton('Hent',self);self.save_profile=QPushButton('Husk',self)
        profile_row.addWidget(self.load_profile);profile_row.addWidget(self.save_profile)
        self.manage_system=QPushButton('Profiler …',self);self.manage_system.clicked.connect(self.manage_system_profiles);profile_row.addWidget(self.manage_system)
        form.addRow('System-ID / gjenbruksprofil',profile_row)
        self.system_name=QLineEdit(self.delivery_context['system_name'],self);self.system_name.setPlaceholderText('Systemnavn')
        self.system_vendor=QLineEdit(self);self.system_vendor.setPlaceholderText('Leverandør')
        system_row=QHBoxLayout();system_row.addWidget(self.system_name);system_row.addWidget(self.system_vendor)
        form.addRow('System og leverandør',system_row)
        self.system_version=QLineEdit(self.delivery_context['system_version'],self);form.addRow('Systemversjon',self.system_version)
        self.logo=QLineEdit(self);self.logo.setReadOnly(True)
        self.logo.setPlaceholderText('Ingen depotlogo valgt (PNG/JPEG/WebP)')
        self.logo.setText(str(self.settings.value(self.logo_key(), '') or ''))
        logo_browse=QPushButton('Velg logo …',self);logo_clear=QPushButton('Fjern',self)
        logo_browse.clicked.connect(self.choose_logo);logo_clear.clicked.connect(self.clear_logo)
        logo_row=QHBoxLayout();logo_row.addWidget(self.logo,1);logo_row.addWidget(logo_browse);logo_row.addWidget(logo_clear)
        form.addRow('Depotlogo',logo_row)
        self.logo.textChanged.connect(self.invalidate)
        self.depot.textChanged.connect(self.clear_logo)
        self.refresh_profile_completer()
        self.load_profile.clicked.connect(self.load_system_description)
        self.save_profile.clicked.connect(self.save_system_description)
        # Formats remain visible independently of the scrollable LEGO parameters.
        formats=QGridLayout()
        self.html_format=QCheckBox('HTML (alltid)',self);self.html_format.setChecked(True);self.html_format.setEnabled(False)
        for col,w in enumerate((self.html_format,self.pdf,self.word,self.odt)):formats.addWidget(w,0,col)
        formats.addWidget(self.full_findings,1,0,1,2)
        formats.addWidget(self.editable_e,1,2,1,2)
        self.format_status=label('',self);formats.addWidget(self.format_status,2,0,1,4)
        layout.insertLayout(2,formats)
        self._update_format_requirements()
        from noark5_workflow.reporting.report_composition_v032_a8 import MODULES, DETAIL_MODULES
        self.modules={}
        selected=set(self.options.get('sections',MODULES))
        module_grid=QGridLayout()
        for i,(key,(caption,annex)) in enumerate(MODULES.items()):
            cb=QCheckBox(caption+(' – vedlegg '+annex if annex else ''),self)
            cb.setChecked(key in selected);cb.toggled.connect(self.invalidate)
            self.modules[key]=cb;module_grid.addWidget(cb,i//2,i%2)
        self.lego_toggle=QCheckBox('Vis og tilpass LEGO-moduler',self)
        form.addRow('Detaljvalg',self.lego_toggle)
        form.addRow('Rapportdeler',module_grid)
        self.detail_modules={}
        detail_grid=QGridLayout();selected_details=set(self.options.get('detail_modules',DETAIL_MODULES))
        for i,(key,caption) in enumerate(DETAIL_MODULES.items()):
            cb=QCheckBox(caption,self);cb.setChecked(key in selected_details);cb.toggled.connect(self.invalidate)
            self.detail_modules[key]=cb;detail_grid.addWidget(cb,i//2,i%2)
        form.addRow('Detaljmoduler',detail_grid)
        form.addRow('',label('Identitet, utkaststatus, valgte vurderinger, komplett funnregister og manifest følger alltid. Valgene endrer presentasjon, ikke teknisk grunnlag.',self))
        self.annexes={}
        annex_grid=QGridLayout()
        for i,(k,title) in enumerate(depot_reports.ANNEXES.items()):
            cb=QCheckBox(k+' – '+title,self);self.annexes[k]=cb
            cb.toggled.connect(self.invalidate);cb.toggled.connect(self.profile_modified)
            annex_grid.addWidget(cb,i//2,i%2)
        form.addRow('Vedlegg A–D',annex_grid)
        # Standard profiles work without opening the LEGO detail controls.
        def show_lego(visible):
            for row in (module_grid,detail_grid,annex_grid):form.setRowVisible(row,visible)
        self.lego_toggle.toggled.connect(show_lego);show_lego(False)
        self.inputs=[self.assessment_ingress,self.assessment_main,*self.letter_fields.values(),self.relations_button,self.relations_include,self.lego_toggle,self.front_template,self.layout_button,self.text_resource_button,self.edit_user,self.system_version,*self.annexes.values(),self.depot_profile,self.depot_setup,self.editable_e,self.depot,self.archive_creator,self.archive_owner,self.reviewer,self.header,self.folder,browse,self.pdf,self.word,self.odt,self.full_findings,self.system_description,self.local_history,self.system_profile,self.system_name,self.system_vendor,self.load_profile,self.save_profile,self.manage_system,self.report_profile,self.profile_apply,self.profile_save,self.profile_manage,self.logo,logo_browse,logo_clear,*self.modules.values(),*self.detail_modules.values()]
        self.pdf.toggled.connect(self.invalidate);self.word.toggled.connect(self.invalidate);self.odt.toggled.connect(self.invalidate)
        for w in (self.pdf,self.word,self.odt):w.toggled.connect(self._update_format_requirements)
        self.full_findings.toggled.connect(self.invalidate);self.editable_e.toggled.connect(self.invalidate)
        self.system_description.textChanged.connect(self.invalidate)
        self.local_history.textChanged.connect(self.invalidate);self.system_profile.textChanged.connect(self.invalidate)
        self.system_name.textChanged.connect(self.invalidate);self.system_vendor.textChanged.connect(self.invalidate);self.system_version.textChanged.connect(self.invalidate)
        self.status=label('Alle tekniske funn inngår. Faglige kommentarer følger innholdsvalget. Rådata kan inneholde skjermingsverdig informasjon.',self);preview_layout.addWidget(self.status)
        bar=QHBoxLayout();preview_layout.addLayout(bar)
        self.build=QPushButton('Generer full forhåndsvisning',self);self.build.clicked.connect(lambda:self.prepare());bar.addWidget(self.build)
        self.direct_build=QPushButton('Generer og eksporter …',self);self.direct_build.clicked.connect(lambda:self.prepare(direct=True));bar.addWidget(self.direct_build)
        self.files=QComboBox(self);self.files.currentIndexChanged.connect(self.show_file);bar.addWidget(self.files,1)
        for title,fn in (('Zoom +',lambda:self.browser.zoomIn(1)),('Zoom −',lambda:self.browser.zoomOut(1))):
            b=QPushButton(title,self);b.clicked.connect(fn);bar.addWidget(b)
        self.browser=QTextBrowser(self);self.browser.setOpenLinks(False);self.browser.setOpenExternalLinks(False)
        self.browser.anchorClicked.connect(self.follow)
        self.browser.setStyleSheet('QTextBrowser { background-color: white; color: #1a2c3b; }')
        self.preview_stack=QStackedWidget(self);self.preview_stack.addWidget(self.browser);preview_layout.addWidget(self.preview_stack,1)
        self.pdf_document=None
        try:
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtPdfWidgets import QPdfView
            self.pdf_document=QPdfDocument(self);self.pdf_view=QPdfView(self)
            self.pdf_view.setDocument(self.pdf_document);self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
            self.preview_stack.addWidget(self.pdf_view)
        except ImportError:pass
        self.activity=QProgressBar(self);self.activity.setRange(0,0);self.activity.hide();layout.addWidget(self.activity)
        rawrow=QHBoxLayout();layout.addLayout(rawrow)
        self.raw_prev=QPushButton('Forrige tekstblokk',self);self.raw_next=QPushButton('Neste tekstblokk',self)
        self.raw_prev.clicked.connect(lambda:self.raw_step(-1));self.raw_next.clicked.connect(lambda:self.raw_step(1))
        rawrow.addWidget(self.raw_prev);rawrow.addWidget(self.raw_next);self.raw_prev.setEnabled(False);self.raw_next.setEnabled(False)
        self.offsets=[0];self.raw_page=0;self._current=None
        bottom=QHBoxLayout();layout.addLayout(bottom)
        self.export=QPushButton('Eksporter vist pakke …',self);self.export.setEnabled(False);self.export.clicked.connect(self.publish);bottom.addWidget(self.export)
        self.cancel=QPushButton('Avbryt arbeid',self);self.cancel.setEnabled(False);self.cancel.clicked.connect(self.cancel_work);bottom.addWidget(self.cancel)
        self.open_report=QPushButton('Åpne hovedrapport',self);self.open_report.setEnabled(False)
        self.open_report.clicked.connect(self.open_main);bottom.addWidget(self.open_report)
        self.open_file=QPushButton('Åpne valgt fil i ekstern leser',self);self.open_file.setEnabled(False)
        self.open_file.clicked.connect(self.open_current);bottom.addWidget(self.open_file)
        self.open_pdf=QPushButton('PDF …',self);self.open_word=QPushButton('Word …',self);self.open_odt=QPushButton('ODT …',self)
        for button,ext in ((self.open_pdf,'pdf'),(self.open_word,'docx'),(self.open_odt,'odt')):
            button.setEnabled(False);button.clicked.connect(lambda checked=False,ext=ext:self.open_format(ext));bottom.addWidget(button)
        self.open_folder=QPushButton('Åpne rapportmappe',self);self.open_folder.clicked.connect(self.open_report_folder);bottom.addWidget(self.open_folder)
        bottom.addStretch(1);close=QPushButton('← Tilbake',self);close.clicked.connect(self.reject);bottom.addWidget(close)
        from .action_priority_v031_a20 import emphasize
        for b in (self.build,self.export,self.direct_build):emphasize(b,'primary')
        for b in (self.raw_prev,self.raw_next,close):emphasize(b,'navigation')
        self.front_template.currentIndexChanged.connect(self.invalidate)
        self.assessment_ingress.toggled.connect(self.invalidate)
        self.assessment_main.currentIndexChanged.connect(self.invalidate)
        self.front_template.currentIndexChanged.connect(self.profile_modified)
        self.header.currentIndexChanged.connect(self.invalidate)
        for w in (self.depot,self.archive_creator,self.archive_owner,self.reviewer,self.folder,*self.letter_fields.values()):w.textChanged.connect(self.invalidate)
        self.refresh_report_profiles()
        default=str(self.settings.value(self.default_profile_key(),'standard:medium'))
        self.report_profile.setCurrentIndex(max(0,self.report_profile.findData(default if default in self._report_profiles else 'standard:medium')))
        self.apply_selected_profile()
        self.report_profile.activated.connect(lambda _:self.apply_selected_profile())
        for w in (self.header,self.pdf,self.word,self.odt,self.full_findings,self.depot,self.logo,*self.modules.values(),*self.detail_modules.values()):
            signal=w.currentIndexChanged if w is self.header else (w.textChanged if w in (self.depot,self.logo) else w.toggled)
            signal.connect(self.profile_modified)
        self.depot_profile.activated.connect(lambda _:self.change_scope_profile())
        self.editable_e.toggled.connect(self.profile_modified)
        self.depot.textChanged.connect(self.show_context_status)
        self.inherit_system_profile()
        self.show_context_status()

    def _remember_split(self,*_):
        sizes=self.split.sizes()
        if self.parameter_toggle.isChecked() and all(sizes):
            self._parameter_fraction=sizes[0]/sum(sizes)
            self.settings.setValue('a9/report_parameter_fraction',self._parameter_fraction)

    def _restore_split(self):
        if self.parameter_toggle.isChecked():
            height=max(1,self.split.height())
            self.split.setSizes([round(height*self._parameter_fraction),round(height*(1-self._parameter_fraction))])

    def toggle_parameters(self,shown):
        self.parameter_area.setVisible(shown)
        if shown:QTimer.singleShot(0,self._restore_split)
        self.parameter_toggle.setText('Skjul rapportparametere' if shown else 'Vis rapportparametere')

    def logo_key(self):
        from hashlib import sha256
        return 'a8/depot_logo/'+sha256(self.depot.text().strip().casefold().encode()).hexdigest()

    def choose_logo(self):
        path,_=QFileDialog.getOpenFileName(self,'Velg depotlogo','','Bilder (*.png *.jpg *.jpeg *.webp)')
        if path:
            try:
                from noark5_workflow.reporting.report_composition_v032_a8 import logo_png
                logo_png(path)
                self._profile_logo=b'';self.logo.setText(path)
            except (ValueError,OSError,ImportError,RuntimeError) as exc:
                QMessageBox.warning(self,'Depotlogo',str(exc))

    def clear_logo(self):
        self._profile_logo=b'';self._compact_logo=b''
        self.logo.clear()

    def default_profile_key(self):
        return 'a20/default_report_profile'

    def refresh_report_profiles(self,selected=None):
        current=selected or self.report_profile.currentData()
        self._report_profiles,errors=self.profile_store.list()
        current_depot=self._depot_profiles.get(self.depot_profile.currentData())
        for level in depot_reports.LEVELS:
            key='standard:'+level
            data=depot_reports.variant(current_depot,core.REPORT_SCOPE,level)
            old={k:data[k] for k in ('header','sections','detail_modules','formats','pdf_full_findings')}
            old.update(depot_name='',logo='')
            self._report_profiles[key]=(depot_reports.LEVEL_LABELS[level],old)
        self.report_profile.clear()
        for key,(title,_data) in self._report_profiles.items():self.report_profile.addItem(('a11: ' if key.startswith('custom:') else '')+title,key)
        i=self.report_profile.findData(current)
        if i>=0:self.report_profile.setCurrentIndex(i)
        if errors:QMessageBox.warning(self,'Rapportprofiler','Kunne ikke lese enkelte lokale profiler. De er ikke overskrevet.')

    def profile_modified(self,*_):
        if not self._applying_profile:self.profile_status.setText('Tilpasset oppsett – lagre som egen profil for gjenbruk.')

    def apply_selected_profile(self):
        key=self.report_profile.currentData()
        if key not in self._report_profiles:return
        title,data=self._report_profiles[key]
        self._applying_profile=True
        try:
            self.header.setCurrentIndex(self.header.findData(data['header']))
            for k,w in self.modules.items():w.setChecked(k in data['sections'])
            for k,w in self.detail_modules.items():w.setChecked(k in data['detail_modules'])
            for k,w in (('pdf',self.pdf),('docx',self.word),('odt',self.odt)):w.setChecked(k in data['formats'])
            self.full_findings.setChecked(data['pdf_full_findings'])
            self._compact_logo=b''
            current_depot=self._depot_profiles.get(self.depot_profile.currentData())
            level=key.split(':',1)[1] if key.startswith('standard:') else 'medium'
            self._variant_data=(depot_reports.variant(current_depot,core.REPORT_SCOPE,level)
                if key.startswith('standard:') else depot_reports.from_a11(data))
            from app import report_layout_v032_a27 as layout_model
            self.load_report_layout(self._variant_data.get('layout',layout_model.defaults()))
            self.editable_e.setChecked(self._variant_data['editable_full_findings'])
            for k,w in self.annexes.items():w.setChecked(k in self._variant_data['annexes'])
            if key.startswith('standard:'):
                if current_depot and not self.depot.text().strip():self.depot.setText(current_depot.organization_name)
                wide,compact=depot_reports.logos(current_depot)
                self._compact_logo=compact if self._variant_data['logo_style']!='none' else b''
                # preserve prior job-specific logo on initial Default selection, if explicitly chosen earlier
                remembered=self.logo.text()
                self._profile_logo=depot_reports.select_logo(self._variant_data['logo_style'],wide,compact)
                self.logo.setText('Innebygget i depotprofil' if self._profile_logo else '')
                if current_depot is None and remembered and Path(remembered).is_file():
                    self._profile_logo=b'';self.logo.setText(remembered)
            if key.startswith('custom:'):
                if not self.depot.text().strip():self.depot.setText(data['depot_name'])
                self._profile_logo=profiles.logo_bytes(data['logo'])
                self.logo.setText('Innebygget i rapportprofil' if self._profile_logo else '')
            unavailable = self.odt.isChecked() and not self._libreoffice_available()
            if unavailable:self.odt.setChecked(False)
            if not self.pdf.isChecked():self.full_findings.setChecked(False)
            if not (self.word.isChecked() or self.odt.isChecked()):self.editable_e.setChecked(False)
            self._update_format_requirements()
            self.invalidate()
            status='Aktiv: '+title+' · jobbidentitet og faglige valg beholdt.'
            if unavailable:status+=' ODT fravalgt for denne kjøringen: LibreOffice er ikke funnet. Lagret profil er uendret.'
            if key.startswith('standard:') and depot_reports.legacy_conflict(current_depot,level):
                status+=' Tidligere profilvarianter er ulike. Default brukes inntil du kopierer ønsket LEGO-oppsett i rapportbyggeren.'
            self.profile_status.setText(status)
        except (ValueError,OSError,RuntimeError) as exc:
            self._variant_data=None;self._profile_logo=b'';self._compact_logo=b'';self.logo.clear()
            QMessageBox.warning(self,'Depotprofil',str(exc))
        finally:self._applying_profile=False

    def load_depot_choices(self):
        from app.depot_profiles_v022_a1 import load_depot_profiles
        self.depot_profile.clear();self._depot_profiles={depot_reports.DEFAULT_ID:None}
        self.depot_profile.addItem('Default (skrivebeskyttet)',depot_reports.DEFAULT_ID)
        try:
            store=load_depot_profiles()
            for p in store.custom_profiles:
                self._depot_profiles[p.profile_id]=p;self.depot_profile.addItem(p.profile_name,p.profile_id)
            index=self.depot_profile.findData(store.active_profile_id)
            if index>=0:self.depot_profile.setCurrentIndex(index)
        except (ValueError,OSError) as exc:QMessageBox.warning(self,'Depotprofil',str(exc))

    def edit_depot_profile(self):
        from .depot_profile_v022_a1 import DepotProfileDialog
        try:
            d=DepotProfileDialog(self)
            idx=d.profile_choice.findData('test-depot' if self.depot_profile.currentData()==depot_reports.DEFAULT_ID else self.depot_profile.currentData())
            if idx>=0:d.profile_choice.setCurrentIndex(idx)
            if d.exec()==QDialog.DialogCode.Accepted:
                self.load_depot_choices();self.change_scope_profile()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Depotprofil',str(exc))

    def change_scope_profile(self,*_):
        key=self.report_profile.currentData()
        self.refresh_report_profiles(key if key and key.startswith('standard:') else 'standard:medium')
        self.apply_selected_profile()
        self.show_context_status()

    @staticmethod
    def _libreoffice_available():
        from noark5_workflow.reporting.report_odt_v032_a8 import libreoffice_executable
        return bool(libreoffice_executable())

    def _update_format_requirements(self,*_):
        pdf=self.pdf.isChecked()
        editable=self.word.isChecked() or self.odt.isChecked()
        if not self._applying_profile:
            if not pdf:self.full_findings.setChecked(False)
            if not editable:self.editable_e.setChecked(False)
        self.full_findings.setEnabled(pdf and self.worker is None)
        self.editable_e.setEnabled(editable and self.worker is None)
        self.format_status.setText('HTML følger alltid. Valgte A–D ligger bakerst i PDF/Word/ODT; E velges for PDF og/eller Word/ODT. PDF og Word krever ikke LibreOffice. '
            + ('LibreOffice funnet.' if self._libreoffice_available() else
               'LibreOffice ikke funnet – ODT kan fravelges; portabel Writer kan angis med DWM_LIBREOFFICE.'))

    def current_variant(self):
        data=dict(self._variant_data or depot_reports.defaults('medium'))
        row=self.current_report_payload()
        for k in ('header','sections','detail_modules','formats','pdf_full_findings'):data[k]=row[k]
        data['annexes']=[k for k,w in self.annexes.items() if w.isChecked()]
        data['editable_full_findings']=self.editable_e.isChecked() and bool(set(row['formats'])&{'docx','odt'})
        from app import report_layout_v032_a27 as layout_model
        layout=self.effective_layout()
        if layout!=layout_model.defaults() or 'layout' in data:data['layout']=layout
        return depot_reports.validate_variant(data)

    def save_depot_variant(self):
        from app.depot_profiles_v022_a1 import load_depot_profiles,save_depot_profiles,upsert_profile
        from dataclasses import replace
        selected=self._depot_profiles.get(self.depot_profile.currentData())
        key=self.report_profile.currentData()
        if selected is None or not key or not key.startswith('standard:'):
            QMessageBox.information(self,'Depotprofil','Default kan ikke endres. Opprett en egen depotprofil via Depotprofil / rapportbygger.');return
        if not self.confirm_report('Lagre variant','Lagre dette innholds- og formatvalget i valgt depotprofil? Jobbtekst, aktører og logoendringer lagres ikke her.','Lagre'):return
        try:
            store=load_depot_profiles();actual=store.get(selected.profile_id)
            if actual!=selected:raise ValueError('Depotprofilen er endret. Åpne den på nytt.')
            variants=dict(actual.report_variants)
            variants[depot_reports.variant_key(core.REPORT_SCOPE,key.split(':',1)[1])]=self.current_variant()
            save_depot_profiles(upsert_profile(store,replace(actual,report_variants=variants),activate=False))
            self.load_depot_choices();self.depot_profile.setCurrentIndex(self.depot_profile.findData(actual.profile_id))
            self.refresh_report_profiles(key);self.apply_selected_profile()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Depotprofil',str(exc))

    def current_report_payload(self):
        from noark5_workflow.reporting.report_composition_v032_a8 import logo_png
        logo=self._profile_logo or logo_png(self.logo.text())
        return profiles.report_payload(dict(header=self.header.currentData(),sections=[k for k,w in self.modules.items() if w.isChecked()],
            detail_modules=[k for k,w in self.detail_modules.items() if w.isChecked()],formats=[k for k,w in (('pdf',self.pdf),('docx',self.word),('odt',self.odt)) if w.isChecked()],
            pdf_full_findings=self.pdf.isChecked() and self.full_findings.isChecked(),depot_name=self.depot.text(),logo=base64.b64encode(logo).decode('ascii')))

    def save_report_profile(self):
        title,ok=QInputDialog.getText(self,'Lagre rapportprofil','Navn på egen profil:')
        if not ok:return
        try:
            title=profiles.name(title)
            if title.casefold() in {n.casefold() for n,_ in profiles.standards().values()}:raise ValueError('Standardprofilene kan ikke endres.')
            data=profiles.report_payload(dict(self.current_report_payload(),variant=self.current_variant()))
            key=self.profile_store.key(title)
            replace=self.profile_store.path(key).exists()
            if replace and not self.confirm_report('Rapportprofil','Erstatte eksisterende profil '+title+'?','Erstatt'):return
            key=self.profile_store.save(title,data,replace=replace)
            self.refresh_report_profiles(key)
            self.profile_status.setText('Lagret: '+title)
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Rapportprofil',str(exc))

    def profile_action(self,title,actions):
        action,ok=QInputDialog.getItem(self,title,'Velg handling:',actions,0,False)
        return action if ok else ''

    def export_profile(self,value,kind):
        path,_=QFileDialog.getSaveFileName(self,'Eksporter profil','','DWM-profil (*.json)')
        if not path:return
        if Path(path).suffix.lower()!='.json':path+='.json'
        if Path(path).resolve().is_relative_to(Path(self.work).resolve()):raise ValueError('Profilfil må lagres utenfor Work.')
        if Path(path).exists() and not self.confirm_report('Eksport','Erstatte valgt profilfil?','Erstatt'):return
        profiles.write(path,value,kind)
        QMessageBox.information(self,'Eksport','Profil eksportert. Kontroller depotnavn, logo og standardtekst før deling.')

    def import_profile(self,kind):
        path,_=QFileDialog.getOpenFileName(self,'Importer profil','','DWM-profil (*.json)')
        return profiles.read(path,kind) if path else None

    def manage_report_profiles(self):
        act=self.profile_action('Rapportprofiler',['Bruk valgt som standard','Importer profil','Eksporter valgt profil','Slett valgt egen profil'])
        try:
            key=self.report_profile.currentData()
            if act=='Bruk valgt som standard':
                self.apply_selected_profile()
                self.settings.setValue(self.default_profile_key(),key);self.settings.sync()
                self.profile_status.setText('Standard: '+self.report_profile.currentText())
            elif act=='Importer profil':
                row=self.import_profile('report')
                if row:
                    title,ok=QInputDialog.getText(self,'Importer rapportprofil','Lagre med navn:',text=row['name'])
                    if not ok:return
                    title=profiles.name(title);key=self.profile_store.key(title)
                    if title.casefold() in {n.casefold() for n,_ in profiles.standards().values()}:raise ValueError('Velg et annet navn enn standardprofil.')
                    replace=self.profile_store.path(key).exists()
                    if not self.confirm_report('Importer rapportprofil',('Erstatt ' if replace else 'Lagre ')+title+'? Inneholder depotoppsett og eventuell logo.','Importer'):return
                    key=self.profile_store.save(title,row['data'],replace=replace);self.refresh_report_profiles(key);self.apply_selected_profile()
            elif act=='Eksporter valgt profil':
                if key.startswith('standard:'):
                    raise ValueError('Eksporter hele LEGO-oppsettet via Depotprofil / rapportbygger → Eksporter depotprofil.')
                title,data=self._report_profiles[key]
                self.export_profile(profiles.envelope('report',title,data),'report')
            elif act=='Slett valgt egen profil':
                if not key.startswith('custom:'):raise ValueError('Standardprofil kan ikke slettes.')
                if self.confirm_report('Slett rapportprofil','Slette '+self.report_profile.currentText()+' lokalt? Eksporterte rapporter endres ikke.','Slett'):
                    self.profile_store.delete(key)
                    if self.settings.value(self.default_profile_key())==key:self.settings.remove(self.default_profile_key())
                    self.refresh_report_profiles('standard:medium');self.profile_modified()
        except (ValueError,OSError,RuntimeError,KeyError) as exc:QMessageBox.warning(self,'Rapportprofiler',str(exc))

    def refresh_delivery_relations(self):
        from app import report_delivery_relations_v032_a28 as model
        current=bool(self.delivery_relations and self.delivery_relations['binding']==model.binding(self.index))
        self.relations_include.blockSignals(True)
        self.relations_include.setChecked(current)
        self.relations_include.blockSignals(False)
        self.relations_include.setEnabled(current)
        self.relations_button.setEnabled(not self.relations_error)
        self.relations_status.setText(self.relations_error or ('Registrert for denne kontrollrevisjonen' if current else
            'Tidligere revisjon – kontroller og lagre på nytt' if self.delivery_relations else 'Ikke registrert'))

    def edit_delivery_relations(self):
        from app import report_delivery_relations_v032_a28 as model
        from .report_delivery_relations_v032_a28 import DeliveryRelationsDialog
        if not self.user_profile or not self.user_profile.organization_complete:
            self.edit_report_user()
            if not self.user_profile or not self.user_profile.organization_complete:return
        d=DeliveryRelationsDialog(self,self.delivery_relations['data'] if self.delivery_relations else model.blank())
        if d.exec()!=QDialog.DialogCode.Accepted:return
        try:
            value=model.record(d.data,self.index,self.user_profile.name)
            self.delivery_relations=model.save(self.work,self.snapshot,self.index,value,self.delivery_relations)
        except (ValueError,OSError,RuntimeError,TypeError) as exc:
            QMessageBox.warning(self,'Leveransekontekst',str(exc));return
        self.refresh_delivery_relations();self.invalidate()

    def effective_layout(self):
        from app import report_layout_v032_a27 as model
        return model.validate(dict(self._layout_data,template=self.front_template.currentData()))

    def load_report_layout(self,data):
        from app import report_layout_v032_a27 as model
        self._layout_data=model.validate(data)
        self.front_template.setCurrentIndex(self.front_template.findData(data['template']))
        rows,missing=model.load_references(data['texts'])
        self.text_resources=rows
        self.text_resource_status.setText(str(len(rows))+' valgte tekstrevisjoner'+
            (' · '+str(len(missing))+' mangler eksakt revisjon – importer eller fjern binding.' if missing else '.'))

    def edit_report_layout(self):
        from .report_layout_v032_a27 import LayoutDialog
        try:
            dialog=LayoutDialog(self,self.effective_layout(),getattr(self.user_profile,'organization',''))
            if dialog.exec()!=QDialog.DialogCode.Accepted:return
            self.load_report_layout(dialog.data);self.profile_modified();self.invalidate()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Rapportoppsett',str(exc))

    def manage_text_resources(self):
        from .report_text_resources_v032_a25 import TextResourcesDialog
        from app import report_layout_v032_a27 as model
        try:
            data=self.effective_layout()
            rows,missing=model.load_references(data['texts'])
            dialog=TextResourcesDialog(self,getattr(self.user_profile,'organization',''),rows)
            if dialog.exec()!=QDialog.DialogCode.Accepted:return
            selected={r['resource_id']:r for r in model.references(dialog.selected)}
            missing_ids={r['resource_id'] for r in missing}
            refs=[]
            for ref in data['texts']:
                rid=ref['resource_id']
                if rid in selected:refs.append(selected.pop(rid))
                elif rid in missing_ids:refs.append(ref)
            refs+=list(selected.values())
            self.load_report_layout(dict(data,texts=refs));self.profile_modified();self.invalidate()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Tekstressurser',str(exc))

    def manage_system_profiles(self):
        act=self.profile_action('Systemprofiler',['Importer profil','Importer sentralt systemregister','Eksporter lagret profil','Slett lagret profil'])
        try:
            if act=='Importer profil':
                row=self.import_profile('system')
                if not row:return
                title=row['name'];key=core.system_description_key(title)
                if not self.confirm_report('Importer systemprofil',('Erstatt ' if self.settings.contains(key) else 'Lagre ')+title+'? Lokal historikk beholdes.','Importer'):return
                self.settings.setValue(key,json.dumps({'model':'dwm.report-system-profile.v1',**row['data']},ensure_ascii=False))
                labels={k:v for k,v in self.profile_index().items() if k.casefold()!=title.casefold()}
                labels[title]=True;self.settings.setValue('a8/system_profile_labels',json.dumps(labels,ensure_ascii=False));self.settings.sync()
                self.refresh_profile_completer();self.inherit_system_profile()
            elif act=='Importer sentralt systemregister':
                from app.report_context_v032_a21 import load_system_register
                path,_=QFileDialog.getOpenFileName(self,'Importer sentralt systemregister','','JSON (*.json)')
                if not path:return
                rows=load_system_register(path)
                labels=self.profile_index()
                conflicts=sum(self.settings.contains(core.system_description_key(key)) for key in rows)
                if not self.confirm_report('Importer systemregister',str(len(rows))+' systemprofiler; '+str(conflicts)+' eksisterende ID-er erstattes. Lokal systemhistorikk og Work beholdes.','Importer'):return
                for key,data in rows.items():
                    self.settings.setValue(core.system_description_key(key),json.dumps({'model':'dwm.report-system-profile.v1',**data},ensure_ascii=False))
                    labels={k:v for k,v in labels.items() if k.casefold()!=key.casefold()}
                    labels[key]=True
                self.settings.setValue('a8/system_profile_labels',json.dumps(labels,ensure_ascii=False));self.settings.sync()
                self.refresh_profile_completer();self.inherit_system_profile()
            elif act in ('Eksporter lagret profil','Slett lagret profil'):
                labels=self.profile_index();query=self.system_profile.text().strip()
                # Also permit exact pre-index legacy profiles.
                candidates=sorted(set(labels)|({query} if query and self.settings.contains(core.system_description_key(query)) else set()))
                if not candidates:raise ValueError('Ingen profiler. Tast full tidligere ID for en eldre profil.')
                title,ok=QInputDialog.getItem(self,'Systemprofil','Velg lagret profil:',candidates,0,False)
                if not ok:return
                key=core.system_description_key(title)
                if not self.settings.contains(key):raise ValueError('Profilen finnes ikke.')
                if act=='Eksporter lagret profil':
                    self.export_profile(profiles.envelope('system',title,core.read_system_profile(str(self.settings.value(key)))),'system')
                elif self.confirm_report('Slett systemprofil','Slette '+title+' lokalt? Rapportutkast og Work endres ikke.','Slett'):
                    self.settings.remove(key)
                    self.settings.setValue('a8/system_profile_labels',json.dumps({k:v for k,v in labels.items() if k.casefold()!=title.casefold()},ensure_ascii=False))
                    self.settings.sync();self.refresh_profile_completer()
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Systemprofiler',str(exc))

    def open_report_folder(self):
        path=self.published if self.published else Path(self.folder.text())
        if not path.is_absolute() or not path.is_dir():
            QMessageBox.warning(self,'Rapportmappe','Mappen finnes ikke ennå. Velg en eksisterende mappe eller generer rapporten.');return
        self.open_local(path)

    def confirm_report(self,title,prompt,accept):
        box=QMessageBox(QMessageBox.Icon.Question,title,prompt,parent=self)
        yes=box.addButton(accept,QMessageBox.ButtonRole.AcceptRole)
        no=box.addButton('Avbryt',QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no);box.setEscapeButton(no);box.exec()
        return box.clickedButton()==yes

    def profile_index(self):
        try:
            rows=json.loads(str(self.settings.value('a8/system_profile_labels','{}')))
            return rows if isinstance(rows,dict) else {}
        except (ValueError,TypeError):return {}

    def refresh_profile_completer(self):
        completer=QCompleter(sorted(self.profile_index()),self.system_profile)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.system_profile.setCompleter(completer)

    def read_named_system_profiles(self):
        result={}
        for key in self.profile_index():
            raw=self.settings.value(core.system_description_key(key),None)
            if raw is not None:
                try:result[key]=core.read_system_profile(str(raw))
                except ValueError:continue
        return result

    def system_association_key(self):
        from hashlib import sha256
        identity=self.snapshot.get('work_identity') or {}
        if not identity.get('job_uid'):return None
        data=[identity['job_uid'],self.delivery_context['system_id'],self.delivery_context['system_name'],self.delivery_context['system_version']]
        return 'a21/system-association/'+sha256(json.dumps(data,ensure_ascii=False).encode('utf-8')).hexdigest()

    def remember_system_association(self,profile):
        key=self.system_association_key()
        if key:self.settings.setValue(key,profile);self.settings.sync()

    def inherit_system_profile(self):
        from app.report_context_v032_a21 import select_system_profile
        rows=self.read_named_system_profiles()
        selected=select_system_profile(rows,system_id=self.delivery_context['system_id'],
            system_name=self.delivery_context['system_name'])
        association=self.system_association_key()
        remembered=self.settings.value(association,'') if association else ''
        if remembered in rows:selected=remembered
        # A matching profile can fill missing generic information only.
        if selected and not self.system_description.toPlainText().strip():
            row=rows[selected]
            self.system_profile.setText(selected)
            self.system_description.setPlainText(row['description'])
            if not self.system_name.text().strip():self.system_name.setText(row['name'])
            if not self.system_vendor.text().strip():self.system_vendor.setText(row['vendor'])

    def show_context_status(self,*_):
        from app.report_context_v032_a21 import depot_disagreements
        if not hasattr(self,'context_status'):return
        selected=self._depot_profiles.get(self.depot_profile.currentData())
        conflicts=depot_disagreements(self.delivery_context,self.user_profile,selected,self.depot.text())
        info=['Leveransemetadata fra Work' if self.delivery_context['sha256'] else 'Ingen entydig importert leveransemetadata']
        if self.delivery_context['warning']:info.append(self.delivery_context['warning'])
        if not self.user_profile or not self.user_profile.organization_complete:
            info.append('Registrer organisasjon og kortnavn i brukerprofilen.')
        if conflicts:info.append('Avvik i depotidentitet: '+ '; '.join(label+': '+value for label,value in conflicts))
        if self.delivery_context['local_history']:info.append('Kontroller at opplysningene ved innlevering egner seg som lokal systemhistorikk.')
        self.context_status.setText(' · '.join(info))

    def edit_report_user(self):
        from app.user_profile import load_user_profile
        from .depot_review_v019_a2 import ReviewUserProfileDialog
        from app.report_context_v032_a21 import depot_context
        if ReviewUserProfileDialog(self).exec_policy()==QDialog.DialogCode.Accepted:
            self.user_profile=load_user_profile()
            if self.user_profile:self.reviewer.setText(self.user_profile.name)
            if not self.depot.text().strip():
                self.depot.setText(depot_context(self.delivery_context,self.user_profile,self._depot_profiles.get(self.depot_profile.currentData())))
            self.show_context_status()

    def load_system_description(self):
        try:
            from noark5_workflow.reporting.report_composition_v032_a8 import profile_matches
            query=self.system_profile.text().strip()
            labels=self.profile_index()
            profiles={}
            for profile in labels:
                raw=self.settings.value(core.system_description_key(profile),None)
                if raw is not None:
                    try:profiles[profile]=core.read_system_profile(str(raw))
                    except ValueError:continue
            exact=self.settings.value(core.system_description_key(query),None) if query else None
            if exact is not None:
                profile=query;value=exact
            else:
                matches=profile_matches(query,profiles)
                if not matches:
                    raise ValueError('Ingen søkbare profiler. Eldre profiler uten navn må hentes én gang med full, tidligere system-ID og lagres på nytt.')
                profile=matches[0]
                if len(matches)>1:
                    profile,ok=QInputDialog.getItem(self,'Systemprofiler','Velg treff (ID, systemnavn eller leverandør):',matches,0,False)
                    if not ok:return
                value=self.settings.value(core.system_description_key(profile))
            data=core.read_system_profile(str(value))
            if not self.confirm_report('Systembeskrivelse','Hent '+profile+' og erstatt generell profiltekst, navn og leverandør? Lokal historikk beholdes. Kontroller at eldre tekst ikke inneholder kommuneopplysninger.','Hent profil'):
                return
            self.system_profile.setText(profile)
            self.system_description.setPlainText(data['description'])
            self.system_name.setText(data['name']);self.system_vendor.setText(data['vendor'])
            self.remember_system_association(profile)
            if not data['name'] or not data['vendor']:
                QMessageBox.information(self,'Eldre systemprofil','Systemnavn eller leverandør mangler i lagret profil. Fyll inn feltene og velg Husk for å komplettere profilen.')
        except ValueError as exc:
            QMessageBox.warning(self,'Systembeskrivelse',str(exc))

    def save_system_description(self):
        try:
            key=core.system_description_key(self.system_profile.text())
            value=json.dumps({'model':'dwm.report-system-profile.v1',**core.system_profile_payload(self.system_description.toPlainText(),self.system_name.text(),self.system_vendor.text())},ensure_ascii=False)
            if self.settings.contains(key) and self.settings.value(key)!=value:
                if not self.confirm_report('Systembeskrivelse','Erstatte lagret beskrivelse for denne systemprofilen?','Erstatt'):
                    return
            if not self.confirm_report('Systembeskrivelse','Lagre kun generell systemtekst for gjenbruk? Lokal systemhistorikk blir ikke lagret.','Lagre'):
                return
            self.settings.setValue(key,value)
            labels=self.profile_index();profile=self.system_profile.text().strip()
            labels={k:v for k,v in labels.items() if k.casefold()!=profile.casefold()}
            labels[profile]=True
            self.settings.setValue('a8/system_profile_labels',json.dumps(labels,ensure_ascii=False))
            self.settings.sync()
            self.refresh_profile_completer();self.remember_system_association(profile)
            QMessageBox.information(self,'Systembeskrivelse','Lagret lokalt for eksplisitt gjenbruk. Ikke endret i Work.')
        except ValueError as exc:
            QMessageBox.warning(self,'Systembeskrivelse',str(exc))

    def choose(self):
        value=QFileDialog.getExistingDirectory(self,'Velg sikker overordnet rapportmappe',self.folder.text())
        if value:self.folder.setText(value)
    def invalidate(self,*_):
        if self.worker is not None:return
        self.export.setEnabled(False);self.open_pdf.setEnabled(False);self.open_word.setEnabled(False);self.open_odt.setEnabled(False);self.files.clear();self.browser.clear();self.open_file.setEnabled(False);self._current=None
        if self.pdf_document:self.pdf_document.close()
        if self.prepared:
            self.prepared.close()
            self.prepared=None
        self.status.setText('Valg endret – generer ny full forhåndsvisning. Tidligere eksport kan fortsatt åpnes via hovedrapport/mappe.')
    def busy(self,state):
        self.activity.setVisible(state)
        self.parameter_toggle.setEnabled(not state)
        if state:self.open_file.setEnabled(False);self.open_pdf.setEnabled(False);self.open_word.setEnabled(False);self.open_odt.setEnabled(False);self.open_report.setEnabled(False)
        elif self._current:self.open_file.setEnabled(Path(self._current).suffix in ('.html','.pdf','.docx','.odt'))
        if not state:
            self.update_format_buttons();self.open_report.setEnabled(bool(self.prepared or self.published))
        for w in self.inputs:w.setEnabled(not state)
        if not state:
            from app import report_delivery_relations_v032_a28 as relations
            self.relations_button.setEnabled(not self.relations_error)
            self.relations_include.setEnabled(bool(self.delivery_relations and self.delivery_relations["binding"]==relations.binding(self.index)))
        self.full_findings.setEnabled(not state and self.pdf.isChecked())
        self.editable_e.setEnabled(not state and (self.word.isChecked() or self.odt.isChecked()))
        self.build.setEnabled(not state);self.direct_build.setEnabled(not state);self.open_folder.setEnabled(not state);self.cancel.setEnabled(state);self.files.setEnabled(not state)
        self.export.setEnabled(not state and self.prepared is not None and not self.prepared.published)
    def run_task(self,fn,success):
        self.busy(True);self.worker=_Worker(self,fn)
        self.worker.ready.connect(success);self.worker.failed.connect(self.failed)
        self.worker.progress.connect(lambda n:self.status.setText(f'Genererer rapport · {n} kildeposter behandlet …'))
        self.worker.finished.connect(self._task_finished);self.worker.start()
    def _task_finished(self):
        direct=self._direct and self.prepared is not None and not self.worker.isInterruptionRequested()
        self._direct=False
        self.worker=None;self.busy(False)
        if direct:self.publish()
    def failed(self,message):
        self.status.setText('Rapportarbeid avbrutt eller feilet: '+message)
        QMessageBox.warning(self,'Rapportprosess',message)
    def prepare(self,direct=False):
        if self.worker is not None:return
        if not self.user_profile or not self.user_profile.organization_complete:
            QMessageBox.information(self,'Brukerprofil','Registrer navn, brukernavn, e-post, organisasjon og kortnavn før du genererer rapport.')
            self.edit_report_user()
            if not self.user_profile or not self.user_profile.organization_complete:return
        self.invalidate()
        scope=core.REPORT_SCOPE
        formats=tuple(fmt for fmt,w in (('pdf',self.pdf),('docx',self.word),('odt',self.odt)) if w.isChecked())
        base=Path(self.folder.text())
        if not base.is_absolute():
            QMessageBox.warning(self,'Rapportmål','Velg en absolutt målmappe.');return
        created=datetime.now().astimezone()
        name='DWM_'+scope+'_'+created.strftime('%Y%m%d_%H%M%S_%f')
        target=base/name
        depot,header=self.depot.text(),self.header.currentData()
        from app.report_context_v032_a21 import depot_disagreements
        conflicts=depot_disagreements(self.delivery_context,self.user_profile,self._depot_profiles.get(self.depot_profile.currentData()),depot)
        if conflicts and not self.confirm_report('Kontroller arkivdepot','Oppgitt depot avviker fra: '+ '; '.join(label+': '+value for label,value in conflicts)+'. Bruke oppgitt depot i denne rapporten?', 'Bruk oppgitt depot'):return
        actors=dict(archive_creator=self.archive_creator.text(),archive_owner=self.archive_owner.text(),reviewer=self.reviewer.text())
        if 'odt' in formats and not self._libreoffice_available():
            QMessageBox.warning(self,'LibreOffice mangler','Fjern ODT-valget for å generere HTML/PDF/Word, eller angi lokal/portabel LibreOffice med DWM_LIBREOFFICE.');return
        full_findings=self.pdf.isChecked() and self.full_findings.isChecked()
        system_description=self.system_description.toPlainText()
        local_history=self.local_history.toPlainText();profile=self.system_profile.text()
        system_name=self.system_name.text();system_vendor=self.system_vendor.text();system_version=self.system_version.text()
        logo_data=self._profile_logo;logo_path='' if logo_data else self.logo.text()
        options=dict(self.options,sections=frozenset(k for k,w in self.modules.items() if w.isChecked()),detail_modules=frozenset(k for k,w in self.detail_modules.items() if w.isChecked()))
        presentation=None
        key=self.report_profile.currentData()
        if key and key.startswith('standard:'):
            try:
                presentation=depot_reports.presentation(self._depot_profiles.get(self.depot_profile.currentData()),scope,key.split(':',1)[1],self.current_variant())
                if self.depot_profile.currentData()!=depot_reports.DEFAULT_ID and self.depot.text()!=self._depot_profiles[self.depot_profile.currentData()].organization_name:
                    presentation['branding']={}
                    presentation['modified']=True
            except (ValueError,OSError,RuntimeError) as exc:
                QMessageBox.warning(self,'Rapportprofil',str(exc));return
        elif key and key.startswith('custom:'):
            try:
                presentation=depot_reports.a11_presentation(key,self._report_profiles[key][0],self._report_profiles[key][1],self.current_variant())
            except (ValueError,OSError,RuntimeError) as exc:
                QMessageBox.warning(self,'Rapportprofil',str(exc));return
        compact_logo_data=self._compact_logo
        from copy import deepcopy
        try:
            from app import report_layout_v032_a27 as layout_model
            report_layout=self.effective_layout()
            from app.report_letter_v032_a29 import validate as validate_letter
            letter_context=validate_letter({key:w.text() for key,w in self.letter_fields.items()}) if report_layout['template']=='letter' else None
            text_resources,missing=layout_model.load_references(report_layout['texts'])
            if missing:raise ValueError('Eksakte tekstrevisjoner mangler. Importer dem eller fjern bindingen i rapportbyggeren.')
            text_resources=deepcopy(text_resources)
        except (ValueError,OSError,RuntimeError) as exc:
            QMessageBox.warning(self,'Rapportoppsett',str(exc));return
        delivery_relations=deepcopy(self.delivery_relations) if self.relations_include.isChecked() else None
        text_decisions=[]
        from app.report_text_resources_v032_a25 import needs_resolution
        if any(needs_resolution(row) for row in text_resources):
            try:
                from app import report_text_resolution_v032_a26 as resolution
                from .report_text_resolution_v032_a26 import confirm_proposals
                ctx=resolution.context(self.snapshot,self.index,
                    actors=dict(actors,depot=depot),system_name=system_name,system_vendor=system_vendor,
                    system_version=system_version,target_name=target.name,generated_at=created.isoformat(),
                    catalog_revision=self.selection.revision,delivery_metadata_sha256=self.delivery_context['sha256'],delivery_relations=delivery_relations)
                text_decisions=confirm_proposals(self,resolution.proposals(text_resources,ctx))
                if text_decisions is None:return
            except (ValueError,OSError,RuntimeError) as exc:
                QMessageBox.warning(self,'Standardtekster',str(exc));return
        assessment_text={'ingress':self.assessment_ingress.isChecked(),'main':self.assessment_main.currentData()}
        summary_front_page=report_layout['template']=='summary'
        editable_full_findings=self.editable_e.isChecked() and bool(set(formats)&{'docx','odt'})
        self._direct=direct
        self.status.setText('Bygger kontrollert, privat rapportutkast …')
        def prepare_checked(cancelled,progress):
            from app.work_access_v032_a15 import check_report_access
            check_report_access(self.work, target.parent, cancelled=cancelled)
            return core.prepare_report(self.work,self.snapshot,self.index,target,
            selection=self.selection,depot_name=depot,header=header,**actors,
            cancelled=cancelled,progress=progress,formats=formats,pdf_full_findings=full_findings,system_description=system_description,local_system_history=local_history,system_profile=profile,system_name=system_name,system_vendor=system_vendor,system_version=system_version,delivery_metadata_sha256=self.delivery_context['sha256'],logo_path=logo_path,logo_data=logo_data,compact_logo_data=compact_logo_data,presentation=presentation,editable_full_findings=editable_full_findings,text_resources=text_resources,summary_front_page=summary_front_page,text_decisions=text_decisions,report_created_at=created.isoformat(),report_layout=report_layout,delivery_relations=delivery_relations,letter_context=letter_context,assessment_text=assessment_text,**options)
        self.run_task(prepare_checked,self.prepared_ready)
    def prepared_ready(self,prepared):
        self.prepared=prepared
        paths=[prepared.entry]+[p for p in sorted(prepared.files) if p!=prepared.entry]
        self.files.clear()
        manifest=json.loads((prepared.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        layout=manifest.get('report_annex_layout')
        from noark5_workflow.reporting.report_annex_layout_v032_a24 import preview_label
        for p in paths:self.files.addItem(preview_label(p,layout) if layout else p,p)
        self.files.setCurrentIndex(0)
        self.status.setText(f'Faglig rapport · {len(paths)} faktiske filer – UTKAST. Kontroller valgt faginnhold og skjerming før deling.')
        summary=manifest['report_scope_summary']
        counts=' · '.join(f"{v['reviewed_source_posts']} valgte kildeposter, samlevurderinger: {v['group_count']}, uttrekksvurderinger: {v['whole_assessments']}, øvrige registreringer: {v['other_professional_records']}"
                          for k,v in summary['selected'].items())
        self.status.setText(self.status.text()+' '+str(summary['finding_count'])+' kildeposter. '+counts)
        if prepared.cleanup_pending:self.status.setText(self.status.text()+' · Midlertidige filer ryddes automatisk.')
        self.update_format_buttons()
        self.parameter_toggle.setChecked(False)
        self.show_file()
    def show_file(self,*_):
        self._current=self.files.currentData();self.offsets=[0];self.raw_page=0
        self.render()
    def render(self):
        if not self._current or not (self.prepared or self.published):return
        root=self.prepared.folder if self.prepared else self.published
        try:
            path=core._file(root,self._current)
        except (OSError,ValueError) as exc:
            self.export.setEnabled(False);self.status.setText(str(exc));return
        self.preview_stack.setCurrentWidget(self.browser)
        self.open_file.setEnabled(path.suffix in ('.html','.pdf','.docx','.odt'))
        if self.pdf_document:self.pdf_document.close()
        if path.suffix=='.pdf':
            if self.pdf_document:
                self.pdf_document.load(str(path));self.preview_stack.setCurrentWidget(self.pdf_view)
            else:self.browser.setPlainText('Åpne den faktiske PDF-filen i ekstern leser.')
            self.raw_prev.setEnabled(False);self.raw_next.setEnabled(False)
        elif path.suffix in ('.docx','.odt'):
            self.browser.setPlainText('Åpne den faktiske redigerbare rapportfilen i ekstern leser for visuell kontroll. Endringer i frosset utkast sperrer eksport.')
            self.raw_prev.setEnabled(False);self.raw_next.setEnabled(False)
        elif path.suffix=='.html':
            self.browser.document().setBaseUrl(QUrl.fromLocalFile(str(path)))
            self.browser.setHtml(path.read_text(encoding='utf-8'))
            self.raw_prev.setEnabled(False);self.raw_next.setEnabled(False)
        else:
            # Text chunks are line-bounded; no whole CSV/JSONL allocation.
            with path.open('r',encoding='utf-8-sig',errors='replace') as stream:
                stream.seek(self.offsets[self.raw_page]);text=stream.read(64000);more=bool(stream.read(1))
                # Use the text stream's opaque cookie rather than byte offset.
                stream.seek(self.offsets[self.raw_page]);stream.read(len(text));next_pos=stream.tell()
            self.browser.setPlainText(text)
            if more and len(self.offsets)==self.raw_page+1:self.offsets.append(next_pos)
            self.raw_prev.setEnabled(self.raw_page>0);self.raw_next.setEnabled(more)
    def raw_step(self,delta):
        n=self.raw_page+delta
        if 0<=n<len(self.offsets):self.raw_page=n;self.render()
    def follow(self,url):
        if not self._current or not (self.prepared or self.published):return
        root=self.prepared.folder if self.prepared else self.published
        source=root/self._current
        resolved=QUrl.fromLocalFile(str(source)).resolved(url)
        if not resolved.isLocalFile():return
        path=Path(resolved.toLocalFile()).resolve()
        if not path.is_relative_to(root.resolve()):return
        rel=path.relative_to(root.resolve()).as_posix()
        i=self.files.findData(rel)
        if i>=0:
            self.files.setCurrentIndex(i)
            if resolved.fragment() and path.suffix=='.html':self.browser.scrollToAnchor(resolved.fragment())
    def update_format_buttons(self):
        for button,ext in ((self.open_pdf,'pdf'),(self.open_word,'docx'),(self.open_odt,'odt')):
            button.setEnabled(any(str(self.files.itemData(i)).endswith('.'+ext) for i in range(self.files.count())))

    def open_main(self):
        if self.prepared:
            self.files.setCurrentIndex(self.files.findData(self.prepared.entry));self.open_current()
        elif self.published:
            self.open_local(self.published/self.published_entry)

    def open_format(self,ext):
        from PySide6.QtWidgets import QInputDialog
        names=[str(self.files.itemData(i)) for i in range(self.files.count()) if str(self.files.itemData(i)).endswith('.'+ext)]
        if not names:return
        name=names[0]
        if len(names)>1:
            name,ok=QInputDialog.getItem(self,'Åpne rapport','Velg rapportfil',names,0,False)
            if not ok:return
        self.files.setCurrentIndex(self.files.findData(name))
        self.open_current()

    def open_local(self,path):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,'Åpne rapport','Filen kunne ikke åpnes.')
    def open_current(self):
        if not self._current or not (self.prepared or self.published):return
        root=self.prepared.folder if self.prepared else self.published
        try:
            path=core._file(root,self._current)
            if path.suffix not in ('.html','.pdf','.docx','.odt'):return
            if self.prepared and core._fingerprint(path)!=self.prepared.files[self._current]:
                raise ValueError('Forhåndsvisningen er endret; generer på nytt.')
            self.open_local(path)
        except (OSError,ValueError,KeyError) as exc:QMessageBox.warning(self,'Åpne rapport',str(exc))
    def publish(self):
        if not self.prepared or self.worker is not None:return
        prompt='Eksportere faglig rapport – '+str(len(self.prepared.files))+' filer til '+str(self.prepared.target)+'?\nKontroller innhold og skjermingsbehov. Ingen automatisk sending.'
        box=QMessageBox(QMessageBox.Icon.Question,'Bekreft rapporteksport',prompt,parent=self)
        yes=box.addButton('Eksporter',QMessageBox.ButtonRole.AcceptRole)
        no=box.addButton('Avbryt',QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no);box.exec()
        if box.clickedButton()!=yes:return
        if self.pdf_document:self.pdf_document.close()
        self.status.setText('Verifiserer og eksporterer frosset rapportpakke …')
        def publish_checked(cancelled,_progress):
            from app.work_access_v032_a15 import check_report_access
            check_report_access(self.prepared.folder, self.prepared.target.parent,
                                full=True, cancelled=cancelled)
            return self.prepared.publish(cancelled=cancelled)
        self.run_task(publish_checked,self.published_ready)
    def published_ready(self,path):
        self.published=path;self.last_folder=path.parent;self.open_folder.setEnabled(True)
        self.settings.setValue(self.pref_key,str(path.parent));self.settings.setValue(self.pref_key+'/a21',str(path.parent));self.settings.setValue('a23/depot_name',self.depot.text())
        if not self._profile_logo:self.settings.setValue(self.logo_key(),self.logo.text())
        self.published_entry=self.prepared.entry;self.open_report.setEnabled(True)
        self.status.setText('Eksport fullført – '+str(path))
        if self.prepared.cleanup_pending:self.status.setText(self.status.text()+' · Midlertidige filer ryddes automatisk.')
        self.prepared=None
        self.files.setCurrentIndex(max(0,self.files.findData(self.published_entry)));self.show_file()
        self.update_format_buttons()
        box=QMessageBox(QMessageBox.Icon.Information,'Rapport eksportert',
            'Rapportpakken er lagret. '+str(self.files.count())+' filer.\n'+str(path),parent=self)
        main=box.addButton('Åpne hovedrapport',QMessageBox.ButtonRole.ActionRole)
        folder=box.addButton('Åpne mappe',QMessageBox.ButtonRole.ActionRole)
        pdf=box.addButton('Åpne PDF',QMessageBox.ButtonRole.ActionRole) if self.open_pdf.isEnabled() else None
        word=box.addButton('Åpne Word',QMessageBox.ButtonRole.ActionRole) if self.open_word.isEnabled() else None
        odt=box.addButton('Åpne ODT',QMessageBox.ButtonRole.ActionRole) if self.open_odt.isEnabled() else None
        box.addButton('Lukk',QMessageBox.ButtonRole.AcceptRole);box.exec()
        if box.clickedButton()==main:self.open_local(path/self.published_entry)
        elif box.clickedButton()==folder:self.open_local(path)
        elif pdf is not None and box.clickedButton()==pdf:self.open_format('pdf')
        elif word is not None and box.clickedButton()==word:self.open_format('docx')
        elif odt is not None and box.clickedButton()==odt:self.open_format('odt')
    def cancel_work(self):
        if self.worker:self._direct=False;self.worker.requestInterruption();self.status.setText('Avventer sikker avbrytelse …')
    def done(self,result):
        if self.worker is not None:
            self.cancel_work()
            return
        if self.pdf_document:self.pdf_document.close()
        if self.prepared:
            self.prepared.close()
            self.prepared=None
        super().done(result)
    def closeEvent(self,event):
        if self.worker is not None:
            self.cancel_work();event.ignore();return
        super().closeEvent(event)

class OwnerExchangeDialog(QDialog):
    def __init__(self,parent,work,snapshot,index,user):
        super().__init__(parent);self.context=(work,snapshot,index);self.user=user;self.saved=None
        self.setWindowTitle('Arkiveiers innholdskontroll – dokumenter korrespondanse');self.resize(720,520)
        layout=QVBoxLayout(self);layout.addWidget(label('Registrer faktiske spørsmål, mottatte svar eller bekreftelser. Arkiveier har eget ansvar for innholdskontroll og journalføring. Dette er ikke arkiveierens elektroniske signatur og ikke depotvedtak.',self))
        form=QFormLayout();layout.addLayout(form)
        self.kind=QComboBox(self)
        for k,v in core.OWNER_TYPES.items():self.kind.addItem(v,k)
        self.question=QComboBox(self);self.question.addItem('Velg registrert spørsmål','')
        for a in core.owner_questions(*self.context):
            self.question.addItem(a['text'][:160],a['annotation_id'])
        self.party=QLineEdit(self);self.journal=QLineEdit(self);self.date=QLineEdit(date.today().isoformat(),self)
        self.text=QPlainTextEdit(self)
        form.addRow('Type',self.kind);form.addRow('Spørsmålsreferanse',self.question);form.addRow('Arkiveier / kontakt',self.party)
        form.addRow('Journalreferanse',self.journal);form.addRow('Dokumentdato',self.date);form.addRow('Faktisk tekst',self.text)
        self.kind.currentIndexChanged.connect(lambda:self.question.setEnabled(self.kind.currentData()!='question'));self.question.setEnabled(False)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,self)
        buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
    def save(self):
        kind=self.kind.currentData()
        try:
            self.saved=core.record_owner_exchange(*self.context,kind=kind,text=self.text.toPlainText(),
                party=self.party.text(),journal_reference=self.journal.text(),document_date=self.date.text(),
                question_id=self.question.currentData() if kind!='question' else '',user=self.user)
        except (ValueError,OSError,RuntimeError) as exc:QMessageBox.warning(self,'Arkiveier',str(exc));return
        self.accept()
