"""A23 regression contracts; no archive or native Qt wheel needed."""
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import patch
import sys
import unittest

from app.run_status_v027_a23 import RunTelemetry, history_rows, live_log_caption, operation_label
from gui_qt.run_status_v027_a23 import LiveStatusPanels, install_live_status

ROOT = Path(__file__).resolve().parents[1]


class Clock:
    value = 100.0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


def make_details(job_id='JOB-001', cursor=4, failure=False):
    specs = [('metadata_inventory', 'Metadataoversikt'),
             ('validate_xml_schema', 'Valider XML mot XSD'),
             ('analyse_arkivstruktur', 'Analyse arkivstruktur.xml'),
             ('run_noark5_xpath_tests_2026', 'Noark 5 XPath-tester 2026'),
             ('arkade5_noark5_test', 'Arkade 5 – Noark 5-test'),
             ('siegfried_pronom_identification', 'Siegfried – PRONOM filidentifikasjon'),
             ('arkade5_pronom_analysis', 'Arkade 5 – PRONOM-analyse'),
             ('import_arkade5_reports', 'Finn/importer Arkade 5-resultater'),
             ('build_noark5_canonical_evidence', 'Kanonisk Noark 5-evidens [A210]'),
             ('analyze_noark5_external_evidence', 'Koble Arkade/Siegfried-evidens [A220]'),
             ('audit_noark5_evidence', 'Kontroller evidensdekning [A230]'),
             ('compose_noark5_views', 'Noark 5 views/compositions'),
             ('build_noark5_depot_report', 'Noark 5 depotvalideringsrapport'),
             ('build_noark5_qa_draft', 'Forbered KS-grunnlag (utkast) [A260]')]
    return NS(job=NS(job_id=job_id, status='Kjører', progress=cursor/14,
                     current_operation=cursor, operation_count=14),
              operations=tuple(NS(position=i, operation_id=op_id, name=name,
                                  completed=i <= cursor and not (failure and i == 5),
                                  failure_message='Access denied' if failure and i == 5 else '')
                               for i, (op_id, name) in enumerate(specs, 1)))


def event(kind, job_id='JOB-001', message='', progress=None):
    return NS(kind=kind, job_id=job_id, message=message, progress=progress)


