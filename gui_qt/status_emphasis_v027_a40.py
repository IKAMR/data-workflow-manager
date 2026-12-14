"""A40: consistent, theme-sensitive execution status across existing Qt views.

No workflow changes, disk reads, new timer, automatic approval, or log mutation.
The same existing 500-ms Basic refresh is used for all visual projections.
"""
from __future__ import annotations

import re
import sys
from gui_qt.run_buttons_v030_a27 import set_visible

from app.status_emphasis_v027_a40 import (
    batch_should_show, color_for_tone, stopped_index, tone_for_job,
    tone_from_text,
)


def _safe_jobs(window):
    try:
        return tuple(window.api.workspace().jobs)
    except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
        return ()


def _single_job(window):
    return len(_safe_jobs(window)) == 1


def _fix_a15_visibility_once():
    """Stop a15 and a39 alternately showing/hiding the SAME batch button.

    a15's timer callback resolves its module function at call time. Wrap only
    the a15 presentation routine; suppress its outdated visibility write for
    a single-job list. All other a15 behavior, including A35, is preserved.
    """
    module = sys.modules.get('gui_qt.basic_run_compact_v027_a15')
    if module is None:
        return
    old = getattr(module, '_refresh_simple_run', None)
    if not callable(old) or getattr(old, '_a40_patched', False) or getattr(old, '_a27_visibility_owner', False):
        return

    def refresh_without_single_job_toggle(window):
        button = getattr(window, 'v025_a3_basic_button', None)
        if button is None or not _single_job(window):
            return old(window)
        # a15's old visibility loop must not toggle this button to True on
        # every tick. Briefly exclude ONLY this presentation widget while the
        # original updater executes, then put back the exact Qt object.
        try:
            window.v025_a3_basic_button = None
            return old(window)
        finally:
            window.v025_a3_basic_button = button
            if button.isVisible():
                button.setVisible(False)

    refresh_without_single_job_toggle._a40_patched = True
    refresh_without_single_job_toggle._a40_original = old
    module._refresh_simple_run = refresh_without_single_job_toggle


def _is_dark(widget):
    from PySide6.QtGui import QPalette
    return widget.palette().color(QPalette.ColorRole.Base).lightness() < 128


def _set_label(widget, tone):
    if widget is None or not hasattr(widget, 'setStyleSheet'):
        return
    new = color_for_tone(tone, dark=_is_dark(widget))
    previous = getattr(widget, '_a40_status_color', None)
    if previous == new:
        return
    if previous is None:
        widget._a40_original_style = widget.styleSheet()
    original = getattr(widget, '_a40_original_style', '')
    style = ('color: ' + new + '; font-weight: 700;' if new else original)
    if style != widget.styleSheet():
        widget.setStyleSheet(style)
    widget._a40_status_color = new


def _set_row(tree, row, columns, tone):
    """Update a native QTreeWidgetItem only when its displayed tone changes."""
    from PySide6.QtGui import QColor, QBrush, QFont
    from PySide6.QtCore import Qt
    role = int(Qt.ItemDataRole.UserRole) + 240
    color = color_for_tone(tone, dark=_is_dark(tree))
    for column in columns:
        if row.data(column, role) == color:
            continue
        old_marker = row.data(column, role)
        if old_marker is None:
            row.setData(column, role + 1, row.font(column).bold())
        if color:
            row.setForeground(column, QBrush(QColor(color)))
            f = row.font(column)
            f.setBold(True)
            row.setFont(column, f)
        elif old_marker:
            row.setForeground(column, QBrush())
            f = row.font(column)
            f.setBold(bool(row.data(column, role + 1)))
            row.setFont(column, f)
        row.setData(column, role, color)


def _paint_history(tree):
    if tree is None or not hasattr(tree, 'topLevelItemCount'):
        return
    for i in range(tree.topLevelItemCount()):
        row = tree.topLevelItem(i)
        if row is not None:
            tone = tone_from_text(row.text(3))
            _set_row(tree, row, (1, 3), tone if tone in ('error', 'warning') else '')


def _paint_jobs(tree):
    if tree is None or not hasattr(tree, 'topLevelItemCount'):
        return
    for i in range(tree.topLevelItemCount()):
        row = tree.topLevelItem(i)
        if row is not None:
            tone = tone_from_text(row.text(2))
            _set_row(tree, row, (0, 1, 2), tone if tone in ('error', 'warning') else '')


def _paint_workflow(tree, operations, failed_index):
    if tree is None or not hasattr(tree, 'topLevelItemCount'):
        return
    for i in range(tree.topLevelItemCount()):
        row = tree.topLevelItem(i)
        if row is None:
            continue
        tone = tone_from_text(row.text(2))
        if tone not in ('error', 'warning'):
            tone = 'error' if i == failed_index and i < len(operations) else ''
        _set_row(tree, row, (1, 2), tone)
        if i == failed_index and tone == 'error':
            row.setToolTip(2, 'Første ikke-fullførte deljobb i en feilet hovedjobb. Se Kjøredetaljer og logg.')


