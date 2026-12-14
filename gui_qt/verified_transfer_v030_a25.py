"""Non-modal physical workspace and verifiable transfer UI in both modes."""
from __future__ import annotations

from pathlib import Path
import threading

from app import verified_transfer_v030_a25 as transfer
from app.user_profile import user_data_dir,load_user_profile
from app.context_log_v030_a18 import protected_roots
from app.storage_layouts import storage_layout_labels


def open_workspace(window):
    from PySide6.QtCore import QThread,Signal,Qt,QEvent,QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import (QApplication,QDialog,QVBoxLayout,QHBoxLayout,QLabel,
        QPushButton,QLineEdit,QComboBox,QTreeWidget,QTreeWidgetItem,QFileDialog,
        QMessageBox,QCheckBox,QProgressBar,QListWidget,QAbstractItemView,
        QDialogButtonBox,QSplitter,QHeaderView)
    from .index_windows_v030_a17 import blocked,_set_reopen
    if blocked(window):return
    existing=getattr(window,'_a25_workspace_dialog',None)
    if existing is not None:
        existing.show();existing.raise_();existing.activateWindow();return
    try:
        base=user_data_dir()/'physical-transfers';base.mkdir(parents=True,exist_ok=True)
        catalog=transfer.WorkspaceCatalog(base)
        profiles=storage_layout_labels()
    except (OSError,ValueError,RuntimeError) as exc:
        QMessageBox.warning(window,'Arbeidsområde',str(exc));return
    api=window.api

    class Task(QThread):
        result=Signal(object)
        failure=Signal(str)
        progress=Signal(int,int,str)
        def __init__(self,fn,parent):
            super().__init__(parent);self.fn=fn;self.stop=threading.Event()
        def run(self):
            try:self.result.emit(self.fn(self.stop.is_set,self.progress.emit))
            except Exception as exc:self.failure.emit(str(exc))

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(window)
            self.setWindowTitle('Fysisk arbeidsområde og verifisert overføring')
            self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
            self.resize(1250,780)
            self.task=None;self.selected_entries=None;self.done_callback=None
            window.installEventFilter(self)
            QApplication.instance().aboutToQuit.connect(self.shutdown)
            layout=QVBoxLayout(self)
            note=QLabel('Fysisk arbeidsområde er adskilt fra DWM Work og Source. '
                        'Forhåndskontroll leser og hasher valgt kilde, men kopierer ikke. '
                        'Overføring bruker unik målmappe. Ingen overskriving eller automatisk godkjenning.')
            note.setWordWrap(True);layout.addWidget(note)
            self.source=QLineEdit();self.source.setReadOnly(True)
            self.parent_path=QLineEdit();self.parent_path.setReadOnly(True)
            self.controls=[]
            for title,edit,fn in [('Kilde (leses)',self.source,self.pick_source),
                                  ('Målforelder',self.parent_path,self.pick_parent)]:
                row=QHBoxLayout();row.addWidget(QLabel(title));row.addWidget(edit,1)
                button=QPushButton('Velg mappe…');button.clicked.connect(fn);row.addWidget(button)
                self.controls.append(button);layout.addLayout(row)
            row=QHBoxLayout();layout.addLayout(row)
            self.purpose=QComboBox()
            for k,v in transfer.ROLES.items():self.purpose.addItem(v,k)
            row.addWidget(QLabel('Formål'));row.addWidget(self.purpose)
            self.profile=QComboBox()
            for key,label in profiles.items():self.profile.addItem(label,key)
            profile_id=(api.settings or {}).get('storage_layout_profile')
            if self.profile.findData(profile_id)>=0:self.profile.setCurrentIndex(self.profile.findData(profile_id))
            row.addWidget(QLabel('Lagringsprofil'));row.addWidget(self.profile)
            self.engine=QComboBox()
            self.engine.addItem('Auto (Python / Robocopy)', 'auto');self.engine.addItem('Python','python')
            import os
            if os.name=='nt':self.engine.addItem('Robocopy (Windows)','robocopy')
            row.addWidget(self.engine)
            self.link=QCheckBox('Knytt til aktiv jobb (eksakt Source/Work)');row.addWidget(self.link)
            self.controls.extend((self.purpose,self.profile,self.engine,self.link))
            row=QHBoxLayout();layout.addLayout(row)
            for text,fn in [('Hele kilden',self.all_entries),('Velg filer/mapper…',self.select_entries),
                            ('Registrer eksisterende arbeidsområde…',self.register_area),
                            ('Bruk valgt arbeidsområde som målforelder',self.use_area),
                            ('Forhåndskontroll / lag plan…',self.prepare)]:
                self.button(row,text,fn)
            self.selection_text=QLabel('Utvalg: hele kilden')
            layout.addWidget(self.selection_text)
            self.status=QLabel('Velg kilde og mål, deretter forhåndskontroll.')
            self.status.setWordWrap(True);layout.addWidget(self.status)
            self.bar=QProgressBar();self.bar.hide();layout.addWidget(self.bar)
            split=QSplitter(Qt.Orientation.Vertical);layout.addWidget(split,1)
            self.areas=QTreeWidget();self.areas.setHeaderLabels(['Registrerte arbeidsområder','Formål','Profil','Registrert','ID'])
            self.plan_tree=QTreeWidget();self.plan_tree.setHeaderLabels(['Plan / status','Filer','Bytes','Formål','Kilde','Mål','ID'])
            for tree in (self.areas,self.plan_tree):
                tree.setRootIsDecorated(False);tree.setUniformRowHeights(True)
                tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                tree.header().setStretchLastSection(True);split.addWidget(tree)
            row=QHBoxLayout();layout.addLayout(row)
            for text,fn in [('Start / prøv igjen…',self.start),('Åpne lokal loggmappe',self.open_log),
                            ('Åpne målmappe',self.open_target),('Åpne registerrot',self.open_base),('Oppdater',self.reload)]:
                self.button(row,text,fn)
            self.cancel_button=QPushButton('Avbryt');self.cancel_button.clicked.connect(self.cancel)
            self.cancel_button.setEnabled(False);row.addWidget(self.cancel_button)
            close=QPushButton('Lukk');close.clicked.connect(self.close);row.addWidget(close)
            self.reload()

        def button(self,row,text,fn):
            button=QPushButton(text);button.clicked.connect(fn);row.addWidget(button);self.controls.append(button)
        def failure(self,exc):
            self.status.setText(str(exc));QMessageBox.warning(self,'Arbeidsområde / overføring',str(exc))
        def allowed(self):
            if blocked(window):return False
            if getattr(api,'running',False) or getattr(window,'_worker',None) is not None:
                self.failure('Vent til pågående jobb er ferdig.');return False
            return True
        def launch(self,fn,callback):
            if self.task is not None or not self.allowed():return
            self.done_callback=callback
            for b in self.controls:b.setEnabled(False)
            self.cancel_button.setEnabled(True)
            self.bar.setRange(0,0);self.bar.show();self.status.setText('Undersøker…')
            self.task=Task(fn,self);self.task.result.connect(self.done)
            self.task.failure.connect(self.failure);self.task.progress.connect(self.update_progress)
            self.task.finished.connect(self.finished_task)
            stack=getattr(window,'_a17_index_windows',None)
            if stack is None:stack=window._a17_index_windows=[]
            stack.append(self);_set_reopen(window)
            self.task.start()
        def update_progress(self,done,total,text):
            self.bar.setRange(0,total or 0);self.bar.setValue(done);self.status.setText(text)
        def done(self,value):self.done_callback(value)
        def finished_task(self):
            self.task.deleteLater();self.task=None;self.cancel_button.setEnabled(False)
            stack=getattr(window,'_a17_index_windows',[])
            if self in stack:stack.remove(self)
            _set_reopen(window)
            for b in self.controls:b.setEnabled(True)
            self.bar.hide()
        def cancel(self):
            if self.task:self.task.stop.set();self.status.setText('Avventer trygg avslutning…')
        def reject(self):
            if self.task is not None:self.cancel();return
            super().reject()
        def closeEvent(self,e):
            if self.task is not None:self.cancel();e.ignore();return
            super().closeEvent(e)
        def eventFilter(self,obj,event):
            if obj is window and event.type()==QEvent.Type.Close and self.task is not None:
                self.cancel();event.ignore();return True
            return False
        def shutdown(self):
            if self.task is not None:self.task.stop.set();self.task.wait()
        def pick_source(self):
            path=QFileDialog.getExistingDirectory(self,'Velg kildemappe',self.source.text())
            if path:self.source.setText(path);self.all_entries()
        def pick_parent(self):
            path=QFileDialog.getExistingDirectory(self,'Velg eksisterende målforelder (ledig diskplass)',self.parent_path.text())
            if path:self.parent_path.setText(path)
        def all_entries(self):
            self.selected_entries=None;self.selection_text.setText('Utvalg: hele kilden')
        def select_entries(self):
            try:
                if not self.source.text():raise ValueError('Velg kildemappe først')
                root=transfer.directory(self.source.text())
                chooser=QDialog(self);chooser.setWindowTitle('Velg direkte filer/mapper');chooser.resize(700,550)
                layout=QVBoxLayout(chooser);items=QListWidget()
                items.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
                for p in sorted(root.iterdir(),key=lambda p:p.name.casefold()):
                    items.addItem(p.name)
                    if self.selected_entries and p.name in self.selected_entries:items.item(items.count()-1).setSelected(True)
                layout.addWidget(QLabel('Velg ett eller flere direkte barn. Valgte mapper kopieres med innhold.'))
                layout.addWidget(items)
                buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
                buttons.accepted.connect(chooser.accept);buttons.rejected.connect(chooser.reject);layout.addWidget(buttons)
                if chooser.exec()==QDialog.DialogCode.Accepted:
                    selected=[i.text() for i in items.selectedItems()]
                    if not selected:raise ValueError('Velg minst én fil eller mappe')
                    self.selected_entries=selected;self.selection_text.setText(f'Utvalg: {len(selected)} direkte barn')
            except (OSError,ValueError,RuntimeError) as exc:self.failure(exc)
        def register_area(self):
            if not self.allowed():return
            path=QFileDialog.getExistingDirectory(self,'Registrer eksisterende fysisk arbeidsområde')
            if not path:return
            if QMessageBox.question(self,'Registrer område','Registrere mappe og valgt formål/profil? Ingen filer kopieres eller godkjennes.')!=QMessageBox.StandardButton.Yes:return
            role=self.purpose.currentData();profile=self.profile.currentData();roots=protected_roots(api)
            def fn(cancel,progress):return catalog.register(path,role,profile,Path(path).name,protected=roots)
            self.launch(fn,lambda _: (self.reload(),self.status.setText('Eksisterende område registrert, ikke innholdsverifisert')))
        def use_area(self):
            item=self.areas.currentItem()
            if not item:return
            uid=item.text(4)
            def fn(cancel,progress):return catalog.resolve(uid)
            def selected(value):
                path,row=value;self.parent_path.setText(str(path))
                self.purpose.setCurrentIndex(self.purpose.findData(row['role']))
                idx=self.profile.findData(row['profile'])
                if idx>=0:self.profile.setCurrentIndex(idx)
                self.status.setText('Registrert område valgt. Ny unik undermappe ved overføring.')
            self.launch(fn,selected)
        def context(self,source):
            profile=load_user_profile()
            context={'user':{k:v for k,v in profile.log_identity().items() if k!='email'} if profile else {}}
            if not self.link.isChecked():return context
            ws=api.workspace();jid=ws.active_job_id
            job=next((j for j in ws.jobs if j.job_id==jid),None)
            if not job:raise ValueError('Velg aktiv jobb først')
            sources=[getattr(job,k,None) for k in ('source_extraction','source_root')]
            if not any(s and transfer.same(source,s) for s in sources):
                raise ValueError('Kilde samsvarer ikke med aktiv jobbs Source')
            work=getattr(job,'effective_work_operations',None) or getattr(job,'work_root',None)
            if not work:raise ValueError('Aktiv jobb mangler etablert Work')
            work=transfer.directory(work)
            uid=str(getattr(api._require_job(jid),'job_uid',''))
            from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
            OperationHistoryStore(work,uid)._assert_owner()
            context.update(job_id=jid,job_uid=uid,work=str(work),work_identity=transfer.identity(work.stat()),
                           joblist=str(ws.job_list_path or ''))
            return context
        def prepare(self):
            try:
                if not self.source.text() or not self.parent_path.text():raise ValueError('Velg kilde og målforelder')
                source,parent=self.source.text(),self.parent_path.text()
                role,profile=self.purpose.currentData(),self.profile.currentData()
                selection=None if self.selected_entries is None else tuple(self.selected_entries)
                roots=protected_roots(api);context=self.context(source)
                def fn(cancel,progress):
                    return transfer.prepare(base,source,parent,role=role,profile=profile,selection=selection,
                        protected=roots,context=context,cancelled=cancel,progress=lambda msg:progress(0,0,msg))
                def ready(p):
                    self.reload(p['id'])
                    free=p['free_at_plan'];enough=free>=p['bytes']+p['reserve']
                    self.status.setText(f"Plan: {p['files']} filer, {p['bytes']:,} bytes. Ledig målplass {free:,} bytes. "
                                        +('Plassanslag OK.' if enough else 'For lite plass.'))
                    QMessageBox.information(self,'Plan klar – ingen kopi',
                        self.status.text()+'\nMål: '+p['target']+'\nStart / prøv igjen krever nytt valg.')
                self.launch(fn,ready)
            except (OSError,ValueError,RuntimeError) as exc:self.failure(exc)
        def reload(self,selected_id=None):
            if not isinstance(selected_id,str):selected_id=None
            self.areas.clear()
            for r in catalog.rows():
                item=QTreeWidgetItem([r['path'],transfer.ROLES[r['role']],r['profile'],r['registered'],r['id']])
                item.setToolTip(0,r['path']);self.areas.addTopLevelItem(item)
            self.plan_tree.clear()
            for p in transfer.plans(base):
                s=transfer.latest_summary(p)
                item=QTreeWidgetItem([s['status'] if s else 'Planlagt',str(p['files']),str(p['bytes']),
                    transfer.ROLES[p['role']],p['source'],p['target'],p['id']])
                item.setData(0,Qt.ItemDataRole.UserRole,p)
                for i in range(item.columnCount()):item.setToolTip(i,item.text(i))
                self.plan_tree.addTopLevelItem(item)
                if p['id']==selected_id:self.plan_tree.setCurrentItem(item)
            for tree,cols in ((self.areas,4),(self.plan_tree,4)):
                for i in range(cols):tree.resizeColumnToContents(i)
        def current_plan(self):
            item=self.plan_tree.currentItem()
            if item is None:raise ValueError('Velg en plan')
            return item.data(0,Qt.ItemDataRole.UserRole)
        def start(self):
            try:
                p=self.current_plan()
                if QMessageBox.question(self,'Bekreft overføring',
                    f"{p['files']} filer / {p['bytes']:,} bytes\nFra: {p['source']}\nTil: {p['target']}\n"
                    'Ingen publisert fil overskrives. Tidligere kopier verifiseres på nytt. Fortsette?')!=QMessageBox.StandardButton.Yes:return
                roots=protected_roots(api);mode=self.engine.currentData()
                journal=getattr(window,'_a18_diagnostic',None)
                ctx=p['context']
                def notify(event,status,message,attempt):
                    if journal:
                        return journal.record(event,status=status,job_uid=ctx.get('job_uid',''),job_id=ctx.get('job_id',''),
                            joblist=ctx.get('joblist',''),run_id=attempt,operation_id=transfer.OPERATION_ID,message=message)
                # Job-linked evidence only if the same job is currently present
                # and its Work is still the same. Local transfer can resume otherwise.
                link_ok=False
                if ctx.get('job_uid'):
                    try:
                        actual=api._require_job(ctx['job_id'])
                        v=next(j for j in api.workspace().jobs if j.job_id==ctx['job_id'])
                        current_work=getattr(v,'effective_work_operations',None) or getattr(v,'work_root',None)
                        link_ok=actual.job_uid==ctx['job_uid'] and bool(current_work) and transfer.same(current_work,ctx['work'])
                    except (RuntimeError,ValueError,KeyError,StopIteration):pass
                def fn(cancel,progress):
                    result=transfer.run(p['folder'],mode=mode,protected=roots,cancelled=cancel,progress=progress,notify=notify)
                    if result['status']=='verified':
                        try:catalog.register(Path(p['target'])/'payload',p['role'],p['profile'],
                                             'Verifisert overføring '+p['id'],protected=roots)
                        except Exception as exc:
                            result['warnings'].append('Register: '+str(exc))
                            transfer.append_json(result['log'],dict(utc=transfer.utc(),event='register_error',error=str(exc)))
                    if ctx.get('job_uid'):
                        try:
                            if not link_ok:raise ValueError('Opprinnelig jobb/Work ikke tilgjengelig i aktiv liste; lokal logg beholdt')
                            transfer.record_job_history(p,result)
                        except Exception as exc:
                            result['warnings'].append('Work-historikk: '+str(exc))
                            transfer.append_json(result['log'],dict(utc=transfer.utc(),event='work_history_error',error=str(exc)))
                    return result
                def complete(result):
                    self.reload(p['id'])
                    text=f"{result['status']} – {result['copied']} kopiert, {result['reused']} gjenverifisert, {result['failed']} feil."
                    if result['error']:text+='\n'+result['error']
                    if result['warnings']:text+='\n'+'\n'.join(result['warnings'])
                    text+='\nLokal logg: '+result['log']
                    self.status.setText(text)
                    QMessageBox.information(self,'Overføring',text)
                self.launch(fn,complete)
            except (OSError,ValueError,RuntimeError) as exc:self.failure(exc)
        def open_base(self):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(base)))
        def open_log(self):
            try:
                p=self.current_plan();s=transfer.latest_summary(p)
                folder=Path(s['log']).parent if s else Path(p['folder'])
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(transfer.directory(folder))))
            except (OSError,ValueError,RuntimeError) as exc:self.failure(exc)
        def open_target(self):
            try:
                p=self.current_plan()
                target=transfer.directory(p['target'])
                # Opening a path is not proof it is the correct identity.
                import json
                transfer.existing_file(target/'transfer.json')
                marker=json.loads((target/'transfer.json').read_text(encoding='utf-8'))
                if marker!=dict(id=p['id'],manifest_sha256=p['manifest_sha256']):
                    raise ValueError('Målet har en annen overføringsidentitet')
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            except (OSError,ValueError,RuntimeError) as exc:self.failure(exc)

    dialog=Dialog();window._a25_workspace_dialog=dialog
    dialog.setModal(False);dialog.show()
    return dialog
