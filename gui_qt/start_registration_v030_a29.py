"""Resolve job-list persistence before freezing an ordinary start request.

Save is not a resource measurement or execution approval. Keep the choice
scoped to one request, including the explicit Basic 'run without file'.
"""
from __future__ import annotations


def choose_joblist(window):
    """Return True on explicit save/continue, False on cancellation."""
    window._a3_run_without_joblist = False
    if window.api.workspace().job_list_path:
        return True
    if not getattr(window, '_basic_active', False):
        return bool(window._save())
    from PySide6.QtWidgets import QMessageBox
    return basic_choice(window, QMessageBox)


def basic_choice(window, messagebox):
    # The messagebox is injectable for the existing headless Basic tests.
    buttons = messagebox.StandardButton
    decision = messagebox.question(
        window, 'Lagre jobbliste?',
        'Vil du lagre jobblisten før kontrollen starter?\n\n'
        'Ja: Velg fil og lagre.\n'
        'Nei: Kjør uten jobblistefil; Work-resultatene lagres likevel.\n'
        'Avbryt: Ikke start kontrollen.',
        buttons.Yes | buttons.No | buttons.Cancel, buttons.Yes)
    if decision == buttons.Yes:
        return bool(window._save_as())
    if decision == buttons.No:
        window._a3_run_without_joblist = True
        return True
    return False


def prepare_start(window, jobs):
    """Allow only the app's own first-save path transition, not a new job."""
    from app.resource_survey_v027_a59 import scope
    from .run_planning_v027_a58 import approval_changes, _warning
    try:
        before = scope(window.api)
        original_active = getattr(window, '_active_id', None)
        if any(jid not in {t.job_id for t in before.targets} for jid, _, _ in jobs):
            raise ValueError('Valgt jobb finnes ikke i jobblisten.')
        if not choose_joblist(window):
            return False
        after = scope(window.api)
        # save_job_list does not emit an invalidating event. A replacement
        # list, plan change, or other explicit mutation during Save As does.
        changes = approval_changes(before.path, before.targets, before.limits,
            before.policy, after.path, after.targets, after.limits, after.policy,
            allow_path=(before.path is None))
        if before.generation != after.generation:
            changes.append('Jobbgrunnlaget ble oppdatert under lagringsvalget.')
        if original_active != getattr(window, '_active_id', None):
            changes.append('Aktiv jobb ble byttet under lagringsvalget.')
        if changes:
            _warning(window, '\n'.join(changes) +
                     '\nKontroller valgt jobb og start ressursvurderingen på nytt.')
            return False
        window._a29_save_checked = True
        return True
    except (OSError, ValueError, RuntimeError) as exc:
        _warning(window, exc)
        return False


def offer_reinspection(window, issues):
    """Offer one new review for the same unchanged job identities/start flags.

    A changed list, cursor, status or replaced Job must return to selection.
    """
    path, old, _, _ = window._a58_approved
    current_path, current = window.api.planning_targets()
    if path != current_path or len(old) != len(current):
        return False
    for a, b in zip(old, current):
        if (a.job_id, a.status, a.cursor, a.progress) != (b.job_id, b.status, b.cursor, b.progress):
            return False
        if a.uid != b.uid:
            require = getattr(window.api, '_require_job', None)
            if not callable(require) or a.uid != f'draft:{id(require(a.job_id))}':
                return False
    from PySide6.QtWidgets import QMessageBox
    return QMessageBox.question(window, 'Ny ressursvurdering',
        '\n'.join(issues) + '\n\nIngen kontroll er startet. Gjøre ny vurdering av samme jobber nå?',
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.Yes) == QMessageBox.StandardButton.Yes
