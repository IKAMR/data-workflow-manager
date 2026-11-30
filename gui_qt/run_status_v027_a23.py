"""A23: shared live status in Basic, Advanced, both logs and both run views.

The established 500 ms Basic heartbeat renders the same in-memory telemetry
in every view. No second timer, worker, log reader or filesystem scan.
"""
from __future__ import annotations

from app.basic_run_feedback_v0111_a3 import planned_operation_rows
from app.run_status_v027_a23 import RunTelemetry, live_log_caption, operation_label


_CLOCK_HELP = ('Tid siden siste faktiske melding mottatt fra kjøremotoren i denne økten. '
               'En ekstern prosess kan arbeide lenge uten å sende meldinger. '
               'Dette er ikke en kontroll av prosessens levetid eller aktivitet.')


def _text(widget, value):
    if widget.text() != value:
        widget.setText(value)


def _bar(widget, value):
    # No indeterminate animation or synthetic progress when the tool is silent.
    if widget.minimum() != 0 or widget.maximum() != 100:
        widget.setRange(0, 100)
    label = 'Ikke rapportert' if value is None else '%p%'
    if widget.format() != label:
        widget.setFormat(label)
    percent = 0 if value is None else value
    if widget.value() != percent:
        widget.setValue(percent)


def _insert_label(anchor, name, *, before=False):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel
    parent = anchor.parentWidget()
    layout = parent.layout()
    index = layout.indexOf(anchor)
    if index < 0:
        raise RuntimeError('A23: fant ikke forventet statuslayout: ' + name)
    label = QLabel('', parent)
    label.setObjectName(name)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    label.setToolTip(_CLOCK_HELP)
    layout.insertWidget(index if before else index + 1, label)
    label.hide()
    return label


def _mark_history(tree):
    if tree is not None and callable(getattr(tree, 'headerItem', None)):
        header = tree.headerItem()
        if header is not None:
            header.setText(0, 'Tid (historikk)')
            header.setToolTip(0, 'Faktiske tidligere deljobbkjøringer, ikke gjeldende jobbstatus.')


def _show_label(label, text):
    _text(label, text or '')
    label.setVisible(bool(text))


class RunPanel:
    """Separate the existing whole-job bar from the active-operation bar."""

    def __init__(self, summary, overall_bar, name):
        from PySide6.QtWidgets import QProgressBar
        self.summary, self.overall = summary, overall_bar
        self.operation = _insert_label(overall_bar, name + 'Operation')
        parent = overall_bar.parentWidget()
        layout = parent.layout()
        self.operation_bar = QProgressBar(parent)
        self.operation_bar.setObjectName(name + 'OperationProgress')
        self.operation_bar.setRange(0, 100)
        self.operation_bar.setMinimumHeight(14)
        self.operation_bar.setToolTip('Sist rapportert fremdrift for aktiv deljobb, ikke estimert.')
        layout.insertWidget(layout.indexOf(self.operation) + 1, self.operation_bar)
        self.timing = _insert_label(self.operation_bar, name + 'Timing')
        self.operation_bar.hide()

    def render(self, snapshot):
        _show_label(self.operation, snapshot.operation if snapshot else '')
        self.operation_bar.setVisible(snapshot is not None)
        _show_label(self.timing, (snapshot.timing_text + '\nSiste melding: ' + snapshot.last_message)
                    if snapshot else '')
        if snapshot is not None:
            _text(self.summary, snapshot.overall_title)
            _bar(self.overall, snapshot.overall_percent)
            _bar(self.operation_bar, snapshot.operation_percent)
        else:
            # Idle values belong to the established saved-progress view.
            if self.overall.format() != '%p%':
                self.overall.setFormat('%p%')


