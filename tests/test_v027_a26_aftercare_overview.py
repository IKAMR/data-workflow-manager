"""A26 regression: cross-job Work status, read-only UI and safe Basic follow."""
from __future__ import annotations

from pathlib import Path
from threading import Lock
from types import SimpleNamespace
import unittest

from app.aftercare_overview_v027_a26 import (
    STATE_KEY, aftercare_rows, overview_summary, operation_code,
    should_sync_basic_job,
)
from gui_qt.aftercare_overview_v027_a26 import install_aftercare_overview


class FakeAPI:
    def __init__(self):
        self._guard = Lock()
        self.views = [
            SimpleNamespace(job_id='JOB-001', name='1525_004', status='Ferdig', progress=1.0),
            SimpleNamespace(job_id='JOB-002', name='1525_005', status='Ferdig', progress=1.0),
            SimpleNamespace(job_id='JOB-003', name='1525_006', status='Ferdig', progress=1.0),
        ]
        self.jobs = {
            view.job_id: SimpleNamespace(operation_params={}) for view in self.views
        }

    def workspace(self):
        self.assert_under_lock()
        return SimpleNamespace(jobs=self.views)

    def _require_job(self, job_id):
        self.assert_under_lock()
        return self.jobs[job_id]

    def assert_under_lock(self):
        if not self._guard.locked():
            raise AssertionError('API snapshot not synchronized with Work updates')


def record(status, *, pending=None, done=None, source_completed=True, error='',
           source_run_id='20261126T100000Z-aabbccdd', deferred=None):
    return {
        'status': status,
        'source_operation': 'siegfried_pronom_identification',
        'source_completed': source_completed,
        'source_run_id': source_run_id,
        'evidence_run_id': '20261126T100000Z-1122334455',
        'done': [] if done is None else list(done),
        'pending': [] if pending is None else list(pending),
        'deferred': [] if deferred is None else list(deferred),
        'updated_at_utc': '2026-11-26T12:01:02+00:00',
        'error': error,
    }


class AftercareOverviewTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeAPI()

    def test_three_historic_complete_jobs_keep_separate_aftercare(self):
        self.api.jobs['JOB-001'].operation_params[STATE_KEY] = record('current',
            done=['build_noark5_canonical_evidence', 'build_noark5_qa_draft'])
        self.api.jobs['JOB-002'].operation_params[STATE_KEY] = record('blocked',
            done=['build_noark5_canonical_evidence'],
            pending=['analyze_noark5_external_evidence', 'audit_noark5_evidence'],
            error='A220 feilet')
        rows = aftercare_rows(self.api)
        self.assertEqual([r.job_id for r in rows], ['JOB-001', 'JOB-002', 'JOB-003'])
        self.assertEqual([r.state for r in rows], ['current', 'blocked', 'not_started'])
        self.assertTrue(all(r.main_progress == '100%' for r in rows))
        self.assertEqual(rows[1].work_pending, 'A220, A230')
        self.assertIn('A220 feilet', rows[1].details)
        self.assertIn('3 uttrekk', overview_summary(rows))
        self.assertIn('1 stoppet', overview_summary(rows))
        self.assertNotIn('JOB-002', rows[0].details)
        self.assertNotIn('JOB-001', rows[1].details)

    def test_main_100_percent_does_not_claim_aftercare_completed(self):
        row = aftercare_rows(self.api)[0]
        self.assertEqual(row.main_progress, '100%')
        self.assertEqual(row.state, 'not_started')
        self.assertIn('Ingen separat', row.label)
        self.assertEqual(row.technical, 'Ikke registrert')

    def test_inconsistent_current_is_not_green(self):
        for data in (
            record('current', source_completed=False),
            record('current', pending=['audit_noark5_evidence']),
            record('current', error='feil'),
            record('current', deferred=['build_noark5_qa_draft']),
            dict(record('current'), not_configured=['build_noark5_qa_draft']),
            record('current', source_run_id=''),
        ):
            with self.subTest(data=data):
                self.api.jobs['JOB-001'].operation_params[STATE_KEY] = data
                self.assertEqual(aftercare_rows(self.api)[0].state, 'invalid')

    def test_persisted_blocked_status_never_becomes_success_on_refresh(self):
        a = self.api.jobs['JOB-002'].operation_params
        a[STATE_KEY] = record('blocked', pending=['build_noark5_qa_draft'], error='A260 stoppet')
        self.assertEqual(aftercare_rows(self.api)[1].state, 'blocked')
        a[STATE_KEY] = record('pending', pending=['build_noark5_qa_draft'])
        self.assertEqual(aftercare_rows(self.api)[1].state, 'pending')
        a[STATE_KEY] = record('current')
        self.assertEqual(aftercare_rows(self.api)[1].state, 'current')

    def test_corrupted_work_metadata_is_not_silently_ignored(self):
        job = self.api.jobs['JOB-001']
        job.operation_params[STATE_KEY] = {'status': 'current', 'pending': 'not-a-list', 'done': []}
        self.assertEqual(aftercare_rows(self.api)[0].state, 'invalid')
        job.operation_params[STATE_KEY] = 'not-a-dictionary'
        self.assertEqual(aftercare_rows(self.api)[0].state, 'invalid')

    def test_offline_work_does_not_claim_verified_status(self):
        self.api.views[1].status = 'Frakoblet (sist: Ferdig)'
        self.api.jobs['JOB-002'].operation_params[STATE_KEY] = record('current')
        row = aftercare_rows(self.api)[1]
        self.assertEqual(row.state, 'offline')
        self.assertIn('Work frakoblet', row.label)

    def test_missing_or_failed_work_lookup_is_explicit(self):
        self.api.jobs.pop('JOB-003')
        row = aftercare_rows(self.api)[2]
        self.assertEqual(row.state, 'unavailable')
        self.assertIn('JOB-003', row.title)

    def test_a150_recovery_and_unknown_codes_are_not_mislabelled(self):
        self.api.jobs['JOB-001'].operation_params[STATE_KEY] = record('complete_unverified',
            pending=['import_arkade5_reports'],
            done=['build_noark5_canonical_evidence'])
        row = aftercare_rows(self.api)[0]
        self.assertEqual(row.state, 'unverified')
        self.assertEqual(row.work_pending, 'A200')
        self.assertEqual(operation_code('arkade5_noark5_test'), 'A150')
        self.assertEqual(operation_code('unknown_operation'), 'unknown_operation')

    def test_empty_joblist_has_no_synthetic_success(self):
        self.api.views = []
        self.assertEqual(aftercare_rows(self.api), ())
        self.assertEqual(overview_summary(()), 'Ingen uttrekk registrert.')

    def test_reconcile_basic_selection_only_when_idle_and_edits_safe(self):
        base = dict(selected_id='JOB-003', displayed_id='JOB-002',
                    registered_ids=('JOB-001', 'JOB-002', 'JOB-003'),
                    basic_active=True, busy=False, draft=False, pending_edits=False)
        self.assertTrue(should_sync_basic_job(**base))
        for key, value in (('selected_id', 'JOB-008'), ('basic_active', False),
                           ('busy', True), ('draft', True), ('pending_edits', True),
                           ('displayed_id', 'JOB-003')):
            with self.subTest(field=key):
                altered = dict(base, **{key: value})
                self.assertFalse(should_sync_basic_job(**altered))

    def test_no_extra_timer_or_workfile_writes_in_overview(self):
        root = Path(__file__).resolve().parents[1]
        model = (root / 'app' / 'aftercare_overview_v027_a26.py').read_text(encoding='utf-8')
        gui = (root / 'gui_qt' / 'aftercare_overview_v027_a26.py').read_text(encoding='utf-8')
        compact = (root / 'gui_qt' / 'basic_run_compact_v027_a15.py').read_text(encoding='utf-8')
        for prohibited in ('QTimer', 'write_text(', 'write_bytes(', 'save_job_list(', 'run_subjob('):
            self.assertNotIn(prohibited, model)
            self.assertNotIn(prohibited, gui)
        self.assertIn('_a26_follow_completed_batch(window, busy)', compact)
        self.assertIn('install_aftercare_overview(window, popup)', compact)


