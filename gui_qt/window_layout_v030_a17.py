"""Screen-bounded first fit for DWM resource/index/history tables.

Compact data columns receive their measured width; one text column consumes
remaining viewport space. Users own subsequent adjustments. The preferences
are local, scoped by table schema, and never affect data or selection.
"""
from __future__ import annotations

import hashlib


def qt_valid(obj):
    if obj is None:
        return False
    try:
        from shiboken6 import isValid
    except ImportError:
        return True  # headless test doubles
    try:
        return isValid(obj)
    except TypeError:
        return True


def distribute(widths, available, flexible):
    values = [max(1, int(width)) for width in widths]
    if values and 0 <= flexible < len(values):
        values[flexible] += max(0, int(available) - sum(values))
    return values


def fit_window(dialog, key, *, width=1250, height=680):
    from PySide6.QtCore import QSettings, QByteArray
    from PySide6.QtWidgets import QApplication
    prefs = QSettings('IKAMR', 'DWM-Qt')
    key = 'a17/window/' + key
    saved = prefs.value(key)
    screen = dialog.parentWidget().screen() if dialog.parentWidget() else dialog.screen()
    screen = screen or QApplication.primaryScreen()
    if isinstance(saved, QByteArray) and dialog.restoreGeometry(saved):
        if any(s.availableGeometry().contains(dialog.frameGeometry())
               for s in QApplication.screens()):
            dialog.finished.connect(lambda *_: prefs.setValue(key, dialog.saveGeometry()) if qt_valid(dialog) else None)
            return
    if screen:
        area = screen.availableGeometry()
        dialog.resize(min(width, max(1, area.width() - 36)),
                      min(height, max(1, area.height() - 72)))
        dialog.move(area.center() - dialog.rect().center())
    else:
        dialog.resize(width, height)
    dialog.finished.connect(lambda *_: prefs.setValue(key, dialog.saveGeometry()) if qt_valid(dialog) else None)


def owned_position(anchor, area, frame_size):
    """Centre a modal's frame over its actual caller, bounded to that screen.

    All coordinates are Qt logical pixels; monitor origins may be negative.
    """
    x, y, w, h = anchor
    ax, ay, aw, ah = area
    fw, fh = frame_size
    left = x + (w - fw) // 2
    top = y + (h - fh) // 2
    return (max(ax, min(left, ax + max(0, aw - fw))),
            max(ay, min(top, ay + max(0, ah - fh))))