def tracker(clock):
    return RunTelemetry(monotonic=clock, wall_clock=lambda: datetime(
        2026, 11, 28, 12, 0, 25, tzinfo=timezone.utc))


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.state = tracker(self.clock)
        self.details = make_details()

    def start(self):
        self.state.observe(event('run.started'))
        self.state.observe(event('run.log', message='START: Arkade 5 – Noark 5-test'))
        self.state.observe(event('run.progress', message='Arkade 5: starter', progress=.05))

    def snapshot(self):
        return self.state.snapshot('JOB-001', self.details)

    def test_29_percent_job_and_5_percent_operation(self):
        self.start()
        s = self.snapshot()
        self.assertEqual((s.overall_percent, s.operation_percent), (29, 5))
        self.assertEqual((s.cursor, s.total, s.operation_position), (4, 14, 5))
        self.assertIn('[A150]', s.operation)
        self.assertEqual(s.started_at, '12:00:25')

    def test_refresh_and_state_do_not_reset_actual_message_clock(self):
        self.start()
        self.clock.advance(132)
        self.state.observe(event('run.state', message='Workflow fortsetter', progress=4/14))
        self.state.observe(event('run.cancel_requested', message='Stopp forespurt'))
        first = self.snapshot()
        self.assertEqual(first.since_signal, '00:02:12')
        self.assertEqual(first.operation_elapsed, '00:02:12')
        self.clock.advance(7)
        self.assertEqual(self.snapshot().since_signal, '00:02:19')
        self.assertEqual(self.snapshot().operation_percent, 5)

    def test_actual_stdout_updates_signal_not_operation_start(self):
        self.start()
        self.clock.advance(120)
        self.state.observe(event('run.log', message='[Arkade 5/stdout] test running'))
        self.clock.advance(4)
        s = self.snapshot()
        self.assertEqual(s.since_signal, '00:00:04')
        self.assertEqual(s.operation_elapsed, '00:02:04')
        self.assertEqual(s.last_message, 'Mottar kjørelogg fra Arkade 5.')
        self.assertEqual(s.operation_percent, 5)

    def test_unknown_progress_and_unrelated_job_never_fabricate_progress(self):
        self.state.observe(event('run.started'))
        self.state.observe(event('run.log', message='START: Arkade 5 – Noark 5-test'))
        self.clock.advance(10)
        self.state.observe(event('run.progress', 'JOB-002', message='Other job', progress=.9))
        self.state.observe(event('run.progress', message='', progress=float('nan')))
        self.assertIsNone(self.snapshot().operation_percent)
        self.assertEqual(self.snapshot().since_signal, '00:00:10')
        self.assertIsNone(self.state.snapshot('JOB-002', make_details('JOB-002')))

    def test_valid_blank_progress_updates_measurement_but_not_message_clock(self):
        self.start()
        self.clock.advance(10)
        self.state.observe(event('run.progress', message='', progress=.75))
        self.assertEqual(self.snapshot().since_signal, '00:00:10')
        self.assertEqual(self.snapshot().operation_percent, 75)

    def test_new_operation_resets_only_operation_clock_and_fraction(self):
        self.start()
        self.clock.advance(240)
        self.state.observe(event('run.log', message='FEIL: Arkade 5 – Noark 5-test'))
        self.clock.advance(3)
        self.details = make_details(cursor=5, failure=True)
        self.assertIn('Siste deljobb 5/14', self.snapshot().operation)
        self.assertEqual(self.snapshot().operation_elapsed, '00:04:00')
        self.state.observe(event('run.log', message='START: Siegfried – PRONOM filidentifikasjon'))
        self.assertEqual(self.snapshot().overall_percent, 36)
        self.assertIn('6/14: [A140]', self.snapshot().operation)
        self.assertIsNone(self.snapshot().operation_percent)
        self.assertEqual(self.snapshot().operation_elapsed, '00:00:00')

    def test_finish_and_next_job_no_stale_signal(self):
        self.start()
        self.clock.advance(300)
        self.state.observe(event('run.finished', progress=1.0))
        self.assertIsNone(self.snapshot())
        self.state.observe(event('run.started', 'JOB-003'))
        s = self.state.snapshot('JOB-003', make_details('JOB-003', cursor=0))
        self.assertIsNone(s.operation_percent)
        self.assertEqual(s.since_signal, '00:00:00')
        self.assertEqual(s.started_at, '--:--:--')
        self.assertIsNone(self.snapshot())

    def test_separate_subjob_does_not_change_parent_progress(self):
        self.details = make_details(cursor=14)
        self.state.observe(event('subjob.started', message='Deljobb 6: Siegfried – PRONOM filidentifikasjon'))
        self.state.observe(event('subjob.log', message='SELEKTIV GJENKJØRING: operasjon 6 av 14 - Siegfried – PRONOM filidentifikasjon [siegfried_pronom_identification]'))
        self.state.observe(event('subjob.progress', message='Siegfried: 2 av 10', progress=.2))
        s = self.snapshot()
        self.assertIn('Separat deljobb', s.overall_title)
        self.assertEqual((s.overall_percent, s.operation_percent), (100, 20))
        self.assertIn('[A140]', s.operation)
        self.state.observe(event('subjob.finished', message='OK', progress=1.0))
        self.assertIsNone(self.snapshot())

    def test_historical_log_never_mislabeled_live(self):
        self.start()
        s = self.snapshot()
        runs = [('new', 'running'), ('old', 'finished')]
        self.assertEqual(live_log_caption(s, 'new', runs), s.compact_text)
        self.assertIn('ikke status for valgt logg', live_log_caption(s, 'old', runs))
        self.assertIn('ikke status for valgt logg', live_log_caption(s, 'old', [('old', 'finished')]))

    def test_history_numbers_are_stable_not_workflow_positions(self):
        rows = [('time', 'Siegfried', 'Arbeidsflyt', 'Gjennomført', '4', 'run', 'siegfried_pronom_identification')]
        changed = history_rows(rows)
        self.assertEqual(changed[0][1], '[A140] Siegfried')
        self.assertEqual(changed[0][2:], rows[0][2:])
        self.assertEqual(operation_label('build_noark5_qa_draft', 'KS [A260]'), '[A260] KS')
        self.assertEqual(operation_label('unknown', 'Egendefinert'), 'Egendefinert')
        self.assertEqual(operation_label('arkade5_noark5_test', '[A150] Arkade'), '[A150] Arkade')


