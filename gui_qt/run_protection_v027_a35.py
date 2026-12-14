"""Session-scoped protection in both Qt modes; no changes to Source/Work.

Unlocking is explicit and scoped to the selected durable job, not the job list.
Selecting another job or starting a run discards permission. Selective repairs
remain available through the existing a24 preview and confirmation dialog.
"""
from __future__ import annotations

from app.run_protection_v027_a35 import completed_job, pending_operation, status_text
from gui_qt.run_buttons_v030_a27 import set_changed, set_visible

HELP = ('Kjøregrunnlaget er låst. Nye kjøringer kan gjøre tidligere evidens, '
        'rapporter og faglige vurderinger utdaterte. Historiske merknader skal '
        'beholdes og må eventuelt kvalitetssikres mot nytt grunnlag.')


def _selected(window):
    try:
        if getattr(window, '_basic_active', False) and (
                getattr(window, '_v022_draft', False) or
                getattr(window, '_basic_job_id', None) != getattr(window, '_active_id', None)):
            return None, None
        jid = getattr(window, '_active_id', None)
        if not jid:
            return None, None
        job = window.api._require_job(jid)
        key = (str(window.api.workspace().job_list_path), jid,
               str(getattr(job, 'job_uid', '') or ''))
        return job, key
    except (AttributeError, KeyError, RuntimeError, ValueError):
        return None, None


def _busy(window):
    return bool(getattr(window, '_worker', None) is not None or window.api.running
                or getattr(window, '_job_controls_running', False))


def is_locked(window):
    if not getattr(window, '_a35_ready', False):
        return False
    job, key = _selected(window)
    return completed_job(job) and getattr(window, '_a35_unlocked', None) != key


def guard_change(window):
    if not is_locked(window):
        return True
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.information(window, 'Kjøregrunnlag låst', HELP +
                            '\nBruk Lås opp kjøregrunnlag først.')
    return False