def exec_owned(dialog, *, key=None, width=None, height=None):
    """Modal ownership: remember size, never restore absolute coordinates.

    Opt-in for owned dialogs; existing nonmodal/independent window geometry
    remains unchanged. First use migrates only the legacy normal size.
    """
    from PySide6.QtCore import QByteArray, QSettings, QTimer, Qt
    from PySide6.QtWidgets import QApplication, QWidget

    parent = dialog.parentWidget()
    # Some DWM widgets expose window as an instance attribute. Call Qt directly.
    owner = QWidget.window(parent) if qt_valid(parent) else None
    prefs = QSettings('IKAMR', 'DWM-Qt') if key else None
    saved_key = 'a17/window/' + key + '/owned-size' if key else None
    dialog.adjustSize()
    wanted = (width or dialog.width(), height or dialog.height())
    if prefs is not None:
        try:
            saved = tuple(int(v) for v in prefs.value(saved_key, []))
        except (TypeError, ValueError):
            saved = ()
        if len(saved) == 2 and min(saved) > 0:
            wanted = saved
        else:
            legacy = prefs.value('a17/window/' + key)
            if isinstance(legacy, QByteArray) and dialog.restoreGeometry(legacy):
                normal = dialog.normalGeometry()
                if normal.isValid():
                    wanted = (normal.width(), normal.height())
        # A legacy maximized/minimized geometry is not an opening state.
        mask = (Qt.WindowState.WindowMaximized | Qt.WindowState.WindowMinimized
                | Qt.WindowState.WindowFullScreen)
        dialog.setWindowState(dialog.windowState() & ~mask)

    def place():
        screen = (owner.screen() if qt_valid(owner) else None) or dialog.screen() or QApplication.primaryScreen()
        if screen is None:
            dialog.resize(*wanted)
            return
        area = screen.availableGeometry()
        dialog.resize(min(wanted[0], max(1, area.width() - 36)),
                      min(wanted[1], max(1, area.height() - 72)))
        anchor = owner.frameGeometry() if qt_valid(owner) and owner.isVisible() else area
        frame = dialog.frameGeometry()
        dialog.move(*owned_position((anchor.x(), anchor.y(), anchor.width(), anchor.height()),
                                    (area.x(), area.y(), area.width(), area.height()),
                                    (frame.width(), frame.height())))

    place()
    focus = QTimer(dialog)
    focus.setSingleShot(True)

    def foreground():
        if qt_valid(dialog) and dialog.isVisible():
            # Native window decoration is only known after show.
            place()
            dialog.raise_()
            dialog.activateWindow()

    focus.timeout.connect(foreground)
    focus.start(0)
    try:
        return dialog.exec()
    finally:
        if qt_valid(focus):
            focus.stop()
        if prefs is not None and qt_valid(dialog) and not dialog.isMinimized() and not dialog.isFullScreen():
            normal = dialog.normalGeometry()
            if normal.isValid():
                prefs.setValue(saved_key, [normal.width(), normal.height()])
        if qt_valid(owner) and owner.isVisible():
            owner.raise_()
            owner.activateWindow()


