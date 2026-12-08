"""Local, reusable working-surface layout; never touches job or Work settings.

A manual splitter/column choice wins until the operator chooses Fit or Reset.
Auto fitting is bounded by widget size and a small sample of visible rows.
"""
from __future__ import annotations

PREF='qt/working_surface/'
LOCAL=PREF+'validation/'
ORIENTATION='detail_viewer/a48/orientation'


def positive_sizes(value, length=2):
    try:
        if not isinstance(value,(tuple,list)) or len(value)!=length:
            return None
        sizes=[int(x) for x in value]
        return sizes if all(0<x<=100000 for x in sizes) else None
    except (ValueError,TypeError,OverflowError):
        return None


def orientation(local, shared, width, height, previous=''):
    if local in ('right','below'):
        return local
    if local=='follow' and shared in ('right','below'):
        return shared
    # Hysteresis prevents switching near the breakpoint during manual resizing.
    ratio=width/max(height,1)
    if previous=='right' and width>=1080 and ratio>=1.30:
        return 'right'
    return 'right' if width>=1240 and ratio>=1.55 else 'below'


def fit_sizes(total, content, minimum=120):
    """Prefer short content, reserve room for details, never collapse a pane."""
    total=max(2,int(total)); floor=min(max(1,int(minimum)),total//3 or 1)
    first=min(max(int(content),floor),max(floor,total-floor))
    # Large tables do not monopolize all space; both panes remain useful.
    first=min(first,max(floor,int(total*.76)))
    return [first,total-first]


def font_percent(value):
    try:return min(160,max(75,int(value)))
    except (ValueError,TypeError,OverflowError):return 100


def install_setup():
    """Extend the already installed A48 Setup wrapper, only after Save."""
    from . import setup_run_profiles_v022_a9 as module
    from .detail_viewer_v027_a48 import settings,plain
    from PySide6.QtWidgets import QCheckBox,QSpinBox
    base=module.DwmSetupDialog
    if getattr(base,'_a3_working_surface_setup',False) or not getattr(base,'_a48_detail_setup',False):return
    class SetupWithWorkingSurface(base):
        _a3_working_surface_setup=True
        def __init__(self,api,parent=None):
            super().__init__(api,parent)
            prefs=settings()
            # Keep the existing shared A48 choice; explicit right/below still
            # works in earlier consumers. Auto is supported by A3 surfaces.
            combo=getattr(self,'_a48_orientation',None)
            if combo is not None:
                combo.addItem('Automatisk – tilpass bredde og høyde','auto')
                current=combo.findData(str(prefs.value(ORIENTATION,'last')))
                if current>=0:combo.setCurrentIndex(current)
            _,form=self._tab('Arbeidsflate')
            form.addRow(plain('Standard panelplassering velges under Detaljviser. '
                'Faglig validering følger dette valget eller sin lokale overstyring. '
                'Eldre arbeidsflater støtter fortsatt sine etablerte visningsvalg.',self))
            self._a3_fit=QCheckBox('Autojuster rammer og kolonner der det støttes',self)
            self._a3_fit.setChecked(str(prefs.value(PREF+'auto_fit','true')).lower() in ('true','1'))
            form.addRow(self._a3_fit)
            self._a3_scale=QSpinBox(self);self._a3_scale.setRange(75,160);self._a3_scale.setSingleStep(5)
            self._a3_scale.setSuffix(' %');self._a3_scale.setValue(font_percent(prefs.value(PREF+'font_percent',100)))
            form.addRow('Standard fontskalering i nye støttede arbeidsflater:',self._a3_scale)
            form.addRow(plain('Manuelle innstillinger lagres lokalt per arbeidsflate. '
                'Tilpass visning beregner nytt oppsett; Standardoppsett fjerner lokale overstyringer.',self))
        def _save(self):
            super()._save()
            if self.result()==self.DialogCode.Accepted:
                prefs=settings();prefs.setValue(PREF+'auto_fit',self._a3_fit.isChecked())
                prefs.setValue(PREF+'font_percent',self._a3_scale.value());prefs.sync()
    module.DwmSetupDialog=SetupWithWorkingSurface


class LayoutController:
    """Qt implementation isolated from evidence and validation models."""
    def __init__(self,dialog,nav_split,detail_split,year_split,controls,table_map):
        from PySide6.QtCore import QTimer,QObject,QEvent,Qt,QSignalBlocker
        from PySide6.QtGui import QShortcut,QKeySequence,QFont
        from PySide6.QtWidgets import QComboBox,QCheckBox,QPushButton,QLabel
        from .detail_viewer_v027_a48 import settings
        self.dialog=dialog;self.nav=nav_split;self.detail=detail_split;self.year=year_split
        self.tables=table_map;self.prefs=settings();self.adjusting=False;self.ready=False;self.active=''
        self.QFont=QFont;self.Qt=Qt;self.blocker=QSignalBlocker
        self.combo=QComboBox(dialog)
        for label,key in (('Følg Setup','follow'),('Automatisk','auto'),('Detaljer til høyre','right'),('Detaljer under','below')):
            self.combo.addItem(label,key)
        self.combo.setCurrentIndex(max(0,self.combo.findData(str(self.prefs.value(LOCAL+'orientation','follow')))))
        controls.addWidget(self.combo)
        self.auto=QCheckBox('Autojuster',dialog)
        self.auto.setChecked(str(self.prefs.value(LOCAL+'auto_fit',self.prefs.value(PREF+'auto_fit','true'))).lower() in ('1','true'))
        controls.addWidget(self.auto)
        self.scale=font_percent(self.prefs.value(LOCAL+'font_percent',self.prefs.value(PREF+'font_percent',100)))
        self.scale_label=QLabel(f'{self.scale} %',dialog)
        for name,callback in (('A−',lambda:self.change_font(-5)),('A+',lambda:self.change_font(5))):
            if name=='A+':controls.addWidget(self.scale_label)
            b=QPushButton(name,dialog);b.setAutoDefault(False);b.clicked.connect(callback);controls.addWidget(b)
        for name,callback in (('Tilpass visning',self.fit),('Standardoppsett',self.reset)):
            b=QPushButton(name,dialog);b.setAutoDefault(False);b.clicked.connect(callback);controls.addWidget(b)
        controls.addStretch(1)
        self.shortcuts=[]
        for sequence,step in (('Ctrl++',5),('Ctrl+=',5),('Ctrl+-',-5)):
            shortcut=QShortcut(QKeySequence(sequence),dialog);shortcut.activated.connect(lambda n=step:self.change_font(n));self.shortcuts.append(shortcut)
        self.timer=QTimer(dialog);self.timer.setSingleShot(True);self.timer.timeout.connect(self.apply)
        owner=self
        class Events(QObject):
            def eventFilter(self,obj,event):
                if event.type()==QEvent.Type.Show and not owner.ready:
                    owner.prepare()
                elif event.type()==QEvent.Type.Resize and owner.ready:
                    owner.schedule()
                return False
        self.events=Events(dialog);dialog.installEventFilter(self.events)
        dialog.finished.connect(self.save_geometry)
        self.combo.currentIndexChanged.connect(self.preference_changed)
        self.auto.toggled.connect(self.preference_changed)
        for name,split in (('navigation',nav_split),('details',detail_split),('years',year_split)):
            split.splitterMoved.connect(lambda *_,name=name,split=split:self.remember_split(name,split))
        for name,table in table_map.items():
            # Stretch-last auto resizing otherwise looks like a manual drag.
            table.header().setStretchLastSection(False)
            table.header().sectionResized.connect(lambda *_,name=name,table=table:self.remember_columns(name,table))

    def prepare(self):
        self.adjusting=True
        self.ready=True
        self.base_font=self.QFont(self.dialog.font())
        self.set_font()
        self.restore_geometry()
        self.adjusting=False
        self.schedule()

    def restore_geometry(self,reset=False):
        from PySide6.QtWidgets import QApplication
        from .mode_geometry_v027_a57 import ModeGeometry,fit_normal,_rect
        w=self.dialog;screen=w.screen() or QApplication.primaryScreen()
        if not screen:return
        area=_rect(screen.availableGeometry());name=screen.name()
        saved=ModeGeometry.decode(self.prefs.value(LOCAL+'geometry','')) if not reset else None
        if saved is None:
            width=min(2200,int(area[2]*.82));height=int(area[3]*.86)
            x=(area[2]-width)//2;y=(area[3]-height)//2
            saved=ModeGeometry((area[0]+x,area[1]+y,width,height),name,(x,y),False)
        screens=[(s.name(),_rect(s.availableGeometry())) for s in QApplication.screens()]
        minimum=w.minimumSizeHint()
        fit=fit_normal(saved,screens,minimum=(max(w.minimumWidth(),minimum.width()),max(w.minimumHeight(),minimum.height())),preferred=name)
        if fit:
            w.setGeometry(*fit[1])
            if saved.maximized:w.setWindowState(w.windowState()|self.Qt.WindowState.WindowMaximized)

    def save_geometry(self,*_):
        if not self.ready or self.dialog.isMinimized():return
        from .mode_geometry_v027_a57 import ModeGeometry,_rect,_intersection
        from PySide6.QtWidgets import QApplication
        w=self.dialog;rect=_rect(w.normalGeometry() if w.isMaximized() else w.geometry())
        screens=[(s.name(),_rect(s.availableGeometry())) for s in QApplication.screens()]
        if screens and min(rect[2:])>=100:
            name,area=max(screens,key=lambda item:_intersection(rect,item[1]))
            if _intersection(rect,area):
                saved=ModeGeometry(rect,name,(rect[0]-area[0],rect[1]-area[1]),w.isMaximized())
                self.prefs.setValue(LOCAL+'geometry',saved.encode())
        self.prefs.sync()

    def preference_changed(self,*_):
        if self.adjusting:return
        self.prefs.setValue(LOCAL+'orientation',self.combo.currentData())
        self.prefs.setValue(LOCAL+'auto_fit',self.auto.isChecked());self.schedule()

    def schedule(self,*_):
        if self.ready and not self.adjusting:self.timer.start(70)

    def set_font(self):
        font=self.QFont(self.base_font)
        if font.pointSizeF()>0:font.setPointSizeF(max(6.0,font.pointSizeF()*self.scale/100))
        elif font.pixelSize()>0:font.setPixelSize(max(8,round(font.pixelSize()*self.scale/100)))
        self.dialog.setFont(font);self.scale_label.setText(f'{self.scale} %')

    def change_font(self,step):
        if not self.ready:return
        self.scale=font_percent(self.scale+step);self.prefs.setValue(LOCAL+'font_percent',self.scale)
        self.adjusting=True
        try:self.set_font()
        finally:self.adjusting=False
        self.schedule()

    def split_key(self,name):
        # Independent preferences for orientation and tab. The nav frame has
        # one stable width; the year table/plot one independent split.
        return LOCAL+'split/'+(name+'/'+self.active+'/'+str(self.dialog.tabs.currentIndex()) if name=='details' else name)

    def remember_split(self,name,split):
        if self.ready and not self.adjusting:
            sizes=positive_sizes(split.sizes())
            if sizes:self.prefs.setValue(self.split_key(name),sizes)

    def column_key(self,name):
        if name=='findings':name+='/'+str(self.dialog.find_mode.currentData())
        return LOCAL+'columns/'+name

    def remember_columns(self,name,table):
        if self.ready and not self.adjusting:
            header=table.header();sizes=[header.sectionSize(i) for i in range(header.count())]
            if positive_sizes(sizes,header.count()):self.prefs.setValue(self.column_key(name),sizes)

    def current_tables(self):
        d=self.dialog
        return {0:['measurements'],1:['findings'],2:['overview']+(['parts'] if d.level()==2 else []),3:['years'],4:['documents'],5:['assessments']}.get(d.tabs.currentIndex(),[])

    def row_height(self,table):
        return max(18,table.sizeHintForRow(0),table.fontMetrics().height()+4)

    def table_height(self,table):
        return table.header().height()+self.row_height(table)*min(table.topLevelItemCount(),45)+24

    def fit_columns(self,name,force=False):
        table=self.tables.get(name)
        if table is None:return
        header=table.header();n=header.count()
        saved=positive_sizes(self.prefs.value(self.column_key(name),[]),n)
        if saved and not force:
            for i,value in enumerate(saved):header.resizeSection(i,value)
            return
        if not (self.auto.isChecked() or force):return
        # Fixed sample and cap: no full-population resize on large reports.
        fm=table.fontMetrics();widths=[]
        for i in range(n):
            label=table.headerItem().text(i);width=fm.horizontalAdvance(label)+36
            for r in range(min(table.topLevelItemCount(),60)):
                width=max(width,fm.horizontalAdvance(table.topLevelItem(r).text(i)[:300])+25)
            widths.append(max(70,min(width,550)))
        available=max(1,table.viewport().width()-8)
        if sum(widths)>available and available>=n*76:
            weights=[max(1,x-76) for x in widths];free=available-n*76
            widths=[76+int(free*x/sum(weights)) for x in weights]
        elif sum(widths)<available and widths:
            # Use spare width for the most descriptive column, bounded so
            # huge screens still leave readable adjacent detail space.
            i=max(range(n),key=lambda j:widths[j]);widths[i]+=min(500,available-sum(widths))
        for i,value in enumerate(widths):header.resizeSection(i,value)

    def apply(self,force=False):
        if not self.ready or self.adjusting or not self.dialog.isVisible():return
        self.adjusting=True
        try:
            d=self.dialog;w=max(1,d.width());h=max(1,d.height());shared=str(self.prefs.value(ORIENTATION,'last'))
            self.active=orientation(str(self.combo.currentData()),shared,w,h,self.active)
            mode=self.Qt.Orientation.Horizontal if self.active=='right' else self.Qt.Orientation.Vertical
            if self.detail.orientation()!=mode:self.detail.setOrientation(mode)
            # Avoid unnecessary resets of manual ratios and avoid auto updates
            # on row selection; only tab/level/scope/size/font changes schedule.
            auto=self.auto.isChecked() or force
            saved=positive_sizes(self.prefs.value(self.split_key('navigation'),[]))
            if saved and not force:self.nav.setSizes(saved)
            elif auto:
                total=sum(self.nav.sizes());first=max(165,min(300,d.levels.sizeHintForColumn(0)+34))
                self.nav.setSizes([first,max(1,total-first)])
            names=self.current_tables();table=self.tables.get(names[0]) if names else None
            saved=positive_sizes(self.prefs.value(self.split_key('details'),[]))
            if saved and not force:self.detail.setSizes(saved)
            elif auto:
                total=sum(self.detail.sizes())
                if self.active=='right':want=int(total*.62)
                elif d.tabs.currentIndex()==3:want=int(total*.78)
                elif table is not None:want=self.table_height(table)+125
                else:want=int(total*.48)
                self.detail.setSizes(fit_sizes(total,want))
            if d.tabs.currentIndex()==3:
                saved=positive_sizes(self.prefs.value(self.split_key('years'),[]))
                if saved and not force:self.year.setSizes(saved)
                elif auto:self.year.setSizes(fit_sizes(sum(self.year.sizes()),self.table_height(d.year_table),100))
            for name in names:self.fit_columns(name,force)
        finally:self.adjusting=False

    def fit(self,*_):
        if not self.ready:return
        for name in ('navigation','details','years'):self.prefs.remove(self.split_key(name))
        for name in self.current_tables():self.prefs.remove(self.column_key(name))
        self.apply(force=True)

    def reset(self,*_):
        if not self.ready:return
        self.prefs.remove(LOCAL.rstrip('/'))
        with self.blocker(self.combo),self.blocker(self.auto):
            self.combo.setCurrentIndex(self.combo.findData('follow'))
            self.auto.setChecked(str(self.prefs.value(PREF+'auto_fit','true')).lower() in ('true','1'))
        self.adjusting=True
        try:
            self.scale=font_percent(self.prefs.value(PREF+'font_percent',100));self.set_font()
            self.dialog.showNormal();self.restore_geometry(reset=True);self.active=''
        finally:self.adjusting=False
        self.schedule()