# Small UI doubles implement only Qt's public widget/layout contract. No global
# Qt monkeypatch survives a test; the real Windows integration is separate.
class Layout:
    def __init__(self):
        self.widgets = []

    def indexOf(self, widget):
        return self.widgets.index(widget) if widget in self.widgets else -1

    def insertWidget(self, index, widget):
        self.widgets.insert(index, widget)


class Parent:
    def __init__(self):
        self.content = Layout()

    def layout(self):
        return self.content


class Label:
    def __init__(self, text='', parent=None):
        self._text, self._parent, self.visible = text, parent, True
        self._tooltip = ''

    def parentWidget(self): return self._parent
    def text(self): return self._text
    def setText(self, value): self._text = value
    def setObjectName(self, name): self.name = name
    def setWordWrap(self, _value): pass
    def setTextFormat(self, _value): pass
    def setTextInteractionFlags(self, _value): pass
    def setToolTip(self, value): self._tooltip = value
    def hide(self): self.visible = False
    def setVisible(self, value): self.visible = value


class Bar(Label):
    def __init__(self, parent=None):
        super().__init__('', parent)
        self._range, self._value, self._format = (0, 100), 0, '%p%'
    def minimum(self): return self._range[0]
    def maximum(self): return self._range[1]
    def setRange(self, low, high): self._range = (low, high)
    def value(self): return self._value
    def setValue(self, value): self._value = value
    def format(self): return self._format
    def setFormat(self, value): self._format = value
    def setMinimumHeight(self, _value): pass


class Row:
    def __init__(self, values): self.values = values
    def text(self, col): return self.values[col]
    def setText(self, col, value): self.values[col] = value


class Tree:
    def __init__(self): self.rows = []; self.clears = 0
    def clear(self): self.rows = []; self.clears += 1
    def topLevelItemCount(self): return len(self.rows)
    def topLevelItem(self, index): return self.rows[index]
    def addTopLevelItem(self, row): self.rows.append(row)


def mount(*types):
    p = Parent()
    widgets = [t(parent=p) for t in types]
    p.content.widgets.extend(widgets)
    return widgets


