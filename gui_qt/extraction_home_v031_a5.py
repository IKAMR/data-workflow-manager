"""First-screen prototype for Basic; established workspaces remain unchanged."""
from PySide6.QtGui import QShortcut, QKeySequence, QPainter, QPixmap, QIcon, QPen, QColor
from PySide6.QtCore import Qt, Slot, Signal, QEvent, QSettings, QSignalBlocker, QSize, QTimer, QRect
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,
    QPushButton,QGroupBox,QSplitter,QHeaderView,QMenu,QToolButton,QTableWidgetItem, QWidget, QSizePolicy, QLabel, QStyle, QCheckBox, QComboBox, QScrollArea, QFrame, QLineEdit, QButtonGroup)
from .analysis_overview_v030_a22 import table,fill,selected,plain
from .validation_workspace_v030_a1 import LoadTask
from app import extraction_home_v031_a5 as data

def show_value(value):
    if value is None or value=='': return 'Ikke dokumentert'
    if type(value) is int:return f'{value:,}'.replace(',',' ')
    return str(value)

def period(start,end):
    return f'{show_value(start)} – {show_value(end)}'


PRESETS=(('balanced','Balansert – tabeller øverst, diagram nederst'),
         ('parts','Mange arkivdeler – arkivdeler i full høyde til høyre'),
         ('years','Årsfordeling – stort diagram øverst'),
         ('tables','Tabellvisning – bare tabellene'))

