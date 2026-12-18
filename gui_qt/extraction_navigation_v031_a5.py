"""a5-r05: persistent, responsive Simple step 5; Advanced actions unchanged."""
from . import navigation_v027_a45 as nav


def neighbor(step, direction):
    steps = ('source', 'work', 'run', 'overview', 'extraction')
    if step not in steps or direction not in (-1, 1):
        return None
    i = steps.index(step) + direction
    return steps[i] if 0 <= i < len(steps) else None


def compact_control_top(step, *, basic, visible, maximized, requested=False, busy=False, has_jobs=True):
    """Review surfaces use one top row; registration/run never do."""
    return bool(basic and visible and has_jobs and not busy and
                ((step=='overview' and maximized) or
                 (step in ('extraction','review','combined') and requested)))


class CompactControlTop:
    """Temporarily move the real job controls into the existing fixed toolbar.

    No mirror model, signal reconnection or change of save semantics.
    """
    def __init__(self, window):
        self.window=window
        self.saved=None
        self.group=getattr(window,'v022_selector_group',None)
        self.home=getattr(window,'v020_home_button',None)
        self.caption=getattr(window,'v022_selector_caption',None)
        self.combo=getattr(window,'v022_job_selector',None)
        self.save=getattr(window,'v022_save_job_button',None)
        group_layout=self.group.layout() if self.group is not None else None
        item=group_layout.itemAt(0) if group_layout is not None else None
        self.row=item.layout() if item is not None else None
        self.toolbar_row=self.home.parentWidget().layout() if self.home is not None else None
        self.available=bool(self.row is not None and self.toolbar_row is not None and
                            all(w is not None and self.row.indexOf(w)>=0 for w in (self.caption,self.combo,self.save)))
        self.original_refresh=getattr(window,'_v022_refresh_selector',None)
        if self.available and callable(self.original_refresh):
            def refresh(*args,**kwargs):
                result=self.original_refresh(*args,**kwargs)
                if self.saved is not None:self.refresh()
                return result
            window._v022_refresh_selector=refresh

    def set_active(self,active):
        if not self.available:return
        if active and self.saved is None:
            hidden=[getattr(self.window,name,None) for name in
                    ('v020_home_button','a52_insight_button','v020_profile_label','v020_section_label')]
            hidden=[(w,w.isHidden()) for w in hidden if w is not None]
            moved=[(self.row.indexOf(w),self.row.stretch(self.row.indexOf(w)),w,w.isHidden())
                   for w in (self.caption,self.combo,self.save)]
            self.saved=(moved,hidden,self.caption.text(),self.combo.maximumWidth(),
                        self.combo.toolTip(),self.save.text(),self.group.isHidden())
            for i,(_,_,w,_) in enumerate(moved):
                self.row.removeWidget(w)
                self.toolbar_row.insertWidget(i,w,1 if w is self.combo else 0)
            self.caption.setText('Uttrekk i denne kontrollen:')
            self.combo.setMaximumWidth(900)
            for w,_ in hidden:w.hide()
        elif not active and self.saved is not None:
            moved,hidden,caption,maximum,tip,save_text,group_hidden=self.saved
            self.saved=None
            for _,_,w,_ in moved:self.toolbar_row.removeWidget(w)
            for i,stretch,w,was_hidden in sorted(moved):
                self.row.insertWidget(i,w,stretch)
                w.setVisible(not was_hidden)
            self.caption.setText(caption);self.combo.setMaximumWidth(maximum)
            self.combo.setToolTip(tip);self.save.setText(save_text)
            self.group.setVisible(not group_hidden)
            for w,was_hidden in hidden:w.setVisible(not was_hidden)
            if callable(self.original_refresh):self.original_refresh(force=True)
        if self.saved is not None:self.refresh()

    def refresh(self):
        if self.saved is None:return
        # The normal selector refresh still owns item data, current selection,
        # registration and save status. Only presentation is changed.
        self.group.hide()
        self.caption.show();self.combo.show()
        for w,_ in self.saved[1]:w.hide()
        try:
            unsaved=not bool(self.window.api.workspace().job_list_path)
        except (AttributeError,RuntimeError):unsaved=True
        failed=bool(getattr(self.window,'_v022_save_failed',False))
        self.save.setText('Lagre på nytt' if failed else self.saved[5])
        self.save.setVisible(unsaved or failed)
        status=getattr(self.window,'v022_registration_status',None)
        storage=getattr(self.window,'v022_joblist_status',None)
        self.combo.setToolTip('\n'.join(x for x in (self.combo.currentText(),
            status.text() if status is not None else '',
            storage.text() if storage is not None else '') if x))



