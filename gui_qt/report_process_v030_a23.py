"""Frozen A32 report preview, explicit export, and archive-owner correspondence."""
from pathlib import Path
from datetime import datetime, date
import json

from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSettings
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,
    QLineEdit,QPlainTextEdit,QTextBrowser,QPushButton,QFileDialog,QMessageBox,QDialogButtonBox,QCheckBox,QStackedWidget,QProgressBar)
from noark5_workflow.reporting import report_process_v030_a23 as core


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
    def __init__(self,parent,work,snapshot,index,selection,options,initial_scope='ks',last_folder=None):
        super().__init__(parent)
        self.work,self.snapshot,self.index,self.selection=work,snapshot,index,selection
        self.options=dict(options);self.prepared=None;self.worker=None;self.published=None;self.last_folder=last_folder
        self.setWindowTitle('Rapportprosess – faktisk forhåndsvisning og eksport')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True);self.setSizeGripEnabled(True)
        self.resize(1150,780);self.setMinimumSize(690,480)
        layout=QVBoxLayout(self)
        layout.addWidget(label('1. Velg mottaker og mål. 2. Generer frosset utkast. 3. Les alle sider og vedlegg. 4. Eksporter nøyaktig samme filer. Ikke automatisk deling eller depotvedtak.',self))
        form=QFormLayout();layout.addLayout(form)
        self.scope=QComboBox(self)
        for code,name in core.RECIPIENTS.items():self.scope.addItem(name,code)
        self.scope.setCurrentIndex(max(0,self.scope.findData(initial_scope)))
        self.depot=QLineEdit(self);self.depot.setPlaceholderText('Navn på depot – ikke utledet fra METS')
        self.recipient=QLineEdit(self)
        from hashlib import sha256
        self.settings=QSettings('IKAMR','DWM-Qt')
        self.pref_key='a23/report/'+sha256(str(Path(work).resolve()).encode()).hexdigest()
        self.depot.setText(str(self.settings.value('a23/depot_name','') or ''))
        self.header=QComboBox(self)
        for key,label_text in (('small','Kort'),('medium','Middels'),('full','Full')):self.header.addItem(label_text,key)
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
        self.folder=QLineEdit(str(last_folder or remembered or core.report_target_suggestion(work,joblist)),self)
        browse=QPushButton('Velg …',self);browse.clicked.connect(self.choose)
        pathrow=QHBoxLayout();pathrow.addWidget(self.folder,1);pathrow.addWidget(browse)
        form.addRow('Mottakertype',self.scope);form.addRow('Avsender / depot',self.depot)
        form.addRow('Mottakernavn',self.recipient);form.addRow('Rapportheader',self.header);form.addRow('Overordnet målmappe',pathrow)
        self.pdf=QCheckBox('PDF med vedlegg A–D',self);self.word=QCheckBox('Redigerbar Word-rapport',self)
        self.full_findings=QCheckBox('PDF: alle tekniske kildeposter (vedlegg E)',self)
        self.full_findings.setEnabled(False)
        self.system_description=QPlainTextEdit(self);self.system_description.setMaximumHeight(85);self.system_description.setPlaceholderText('Generell systembeskrivelse (kan gjenbrukes, uten lokale opplysninger)')
        form.addRow('Generell systembeskrivelse',self.system_description)
        self.local_history=QPlainTextEdit(self);self.local_history.setMaximumHeight(65)
        self.local_history.setPlaceholderText('Lokal bruk, periode, migrasjoner – ikke lagret i systemprofil')
        form.addRow('Lokal systemhistorikk',self.local_history)
        self.system_profile=QLineEdit(self);self.system_profile.setPlaceholderText('Egen systemprofil, f.eks. system-ID / systemversjon')
        profile_row=QHBoxLayout();profile_row.addWidget(self.system_profile,1)
        self.load_profile=QPushButton('Hent',self);self.save_profile=QPushButton('Husk',self)
        profile_row.addWidget(self.load_profile);profile_row.addWidget(self.save_profile)
        form.addRow('System-ID / gjenbruksprofil',profile_row)
        self.system_name=QLineEdit(self);self.system_name.setPlaceholderText('Systemnavn')
        self.system_vendor=QLineEdit(self);self.system_vendor.setPlaceholderText('Leverandør')
        system_row=QHBoxLayout();system_row.addWidget(self.system_name);system_row.addWidget(self.system_vendor)
        form.addRow('System og leverandør',system_row)
        self.load_profile.clicked.connect(self.load_system_description)
        self.save_profile.clicked.connect(self.save_system_description)
        formats=QHBoxLayout();formats.addWidget(label('HTML-pakke (alltid)',self));formats.addWidget(self.pdf);formats.addWidget(self.word)
        form.addRow('Rapportformater',formats)
        form.addRow('',self.full_findings)
        self.inputs=[self.scope,self.depot,self.recipient,self.header,self.folder,browse,self.pdf,self.word,self.full_findings,self.system_description,self.local_history,self.system_profile,self.system_name,self.system_vendor,self.load_profile,self.save_profile]
        self.pdf.toggled.connect(self.invalidate);self.word.toggled.connect(self.invalidate)
        self.pdf.toggled.connect(self.full_findings.setEnabled);self.full_findings.toggled.connect(self.invalidate)
        self.system_description.textChanged.connect(self.invalidate)
        self.local_history.textChanged.connect(self.invalidate);self.system_profile.textChanged.connect(self.invalidate)
        self.system_name.textChanged.connect(self.invalidate);self.system_vendor.textChanged.connect(self.invalidate)
        self.status=label('Alle tekniske funn inngår. Faglige kommentarer følger valgte mottakervalg. Rådata kan inneholde skjermingsverdig informasjon.',self);layout.addWidget(self.status)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.build=QPushButton('Generer full forhåndsvisning',self);self.build.clicked.connect(self.prepare);bar.addWidget(self.build)
        self.files=QComboBox(self);self.files.currentIndexChanged.connect(self.show_file);bar.addWidget(self.files,1)
        for title,fn in (('Zoom +',lambda:self.browser.zoomIn(1)),('Zoom −',lambda:self.browser.zoomOut(1))):
            b=QPushButton(title,self);b.clicked.connect(fn);bar.addWidget(b)
        self.browser=QTextBrowser(self);self.browser.setOpenLinks(False);self.browser.setOpenExternalLinks(False)
        self.browser.anchorClicked.connect(self.follow)
        self.browser.setStyleSheet('QTextBrowser { background-color: white; color: #1a2c3b; }')
        self.preview_stack=QStackedWidget(self);self.preview_stack.addWidget(self.browser);layout.addWidget(self.preview_stack,1)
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
        self.open_pdf=QPushButton('PDF …',self);self.open_word=QPushButton('Word …',self)
        for button,ext in ((self.open_pdf,'pdf'),(self.open_word,'docx')):
            button.setEnabled(False);button.clicked.connect(lambda checked=False,ext=ext:self.open_format(ext));bottom.addWidget(button)
        self.open_folder=QPushButton('Åpne rapportmappe',self);self.open_folder.setEnabled(False);self.open_folder.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.published))));bottom.addWidget(self.open_folder)
        bottom.addStretch(1);close=QPushButton('← Tilbake',self);close.clicked.connect(self.reject);bottom.addWidget(close)
        from .action_priority_v031_a20 import emphasize
        for b in (self.build,self.export):emphasize(b,'primary')
        for b in (self.raw_prev,self.raw_next,close):emphasize(b,'navigation')
        self.scope.currentIndexChanged.connect(self.invalidate);self.header.currentIndexChanged.connect(self.invalidate)
        for w in (self.depot,self.recipient,self.folder):w.textChanged.connect(self.invalidate)
    def load_system_description(self):
        try:
            key=core.system_description_key(self.system_profile.text())
            value=self.settings.value(key,None)
            if value is None:
                raise ValueError('Ingen lagret beskrivelse for denne systemprofilen.')
            if self.system_description.toPlainText().strip() and self.system_description.toPlainText()!=str(value):
                if QMessageBox.question(self,'Systembeskrivelse','Erstatte teksten i dette rapportutkastet?')!=QMessageBox.StandardButton.Yes:
                    return
            if QMessageBox.question(self,'Systembeskrivelse','Kontroller at profilen bare inneholder generell systemtekst. Eldre profiler kan inneholde kommuneopplysninger. Hent teksten for gjennomgang?')!=QMessageBox.StandardButton.Yes:
                return
            data=core.read_system_profile(str(value))
            self.system_description.setPlainText(data['description'])
            self.system_name.setText(data['name']);self.system_vendor.setText(data['vendor'])
        except ValueError as exc:
            QMessageBox.warning(self,'Systembeskrivelse',str(exc))

    def save_system_description(self):
        try:
            key=core.system_description_key(self.system_profile.text())
            value=json.dumps({'model':'dwm.report-system-profile.v1',**core.system_profile_payload(self.system_description.toPlainText(),self.system_name.text(),self.system_vendor.text())},ensure_ascii=False)
            if self.settings.contains(key) and self.settings.value(key)!=value:
                if QMessageBox.question(self,'Systembeskrivelse','Erstatte lagret beskrivelse for denne systemprofilen?')!=QMessageBox.StandardButton.Yes:
                    return
            if QMessageBox.question(self,'Systembeskrivelse','Lagre kun generell systemtekst for gjenbruk? Lokal systemhistorikk blir ikke lagret.')!=QMessageBox.StandardButton.Yes:
                return
            self.settings.setValue(key,value)
            self.settings.sync()
            QMessageBox.information(self,'Systembeskrivelse','Lagret lokalt for eksplisitt gjenbruk. Ikke endret i Work.')
        except ValueError as exc:
            QMessageBox.warning(self,'Systembeskrivelse',str(exc))

    def choose(self):
        value=QFileDialog.getExistingDirectory(self,'Velg sikker overordnet rapportmappe',self.folder.text())
        if value:self.folder.setText(value)
    def invalidate(self,*_):
        if self.worker is not None:return
        self.export.setEnabled(False);self.open_pdf.setEnabled(False);self.open_word.setEnabled(False);self.files.clear();self.browser.clear();self.open_file.setEnabled(False);self._current=None
        if self.pdf_document:self.pdf_document.close()
        if self.prepared:
            try:self.prepared.close()
            except OSError as exc:self.status.setText('Midlertidig rapport må ryddes manuelt: '+str(exc))
            self.prepared=None
        self.status.setText('Valg endret – generer ny full forhåndsvisning. Tidligere eksport kan fortsatt åpnes via hovedrapport/mappe.')
    def busy(self,state):
        self.activity.setVisible(state)
        if state:self.open_file.setEnabled(False);self.open_pdf.setEnabled(False);self.open_word.setEnabled(False);self.open_report.setEnabled(False)
        elif self._current:self.open_file.setEnabled(Path(self._current).suffix in ('.html','.pdf','.docx'))
        if not state:
            self.update_format_buttons();self.open_report.setEnabled(bool(self.prepared or self.published))
        for w in self.inputs:w.setEnabled(not state)
        self.full_findings.setEnabled(not state and self.pdf.isChecked())
        self.build.setEnabled(not state);self.cancel.setEnabled(state);self.files.setEnabled(not state)
        self.export.setEnabled(not state and self.prepared is not None and not self.prepared.published)
    def run_task(self,fn,success):
        self.busy(True);self.worker=_Worker(self,fn)
        self.worker.ready.connect(success);self.worker.failed.connect(self.failed)
        self.worker.progress.connect(lambda n:self.status.setText(f'Behandlet {n} funn …'))
        self.worker.finished.connect(self._task_finished);self.worker.start()
    def _task_finished(self):
        self.worker=None;self.busy(False)
    def failed(self,message):
        self.status.setText('Rapportarbeid avbrutt eller feilet: '+message)
        QMessageBox.warning(self,'Rapportprosess',message)
    def prepare(self):
        if self.worker is not None:return
        self.invalidate()
        scope=self.scope.currentData()
        formats=tuple(fmt for fmt,w in (('pdf',self.pdf),('docx',self.word)) if w.isChecked())
        base=Path(self.folder.text())
        if not base.is_absolute():
            QMessageBox.warning(self,'Rapportmål','Velg en absolutt målmappe.');return
        name='DWM_'+scope+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        target=base/name
        depot,recipient,header=self.depot.text(),self.recipient.text(),self.header.currentData()
        full_findings=self.pdf.isChecked() and self.full_findings.isChecked()
        system_description=self.system_description.toPlainText()
        local_history=self.local_history.toPlainText();profile=self.system_profile.text()
        system_name=self.system_name.text();system_vendor=self.system_vendor.text()
        self.status.setText('Bygger kontrollert, privat rapportutkast …')
        self.run_task(lambda cancelled,progress:core.prepare_report(self.work,self.snapshot,self.index,target,
            selection=self.selection,recipient=scope,depot_name=depot,recipient_name=recipient,header=header,
            cancelled=cancelled,progress=progress,formats=formats,pdf_full_findings=full_findings,system_description=system_description,local_system_history=local_history,system_profile=profile,system_name=system_name,system_vendor=system_vendor,**self.options),self.prepared_ready)
    def prepared_ready(self,prepared):
        self.prepared=prepared
        paths=[prepared.entry]+[p for p in sorted(prepared.files) if p!=prepared.entry]
        self.files.clear()
        for p in paths:self.files.addItem(p,p)
        self.files.setCurrentIndex(0)
        self.status.setText(f'{core.RECIPIENTS[prepared.recipient]} · {len(paths)} faktiske filer – UTKAST. '+('Intern pakke – ikke send hele pakken. ' if prepared.recipient=='internal' else '')+'Kontroller valgt faginnhold og skjerming før deling.')
        summary=json.loads((prepared.folder/'evidensmanifest.json').read_text(encoding='utf-8'))['report_scope_summary']
        counts=' · '.join(f"{core.RECIPIENTS[k]}: {v['reviewed_source_posts']} vurderte kildeposter + {v['professional_records']} faglige registreringer"
                          for k,v in summary['selected'].items())
        self.status.setText(self.status.text()+' '+str(summary['finding_count'])+' kildeposter. '+counts)
        self.update_format_buttons()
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
        self.open_file.setEnabled(path.suffix in ('.html','.pdf','.docx'))
        if self.pdf_document:self.pdf_document.close()
        if path.suffix=='.pdf':
            if self.pdf_document:
                self.pdf_document.load(str(path));self.preview_stack.setCurrentWidget(self.pdf_view)
            else:self.browser.setPlainText('Åpne den faktiske PDF-filen i ekstern leser.')
            self.raw_prev.setEnabled(False);self.raw_next.setEnabled(False)
        elif path.suffix=='.docx':
            self.browser.setPlainText('Åpne den faktiske Word-filen i ekstern leser for visuell kontroll. Endringer i frosset utkast sperrer eksport.')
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
        for button,ext in ((self.open_pdf,'pdf'),(self.open_word,'docx')):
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
            name,ok=QInputDialog.getItem(self,'Åpne rapport','Velg mottakerrapport',names,0,False)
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
            if path.suffix not in ('.html','.pdf','.docx'):return
            if self.prepared and core._fingerprint(path)!=self.prepared.files[self._current]:
                raise ValueError('Forhåndsvisningen er endret; generer på nytt.')
            self.open_local(path)
        except (OSError,ValueError,KeyError) as exc:QMessageBox.warning(self,'Åpne rapport',str(exc))
    def publish(self):
        if not self.prepared or self.worker is not None:return
        prompt='Eksportere '+core.RECIPIENTS[self.prepared.recipient]+' – '+str(len(self.prepared.files))+' filer til '+str(self.prepared.target)+'?\nKontroller mottaker og skjermingsbehov. Ingen automatisk sending.'
        if self.prepared.recipient=='internal':prompt+='\nKomplett intern pakke skal ikke sendes arkivskaper.'
        box=QMessageBox(QMessageBox.Icon.Question,'Bekreft rapporteksport',prompt,parent=self)
        yes=box.addButton('Eksporter',QMessageBox.ButtonRole.AcceptRole)
        no=box.addButton('Avbryt',QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no);box.exec()
        if box.clickedButton()!=yes:return
        if self.pdf_document:self.pdf_document.close()
        self.status.setText('Verifiserer og eksporterer frosset rapportpakke …')
        self.run_task(lambda cancelled,_progress:self.prepared.publish(cancelled=cancelled),self.published_ready)
    def published_ready(self,path):
        self.published=path;self.last_folder=path.parent;self.open_folder.setEnabled(True)
        self.settings.setValue(self.pref_key,str(path.parent));self.settings.setValue('a23/depot_name',self.depot.text())
        self.published_entry=self.prepared.entry;self.open_report.setEnabled(True)
        self.status.setText('Eksport fullført – '+str(path))
        try:self.prepared.close()
        except OSError as exc:self.status.setText('Eksportert; midlertidig mappe kunne ikke ryddes: '+str(exc))
        self.prepared=None
        self.files.setCurrentIndex(max(0,self.files.findData(self.published_entry)));self.show_file()
        self.update_format_buttons()
        box=QMessageBox(QMessageBox.Icon.Information,'Rapport eksportert',
            'Rapportpakken er lagret. '+str(self.files.count())+' filer.\n'+str(path),parent=self)
        main=box.addButton('Åpne hovedrapport',QMessageBox.ButtonRole.ActionRole)
        folder=box.addButton('Åpne mappe',QMessageBox.ButtonRole.ActionRole)
        box.addButton('Lukk',QMessageBox.ButtonRole.AcceptRole);box.exec()
        if box.clickedButton()==main:self.open_local(path/self.published_entry)
        elif box.clickedButton()==folder:self.open_local(path)
    def cancel_work(self):
        if self.worker:self.worker.requestInterruption();self.status.setText('Avventer sikker avbrytelse …')
    def done(self,result):
        if self.worker is not None:
            self.cancel_work()
            return
        if self.pdf_document:self.pdf_document.close()
        if self.prepared:
            try:self.prepared.close()
            except OSError as exc:QMessageBox.warning(self,'Opprydding',str(exc))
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
