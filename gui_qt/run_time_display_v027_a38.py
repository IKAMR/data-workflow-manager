"""Local display of the actual RunLogInfo.started_at value.

The original Work log, UTC fields, run ID, selection and caching semantics
are unchanged. The active main-window class only overrides construction of
log selector labels; keep the inherited log reader and detached mirror.
"""
from __future__ import annotations

from app.subjob_history_v018_a9 import format_run_timestamp


def run_label(run):
    category = 'Deljobb: ' + (
        str(getattr(run, 'operation_name', '') or '')
        or str(getattr(run, 'operation_id', '') or '')
    ) if getattr(run, 'run_kind', 'workflow') == 'subjob' else 'Arbeidsflyt'
    return f'{format_run_timestamp(run.started_at)}  ·  {category}  ·  {run.status}'


def extend_run_time_display(base):
    """Install before main-window construction; do not load native Qt here."""
    if (getattr(base, '_a38_local_run_time', False)
            or not callable(getattr(base, '_a8_refresh_job_log', None))
            or not callable(getattr(base, '_a9_sync_detached_log_choices', None))):
        return base

    class DwmMainWindowV38(base):
        _a38_local_run_time = True

        def _a8_refresh_job_log(self, *, force: bool = False):
            # Same selection and cache contract as main_window.py. Do not parse
            # an execution time from the run ID: read the actual stored time.
            job_id = self._active_id
            if not job_id:
                self._job_log_selected_job = None
                self._job_log_last_options = ()
                self.job_run_combo.blockSignals(True)
                self.job_run_combo.clear()
                self.job_run_combo.blockSignals(False)
                self.job_log_text.setPlainText('Velg en jobb for å se kjøreloggen.')
                self._a9_sync_detached_log_choices()
                return
            workspace = self.api.workspace()
            view = next((row for row in workspace.jobs if row.job_id == job_id), None)
            key = (workspace.job_list_path or '', job_id,
                   str(view.effective_work_operations or '') if view else '')
            try:
                runs = self.api.run_log_history(job_id)
                legacy_text = self.api.saved_job_log(job_id)
            except Exception as exc:
                self.job_log_text.setPlainText('Kan ikke hente jobblogg: ' + str(exc))
                return
            options = tuple((run.run_id, run.status) for run in runs)
            if legacy_text:
                options += (('__legacy__', 'saved'),)
            job_changed = key != self._job_log_selected_job
            changed = options != self._job_log_last_options
            if job_changed or changed:
                previous = self.job_run_combo.currentData() if not job_changed else None
                self.job_run_combo.blockSignals(True)
                try:
                    self.job_run_combo.clear()
                    for run in runs:
                        self.job_run_combo.addItem(run_label(run), run.run_id)
                    if legacy_text:
                        self.job_run_combo.addItem('Eldre loggoppføringer fra jobblisten', '__legacy__')
                    wanted = (
                        options[0][0] if options and changed and self._a8_live_job == job_id
                        else previous if previous != '__legacy__' and any(item[0] == previous for item in options)
                        else (options[0][0] if options else None)
                    )
                    if wanted is not None:
                        idx = self.job_run_combo.findData(wanted)
                        self.job_run_combo.setCurrentIndex(max(0, idx))
                finally:
                    self.job_run_combo.blockSignals(False)
                self._job_log_selected_job = key
                self._job_log_last_options = options
            if force or job_changed or changed:
                self._a8_show_selected_run()
            self._a9_sync_detached_log_choices()
            # The original ISO timestamps in the log body intentionally remain
            # untouched, so copied log text still matches Work byte for byte.
            tip = ('Kjøringslisten viser lokal tid. Original loggtekst beholdes '
                   'med lagrede tidsstempler (UTC når offset er +00:00).')
            if hasattr(self.job_run_combo, 'setToolTip'):
                self.job_run_combo.setToolTip(tip)
            viewer = getattr(self, '_detached_log_window', None)
            combo = getattr(viewer, 'run_combo', None)
            if hasattr(combo, 'setToolTip'):
                combo.setToolTip(tip)

    from gui_qt.basic_status_v027_a39 import extend_basic_status_v39
    from gui_qt.status_emphasis_v027_a40 import extend_status_v40
    from gui_qt.presentation_v027_a42 import extend_presentation_a42
    from gui_qt.overview_status_v027_a43 import extend_overview_status_a43
    return extend_overview_status_a43(extend_presentation_a42(extend_status_v40(extend_basic_status_v39(DwmMainWindowV38))))