def fit_table(table, context, *, flexible=0, compact=(), numeric=(), limits=None, exact_numeric=False, user_drag_only=False, responsive=False):
    from PySide6.QtCore import QEvent, QObject, QSettings, QSignalBlocker, QTimer, Qt
    from PySide6.QtWidgets import QApplication, QHeaderView, QMenu

    old = getattr(table, "_a17_fit", None)
    if qt_valid(old):
        old.dispose()
        old.deleteLater()
    header = table.horizontalHeader()
    viewport = table.viewport()
    names = tuple(table.horizontalHeaderItem(i).text() for i in range(table.columnCount()))
    settings = QSettings('IKAMR', 'DWM-Qt')
    key = 'a17/columns/' + hashlib.sha256(repr((context, names)).encode()).hexdigest()[:24]
    raw = settings.value(key, [])
    try:
        previous = [int(x) for x in raw]
        if len(previous) != len(names) or any(x < 28 or x > 4000 for x in previous):
            previous = []
    except (ValueError, TypeError):
        previous = []
    limits = limits or {}
    actual_drag_only = user_drag_only or responsive

    class Fit(QObject):
        def __init__(self):
            super().__init__(table)
            self.manual = bool(previous)
            self.fitted = bool(previous)
            self.widths = list(previous) if previous else [max(28,table.columnWidth(i)) for i in range(len(names))]
            self.adjusting = False
            self.queued = False
            self.dead = False
            self.dragging = False
            self.timer = QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.apply)
            for obj in (table, header, viewport):
                obj.destroyed.connect(self.dispose)
            if user_drag_only:
                # Native Qt auto sizing remains active until a deliberate
                # divider drag; no dependence on an early viewport geometry.
                header.setStretchLastSection(False)
                header.setMinimumSectionSize(28)
                header.setResizeContentsPrecision(200)
                header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive if previous else QHeaderView.ResizeMode.ResizeToContents)
                if previous:
                    for i,w in enumerate(previous):header.resizeSection(i,w)
                header.viewport().installEventFilter(self)
            else:
                with QSignalBlocker(header):
                    header.setStretchLastSection(False)
                    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                    header.setMinimumSectionSize(28)
                    if previous:
                        for i,w in enumerate(previous): table.setColumnWidth(i,w)
            if responsive and not user_drag_only:header.viewport().installEventFilter(self)
            header.sectionResized.connect(self.changed)
            viewport.installEventFilter(self)
            table.installEventFilter(self)
            table.model().dataChanged.connect(self.queue)
            table.model().rowsInserted.connect(self.queue)
            table.model().modelReset.connect(self.queue)
            header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            header.customContextMenuRequested.connect(self.menu)
            self.queue()

        def alive(self):
            return (not self.dead and qt_valid(self) and qt_valid(table)
                    and qt_valid(header) and qt_valid(viewport)
                    and table.horizontalHeader() is header)

        def dispose(self, *_):
            self.dead = True
            self.queued = False
            if qt_valid(self.timer):
                self.timer.stop()

        def eventFilter(self, obj,event):
            if actual_drag_only and self.alive() and obj is header.viewport():
                if event.type() in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonDblClick) and event.button()==Qt.MouseButton.LeftButton:
                    x=round(event.position().x())
                    near=any(abs(x-(header.sectionViewportPosition(i)+header.sectionSize(i)))<=6
                             for i in range(header.count()) if not header.isSectionHidden(i))
                    if near:
                        self.dragging=True
                        self.adjusting=True
                        try:
                            widths=[header.sectionSize(i) for i in range(header.count())]
                            header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                            for i,w in enumerate(widths):
                                if not header.isSectionHidden(i):header.resizeSection(i,w)
                        finally:self.adjusting=False
                elif event.type()==QEvent.Type.MouseButtonRelease and self.dragging:
                    self.dragging=False
                    if not self.manual:self.queue()
            if event.type() in (QEvent.Type.Show, QEvent.Type.Resize, QEvent.Type.FontChange):
                self.queue()
            return False

        def queue(self,*_):
            if self.alive() and not self.queued and not self.adjusting:
                self.queued = True
                self.timer.start(0)

        def changed(self,index,old,new):
            if not self.alive() or not self.fitted or self.adjusting or not table.isVisible() or header.isSectionHidden(index) or new<28:
                return
            # Opt-in for embedded guided tables: Qt also emits sectionResized
            # during initial show/layout. Only actual pointer resizing is manual.
            if actual_drag_only and not self.dragging:
                self.queue()
                return
            self.manual = True
            for i in range(len(names)):
                if not header.isSectionHidden(i) and table.columnWidth(i)>=28:
                    self.widths[i]=table.columnWidth(i)
            settings.setValue(key,self.widths)

        def apply(self):
            self.queued = False
            if not self.alive() or self.adjusting or self.dragging: return
            self.adjusting = True
            # QTableWidget.itemChanged can be a plan-edit handler; sizing
            # and tooltip updates must never trigger it.
            signal_blocker = QSignalBlocker(table)
            try:
                # Existing application-specific explanatory tooltips are kept.
                # Data pages are bounded; for long histories inspect only a
                # bounded sample for sizing, not the complete disk inventory.
                widths=[]
                fm=table.fontMetrics()
                for c,name in enumerate(names):
                    minimum = max(38, header.fontMetrics().horizontalAdvance(name) + 25)
                    lo,hi=limits.get(c,(minimum, 220 if c in compact and not any(word in name.casefold() for word in ('dato','tidspunkt')) else 650))
                    size=minimum
                    for r in range(table.rowCount() if exact_numeric and c in numeric else min(table.rowCount(), 200)):
                        item=table.item(r,c)
                        if item is not None:
                            size=max(size,fm.horizontalAdvance(item.text())+24)
                            if item.text() and not item.toolTip(): item.setToolTip(item.text())
                            if c in numeric:
                                item.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                    widths.append(max(minimum,lo,size if exact_numeric and c in numeric else min(hi,size)))
                if not self.manual:
                    visible=[i for i in range(len(names)) if not header.isSectionHidden(i)]
                    if flexible in visible:
                        widths[flexible]+=max(0,table.viewport().width()-2-sum(widths[i] for i in visible))
                    self.widths=widths
                    if user_drag_only:
                        # Native Qt content-fit stays active through show,
                        # model updates and theme/geometry recalculation.
                        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
                        header.resizeSections(QHeaderView.ResizeMode.ResizeToContents)
                        # Numeric values use the measured exact width.
                        for i in visible:
                            if i in numeric:
                                header.setSectionResizeMode(i,QHeaderView.ResizeMode.Fixed)
                                header.resizeSection(i,widths[i])
                        viewport.update()
                    else:
                        with QSignalBlocker(header):
                            for i in visible:table.setColumnWidth(i,widths[i])
            finally:
                del signal_blocker
                self.adjusting=False
                self.fitted=True

        def reset(self):
            if not self.alive(): return
            settings.remove(key)
            self.manual=False
            self.apply()

        def menu(self,pos):
            if not self.alive(): return
            menu=QMenu(header)
            reset=menu.addAction('Tilbakestill kolonnebredder')
            if menu.exec(header.mapToGlobal(pos)) is reset and self.alive():self.reset()

    fit = Fit()
    table._a17_fit = fit
    return fit