class BasicSelectionSyncTests(unittest.TestCase):
    def _load_compact_with_qt_doubles(self):
        import importlib.util
        import sys
        from types import ModuleType
        from unittest.mock import patch
        qt = ModuleType('PySide6')
        core = ModuleType('PySide6.QtCore')
        core.QEvent = type('QEvent', (), {})
        core.QObject = type('QObject', (), {})
        core.Qt = type('Qt', (), {})
        gui = ModuleType('PySide6.QtGui')
        gui.QAction = type('QAction', (), {})
        widgets = ModuleType('PySide6.QtWidgets')
        for name in ('QBoxLayout', 'QGroupBox', 'QHBoxLayout',
                     'QLabel', 'QToolButton', 'QVBoxLayout'):
            setattr(widgets, name, type(name, (), {}))
        aftercare = ModuleType('app.aftercare_v027_a15')
        aftercare.aftercare_summary = lambda job: ''
        path = (Path(__file__).resolve().parents[1] / 'gui_qt'
                / 'basic_run_compact_v027_a15.py')
        spec = importlib.util.spec_from_file_location('_a26_basic_compact_test', path)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'PySide6': qt, 'PySide6.QtCore': core,
                        'PySide6.QtGui': gui, 'PySide6.QtWidgets': widgets,
                        'app.aftercare_v027_a15': aftercare}):
            spec.loader.exec_module(module)
        return module

    def test_form_follows_last_job_after_multi_job_run(self):
        module = self._load_compact_with_qt_doubles()
        calls = []
        views = [SimpleNamespace(job_id=job_id) for job_id in
                 ('JOB-001', 'JOB-002', 'JOB-003')]
        window = SimpleNamespace(
            api=SimpleNamespace(workspace=lambda: SimpleNamespace(jobs=views)),
            _active_id='JOB-003', _basic_job_id='JOB-002', _basic_active=True,
            _v022_draft=False, _basic_selection_edited=False,
            _a2_pending_dirty=False,
            _load_basic_active_job=lambda: calls.append('load'),
            _v022_refresh_selector=lambda **kw: calls.append(('refresh', kw)),
        )
        self.assertTrue(module._a26_follow_completed_batch(window, False))
        self.assertEqual(window._basic_job_id, 'JOB-003')
        self.assertEqual(calls, ['load', ('refresh', {'force': True})])
        self.assertFalse(module._a26_follow_completed_batch(window, False))
        self.assertFalse(module._a26_follow_completed_batch(window, True))

    def test_loading_failure_rolls_back_previous_visible_job(self):
        module = self._load_compact_with_qt_doubles()
        def fail():
            raise ValueError('Work unavailable')
        window = SimpleNamespace(
            api=SimpleNamespace(workspace=lambda: SimpleNamespace(
                jobs=(SimpleNamespace(job_id='JOB-003'),))),
            _active_id='JOB-003', _basic_job_id='JOB-002', _basic_active=True,
            _v022_draft=False, _basic_selection_edited=False,
            _a2_pending_dirty=False, _load_basic_active_job=fail,
        )
        self.assertFalse(module._a26_follow_completed_batch(window, False))
        self.assertEqual(window._basic_job_id, 'JOB-002')


class Signal:
    def __init__(self):
        self.handlers = []
    def connect(self, handler):
        self.handlers.append(handler)


class Menu:
    def __init__(self, title):
        self._title = title
        self.actions = []
    def title(self):
        return self._title
    def addAction(self, text):
        action = SimpleNamespace(text=lambda: text, triggered=Signal())
        self.actions.append(action)
        return action


class AftercareMenuTests(unittest.TestCase):
    def test_one_basic_and_one_advanced_action_idempotently(self):
        basic, advanced = Menu('Flere valg'), Menu('&Kjør')
        window = SimpleNamespace(menuBar=lambda: SimpleNamespace(
            actions=lambda: [SimpleNamespace(menu=lambda: advanced)]))
        install_aftercare_overview(window, basic)
        install_aftercare_overview(window, basic)
        self.assertEqual(len(basic.actions), 1)
        self.assertEqual(len(advanced.actions), 1)
        self.assertEqual(len(basic.actions[0].triggered.handlers), 1)
        self.assertEqual(len(advanced.actions[0].triggered.handlers), 1)

    def test_headless_window_without_menu_bar_is_supported(self):
        basic = Menu('Flere valg')
        window = SimpleNamespace()
        install_aftercare_overview(window, basic)
        self.assertTrue(window._a26_aftercare_installed)
        self.assertEqual(len(basic.actions), 1)


if __name__ == '__main__':
    unittest.main()
