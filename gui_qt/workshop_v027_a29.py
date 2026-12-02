"""A29 workshop fixes, applied only to the explicit existing KS dialog."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLayout, QVBoxLayout


def _find_row(layout, widget):
    for index in range(layout.count()):
        item = layout.itemAt(index)
        child = item.layout()
        if child is not None:
            if child.indexOf(widget) >= 0:
                return layout, index, child
            match = _find_row(child, widget)
            if match is not None:
                return match
    return None


def _separate_inclusion_row(first, second):
    """Keep the actual checkboxes/signals and give them independent room."""
    if first is None or second is None:
        return
    host = first.parentWidget()
    if host is None or host.layout() is None:
        return
    match = _find_row(host.layout(), first)
    if match is None:
        return
    parent_layout, index, row = match
    if not hasattr(parent_layout, 'insertLayout') or row.indexOf(second) < 0:
        return
    row.removeWidget(first)
    row.removeWidget(second)
    controls = QVBoxLayout()
    controls.setContentsMargins(0, 0, 0, 0)
    controls.setSpacing(2)
    controls.addWidget(first)
    controls.addWidget(second)
    parent_layout.insertLayout(index + 1, controls)
    first.show()
    second.show()


def _checkbox_contrast(dialog):
    palette = dialog.palette()
    fg = palette.color(QPalette.ColorRole.WindowText).name()
    bg = palette.color(QPalette.ColorRole.Base).name()
    # Explicit checked/unchecked indicators, independent of Windows native
    # dark-mode checkbox glitches and the app-wide QWidget background rule.
    for check in dialog.findChildren(QCheckBox):
        check.setStyleSheet(f'''QCheckBox {{ color: {fg}; background: transparent; spacing: 7px; }}
            QCheckBox::indicator {{ width: 16px; height: 16px; border: 2px solid {fg};
                                   border-radius: 3px; background: {bg}; }}
            QCheckBox::indicator:checked {{ background: #2878c8; border: 3px solid {fg}; }}
            QCheckBox::indicator:unchecked {{ background: {bg}; }}
            QCheckBox::indicator:disabled {{ border-color: #78818a; background: #78818a; }}''')


def improve_ks_dialog(dialog):
    if getattr(dialog, '_a29_workshop_layout', False):
        return dialog
    dialog._a29_workshop_layout = True
    dialog.setWindowFlag(Qt.WindowType.MSWindowsFixedSizeDialogHint, False)
    dialog.setWindowFlag(Qt.WindowType.WindowSystemMenuHint, True)
    dialog.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint, True)
    dialog.setMaximumSize(16777215, 16777215)
    dialog.setMinimumSize(720, 480)
    dialog.setSizeGripEnabled(True)
    dialog.layout().setSizeConstraint(QLayout.SizeConstraint.SetDefaultConstraint)
    dialog.tabs.tabBar().setUsesScrollButtons(True)
    for combo in dialog.findChildren(QComboBox):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(15)
    for prefix in ('', 'guided_'):
        _separate_inclusion_row(getattr(dialog, prefix + 'in_ks', None) if prefix else getattr(dialog, 'include_ks', None),
                                getattr(dialog, prefix + 'in_depot', None) if prefix else getattr(dialog, 'include_depot', None))
    _checkbox_contrast(dialog)
    # Exported HTML is a print-oriented light page. Pair the fixed dark HTML
    # text with a light preview canvas even in dark desktop themes. Do not
    # rewrite the report itself or apply a global Qt stylesheet.
    preview = dialog.preview_browser
    preview.setStyleSheet('QTextBrowser { background-color: #ffffff; color: #1a2c3b; '
                          'selection-background-color: #2869a5; selection-color: #ffffff; }')
    preview.document().setDefaultStyleSheet('body { background-color: #ffffff; color: #1a2c3b; } '
                                            'a { color: #15608f; }')
    return dialog