class ExtractionWindowMemory:
    """Step 5 is anchored to the current ordinary main geometry, not Qt history."""
    key = 'extraction'

    def __init__(self, window):
        self.window = window
        self.ordinary = None

    def capture(self):
        from .window_layout_v030_a17 import capture_guided_geometry
        return capture_guided_geometry(self.window)

    def enter(self, ordinary=None):
        if self.ordinary is not None:return
        w=self.window
        controller=getattr(w,'_a14_window_positions',None)
        if controller is not None and ordinary is None:controller._save_main()
        self.ordinary=ordinary if ordinary is not None else self.capture()
        if self.ordinary is None:return
        w._a5_extraction_geometry_active=True
        from .window_layout_v030_a17 import open_guided_geometry
        open_guided_geometry(w,w,self.key,anchor=self.ordinary,wanted=(1600,900),
                             prefs=getattr(w,'config',None))

    def leave(self, extraction=None):
        if self.ordinary is None:return
        w=self.window
        from .window_layout_v030_a17 import remember_guided_size,restore_guided_geometry
        try:
            if not w.isMinimized():
                remember_guided_size(w,self.key,getattr(w,'config',None),state=extraction)
            restore_guided_geometry(w,self.ordinary)
        finally:
            self.ordinary=None
            w._a5_extraction_geometry_active=False


