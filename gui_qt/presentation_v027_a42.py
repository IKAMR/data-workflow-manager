"""A42: stable Basic batch geometry, visible splitter grips, history resolution.

All changes are read-only view decoration; no runner, Work or history edits.
Qt is imported only when installing in a real window.
"""
from __future__ import annotations

from app.history_status_v027_a42 import classify_history, history_label


def grip_palette(dark: bool):
    """High contrast against light and dark editor/dock backgrounds."""
    if dark:
        return ('#394657', '#98ACC2', '#DCE9F5', '#567D9E')
    return ('#D4DDE6', '#8B9EAF', '#435E75', '#9BC3E5')



def dock_separator_css(dark: bool):
    """QMainWindow dock borders are not QSplitter handles."""
    bg, line, dot, hover = grip_palette(dark)
    return (
        'QMainWindow::separator {'
        f' background-color: {bg}; border: 1px solid {line};'
        ' width: 8px; height: 8px; }'
        'QMainWindow::separator:hover {'
        f' background-color: {hover}; border: 1px solid {dot}; }}'
    )


def _style_dock_separators(window):
    from PySide6.QtGui import QPalette
    dark = window.palette().color(QPalette.ColorRole.Window).lightness() < 128
    css = dock_separator_css(dark)
    if getattr(window, '_a42_dock_css', None) == css:
        return
    if not hasattr(window, '_a42_base_window_style'):
        window._a42_base_window_style = window.styleSheet()
    window._a42_dock_css = css
    window.setStyleSheet(window._a42_base_window_style + '\n' + css)


def _find_widget_layout(layout, widget):
    """Locate the direct QLayout that currently contains a widget."""
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item.widget() is widget:
            return layout, i
        sub = item.layout()
        if sub is not None:
            found = _find_widget_layout(sub, widget)
            if found is not None:
                return found
    return None


def _install_batch_slot(window):
    """Put old batch widget in a hidden parent; a late show() cannot shift UI."""
    from PySide6.QtWidgets import QWidget, QHBoxLayout, QFrame
    button = getattr(window, 'v025_a3_basic_button', None)
    if button is None or getattr(window, '_a42_batch_slot', None) is not None:
        return
    group = getattr(window, '_a2_step_groups', {}).get('run')
    outer = group.layout() if group is not None else None
    found = _find_widget_layout(outer, button) if outer is not None else None
    if found is None:
        return
    layout, index = found
    layout.removeWidget(button)
    slot = QWidget(group)
    slot.setObjectName('a42_basic_batch_slot')
    contents = QHBoxLayout(slot)
    contents.setContentsMargins(0, 0, 0, 0)
    contents.setSpacing(0)
    contents.addWidget(button)
    layout.insertWidget(index, slot)
    window._a42_batch_slot = slot
    _update_batch_slot(window)


def _update_batch_slot(window):
    slot = getattr(window, '_a42_batch_slot', None)
    if slot is None:
        return
    try:
        count = len(window.api.workspace().jobs)
    except (AttributeError, ValueError, RuntimeError):
        return
    # Important: older callbacks may show the CHILD button. They cannot make
    # its hidden parent take space, even briefly, during a 500-ms UI tick.
    wanted = count > 1
    if slot.isHidden() == wanted:
        slot.setVisible(wanted)


def history_recovered_color(dark: bool) -> str:
    """Muted orange for resolved historical errors, not active-error red."""
    return '#F2BE72' if dark else '#985900'


def _decorate_history(tree):
    if tree is None or not hasattr(tree, 'topLevelItemCount'):
        return
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QBrush, QFont, QPalette
    role = int(Qt.ItemDataRole.UserRole) + 242
    rows = []
    items = []
    for index in range(tree.topLevelItemCount()):
        item = tree.topLevelItem(index)
        if item is None:
            continue
        original = item.data(3, role)
        if original is None:
            original = item.text(3)
            item.setData(3, role, original)
        rows.append((item.text(1), str(original)))
        items.append((item, str(original)))
    # The operator may have sorted the table by another column. Determine
    # recovery from actual timestamps, never the current visual row order.
    order = sorted(range(len(items)),
                   key=lambda i: (items[i][0].text(0), -i), reverse=True)
    sorted_tones = classify_history([rows[i] for i in order])
    tones = ['normal'] * len(items)
    for index, state in zip(order, sorted_tones):
        tones[index] = state
    dark = tree.palette().color(QPalette.ColorRole.Base).lightness() < 128
    recovered_color = history_recovered_color(dark)
    active_error_color = '#FF9AA6' if dark else '#A11B25'
    for (item, original), tone in zip(items, tones):
        wanted = history_label(original, tone)
        if item.text(3) != wanted:
            item.setText(3, wanted)
        if tone == 'recovered':
            tip = ('Historisk avvik/feil. En nyere kjøring av samme deljobb '
                   'er teknisk gjennomført. Opprinnelig resultat er bevart.')
            color = recovered_color
        elif tone == 'unresolved':
            tip = ('Ingen nyere teknisk gjennomført kjøring av samme deljobb '
                   'er funnet i denne historikken.')
            color = active_error_color
        else:
            tip, color = '', None
        if item.toolTip(3) != tip:
            item.setToolTip(3, tip)
        if color is not None:
            brush = QBrush(QColor(color))
            for col in (1, 3):
                if item.foreground(col) != brush:
                    item.setForeground(col, brush)
        # Do not erase the original severity or change saved log records.


