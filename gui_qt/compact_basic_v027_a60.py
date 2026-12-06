"""Presentation-only compaction of the established Basic control workspace.

Keep the same buttons, checkboxes, read models, callbacks and existing status
heartbeat. Reflow on native layout/visibility changes, not a new polling loop.
The original scroll area stays available for unusually small windows, large
fonts and long diagnostic messages. No API, Work or job-list writes here.
"""
from __future__ import annotations


def column_count(width, minimums, choices=(4, 2, 1), gap=6):
    """Choose the widest arrangement that fits the actual widget minima."""
    minimums = tuple(max(0, int(value)) for value in minimums)
    gap = max(0, int(gap))
    for candidate in choices:
        count = max(1, min(candidate, len(minimums)))
        if count == 1:
            return 1
        widths = [max(minimums[i::count], default=0) for i in range(count)]
        if sum(widths) + max(0, count - 1) * gap <= width:
            return count
    return 1


def packed_indices(hidden, columns):
    """Visible buttons occupy consecutive cells; hidden originals remain in
    the layout so their established state controller can show them again.
    """
    order = sorted(range(len(hidden)), key=lambda i: (bool(hidden[i]), i))
    return tuple((i, position // columns, position % columns)
                 for position, i in enumerate(order))


def locate(layout, target, *, nested_widgets=False):
    if layout is None or target is None:
        return None
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item.widget() is target or item.layout() is target:
            return layout, i
        child = item.layout()
        if child is not None:
            match = locate(child, target, nested_widgets=nested_widgets)
            if match is not None:
                return match
        # Some active Basic controls live inside a QWidget-owned layout,
        # rather than in an immediate nested QHBoxLayout. Never require the
        # same parent structure as a synthetic smoke-test window.
        widget = item.widget()
        if nested_widgets and widget is not None:
            owned = getattr(widget, 'layout', lambda: None)()
            if owned is not None:
                match = locate(owned, target, nested_widgets=True)
                if match is not None:
                    return match
    return None


def _move(root, widget, destination):
    found = locate(root, widget, nested_widgets=True)
    if found is None:
        return False
    hidden = widget.isHidden()
    found[0].removeWidget(widget)
    destination.addWidget(widget)
    # Qt can implicitly show a widget on reparenting. Do not change the
    # original controller's explicit visibility (e.g. Start vs Stop).
    widget.setVisible(not hidden)
    return True


def _hide(root, widget):
    found = locate(root, widget)
    if found is not None:
        found[0].removeWidget(widget)
        widget.hide()


def _empty(layout):
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if item.widget() is not None:
            return False
        if item.layout() is not None and not _empty(item.layout()):
            return False
    return True


def _remove_empty_rows(layout, keep=()):
    """Only obsolete nested layout rows, never a QWidget or outer stretch."""
    for i in range(layout.count() - 1, -1, -1):
        child = layout.itemAt(i).layout()
        if child is not None and all(child is not x for x in keep) and _empty(child):
            layout.takeAt(i)
            child.deleteLater()


def _min_width(widget):
    return max(widget.minimumWidth(), widget.minimumSizeHint().width(), 0)


def _compact_layout(layout, margin=6, spacing=4):
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)