def _hold_batch_geometry(button, single_job):
    """Prevent the old A15 timer from briefly occupying layout space.

    Qt may receive show() from an older refresh callback between A39/A40
    refreshes.  A zero maximum size guarantees that even this intermediate
    state cannot paint a batch button or move its neighbour.  Restore the
    original maximum size if a second job is added to the list.
    """
    if button is None or not all(hasattr(button, attr) for attr in
            ('maximumSize', 'setMaximumSize', 'maximumWidth', 'maximumHeight')):
        return
    original = getattr(button, '_a41_original_maximum', None)
    if single_job:
        if original is None:
            button._a41_original_maximum = button.maximumSize()
        if button.maximumWidth() != 0 or button.maximumHeight() != 0:
            button.setMaximumSize(0, 0)
    elif original is not None:
        button.setMaximumSize(original)
        button._a41_original_maximum = None


def _apply_stable_batch(window, jobs):
    button = getattr(window, 'v025_a3_basic_button', None)
    # In Advanced mode the toolbar/menu action is the same multi-job command.
    # It is redundant when exactly one job is registered.
    action = getattr(window, 'v025_a3_action', None)
    if action is not None and hasattr(action, 'setVisible'):
        wanted = len(jobs) > 1
        if action.isVisible() != wanted:
            action.setVisible(wanted)
    if button is None:
        return
    # A15's original timer may still issue show() before its later refresh
    # callback hides the duplicate.  Fix the layout geometry, not just its
    # end-of-tick visibility.
    _hold_batch_geometry(button, len(jobs) == 1)
    # Legacy callers without the A39 owner still use the same projection.
    if not getattr(window, '_a39_basic_status', False):
        eligible = re.search(r'\((\d+)\)', button.text())
        count = int(eligible.group(1)) if eligible else 0
        from gui_qt.run_buttons_v030_a27 import busy
        set_visible(button, batch_should_show(len(jobs), count, busy=busy(window)))
    # The single job's ordinary Continue button retains its original action.


def _paint_log_combos(window):
    """Colour log-run selector entries without recolouring the raw log body."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor
    combos = [getattr(window, 'job_run_combo', None)]
    detached = getattr(window, '_detached_log_window', None)
    if detached is not None:
        combos.append(getattr(detached, 'run_combo', None))
    for combo in combos:
        if combo is None or not hasattr(combo, 'count'):
            continue
        for i in range(combo.count()):
            tone = tone_from_text(combo.itemText(i))
            color = color_for_tone(tone, dark=_is_dark(combo)) if tone in ('error', 'warning') else ''
            # Only update our own previous decoration, not Qt's normal theme.
            old = combo.itemData(i, Qt.ItemDataRole.ForegroundRole)
            target = QColor(color) if color else None
            if old != target:
                combo.setItemData(i, target, Qt.ItemDataRole.ForegroundRole)


def apply_status(window):
    """Read cached job state, paint existing view widgets; never open Work."""
    if not getattr(window, '_a39_basic_status', False):
        return
    jobs = _safe_jobs(window)
    _apply_stable_batch(window, jobs)
    jid = getattr(window, '_active_id', None)
    details = None
    if jid:
        try:
            details = window.api.job_details(jid)
        except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
            pass
    job = getattr(details, 'job', None)
    tone = tone_for_job(job)
    ops = tuple(getattr(details, 'operations', ()) or ())
    fail_at = stopped_index(ops, tone)

    # Simple Mode: colour the actual saved job summary, not all static controls.
    for name in ('basic_status', '_a15_aftercare_status'):
        obj = getattr(window, name, None)
        if obj is not None:
            text_tone = tone_from_text(obj.text())
            if text_tone not in ('error', 'warning'):
                text_tone = tone
            _set_label(obj, text_tone if text_tone in ('error', 'warning') else '')
    # A36's professional status decorator may also colour this; reserve it.

    # Advanced Mode: actual job status, workflow row, persisted operation history.
    for name in ('overview_label', 'progress_label', 'run_summary'):
        widget = getattr(window, name, None)
        if widget is not None:
            row_tone = tone_from_text(widget.text())
            if name == 'overview_label' and row_tone not in ('error', 'warning'):
                row_tone = tone
            _set_label(widget, row_tone if row_tone in ('error', 'warning') else '')
    _paint_jobs(getattr(window, 'jobs_tree', None))
    _paint_workflow(getattr(window, 'workflow_tree', None), ops, fail_at)
    _paint_history(getattr(window, 'run_history_tree', None))
    _paint_log_combos(window)
    viewer = getattr(window, '_detached_run_window', None)
    if viewer is not None:
        summary = getattr(viewer, 'summary', None)
        if summary is not None:
            _set_label(summary, tone if tone in ('error', 'warning') else '')
        _paint_history(getattr(viewer, 'history_tree', None))


def extend_status_v40(base):
    """Add presentation after a39's setup; headless startup classes are safe."""
    if getattr(base, '_a40_status_emphasis', False):
        return base
    if not (getattr(base, '_a39_basic_status', False) and
            callable(getattr(base, '_a39_refresh', None))):
        return base

    class DwmMainWindowV40(base):
        _a40_status_emphasis = True

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            _fix_a15_visibility_once()
            # No extra timer. a39 already listens to the existing 500-ms tick.
            self._a40_emphasize()

        def _a39_refresh(self):
            result = super()._a39_refresh()
            self._a40_emphasize()
            return result

        def _a40_emphasize(self):
            if not hasattr(self, 'jobs_tree'):
                return
            apply_status(self)

    return DwmMainWindowV40

