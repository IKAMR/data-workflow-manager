"""Explicit volume registry for both Basic and Advanced; no automatic traversal."""
from __future__ import annotations

from pathlib import Path
import socket
import sqlite3
import threading

from app.volume_registry_v030_a24 import Registry,probe,windows_roots
from app.user_profile import user_data_dir


def open_registry(parent):
    from PySide6.QtCore import QThread,Signal,Qt,QEvent,QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
        QTreeWidget,QTreeWidgetItem,QHeaderView,QFileDialog,QInputDialog,QMessageBox,
        QCheckBox,QSplitter,QApplication)
    from .index_windows_v030_a17 import blocked
    if blocked(parent):return
    try:
        registry=Registry(user_data_dir()/'volume-registry.sqlite')
    except (OSError,RuntimeError,ValueError,sqlite3.Error) as exc:
        QMessageBox.warning(parent,'Diskregister',str(exc));return
    existing=getattr(parent,'_a24_volume_registry',None)
    if existing is not None:
        existing.show();existing.raise_();existing.activateWindow();return

    class Task(QThread):
        result=Signal(object)
        failed=Signal(str)
        def __init__(self,fn,owner):
            super().__init__(owner);self.fn=fn;self.stop=threading.Event()
        def run(self):
            try:self.result.emit(self.fn(self.stop.is_set))
            except Exception as exc:self.failed.emit(str(exc))

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setWindowTitle('Diskregister – volum, leveranse og inventar')
            self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
            self.resize(1220,750)
            self.task=None;self.observations={};self.callback=None
            parent.installEventFilter(self)
            QApplication.instance().aboutToQuit.connect(self.shutdown)
            layout=QVBoxLayout(self)
            note=QLabel('Klientlokal mapping, ikke identitet basert på stasjonsbokstav. '
                        'Ingen Source- eller Work-endring. Inventering skjer bare ved eksplisitt valg.')
            note.setWordWrap(True);layout.addWidget(note)
            actions=QHBoxLayout();layout.addLayout(actions)
            self.buttons=[]
            for label,fn in [('Undersøk stasjoner',self.discover),('Velg mappe / volum…',self.pick),
                    ('Bekreft samme volum…',self.confirm),('Registrer leveranse…',self.register_delivery),
                    ('Inventer valgt leveranse…',self.inventory)]:
                button=QPushButton(label);button.clicked.connect(fn);actions.addWidget(button);self.buttons.append(button)
            self.hash=QCheckBox('SHA-256 (leser alle filer)');actions.addWidget(self.hash)
            self.stop=QPushButton('Avbryt');self.stop.clicked.connect(self.cancel);self.stop.setEnabled(False);actions.addWidget(self.stop)
            catalog=QHBoxLayout();layout.addLayout(catalog)
            for title,fn in [('Eksporter katalog…',self.export_catalog),('Importer katalog…',self.import_catalog),('Vis filinventar…',self.detail)]:
                b=QPushButton(title);b.clicked.connect(fn);catalog.addWidget(b);self.buttons.append(b)
            catalog.addStretch()
            self.label=QLabel('Velg Undersøk stasjoner eller mappe. Ingen automatisk scanning.');layout.addWidget(self.label)
            split=QSplitter(Qt.Orientation.Vertical);layout.addWidget(split,1)
            self.volumes=QTreeWidget();self.volumes.setHeaderLabels(
                ['Klient / stasjon','Status','Label','Filsystem','Serienummer','Kapasitet GiB','Ledig GiB','Identitet'])
            self.deliveries=QTreeWidget();self.deliveries.setHeaderLabels(['Leveranse','Relativ sti','ID'])
            self.history=QTreeWidget();self.history.setHeaderLabels(['Inventering UTC','Filer','Bytes','Feil','SHA-256','ID'])
            for tree in (self.volumes,self.deliveries,self.history):
                split.addWidget(tree);tree.setRootIsDecorated(False)
                tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                tree.header().setStretchLastSection(True)
                tree.setUniformRowHeights(True)
            self.volumes.currentItemChanged.connect(self.show_deliveries)
            self.deliveries.currentItemChanged.connect(self.show_history)
            close=QPushButton('Lukk');close.clicked.connect(self.close);layout.addWidget(close)
            self.reload()

        def launch(self,fn,callback):
            if self.task is not None:return
            self.callback=callback
            for b in self.buttons:b.setEnabled(False)
            self.stop.setEnabled(True);self.label.setText('Arbeider…')
            self.task=Task(fn,self)
            self.task.result.connect(self.done)
            self.task.failed.connect(self.failed)
            self.task.finished.connect(self.finished_task)
            self.task.start()

        def done(self,value):
            self.callback(value)
        def failed(self,message):
            self.label.setText(message)
        def finished_task(self):
            self.task.deleteLater();self.task=None
            self.stop.setEnabled(False)
            for b in self.buttons:b.setEnabled(True)
        def cancel(self):
            if self.task:self.task.stop.set();self.label.setText('Avventer trygg avslutning…')
        def eventFilter(self,obj,event):
            if obj is parent and event.type()==QEvent.Type.Close and self.task is not None:
                self.cancel();event.ignore();return True
            return False
        def shutdown(self):
            if self.task is not None:
                self.task.stop.set();self.task.wait()
        def closeEvent(self,event):
            if self.task is not None:
                self.cancel();event.ignore();return
            super().closeEvent(event)
        def reject(self):
            if self.task is not None:self.cancel();return
            super().reject()

        def discover(self):
            def run(cancel):
                roots=windows_roots();found=[]
                for root in roots:
                    if cancel():raise InterruptedError('Undersøkelse avbrutt')
                    v=probe(root);registry.observe(v);found.append(v)
                if roots:registry.mark_unobserved(socket.gethostname(),set(roots))
                return found
            self.launch(run,self.observed)
        def pick(self):
            folder=QFileDialog.getExistingDirectory(self,'Velg mappe på volumet')
            if folder:
                def run(cancel):
                    v=probe(folder);registry.observe(v);return [v]
                self.launch(run,self.observed)
        def observed(self,items):
            for v in items:self.observations[(v.client,v.root)]=v
            self.reload();self.label.setText(f'{len(items)} volum(er) undersøkt. Ukjent identitet gir ingen automatisk kobling.')
        def reload(self):
            self.volumes.clear()
            rows=registry.mounts()
            keys={(r['client'],r['root']) for r in rows}
            for key,v in self.observations.items():
                if key not in keys:
                    rows.append(dict(client=v.client,root=v.root,status=v.status if v.identity else 'unknown',
                        label=v.label,filesystem=v.filesystem,serial=v.serial,capacity=v.capacity,free=v.free,identity=v.identity,volume_id=None))
            def gib(n):return '–' if n is None else f'{n/1024**3:.1f}'
            for r in rows:
                item=QTreeWidgetItem([r['client']+' / '+r['root'],r['status'],r['label'],r['filesystem'],
                    r['serial'],gib(r['capacity']),gib(r['free']),r['identity']])
                item.setData(0,Qt.ItemDataRole.UserRole,r)
                for col in range(item.columnCount()):item.setToolTip(col,item.text(col))
                self.volumes.addTopLevelItem(item)
            for col in range(7):self.volumes.resizeColumnToContents(col)
        def selected(self):
            item=self.volumes.currentItem()
            if item:return item.data(0,Qt.ItemDataRole.UserRole)
            return None
        def current_volume(self):
            r=self.selected()
            if not r or r['client']!=socket.gethostname():
                raise ValueError('Velg et volum på denne klienten')
            return r
        def confirm(self):
            try:
                r=self.current_volume();v=probe(r['root'])
                candidates=registry.candidates(v)
                if not candidates:raise ValueError('Ingen andre kandidater med samme serienummer og filsystem')
                labels=[f"{c['label']} | {c['identity']} | {c['id']}" for c in candidates]
                choice,ok=QInputDialog.getItem(self,'Bekreft samme volum','Velg tidligere volum (kontroller fysisk identitet):',labels,0,False)
                if not ok:return
                old=candidates[labels.index(choice)]
                if QMessageBox.question(self,'Bekreft identitet','Bekreft fysisk at dette er samme volum. Serienummer alene er ikke bevis. Historiske stier endres ikke.')!=QMessageBox.StandardButton.Yes:return
                registry.confirm_identity(v,old['id']);self.observed([v])
            except (ValueError,OSError,RuntimeError,sqlite3.Error) as exc:QMessageBox.warning(self,'Diskregister',str(exc))
        def register_delivery(self):
            try:
                r=self.current_volume()
                folder=QFileDialog.getExistingDirectory(self,'Velg eksisterende leveranse',r['root'])
                if not folder:return
                v=probe(folder)
                old_id=r['volume_id']
                if not old_id or registry.observe(v)!=old_id:raise ValueError('Valgt mappe ligger ikke på det valgte verifiserte volumet')
                label,ok=QInputDialog.getText(self,'Leveranse','Navn:',text=Path(folder).name)
                if not ok:return
                registry.register(v,folder,label);self.show_deliveries()
            except (ValueError,OSError,RuntimeError,sqlite3.Error) as exc:QMessageBox.warning(self,'Diskregister',str(exc))
        def show_deliveries(self,*_):
            self.deliveries.clear();self.history.clear()
            r=self.selected()
            if r and r['volume_id']:
                for d in registry.deliveries(r['volume_id']):
                    item=QTreeWidgetItem([d['label'],d['relative'],d['id']]);self.deliveries.addTopLevelItem(item)
                for col in range(2):self.deliveries.resizeColumnToContents(col)
        def show_history(self,*_):
            self.history.clear();item=self.deliveries.currentItem()
            if item:
                for row in registry.history(item.text(2)):
                    self.history.addTopLevelItem(QTreeWidgetItem([row['observed'],str(row['count']),str(row['bytes']),str(row['errors']),
                        'Ja' if row['hashed'] else 'Nei',row['id']]))
                for col in range(5):self.history.resizeColumnToContents(col)
        def export_catalog(self):
            if QMessageBox.question(self,'Eksporter diskregister','Katalogen inneholder volumidentitet, leveransenavn og relative stier. Del kun autorisert. Fortsette?')!=QMessageBox.StandardButton.Yes:return
            try:
                path=registry.export_catalog()
                QMessageBox.information(self,'Katalog eksportert',str(path))
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))
            except (ValueError,OSError,RuntimeError,sqlite3.Error) as exc:QMessageBox.warning(self,'Diskregister',str(exc))
        def import_catalog(self):
            path,_=QFileDialog.getOpenFileName(self,'Importer katalog','','JSON (*.json)')
            if not path:return
            try:
                v,d=registry.import_catalog(path);self.reload();self.label.setText(f'{v} volum, {d} leveranser lest. Ingen stasjonsmapping er endret.')
            except (ValueError,OSError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:QMessageBox.warning(self,'Diskregister',str(exc))
        def detail(self):
            item=self.history.currentItem()
            if not item:return
            iid=item.text(5)
            viewer=QDialog(self);viewer.setWindowTitle('Filinventar – lagret historikk');viewer.resize(1000,600)
            layout=QVBoxLayout(viewer)
            tree=QTreeWidget();tree.setHeaderLabels(['Relativ sti','Bytes','mtime_ns','SHA-256','Feil']);layout.addWidget(tree)
            tree.header().setStretchLastSection(True)
            nav=QHBoxLayout();layout.addLayout(nav);offset=[0]
            prev=QPushButton('← Forrige');nxt=QPushButton('Neste →');label=QLabel();nav.addWidget(prev);nav.addWidget(label);nav.addWidget(nxt)
            from .action_priority_v031_a20 import navigation as emphasize_navigation
            emphasize_navigation(prev,nxt)
            def load():
                rows=registry.page(iid,offset[0],201)
                tree.clear()
                for row in rows[:200]:
                    vals=[str(row[k]) if row[k] is not None else '' for k in ('relative','size','mtime_ns','sha256','error')]
                    child=QTreeWidgetItem(vals)
                    for col,value in enumerate(vals):child.setToolTip(col,value)
                    tree.addTopLevelItem(child)
                prev.setEnabled(offset[0]>0);nxt.setEnabled(len(rows)>200)
                label.setText(f'{offset[0]+1 if rows else 0}–{offset[0]+min(len(rows),200)}')
                for col in range(4):tree.resizeColumnToContents(col)
            def step(delta):offset[0]+=delta;load()
            prev.clicked.connect(lambda:step(-200));nxt.clicked.connect(lambda:step(200));load()
            viewer.setModal(False);viewer.show()
            self._detail_viewer=viewer
        def inventory(self):
            try:
                r=self.current_volume();item=self.deliveries.currentItem()
                if not item:raise ValueError('Velg en registrert leveranse')
                did=item.text(2);hashed=self.hash.isChecked()
                if QMessageBox.question(self,'Inventer leveranse','Undersøk alle underliggende filer? '+('SHA-256 leser hele innholdet.' if hashed else 'Kun filmetadata.'))!=QMessageBox.StandardButton.Yes:return
                def run(cancel):return registry.inventory(did,probe(r['root']),hash_files=hashed,cancelled=cancel)
                def done(x):
                    self.show_history();self.label.setText(f"Inventert {x['count']} filer, {x['bytes']} bytes, {x['errors']} feil")
                self.launch(run,done)
            except (ValueError,OSError,RuntimeError,sqlite3.Error) as exc:QMessageBox.warning(self,'Diskregister',str(exc))

    dialog=Dialog();parent._a24_volume_registry=dialog
    dialog.setModal(False);dialog.show()
    return dialog
