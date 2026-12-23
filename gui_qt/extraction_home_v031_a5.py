"""First-screen prototype for Basic; established workspaces remain unchanged."""
from html import escape
from PySide6.QtGui import QShortcut, QKeySequence, QPainter, QPixmap, QIcon, QPen, QColor
from PySide6.QtCore import Qt, Slot, Signal, QEvent, QSettings, QSignalBlocker, QSize, QTimer, QRect
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,
    QPushButton,QGroupBox,QSplitter,QHeaderView,QMenu,QToolButton,QTableWidgetItem,QMessageBox, QWidget, QSizePolicy, QLabel, QStyle, QCheckBox, QComboBox, QScrollArea, QFrame, QLineEdit, QButtonGroup,QPlainTextEdit)
from .analysis_overview_v030_a22 import table,fill,selected,plain
from .validation_workspace_v030_a1 import LoadTask
from app import extraction_home_v031_a5 as data
from app import extraction_dashboard_v031_a35 as dashboard
from app.extraction_review_v031_a36 import panel_mode_key, assessment_chart_rows, ks_status_text
from .extraction_charts_v031_a35 import BAR_ROLE, BarDelegate, PuidStrip, mode_buttons, mode_icon, AdaptiveBarChart, ResponsiveYearChart, orientation_button, set_orientation_icon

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
        self._chosen=dashboard.normalize_panels(self._split_prefs.value('qt/extraction_layout/a35/panels',list(dashboard.DEFAULT)))
        self._global_mode=dashboard.normalize_mode(self._split_prefs.value('qt/extraction_layout/a35r02/global','combined'))
        self._panel_modes={k:dashboard.normalize_mode(self._split_prefs.value(panel_mode_key(k),
            'table' if k=='assessments' else 'chart' if k in ('years',*dashboard.EXTRAS) else self._global_mode),
            'table' if k=='assessments' else self._global_mode) for k,_ in dashboard.PANELS}
        self._view_buttons={};self._bar_delegates={}
        self._charts={};self._orientation_buttons={}
        self._orientations={k:self._split_prefs.value('qt/extraction_layout/a35r03/orientation/'+k,'auto') for k,_ in dashboard.PANELS}
        self._orientations={k:v if v in dashboard.ORIENTATIONS else 'auto' for k,v in self._orientations.items()}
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
        for key,title in (('all','Valgte paneler'),)+tuple((k,'Bare '+t.lower()) for k,t in dashboard.PANELS):
            self.focus_choice.addItem(title,key)
        self.focus_choice.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.focus_choice.setMinimumContentsLength(15)
        top.addWidget(self.focus_choice)
        self.reset_layout=QPushButton('Tilbakestill',self)
        top.addWidget(self.reset_layout)
        self.compact_button=QPushButton('Arbeidsflate MAX',self)
        self.compact_button.setCheckable(True);top.addWidget(self.compact_button)
        from .annual_controls_v031_a30 import AnnualControlLayout
        content_controls=AnnualControlLayout();root.addLayout(content_controls)
        self.global_modes=mode_buttons(self,content_controls,self._set_global_mode,'Målepaneler (Merknader/depot har eget valg)')
        self.content_buttons={}
        for key,label in dashboard.PANELS:
            b=QToolButton(self);b.setText("Merknader / depot" if key=="assessments" else label);b.setCheckable(True);b.setChecked(key in self._chosen)
            b.setStyleSheet("QToolButton:checked {border: 1px solid #79caa1; font-weight: bold;}")
            b.setAccessibleName('Vis '+label);b.setToolTip('Vis/skjul '+label+' i arbeidsflaten')
            b.clicked.connect(lambda checked,k=key:self._toggle_content(k,checked))
            content_controls.addWidget(b);self.content_buttons[key]=b
        self.scope_choice=QComboBox(self)
        self.scope_choice.setAccessibleName('Omfang for fagpaneler')
        self.scope_choice.setToolTip('Velg hele uttrekket eller en arkivdel; også når arkivdeltabellen er skjult.')
        self.scope_choice.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.scope_choice.setMinimumContentsLength(20);self.scope_choice.addItem('Hele uttrekket',None)
        self.scope_choice.currentIndexChanged.connect(self._scope_selected)
        content_controls.addWidget(self.scope_choice)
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
        self.dashboard_split=QSplitter(Qt.Orientation.Vertical,evidence)
        self.dashboard_split.setChildrenCollapsible(False);content.addWidget(self.dashboard_split,1)
        self.outer_split=QSplitter(Qt.Orientation.Vertical,self.dashboard_split)
        self.outer_split.setChildrenCollapsible(False);self.dashboard_split.addWidget(self.outer_split)
        self.extra_split=QSplitter(Qt.Orientation.Vertical,self.dashboard_split)
        self.extra_split.setChildrenCollapsible(False);self.dashboard_split.addWidget(self.extra_split)
        self.extra_rows=[]
        for i in range(len(dashboard.EXTRAS)):
            row=QSplitter(Qt.Orientation.Horizontal,self.extra_split);row.setChildrenCollapsible(False)
            self.extra_split.addWidget(row);self.extra_rows.append(row)
        self.extra_boxes={};self.extra_tables={};self.metric_choices={};self._panel_notes={};self.review_actions=[]
        for key,label in dashboard.PANELS:
            if key not in dashboard.EXTRAS:continue
            box=QGroupBox(label,self.extra_rows[0]);layout=QVBoxLayout(box);layout.setContentsMargins(5,5,5,5)
            row=QHBoxLayout();row.setContentsMargins(0,0,0,0)
            picker=QComboBox(box);picker.setMinimumContentsLength(12)
            picker.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            picker.addItem('Alle målinger','')
            picker.setToolTip('Velg én måling eller alle. Stolpene skaleres separat for hver måling.')
            picker.currentIndexChanged.connect(lambda _,k=key:self._render_panel(k))
            self.metric_choices[key]=picker;row.addWidget(picker,1)
            if key=='formats':
                self.puid_compact=QToolButton(box);self.puid_compact.setCheckable(True)
                self.puid_compact.setFixedSize(42,32);self.puid_compact.setIconSize(QSize(36,26))
                self.puid_compact.setStyleSheet('QToolButton {padding: 0px;} QToolButton:checked {border: 1px solid #79caa1;}')
                self.puid_compact.setIcon(mode_icon('horizontal',box.palette().buttonText().color(),QColor('#79caa1')))
                self.puid_compact.setToolTip('Kompakt stablet PUID: første valgte treff per fil')
                self.puid_compact.setAccessibleName('Kompakt stablet PUID')
                self.puid_compact.setChecked(str(self._split_prefs.value('qt/extraction_layout/a35r02/puid','false')).lower()=='true')
                self.puid_compact.toggled.connect(self._puid_toggled);row.addWidget(self.puid_compact)
            self._view_buttons[key]=mode_buttons(box,row,lambda mode,k=key:self._set_panel_mode(k,mode),label)
            self._add_orientation(key,box,row)
            layout.addLayout(row)
            if key=='formats':
                self.puid_strip=PuidStrip(box);layout.addWidget(self.puid_strip)
                self.puid_legend=plain('',box);self.puid_legend.setTextFormat(Qt.TextFormat.RichText);layout.addWidget(self.puid_legend)
                self.puid_strip.hide();self.puid_legend.hide()
            if key=='assessments':
                actions=QGridLayout();actions.setContentsMargins(0,0,0,0)
                for i,(route,label) in enumerate((('review_note','+ Merknad …'),('review_decision','Depotvurdering …'),
                                                ('review_records','Faglige registreringer …'),('review_history','Merknadshistorikk …'))):
                    b=QPushButton(label,box);b.clicked.connect(lambda _,k=route:self.choose(k))
                    self.review_actions.append(b);actions.addWidget(b,i//2,i%2)
                layout.addLayout(actions)
            note=plain('',box);note.setWordWrap(True);note.hide();layout.addWidget(note);self._panel_notes[key]=note
            view=table(('Område','Status / kategori','Antall') if key=='assessments' else ('Måling','Verdi / kategori','Antall'),box)
            view.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
            view.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
            view.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents)
            if key=='assessments':view.itemDoubleClicked.connect(self._review_row_open)
            view.setMinimumHeight(105);layout.addWidget(view)
            self._bar_delegates[key]=BarDelegate(view);view.setItemDelegateForColumn(2,self._bar_delegates[key])
            self._charts[key]=AdaptiveBarChart(box);self._charts[key].setAccessibleName(label+' – diagram');layout.addWidget(self._charts[key],1)
            box.hide();self.extra_boxes[key]=box;self.extra_tables[key]=view
        self.dashboard_split.splitterMoved.connect(lambda *_:self._remember_dashboard('main',self.dashboard_split))
        self.extra_split.splitterMoved.connect(lambda *_:self._remember_dashboard('rows',self.extra_split))
        for i,row in enumerate(self.extra_rows):
            row.splitterMoved.connect(lambda *_,i=i,row=row:self._remember_dashboard('row'+str(i),row))
        split=QSplitter(Qt.Orientation.Horizontal,self.outer_split);self.split=split;split.setChildrenCollapsible(False)
        self.outer_split.addWidget(split)
        left=QGroupBox('Arkivstruktur',split);self.structure_box=left;l=QVBoxLayout(left)
        bar=QHBoxLayout();bar.addStretch(1);l.addLayout(bar)
        self._view_buttons['structure']=mode_buttons(left,bar,lambda mode:self._set_panel_mode('structure',mode),'Arkivstruktur')
        self._add_orientation('structure',left,bar)
        self.structure=table(('Objekttype','Antall'),left)
        self._bar_delegates['structure']=BarDelegate(self.structure)
        self.structure.setItemDelegateForColumn(1,self._bar_delegates['structure'])
        l.addWidget(self.structure)
        self._charts['structure']=AdaptiveBarChart(left);self._charts['structure'].setAccessibleName('Arkivstruktur – diagram');l.addWidget(self._charts['structure'],1)
        self._charts['structure'].activated.connect(lambda row:self.open_structure(row,0))
        self.structure.setToolTip('Dobbeltklikk en objekttype for å åpne nivået; dokumentfiler åpner filformatoversikten.')
        self.structure.cellDoubleClicked.connect(self.open_structure)
        right=QGroupBox('Arkivdeler',split);self.parts_box=right;l=QVBoxLayout(right)
        bar=QHBoxLayout();bar.addStretch(1);l.addLayout(bar)
        self._view_buttons['parts']=mode_buttons(right,bar,lambda mode:self._set_panel_mode('parts',mode),'Arkivdeler')
        self._add_orientation('parts',right,bar)
        self.parts=table(('Arkivdel','Medium','Deklarert periode')+tuple(label for label,_ in data.PART_COUNT_COLUMNS)+
                         ('Arkivdelstatus','Opprettet','Avsluttet','Periodevurdering'),right)
        self._bar_delegates['parts']=BarDelegate(self.parts)
        for column in (3,4,5,6):self.parts.setItemDelegateForColumn(column,self._bar_delegates['parts'])
        self._parts_min_section=self.parts.horizontalHeader().minimumSectionSize()
        self.parts.horizontalHeaderItem(5).setToolTip('Dokumentbeskrivelser')
        self.parts.horizontalHeaderItem(6).setToolTip('Dokumentobjekter')
        from .window_layout_v030_a17 import fit_table
        self.structure_fit=fit_table(self.structure,'extraction_structure_a34_r04',numeric=(1,),exact_numeric=True,limits={0:(100,480)},user_drag_only=True)
        self.parts_fit=fit_table(self.parts,'extraction_parts_a34_r06',numeric=(3,4,5,6),exact_numeric=True,limits={0:(120,650),1:(100,300),2:(180,440),7:(110,230),8:(120,220),9:(120,220),10:(180,500)},user_drag_only=True)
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
        self._charts['parts']=AdaptiveBarChart(right);self._charts['parts'].setAccessibleName('Arkivdeler – diagram');l.addWidget(self._charts['parts'],1)
        self._charts['parts'].chosen.connect(self._choose_part_chart)
        self._charts['parts'].activated.connect(self._activate_part_chart)
        self.parts_chart_legend=plain('■ Mapper   ■ Registreringer   ■ Dokumentbeskrivelser   ■ Dokumentobjekter',right)
        self.parts_chart_legend.setTextFormat(Qt.TextFormat.RichText)
        self.parts_chart_legend.setWordWrap(True)
        self.parts_chart_legend.setText(' · '.join(f'<span style="color:{dashboard.HIERARCHY_COLORS[i]}">■</span> {label}' for i,label in enumerate(('Mapper','Registreringer','Dokumentbeskrivelser','Dokumentobjekter'))))
        l.addWidget(self.parts_chart_legend)
        part_controls=QHBoxLayout();l.addLayout(part_controls)
        self.part_info=plain('Velg arkivdel for detaljer; dobbeltklikk for å utforske.',right);part_controls.addWidget(self.part_info,1)
        self.parts.itemSelectionChanged.connect(self.part_detail)
        self.whole_scope=QPushButton('Hele uttrekket',right)
        self.whole_scope.clicked.connect(self.parts.clearSelection)
        part_controls.addWidget(self.whole_scope)
        self.action_scope_label=plain('Avvik, perioder og formater: hele uttrekket',right)
        l.addWidget(self.action_scope_label)
        # Shared chart painter, scoped by the same selected stable table row.
        from .annual_controls_v031_a30 import AnnualControlLayout
        self.annual_box=QGroupBox('Årsfordeling – hele uttrekket',evidence)
        annual_layout=QVBoxLayout(self.annual_box);annual_layout.setContentsMargins(6,4,6,4)
        controls=AnnualControlLayout();annual_layout.addLayout(controls)
        self._view_buttons['years']=mode_buttons(self.annual_box,controls,lambda mode:self._set_panel_mode('years',mode),'Årsfordeling')
        self._add_orientation('years',self.annual_box,controls)
        self.annual_checks={}
        for key,label,_ in data.HOME_METRICS:
            check=QCheckBox(label,self.annual_box);check.setChecked(True)
            controls.addWidget(check);self.annual_checks[key]=check
            check.toggled.connect(self.render_annual)
        self.annual_mode=QComboBox(self.annual_box)
        self.annual_mode.addItems(('Stablet','Gruppert'));controls.addWidget(self.annual_mode)
        self.annual_mode.currentIndexChanged.connect(self.render_annual)
        self.annual_chart=ResponsiveYearChart(self.annual_box)
        self.annual_chart.metric_titles={'folder':'Mapper (oppr.)','registration':'Registreringer (oppr.)',
            'document_description':'Dok.beskr. (oppr.)','document_object':'Dok.obj. (forelderdato)'}
        annual_layout.addWidget(self.annual_chart,1)
        self.annual_table=table(('År','Mapper','Registreringer','Dok.beskr.','Dok.obj.'),self.annual_box)
        self.annual_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.annual_table.setMinimumHeight(75);annual_layout.addWidget(self.annual_table,1)
        self.annual_table.hide()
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
                          ('period','Periode og årsfordeling …'),('xml','XML-innsyn …'),('quality','Kvalitet og avvik …'),('reports','KS og rapportering …'),('analysis','Analyse …')):
            b=QPushButton(title,self);b.setAutoDefault(False);b.clicked.connect(lambda _,k=key:self.choose(k))
            icon_types={'structure':QStyle.StandardPixmap.SP_DirOpenIcon,'formats':QStyle.StandardPixmap.SP_FileIcon,
                        'period':QStyle.StandardPixmap.SP_FileDialogDetailedView,'xml':QStyle.StandardPixmap.SP_FileDialogDetailedView,'quality':QStyle.StandardPixmap.SP_DialogApplyButton,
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
        for box in (self.structure_box,self.parts_box,self.annual_box,*self.extra_boxes.values()):
            box.installEventFilter(self)
        self.parts.model().layoutChanged.connect(self.filter_parts)
        self._apply_modes()
        self._reflow()
        self.compact_button.setChecked(str(self._split_prefs.value('qt/extraction_layout/compact','false')).lower()=='true')

    def _set_actions(self):
        ready=self.active and self.target is not None and self.worker is None
        self.reload.setEnabled(ready)
        for b in self.buttons.values():b.setEnabled(ready and self.model is not None)
        self.more.setEnabled(ready and self.model is not None)
        self.findings.setEnabled(ready and self.model is not None)
        self.resume_review.setEnabled(ready and self.model is not None)
        for b in self.review_actions:b.setEnabled(ready and self.model is not None)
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
        self._base_bars();self.render_annual()
        for chart in self._charts.values():chart.set_groups([])
        with QSignalBlocker(self.scope_choice):
            self.scope_choice.clear();self.scope_choice.addItem('Hele uttrekket',None)
        for view in self.extra_tables.values():view.setRowCount(0)
        self._render_extras()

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
        if not self.active and self.model is not None:self.model.pop('review_ks_snapshot',None)
        if was_active and not self.active and self.worker is not None:
            self._generation+=1
            self.worker.requestInterruption();self.needs_load=self.target is not None
        self._maybe_start();self._set_actions()
        if self.active and not was_active and self.model is not None:self.refresh_assessments()

    def refresh_assessments(self):
        """Return from specialists without rereading inventory or rebuilding controls."""
        if not self.active or self.target is None or self.worker is not None or self.model is None:return
        from app.extraction_review_v031_a36 import read_bundle
        t=self.target;m=self.model
        include='assessments' in dashboard.visible_panels(self._chosen,self._preset,self._focus)
        if not m.get('report_rel') or not m.get('report_sha'):return
        self._assessment_only=True;self._worker_generation=self._generation
        self.worker=LoadTask(lambda c,p:read_bundle(t.work,m['report_rel'],m['report_sha'],t.job_id,t.uid,include=include,profile=self.profile,cancelled=c),self)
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
        include='assessments' in dashboard.visible_panels(self._chosen,self._preset,self._focus)
        self.worker=LoadTask(lambda c,p:data.load(t.work,t.job_id,t.name,t.uid,profile,cancelled=c,progress=p,include_review=include),self)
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
            self.model.pop('review_panel',None)
            if model is None or 'review_ks_error' in model:self.model.pop('review_ks_snapshot',None)
            self.model.pop('review_ks_error',None)
            self.model.update(model or {'assessment_status':{},'review_panel':{'error':error or 'Ikke tilgjengelig'}})
            self.show_assessment_status()
            self.part_detail()
        elif current:
            if model is None:self.status.setText('Lagret oversikt ikke tilgjengelig: '+(error or 'avbrutt'))
            else:self._show_model(model)
        self._maybe_start();self._set_actions()
        self._ensure_review_panel()
        if self.worker is None:self.idle.emit()

    def _show_model(self,model):
        self.model=model
        with QSignalBlocker(self.scope_choice):
            self.scope_choice.clear();self.scope_choice.addItem('Hele uttrekket',None)
            for i,p in enumerate(model['parts']):
                self.scope_choice.addItem(p['title'],i)
                self.scope_choice.setItemData(i+1,p['title'],Qt.ItemDataRole.ToolTipRole)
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
        fill(self.parts,[(i,(p['title'],p['medium'],period(p['period_start'],p['period_end']),*data.part_count_values(p),
            p.get('status'),p.get('created_date'),p.get('closed_date'),data.part_period_label(model,p))) for i,p in enumerate(model['parts'])])
        self.parts.sortItems(sort_col if 0<=sort_col<self.parts.columnCount() else 0,sort_order)
        self.structure_fit.apply();self.parts_fit.apply()
        self._base_bars()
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
        self._render_extras()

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
        self.annual_chart.set_data(SimpleNamespace(rows=rows),keys,stacked=self.annual_mode.currentIndex()!=1)
        if hasattr(self,'annual_table'):
            fill(self.annual_table,[(r['year'],(r['year'],*(str(show_value(r[k]))+' *' if k in r['partial'] and r[k] is not None else r[k] for k,_,_ in data.HOME_METRICS))) for r in rows])
            for col,(k,_,_) in enumerate(data.HOME_METRICS,1):self.annual_table.setColumnHidden(col,k not in keys)
        incomplete=any(k in r['partial'] for r in rows for k in keys)
        missing=' · '.join(self.annual_checks[k].text()+': '+show_value(remainder.get(k)) for k in keys)
        self.annual_note.setText(('Delgrunnlag: noen årsverdier er ukjente. ' if incomplete else '')
            +'Sum av arkivobjektnivåer, ikke unike dokumenter. Utenfor lagret årsserie: '+missing
            if rows and keys else 'Ingen lagret årsfordeling for valget.' if not rows else 'Velg minst én objekttype.')

    def part_detail(self):
        if hasattr(self,'scope_choice'):
            i=selected(self.parts)
            with QSignalBlocker(self.scope_choice):
                self.scope_choice.setCurrentIndex(i+1 if type(i) is int and i+1<self.scope_choice.count() else 0)
            self._render_extras()
        self.render_annual()
        self.filter_parts()
        i=selected(self.parts)
        if self.model is None or type(i) is not int or not 0<=i<len(self.model['parts']):
            self.part_info.setText('Velg arkivdel for detaljer; dobbeltklikk for å utforske.');self.action_scope_label.setText('Avvik, perioder og formater: hele uttrekket');return
        p=self.model['parts'][i]
        self.action_scope_label.setText('Avvik, perioder og formater: '+str(p['title']) if p['id'] else 'Avgrensede handlinger sperret – mangler entydig system-ID')
        self.part_info.setText(f"{p['title']} · Mapper: {show_value(p['folders'])} · Registreringer: {show_value(p['registrations'])} · Dokumentbeskrivelser: {show_value(p['descriptions'])} · Dokumentobjekter: {show_value(p['objects'])}\n"
                               f"Deklarert arkivperiode: {period(p['period_start'],p['period_end'])}\n"
                               f"Opprettet / avsluttet (objektdatoer): {period(p.get('created_date'),p.get('closed_date'))}\n"
                               f"Observert journalperiode: {period(p['observed_start'],p['observed_end'])}\n"
                               f"Periodevurdering: {data.part_period_label(self.model,p)}\n"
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
                if key.startswith('review_'):QMessageBox.warning(self,'Merknader og depotvurderinger',str(exc))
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

        self._update_parts_chart()

    def _update_parts_chart(self):
        if not hasattr(self,'parts') or 'parts' not in self._charts:return
        indices=[self.parts.item(r,0).data(Qt.ItemDataRole.UserRole) for r in range(self.parts.rowCount())
                 if not self.parts.isRowHidden(r) and self.parts.item(r,0) is not None]
        parts=self.model['parts'] if self.model else []
        indices=[i for i in indices if type(i) is int and 0<=i<len(parts)]
        self._charts['parts'].set_groups(dashboard.archive_part_groups(parts,indices) if indices else [],selected(self.parts))

    def _choose_part_chart(self,index):
        for row in range(self.parts.rowCount()):
            item=self.parts.item(row,0)
            if item is not None and item.data(Qt.ItemDataRole.UserRole)==index:
                self.parts.selectRow(row);return

    def _activate_part_chart(self,index):
        self._choose_part_chart(index);self.open_part()

    def _add_orientation(self,key,parent,layout):
        self._orientation_buttons[key]=orientation_button(parent,layout,lambda:self._cycle_orientation(key),dict(dashboard.PANELS)[key])

    def _cycle_orientation(self,key):
        modes=dashboard.ORIENTATIONS
        self._orientations[key]=modes[(modes.index(self._orientations[key])+1)%len(modes)]
        self._split_prefs.setValue('qt/extraction_layout/a35r03/orientation/'+key,self._orientations[key])
        self._apply_orientation(key)

    def _apply_orientation(self,key):
        preference=self._orientations[key]
        button=self._orientation_buttons[key]
        set_orientation_icon(button,preference,dict(dashboard.PANELS)[key])
        button.setEnabled(self._panel_modes[key]=='chart' or (key=='years' and self._panel_modes[key]=='combined'))
        chart=self.annual_chart if key=='years' else self._charts[key]
        chart.set_preference(preference)

    def _scope_selected(self,*_):
        if not hasattr(self,'parts') or self.model is None:return
        index=self.scope_choice.currentData()
        if index is None:
            self.parts.clearSelection();return
        for row in range(self.parts.rowCount()):
            item=self.parts.item(row,0)
            if item is not None and item.data(Qt.ItemDataRole.UserRole)==index:
                self.parts.setRowHidden(row,False);self.parts.selectRow(row);return

    def _set_global_mode(self,mode):
        self._global_mode=mode
        self._split_prefs.setValue('qt/extraction_layout/a35r02/global',mode)
        for key in self._panel_modes:
            if key=='assessments':continue
            self._panel_modes[key]=mode
            self._split_prefs.setValue(panel_mode_key(key),mode)
        self._apply_modes();self._render_extras()

    def _set_panel_mode(self,key,mode):
        self._panel_modes[key]=mode
        self._split_prefs.setValue(panel_mode_key(key),mode)
        self._apply_modes();self._render_extras()

    def _apply_modes(self):
        for mode,b in self.global_modes.items():
            b.setChecked(mode==self._global_mode and all(m==mode for k,m in self._panel_modes.items() if k!='assessments'))
        for key,buttons in self._view_buttons.items():
            mode=self._panel_modes[key]
            for k,b in buttons.items():b.setChecked(k==mode)
            if key in self._bar_delegates:self._bar_delegates[key].enabled=mode=='combined'
            self._apply_orientation(key)
            if key!='years':
                view={'structure':self.structure,'parts':self.parts}.get(key,self.extra_tables.get(key))
                view.setVisible(mode!='chart');self._charts[key].setVisible(mode=='chart')
        self.parts_chart_legend.setVisible(self._panel_modes['parts']=='chart')
        if hasattr(self,'annual_table'):
            mode=self._panel_modes['years']
            self.annual_chart.setVisible(mode!='table')
            self.annual_table.setVisible(mode!='chart')
            self.annual_mode.setVisible(mode!='table')
        self._base_bars()

    def _base_bars(self):
        if not hasattr(self,'structure') or not hasattr(self,'parts'):return
        for key,view,columns in [('structure',self.structure,(1,)),('parts',self.parts,(3,4,5,6))]:
            for col in columns:
                def number(item):
                    if item is None:return None
                    val=item.data(Qt.ItemDataRole.DisplayRole)
                    if type(val) is int:return val
                    val=str(val).replace(' ','')
                    return int(val) if val.isdecimal() else None
                values=[number(view.item(r,col)) for r in range(view.rowCount())]
                maximum=max((v for v in values if v is not None),default=0)
                for r,n in enumerate(values):
                    item=view.item(r,col)
                    if item is not None:
                        item.setData(BAR_ROLE,(n,maximum,dashboard.HIERARCHY_COLORS[(col-3)%4] if key=='parts' else dashboard.PALETTE[0]) if n is not None else None)
                if key=='structure':
                    view.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.Stretch if self._panel_modes[key]!='table' else QHeaderView.ResizeMode.Interactive)
            view.viewport().update()
        # Keep stable routing columns, but prioritize four visual count columns in chart view.
        self.parts.setColumnHidden(1,False)
        self.parts.setColumnHidden(2,False)
        self.parts.horizontalHeader().setMinimumSectionSize(max(94,self._parts_min_section) if self._panel_modes['parts']!='table' else self._parts_min_section)
        if self._panel_modes['parts']=='combined':
            for col in (3,4,5,6):self.parts.setColumnWidth(col,max(94,self.parts.columnWidth(col)))

        bars=[]
        for r in range(self.structure.rowCount()):
            item=self.structure.item(r,0);value=self.structure.item(r,1)
            if item is None or value is None:continue
            meta=value.data(BAR_ROLE)
            bars.append((item.text(),((item.text(),meta[0] if meta else None,dashboard.PALETTE[0]),),r))
        self._charts['structure'].set_groups([('Arkivstruktur',bars)] if bars else [])
        self._update_parts_chart()

    def _puid_toggled(self,checked):
        self._split_prefs.setValue('qt/extraction_layout/a35r02/puid',checked)
        self._render_panel('formats')

    def _render_extras(self):
        if not hasattr(self,'extra_tables'):return
        for key in self.extra_tables:
            self._render_panel(key)

    def _render_panel(self,key):
        if not hasattr(self,'extra_tables') or key not in self.extra_tables or not hasattr(self,'parts'):return
        if key not in dashboard.visible_panels(self._chosen,self._preset,self._focus):return
        view=self.extra_tables[key];picker=self.metric_choices[key]
        index=selected(self.parts) if self.model is not None else None
        rows=dashboard.panel_rows(self.model,key,index)
        mode=self._panel_modes[key]
        groups=list(dict.fromkeys(g for g,_,_ in rows))
        previous=picker.currentData()
        with QSignalBlocker(picker):
            picker.clear();picker.addItem('Alle målinger','')
            for g in groups:picker.addItem(g,g)
            picker.setCurrentIndex(max(0,picker.findData(previous)))
        group=picker.currentData()
        if group:rows=[r for r in rows if r[0]==group]
        if key=='formats':
            segments=self.model.get('puid_segments',[]) if self.model and index is None else []
            compact=bool(self.puid_compact.isChecked() and mode!='table' and segments and group in ('','Siegfried PRONOM'))
            self.puid_compact.setEnabled(bool(segments) and mode!='table')
            self.puid_strip.set_segments(segments if compact else [])
            self.puid_strip.setVisible(compact);self.puid_legend.setVisible(compact)
            if compact:
                self.puid_legend.setText(' &nbsp; '.join(f'<span style="color:{dashboard.PALETTE[i%len(dashboard.PALETTE)]}">■</span> {escape(k)}: {show_value(n)}' for i,(k,n) in enumerate(segments)))
                rows=[r for r in rows if r[0]!='Siegfried PRONOM']
        chartrows=assessment_chart_rows(rows) if key=='assessments' else rows
        self._charts[key].set_groups(dashboard.chart_groups(chartrows,self.model.get('version') if self.model else ''))
        if key=='assessments':
            self._charts[key].setVisible(mode=='chart' and bool(chartrows))
            view.setVisible(mode!='chart' and bool(rows))
        if key=='formats':
            self._charts[key].setVisible(mode=='chart' and (bool(rows) or not compact))
            view.setVisible(mode!='chart' and (bool(rows) or not compact))
        visual=dashboard.chart_rows(rows,self.model.get('version') if self.model else '')
        display_rows=[];metadata=[]
        for g,label,n,maximum,state in visual:
            display_rows.append((g,label,n));metadata.append((maximum,state,label,g,n))
        fill(view,[(i,r) for i,r in enumerate(display_rows)])
        view.setSortingEnabled(False)
        # fill may sort; stable row ID associates metadata with its actual row.
        for r in range(view.rowCount()):
            key_item=view.item(r,0)
            i=key_item.data(Qt.ItemDataRole.UserRole)
            meta=metadata[i]
            if meta is None:
                item=view.item(r,1);font=item.font();font.setBold(True);item.setFont(font)
                continue
            maximum,state,label,g,n=meta
            view.item(r,1).setToolTip(label)
            color=dashboard.VALUE_COLORS.get(state,dashboard.PALETTE[groups.index(g)%len(dashboard.PALETTE)])
            if type(n) is int:view.item(r,2).setData(BAR_ROLE,(n,maximum,color))
            elif key=='assessments':
                view.item(r,2).setText('–');view.item(r,2).setToolTip('Ingen dokumentert tallverdi; se status.')
            if state:
                labels={'standard':'Oppført i referanseverdiliste','semantic':'Historisk/semantisk dokumentert','additional':'Annen observert verdi – vurdering','unknown':'Ikke dokumentert/avklart'}
                view.item(r,1).setForeground(QColor(color));view.item(r,1).setToolTip(label+' · '+labels[state])
        # Chart headers must remain contiguous; tabular modes allow sorting.
        view.setSortingEnabled(True)
        view.setShowGrid(True)
        view.setColumnHidden(0,False)
        header=view.horizontalHeader()
        header.setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents if mode=='table' else QHeaderView.ResizeMode.Stretch)
        note=self._panel_notes[key]
        note.setVisible((key=='values' and bool(rows)) or (key=='assessments' and self.model is not None))
        if key=='assessments':
            from app.extraction_review_v031_a36 import scope_records
            part_id=self.model['parts'][index]['id'] if self.model and type(index) is int and 0<=index<len(self.model['parts']) else ''
            if part_id and sum(p.get('id')==part_id for p in self.model['parts'])!=1:part_id=''
            records=scope_records(self.model,part_id) if self.model and (index is None or part_id) else None
            from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
            lines=[scope_text(self.model.get('assessment_status',{}),part_id)] if self.model and (index is None or part_id) else ['Omfang ikke entydig'] if self.model else []
            note.setTextFormat(Qt.TextFormat.PlainText)
            if self.model and (index is None or part_id):
                bucket=self.model.get('assessment_status',{}).get('part:'+part_id if part_id else 'extract',{})
                for field,title in (('depot_assessment','Depot'),('period_assessment','Periode')):
                    record=bucket.get(field) or {}
                    if record.get('text') and not record.get('blocked'):
                        body=' '.join(record['text'].split())
                        lines.append(title+': '+body[:90]+('…' if len(body)>90 else ''))
            if records is not None:
                lines.append(f'{len(records)} separate merknadsregistreringer (ikke KS-funn eller samlevurderinger)' if not part_id else f'{len(records)} direkte eller eksplisitt koblede merknadsregistreringer')
                for record in sorted(records,key=lambda r:r.get('recorded_at',''),reverse=True)[:2]:
                    body=' '.join(record.get('text','').split())
                    lines.append(record.get('status','')+': '+body[:90]+('…' if len(body)>90 else ''))
            elif self.model and (index is None or part_id):
                lines.append(self.model.get('review_panel',{}).get('error','Leser lagrede merknader …'))
            if self.model and (index is None or part_id):
                lines.append(ks_status_text(self.model,part_id))
                from app.extraction_review_v031_a36 import verified_ks_scope
                ks=verified_ks_scope(self.model,part_id) or {}
                if ks.get('groups'):
                    lines.append('Dobbeltklikk samlevurdering for begrunnelse og kildeposter.')
            if mode=='chart' and not chartrows and self.model:
                lines.append('Ingen dokumenterte tall å tegne for valgt måling. Se status over.')
            note.setText('\n'.join(lines))
            note.setToolTip('\n'.join(lines)+'\nDobbeltklikk en samlevurdering for begrunnelse og kildeposter. Full historikk via knappene.')

        if key=='values':note.setText('Grønn: referanseliste · Blå: historisk/semantisk · Gul: annen verdi · Grå: ikke dokumentert. Ikke godkjenning.')
        title=dict(dashboard.PANELS)[key]
        if self.model is not None and type(index) is int and 0<=index<len(self.model['parts']):
            title+=' – '+self.model['parts'][index]['title']
        self.extra_boxes[key].setTitle(title)

    def _review_row_open(self,item):
        if not self.model or self.worker is not None:return
        view=self.extra_tables['assessments']
        category=view.item(item.row(),0).text()
        if category!='Samlevurdering':
            if category in ('Vurderingsstatus','Depotvurdering'):self.choose('review_decision')
            elif category.startswith('KS-funn') or category=='Samlevurderinger':self.choose('review_records')
            return
        from app.extraction_review_v031_a36 import verified_ks_scope
        index=selected(self.parts)
        part=self.model['parts'][index]['id'] if type(index) is int else ''
        if type(index) is int and (not part or sum(p.get('id')==part for p in self.model['parts'])!=1):return
        ks=verified_ks_scope(self.model,part) or {}
        label=view.item(item.row(),1).text()
        matches=[g for g in ks.get('groups',[]) if label.endswith(' · '+g['ref']) or label.startswith(g['ref']+' · ')]
        if len(matches)!=1:return self.choose('review_records')
        g=matches[0];dlg=QDialog(self);dlg.setWindowTitle('Samlevurdering – '+g['ref']);dlg.resize(850,560)
        layout=QVBoxLayout(dlg);body=QPlainTextEdit(dlg);body.setReadOnly(True)
        lines=[g['status'],g['comment'],g['author']+' · '+g['created'],
               f"Gjeldende kildeposter: {g['count']} · KS: {g['ks']} · Depot: {g['depot']}",
               'Kilder: '+', '.join(f'{s}: {n}' for s,n in sorted(g['sources'].items())), '']
        for r in g['members']:
            lines.append(f"{r['source']} | {r['test_id']} | {r['severity']} | {r['message']} | {r['file'] or ''} | {r['lines'] or ''}")
        if g['count']>len(g['members']):lines.append('Viser de første 100 kildepostene. Åpne Faglige registreringer for alle.')
        body.setPlainText('\n'.join(lines));layout.addWidget(body)
        buttons=QHBoxLayout();open_btn=QPushButton('Faglige registreringer …',dlg);close_btn=QPushButton('Lukk',dlg)
        open_btn.clicked.connect(dlg.accept);close_btn.clicked.connect(dlg.reject);buttons.addWidget(open_btn);buttons.addWidget(close_btn);layout.addLayout(buttons)
        try:accepted=dlg.exec()==QDialog.DialogCode.Accepted
        finally:dlg.deleteLater()
        if accepted:self.choose('review_records')

    def _ensure_review_panel(self):
        if (self.model is not None and 'review_panel' not in self.model and
                'assessments' in dashboard.visible_panels(self._chosen,self._preset,self._focus)):
            self.refresh_assessments()

    def _toggle_content(self,key,checked):
        chosen=set(self._chosen)
        if checked:chosen.add(key)
        else:chosen.discard(key)
        if not chosen:
            self.content_buttons[key].setChecked(True);return
        self._chosen=dashboard.normalize_panels(tuple(chosen))
        self._split_prefs.setValue('qt/extraction_layout/a35/panels',list(self._chosen))
        self._focus='all'
        with QSignalBlocker(self.focus_choice):self.focus_choice.setCurrentIndex(0)
        if self._preset=='tables' and key=='years' and checked:
            self._change_preset('balanced');return
        if not dashboard.visible_panels(self._chosen,self._preset):
            self._change_preset('balanced');return
        self._arrange()

    def _dashboard_key(self,name):
        mode='narrow' if self._layout_mode and self._layout_mode[0]=='small' else 'wide'
        return 'qt/extraction_layout/a35/'+self._preset+'/'+mode+'/'+','.join(self._chosen)+'/'+name

    def _remember_dashboard(self,name,split):
        if self._focus!='all':return
        sizes=split.sizes()
        if sum(n>0 for n in sizes)>1:
            self._split_prefs.setValue(self._dashboard_key(name),sizes)

    def _restore_dashboard(self,reset=False):
        for name,split in [('main',self.dashboard_split),('rows',self.extra_split)]+[
                ('row'+str(i),row) for i,row in enumerate(self.extra_rows)]:
            key=self._dashboard_key(name)
            if reset:self._split_prefs.remove(key)
            if self._focus!='all' or split.isHidden():continue
            active=[not split.widget(i).isHidden() for i in range(split.count())]
            saved=self._split_prefs.value(key,[])
            try: weights=[int(n) for n in saved]
            except (TypeError,ValueError):weights=[]
            if len(weights)!=len(active) or any(w<=0 for w,a in zip(weights,active) if a):
                weights=[1]*len(active)
            weights=[w if a else 0 for w,a in zip(weights,active)]
            extent=split.width() if split.orientation()==Qt.Orientation.Horizontal else split.height()
            split.setSizes(data.proportional_sizes(weights,max(1,extent-split.handleWidth()*max(0,sum(active)-1))))

    def _arrange_extras(self,visible,small):
        plan=dashboard.extra_rows(visible,small)
        for box in self.extra_boxes.values():box.hide()
        for i,row in enumerate(self.extra_rows):
            keys=plan[i] if i<len(plan) else ()
            for key in keys:
                row.addWidget(self.extra_boxes[key]);self.extra_boxes[key].show()
            row.setVisible(bool(keys))
        self.extra_split.setVisible(bool(plan))
        self.outer_split.setVisible(any(k in visible for k in dashboard.DEFAULT))
        self._render_extras()
        self._ensure_review_panel()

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
        self._restore_dashboard(reset)

    def _change_preset(self,key):
        if not dashboard.visible_panels(self._chosen,key):key='balanced'
        self._preset=key
        self.layout_buttons[key].setChecked(True)
        self._split_prefs.setValue('qt/extraction_layout/preset',key)
        self._focus='all'
        with QSignalBlocker(self.focus_choice):self.focus_choice.setCurrentIndex(0)
        self._arrange()

    def _change_focus(self,*_):
        self._focus=self.focus_choice.currentData()
        self._arrange()

    def _arrange(self):
        # Move the actual panels, keeping selection and existing evidence.
        small=bool(self._layout_mode and self._layout_mode[0]=='small')
        outer,inner,pair,single,_,_=data.panel_layout(self._preset,small)
        panels={'structure':self.structure_box,'parts':self.parts_box,'years':self.annual_box}
        visible=dashboard.visible_panels(self._chosen,self._preset,self._focus)
        for box in panels.values():box.show();box.setMinimumWidth(0)
        self.outer_split.setOrientation(Qt.Orientation.Horizontal if outer=='side' else Qt.Orientation.Vertical)
        self.split.setOrientation(Qt.Orientation.Horizontal if inner=='horizontal' else Qt.Orientation.Vertical)
        self.outer_split.addWidget(self.split)
        for key in pair:self.split.addWidget(panels[key])
        self.outer_split.addWidget(panels[single])
        if self._preset=='years':
            self.outer_split.insertWidget(0,self.annual_box)
        if outer=='side' and self._focus=='all' and 'parts' in visible and any(k in visible for k in ('structure','years')):
            # Keep enough room for the chart controls and readable row labels.
            self.split.setMinimumWidth(max(360,self.fontMetrics().horizontalAdvance('M')*42))
            self.parts_box.setMinimumWidth(max(400,self.fontMetrics().horizontalAdvance('M')*45))
            self.annual_box.setMinimumHeight(250)
        else:
            self.split.setMinimumWidth(0);self.annual_box.setMinimumHeight(0)
        for splitter in (self.split,self.outer_split):
            for i in range(splitter.count()):splitter.setStretchFactor(i,1)
        for key,box in panels.items():
            box.setVisible(key in visible)
        self.split.setVisible(any(not box.isHidden() and box.parentWidget() is self.split for box in panels.values()))
        self._arrange_extras(visible,small)
        for key,b in self.content_buttons.items():
            b.setChecked(key in self._chosen)
            b.setToolTip('Vis/skjul '+dict(dashboard.PANELS)[key]+(' · skjult i Tabellvisning' if key=='years' and self._preset=='tables' else ''))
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
        panels={self.structure_box:'structure',self.parts_box:'parts',self.annual_box:'years',**{box:k for k,box in self.extra_boxes.items()}} if hasattr(self,'annual_box') else {}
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