def install_basic_home(window, overview, entry, open_home, launch, *, context=None, route=None, review=None, combined=None):
    from PySide6.QtWidgets import QPushButton, QToolButton, QMenu, QScrollArea
    from PySide6.QtCore import Qt, QObject, QEvent, QTimer
    from .extraction_home_v031_a5 import ExtractionHomePanel
    buttons = getattr(window, '_a2_step_buttons', {})
    groups = getattr(window, '_a2_step_groups', {})
    navigation = getattr(window, '_a2_navigation', None)
    panel=None;home=None;more=None
    if navigation is not None and 'overview' in buttons and overview.parentWidget().layout():
        parent=overview.parentWidget();layout=parent.layout()
        panel=ExtractionHomePanel(parent)
        panel.review_prefs=getattr(window,'config',None)
        panel.setObjectName('v031_a5_step_extraction')
        layout.insertWidget(layout.indexOf(overview)+1,panel,1)
        groups['extraction']=panel
        window._a5_extraction_panel=panel
        step=QPushButton('5. Uttrekksoversikt',parent)
        step.setCheckable(True);step.setMinimumHeight(40)
        step.setStyleSheet(buttons['overview'].styleSheet())
        navigation.insertWidget(4,step,1);buttons['extraction']=step
        def guided_neighbor(current,direction):
            if review is not None and current=='extraction' and direction==1:return 'review'
            return neighbor(current,direction)
        window._a3_neighbor_step=guided_neighbor
        if review is not None:
            review_step=QPushButton('6. Faglig gjennomgang',parent)
            review_step.setMinimumHeight(40)
            review_step.setToolTip('Start faglig gjennomgang på Arkiv for hele uttrekket.')
            panel.resume_review.show()
            panel.resumeReviewRequested.connect(lambda:window._a2_set_step('review_resume'))
            navigation.insertWidget(5,review_step,1)
            review_step.clicked.connect(lambda _=False:window._a2_set_step('review'))
            window._a6_review_step=review_step
        if combined is not None:
            combined_step=QPushButton('7. Samlet faglig vurdering',parent)
            combined_step.setMinimumHeight(40)
            navigation.insertWidget(6,combined_step,1)
            combined_step.clicked.connect(lambda _=False:window._a2_set_step('combined'))
            window._a16_combined_step=combined_step
        step.clicked.connect(lambda _checked=False:window._a2_set_step('extraction'))
        panel.hide()
        if route is not None:
            def dispatch(key,part):
                if panel.active and panel.binding is not None and not closing[0]:
                    if panel.model is not None:panel.model.pop('review_ks_snapshot',None)
                    try:
                        result=route(panel.binding,key,part,panel.model)
                        if key=='review_records' and panel.model is not None:
                            from app.extraction_review_v031_a36 import ks_summary
                            snapshot=ks_summary(panel.model,result)
                            if snapshot is not None:panel.model['review_ks_snapshot']=snapshot
                    finally:
                        panel.update_resume();panel.refresh_assessments()
            panel.routeRequested.connect(dispatch)
        # Restore normal width constraints outside step 5. On large displays
        # expand the content and reclaim the original horizontal spacers.
        outer=parent.parentWidget().layout() if parent.parentWidget() else None
        saved_geometry=[None]
        memory=ExtractionWindowMemory(window)
        window._a5_extraction_window_memory=memory
        panel.close_button.show()
        panel.closeRequested.connect(lambda:window._a2_set_step('overview'))
        closing=[False]
        def wide(active):
            if active and saved_geometry[0] is None:
                stretches=tuple(outer.stretch(i) for i in range(outer.count())) if outer and hasattr(outer,'stretch') else ()
                saved_geometry[0]=(parent.maximumWidth(),stretches,tuple(layout.stretch(i) for i in range(layout.count())))
                parent.setMaximumWidth(16777215)
                if stretches:
                    for i in range(outer.count()):outer.setStretch(i,int(i==outer.indexOf(parent)))
                for i in range(layout.count()):layout.setStretch(i,int(i==layout.indexOf(panel)))
                basic=getattr(window,'_basic_page',None)
                area=basic.findChild(QScrollArea) if basic is not None else None
                if area is not None:
                    area.verticalScrollBar().setValue(0);area.horizontalScrollBar().setValue(0)
            elif not active and saved_geometry[0] is not None:
                maximum,stretches,inner=saved_geometry[0];saved_geometry[0]=None
                parent.setMaximumWidth(maximum)
                for i,s in enumerate(stretches):outer.setStretch(i,s)
                for i,s in enumerate(inner):layout.setStretch(i,s)
        compact_saved={}
        top=CompactControlTop(window)
        window._a34_compact_top=top
        def compact_header(active):
            if active and not compact_saved:
                def descend(item):
                    if item is None:return
                    if item.widget() is not None:yield item.widget()
                    elif item.layout() is not None:
                        child=item.layout()
                        for i in range(child.count()):yield from descend(child.itemAt(i))
                first=layout.itemAt(0)
                header_widgets=list(descend(first)) if first and first.layout() is not None and first.layout() is not navigation else []
                widgets={}
                for widget in header_widgets:
                    if widget is panel or widget in widgets:continue
                    widgets[widget]=widget.isHidden()
                    widget.hide()
                nav_sizes={}
                for i in range(navigation.count()):
                    widget=navigation.itemAt(i).widget()
                    if widget is None:continue
                    nav_sizes[widget]=widget.minimumHeight()
                    widget.setMinimumHeight(max(24,widget.fontMetrics().height()+8))
                compact_saved.update(widgets=widgets,nav=nav_sizes,spacing=layout.spacing())
                layout.setSpacing(4)
            elif not active and compact_saved:
                for widget,hidden in compact_saved['widgets'].items():widget.setVisible(not hidden)
                for widget,minimum in compact_saved['nav'].items():widget.setMinimumHeight(minimum)
                layout.setSpacing(compact_saved['spacing']);compact_saved.clear()
            if active:
                for widget in compact_saved['widgets']:widget.hide()
            top.set_active(active)
        seen=[False,False]  # active step 5, maximized
        def refresh_header():
            key=getattr(window,'_a2_current_step','')
            basic=bool(getattr(window,'_basic_active',False))
            page=getattr(window,'_basic_page',None)
            visible=bool(window.isVisible() and page is not None and page.isVisibleTo(window))
            maximized=window.isMaximized()
            step5=basic and visible and key=='extraction' and panel.isVisibleTo(window)
            # Entering maximized, or maximizing while in step 5, selects MAX.
            # Explicit MIN remains available for the rest of the visit.
            auto_max=step5 and maximized and (not seen[0] or not seen[1])
            seen[:]=[step5,maximized]
            if auto_max and not panel.compact_button.isChecked():
                panel.compact_button.setChecked(True)
            try:has_jobs=bool(window.api.workspace().jobs) and not getattr(window,'_v022_draft',False)
            except (AttributeError,RuntimeError):has_jobs=False
            active=compact_control_top(key,basic=basic,visible=visible,maximized=maximized,
                requested=panel.compact_button.isChecked(),busy=nav.busy(window) or getattr(window,'_basic_starting',False),
                has_jobs=has_jobs)
            compact_header(active)
        panel.compactRequested.connect(lambda *_:refresh_header())
        def ensure_panel(ordinary=None, extraction=None):
            active=(not closing[0] and getattr(window,'_basic_active',False)
                    and getattr(window,'_a2_current_step','')=='extraction'
                    and panel.isVisibleTo(window))
            # A top-level hide/minimize is not navigation away from step 5.
            # Wait for the native window to be displayed before first entry.
            if not window.isVisible() and memory.ordinary is None:
                active=False
            if active != (memory.ordinary is not None):
                window._a5_extraction_geometry_transition=True
                try:
                    wide(active)
                    if active:
                        memory.enter(ordinary)
                    else:
                        memory.leave(extraction)
                        # Leaving through Startside or Advanced also leaves
                        # the extraction step, so opening Control returns to 4.
                        if getattr(window,'_a2_current_step','')=='extraction':
                            old_set('overview')
                finally:
                    QTimer.singleShot(0,lambda:setattr(window,'_a5_extraction_geometry_transition',False))
            else:
                wide(active)
            refresh_header()
            if not active:
                if panel.active:panel.set_active(False)
                return
            if nav.busy(window) or getattr(window,'_basic_starting',False):
                panel.set_active(False)
                panel.set_context(None,error='Avslutt aktiv kjøring før uttrekksoversikten leses.')
                return
            try:
                binding,profile=context()
                panel.set_context(binding,profile)
            except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
                panel.set_context(None,error=str(exc))
            panel.set_active(True)
        old_set=window._a2_set_step
        def set_step(key):
            current=getattr(window,'_a2_current_step','')
            if key=='combined' and combined is not None:
                if nav.busy(window):return nav.info(window,'Avslutt aktiv kjøring først.')
                if current!='extraction':set_step('extraction')
                try:return combined(model=panel.model,binding=panel.binding)
                finally:
                    panel.update_resume();panel.refresh_assessments()
            if key in ('review','review_resume') and review is not None:
                # A dedicated modal pins the job; the underlying step 5
                # remains in place and has no empty return page.
                if nav.busy(window):
                    return nav.info(window,'Avslutt aktiv kjøring først.')
                if current!='extraction':
                    set_step('extraction')
                try:return review('structure') if key=='review' else review()
                finally:
                    panel.update_resume();panel.refresh_assessments()
            changing=(current!=key and 'extraction' in (current,key))
            ordinary=extraction=None
            if changing:
                if key=='extraction' and memory.ordinary is None:
                    mode_controller=getattr(window,'_a57_mode_geometry',None)
                    if mode_controller is not None:mode_controller.save()
                window._a5_extraction_geometry_transition=True
                if key=='extraction' and memory.ordinary is None and window.isVisible():
                    controller=getattr(window,'_a14_window_positions',None)
                    if controller is not None:controller._save_main()
                    ordinary=memory.capture()
                elif memory.ordinary is not None and not window.isMinimized():
                    extraction=memory.capture()
            try:
                result=old_set(key)
                ensure_panel(ordinary,extraction)
                return result
            finally:
                if changing:
                    QTimer.singleShot(0,lambda:setattr(window,'_a5_extraction_geometry_transition',False))
        window._a2_set_step=set_step
        # The real application has an inner mode/tab stack and an outer
        # production Startside stack. Observe both, synchronously, not just
        # the 500-ms status timer; navigation via Startside must restore size.
        for stack in (getattr(window,'pages',None),
                      getattr(window,'centralWidget',lambda:None)()):
            signal=getattr(stack,'currentChanged',None)
            if signal is not None:
                signal.connect(lambda *_:ensure_panel())

        class Lifecycle(QObject):
            def eventFilter(self,obj,event):
                if event.type()==QEvent.Type.Close:
                    if panel.worker is not None:
                        closing[0]=True;panel.set_active(False)
                        panel.status.setText('Avventer avslutning av innlasting …')
                        event.ignore()
                        return True
                    closing[0]=False
                    # A real application close must persist ordinary geometry,
                    # never the temporary extraction size. If the subsequent
                    # normal save confirmation is cancelled, remain in step 4.
                    if memory.ordinary is not None:
                        window._a2_set_step('overview')
                    compact_header(False)
                elif event.type() in (QEvent.Type.WindowStateChange,QEvent.Type.Show):
                    QTimer.singleShot(0,refresh_header)
                return False
        lifecycle=Lifecycle(window);window.installEventFilter(lifecycle)
        window._a5_extraction_lifecycle=lifecycle
        def resume_close():
            if closing[0]:
                QTimer.singleShot(0,window.close)
        panel.idle.connect(resume_close)
        # A close accepted outside the main-window close event must still
        # never destroy a running QThread, e.g. QApplication.quit().
        from PySide6.QtWidgets import QApplication
        QApplication.instance().aboutToQuit.connect(panel.shutdown)

    else:
        # Historical/synthetic hosts with no real step navigation.
        home=QPushButton('Åpne uttrekksoversikt …',overview)
        home.setObjectName('v031_a5_extraction_home_basic')
        home.clicked.connect(open_home);overview.layout().addWidget(home)
        more=QToolButton(overview);more.setText('Spesialistvisninger …')
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu=QMenu(more)
        for name,key,_ in nav.WORKSPACES:
            if key!='runs':menu.addAction(name,lambda _checked=False,k=key:nav.open_workspace(window,k))
        menu.addAction('Faglig validering',launch)
        if hasattr(window,'_a3_open_qa'):
            menu.addAction('Funnvurdering',window._a3_open_qa)
        more.setMenu(menu);overview.layout().addWidget(more,0,Qt.AlignmentFlag.AlignLeft)

    for _,key,_ in nav.WORKSPACES:
        old=overview.findChild(QPushButton,'a45_workspace_'+key)
        if old is not None:old.hide()
    entry.hide()
    for attr in ('a11_basic_button','a3_basic_qa_button'):
        widget=getattr(window,attr,None)
        if widget is not None:widget.hide()
    source=getattr(window,'a11_source_button',None)
    run=groups.get('run')
    run_duplicates=[getattr(window,name,None) for name in ('basic_results_button','a12_ks_basic_button')]
    if run is not None:run_duplicates.append(run.findChild(QPushButton,'a45_run_classic'))
    def refresh():
        busy=nav.busy(window) or bool(getattr(window,'_basic_starting',False))
        if source is not None:source.setVisible(not busy)
        if panel is not None:
            for widget in run_duplicates:
                if widget is not None and not widget.isHidden():widget.hide()
            buttons['extraction'].setEnabled(not busy)
            if review is not None:review_step.setEnabled(not busy and bool(nav.selected(window)))
            if combined is not None:combined_step.setEnabled(not busy and bool(nav.selected(window)))
            ensure_panel()
        else:
            home.setEnabled(not busy and bool(nav.selected(window)))
            more.setEnabled(not busy and bool(nav.selected(window)))
    timer=getattr(window,'_basic_timer',None)
    if timer is not None:timer.timeout.connect(refresh)
    refresh()
    if panel is not None:window._a2_set_step(window._a2_current_step)
