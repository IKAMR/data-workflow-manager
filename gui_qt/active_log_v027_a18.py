"""a18/a23: live log selection and explicit navigation from run details.

Keep intentional history selections intact. A Logg click during a live run
opens its actual Work-backed log, even before the first operation has ended.
Basic's suppression of automatic dock openings does not suppress this click.
"""
from __future__ import annotations


def _row_key(tree, index=0):
    if tree is None or tree.topLevelItemCount() <= index:
        return None
    from PySide6.QtCore import Qt
    item = tree.topLevelItem(index)
    return str(item.data(0, Qt.ItemDataRole.UserRole)) if item is not None else None


def _show_requested_log(window):
    """Show, never toggle off, the existing log viewer on an explicit click."""
    basic = bool(getattr(window, '_basic_active', False))
    details = getattr(window, '_detached_run_window', None)
    viewer = getattr(window, '_detached_log_window', None)
    if viewer is not None or basic or (details is not None and details.isVisible()):
        if viewer is None:
            window._a8_float_job_log()
        else:
            viewer.show()
            viewer.raise_()
            viewer.activateWindow()
        if basic:
            from gui_qt.main_window import DOCK_NAMES
            for name in DOCK_NAMES:
                getattr(window, 'dock_' + name).hide()
    else:
        window._a8_show_job_log()


def install_active_run_log(window) -> None:
    """Install per-app selection policy without replacing legacy GUI classes."""
    # GUI startup tests use lightweight fake Qt modules. Avoid loading real
    # Qt widgets until the actual history-capable main window is available.
    if not hasattr(window, "_a11_refresh_operation_history") or not hasattr(window, "_a11_open_history_log"):
        return
    from gui_qt.detached_log_window_v018_a9 import DetachedRunWindow
    if not getattr(DetachedRunWindow, '_a18_log_selection_installed', False):
        original_set_history = DetachedRunWindow.set_history

        def set_history(self, rows, selected=None):
            previous_head = _row_key(self.history_tree)
            current = self._selected_history_key()
            newest = (str(rows[0][5]) + '|' + str(rows[0][6])) if rows else None
            if newest and previous_head and current == previous_head and newest != previous_head:
                # Existing selection merely tracked the old newest item.
                self.history_tree.setCurrentItem(None)
                selected = newest
            return original_set_history(self, rows, selected=selected)

        DetachedRunWindow.set_history = set_history
        DetachedRunWindow._a18_log_selection_installed = True

    if not getattr(DetachedRunWindow, '_a23_explicit_log_installed', False):
        def request_log(self):
            # No completed history row is needed to open the currently running
            # job's log. Empty key means open the current log, not a result.
            self.historyLogRequested.emit(self._selected_history_key() or '')

        DetachedRunWindow._request_log = request_log
        DetachedRunWindow._a23_explicit_log_installed = True

    if getattr(window, '_a18_log_selection_installed', False):
        return
    original_refresh = window._a11_refresh_operation_history
    original_history_log = window._a11_open_history_log

    def open_history_log(key):
        running = (getattr(window, '_worker', None) is not None
                   or bool(getattr(window.api, 'running', False)))
        if running or not key:
            # Read the selected job's actual run options before selecting a log.
            # Never infer that the first historical row is the current run.
            window._a8_refresh_job_log(force=True)
            combo = getattr(window, 'job_run_combo', None)
            options = getattr(window, '_job_log_last_options', ()) or ()
            live = [run_id for run_id, status in options if status == 'running']
            if running and len(live) == 1 and combo is not None:
                index = combo.findData(live[0])
                if index >= 0:
                    _show_requested_log(window)
                    # A viewer refresh may update the choices; resolve again.
                    index = combo.findData(live[0])
                    if index == 0:
                        combo.setCurrentIndex(0)
                    elif index > 0:
                        combo.setCurrentIndex(index)
                    if index >= 0:
                        window._a8_show_selected_run()
                        window._a9_sync_detached_log_choices()
                    return
            if not key:
                _show_requested_log(window)
                return
        # For idle jobs, or another job while a batch is running, retain the
        # original exact historical run-id navigation (including Basic mode).
        return original_history_log(key)

    window._a11_open_history_log = open_history_log

    def refresh_operation_history():
        tree = getattr(window, 'run_history_tree', None)
        previous_head = _row_key(tree)
        previous_selected = window._a11_selected_history_key() if tree is not None else None
        result = original_refresh()
        if tree is not None and previous_head and previous_selected == previous_head:
            new_head = _row_key(tree)
            if new_head and new_head != previous_head:
                tree.setCurrentItem(tree.topLevelItem(0))
                if hasattr(window, '_a9_sync_detached_run'):
                    window._a9_sync_detached_run()
        return result

    window._a11_refresh_operation_history = refresh_operation_history
    window._a18_log_selection_installed = True