def _toggle(window):
    from PySide6.QtWidgets import QMessageBox
    job, key = _selected(window)
    if _busy(window) or not completed_job(job):
        return
    if not is_locked(window):
        window._a35_unlocked = None
    else:
        answer = QMessageBox.question(window, 'Lås opp kjøregrunnlag',
            f'{job.job_id}: {HELP}\n\nLås opp denne jobben i denne økten?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes or _selected(window)[1] != key:
            return
        window._a35_unlocked = key
    window._refresh(force=True)
    window._sync_basic_status()
    refresh(window)


def _aftercare(window):
    job, _ = _selected(window)
    if job is None or _busy(window):
        return
    op = pending_operation(job)
    if op:
        from gui_qt.additional_subjobs_v027_a14 import AdditionalSubjobsDialog
        AdditionalSubjobsDialog(window, selected_operation=op,
                                selected_job_id=job.job_id).exec()


def install(window):
    if getattr(window, '_a35_ready', False):
        return
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout
    window._a35_unlocked = None
    window._a35_key = None
    window._a35_disabled = {}
    window._a35_ready = True
    window._a35_lock_action = QAction('Lås opp kjøregrunnlag…', window)
    window._a35_lock_action.triggered.connect(lambda: _toggle(window))
    window._a35_aftercare_action = QAction('Fullfør gjenstående etterkontroll…', window)
    window._a35_aftercare_action.triggered.connect(lambda: _aftercare(window))
    for top in window.menuBar().actions():
        menu = top.menu()
        if menu and menu.title().replace('&', '').strip() == 'Kjør':
            menu.addAction(window._a35_lock_action)
            menu.addAction(window._a35_aftercare_action)
            break
    group = getattr(window, '_a2_step_groups', {}).get('run')
    if group is not None and group.layout() is not None:
        row = QHBoxLayout()
        window._a35_lock_button = QPushButton('Lås opp kjøregrunnlag…', group)
        window._a35_lock_button.clicked.connect(lambda: _toggle(window))
        window._a35_aftercare_button = QPushButton('Fullfør gjenstående etterkontroll…', group)
        window._a35_aftercare_button.clicked.connect(lambda: _aftercare(window))
        row.addWidget(window._a35_lock_button)
        row.addWidget(window._a35_aftercare_button)
        group.layout().addLayout(row)
        window._a36_basic_status = QLabel('', group)
        window._a36_basic_status.setWordWrap(True)
        group.layout().insertWidget(0, window._a36_basic_status)
    anchor = getattr(window, 'progress_label', None)
    if anchor is not None and anchor.parentWidget() is not None:
        parent = anchor.parentWidget()
        layout = parent.layout()
        if layout is not None:
            label = QLabel('', parent)
            label.setWordWrap(True)
            layout.insertWidget(layout.indexOf(anchor) + 1, label)
            window._a35_advanced_status = label
            row = QHBoxLayout()
            window._a36_advanced_lock = QPushButton('Lås opp kjøregrunnlag…', parent)
            window._a36_advanced_lock.clicked.connect(lambda: _toggle(window))
            window._a36_advanced_aftercare = QPushButton('Fullfør gjenstående etterkontroll…', parent)
            window._a36_advanced_aftercare.clicked.connect(lambda: _aftercare(window))
            row.addWidget(window._a36_advanced_lock)
            row.addWidget(window._a36_advanced_aftercare)
            layout.insertLayout(layout.indexOf(label) + 1, row)
    refresh(window)


def _controls(window):
    names = ('run_action', 'overview_run', 'basic_run_button', 'reset_action',
             'overview_reset', 'basic_reset_button', 'workflow_preset_button',
             'workflow_checkpoint_button', 'storage_edit_button',
             'storage_change_work', 'overview_change_work', 'relink_work_action',
             'relink_source_action', 'a8_basic_profiles_button', 'a6_basic_order_button',
             'a7_prepare_button', 'basic_choose_source', 'basic_choose_work',
             'basic_source_path', 'basic_work_path')
    controls = [getattr(window, name, None) for name in names]
    controls += list(getattr(window, 'basic_option_checks', {}).values())
    controls += list(getattr(window, '_a15_more_actions', {}).values())
    return [control for control in controls if control is not None]


def prepare_refresh(window):
    """Restore our own disables BEFORE ordinary GUI availability is evaluated."""
    if not getattr(window, '_a35_ready', False):
        return
    _, key = _selected(window)
    if not _busy(window) and (key != window._a35_key or not is_locked(window)):
        saved = window._a35_disabled
        for control in list(saved):
            control.setEnabled(True)
        saved.clear()


def refresh(window):
    if not getattr(window, '_a35_ready', False):
        return
    job, key = _selected(window)
    busy = _busy(window)
    if key != window._a35_key or busy:
        window._a35_unlocked = None
        window._a35_key = key
    locked = is_locked(window)
    saved = window._a35_disabled
    if locked:
        for control in _controls(window):
            if control.isEnabled():
                saved[control] = True
                control.setEnabled(False)
    text = ('Kjøregrunnlag låst – hovedjobb historisk fullført.' if locked else
            'Kjøregrunnlag midlertidig opplåst.' if completed_job(job) else '')
    if job is not None:
        text = '\n'.join(v for v in (text, status_text(job)) if v)
    for name in ('_a35_advanced_status', '_a15_aftercare_status'):
        control = getattr(window, name, None)
        if control is not None:
            set_changed(control, 'text', 'setText', text)
            set_visible(control, bool(text))
    for name in ('_a35_lock_button', '_a35_lock_action', '_a36_advanced_lock'):
        control = getattr(window, name, None)
        if control is not None:
            set_visible(control, completed_job(job))
            control.setEnabled(completed_job(job) and not busy)
            control.setText('Lås opp kjøregrunnlag…' if locked else 'Lås kjøregrunnlag')
    for name in ('_a35_aftercare_button', '_a35_aftercare_action', '_a36_advanced_aftercare'):
        control = getattr(window, name, None)
        if control is not None:
            available = job is not None and bool(pending_operation(job))
            set_visible(control, available)
            control.setEnabled(available and not busy)

    from gui_qt.aftercare_status_v027_a36 import refresh as refresh_aftercare_status
    refresh_aftercare_status(window, job)