def _grid(root, widgets, host, index):
    from PySide6.QtWidgets import QGridLayout
    grid = QGridLayout()
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setSpacing(6)
    host.insertLayout(index, grid)
    for i, widget in enumerate(widgets):
        found = locate(root, widget, nested_widgets=True)
        hidden = widget.isHidden()
        found[0].removeWidget(widget)
        grid.addWidget(widget, i // 2, i % 2)
        widget.setVisible(not hidden)
    return grid


def _repack(grid, widgets, columns):
    hidden = tuple(widget.isHidden() for widget in widgets)
    # Keep the originals in the same parent and never reconnect them.
    for widget in widgets:
        grid.removeWidget(widget)
    for col in range(max(grid.columnCount(), columns)):
        grid.setColumnStretch(col, int(col < columns))
        grid.setColumnMinimumWidth(col, 0)
    for i, row, col in packed_indices(hidden, columns):
        grid.addWidget(widgets[i], row, col)
        if widgets[i].isHidden() != hidden[i]:
            widgets[i].setVisible(not hidden[i])


def _controller(window, run, content, area, panels, left, right, status_row,
                grids, menu, proxies, path_label, selector):
    from PySide6.QtCore import QEvent, QObject, QTimer
    from PySide6.QtWidgets import QBoxLayout

    class Reflow(QObject):
        def __init__(self):
            super().__init__(run)
            self.pending = False
            self.key = None
            self.columns = {}
            if menu is not None:
                menu.aboutToShow.connect(self.sync_actions)
            self.watch = [run, content, area.viewport(), selector, left, right,
                          *(button for _, button, _ in proxies),
                          *(button for _, buttons, _ in grids for button in buttons)]
            for widget in self.watch:
                if widget is not None:
                    widget.installEventFilter(self)
            self.sync_actions()

        def sync_actions(self):
            for action, button, joblist in proxies:
                action.setEnabled(button.isEnabled())
                tip = button.toolTip()
                if joblist and path_label is not None:
                    tip = '\n'.join(s for s in (tip, path_label.text()) if s)
                action.setToolTip(tip)

        def eventFilter(self, watched, event):
            kind = event.type()
            if kind in (QEvent.Type.EnabledChange, QEvent.Type.ToolTipChange):
                self.sync_actions()
            if kind in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide,
                        QEvent.Type.FontChange, QEvent.Type.StyleChange,
                        QEvent.Type.LayoutRequest):
                self.schedule()
            return False

        def schedule(self):
            if not self.pending:
                self.pending = True
                QTimer.singleShot(0, self.reflow)

        def reflow(self):
            self.pending = False
            # Use the viewport, not a possibly inflated content minimum from
            # the previous horizontal arrangement. Allow for scroll bar and
            # outer margins so a narrow layout does not oscillate at its edge.
            width = min(content.maximumWidth(), int(max(0, area.viewport().width() - 32) * .95))
            width = max(0, width - 28)
            panel_minimum = (_min_width(left) + _min_width(right) + 8
                             if left is not None and right is not None else 0)
            horizontal = width >= max(680, panel_minimum)
            direction = (QBoxLayout.Direction.LeftToRight if horizontal
                         else QBoxLayout.Direction.TopToBottom)
            states = []
            for grid, buttons, choices in grids:
                visible = tuple(not b.isHidden() for b in buttons)
                minimums = [_min_width(b) for b, show in zip(buttons, visible) if show]
                columns = column_count(width, minimums, choices, grid.spacing())
                states.append((columns, visible))
            signature = (horizontal, tuple(states))
            if self.key == signature:
                return
            self.key = signature
            if panels is not None and panels.direction() != direction:
                panels.setDirection(direction)
            if status_row is not None and status_row.direction() != direction:
                status_row.setDirection(direction)
            for (grid, buttons, _), (columns, visible) in zip(grids, states):
                marker = (columns, visible)
                if self.columns.get(id(grid)) != marker:
                    _repack(grid, buttons, columns)
                    self.columns[id(grid)] = marker
            run.layout().invalidate()
            content.layout().invalidate()
            # The established Basic fit controller respects manual resize,
            # maximization and the current screen. Never resize directly here.
            fit = getattr(window, '_v022_schedule_auto_fit', None)
            if callable(fit):
                fit()

    return Reflow()


def _present(root, candidates):
    """Discover the subset of existing controls actually owned by this step.

    Missing or externally hosted controls are not recreated, reconnected or
    moved away from their existing owner. In particular, a detached/hidden
    Stop button is not a prerequisite for presenting the index options.
    """
    return tuple(w for w in candidates if w is not None and
                 locate(root, w, nested_widgets=True) is not None)


