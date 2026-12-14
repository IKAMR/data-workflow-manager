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


def fit_table(table, context, *, flexible=0, compact=(), numeric=(), limits=None):
    from PySide6.QtCore import QEvent, QObject, QSettings, QSignalBlocker, QTimer, Qt
    from PySide6.QtWidgets import QHeaderView, QMenu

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

    class Fit(QObject):
        def __init__(self):
            super().__init__(table)
            self.manual = bool(previous)
            self.adjusting = False
            self.queued = False
            self.dead = False
            self.timer = QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.apply)
            for obj in (table, header, viewport):
                obj.destroyed.connect(self.dispose)
            with QSignalBlocker(header):
                header.setStretchLastSection(False)
                header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                header.setMinimumSectionSize(28)
                if previous:
                    for i,w in enumerate(previous): table.setColumnWidth(i,w)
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
            if event.type() in (QEvent.Type.Show, QEvent.Type.Resize):
                self.queue()
            return False

        def queue(self,*_):
            if self.alive() and not self.queued and not self.adjusting:
                self.queued = True
                self.timer.start(0)

        def changed(self,*_):
            if not self.alive() or self.adjusting or not table.isVisible():
                return
            self.manual = True
            settings.setValue(key,[table.columnWidth(i) for i in range(len(names))])

        def apply(self):
            self.queued = False
            if not self.alive() or self.adjusting: return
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
                    lo,hi=limits.get(c,(minimum, 220 if c in compact else 650))
                    size=minimum
                    for r in range(min(table.rowCount(), 200)):
                        item=table.item(r,c)
                        if item is not None:
                            size=max(size,fm.horizontalAdvance(item.text())+24)
                            if item.text() and not item.toolTip(): item.setToolTip(item.text())
                            if c in numeric:
                                item.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                    widths.append(max(minimum,lo,min(hi,size)))
                if not self.manual:
                    widths=distribute(widths,table.viewport().width()-2,flexible)
                    with QSignalBlocker(header):
                        for i,w in enumerate(widths):table.setColumnWidth(i,w)
            finally:
                del signal_blocker
                self.adjusting=False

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
