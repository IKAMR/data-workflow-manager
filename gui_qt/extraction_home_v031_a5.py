"""First-screen prototype for Basic; established workspaces remain unchanged."""
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtCore import Qt, Slot, Signal, QEvent, QSettings
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,
    QPushButton,QGroupBox,QSplitter,QHeaderView,QMenu,QToolButton,QTableWidgetItem, QWidget, QSizePolicy)
from .analysis_overview_v030_a22 import table,fill,selected,plain
from .validation_workspace_v030_a1 import LoadTask
from app import extraction_home_v031_a5 as data

def show_value(value):
    if value is None or value=='': return 'Ikke dokumentert'
    if type(value) is int:return f'{value:,}'.replace(',',' ')
    return str(value)

def period(start,end):
    return f'{show_value(start)} – {show_value(end)}'

class ExtractionHomePanel(QWidget):
    """Persistent read-only step; at most one owned worker, even on job changes."""
    routeRequested = Signal(str, str)
    idle = Signal()
    closeRequested = Signal()
    resumeReviewRequested = Signal()

    def __init__(self,parent=None):
        super().__init__(parent)
        self.target=None;self.profile='';self.review_prefs=None
        self.binding=None;self.worker=None;self.model=None;self.part_id=''
        self.active=False;self.needs_load=False;self._generation=0;self._worker_generation=-1
        self._layout_mode=None;self._assessment_only=False
        self.setObjectName('v031_a5_extraction_home')
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        root=QVBoxLayout(self)
        root.setContentsMargins(0,4,0,0);root.setSpacing(6)
        self.title=plain('Uttrekksoversikt',self)
        font=self.title.font();font.setPointSizeF(font.pointSizeF()+5);font.setBold(True);self.title.setFont(font)
        root.addWidget(self.title)
        self.identity=plain('',self);root.addWidget(self.identity)
        cards=QGridLayout();self.card_grid=cards;self.card_boxes=[]
        self.cards={}
        for i,(key,title) in enumerate((('size','Dokumentstørrelse (inventar)'),('files','Filer i inventaret'),
                                        ('parts','Arkivdeler'),('period','Deklarert periode'))):
            box=QGroupBox(title,self);l=QVBoxLayout(box);value=plain('–',box)
            f=value.font();f.setPointSizeF(f.pointSizeF()+3);f.setBold(True);value.setFont(f)
            l.setContentsMargins(8,4,8,4);l.addWidget(value);cards.addWidget(box,i//2,i%2);self.card_boxes.append(box);self.cards[key]=value
        root.addLayout(cards)
        self.scope=plain('',self);root.addWidget(self.scope)
        split=QSplitter(Qt.Orientation.Horizontal,self);self.split=split;split.setChildrenCollapsible(False);root.addWidget(split,1)
        left=QGroupBox('Arkivstruktur',split);l=QVBoxLayout(left)
        self.structure=table(('Objekttype','Antall'),left)
        l.addWidget(self.structure)
        self.structure.setToolTip('Dobbeltklikk en objekttype for å åpne nivået; dokumentfiler åpner filformatoversikten.')
        self.structure.cellDoubleClicked.connect(self.open_structure)
        right=QGroupBox('Arkivdeler',split);l=QVBoxLayout(right)
        self.parts=table(('Arkivdel','Medium','Deklarert periode','Registreringer','Dok.objekter'),right)
        from .window_layout_v030_a17 import fit_table
        fit_table(self.structure,'extraction_structure',numeric=(1,),exact_numeric=True)
        fit_table(self.parts,'extraction_parts',numeric=(3,4),exact_numeric=True,compact=(1,2))
        self.parts.horizontalHeader().setSortIndicator(0,Qt.SortOrder.AscendingOrder)
        self._split_prefs=QSettings('IKAMR','DWM-Qt')
        split.splitterMoved.connect(self._remember_split)
        handle=split.handle(1)
        handle.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        handle.customContextMenuRequested.connect(self._split_menu)
        self._refresh_part=''
        l.addWidget(self.parts)
        self.part_info=plain('Velg arkivdel for detaljer; dobbeltklikk for å utforske.',right);l.addWidget(self.part_info)
        self.parts.itemSelectionChanged.connect(self.part_detail)
        self.whole_scope=QPushButton('Hele uttrekket',right)
        self.whole_scope.clicked.connect(self.parts.clearSelection)
        l.addWidget(self.whole_scope)
        self.action_scope_label=plain('Avvik, perioder og formater: hele uttrekket',right)
        l.addWidget(self.action_scope_label)
        self.parts.cellDoubleClicked.connect(self.open_part)
        for view,activate in ((self.structure,lambda:self.open_structure(self.structure.currentRow(),0)),
                              (self.parts,self.open_part)):
            for key in ('Return','Enter'):
                shortcut=QShortcut(QKeySequence(key),view)
                shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
                shortcut.activated.connect(activate)
        split.setStretchFactor(0,1);split.setStretchFactor(1,3)
        self.status=plain('Leser lagret grunnlag …',self);root.addWidget(self.status)
        action_row=QGridLayout();self.action_grid=action_row;root.addLayout(action_row)
        self.buttons={}
        for key,title in (('structure','Utforsk arkivstruktur …'),('formats','Dokumenter og formater …'),
                          ('period','Periode og årsfordeling …'),('quality','Kvalitet og avvik …'),('reports','KS og rapportering …'),('analysis','Analyse …')):
            b=QPushButton(title,self);b.setAutoDefault(False);b.clicked.connect(lambda _,k=key:self.choose(k))
            action_row.addWidget(b,0,len(self.buttons));self.buttons[key]=b
        foot=QGridLayout();self.footer_grid=foot;root.addLayout(foot)
        self.buttons['period'].setToolTip('Hele uttrekket, eller valgt arkivdel i høyre tabell. Viser stolpediagram og start/slutt-avstemming.')
        self.buttons['quality'].setToolTip('Åpne eksisterende KS-funn i valgt arkivdel eller hele uttrekket.')
        self.more=QToolButton(self);self.more.setText('Spesialistvisninger …');self.more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu=QMenu(self.more)
        for key,title in (('classic','Resultatvisninger'),
                          ('reports','Kvalitetssikring'),('validation','Faglig validering (spesialist)'),
                          ('legacy_findings','Funnvurdering (spesialist)')):
            menu.addAction(title,lambda _checked=False,k=key:self.choose(k))
        self.more.setMenu(menu);foot.addWidget(self.more,0,0)
        # Retain the direct primary action; separate review entry in its immediate vicinity.
        self.findings=QPushButton('Funnvurdering …',self)
        self.findings.clicked.connect(lambda:self.choose('findings'));foot.addWidget(self.findings,0,1)
        self.resume_review=QPushButton('Fortsett faglig gjennomgang',self)
        self.resume_review.setObjectName('v031_a11_resume_review')
        self.resume_review.setToolTip('Gjenoppta sist lagrede posisjon for denne jobben og kontrollgrunnlaget. '
                                      'Uten lagret posisjon starter gjennomgangen på 0. Oversikt.')
        self.resume_review.clicked.connect(self.resumeReviewRequested.emit)
        foot.addWidget(self.resume_review,0,2)
        self.resume_review.hide()  # Only the guided step host enables this route.
        foot.setColumnStretch(2,1)
        self.reload=QPushButton('Oppdater oversikt',self);self.reload.clicked.connect(self.start);foot.addWidget(self.reload,0,3)
        self.close_button=QPushButton('← Tilbake til 4. Oversikt',self)
        self.close_button.setObjectName('v031_a5_close_extraction')
        self.close_button.setToolTip('Tilbake til 4. Oversikt – DWM forblir åpen.')
        self.close_button.clicked.connect(self.closeRequested.emit);foot.addWidget(self.close_button,0,4)
        self.close_button.hide()  # Compatibility dialog owns its own Close button.
        from .action_priority_v031_a20 import emphasize
        emphasize(self.resume_review,'navigation')
        emphasize(self.close_button,'navigation')
        self._set_actions()
        self._reflow()

    def _set_actions(self):
        ready=self.active and self.target is not None and self.worker is None
        self.reload.setEnabled(ready)
        for b in self.buttons.values():b.setEnabled(ready and self.model is not None)
        self.more.setEnabled(ready and self.model is not None)
        self.findings.setEnabled(ready and self.model is not None)
        self.resume_review.setEnabled(ready and self.model is not None)
        self.update_resume()

    def update_resume(self):
        from app import professional_review_v031_a6 as review
        label='Fortsett faglig gjennomgang'
        hint='Gjenoppta verifisert posisjon, eller start på 0. Oversikt hvis ingen gyldig posisjon finnes.'
        if self.review_prefs is not None and self.model and self.target and self.model.get('report_sha'):
            key=self.review_prefs.value(review.bookmark_key(self.target.uid,self.model['report_sha']))
            prefix='qt/v031_a6_review/'
            if isinstance(key,str) and key.startswith(prefix) and review.priority_keys([key[len(prefix):]]):
                raw=self.review_prefs.value(key)
                if raw:
                    parts={p['id']:p['title'] for p in self.model['parts']}
                    label='Fortsett: '+review.bookmark_label(raw,parts)
                    hint='Sist lagrede posisjon for denne rapporten. KS-indeks og revisjon verifiseres ved åpning; ellers Arkiv.'
            else:
                label='Fortsett / start faglig gjennomgang'
        self.resume_review.setText(label)
        self.resume_review.setToolTip(hint)

    def _reset(self):
        self.model=None;self.part_id=''
        self.structure.setRowCount(0);self.parts.setRowCount(0)
        for w in self.cards.values():w.setText('–')
        self.identity.clear();self.scope.clear();self.part_info.clear()

    def set_context(self,binding,profile='',error=''):
        if binding != self.binding or profile != self.profile:
            self._generation+=1
            self._refresh_part=''
            self.binding=binding;self.target=binding[1] if binding else None;self.profile=profile
            if self.worker is not None:self.worker.requestInterruption()
            self._reset()
            self.needs_load=self.target is not None
            self.title.setText(f'{self.target.job_id} · {self.target.name}' if self.target else 'Uttrekksoversikt')
        if binding is None:self.status.setText(error or 'Velg en registrert jobb.')
        self._maybe_start();self._set_actions()

    def set_active(self,active):
        was_active=self.active
        self.active=bool(active)
        if was_active and not self.active and self.worker is not None:
            self._generation+=1
            self.worker.requestInterruption();self.needs_load=self.target is not None
        self._maybe_start();self._set_actions()
        if self.active and not was_active and self.model is not None:self.refresh_assessments()

    def refresh_assessments(self):
        """Return from specialists without rereading inventory or rebuilding controls."""
        if not self.active or self.target is None or self.worker is not None or self.model is None:return
        from noark5_workflow.reporting.assessment_status_v031_a24 import read_status
        t=self.target;m=self.model
        if not m.get('report_rel') or not m.get('report_sha'):return
        self._assessment_only=True;self._worker_generation=self._generation
        self.worker=LoadTask(lambda c,p:read_status(t.work,m['report_rel'],m['report_sha'],t.job_id,t.uid,cancelled=c),self)
        self.worker.finished.connect(self._loaded,Qt.ConnectionType.QueuedConnection)
        self._set_actions();self.worker.start()

    def start(self,*_):
        if not self.active or self.target is None or self.worker is not None:return
        self._generation+=1
        index=selected(self.parts)
        self._refresh_part=(self.model['parts'][index]['id'] if self.model is not None and type(index) is int else '')
        self.needs_load=True;self._reset();self._maybe_start()

    def _maybe_start(self):
        if not self.active or self.target is None or self.worker is not None or not self.needs_load:return
        self.needs_load=False;self._assessment_only=False;self._worker_generation=self._generation
        self.status.setText('Leser lagret grunnlag …')
        t=self.target;profile=self.profile
        self.worker=LoadTask(lambda c,p:data.load(t.work,t.job_id,t.name,t.uid,profile,cancelled=c,progress=p),self)
        self.worker.progress.connect(self._progress,Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self._loaded,Qt.ConnectionType.QueuedConnection)
        self._set_actions();self.worker.start()

    @Slot(str)
    def _progress(self,message):
        if self.active and self._worker_generation==self._generation:
            self.status.setText(message)

    @Slot()
    def _loaded(self):
        w=self.worker
        if w is None:return
        w.wait();self.worker=None
        model,error=w.result,w.error
        current=self._worker_generation==self._generation and not w.cancelled and self.active
        w.deleteLater()
        assessment_only=self._assessment_only;self._assessment_only=False
        if current and assessment_only and self.model is not None:
            self.model['assessment_status']=model or {}
            self.show_assessment_status()
            self.part_detail()
        elif current:
            if model is None:self.status.setText('Lagret oversikt ikke tilgjengelig: '+(error or 'avbrutt'))
            else:self._show_model(model)
        self._maybe_start();self._set_actions()
        if self.worker is None:self.idle.emit()

    def _show_model(self,model):
        self.model=model
        self.identity.setText(f"Noark {show_value(model['version'])} · Arkiveier: {show_value(model['owner'])} · Arkivprodusent: {show_value(model['producer'])} · System: {show_value(model['system'])} {model['system_version'] or ''}")
        size=model['size']
        self.cards['size'].setText(f'{size/1e9:.2f} GB ({size/2**30:.2f} GiB)' if size is not None else 'Ikke dokumentert')
        self.cards['files'].setText(show_value(model['files']))
        self.cards['parts'].setText(show_value(dict(model['counts']).get('Arkivdeler')))
        self.cards['period'].setText(period(model['start'],model['end']))
        self.scope.setText('Inventaromfang: '+show_value(model['scope'])+' · Formatprofil: '+self.profile)
        self.scope.setToolTip(model['inventory_error'])
        hierarchy=model['counts']+[('Dokumentfiler (inventar)',model['files'])]
        self.structure.setSortingEnabled(False)
        self.structure.setRowCount(len(hierarchy))
        for i,(name,n) in enumerate(hierarchy):
            name_item=QTableWidgetItem(name)
            name_item.setData(Qt.ItemDataRole.UserRole,data.structure_route(name))
            self.structure.setItem(i,0,name_item)
            item=QTableWidgetItem(show_value(n))
            item.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            self.structure.setItem(i,1,item)
        self.structure.clearSelection()
        header=self.parts.horizontalHeader();sort_col=header.sortIndicatorSection();sort_order=header.sortIndicatorOrder()
        fill(self.parts,[(i,(p['title'],p['medium'],period(p['period_start'],p['period_end']),p['registrations'],p['objects'])) for i,p in enumerate(model['parts'])])
        self.parts.sortItems(sort_col if 0<=sort_col<self.parts.columnCount() else 0,sort_order)
        if self._refresh_part:
            for row in range(self.parts.rowCount()):
                index=self.parts.item(row,0).data(Qt.ItemDataRole.UserRole)
                if model['parts'][index]['id']==self._refresh_part:
                    self.parts.selectRow(row);break
        self._refresh_part=''
        self.status.setText('Lagret teknisk status: '+show_value(model['technical'])+' · Ingen ny kontroll. Teknisk status er ikke depotgodkjenning.')
        if model['inventory_error']:self.status.setText(self.status.text()+' · Filinventar/størrelse delvis utilgjengelig.')
        self._technical_status=self.status.text()
        self.show_assessment_status()
        self.part_detail()

    def show_assessment_status(self):
        from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
        self.status.setText(self._technical_status+'\n'+scope_text(self.model.get('assessment_status',{})))

    def part_detail(self):
        i=selected(self.parts)
        if self.model is None or type(i) is not int:
            self.part_info.setText('Velg arkivdel for detaljer; dobbeltklikk for å utforske.');self.action_scope_label.setText('Avvik, perioder og formater: hele uttrekket');return
        p=self.model['parts'][i]
        self.action_scope_label.setText('Avvik, perioder og formater: '+str(p['title']) if p['id'] else 'Avgrensede handlinger sperret – mangler entydig system-ID')
        self.part_info.setText(f"{p['title']} · Mapper: {show_value(p['folders'])} · Dokumentbeskrivelser: {show_value(p['descriptions'])}\n"
                               f"Observert journalperiode: {period(p['observed_start'],p['observed_end'])}\n"
                               f"System-ID: {show_value(p['id'])} · Arkivdelstatus: {show_value(p['status'])}")
        from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
        if p['id']:
            self.part_info.setText(self.part_info.text()+'\n'+scope_text(self.model.get('assessment_status',{}),p['id']))

    def open_structure(self,row,column):
        if not self.active or self.worker is not None or self.model is None:return
        item=self.structure.item(row,0)
        key=item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if key:
            self.part_id=''
            self.choose(key)

    def open_part(self,*_):
        i=selected(self.parts)
        if self.model is None or type(i) is not int:return
        p=self.model['parts'][i]
        if p['id']:
            self.part_id=p['id'];self.choose('structure')
        else:
            self.part_info.setText('Arkivdelen mangler entydig system-ID; kan ikke åpne avgrenset omfang.')

    def choose(self,key):
        if self.active and self.worker is None and self.model is not None:
            try:
                part=data.action_scope(key,self.model['parts'],selected(self.parts),self.part_id)
            except ValueError as exc:
                self.part_info.setText(str(exc))
                return
            self.routeRequested.emit(key,part)
        self.part_id=''

    @Slot()
    def shutdown(self):
        self.set_active(False)
        if self.worker is not None:self.worker.wait()

    def _split_key(self):
        return 'qt/v031_a29_guided/extraction_split/'+('vertical' if self.split.orientation()==Qt.Orientation.Vertical else 'horizontal')

    def _remember_split(self,*_):
        sizes=self.split.sizes()
        if len(sizes)==2 and min(sizes)>0:self._split_prefs.setValue(self._split_key(),sizes)

    def _restore_split(self):
        from .working_surface_layout_v030_a3 import positive_sizes
        saved=positive_sizes(self._split_prefs.value(self._split_key(),[]))
        if saved:self.split.setSizes(saved)
        else:self.split.setSizes([1,3])

    def _split_menu(self,pos):
        menu=QMenu(self)
        reset=menu.addAction('Tilbakestill panelbredde / høyde')
        if menu.exec(self.split.handle(1).mapToGlobal(pos)) is reset:
            self._split_prefs.remove(self._split_key());self._restore_split()

    def _reflow(self):
        # Use logical Qt units and the effective font, so high DPI and user
        # text zoom do not squeeze labels into a fixed pixel arrangement.
        from app.extraction_home_v031_a5 import layout_mode
        width=self.width()
        em=max(1,self.fontMetrics().horizontalAdvance('M'))
        mode=layout_mode(width,em)
        if mode==self._layout_mode:return
        self._layout_mode=mode
        columns=4 if mode=='large' else 2
        for grid,items,cols in ((self.card_grid,self.card_boxes,columns),
                                (self.action_grid,list(self.buttons.values()),columns if mode!='small' else 2)):
            for widget in items:grid.removeWidget(widget)
            for i in range(4):grid.setColumnStretch(i,int(i<cols))
            for i,widget in enumerate(items):grid.addWidget(widget,i//cols,i%cols)
        compact=mode=='small'
        for widget in (self.more,self.findings,self.resume_review,self.reload,self.close_button):
            self.footer_grid.removeWidget(widget)
        for i in range(5):self.footer_grid.setColumnStretch(i,0)
        self.footer_grid.addWidget(self.more,0,0)
        self.footer_grid.addWidget(self.findings,0,1)
        if mode=='large':
            self.footer_grid.addWidget(self.resume_review,0,2)
            self.footer_grid.setColumnStretch(2,1)
            self.footer_grid.addWidget(self.reload,0,3)
            self.footer_grid.addWidget(self.close_button,0,4)
        else:
            self.footer_grid.addWidget(self.resume_review,1,0,1,2)
            self.footer_grid.addWidget(self.reload,2,0)
            self.footer_grid.addWidget(self.close_button,2,1)
        vertical=mode=='small'
        orientation=Qt.Orientation.Vertical if vertical else Qt.Orientation.Horizontal
        changed=self.split.orientation()!=orientation
        if changed:self.split.setOrientation(orientation)
        self.structure.setMinimumHeight(160 if vertical else 140)
        self.parts.setMinimumHeight(220 if vertical else 140)
        if changed or not getattr(self,'_split_restored',False):
            self.split.setStretchFactor(0,1);self.split.setStretchFactor(1,3)
            self._restore_split();self._split_restored=True
        self.updateGeometry()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'action_grid'):self._reflow()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.FontChange and hasattr(self,'action_grid'):
            self._reflow()


class ExtractionHome(QDialog):
    """Compatibility dialog for hosts without the five-step navigation."""
    def __init__(self,target,profile,parent=None):
        super().__init__(parent)
        self.choice=None;self.part_id='';self.closing=False
        self.setWindowTitle('DWM – Uttrekksoversikt');self.resize(1120,740)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        root=QVBoxLayout(self);self.panel=ExtractionHomePanel(self);root.addWidget(self.panel)
        close=QPushButton('Lukk / tilbake',self);close.clicked.connect(self.reject);root.addWidget(close)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(close)
        self.panel.routeRequested.connect(self._choose);self.panel.idle.connect(self._idle)
        for key in ('buttons','cards','parts','structure','scope'):
            setattr(self,key,getattr(self.panel,key))
        self.panel.set_context((None,target),profile);self.panel.set_active(True)

    @property
    def worker(self):return self.panel.worker

    @property
    def model(self):return self.panel.model

    def _choose(self,key,part):
        self.choice=key;self.part_id=part;self.accept()

    def _idle(self):
        if self.closing:super().reject()

    def reject(self):
        if self.worker is not None:
            self.closing=True;self.panel.set_active(False);return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:event.ignore();self.reject()
        else:super().closeEvent(event)