def install(window):
    """Apply layout sections independently, after the live a58 projection.

    Only the core Basic page/scroll area is a prerequisite. Missing optional
    anchors never suppress unrelated sections; report unmet anchors explicitly.
    """
    if getattr(window, '_a60_basic_compact', None) is not None:
        return False
    if not getattr(window, '_a58_installed', False):
        return False
    from PySide6.QtWidgets import (QBoxLayout, QComboBox, QGroupBox,
                                  QLabel, QPushButton, QScrollArea, QToolButton,
                                  QVBoxLayout, QWidget)
    import logging
    log = logging.getLogger(__name__)
    groups = getattr(window, '_a2_step_groups', {})
    run = groups.get('run')
    source = groups.get('source')
    page = getattr(window, '_basic_page', None)
    if run is None or source is None or page is None:
        log.warning('a60: Basic-siden eller kontrollsteget mangler')
        return False
    root = run.layout()
    content = source.parentWidget()
    area = page.findChild(QScrollArea)
    if root is None or content is None or area is None or area.widget() is None:
        log.warning('a60: Basic-layout eller rulleflate mangler')
        return False
    issues = []
    left = run.findChild(QGroupBox, 'a15_controls_panel')
    right = run.findChild(QGroupBox, 'a15_auto_windows_panel')
    old_controller = getattr(window, '_a15_responsive_panels', None)
    # Derive the actual common panel layout from the live widget hierarchy.
    # The legacy controller is useful for its resize filter, but is optional.
    lp, rp = locate(root, left, nested_widgets=True), locate(root, right, nested_widgets=True)
    panels = lp[0] if lp and rp and lp[0] is rp[0] and isinstance(lp[0], QBoxLayout) else None
    label = getattr(window, '_a58_label', None)
    checks = tuple(getattr(window, '_a58_checks', ()))
    index_panel = label.parentWidget() if label is not None else None
    actions = tuple(a for a in getattr(window, '_a58_actions', ())
                    if isinstance(a, QPushButton))
    more_action = getattr(window, '_a15_more_actions', {}).get('rerun')
    menus = tuple(b for b in run.findChildren(QToolButton) if b.menu() is not None)
    more = next((b for b in menus if more_action is not None and
                 more_action in b.menu().actions()), None)
    if more is None:
        more = next((b for b in menus if b.text().strip().startswith('Flere valg')), None)
    menu = more.menu() if more is not None else None
    command_names = ('basic_run_button', 'a10_basic_all_button', 'basic_continue_button',
                     'v025_a3_basic_button', 'basic_stop_button')
    command_candidates = tuple(getattr(window, name, None) for name in command_names)
    commands = _present(root, command_candidates)
    result_candidates = (getattr(window, 'basic_results_button', None),
                         run.findChild(QPushButton, 'a45_run_classic'),
                         getattr(window, 'a12_ks_basic_button', None),
                         getattr(window, 'basic_details_button', None))
    results = _present(root, result_candidates)
    for name, widget in zip(command_names, command_candidates):
        if widget is None or not any(widget is b for b in commands):
            issues.append('kjoreknapp utenfor steget: ' + name)
    for name, widget in zip(('Analyse', 'Resultatvisninger', 'Kvalitetssikring', 'Kjoredetaljer'), result_candidates):
        if widget is None or not any(widget is b for b in results):
            issues.append('resultatinngang utenfor steget: ' + name)
    status = getattr(window, 'basic_status', None)
    progress = getattr(window, 'basic_progress', None)
    path_label = getattr(window, '_a3_run_joblist_path', None)
    move_menu = tuple((getattr(window, name, None), caption, is_joblist)
                      for name, caption, is_joblist in (
        ('_a3_run_open_joblist', 'Åpne jobbliste…', True),
        ('_a3_run_save_joblist', 'Lagre jobbliste som…', True),
        ('basic_reset_button', 'Nullstill jobb…', False),
        ('a14_basic_button', 'Legg til / kjør deljobb på nytt…', False)))

    # Compact the core page regardless of which specialist controls exist.
    _compact_layout(page.layout(), 4, 4)
    outer = area.widget().layout()
    _compact_layout(outer, 8, 4)
    content.setMaximumWidth(1320)
    position = outer.indexOf(content)
    if position >= 0 and isinstance(outer, QBoxLayout):
        for i in range(outer.count()):
            outer.setStretch(i, 40 if i == position else 1)
    _compact_layout(content.layout(), 4, 7)
    _compact_layout(root, 6, 4)
    if left is not None and left.layout() is not None:
        _compact_layout(left.layout(), 7, 3)
    if right is not None and right.layout() is not None:
        _compact_layout(right.layout(), 7, 3)
    if panels is not None:
        panels.setSpacing(8)
        if old_controller is not None:
            run.removeEventFilter(old_controller)
    for label0 in content.findChildren(QLabel):
        if label0.parentWidget() is content and label0.text() == 'Kontroller et arkivuttrekk':
            font = label0.font()
            if font.pointSizeF() > 17:
                font.setPointSizeF(17)
                label0.setFont(font)
        elif (label0.parentWidget() is content and
              label0.text().startswith('Velg uttrekk · Velg arbeidsmappe · Velg kontroller')):
            _hide(content.layout(), label0)
    nav = getattr(window, '_a2_navigation', None)
    if nav is not None:
        nav.setSpacing(4)
    for b in getattr(window, '_a2_step_buttons', {}).values():
        b.setMinimumHeight(max(28, b.fontMetrics().height() + 10))
    selector = getattr(window, 'v022_selector_group', None)
    if selector is not None and selector.layout() is not None:
        _compact_layout(selector.layout(), 6, 2)
        for i in range(selector.layout().count()):
            row = selector.layout().itemAt(i).layout()
            if row is not None:
                row.setSpacing(4)
        combo = getattr(window, 'v022_job_selector', None)
        if combo is not None:
            combo.setMinimumWidth(180)
            combo.setMinimumContentsLength(16)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        add = getattr(window, 'v022_new_job_button', None)
        if add is not None:
            add.setText('Legg til uttrekk')
    overview = getattr(window, '_a2_overview_page', None)
    if overview is not None and overview.layout() is not None:
        _compact_layout(overview.layout(), 2, 5)

    # Move the a58 index section only when all of its own live controls can
    # be preserved. This contract is independent of Stop, menu and results.
    index_moved = False
    if (left is not None and right is not None and left.layout() is not None
            and right.layout() is not None and index_panel is not None
            and index_panel.layout() is not None and locate(root, index_panel, nested_widgets=True)
            and len(checks) == len(actions) == 2
            and len(_present(index_panel.layout(), (*checks, label, *actions))) == 5):
        left.setTitle('Kontroller og valgfri indeksering')
        title = QLabel('Innsyn – valgfritt', left)
        title.setStyleSheet('font-weight: 600;')
        left.layout().addWidget(title)
        for box in checks:
            _move(index_panel.layout(), box, left.layout())
        for i in range(right.layout().count() - 1, -1, -1):
            if right.layout().itemAt(i).spacerItem() is not None:
                right.layout().takeAt(i)
        right.setTitle('Vinduer og indeksressurser')
        _move(index_panel.layout(), label, right.layout())
        label.setMinimumWidth(0)
        label.setWordWrap(True)
        for button in actions:
            _move(index_panel.layout(), button, right.layout())
        # Hide the old group only after moving every live control.
        found = locate(root, index_panel, nested_widgets=True)
        if found is not None:
            found[0].removeWidget(index_panel)
        index_panel.hide()
        index_moved = True
    else:
        issues.append('indekspanelet kunne ikke flyttes; beholdt originalen')

    # Move secondary controls individually. An unavailable optional control
    # cannot prevent the visible start controls or index panel from moving.
    proxies = []
    if menu is not None:
        holder = QWidget(run)
        holder.setObjectName('a60_menu_sources')
        holder_layout = QVBoxLayout(holder)
        holder.hide()
        job_menu = menu.addMenu('Jobbliste')
        menu.addSeparator()
        moved_joblist = 0
        for button, caption, is_joblist in move_menu:
            if button is None or not _move(root, button, holder_layout):
                issues.append('menyhandling ikke flyttet: ' + caption)
                continue
            target = job_menu if is_joblist else menu
            action = target.addAction(caption)
            action.triggered.connect(lambda _checked=False, b=button: b.click() if b.isEnabled() else None)
            proxies.append((action, button, is_joblist))
            moved_joblist += int(is_joblist)
        job_menu.setToolTipsVisible(True)
        menu.setToolTipsVisible(True)
        # Keep the full path visible unless both joblist actions have moved
        # and the existing selector can report saved/unsaved status.
        if moved_joblist == 2 and selector is not None:
            if path_label is not None:
                _move(root, path_label, holder_layout)
            for note in run.findChildren(QLabel):
                if note.parentWidget() is run and note.text() in (
                        'Lagret kontroll (valgfritt):', 'Jobbliste (valgfritt):'):
                    _hide(root, note)
    else:
        issues.append('Flere valg-meny mangler; beholdt sekundarknappene')
    if left is not None:
        for note in run.findChildren(QLabel):
            if note.parentWidget() is run and note.text() in ('Kontroller som skal kjøres', 'Velg kontroller:'):
                _hide(root, note)

    # New compact rows are anchored on the actual panels (or the existing
    # status row). Never assume that all old controls share one QBoxLayout.
    anchor = locate(root, panels) if panels is not None else None
    index = anchor[1] + 1 if anchor is not None and anchor[0] is root else root.count()
    status_row = None
    items = _present(root, (status, progress))
    if items:
        status_row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        status_row.setContentsMargins(0, 0, 0, 0)
        status_row.setSpacing(6)
        root.insertLayout(index, status_row)
        for i, item in enumerate(items):
            _move(root, item, status_row)
            status_row.setStretch(i, 1)
    start = getattr(window, 'basic_run_button', None)
    if start is not None and any(start is b for b in commands):
        start.setMinimumHeight(max(30, start.fontMetrics().height() + 10))
    grids = []
    keep = [p for p in (panels, status_row) if p is not None]
    previous = status_row or panels
    for widgets, choices in ((commands, (2, 1)), (results, (4, 2, 1))):
        if not widgets:
            continue
        anchor = locate(root, previous) if previous is not None else None
        where = anchor[1] + 1 if anchor is not None and anchor[0] is root else root.count()
        grid = _grid(root, widgets, root, where)
        grids.append((grid, widgets, choices))
        keep.append(grid)
        previous = grid
    _remove_empty_rows(root, tuple(keep))
    if overview is not None:
        entries = tuple(overview.findChild(QPushButton, 'a45_workspace_' + name)
                        for name in ('analysis', 'classic', 'ks', 'runs'))
        if all(b is not None for b in entries):
            found = [locate(overview.layout(), b) for b in entries]
            if all(item is not None and item[0] is found[0][0] for item in found):
                grids.append((found[0][0], entries, (4, 2, 1)))
    controller = _controller(window, run, content, area, panels, left, right,
                             status_row, grids, menu, proxies, path_label, selector)
    window._a60_basic_compact = controller
    window._a60_layout_missing = tuple(issues)
    window._a60_index_compacted = index_moved
    for issue in issues:
        log.warning('a60: %s', issue)
    controller.reflow()
    log.info('a60: kompakt Basic aktiv; indeks=%s, kjoreknapper=%d, resultatinnganger=%d',
             index_moved, len(commands), len(results))
    return True