# Guided Basic workspaces reuse ModeGeometry and the existing local settings.
# They never restore an opaque Qt window-state blob from another monitor.
GUIDED_PREFIX = 'qt/v031_a29_guided/'
GUIDED_MARGINS = (12, 36, 12, 12)


def guided_rect(anchor, area, wanted, *, minimum=(100, 100),
                margins=GUIDED_MARGINS, remembered=None):
    """Client rectangle, in Qt logical pixels; preserve the owner's near edge.

    Default caps do not limit user resizing or a same-screen remembered size.
    Return None if even the actual layout minimum cannot fit the work area.
    """
    from .mode_geometry_v027_a57 import ModeGeometry, fit_normal
    ax, ay, aw, ah = area
    x, y, w, h = anchor
    left, top, right, bottom = margins
    if remembered is None:
        width = min(1600-left-right, max(w, wanted[0]))
        height = min(int(ah*.9)-top-bottom, max(h, wanted[1]))
        # A real minimum has priority over a preference, if it fits the screen.
        width = max(minimum[0], width)
        height = max(minimum[1], height)
    else:
        width, height = remembered
        width=max(minimum[0],width);height=max(minimum[1],height)
    width=min(width,aw-left-right);height=min(height,ah-top-bottom)
    if x+w/2 >= ax+aw/2:
        x=x+w-width
    state=ModeGeometry((x,y,width,height),'owner',(x-ax,y-ay))
    fitted=fit_normal(state,[('owner',area)],minimum=minimum,margins=margins)
    return fitted[1] if fitted else None


def _guided_settings():
    from PySide6.QtCore import QSettings
    return QSettings('IKAMR','DWM-Qt')


def _screen_key(screen, role):
    from .mode_geometry_v027_a57 import _rect
    # Resolution/DPI changes invalidate the remembered opening size; no
    # former laptop maximization or stale external-monitor rect is restored.
    signature=(screen.name(),_rect(screen.availableGeometry())[2:],
               round(screen.logicalDotsPerInch(),1),round(screen.devicePixelRatio(),2))
    return GUIDED_PREFIX+role+'/'+hashlib.sha256(repr(signature).encode()).hexdigest()[:24]


def _remembered_size(prefs, screen, role):
    from .working_surface_layout_v030_a3 import positive_sizes
    size=positive_sizes(prefs.value(_screen_key(screen,role),[]))
    return tuple(size) if size and min(size)>=100 else None


def capture_guided_geometry(window):
    from .mode_geometry_v027_a57 import ModeGeometry,_rect
    from PySide6.QtWidgets import QApplication
    screen=window.screen() or QApplication.primaryScreen()
    if screen is None:return None
    rect=_rect(window.normalGeometry() if window.isMaximized() or window.isMinimized() else window.geometry())
    if min(rect[2:])<100:rect=_rect(window.geometry())
    area=_rect(screen.availableGeometry())
    return ModeGeometry(rect,screen.name(),(rect[0]-area[0],rect[1]-area[1]),window.isMaximized())


