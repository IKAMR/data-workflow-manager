"""A48 integration: preserve the established workspace factories and file routes."""
from __future__ import annotations

from pathlib import Path
from datetime import datetime

from app import detail_viewer_v027_a48 as data


def install_setup():
    # This is the class imported dynamically by the real _open_setup in a6.
    # Install after the existing Setup/knowledge/tool decorators, not during
    # early Qt bootstrap. Local GUI preferences are committed only on Save.
    from . import setup_run_profiles_v022_a9 as module
    from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLineEdit, QMessageBox, QPushButton, QWidget, QSpinBox
    from .detail_viewer_v027_a48 import settings, SETTINGS_PREFIX, plain
    base = module.DwmSetupDialog
    if getattr(base,'_a48_detail_setup',False): return
    class SetupWithDetail(base):
        _a48_detail_setup = True
        def __init__(self, api, parent=None):
            super().__init__(api,parent)
            _,form = self._tab('Detaljviser')
            form.addRow(plain('Intern skrivebeskyttet visning er standard. Velg eventuelt en programfil per filtype. '
                             'Åpne kopi i valgt editor er en eksplisitt handling; den skriver aldri tilbake til Source eller Work.',self))
            self._a48_editors = {}
            for key,label in (('xml','XML / XSD'),('json','JSON'),('jsonl','JSONL'),('text','Tekst / logg / CSV')):
                host = QWidget(self); row = QHBoxLayout(host); row.setContentsMargins(0,0,0,0)
                field = QLineEdit(str(settings().value(SETTINGS_PREFIX+'editor/'+key,'') or ''),host)
                field.setPlaceholderText('Ikke valgt – intern viser'); row.addWidget(field,1)
                browse = QPushButton('Velg…',host); row.addWidget(browse)
                def choose(_checked=False, f=field):
                    name,_ = QFileDialog.getOpenFileName(self,'Velg editor',f.text() or str(Path.home()),'Programfiler (*.exe);;Alle filer (*)')
                    if name: f.setText(name)
                browse.clicked.connect(choose)
                clear = QPushButton('Fjern',host); row.addWidget(clear); clear.clicked.connect(field.clear)
                self._a48_editors[key]=field; form.addRow(label,host)
            self._a48_orientation = QComboBox(self)
            for label,key in (('Siste brukte','last'),('Detaljer under','below'),('Detaljer til høyre','right')):
                self._a48_orientation.addItem(label,key)
            self._a48_orientation.setCurrentIndex(max(0,self._a48_orientation.findData(str(settings().value(SETTINGS_PREFIX+'orientation','last')))))
            form.addRow('Standard panelorientering:',self._a48_orientation)
            form.addRow(plain('Lokalt valg per vindu kan overstyre standard. Innstillingene er lokale for denne Windows-brukeren.',self))
            from app.index_policy_v027_a54 import BOUNDS, DEFAULT, from_settings, MIB
            _,resources = self._tab('Indeksering')
            from app.resource_survey_v027_a59 import auto_policy, POLICY_CHOICES
            self._a59_auto = QComboBox(self)
            for key, label in POLICY_CHOICES:
                self._a59_auto.addItem(label, key)
            try:
                policy_choice = auto_policy(api.settings)
            except ValueError:
                policy_choice = POLICY_CHOICES[0][0]
                resources.addRow(plain('Ugyldig lagret verdi for tidlig ressursundersøkelse. Velg og lagre ny verdi.',self))
            self._a59_auto.setCurrentIndex(self._a59_auto.findData(policy_choice))
            resources.addRow('Tidlig ressursundersøkelse:', self._a59_auto)
            resources.addRow(plain('Gjelder bare tidlig planlegging. Ordinær preflight og sikkerhetskontroll ved faktisk indeksstart beholdes.',self))
            resources.addRow(plain('Grenser for A280 og dokumentetterarbeid. Endret policy gir ny indeksrevisjon; gamle indekser slettes ikke. Ingen OCR.',self))
            policy=from_settings(api.settings) or DEFAULT
            self._a54_limits={}
            for key,label,scale in (('file_bytes','Maks filstørrelse (MiB)',MIB),('text_chars','Maks teksttegn',1),
                    ('pdf_pages','Maks PDF-sider',1),('xml_bytes','Maks DOCX/XML (MiB)',MIB),('timeout','Tidsgrense per fil (s)',1),
                    ('worker_rss','Minnegrense tekstprosess (MiB)',MIB),('entries','Maks inventaroppføringer',1),
                    ('depth','Maks mappedybde',1),('reserve','Diskreserve (MiB)',MIB)):
                widget=QSpinBox(self); minimum,maximum=BOUNDS[key]; widget.setRange(minimum//scale,maximum//scale)
                widget.setValue(getattr(policy,key)//scale); resources.addRow(label,widget); self._a54_limits[key]=(widget,scale)
            reset=QPushButton('Bruk standardgrenser',self)
            def defaults():
                for key,(widget,scale) in self._a54_limits.items(): widget.setValue(getattr(DEFAULT,key)//scale)
            reset.clicked.connect(defaults); resources.addRow(reset)
        def _updates(self):
            from app.index_policy_v027_a54 import KEY, Limits
            result=super()._updates()
            result[KEY]=Limits(**{k:w.value()*scale for k,(w,scale) in self._a54_limits.items()}).as_dict()
            from app.resource_survey_v027_a59 import AUTO_KEY
            result[AUTO_KEY]=self._a59_auto.currentData()
            return result
        def _save(self):
            paths={key:field.text().strip() for key,field in self._a48_editors.items()}
            try:
                for path in paths.values():
                    if path: data.editor_command(path,'copy')
            except ValueError as exc:
                QMessageBox.warning(self,'Detaljviser',str(exc)); return
            super()._save()
            # _save in the inherited Setup accepts only after api.save_setup.
            if self.result() == self.DialogCode.Accepted:
                prefs=settings()
                for key,path in paths.items(): prefs.setValue(SETTINGS_PREFIX+'editor/'+key,path)
                prefs.setValue(SETTINGS_PREFIX+'orientation',self._a48_orientation.currentData())
                prefs.sync()
    module.DwmSetupDialog=SetupWithDetail


def manifest_digest(snapshot, relative):
    if not isinstance(snapshot,dict): return ''
    rows=[r for r in snapshot.get('evidence_manifest',[]) if isinstance(r,dict) and r.get('path')==relative and r.get('sha256')]
    values={str(r['sha256']) for r in rows}
    if len(values)>1: raise data.DetailError('Motstridende SHA-256-referanser for valgt fil')
    return next(iter(values),'')


def install_ks():
    from . import ks_paged_v023_a12 as module
    from .detail_viewer_v027_a48 import open_work
    from PySide6.QtWidgets import QMessageBox
    base=module.KsWorkshopDialog
    if getattr(base,'_a48_detail_installed',False): return
    class KsWithDetail(base):
        _a48_detail_installed=True
        def _open_relative(self,relative):
            if not data.supported(relative): return super()._open_relative(relative)
            try:
                expected=manifest_digest(getattr(self,'snapshot',None),str(relative))
                open_work(self,self.work,str(relative),expected,context='Kvalitetssikring · valgt lagret kilde')
            except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'Evidens',str(exc))
    module.KsWorkshopDialog=KsWithDetail
    # OccurrenceInspectDialog can be imported under different aliases; retain
    # the class and replace only the explicit evidence-opening method.
    from . import ks_inspector_v023_a1 as inspector
    cls=inspector.OccurrenceInspectDialog
    if not getattr(cls,'_a48_detail_installed',False):
        old=cls._open_evidence
        def open_evidence(self):
            relative=str(self.data.get('source_ref') or '')
            if not data.supported(relative): return old(self)
            # source_sha256 here may describe the original imported report,
            # not the normalized Work file; do not assert an unrelated hash.
            return open_work(self,self.work,relative,context='Arkade-evidens · valgt lagret fil')
        cls._open_evidence=open_evidence; cls._a48_detail_installed=True


def install_classic():
    from . import result_center_v0110_a4 as module
    from .detail_viewer_v027_a48 import open_ref
    from PySide6.QtWidgets import QMessageBox
    base=module.ResultCenterWindow
    if getattr(base,'_a48_detail_installed',False): return
    class ClassicWithDetail(base):
        _a48_detail_installed=True
        def _open_file_path(self,raw):
            if not data.supported(raw): return super()._open_file_path(raw)
            refs={}
            for shot in self._snapshots:
                try:
                    ref=data.absolute_work_ref(shot.job.work,Path(str(raw)))
                    refs[(ref.root,ref.relative)]=ref
                except (OSError,ValueError,RuntimeError): continue
            if len(refs)!=1:
                QMessageBox.warning(self,'Evidens','Kildefilen kan ikke knyttes entydig til valgt Work.'); return
            return open_ref(self,next(iter(refs.values())),context='Resultatvisninger · valgt fil')
    module.ResultCenterWindow=ClassicWithDetail


def local_time(value):
    try:
        stamp=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        if stamp.tzinfo is None: return str(value)+' (tidssone ukjent)'
        return stamp.astimezone().strftime('%d.%m.%Y %H:%M:%S %z')
    except (ValueError,TypeError): return str(value)+' (tidssone ukjent)'


def extend_main(base):
    """Preserve exact result/log routes and reuse the native mode transitions."""
    if not callable(getattr(base,'_a11_open_operation_results',None)): return base
    class MainWithDetail(base):
        def _enter_basic(self):
            controller=getattr(self,'_a57_mode_geometry',None)
            previous=controller.before_switch() if controller else None
            try:
                return super()._enter_basic()
            finally:
                if controller: controller.after_switch(previous)

        def _leave_basic(self):
            controller=getattr(self,'_a57_mode_geometry',None)
            previous=controller.before_switch() if controller else None
            try:
                return super()._leave_basic()
            finally:
                if controller: controller.after_switch(previous)

        def closeEvent(self,event):
            from .index_windows_v030_a17 import blocked
            if blocked(self):
                event.ignore();return
            pending=getattr(self,'_a16_pending_dialog',None)
            if pending is not None:
                pending.showNormal();pending.raise_();pending.activateWindow()
                event.ignore();return
            controller=getattr(self,'_a57_mode_geometry',None)
            if controller: controller.save()
            return super().closeEvent(event)

        def _a44_action(self):
            result=super()._a44_action()
            self._a57_primary_kind=result[1]
            return result

        def _sync_basic_status(self):
            result = super()._sync_basic_status()
            waiting = bool(getattr(self, '_a8_waiting_for_plan', False))
            panel = getattr(self, 'basic_pinned_panel', None)
            if panel is not None and waiting and getattr(self, '_basic_active', False):
                panel.show()
                self.basic_pinned_status.setText('Venter på brukerens valg av indeksering – ingen deljobb startet.')
                self.basic_pinned_operation.setText('Kjøreplan og indekser… åpner ventende ressursvindu igjen.')
                self.basic_pinned_message.setText('Ressursundersøkelsen er separat fra ordinær kjøring.')
                for bar in (self.basic_pinned_progress, self.basic_pinned_operation_progress):
                    bar.setRange(0, 100)
                    bar.setValue(0)
                    bar.hide()
                self.basic_pinned_stop_button.setEnabled(False)
                self._a8_waiting_ui = True
            elif panel is not None and getattr(self, '_a8_waiting_ui', False):
                self.basic_pinned_progress.show()
                self.basic_pinned_operation_progress.show()
                self._a8_waiting_ui = False
            return result

        def _start_worker(self, jobs, *, request_id=None):
            # Both existing ordinary single/batch routes enter here. Selective
            # afterwork retains its separate, report-bound preflight.
            from .index_windows_v030_a17 import blocked
            if blocked(self) or getattr(self, '_a59_start_pending', False):
                return None
            self._a59_start_pending = True
            try:
                if getattr(self, '_a58_installed', False):
                    jobs = list(jobs)
                    from .run_planning_v027_a58 import before_start
                    if jobs and callable(getattr(getattr(self, 'api', None), 'planning_targets', None)):
                        from .start_registration_v030_a29 import prepare_start
                        if not prepare_start(self, jobs):
                            return None
                    if jobs and not before_start(self, jobs):
                        return None
                self._a29_reinspect = False
                self._a29_reinspect_offered = False
                while True:
                    result = (super()._start_worker(jobs) if request_id is None
                              else super()._start_worker(jobs, request_id=request_id))
                    if not self._a29_reinspect:
                        return result
                    self._a29_reinspect = False
                    self._a29_reinspect_offered = True
                    self._a58_approved = None
                    if not before_start(self, jobs):
                        return None
            finally:
                self._a58_approved = None
                self._a29_save_checked = False
                self._a29_reinspect = False
                self._a29_reinspect_offered = False
                self._a3_run_without_joblist = False
                self._a59_start_pending = False

        def _review_preflight(self, job_ids, *, operation_id=None):
            from .index_windows_v030_a17 import blocked
            if blocked(self):return None
            pending=getattr(self,'_a16_pending_dialog',None)
            if pending is not None:
                pending.showNormal();pending.raise_();pending.activateWindow()
                return None
            result=(super()._review_preflight(job_ids) if operation_id is None
                    else super()._review_preflight(job_ids, operation_id=operation_id))
            if result is not None and operation_id is None and getattr(self,'_a58_approved',None):
                from .run_planning_v027_a58 import approval_issues, _warning
                try:
                    issues = approval_issues(self)
                    if issues:
                        from .start_registration_v030_a29 import offer_reinspection
                        if (getattr(self, '_a29_save_checked', False)
                                and not getattr(self, '_a29_reinspect_offered', False)
                                and offer_reinspection(self, issues)):
                            self._a29_reinspect = True
                        else:
                            _warning(self, '\n'.join(issues) +
                                     '\nIngen kjøring startet. Kontroller endringen og velg Start kontroll for nytt ressursanslag.')
                        return None
                except (OSError,ValueError,RuntimeError) as exc:
                    _warning(self,exc);return None
            return result

        def _v022_refresh_selector(self, *, force=False):
            # The selector signature used to omit the worker/API lock state.
            # A final refresh with unchanged jobs could leave it disabled.
            busy = bool(getattr(self, '_worker', None) is not None
                        or getattr(getattr(self, 'api', None), 'running', False)
                        or getattr(self, '_job_controls_running', False))
            changed = getattr(self, '_a63_selector_busy', None) != busy
            self._a63_selector_busy = busy
            result = super()._v022_refresh_selector(force=force or changed)
            if busy:
                for name in ('v022_job_selector', 'v022_new_job_button',
                             'v022_save_job_button', 'v022_save_list_button'):
                    widget = getattr(self, name, None)
                    if widget is not None:
                        widget.setEnabled(False)
            return result

        def _set_running_ui(self, running):
            result = super()._set_running_ui(running)
            if hasattr(self, 'v022_job_selector'):
                self._v022_refresh_selector(force=True)
            return result

        def _a57_refresh_ui(self):
            if getattr(self,'_a57_ui_installed',False):
                from .ui_consolidation_v027_a57 import refresh
                refresh(self)
            if getattr(self,'_a58_installed',False):
                from .run_planning_v027_a58 import refresh as refresh_planning
                refresh_planning(self)
            if getattr(self,'_a61_advanced',None) is not None:
                from .advanced_planning_v027_a61 import refresh as refresh_advanced_planning
                refresh_advanced_planning(self)

        def _refresh(self,*args,**kwargs):
            result=super()._refresh(*args,**kwargs)
            if getattr(self,'_a55_index_installed',False):
                from .index_projection_v027_a55 import refresh
                refresh(self)
            self._a57_refresh_ui()
            return result

        def _a39_refresh(self):
            result=super()._a39_refresh()
            if getattr(self,'_a55_index_installed',False):
                from .index_projection_v027_a55 import refresh
                refresh(self)
            self._a57_refresh_ui()
            return result

        def _a12_open_ks_workshop(self, _checked=False):
            # Preserve the deliberate lazy native-Qt startup contract.
            from .navigation_v027_a45 import busy, selected
            if not busy(self) and selected(self):
                install_ks()
                from .ks_progress_v027_a50 import install as install_ks_progress
                install_ks_progress()
            return super()._a12_open_ks_workshop(_checked)

        def _a11_open_operation_results(self,operation_id,*,run_id=None):
            from .navigation_v027_a45 import selected,busy,identity,same_job,enter_shortcut
            from .ui_consolidation_v027_a57 import selected_key,run_summary
            from app.navigation_v027_a45 import exact_history
            from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QTreeWidget,QTreeWidgetItem,QPushButton,QMessageBox,QHBoxLayout
            from PySide6.QtCore import Qt
            from .detail_viewer_v027_a48 import open_ref,plain
            if busy(self) or not selected(self): return
            jid=selected(self)
            try:
                ident=identity(self,jid)
                event=exact_history(self.api.operation_history(jid),str(run_id)+'|'+operation_id) if run_id is not None else None
                if run_id is not None and event is None:
                    raise data.DetailError('Valgt historisk kjøring finnes ikke entydig')
                links=tuple(self.api.operation_result_links(jid,operation_id,run_id=run_id))
            except Exception as exc:
                QMessageBox.warning(self,'Resultater for deljobb',str(exc)); return
            # Summary before the user selects any file. Retain the registered
            # links and directory / non-text routes; no guessing by file date.
            parent=getattr(self,'_detached_run_window',None)
            if parent is None or not parent.isVisible(): parent=self
            dialog=QDialog(parent); dialog.setWindowTitle('Resultater for deljobb'); dialog.resize(880,520)
            layout=QVBoxLayout(dialog)
            if event:
                layout.addWidget(plain(run_summary(event,jid,local_time(event.recorded_at)),dialog))
            else:
                layout.addWidget(plain(jid+' · '+operation_id,dialog))
            layout.addWidget(plain(f'{len(links)} registrerte resultatfiler/-mapper. '
                 'En historisk filsti er ikke i seg selv SHA-attest for opprinnelige bytes.',dialog))
            tree=QTreeWidget(dialog); tree.setRootIsDecorated(False); tree.setHeaderLabels(('Resultat','Type')); layout.addWidget(tree,1)
            for i,link in enumerate(links):
                item=QTreeWidgetItem([str(link.relative_path),'Mappe' if link.is_directory else Path(link.path).suffix or 'Fil'])
                item.setData(0,Qt.ItemDataRole.UserRole,i); tree.addTopLevelItem(item)
            tree.setColumnWidth(0,650)
            if links: tree.setCurrentItem(tree.topLevelItem(0))
            def show(*_):
                if not same_job(self,ident): QMessageBox.warning(dialog,'Resultater','Jobben ble endret. Åpne på nytt.'); return
                index=selected_key(tree)
                if type(index) is not int or not 0<=index<len(links): return
                link=links[index]
                try:
                    if not link.is_directory and data.supported(link.path):
                        ref=data.absolute_work_ref(ident[2],Path(link.path))
                        open_ref(dialog,ref,context='Registrert resultatsti · '+jid+' · '+str(run_id or 'valgt deljobb'))
                    else:
                        # Keep the prior supported non-text/folder behavior,
                        # with containment checked again at the moment of use.
                        from PySide6.QtCore import QUrl
                        from PySide6.QtGui import QDesktopServices
                        root=Path(ident[2]).resolve(strict=True); p=Path(link.path).resolve(strict=True)
                        if not p.is_relative_to(root): raise data.DetailError('Resultat ligger utenfor Work')
                        if not link.is_directory and p.suffix.lower() not in ('.pdf','.html','.htm','.xlsx','.docx','.png','.jpg','.jpeg','.zip','.sqlite'):
                            raise data.DetailError('Filtypen åpnes ikke automatisk. Bruk Work-mappen ved behov.')
                        from .file_insight_v030_a20 import open_registered
                        open_registered(dialog,p,root=root,context='Registrert resultat')
                except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(dialog,'Resultater',str(exc))
            row=QHBoxLayout(); view=QPushButton('Vis valgt resultat',dialog); view.clicked.connect(show); row.addWidget(view)
            def update_view():
                index=selected_key(tree)
                view.setEnabled(type(index) is int and 0<=index<len(links))
            tree.itemSelectionChanged.connect(update_view); update_view()
            tree.itemDoubleClicked.connect(show)
            enter_shortcut(tree,show)
            if event:
                log=QPushButton('Vis kjørelogg',dialog)
                def show_log():
                    if same_job(self,ident): dialog.accept(); self._a11_open_history_log(str(run_id)+'|'+operation_id)
                log.clicked.connect(show_log); row.addWidget(log)
            close=QPushButton('Lukk',dialog); close.clicked.connect(dialog.reject); row.addWidget(close); layout.addLayout(row)
            for button in dialog.findChildren(QPushButton):
                button.setAutoDefault(False); button.setDefault(False)
            dialog.exec()
    from .index_windows_v030_a17 import guard_main_class
    return guard_main_class(MainWithDetail)


def install_analysis(window):
    """Compact groups reuse the original buttons and callbacks, no new engine."""
    from PySide6.QtWidgets import QGridLayout,QMenu,QPushButton
    if not getattr(window,'_analysis_v027_a46_installed',False) or getattr(window,'_analysis_v027_a48_installed',False): return False
    base=window._analysis_dialog_class
    class AnalysisWithDetail(base):
        def __init__(self,snapshot,parent=None):
            super().__init__(snapshot,parent)
            layout=self.layout(); row=QGridLayout(); row.setSpacing(6)
            next_cell=0
            def add_control(button):
                nonlocal next_cell
                button.setAutoDefault(False); button.setDefault(False)
                row.addWidget(button,next_cell//3,next_cell%3)
                next_cell+=1
            # Explicit known controls from a5/a6/a27/a33/a34/a46/a47. Preserve
            # clicked connections, enablement and existing scope calculations.
            known={b.objectName():b for b in self.findChildren(QPushButton) if b.objectName()}
            standard=next((layout.itemAt(i).widget() for i in range(layout.count())
                           if isinstance(layout.itemAt(i).widget(),QPushButton) and layout.itemAt(i).widget().text().startswith('Standardtekster')),None)
            def take(b):
                if b is None: return None
                # Remove from the actual containing layout, including small
                # horizontal action rows from a33/a34.
                def remove(l):
                    if l.indexOf(b)>=0: l.removeWidget(b); return True
                    for i in range(l.count()):
                        child=l.itemAt(i).layout()
                        if child is not None and remove(child): return True
                    return False
                if remove(layout):
                    b.setAutoDefault(False); b.setDefault(False); b.hide(); return b
                return None
            def menu_group(title,entries):
                entries=[(label,take(b)) for label,b in entries if b is not None]
                entries=[(label,b) for label,b in entries if b is not None]
                if not entries: return
                if len(entries)==1:
                    label,b=entries[0]
                    if not b.toolTip(): b.setToolTip(b.text())
                    b.setText(title); add_control(b); b.show(); return
                button=QPushButton(title,self); menu=QMenu(button); pairs=[]
                button.setToolTip('Velg funksjon i '+title.lower()+'. Gjelder eksisterende valgt omfang.')
                for label,b in entries:
                    action=menu.addAction(label)
                    action.setToolTip(b.toolTip() or b.text())
                    action.triggered.connect(lambda _checked=False,target=b:target.click() if target.isEnabled() else None)
                    pairs.append((action,b))
                def sync():
                    for action,b in pairs: action.setEnabled(b.isEnabled())
                menu.aboutToShow.connect(sync); button.setMenu(menu); add_control(button)
            menu_group('Arkivstruktur', [('Åpne arkivstruktur',getattr(self,'object_button',None))])
            menu_group('Noark 5-nivåer', [('Metadata og verdifordelinger…',getattr(self,'a47_metadata_button',None)),
                                        ('Individuelle analyser / U1/U2…',getattr(self,'a46_individual_button',None))])
            # Document statistics already have a navigation item in the
            # Analysis sidebar. Keep only the contextual a4/a5 PUID action;
            # remove and hide the legacy top-level specialist control.
            take(getattr(self,'controls_button',None))
            menu_group('Faglige vurderinger', [('Standardtekster…',standard),('Faglig status…',known.get('v027_a33_analysis_professional_status')),
                ('Gjenbruk standardtekst på flere referanser…',next((b for b in self.findChildren(QPushButton) if b.text().startswith('Gjenbruk standardtekst på flere referanser')),None))])
            menu_group('Sammenlign uttrekk', [('Sammenlign uttrekk',known.get('v027_a34_analysis_compare'))])
            layout.insertLayout(max(0,layout.indexOf(self.content_split)),row)
    window._analysis_dialog_class=AnalysisWithDetail
    window._analysis_v027_a48_installed=True
    return True


def install_run_navigation():
    from . import navigation_v027_a45 as nav
    from app.navigation_v027_a45 import history_key, exact_history
    from PySide6.QtWidgets import QInputDialog
    if getattr(nav, '_a48_run_navigation', False): return

    def planned(w, op_id):
        jid=nav.selected(w)
        if not jid or nav.busy(w) or not op_id: return
        try:
            ident=nav.identity(w,jid)
            ops=[o for o in w.api.job_details(jid).operations if o.operation_id==op_id]
            events=[e for e in w.api.operation_history(jid) if e.operation_id==op_id and history_key(e)]
            if len(ops)!=1: return nav.info(w,'Deljobben er ikke entydig i planen; velg kjøringshistorikk.')
            op=ops[0]
            if len(events)==1: return nav.run_details(w,history_key(events[0]))
            text=f'{jid} · {op.operation_id} – {op.name}\nStatus: '+('Fullført' if op.completed else 'Ikke fullført')+f'\nFaktiske kjøringer: {len(events)}'
            def choose():
                labels=[f'{i+1}. {local_time(e.recorded_at)} · {e.message}' for i,e in enumerate(events)]
                label,ok=QInputDialog.getItem(w,'Tidligere kjøringer','Velg konkret kjøring:',labels,0,False)
                if ok and nav.same_job(w,ident): nav.run_details(w,history_key(events[labels.index(label)]))
            return nav.choose_detail(w,'Deljobbdetaljer',text,[('Velg kjøring…',choose)] if events else [],ident)
        except (AttributeError,KeyError,OSError,ValueError,RuntimeError) as exc:
            return nav.info(w,str(exc))

    def run(w,key):
        jid=nav.selected(w)
        if not jid or nav.busy(w): return
        try:
            ident=nav.identity(w,jid); event=exact_history(w.api.operation_history(jid),key)
            if event is None: return nav.info(w,'Valgt kjøring finnes ikke entydig for denne jobben.')
            from .ui_consolidation_v027_a57 import run_summary
            text=run_summary(event,jid,local_time(event.recorded_at))
            from .ui_consolidation_v027_a57 import checkpoint_context
            text += checkpoint_context(w.api.job_details(jid),event)
            return nav.choose_detail(w,'Kjøringsdetaljer',text,[('Vis logg',lambda:w._a11_open_history_log(key)),('Vis resultater',lambda:w._a11_open_history_results(key))],ident)
        except (AttributeError,KeyError,OSError,ValueError,RuntimeError) as exc: return nav.info(w,str(exc))

    nav.planned_details=planned; nav.run_details=run; nav._a48_run_navigation=True


def install_objects():
    from . import workshop_v027_a37 as module
    from .detail_viewer_v027_a48 import open_source
    from PySide6.QtWidgets import QPushButton
    base=module.ObjectBrowserV37
    if getattr(base,'_a48_detail_installed',False): return
    class ObjectBrowserWithDetail(base):
        _a48_detail_installed=True
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.a48_xml=QPushButton('Vis XML-linje…',self)
            self.a48_xml.clicked.connect(self._a48_open_xml)
            self.comment_button.parentWidget().layout().addWidget(self.a48_xml)
            self._buttons()
        def _buttons(self):
            super()._buttons()
            if hasattr(self,'a48_xml'):
                obj=self._chosen()
                self.a48_xml.setEnabled(bool(self.meta and obj and obj.get('line') and not self._worker))
        def _a48_open_xml(self):
            obj=self._chosen()
            if not obj or not self.meta or self._worker: return
            open_source(self,self.snapshot.work,self.meta.get('source_sha256',''),obj.get('line',0),
                        context='Objekt: '+str(obj.get('native_id') or '(ikke entydig)')+' · SHA-256 fra objektindeks; historisk attest avhenger av indeksgrunnlaget.')
    module.ObjectBrowserV37=ObjectBrowserWithDetail


def install(window):
    from .report_workflow_v027_a51 import install as install_report_workflow
    install_report_workflow()
    install_setup()
    install_classic()
    install_objects()
    install_analysis(window)
    install_run_navigation()
    from .portable_insight_v027_a52 import install as install_portable_insight
    install_portable_insight(window)
    from .index_projection_v027_a55 import install as install_index_projection
    install_index_projection(window)
    from .mode_geometry_v027_a57 import install as install_mode_geometry
    from .ui_consolidation_v027_a57 import install as install_consolidation
    install_mode_geometry(window)
    install_consolidation(window)
    from .run_planning_v027_a58 import install as install_run_planning
    install_run_planning(window)
    from .compact_basic_v027_a60 import install as install_compact_basic
    install_compact_basic(window)
    from .advanced_planning_v027_a61 import install as install_advanced_planning
    install_advanced_planning(window)

