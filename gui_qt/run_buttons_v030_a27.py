"""Shared, idempotent Basic run-button presentation.

The single-job command is about the displayed/selected job only. Batch
eligibility is independent of that job's status. No runner state is changed.
"""
from __future__ import annotations
import re


def set_changed(widget, getter, setter, value):
    if (widget is not None and callable(getattr(widget, setter, None))
            and (not callable(getattr(widget, getter, None)) or getattr(widget, getter)() != value)):
        getattr(widget, setter)(value)


def set_visible(widget, visible):
    if widget is None:
        return
    # isVisible() includes ancestors; hidden tabs must not cause repeated show().
    hidden = getattr(widget, 'isHidden', None)
    if callable(hidden):
        if hidden() == bool(visible):
            widget.setVisible(bool(visible))
    elif widget.isVisible() != bool(visible):
        widget.setVisible(bool(visible))


def busy(window):
    return bool(getattr(window, '_worker', None) is not None
                or getattr(window.api, 'running', False)
                or getattr(window, '_job_controls_running', False)
                or getattr(window, '_basic_starting', False))


def batch_visibility(window, button):
    try:
        count = len(window.api.workspace().jobs)
    except (AttributeError, OSError, RuntimeError, ValueError):
        return False
    match = re.search(r'\((\d+)\)', button.text())
    return count > 1 and bool(match and int(match.group(1))) and not busy(window)


def reserve_run_geometry(window):
    """Stable button slots, independent of visibility and variable text."""
    for name in ('basic_run_button', 'basic_continue_button', 'basic_reset_button'):
        button = getattr(window, name, None)
        if button is None or not all(callable(getattr(button, name, None)) for name in
                                     ('sizePolicy', 'setSizePolicy', 'fontMetrics', 'minimumWidth', 'setMinimumWidth', 'maximumWidth', 'setMaximumWidth')):
            continue
        policy = button.sizePolicy()
        if not policy.retainSizeWhenHidden():
            policy.setRetainSizeWhenHidden(True)
            button.setSizePolicy(policy)
        # Use a font-relative minimum instead of a fixed hardware pixel width.
        metrics = button.fontMetrics()
        width = max(metrics.horizontalAdvance(label) for label in
                    ('Kjør kontroll på nytt', 'Fortsett jobb (999/999)', 'Nullstill jobb')) + 28
        if button.minimumWidth() != width:
            button.setMinimumWidth(width)
        if button.maximumWidth() != width:
            button.setMaximumWidth(width)


def primary_allowed(window, requested):
    """Avoid the base enabling a command later disabled by safety policy."""
    if not requested:
        return False
    if (getattr(window, '_basic_active', False)
            and not getattr(window, '_v022_draft', False)
            and not getattr(window, '_basic_selection_edited', False)
            and getattr(window, '_basic_job_id', None)
            and getattr(window, '_basic_job_id', None) != getattr(window, '_active_id', None)):
        return False  # never run the wrong displayed/active job
    if getattr(window, '_v024_a2_actions_ready', False):
        details, option = window._v024_a2_selected()
        if details is not None and option is not None and option.allowed:
            return False
    if getattr(window, '_a35_ready', False):
        from gui_qt.run_protection_v027_a35 import is_locked
        if is_locked(window):
            return False
    return True