class PanelTests(unittest.TestCase):
    def setUp(self):
        qt = ModuleType('PySide6.QtCore')
        qt.Qt = NS(TextInteractionFlag=NS(TextSelectableByMouse=1), TextFormat=NS(PlainText=1))
        widgets = ModuleType('PySide6.QtWidgets')
        widgets.QLabel, widgets.QProgressBar, widgets.QTreeWidgetItem = Label, Bar, Row
        mock = patch.dict(sys.modules, {'PySide6.QtCore': qt, 'PySide6.QtWidgets': widgets})
        mock.start()
        self.addCleanup(mock.stop)
        self.clock = Clock()
        self.details = make_details()
        self.w = NS(_active_id='JOB-001', _basic_job_id='JOB-001', _basic_timer=object(),
                    _job_log_last_options=(('new', 'running'), ('old', 'finished')),
                    api=NS(job_details=lambda _: self.details), _detached_run_window=None,
                    _detached_log_window=None)
        self.w.progress_label, = mount(Label)
        self.w.job_log_text, self.w.job_run_combo = mount(Label, Label)
        self.w.job_run_combo.currentData = lambda: 'new'
        self.w.run_summary, self.w.run_progress_bar = mount(Label, Bar)
        for n in ('basic_pinned_status', 'basic_pinned_operation', 'basic_pinned_elapsed',
                  'basic_pinned_message', 'basic_active_operation', 'basic_activity'):
            setattr(self.w, n, Label())
        for n in ('basic_progress', 'basic_pinned_progress', 'basic_operation_progress',
                  'basic_pinned_operation_progress'):
            setattr(self.w, n, Bar())
        self.panels = install_live_status(self.w)
        self.panels.telemetry = tracker(self.clock)
        self.panels.telemetry.observe(event('run.started'))
        self.panels.telemetry.observe(event('run.log', message='START: Arkade 5 – Noark 5-test'))
        self.panels.telemetry.observe(event('run.progress', message='Arkade 5: starter', progress=.05))

    def attach(self):
        self.w._detached_run_window = NS(_basic_plan_tree=Tree(), _basic_plan_key=None)
        v = self.w._detached_run_window
        v.summary, v.progress = mount(Label, Bar)
        self.panels.attach_run_view(v)
        log = NS()
        log.log_text, log.run_combo = mount(Label, Label)
        log.run_combo.currentData = lambda: 'old'
        self.w._detached_log_window = log
        return v, log

    def test_all_views_share_same_clock_and_distinct_bars(self):
        v, log = self.attach()
        self.clock.advance(132)
        self.panels.prepare_basic()
        self.panels.refresh()
        for label in (self.panels.overview, self.panels.log, self.panels.run.timing,
                      v._a23_run_panel.timing, log._a23_log_status):
            self.assertIn('00:02:12', label.text())
        self.assertEqual(self.w.basic_pinned_elapsed.text(), '00:02:12')
        self.assertEqual(self.w.run_progress_bar.value(), 29)
        self.assertEqual(v.progress.value(), 29)
        self.assertEqual(self.panels.run.operation_bar.value(), 5)
        self.assertEqual(v._a23_run_panel.operation_bar.value(), 5)
        self.assertEqual(self.w.basic_pinned_operation_progress.value(), 5)
        self.assertIn('ikke status for valgt logg', log._a23_log_status.text())
        self.assertIn('[A150]', v._basic_plan_tree.rows[4].text(1))
        self.assertIn('[A140]', v._basic_plan_tree.rows[5].text(1))
        self.assertEqual(v._basic_plan_tree.rows[4].text(2), 'Kjører')

    def test_old_event_handler_cannot_leave_operation_percent_in_job_bar(self):
        v, _ = self.attach()
        self.panels.refresh()
        self.w.run_progress_bar.setValue(8)
        v.progress.setValue(8)
        e = event('run.progress', message='Actual progress', progress=.08)
        self.panels.telemetry.observe(e)
        self.panels.after_event(e)
        self.assertEqual((self.w.run_progress_bar.value(), v.progress.value()), (29, 29))
        self.panels.refresh()
        self.assertEqual(self.panels.run.operation_bar.value(), 8)

    def test_plan_preserves_a22_failure_and_does_not_rebuild_on_ticks(self):
        v, _ = self.attach()
        self.panels.refresh()
        n = v._basic_plan_tree.clears
        self.details = make_details(cursor=5, failure=True)
        self.panels.refresh()
        self.assertEqual(v._basic_plan_tree.clears, n)
        self.assertEqual(v._basic_plan_tree.rows[4].text(2), 'Teknisk feil')
        self.assertEqual(v._basic_plan_tree.rows[5].text(2), 'Kjører')

    def test_detach_redock_mode_switch_and_finish_keep_clock_consistent(self):
        self.attach()
        self.clock.advance(60)
        self.panels.refresh()
        self.w._detached_run_window = self.w._detached_log_window = None
        self.w._basic_job_id = None
        self.panels.prepare_basic()
        self.clock.advance(61)
        self.w._basic_job_id = 'JOB-001'
        v, _ = self.attach()
        self.panels.prepare_basic()
        self.panels.refresh()
        self.assertEqual(self.w.basic_pinned_elapsed.text(), '00:02:01')
        self.assertIn('00:02:01', v._a23_run_panel.timing.text())
        self.panels.telemetry.observe(event('run.finished', progress=1.0))
        self.panels.refresh()
        self.assertFalse(self.panels.overview.visible)
        self.assertFalse(self.panels.run.operation_bar.visible)
        self.assertFalse(v._a23_run_panel.timing.visible)

    def test_no_live_status_in_wrong_selected_job_or_legacy_startup_double(self):
        self.w._active_id = 'JOB-002'
        self.panels.refresh()
        self.assertFalse(self.panels.overview.visible)
        self.assertFalse(self.panels.log.visible)
        self.assertIsNone(install_live_status(NS()))

    def test_entry_points_use_existing_timer_and_both_event_paths(self):
        source = (ROOT / 'gui_qt/main_v025_a1.py').read_text(encoding='utf-8')
        self.assertIn('install_live_status(self)', source)
        self.assertEqual(source.count('panels.telemetry.observe(event)'), 2)
        self.assertIn('panels.prepare_basic()', source)
        self.assertIn('panels.attach_run_view(viewer)', source)
        self.assertIn('history_rows(super()._a11_history_display_rows())', source)
        self.assertNotIn('QTimer(', (ROOT/'gui_qt/run_status_v027_a23.py').read_text(encoding='utf-8'))
        dialog = (ROOT / 'gui_qt/main_v025_a3.py').read_text(encoding='utf-8')
        self.assertIn('blokkerende feil, avbrudd eller kontrollpunkt', dialog)


if __name__ == '__main__':
    unittest.main()
