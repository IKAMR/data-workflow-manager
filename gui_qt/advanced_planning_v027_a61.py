"""Advanced job marking and resource projection over the shared a58/a59 planner.

Marks are session-only UI state, never execution targets. Original active row,
job IDs, logical columns, single/batch runner and persistence remain intact.
"""
from __future__ import annotations

import json

COLUMN_SETTINGS = 'qt/a61_job_columns'
CONTROL_NAMES = (
    ('run_noark5_xpath_tests_2026', 'DWM – Noark 5 og depotrapport'),
    ('siegfried_pronom_identification', 'Siegfried – PRONOM'),
    ('arkade5_noark5_test', 'Arkade 5 – Noark 5'),
    ('arkade5_pronom_analysis', 'Arkade 5 – PRONOM'),
)


def mark_key(target):
    return (target.job_id, target.uid, target.source, target.work, target.profile)


class JobMarks:
    """Preserve marks across redraw/reorder/rename; never across replacement.

    The batch object is an opaque session token, not a second job model.
    Source/Work reassignment invalidates that mark. Opening or saving the list
    under another path clears marks to avoid accidental cross-list changes.
    """
    def __init__(self):
        self.path = None
        self.batch = None
        self.keys = {}
        self.marked = set()

    def sync(self, path, batch, targets):
        if self.batch is not batch or self.path != path:
            self.marked.clear()
        self.path, self.batch = path, batch
        self.keys = {t.job_id: mark_key(t) for t in targets
                     if t.profile == 'noark5' and t.uid}
        self.marked.intersection_update(self.keys.values())

    def set(self, jid, checked):
        key = self.keys.get(jid)
        if key is not None:
            if checked:
                self.marked.add(key)
            else:
                self.marked.discard(key)

    def ids(self):
        return tuple(jid for jid, key in self.keys.items() if key in self.marked)

    def mark_visible(self, visible):
        for jid in visible:
            self.set(jid, True)

    def clear(self):
        self.marked.clear()


def planner_ids(targets, active, requested=None):
    """None means active only; explicit empty/unknown scope must not broaden."""
    allowed = {t.job_id for t in targets if t.profile == 'noark5'}
    if requested is None:
        # Preserve the original empty planner selection when no active row
        # exists; the operator can mark jobs explicitly inside the dialog.
        return (active,) if active in allowed else ()
    ids = tuple(dict.fromkeys(requested))
    if not ids or any(jid not in allowed for jid in ids):
        raise ValueError('Merk én eller flere registrerte Noark 5-jobber.')
    return ids


def column_preferences(raw, defaults, required):
    """Restore only recognized keys; mandatory identifiers cannot be hidden."""
    try:
        data = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    visible = data.get('visible')
    widths = data.get('widths')
    visible = visible if isinstance(visible, dict) else {}
    widths = widths if isinstance(widths, dict) else {}
    return ({k: True if k in required else visible[k]
             if type(visible.get(k)) is bool else default
             for k, default in defaults.items()},
            {k: n for k, n in widths.items()
             if k in defaults and type(n) is int and 45 <= n <= 1600})


def resource_row(inv, which):
    """A partial survey never displays zero or completed A280 by implication."""
    from app import run_planning_v027_a58 as plan
    if inv is None:
        return 'Ikke undersøkt', '–', '–', ''
    metadata = which == plan.A270
    error = inv.metadata_error if metadata else inv.document_error
    estimate = inv.metadata if metadata else inv.documents
    checked = inv.metadata_checked if metadata else inv.document_checked
    if error or estimate is None:
        return error or 'Ukjent anslag', '–', '–', ''
    return ('Anslag', plan.interval(estimate.seconds, plan.time_text),
            plan.interval(estimate.extra_bytes, plan.size_text), checked)


def refresh(window):
    controller = getattr(window, '_a61_advanced', None)
    if controller is not None:
        controller.refresh()