def _paint_splitter_grip(handle, hovered=False):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPainter, QPen, QPalette
    dark = handle.palette().color(QPalette.ColorRole.Window).lightness() < 128
    bg, line, dot, hover = grip_palette(dark)
    painter = QPainter(handle)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.fillRect(handle.rect(), QColor(hover if hovered else bg))
    pen = QPen(QColor(line))
    pen.setWidth(1)
    painter.setPen(pen)
    vertical = handle.orientation() == Qt.Orientation.Vertical
    if vertical:
        y = handle.height() // 2
        painter.drawLine(0, y, handle.width(), y)
    else:
        x = handle.width() // 2
        painter.drawLine(x, 0, x, handle.height())
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(dot))
    if vertical:
        x = handle.width() // 2
        for offset in (-9, -3, 3, 9):
            painter.drawEllipse(x + offset - 1, y - 1, 3, 3)
    else:
        y = handle.height() // 2
        for offset in (-9, -3, 3, 9):
            painter.drawEllipse(x - 1, y + offset - 1, 3, 3)
    painter.end()


def _install_splitter_visibility(window):
    from PySide6.QtWidgets import QApplication, QSplitter, QSplitterHandle, QWidget
    from PySide6.QtCore import QObject, QEvent, Qt, QCoreApplication
    from .window_layout_v030_a17 import qt_valid
    app = QApplication.instance()
    if app is None:
        return
    if getattr(app, '_a42_splitter_filter', None) is not None:
        return

    class Grips(QObject):
        def __init__(self, application):
            super().__init__(application)
            self.handles = set()
            self.hovered = set()
            self.stopped = False
            self.busy = False
            application.aboutToQuit.connect(self.dispose)

        def dispose(self):
            if self.stopped:
                return
            self.stopped = True
            if qt_valid(app):
                app.removeEventFilter(self)
            self.handles.clear()
            self.hovered.clear()

        def register(self, root):
            # Called on showing a new popup. No timers, no filesystem reads.
            if self.stopped or not qt_valid(root):
                return
            self.handles = {h for h in self.handles if qt_valid(h)}
            self.hovered.intersection_update(self.handles)
            found = []
            if isinstance(root, QSplitter):
                found.append(root)
            if isinstance(root, QWidget):
                found.extend(root.findChildren(QSplitter))
            for splitter in found:
                if not qt_valid(splitter):
                    continue
                if splitter.handleWidth() < 8:
                    splitter.setHandleWidth(8)
                for i in range(1, splitter.count()):
                    handle = splitter.handle(i)
                    if not qt_valid(handle) or handle in self.handles:
                        continue
                    self.handles.add(handle)
                    handle.setMouseTracking(True)
                    handle.setCursor(Qt.CursorShape.SplitVCursor if
                                     splitter.orientation() == Qt.Orientation.Vertical
                                     else Qt.CursorShape.SplitHCursor)
                    handle.update()

        def eventFilter(self, watched, event):
            if (self.stopped or self.busy or QCoreApplication.closingDown()
                    or not qt_valid(watched) or not qt_valid(event)):
                return False
            kind = event.type()
            if kind not in (QEvent.Type.Paint, QEvent.Type.Enter, QEvent.Type.Leave,
                            QEvent.Type.Show, QEvent.Type.PaletteChange):
                return False
            self.busy = True
            try:
                if watched in self.handles:
                    if kind == QEvent.Type.Paint:
                        _paint_splitter_grip(watched, watched in self.hovered)
                        return True
                    if kind in (QEvent.Type.Enter, QEvent.Type.Leave):
                        if kind == QEvent.Type.Enter:
                            self.hovered.add(watched)
                        else:
                            self.hovered.discard(watched)
                        watched.update()
                elif kind == QEvent.Type.Show and isinstance(watched, QWidget):
                    self.register(watched)
                elif kind == QEvent.Type.PaletteChange and watched is window and qt_valid(window):
                    _style_dock_separators(window)
                    for handle in tuple(self.handles):
                        if qt_valid(handle):
                            handle.update()
                return False
            finally:
                self.busy = False

    painter = Grips(app)
    app._a42_splitter_filter = painter
    app.installEventFilter(painter)
    # Main/docked and already open standalone windows.
    painter.busy = True
    try:
        for widget in app.topLevelWidgets():
            painter.register(widget)
    finally:
        painter.busy = False


def _refresh_presentation(window):
    _update_batch_slot(window)
    _decorate_history(getattr(window, 'run_history_tree', None))
    viewer = getattr(window, '_detached_run_window', None)
    if viewer is not None:
        _decorate_history(getattr(viewer, 'history_tree', None))


def install_presentation_a42(window):
    """Attach to existing status tick, without another timer or runner hook."""
    if getattr(window, '_a42_ready', False):
        return
    if not (hasattr(window, '_basic_timer') and
            hasattr(window, '_a2_step_groups')):
        return  # startup doubles
    window._a42_ready = True
    _install_batch_slot(window)
    _install_splitter_visibility(window)
    _style_dock_separators(window)
    timer = window._basic_timer
    if hasattr(timer, 'timeout'):
        timer.timeout.connect(lambda: _refresh_presentation(window))
    _refresh_presentation(window)


def extend_presentation_a42(base):
    """Install for the actual GUI only, preserving headless startup doubles."""
    if getattr(base, '_a42_presentation', False):
        return base
    if not getattr(base, '_a40_status_emphasis', False):
        return base

    class DwmMainWindowV42(base):
        _a42_presentation = True

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            install_presentation_a42(self)

    return DwmMainWindowV42
