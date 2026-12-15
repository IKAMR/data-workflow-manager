"""Correct main QMenu popups displaced by the global dialog position handler.

The old global position handler treats all top-level QWidget windows as dialogs.
A QMenu is also a top-level QWidget and must be anchored to its QMenuBar action.
We correct only main menu popups, not independent dialogs or submenu geometry.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, QEvent, QTimer, QPoint, QCoreApplication
from PySide6.QtWidgets import QMenu, QApplication
from .window_layout_v030_a17 import qt_valid


def menu_anchor(menu_bar, action, menu):
    """Screen coordinates of the corresponding main-menu action."""
    rect = menu_bar.actionGeometry(action)
    return menu_bar.mapToGlobal(QPoint(rect.left(), rect.bottom() + 1))


class MainMenuPlacementGuard(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.bar = window.menuBar()
        self._menus = {}
        self._stopped = False
        self._pending = set()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._restore_pending)
        QApplication.instance().aboutToQuit.connect(self.dispose)
        for action in self.bar.actions():
            menu = action.menu()
            if menu is not None:
                self._menus[menu] = action
                menu.installEventFilter(self)

    def dispose(self):
        if self._stopped:
            return
        self._stopped = True
        self._timer.stop()
        self._pending.clear()
        for menu in self._menus:
            if qt_valid(menu):
                menu.removeEventFilter(self)
        self._menus.clear()

    def eventFilter(self, watched, event):
        if self._stopped or QCoreApplication.closingDown() or not qt_valid(watched) or not qt_valid(event):
            return False
        if event.type() == QEvent.Type.Show and watched in self._menus:
            # The legacy application-wide handler may move menus on Show; defer
            # until the event has finished so the native menu ends at its anchor.
            self._pending.add(watched)
            self._timer.start(0)
        return False

    def _restore_pending(self):
        menus = tuple(self._pending)
        self._pending.clear()
        if not self._stopped:
            for menu in menus:
                self._restore(menu)

    def _restore(self, menu):
        if (self._stopped or not qt_valid(self.window) or not qt_valid(self.bar)
                or not qt_valid(menu) or not isinstance(menu, QMenu) or not menu.isVisible()):
            return
        action = self._menus.get(menu)
        if not qt_valid(action):
            return
        desired = menu_anchor(self.bar, action, menu)
        screen = self.window.screen()
        if screen is not None:
            area = screen.availableGeometry()
            desired.setX(max(area.left(), min(desired.x(), area.right() - menu.width() + 1)))
            desired.setY(max(area.top(), min(desired.y(), area.bottom() - menu.height() + 1)))
        menu.move(desired)


def install_main_menu_guard(window):
    existing = getattr(window, '_a7_main_menu_guard', None)
    if existing is None:
        window._a7_main_menu_guard = MainMenuPlacementGuard(window)
    return window._a7_main_menu_guard
