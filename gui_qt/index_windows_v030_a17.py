"""Non-modal index/resource windows with a single owned operation chain.

A nested event loop preserves established synchronous result contracts, but
never makes the main window modal. Only the originating *dialog* is protected
against reentrant actions. The main-window mutation gates are separate from
read-only navigation; the existing engine preflight remains authoritative.
"""
from __future__ import annotations

from functools import wraps
from .window_layout_v030_a17 import qt_valid


def ancestors(widget):
    while qt_valid(widget):
        yield widget
        get_parent = getattr(widget, 'parentWidget', None)
        widget = get_parent() if callable(get_parent) else None


def root(widget):
    """Find the main owning window even through a child dialog."""
    chain = tuple(ancestors(widget))
    return next((w for w in reversed(chain) if hasattr(w, 'api')), chain[-1] if chain else None)


def active(widget):
    owner = root(widget)
    stack = getattr(owner, '_a17_index_windows', ())
    if isinstance(stack, list):
        stack[:] = [w for w in stack if qt_valid(w)]
    return stack[-1] if stack else None


def bring_forward(dialog):
    if qt_valid(dialog):
        if dialog.isMinimized():
            dialog.showNormal()
        else:
            dialog.show()
        dialog.raise_()
        dialog.activateWindow()


def allowed(origin):
    current = active(origin)
    return current is None or any(w is current for w in ancestors(origin))


def blocked(window):
    """Reject a competing main-window mutation and restore the same session."""
    current = active(window) or getattr(window,'_a35_review_window',None)
    if not qt_valid(current):
        return False
    bring_forward(current)
    return True


def _set_reopen(owner):
    action = getattr(owner, '_a16_reopen', None)
    if qt_valid(action):
        action.setVisible(bool(getattr(owner, '_a17_index_windows', ())))


def wait_dialog(dialog, *, started=None, cleanup=None):
    """Return QDialog result, without exec/open (both enter modal Qt paths).

    One chain per main window; children may run within their own chain.
    Closing the main window while a chain is alive is refused by extend_main.
    The origin dialog is kept stable for callbacks that use its selection.
    """
    from PySide6.QtCore import Qt, QEvent, QObject, QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QWidget
    origin = dialog.parentWidget()
    owner = root(origin) or dialog
    if not allowed(origin):
        bring_forward(active(origin))
        return QDialog.DialogCode.Rejected
    # IndexBatchDialog.window is a main-window reference, not QWidget.window().
    # Call the native method explicitly, before acquiring the reservation.
    origin_window = QWidget.window(origin) if origin is not None else None
    stack = getattr(owner, '_a17_index_windows', None)
    if stack is None:
        stack = owner._a17_index_windows = []

    class OriginGuard(QObject):
        def eventFilter(self, watched, event):
            # Do not disable the parent QWidget (which would also disable its
            # child window). Only swallow input/close to the suspended dialog.
            # A main window is deliberately NOT filtered.
            if not qt_valid(origin_window) or origin_window is owner:
                return False
            if (qt_valid(watched) and isinstance(watched, QWidget)
                    and QWidget.window(watched) is origin_window):
                if event.type() in (
                    QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
                    QEvent.Type.MouseButtonDblClick, QEvent.Type.KeyPress,
                    QEvent.Type.KeyRelease, QEvent.Type.Shortcut,
                    QEvent.Type.ShortcutOverride, QEvent.Type.Wheel,
                    QEvent.Type.ContextMenu, QEvent.Type.Close,
                ):
                    if event.type() == QEvent.Type.Close:
                        event.ignore()
                    elif event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress, QEvent.Type.Shortcut):
                        # A click while an owned child is still open must
                        # not appear to do nothing: restore the topmost child.
                        bring_forward(active(owner))
                    return True
            return False

    app = QApplication.instance()
    guard = OriginGuard()
    loop = QEventLoop()
    result = []
    def finished(code):
        result.append(code)
        loop.quit()

    def destroyed(*_):
        if not result:
            finished(QDialog.DialogCode.Rejected)

    dialog.destroyed.connect(destroyed)
    dialog.finished.connect(finished)
    dialog.setWindowModality(Qt.WindowModality.NonModal)
    dialog.setModal(False)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
    # A regular independent dialog with resize/minimize/maximize controls.
    dialog.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint, True)
    stack.append(dialog)
    try:
        _set_reopen(owner)
        app.installEventFilter(guard)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        if started is not None and not result and qt_valid(dialog):
            started()
        if not result:
            loop.exec()
        return result[-1] if result else QDialog.DialogCode.Rejected
    finally:
        if cleanup is not None and qt_valid(dialog): cleanup()
        # Defensive shutdown only: normal reject/finished paths wait for
        # cooperative thread completion before emitting QDialog.finished.
        worker = getattr(dialog, 'worker', None) if qt_valid(dialog) else None
        if qt_valid(worker) and not worker.wait(0):
            worker.requestInterruption()
            # Keep processing GUI events while a defensive shutdown awaits I/O.
            drain=QEventLoop(); timer=QTimer(); timer.setInterval(50)
            timer.timeout.connect(lambda: drain.quit() if not qt_valid(worker) or worker.wait(0) else None)
            timer.start()
            if qt_valid(worker) and not worker.wait(0): drain.exec()
            timer.stop()
        if qt_valid(app): app.removeEventFilter(guard)
        if qt_valid(dialog):
            dialog.finished.disconnect(finished)
            dialog.destroyed.disconnect(destroyed)
            dialog.hide()
        stack[:] = [w for w in stack if w is not dialog and qt_valid(w)]
        if qt_valid(owner): _set_reopen(owner)