def preset_icon(key, foreground, accent):
    """Small panel silhouettes; no external artwork or icon-font dependency."""
    pix=QPixmap(48,32);pix.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(foreground,1.3));painter.drawRoundedRect(QRect(1,1,45,29),2,2)
    panels={
        'balanced':((4,4,12,11),(19,4,24,11),(4,18,39,9)),
        'parts':((4,4,17,10),(24,4,19,23),(4,17,17,10)),
        'years':((4,18,12,9),(19,18,24,9),(4,4,39,11)),
        'tables':((4,4,12,23),(19,4,24,23)),
    }[key]
    for i,(x,y,w,h) in enumerate(panels):
        chart=i==2
        painter.setPen(QPen(accent if chart else foreground,1))
        painter.drawRect(x,y,w,h)
        if chart:
            for j,level in enumerate((.3,.7,.5,.9)):
                bw=max(1,(w-4)//5);bh=max(1,int((h-3)*level))
                painter.fillRect(x+2+j*(bw+1),y+h-1-bh,bw,bh,accent)
        else:
            for yy in range(y+3,y+h-1,4):painter.drawLine(x+2,yy,x+w-2,yy)
    painter.end()
    return QIcon(pix)

class ExtractionHomePanel(QWidget):
    """Persistent read-only step; at most one owned worker, even on job changes."""
    routeRequested = Signal(str, str)
    idle = Signal()
    closeRequested = Signal()
    resumeReviewRequested = Signal()
    compactRequested = Signal(bool)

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
        self._split_prefs=QSettings('IKAMR','DWM-Qt')
        self._preset='balanced';self._focus='all'
        top=QHBoxLayout();root.addLayout(top)
        top.addWidget(self.title,1)
        self.layout_buttons={}
        self.layout_group=QButtonGroup(self);self.layout_group.setExclusive(True)
        for key,label in PRESETS:
            button=QToolButton(self);button.setCheckable(True)
            button.setIconSize(QSize(48,32));button.setFixedSize(58,40)
            button.setToolTip(label);button.setAccessibleName(label)
            button.setStyleSheet("QToolButton {padding: 2px;} QToolButton:checked {border: 2px solid #79caa1;}")
            self.layout_group.addButton(button);top.addWidget(button);self.layout_buttons[key]=button
            button.clicked.connect(lambda _checked=False,k=key:self._change_preset(k))
        self._refresh_layout_icons()
        self.focus_choice=QComboBox(self)
        for key,title in (('all','Alle paneler'),('structure','Bare arkivstruktur'),
                          ('parts','Bare arkivdeler'),('years','Bare årsfordeling')):
            self.focus_choice.addItem(title,key)
        top.addWidget(self.focus_choice)
        self.reset_layout=QPushButton('Tilbakestill',self)
        top.addWidget(self.reset_layout)
        self.compact_button=QPushButton('Arbeidsflate MAX',self)
        self.compact_button.setCheckable(True);top.addWidget(self.compact_button)
        self.identity=plain('',self);root.addWidget(self.identity)
        cards=QGridLayout();self.card_grid=cards;self.card_boxes=[]
        self.cards={}
        icons=(QStyle.StandardPixmap.SP_DriveHDIcon,QStyle.StandardPixmap.SP_FileIcon,
               QStyle.StandardPixmap.SP_DirIcon,QStyle.StandardPixmap.SP_FileDialogDetailedView)
        for i,(key,title) in enumerate((('size','Dokumentstørrelse (inventar)'),('files','Filer i inventaret'),
                                        ('parts','Arkivdeler'),('period','Deklarert periode (Work-metadata)'))):
            box=QGroupBox(title,self);l=QHBoxLayout(box);value=plain('–',box)
            icon=QLabel(box);icon.setPixmap(self.style().standardIcon(icons[i]).pixmap(28,28));l.addWidget(icon)
            f=value.font();f.setPointSizeF(f.pointSizeF()+3);f.setBold(True);value.setFont(f)
            l.setContentsMargins(8,4,8,4);l.addWidget(value,1);cards.addWidget(box,i//2,i%2);self.card_boxes.append(box);self.cards[key]=value
        root.addLayout(cards)
        self.scope=plain('',self);root.addWidget(self.scope)
        # The central evidence surface may scroll on short screens, but
        # the action and navigation rows remain outside it.
        self.evidence_scroll=QScrollArea(self)
        self.evidence_scroll.setWidgetResizable(True)
        self.evidence_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.evidence_scroll.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Ignored)
        self.evidence_scroll.setMinimumHeight(110)
        root.addWidget(self.evidence_scroll,1)
        evidence=QWidget();self.evidence_scroll.setWidget(evidence)
        content=QVBoxLayout(evidence);content.setContentsMargins(0,0,0,0);content.setSpacing(4)
        self.outer_split=QSplitter(Qt.Orientation.Vertical,evidence)
        self.outer_split.setChildrenCollapsible(False);content.addWidget(self.outer_split,1)
        split=QSplitter(Qt.Orientation.Horizontal,self.outer_split);self.split=split;split.setChildrenCollapsible(False)
        self.outer_split.addWidget(split)
        left=QGroupBox('Arkivstruktur',split);self.structure_box=left;l=QVBoxLayout(left)
        self.structure=table(('Objekttype','Antall'),left)
        l.addWidget(self.structure)
        self.structure.setToolTip('Dobbeltklikk en objekttype for å åpne nivået; dokumentfiler åpner filformatoversikten.')
        self.structure.cellDoubleClicked.connect(self.open_structure)
        right=QGroupBox('Arkivdeler',split);self.parts_box=right;l=QVBoxLayout(right)
        self.parts=table(('Arkivdel','Medium','Deklarert periode')+tuple(label for label,_ in data.PART_COUNT_COLUMNS),right)
        self.parts.horizontalHeaderItem(5).setToolTip('Dokumentbeskrivelser')
        self.parts.horizontalHeaderItem(6).setToolTip('Dokumentobjekter')
        from .window_layout_v030_a17 import fit_table
        self.structure_fit=fit_table(self.structure,'extraction_structure_a34_r04',numeric=(1,),exact_numeric=True,limits={0:(100,480)},user_drag_only=True)
        self.parts_fit=fit_table(self.parts,'extraction_parts_a34_r06',numeric=(3,4,5,6),exact_numeric=True,limits={0:(120,650),1:(100,300),2:(180,440)},user_drag_only=True)
        self.parts.horizontalHeader().setSortIndicator(0,Qt.SortOrder.AscendingOrder)
        split.splitterMoved.connect(lambda *_:self._remember_split('inner',split))
        self.outer_split.splitterMoved.connect(lambda *_:self._remember_split('outer',self.outer_split))
        self._refresh_part=''
        self.part_search=QLineEdit(right)
        self.part_search.setPlaceholderText('Søk i arkivdeler …');self.part_search.setClearButtonEnabled(True)
        self.part_search.setToolTip('Filtrerer tabellen. Valgt arkivdel beholdes synlig slik at omfanget ikke endres.')
        self.part_search.textChanged.connect(self.filter_parts)
        l.addWidget(self.part_search)
        l.addWidget(self.parts,1)
        part_controls=QHBoxLayout();l.addLayout(part_controls)
        self.part_info=plain('Velg arkivdel for detaljer; dobbeltklikk for å utforske.',right);part_controls.addWidget(self.part_info,1)
        self.parts.itemSelectionChanged.connect(self.part_detail)
        self.whole_scope=QPushButton('Hele uttrekket',right)
        self.whole_scope.clicked.connect(self.parts.clearSelection)
        part_controls.addWidget(self.whole_scope)
        self.action_scope_label=plain('Avvik, perioder og formater: hele uttrekket',right)
        l.addWidget(self.action_scope_label)
        # Shared chart painter, scoped by the same selected stable table row.
        from .result_center_v018_a13 import YearBarChart
        from .annual_controls_v031_a30 import AnnualControlLayout
        self.annual_box=QGroupBox('Årsfordeling – hele uttrekket',evidence)
        annual_layout=QVBoxLayout(self.annual_box);annual_layout.setContentsMargins(6,4,6,4)
        controls=AnnualControlLayout();annual_layout.addLayout(controls)
        self.annual_checks={}
        for key,label,_ in data.HOME_METRICS:
            check=QCheckBox(label,self.annual_box);check.setChecked(True)
            controls.addWidget(check);self.annual_checks[key]=check
            check.toggled.connect(self.render_annual)
        self.annual_mode=QComboBox(self.annual_box)
        self.annual_mode.addItems(('Stablet','Gruppert','Horisontalt stablet'));controls.addWidget(self.annual_mode)
        self.annual_mode.currentIndexChanged.connect(self.render_annual)
        self.annual_chart=YearBarChart(self.annual_box,compact=True)
        self.annual_chart.metric_titles={'folder':'Mapper (oppr.)','registration':'Registreringer (oppr.)',
            'document_description':'Dok.beskr. (oppr.)','document_object':'Dok.obj. (forelderdato)'}
        annual_layout.addWidget(self.annual_chart,1)
        self.annual_note=plain('',self.annual_box);annual_layout.addWidget(self.annual_note)
        self.outer_split.addWidget(self.annual_box)
        self.parts.cellDoubleClicked.connect(self.open_part)
        for view,activate in ((self.structure,lambda:self.open_structure(self.structure.currentRow(),0)),
                              (self.parts,self.open_part)):
            for key in ('Return','Enter'):
                shortcut=QShortcut(QKeySequence(key),view)
                shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
                shortcut.activated.connect(activate)
        split.setStretchFactor(0,1);split.setStretchFactor(1,1)
        self.status=plain('Leser lagret grunnlag …',self);root.addWidget(self.status)
        action_row=QGridLayout();self.action_grid=action_row;root.addLayout(action_row)
        self.buttons={}
        for key,title in (('structure','Utforsk arkivstruktur …'),('formats','Dokumenter og formater …'),
                          ('period','Periode og årsfordeling …'),('quality','Kvalitet og avvik …'),('reports','KS og rapportering …'),('analysis','Analyse …')):
            b=QPushButton(title,self);b.setAutoDefault(False);b.clicked.connect(lambda _,k=key:self.choose(k))
            icon_types={'structure':QStyle.StandardPixmap.SP_DirOpenIcon,'formats':QStyle.StandardPixmap.SP_FileIcon,
                        'period':QStyle.StandardPixmap.SP_FileDialogDetailedView,'quality':QStyle.StandardPixmap.SP_DialogApplyButton,
                        'reports':QStyle.StandardPixmap.SP_FileDialogContentsView,'analysis':QStyle.StandardPixmap.SP_FileDialogInfoView}
            b.setIcon(self.style().standardIcon(icon_types[key]))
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
        saved=self._split_prefs.value('qt/extraction_layout/preset','balanced')
        self._preset=saved if saved in self.layout_buttons else 'balanced'
        self.layout_buttons[self._preset].setChecked(True)
        self._split_timer=QTimer(self);self._split_timer.setSingleShot(True)
        self._split_timer.timeout.connect(self._restore_split)
        self.focus_choice.currentIndexChanged.connect(self._change_focus)
        self.reset_layout.clicked.connect(self._reset_layout)
        self.compact_button.toggled.connect(self._compact_changed)
        for box in (self.structure_box,self.parts_box,self.annual_box):
            box.installEventFilter(self)
        self.parts.model().layoutChanged.connect(self.filter_parts)
        self._reflow()
        self.compact_button.setChecked(str(self._split_prefs.value('qt/extraction_layout/compact','false')).lower()=='true')
        if self._preset=='parts':self.annual_mode.setCurrentIndex(2)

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
        self.render_annual()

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
        fill(self.parts,[(i,(p['title'],p['medium'],period(p['period_start'],p['period_end']),*data.part_count_values(p))) for i,p in enumerate(model['parts'])])
        self.parts.sortItems(sort_col if 0<=sort_col<self.parts.columnCount() else 0,sort_order)
        self.structure_fit.apply();self.parts_fit.apply()
        self.filter_parts()
        if self._refresh_part:
            for row in range(self.parts.rowCount()):
                index=self.parts.item(row,0).data(Qt.ItemDataRole.UserRole)
                if model['parts'][index]['id']==self._refresh_part:
                    self.parts.selectRow(row);break
        self._refresh_part=''
        self.filter_parts()
        self.layout_buttons['parts'].setToolTip(dict(PRESETS)['parts']+(' (anbefalt for dette uttrekket)' if len(model['parts'])>12 else ''))
        outcome={'error':'Tekniske avvik i rapporten','ok':'Ingen rapporterte tekniske feil'}.get(model['technical'],show_value(model['technical']))
        self.status.setText('Kontrollutfall (lagret A250): '+outcome+' · Kjøringsfullføring er separat. Ingen depotgodkjenning.')
        if model['inventory_error']:self.status.setText(self.status.text()+' · Filinventar/størrelse delvis utilgjengelig.')
        self._technical_status=self.status.text()
        self.show_assessment_status()
        self.part_detail()

    def show_assessment_status(self):
        from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
        self.status.setText(self._technical_status+'\n'+scope_text(self.model.get('assessment_status',{})))

    def render_annual(self,*_):
        if not hasattr(self,'annual_chart'):return
        from types import SimpleNamespace
        i=selected(self.parts)
        parts=self.model['parts'] if self.model else []
        title='hele uttrekket'
        if type(i) is int and 0<=i<len(parts):
            part=parts[i];title=part['title']
            parts=[part] if part['id'] else []
        self.annual_box.setTitle('Årsfordeling – '+title)
        rows,remainder=data.annual_overview(parts)
        keys=tuple(k for k,c in self.annual_checks.items() if c.isChecked())
        self.annual_chart.set_data(SimpleNamespace(rows=rows),keys,stacked=self.annual_mode.currentIndex()!=1,horizontal=self.annual_mode.currentIndex()==2)
        incomplete=any(k in r['partial'] for r in rows for k in keys)
        missing=' · '.join(self.annual_checks[k].text()+': '+show_value(remainder.get(k)) for k in keys)
        self.annual_note.setText(('Delgrunnlag: noen årsverdier er ukjente. ' if incomplete else '')
            +'Sum av arkivobjektnivåer, ikke unike dokumenter. Utenfor lagret årsserie: '+missing
            if rows and keys else 'Ingen lagret årsfordeling for valget.' if not rows else 'Velg minst én objekttype.')

    def part_detail(self):
        self.render_annual()
        self.filter_parts()
        i=selected(self.parts)
        if self.model is None or type(i) is not int:
            self.part_info.setText('Velg arkivdel for detaljer; dobbeltklikk for å utforske.');self.action_scope_label.setText('Avvik, perioder og formater: hele uttrekket');return
        p=self.model['parts'][i]
        self.action_scope_label.setText('Avvik, perioder og formater: '+str(p['title']) if p['id'] else 'Avgrensede handlinger sperret – mangler entydig system-ID')
        self.part_info.setText(f"{p['title']} · Mapper: {show_value(p['folders'])} · Registreringer: {show_value(p['registrations'])} · Dokumentbeskrivelser: {show_value(p['descriptions'])} · Dokumentobjekter: {show_value(p['objects'])}\n"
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

    def filter_parts(self,*_):
        if not hasattr(self,'part_search') or getattr(self,'_filtering',False):return
        self._filtering=True
        try:self._filter_parts_now()
        finally:self._filtering=False

    def _filter_parts_now(self):
        needle=self.part_search.text().strip().casefold()
        selected_id=selected(self.parts)
        for row in range(self.parts.rowCount()):
            item=self.parts.item(row,0)
            if item is None:continue
            match=not needle or any(needle in self.parts.item(row,column).text().casefold()
                for column in range(self.parts.columnCount()) if self.parts.item(row,column))
            # A selected scope must not be silently changed by filtering.
            self.parts.setRowHidden(row,not match and item.data(Qt.ItemDataRole.UserRole)!=selected_id)

    def _split_key(self,name):
        return 'qt/extraction_layout/r04/'+self._preset+'/'+('narrow' if self._layout_mode and self._layout_mode[0]=='small' else 'wide')+'/'+name

    def _remember_split(self,name,split):
        if self._split_timer.isActive():self._split_timer.stop()
        sizes=split.sizes()
        if self._focus=='all' and len(sizes)==2 and min(sizes)>0:
            self._split_prefs.setValue(self._split_key(name),sizes)

    def _refresh_layout_icons(self):
        if not hasattr(self,'layout_buttons'):return
        for key,button in self.layout_buttons.items():
            button.setIcon(preset_icon(key,button.palette().buttonText().color(),QColor('#79caa1')))

    def _restore_split(self,reset=False):
        from .working_surface_layout_v030_a3 import positive_sizes
        small=bool(self._layout_mode and self._layout_mode[0]=='small')
        _,_,_,_,inner,outer=data.panel_layout(self._preset,small)
        for split,name,default in ((self.outer_split,'outer',outer),(self.split,'inner',inner)):
            if reset:self._split_prefs.remove(self._split_key(name))
            if self._focus!='all':continue
            if name=='outer' and self._preset=='tables':continue
            saved=positive_sizes(self._split_prefs.value(self._split_key(name),[]))
            extent=split.width() if split.orientation()==Qt.Orientation.Horizontal else split.height()
            extent=max(1,extent-split.handleWidth())
            split.setSizes(data.proportional_sizes(saved or default,extent))
        self.structure_fit.queue();self.parts_fit.queue()

    def _change_preset(self,key):
        self._preset=key
        self.layout_buttons[key].setChecked(True)
        self._split_prefs.setValue('qt/extraction_layout/preset',key)
        self._focus='all'
        with QSignalBlocker(self.focus_choice):self.focus_choice.setCurrentIndex(0)
        if key=='parts':self.annual_mode.setCurrentIndex(2)
        elif self.annual_mode.currentIndex()==2:self.annual_mode.setCurrentIndex(0)
        self._arrange()

    def _change_focus(self,*_):
        self._focus=self.focus_choice.currentData()
        self._arrange()

    def _arrange(self):
        # Move the actual panels, keeping selection and existing evidence.
        small=bool(self._layout_mode and self._layout_mode[0]=='small')
        outer,inner,pair,single,_,_=data.panel_layout(self._preset,small)
        panels={'structure':self.structure_box,'parts':self.parts_box,'years':self.annual_box}
        for box in panels.values():box.show();box.setMinimumWidth(0)
        self.outer_split.setOrientation(Qt.Orientation.Horizontal if outer=='side' else Qt.Orientation.Vertical)
        self.split.setOrientation(Qt.Orientation.Horizontal if inner=='horizontal' else Qt.Orientation.Vertical)
        self.outer_split.addWidget(self.split)
        for key in pair:self.split.addWidget(panels[key])
        self.outer_split.addWidget(panels[single])
        if self._preset=='years':
            self.outer_split.insertWidget(0,self.annual_box)
        if outer=='side' and self._focus=='all':
            # Keep enough room for the chart controls and readable row labels.
            self.split.setMinimumWidth(max(360,self.fontMetrics().horizontalAdvance('M')*42))
            self.parts_box.setMinimumWidth(max(400,self.fontMetrics().horizontalAdvance('M')*45))
            self.annual_box.setMinimumHeight(250)
        else:
            self.split.setMinimumWidth(0);self.annual_box.setMinimumHeight(0)
        for splitter in (self.split,self.outer_split):
            for i in range(splitter.count()):splitter.setStretchFactor(i,1)
        for key,box in panels.items():
            box.setVisible((self._focus=='all' and (key!='years' or self._preset!='tables')) or self._focus==key)
        self.split.setVisible(any(not box.isHidden() and box.parentWidget() is self.split for box in panels.values()))
        self._restore_split()
        # Reparenting/visibility changes need a completed Qt layout pass.
        self._split_timer.start(0)
        self.updateGeometry()

    def _reset_layout(self,*_):
        self._focus='all'
        with QSignalBlocker(self.focus_choice):self.focus_choice.setCurrentIndex(0)
        self._arrange();self._restore_split(reset=True)
        self._split_timer.start(0)
        self.structure_fit.reset();self.parts_fit.reset()

    def _compact_changed(self,checked):
        self.compact_button.setText('Arbeidsflate MIN' if checked else 'Arbeidsflate MAX')
        self.identity.setVisible(not checked);self.scope.setVisible(not checked)
        self._split_prefs.setValue('qt/extraction_layout/compact',bool(checked))
        self.compactRequested.emit(bool(checked))

    def eventFilter(self,obj,event):
        panels={self.structure_box:'structure',self.parts_box:'parts',self.annual_box:'years'} if hasattr(self,'annual_box') else {}
        if obj in panels and event.type()==QEvent.Type.MouseButtonDblClick and event.position().y()<=obj.fontMetrics().height()+8:
            key='all' if self._focus==panels[obj] else panels[obj]
            self.focus_choice.setCurrentIndex(self.focus_choice.findData(key))
            return True
        return super().eventFilter(obj,event)

    def _reflow(self):
        # Use logical Qt units and the effective font, so high DPI and user
        # text zoom do not squeeze labels into a fixed pixel arrangement.
        from app.extraction_home_v031_a5 import layout_mode
        width=self.width()
        em=max(1,self.fontMetrics().horizontalAdvance('M'))
        mode=layout_mode(width,em)
        action_columns=6 if width*10/max(8,em)>=1750 else 4 if mode=='large' else 2
        state=(mode,action_columns)
        if state==self._layout_mode:return
        self._layout_mode=state
        columns=4 if mode=='large' else 2
        for grid,items,cols in ((self.card_grid,self.card_boxes,columns),
                                (self.action_grid,list(self.buttons.values()),action_columns)):
            for widget in items:grid.removeWidget(widget)
            for i in range(6):grid.setColumnStretch(i,int(i<cols))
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
        self.structure.setMinimumHeight(84)
        self.parts.setMinimumHeight(84)
        self.annual_box.setMaximumHeight(16777215)
        self._arrange()
        self.updateGeometry()

    def showEvent(self,event):
        super().showEvent(event)
        if hasattr(self,'_split_timer'):self._split_timer.start(0)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'action_grid'):self._reflow()

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.FontChange and hasattr(self,'action_grid'):
            self._reflow()
        if event.type() in (QEvent.Type.PaletteChange,QEvent.Type.StyleChange):self._refresh_layout_icons()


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