class LiveStatusPanels:
    def __init__(self, window):
        self.window = window
        self.telemetry = RunTelemetry()
        self._last_snapshot = None
        self.overview = _insert_label(window.progress_label, 'a23OverviewRunStatus')
        self.log = _insert_label(window.job_log_text, 'a23IntegratedLogStatus', before=True)
        self.run = RunPanel(window.run_summary, window.run_progress_bar, 'a23IntegratedRun')
        _mark_history(getattr(window, 'run_history_tree', None))

    def _details(self, job_id):
        if job_id:
            try:
                return self.window.api.job_details(job_id)
            except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
                pass
        return None

    def prepare_basic(self):
        """Keep the old Basic widgets fed from the common clock before rendering."""
        window, state = self.window, self.telemetry
        if not state.live_for(getattr(window, '_basic_job_id', None)):
            window._basic_last_run_signal = None
            window._basic_last_run_message = ''
            window._basic_operation_fraction = None
            return
        details = self._details(state.job_id)
        snap = state.snapshot(state.job_id, details)
        window._basic_last_run_signal = state.last_signal
        window._basic_last_run_message = state.last_message
        window._basic_operation_fraction = state.operation_fraction
        if snap is not None:
            window._basic_operation_index = snap.cursor

    def refresh_plan(self, details=None):
        """Refresh the existing Basic plan tree for the actually selected job.

        Keep selection and scroll position on ticks. The a22 failure_message
        field has priority over the cursor, including after 100% treatment.
        """
        window = self.window
        viewer = getattr(window, '_detached_run_window', None)
        tree = getattr(viewer, '_basic_plan_tree', None)
        if tree is None:
            return
        from PySide6.QtWidgets import QTreeWidgetItem
        job_id = getattr(window, '_active_id', None)
        details = details or self._details(job_id)
        if details is None:
            if tree.topLevelItemCount():
                tree.clear()
            viewer._basic_plan_key = None
            return
        job = details.job
        rows = [(position, operation_label(op_id, name), status, op_id)
                for position, name, status, op_id in planned_operation_rows(
                    details.operations, job.status, job.current_operation)]
        key = (job_id, tuple((position, name, op_id) for position, name, _, op_id in rows))
        if key != viewer._basic_plan_key:
            tree.clear()
            for position, name, status, _ in rows:
                tree.addTopLevelItem(QTreeWidgetItem([str(position), name, status]))
            viewer._basic_plan_key = key
        else:
            for index, (_, _, status, _) in enumerate(rows):
                row = tree.topLevelItem(index)
                if row is not None and row.text(2) != status:
                    row.setText(2, status)

    def attach_run_view(self, viewer):
        # Called after the existing plan/outer-splitter installer. The older
        # Basic layout uses fixed insertion indices 2/3; do not shift them
        # until that plan has been installed.
        if not hasattr(viewer, '_a23_run_panel'):
            viewer._a23_run_panel = RunPanel(viewer.summary, viewer.progress, 'a23DetachedRun')
            _mark_history(getattr(viewer, 'history_tree', None))

    def _basic(self, snapshot):
        if snapshot is None:
            return
        w = self.window
        # Reuse the existing Basic strip, including its actual-signal clock.
        # Keep a single rendering path for unknown progress (not a spinner).
        for label, value in (
            ('basic_pinned_status', snapshot.overall_title),
            ('basic_pinned_operation', snapshot.operation + '  |  Start: '
             + snapshot.started_at + '  |  Kjøretid: ' + snapshot.operation_elapsed),
            ('basic_pinned_elapsed', snapshot.since_signal),
            ('basic_pinned_message', 'Siste melding: ' + snapshot.last_message),
            ('basic_active_operation', snapshot.operation),
            ('basic_activity', snapshot.timing_text + '\nSiste melding: ' + snapshot.last_message),
        ):
            widget = getattr(w, label, None)
            if widget is not None:
                _text(widget, value)
        for name, value in (
            ('basic_progress', snapshot.overall_percent),
            ('basic_pinned_progress', snapshot.overall_percent),
            ('basic_operation_progress', snapshot.operation_percent),
            ('basic_pinned_operation_progress', snapshot.operation_percent),
        ):
            widget = getattr(w, name, None)
            if widget is not None:
                _bar(widget, value)
        if hasattr(w, 'basic_pinned_elapsed'):
            w.basic_pinned_elapsed.setToolTip(_CLOCK_HELP)

    def after_event(self, event):
        """Undo the old single-bar update before the GUI can repaint.

        High-frequency progress events use cached aggregate progress; state
        and start/finish events refresh from the authoritative JobDetails.
        """
        kind = str(getattr(event, 'kind', '') or '')
        if kind in ('run.started', 'run.state', 'run.finished', 'run.error',
                    'subjob.started', 'subjob.finished', 'subjob.error'):
            self.refresh()
        elif kind in ('run.progress', 'subjob.progress'):
            snap = self._last_snapshot
            active_id = getattr(self.window, '_active_id', None)
            if (snap is None or snap.job_id != active_id
                    or not self.telemetry.live_for(active_id)):
                if self.telemetry.live_for(active_id):
                    self.refresh()
                return
            _text(self.run.summary, snap.overall_title)
            _bar(self.run.overall, snap.overall_percent)
            viewer = getattr(self.window, '_detached_run_window', None)
            if viewer is not None and hasattr(viewer, '_a23_run_panel'):
                _text(viewer._a23_run_panel.summary, snap.overall_title)
                _bar(viewer._a23_run_panel.overall, snap.overall_percent)

    def refresh(self):
        window = self.window
        active_id = getattr(window, '_active_id', None)
        viewer = getattr(window, '_detached_run_window', None)
        live = self.telemetry.live_for(active_id)
        # Reuse this JobDetails snapshot for the visible panels and plan.
        # No operation-history/log reads in the status renderer.
        details = self._details(active_id) if live or viewer is not None else None
        snapshot = self.telemetry.snapshot(active_id, details)
        self._last_snapshot = snapshot
        _show_label(self.overview, (('Separat deljobb kjører – hovedjobbens status beholdes.\n'
                                    if snapshot.run_kind == 'subjob' else '')
                                    + snapshot.operation_text + '\n' + snapshot.timing_text
                                    + '\nSiste melding: ' + snapshot.last_message) if snapshot else '')
        combo = window.job_run_combo
        options = getattr(window, '_job_log_last_options', ()) or ()
        _show_label(self.log, live_log_caption(snapshot, combo.currentData(), options)
                    if snapshot else '')
        self.run.render(snapshot)
        log_viewer = getattr(window, '_detached_log_window', None)
        if log_viewer is not None:
            if not hasattr(log_viewer, '_a23_log_status'):
                log_viewer._a23_log_status = _insert_label(
                    log_viewer.log_text, 'a23DetachedLogStatus', before=True)
            _show_label(log_viewer._a23_log_status,
                        live_log_caption(snapshot, log_viewer.run_combo.currentData(), options)
                        if snapshot else '')
        if viewer is not None:
            if hasattr(viewer, '_a23_run_panel'):
                viewer._a23_run_panel.render(snapshot)
            self.refresh_plan(details)
        if self.telemetry.live_for(getattr(window, '_basic_job_id', None)):
            # Basic and Advanced follow the same live job across mode switches.
            basic = snapshot if active_id == self.telemetry.job_id else self.telemetry.snapshot(
                self.telemetry.job_id, self._details(self.telemetry.job_id))
            self._basic(basic)
        elif not self.telemetry.active:
            # Do not carry the unknown-progress format into the next idle job.
            for name in ('basic_progress', 'basic_pinned_progress'):
                bar = getattr(window, name, None)
                if bar is not None and bar.format() != '%p%':
                    bar.setFormat('%p%')


def install_live_status(window):
    """Skip older headless startup doubles, which have no actual Qt panels."""
    required = ('progress_label', 'job_log_text', 'job_run_combo', 'run_summary',
                'run_progress_bar', '_basic_timer')
    if not all(hasattr(window, name) for name in required):
        return None
    if not all(callable(getattr(getattr(window, name), 'parentWidget', None))
               for name in required[:-1]):
        return None
    return LiveStatusPanels(window)
