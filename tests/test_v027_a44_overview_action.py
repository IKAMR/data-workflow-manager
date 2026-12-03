"""A44: button state and signal target; no Qt, runner, or Work I/O needed."""
from __future__ import annotations
import unittest
from types import SimpleNamespace as N
from app.overview_action_v027_a44 import overview_action
from gui_qt.overview_status_v027_a43 import extend_overview_status_a43


class PolicyTests(unittest.TestCase):
    def test_done_opens_results(self):
        self.assertEqual(overview_action('Ferdig'),
                         ('Se kontrollresultater…', 'results', True))
    def test_running_is_disabled(self):
        self.assertEqual(overview_action('Kjører'), ('Kontroll pågår…', 'busy', False))
    def test_error_only_resumes_when_allowed(self):
        self.assertEqual(overview_action('Feil', resume_allowed=True)[1], 'continue')
        self.assertEqual(overview_action('Feil', resume_allowed=False)[1], 'results')
    def test_new_job_uses_unchanged_start(self):
        self.assertEqual(overview_action(None)[1], 'start')
        self.assertEqual(overview_action('Klar')[1], 'start')
    def test_warning_stays_review_not_approval(self):
        self.assertEqual(overview_action('Avvik')[1], 'results')


class SignalTests(unittest.TestCase):
    def _make(self, status, resume=False):
        calls = []
        class Fake:
            _a42_presentation = True
            _active_id = 'JOB-001'
            api = N(running=False, resume_option_for_job=lambda jid: N(allowed=resume))
            def _a39_details(self):
                return N(job=N(status=status)) if status is not None else None
            def _a39_refresh(self): return None
            def _start_basic_control(self): calls.append('start')
            def _a12_open_result_center(self): calls.append('results')
            def _continue_job(self): calls.append('continue')
        cls = extend_overview_status_a43(Fake)
        return cls(), calls
    def test_done_never_calls_original_start(self):
        window, calls = self._make('Ferdig')
        window._start_basic_control()
        self.assertEqual(calls, ['results'])
    def test_failed_resume_uses_existing_continue(self):
        window, calls = self._make('Feil', resume=True)
        window._start_basic_control()
        self.assertEqual(calls, ['continue'])
    def test_running_does_not_call_runner(self):
        window, calls = self._make('Kjører')
        window._start_basic_control()
        self.assertEqual(calls, [])
    def test_new_job_preserves_start(self):
        window, calls = self._make(None)
        window._start_basic_control()
        self.assertEqual(calls, ['start'])
    def test_class_wrapper_is_idempotent(self):
        window, _ = self._make('Ferdig')
        self.assertIs(extend_overview_status_a43(type(window)), type(window))


if __name__ == '__main__': unittest.main()