def _guided_minimum(window):
    window.ensurePolished()
    if window.layout() is not None:
        window.layout().invalidate();window.layout().activate()
    hint=window.minimumSizeHint()
    return max(100,window.minimumWidth(),hint.width()),max(100,window.minimumHeight(),hint.height())


def _guided_margins(window):
    from .mode_geometry_v027_a57 import _rect
    if not window.isVisible() or window.isMaximized() or window.isMinimized():
        return GUIDED_MARGINS
    x,y,w,h=_rect(window.geometry());fx,fy,fw,fh=_rect(window.frameGeometry())
    measured=tuple(max(0,n) for n in (x-fx,y-fy,fx+fw-x-w,fy+fh-y-h))
    return measured if any(measured) else GUIDED_MARGINS


def _apply_guided(window, target, *, maximized=False):
    from PySide6.QtCore import Qt
    from .mode_geometry_v027_a57 import _rect
    if target is None:return False
    state=window.windowState()
    normal=state & ~(Qt.WindowState.WindowMaximized|Qt.WindowState.WindowMinimized|Qt.WindowState.WindowFullScreen)
    if state!=normal:window.setWindowState(normal)
    if _rect(window.geometry())!=target:window.setGeometry(*target)
    if maximized:window.setWindowState(window.windowState()|Qt.WindowState.WindowMaximized)
    return True


def restore_guided_geometry(window, state):
    """Return to the actual pre-navigation normal rect/state, bounded anew."""
    from PySide6.QtWidgets import QApplication
    from .mode_geometry_v027_a57 import _rect,fit_normal
    if state is None:return False
    screen=window.screen()
    fitted=fit_normal(state,[(s.name(),_rect(s.availableGeometry())) for s in QApplication.screens()],
                      minimum=_guided_minimum(window),margins=_guided_margins(window),
                      preferred=screen.name() if screen else '')
    return _apply_guided(window,fitted[1] if fitted else None,maximized=state.maximized)


def remember_guided_size(window, role, prefs=None, *, state=None):
    from PySide6.QtWidgets import QApplication
    if window.isMinimized() or window.isFullScreen():return
    prefs=prefs if prefs is not None else _guided_settings()
    state=state or capture_guided_geometry(window)
    if state is None:return
    matches=[s for s in QApplication.screens() if s.name()==state.screen]
    screen=matches[0] if len(matches)==1 else window.screen()
    if screen is not None and min(state.rect[2:])>=100:
        key=_screen_key(screen,role)
        opening=getattr(window,'_a29_opening_sizes',{}).get(role)
        if opening!=(key,state.rect[2:]):
            prefs.setValue(key,list(state.rect[2:]))