def install(window):
    if getattr(window, '_a61_advanced', None) is not None:
        return True
    if not getattr(window, '_a58_installed', False):
        return False
    # Require only the actual Advanced tree and its native layout. The active
    # job panel and save-as are independent, optional presentation anchors.
    tree = getattr(window, 'jobs_tree', None)
    if tree is None or not callable(getattr(tree,'parentWidget',None)) or tree.parentWidget() is None:
        return False
    host = tree.parentWidget()
    layout = host.layout()
    if layout is None or layout.indexOf(tree) < 0:
        return False
    from PySide6.QtCore import QObject, QEvent, Qt, QSignalBlocker, QCoreApplication
    from PySide6.QtWidgets import (QLabel, QPushButton, QToolButton, QMenu,
        QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox, QCheckBox,
        QHeaderView, QScrollArea, QSizePolicy, QFrame)
    from app import run_planning_v027_a58 as plan
    from app import resource_survey_v027_a59 as survey
    from . import run_planning_v027_a58 as planner
    from . import navigation_v027_a45 as nav

    from .window_layout_v030_a17 import qt_valid

    class Controller(QObject):
        def __init__(self):
            super().__init__(window)
            self.marks = JobMarks()
            self.updating = False
            self.column_updating = False
            self.snapshot = None
            self.displayed = None
            self.panel = None
            self.controls = []
            self.index_checks = []
            self.rows = []
            self.marker = tree.columnCount()
            tree.setColumnCount(self.marker + 1)
            tree.headerItem().setText(self.marker, 'Merk')
            tree.headerItem().setToolTip(self.marker, 'Merking for kjøreplanlegging, ikke aktiv jobb eller startutvalg.')
            self.header = tree.header()
            self.header.setSectionResizeMode(self.marker, QHeaderView.ResizeMode.Fixed)
            tree.setColumnWidth(self.marker, max(45, tree.fontMetrics().horizontalAdvance('Merk') + 16))
            self.header.moveSection(self.header.visualIndex(self.marker), 0)
            self._stopped=False
            self._viewport=tree.viewport()
            self._viewport.installEventFilter(self)
            tree.installEventFilter(self)
            app=QCoreApplication.instance()
            if app is not None:app.aboutToQuit.connect(self.dispose)
            tree.itemChanged.connect(self.item_changed)

            # Keep the original single-selection semantics and all logical
            # columns: only the appended checkbox section moves visually.
            self.column_keys = {0: 'job', 1: 'name', 2: 'status', 3: 'work', 4: 'progress'}
            for col, key in zip(window._a55_columns, ('metadata_status', 'document_status')):
                self.column_keys[col] = key
            for col, key in zip(window._a58_columns, ('metadata_plan', 'document_plan', 'estimate')):
                self.column_keys[col] = key
            self.column_keys[self.marker] = 'mark'
            for col in range(tree.columnCount()):
                self.column_keys.setdefault(col, 'other:' + tree.headerItem().text(col))
            self.required = {'mark', 'job', 'name'}
            self.defaults = {key: key not in ('metadata_status','document_status','estimate')
                             for key in self.column_keys.values()}
            self.visible, self.widths = column_preferences(
                window.config.value(COLUMN_SETTINGS, ''), self.defaults, self.required)
            self.header.setStretchLastSection(False)
            for col, key in self.column_keys.items():
                if key in ('metadata_status','document_status','metadata_plan','document_plan','estimate'):
                    self.header.setSectionResizeMode(col,QHeaderView.ResizeMode.Interactive)
                    if key.endswith('_plan'):
                        tree.setColumnWidth(col, max(82, tree.fontMetrics().horizontalAdvance(tree.headerItem().text(col)) + 18))
                    elif key.endswith('_status'):
                        tree.setColumnWidth(col, 148)
                    else:
                        tree.setColumnWidth(col, 250)
            self.default_widths = {key: tree.columnWidth(col) for col,key in self.column_keys.items()
                                   if key.startswith(('metadata_', 'document_')) or key == 'estimate'}
            # Restore only our new column widths; the established a11 controller
            # still owns the job-name width and Advanced dock/splitter geometry.
            self.apply_columns()
            self.header.sectionResized.connect(self.resized)
            row = QHBoxLayout(); row.setSpacing(4)
            self.mark_all = QPushButton('Merk viste', host)
            self.mark_all.setToolTip('Merk alle viste Noark 5-jobber. Tidligere merking av skjulte rader beholdes.')
            self.mark_all.clicked.connect(self.mark_visible)
            self.clear_all = QPushButton('Fjern merking', host)
            self.clear_all.clicked.connect(self.clear_marks)
            row.addWidget(self.mark_all); row.addWidget(self.clear_all)
            self.columns_button = QToolButton(host); self.columns_button.setText('Kolonner…')
            self.columns_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            self.column_menu = QMenu(self.columns_button); self.columns_button.setMenu(self.column_menu)
            self.column_menu.aboutToShow.connect(self.rebuild_columns)
            row.addWidget(self.columns_button); row.addStretch(1)
            self.count_label = QLabel(host); self.count_label.setWordWrap(True)
            self.count_label.setMinimumWidth(0)
            layout.insertLayout(layout.indexOf(tree) + 1, row)
            bulk_row = QHBoxLayout(); bulk_row.setSpacing(4)
            bulk_row.addWidget(self.count_label, 1)
            self.bulk = QPushButton('Kjøreplan for merkede…',host)
            self.bulk.setToolTip('Åpne felles kjøreplan og ressursundersøkelse med nøyaktig de merkede jobbene. Ingen start.')
            self.bulk.clicked.connect(self.open_marked)
            bulk_row.addWidget(self.bulk)
            layout.insertLayout(layout.indexOf(tree) + 2, bulk_row)
            search = getattr(window,'job_search',None)
            if search is not None:
                search.textChanged.connect(lambda _text: self.refresh_marks())
            self.install_save_as()
            self.install_panel()

        def install_save_as(self):
            action = getattr(window,'save_as_action',None)
            toolbar = getattr(window,'_toolbar',None)
            if action is not None and toolbar is not None and action not in toolbar.actions():
                action.setIconText('Lagre som…')
                following = getattr(window,'new_job_action',None)
                if following in toolbar.actions(): toolbar.insertAction(following,action)
                else: toolbar.addAction(action)

        def install_panel(self):
            anchor = getattr(window,'overview_storage',None)
            page = anchor.parentWidget() if anchor is not None else None
            destination = page.layout() if page is not None else None
            if destination is None or destination.indexOf(anchor) < 0:
                log = getattr(window,'_append_log',None)
                if callable(log): log('a61: fant ikke Oversikt-panelets lagringsanker; jobbmerking og kolonnevalg beholdes.')
                return
            # Scroll only the new content; do not replace existing tabs,
            # result entrances, run buttons or storage actions. A compact
            # scroll viewport keeps this panel usable with a narrow dock.
            area = QScrollArea(page); area.setObjectName('a61_active_job_planning')
            area.setFrameShape(QFrame.Shape.NoFrame); area.setWidgetResizable(True)
            area.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
            area.setMinimumHeight(0)
            body = QWidget(); area.setWidget(body)
            outer = QVBoxLayout(body); outer.setContentsMargins(0,2,2,2); outer.setSpacing(6)
            group = QGroupBox('Kontroller og indeksering – aktiv jobb',body)
            grid = QGridLayout(group); grid.setContentsMargins(8,8,8,8); grid.setSpacing(5)
            for i, (op,title) in enumerate(CONTROL_NAMES):
                box = QCheckBox(title,group)
                if i == 0:
                    box.setText(title+' (via profil)')
                    box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                    box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                    box.setToolTip('DWM-hovedkontroll med avhengig rapportkjede endres via kjøreprofil.')
                else:
                    box.setToolTip('Endre kontroll i aktiv, ikke-kjørt jobb. Eksisterende avhengigheter valideres.')
                    box.toggled.connect(lambda checked, oid=op:self.edit_control(oid,checked))
                grid.addWidget(box,i//2,i%2); self.controls.append((op,box))
            self.plan_button = QPushButton('Kjøreprofil / deljobber…',group)
            self.plan_button.clicked.connect(lambda: self.open_active())
            grid.addWidget(self.plan_button,2,0,1,2)
            for i,(op,title) in enumerate(((plan.A270,'A270 – Metadata'),(plan.A280,'A280 – Dokumentfulltekst'))):
                box = QCheckBox(title,group); grid.addWidget(box,3,i)
                box.setToolTip('Endre indeksvalg for aktiv, ikke-kjørt jobb. Merkede andre jobber endres ikke.')
                self.index_checks.append(box)
                box.toggled.connect(lambda _checked: self.edit_index())
            outer.addWidget(group)
            resources = QGroupBox('Ressursbehov – sist undersøkt',body)
            rg = QGridLayout(resources); rg.setContentsMargins(8,8,8,8); rg.setSpacing(5)
            for col,title in enumerate(('Indeks','Tilstand / tid','Ekstra Work-plass')):
                label=QLabel(title,resources); rg.addWidget(label,0,col)
            for i,op in enumerate((plan.A270,plan.A280),1):
                label=QLabel('A270' if i==1 else 'A280',resources); rg.addWidget(label,i,0)
                time=QLabel('Ikke undersøkt',resources); space=QLabel('–',resources)
                for col,w in ((1,time),(2,space)):
                    w.setWordWrap(True); w.setMinimumWidth(0); w.setTextFormat(Qt.TextFormat.PlainText)
                    rg.addWidget(w,i,col)
                self.rows.append((op,time,space))
            self.summary = QLabel(resources); self.summary.setWordWrap(True); self.summary.setMinimumWidth(0)
            self.summary.setTextFormat(Qt.TextFormat.PlainText); rg.addWidget(self.summary,3,0,1,3)
            self.inspect_button=QPushButton('Undersøk ressursbehov…',resources)
            self.inspect_button.clicked.connect(lambda: self.open_active(inspect=True))
            rg.addWidget(self.inspect_button,4,0,1,3); outer.addWidget(resources)
            status=QGroupBox('Indeksstatus – sist kontrollert',body); status_layout=QVBoxLayout(status)
            self.index_status=QLabel(status);self.index_status.setWordWrap(True); self.index_status.setTextFormat(Qt.TextFormat.PlainText)
            status_layout.addWidget(self.index_status)
            self.after_button=QPushButton('Indeksstatus og etterarbeid…',status)
            self.after_button.clicked.connect(self.open_afterwork); status_layout.addWidget(self.after_button)
            outer.addWidget(status); outer.addStretch(1)
            # Place below existing storage roles, consuming otherwise unused
            # vertical space. Leave the original trailing stretch at zero.
            at=destination.indexOf(anchor)+1
            destination.insertWidget(at,area,1)
            for i in range(at+1,destination.count()):
                if destination.itemAt(i).spacerItem() is not None: destination.setStretch(i,0)
            self.panel=area

        def open_afterwork(self):
            if nav.busy(window) or not nav.selected(window): return
            from .insight_preparation_v027_a52 import open_prepare
            open_prepare(window)
            self.refresh()

        def read_scope(self):
            return survey.scope(window.api)

        def items(self):
            return [(tree.topLevelItem(i).data(0,Qt.ItemDataRole.UserRole),tree.topLevelItem(i))
                    for i in range(tree.topLevelItemCount())]

        def refresh(self):
            if self._stopped or not qt_valid(tree) or self.updating: return
            busy=nav.busy(window)
            if not busy:
                try:
                    self.snapshot=self.read_scope()
                    batch=getattr(window.api,'_batch',window.api)
                    self.marks.sync(self.snapshot.path,batch,self.snapshot.targets)
                except (AttributeError,ValueError,RuntimeError,OSError):
                    self.snapshot=None
                    self.marks.clear();self.marks.keys={}
            self.refresh_marks()
            self.refresh_panel()

        def refresh_marks(self):
            if self._stopped or not qt_valid(tree) or self.updating: return
            busy=nav.busy(window)
            self.updating=True
            try:
                checked=set(self.marks.ids()); visible=set(); count=0
                with QSignalBlocker(tree):
                    for jid,item in self.items():
                        eligible=jid in self.marks.keys
                        if eligible and not item.isHidden(): visible.add(jid)
                        if eligible:
                            # Native checkbox is attached to the appended
                            # column only. Item flags do not change selection.
                            flags=item.flags()
                            wanted=flags & ~Qt.ItemFlag.ItemIsUserCheckable if busy else flags | Qt.ItemFlag.ItemIsUserCheckable
                            if wanted!=flags:item.setFlags(wanted)
                            state=Qt.CheckState.Checked if jid in checked else Qt.CheckState.Unchecked
                            if item.data(self.marker,Qt.ItemDataRole.CheckStateRole) is None or item.checkState(self.marker)!=state:
                                item.setCheckState(self.marker,state)
                            count+=int(jid in checked and item.isHidden())
                        else:
                            if item.data(self.marker,Qt.ItemDataRole.CheckStateRole) is not None:
                                item.setData(self.marker,Qt.ItemDataRole.CheckStateRole,None)
                text=f'{len(checked)} merket'+(f' ({count} skjult)' if count else '')
                if self.count_label.text()!=text:self.count_label.setText(text)
                self.count_label.setToolTip('Merkede jobber: '+(', '.join(self.marks.ids()) or 'ingen')+'. Skjulte merkede jobber inngår også i planleggeren.')
                self.mark_all.setEnabled(not busy and bool(visible-checked))
                self.clear_all.setEnabled(not busy and bool(checked))
                self.bulk.setEnabled(not busy and bool(checked))
                self.bulk.setText(f'Kjøreplan ({len(checked)})…' if checked else 'Kjøreplan for merkede…')
            finally:self.updating=False

        def item_changed(self,item,col):
            if self._stopped or not qt_valid(tree) or self.updating or col!=self.marker:return
            jid=item.data(0,Qt.ItemDataRole.UserRole)
            if not nav.busy(window):self.marks.set(jid,item.checkState(col)==Qt.CheckState.Checked)
            self.refresh_marks()

        def dispose(self):
            if self._stopped:return
            self._stopped=True
            # Never ask a dying QTreeWidget to recreate/access its viewport.
            if qt_valid(self._viewport):self._viewport.removeEventFilter(self)
            if qt_valid(tree):tree.removeEventFilter(self)

        def eventFilter(self, watched,event):
            # Clicking the checkbox must not change active job or invoke its
            # double-click details route. Keyboard Space toggles the active row.
            if self._stopped or QCoreApplication.closingDown() or not qt_valid(event):return False
            kind=event.type()
            if not qt_valid(tree) or not qt_valid(watched):return False
            if watched is self._viewport and kind in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonRelease,QEvent.Type.MouseButtonDblClick):
                if event.button()==Qt.MouseButton.LeftButton:
                    pos=event.position().toPoint()
                    if tree.columnAt(pos.x())==self.marker:
                        item=tree.itemAt(pos)
                        if kind==QEvent.Type.MouseButtonPress and item is not None and not nav.busy(window):
                            self.toggle(item)
                        return True
            if watched is tree and kind==QEvent.Type.KeyPress and event.key()==Qt.Key.Key_Space and event.modifiers()==Qt.KeyboardModifier.NoModifier:
                if not nav.busy(window) and tree.currentItem() is not None:self.toggle(tree.currentItem())
                return True
            return False

        def toggle(self,item):
            jid=item.data(0,Qt.ItemDataRole.UserRole)
            if not item.isHidden() and jid in self.marks.keys:
                self.marks.set(jid,jid not in self.marks.ids());self.refresh_marks()

        def mark_visible(self):
            if nav.busy(window):return
            self.refresh()
            self.marks.mark_visible(jid for jid,item in self.items() if not item.isHidden())
            self.refresh_marks()

        def clear_marks(self):
            if nav.busy(window):return
            self.marks.clear();self.refresh_marks()

        def marked_ids(self):
            self.refresh()
            return self.marks.ids()

        def open_marked(self):
            if nav.busy(window):return
            ids=self.marked_ids()
            if not ids:return
            planner.open_planner(window,selected_ids=ids)
            self.refresh()

        def active(self):
            jid=nav.selected(window)
            return next((t for t in self.snapshot.targets if t.job_id==jid and t.profile=='noark5'),None) if self.snapshot else None

        def open_active(self, *, inspect=False):
            if nav.busy(window):return
            self.refresh()
            target=self.active()
            if target is not None:planner.open_planner(window,selected_ids=(target.job_id,),inspect=inspect)
            self.refresh()

        def edit_active(self, transform):
            if self.updating:return
            try:
                path,targets=planner._snapshot(window)
                jid=nav.selected(window)
                target=next((t for t in targets if t.job_id==jid),None)
                if self.snapshot is None or target is None or target!=self.displayed or path!=self.snapshot.path:
                    raise ValueError('Aktiv jobb eller kjøreplan er endret. Kontroller valgene på nytt.')
                proposed=transform(target.operations)
                # Shared planner owns dependencies, historical guards and
                # persistence. The proposal is scoped to the displayed job.
                planner.apply(window,path,(target,),{target.job_id:proposed})
            except (ValueError,RuntimeError,OSError) as exc:planner._warning(window,exc)
            finally:self.refresh()

        def edit_control(self,op,checked):
            self.edit_active(lambda ids:plan.change_operation(ids,op,add=checked))

        def edit_index(self):
            metadata,documents=(box.isChecked() for box in self.index_checks)
            self.edit_active(lambda ids:plan.index_choices(ids,metadata=metadata,documents=documents))

        def refresh_panel(self):
            if self.panel is None:return
            target=self.active(); busy=nav.busy(window); ops=set(target.operations) if target else set()
            self.displayed=target
            self.updating=True
            try:
                for op,box in self.controls:
                    with QSignalBlocker(box):box.setChecked(op in ops)
                    box.setEnabled(bool(target and (op==CONTROL_NAMES[0][0] or (target.fresh and not busy))))
                for op,box in zip((plan.A270,plan.A280),self.index_checks):
                    with QSignalBlocker(box):box.setChecked(op in ops)
                    box.setEnabled(bool(target and target.fresh and not busy))
                self.plan_button.setEnabled(bool(target and not busy))
                self.inspect_button.setEnabled(bool(target and not busy))
                self.after_button.setEnabled(bool(target and not busy))
                inv=None
                if target and not busy:
                    from .run_planning_v027_a58 import _key
                    inv=window._a58_estimates.get(_key(target,self.snapshot.limits))
                for op,time,space in self.rows:
                    state,span,extra,checked=resource_row(inv,op)
                    value=span if state=='Anslag' else state
                    if time.text()!=value:time.setText(value)
                    if space.text()!=extra:space.setText(extra)
                    tip='\n'.join(s for s in (state,checked,plan.format_inventory(inv) if inv else '') if s)
                    time.setToolTip(tip);space.setToolTip(tip)
                if inv:
                    from app.subjob_history_v018_a9 import format_run_timestamp
                    summary='Rot-XML: '+(inv.metadata_error or f'{inv.xml_count} filer · {plan.size_text(inv.xml_bytes)}')+'\nDokumenter: '+(inv.document_error or f'{inv.files:,} filer · {plan.size_text(inv.file_bytes)}')
                    summary+='\n'+('Work: '+plan.size_text(inv.work.free)+' ledig ved undersøkelsen' if inv.work else inv.volume_error or 'Work: ukjent plass')
                    stamps=[label+' '+format_run_timestamp(stamp) for label,stamp in (('A270',inv.metadata_checked),('A280',inv.document_checked)) if stamp]
                    if stamps:summary+='\nSist undersøkt: '+' · '.join(stamps)
                elif busy:summary='Kjøring pågår. Tidligere ressursanslag er ikke gjeldende grunnlag.'
                elif target:summary='Ikke undersøkt · '+dict(survey.POLICY_CHOICES)[self.snapshot.policy]
                else:summary='Velg en registrert Noark 5-jobb.'
                if self.summary.text()!=summary:self.summary.setText(summary)
                self.summary.setToolTip((plan.format_inventory(inv)+'\n' if inv else '')+'A280 uten A270 krever også XML-grunnlag. Anslag gjelder bare indeksene; endelig sikkerhetskontroll beholdes.')
                item=next((item for jid,item in self.items() if target and jid==target.job_id),None)
                lines=['A270: Ikke undersøkt','A280: Ikke undersøkt']; tips=[]
                if item is not None:
                    for i,col in enumerate(window._a55_columns):
                        lines[i]=('A270: ' if i==0 else 'A280: ')+(item.text(col) or 'Ikke undersøkt')
                        tips.append(item.toolTip(col))
                text='\n'.join(lines) if target else 'Ingen aktiv jobb.'
                if self.index_status.text()!=text:self.index_status.setText(text)
                self.index_status.setToolTip('\n'.join(tips))
            finally:self.updating=False

        def apply_columns(self):
            self.column_updating=True
            try:
                for col,key in self.column_keys.items():
                    tree.setColumnHidden(col,not self.visible[key])
                    if self.visible[key] and key in self.widths and key not in ('job','name','mark'):
                        tree.setColumnWidth(col,self.widths[key])
            finally:self.column_updating=False

        def save_columns(self):
            window.config.setValue(COLUMN_SETTINGS,json.dumps({'visible':self.visible,'widths':self.widths}))

        def resized(self,col,old,new):
            key=self.column_keys.get(col)
            if (not self.column_updating and key and key not in ('job','name','mark')
                    and self.visible.get(key) and 45<=new<=1600 and not tree.isColumnHidden(col)):
                self.widths[key]=new;self.save_columns()

        def rebuild_columns(self):
            self.column_menu.clear()
            for col,key in self.column_keys.items():
                if key=='mark':continue
                action=self.column_menu.addAction(tree.headerItem().text(col))
                action.setCheckable(True);action.setChecked(not tree.isColumnHidden(col))
                action.setEnabled(key not in self.required)
                action.toggled.connect(lambda checked,k=key,c=col:self.change_column(k,c,checked))
            self.column_menu.addSeparator();self.column_menu.addAction('Standardkolonner',self.reset_columns)

        def change_column(self,key,col,checked):
            if key in self.required:return
            if not checked:
                width=tree.columnWidth(col)
                if 45<=width<=1600:self.widths[key]=width
            self.visible[key]=bool(checked);self.apply_columns();self.save_columns()

        def reset_columns(self):
            self.visible=dict(self.defaults);self.widths=dict(self.default_widths);self.apply_columns();self.save_columns()

    window._a61_advanced=Controller()
    window._a61_advanced.refresh()
    return True