def open_dialog(dialog, *, started=None):
    # Keep legacy headless planner test doubles independent of Qt imports.
    try:
        from PySide6.QtWidgets import QDialog
    except ImportError:
        if started is not None: started()
        return dialog.exec()
    if not isinstance(dialog, QDialog):
        if started is not None: started()
        return dialog.exec()
    try:
        return wait_dialog(dialog, started=started)
    finally:
        if qt_valid(dialog): dialog.deleteLater()


# Public GUI entry points which can change joblist, Work, Source, plan, or
# launch operations. Do not use nav.busy for this reservation: its callers
# include read-only inspection and the owning planner's validation.
MUTATING_ACTIONS = (
    '_open_dialog', '_open_path', '_new_list', '_new_job', '_new_job_easy',
    '_remove_job', '_rename_job', '_move_job', '_save_as', '_save',
    '_a10_recover_work_job', '_a10_migrate_work_job',
    '_a3_reconnect_work', '_a3_reconnect_source', '_a12_toggle_job_rule',
    '_apply_job_output_rule', '_choose_workflow', '_a8_choose_run_profile',
    '_open_setup', '_edit_storage', '_a2_edit_info', '_change_selected_work_location', '_choose_work_location',
    '_choose_basic_source', '_choose_basic_work', '_a3_accept_source',
    '_a3_accept_work', '_v022_new_draft', '_v022_save_selected_job',
    '_v022_save_joblist', '_a3_new_control', '_a2_save_joblist_as',
    '_a2_choose_joblist', '_a2_label_committed', '_a9_run_selected_subjob',
    '_run_selected', '_continue_job', '_run_ready', '_start_basic_control',
    '_a9_start_subjob_worker', '_a2_start_from_overview',
)


def guard_main_class(cls):
    def wrap(method):
        @wraps(method)
        def guarded(self, *args, **kwargs):
            if blocked(self):
                return False
            return method(self, *args, **kwargs)
        return guarded
    for name in MUTATING_ACTIONS:
        method = getattr(cls, name, None)
        if callable(method):
            setattr(cls, name, wrap(method))
    original = getattr(cls, '_v022_register_current', None)
    if callable(original):
        @wraps(original)
        def register(self, *args, **kwargs):
            if active(self) is None:
                return original(self, *args, **kwargs)
            # Basic's normal selection route flushes an unchanged job before
            # switching. During a reservation it must not rewrite its Work.
            if (getattr(self, '_active_id', None)
                    and not any(getattr(self, name, False) for name in
                                ('_v022_draft', '_basic_selection_edited', '_a2_pending_dirty'))):
                return True
            blocked(self)
            return False
        cls._v022_register_current = register
    original_save = getattr(cls, '_v022_save_joblist_to_existing_file', None)
    if callable(original_save):
        @wraps(original_save)
        def save_selection(self, *args, **kwargs):
            if active(self) is not None:
                # Selection is a transient view change, not a Work write.
                # The owning planner saves its validated changes via the API.
                return True
            return original_save(self, *args, **kwargs)
        cls._v022_save_joblist_to_existing_file = save_selection
    return cls