def open_guided_geometry(window, owner, role, *, anchor=None, wanted=None,
                         prefs=None, scroll=False):
    """Fit on the *current* owner's screen; only a local opening size is reused."""
    from PySide6.QtWidgets import QApplication,QScrollArea,QVBoxLayout,QWidget,QFrame
    from .mode_geometry_v027_a57 import _rect,fit_normal
    prefs=prefs if prefs is not None else _guided_settings()
    screen=owner.screen() or QApplication.primaryScreen()
    if anchor is not None:
        matches=[s for s in QApplication.screens() if s.name()==anchor.screen]
        if len(matches)==1:screen=matches[0]
    if screen is None:return False
    area=_rect(screen.availableGeometry())
    margins=_guided_margins(window)
    if anchor is None:
        anchor_rect=_rect(owner.geometry())
    else:
        fit=fit_normal(anchor,[(screen.name(),area)],margins=margins)
        anchor_rect=fit[1] if fit else anchor.rect
    if wanted is None:wanted=(window.width(),window.height())
    remembered=_remembered_size(prefs,screen,role)
    # Determine the intended bounded area before checking the layout minimum.
    target=guided_rect(anchor_rect,area,wanted,margins=margins,remembered=remembered)
    minimum=_guided_minimum(window)
    # Step 6 has its own scrollable tab pages and an always-visible footer.
    # Wrapping its root once at opening persists after maximizing and hides
    # the top navigation or bottom actions. Retain the reserve elsewhere.
    if scroll and role != 'review' and window.layout() is not None and target is not None and (
            minimum[0]>target[2] or minimum[1]>target[3]):
        # Preserve the original widgets/signals; a scroll reserve makes the
        # existing controls reachable even on a small display or large font.
        content=QWidget(window)
        content.setLayout(window.layout())
        area_widget=QScrollArea(window);area_widget.setWidgetResizable(True)
        area_widget.setFrameShape(QFrame.Shape.NoFrame);area_widget.setWidget(content)
        outer=QVBoxLayout(window);outer.setContentsMargins(0,0,0,0);outer.addWidget(area_widget)
        window.setMinimumSize(min(650,target[2]),min(460,target[3]))
        minimum=_guided_minimum(window)
    target=guided_rect(anchor_rect,area,wanted,minimum=minimum,
                       margins=margins,remembered=remembered)
    if target is None:return False
    # Qt's native minimum can depend on the proposed width (word-wrapped
    # labels, adaptive review footer). Check the fully polished layout before
    # requesting a native rectangle, not just the declared minimumSize.
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QLayout
    for _ in range(3):
        acceptable=QLayout.closestAcceptableSize(window,QSize(target[2],target[3]))
        if acceptable.width()<=target[2] and acceptable.height()<=target[3]:break
        minimum=(max(minimum[0],acceptable.width()),max(minimum[1],acceptable.height()))
        target=guided_rect(anchor_rect,area,wanted,minimum=minimum,
                           margins=margins,remembered=remembered)
        if target is None:return False
    else:return False
    applied=_apply_guided(window,target)
    opening=getattr(window,'_a29_opening_sizes',{})
    opening[role]=(_screen_key(screen,role),target[2:])
    window._a29_opening_sizes=opening
    return applied


def exec_guided(dialog, role, *, owner=None, scroll=True):
    """Run the existing modal without moving or resizing its actual parent."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    modal=QApplication.activeModalWidget()
    declared=dialog.parentWidget()
    if owner is None:
        cursor=modal
        while cursor is not None and cursor is not declared:
            cursor=cursor.parentWidget()
        owner=modal if (declared is not None and cursor is declared and modal is not dialog and modal.isVisible()) else declared
    if owner is None:owner=dialog
    # Native ownership must follow the actual front-most originating dialog,
    # not the root main window. Never make a child globally always-on-top.
    if owner is not dialog and dialog.parentWidget() is not owner:
        dialog.setParent(owner, dialog.windowFlags())
    dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
    dialog.setSizeGripEnabled(True)
    geometry_role = role  # independently remember steps 6 and 7
    open_guided_geometry(dialog,owner,geometry_role,scroll=scroll)
    # Save while normalGeometry still describes the previous manually chosen
    # size; never persist native maximized state as a future opening default.
    dialog.finished.connect(lambda *_:remember_guided_size(dialog,geometry_role) if qt_valid(dialog) else None)
    from PySide6.QtCore import QTimer
    focus=QTimer(dialog);focus.setSingleShot(True)
    def foreground():
        if qt_valid(dialog) and dialog.isVisible():
            dialog.raise_();dialog.activateWindow()
    focus.timeout.connect(foreground);focus.start(0)
    # Window-modal protects the originating chain, without blocking detached
    # decision editors on another screen. Confirmations still use their owner.
    dialog.setWindowModality(Qt.WindowModality.WindowModal)
    try:return dialog.exec()
    finally:
        if owner is not dialog and qt_valid(owner) and owner.isVisible():
            owner.raise_();owner.activateWindow()
