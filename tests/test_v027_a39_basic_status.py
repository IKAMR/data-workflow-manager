"""A39: pure status semantics, navigation and single/multi-job labels."""
from types import SimpleNamespace as N
import unittest

from app.basic_status_v027_a39 import classify_status, make_status, single_continue_label
from gui_qt.basic_status_v027_a39 import extend_basic_status_v39, visible_batch_button, status_styles


class A39BasicStatusTests(unittest.TestCase):
    def test_failed_job_identifies_first_pending_operation(self):
        ops = [N(completed=True, name=f'Step {i}') for i in range(11)] + [N(completed=False, name='Kanonisk Noark 5-evidens')] + [N(completed=False, name='A220') for _ in range(5)]
        value = make_status('JOB-001', 'avleveringspakke', 'Feil', ops)
        self.assertEqual(value.title, 'KONTROLL FEILET')
        self.assertEqual(value.tone, 'error')
        self.assertIn('11 av 17', value.progress)
        self.assertIn('12/17', value.pending)
        self.assertIn('Kanonisk', value.pending)

    def test_running_does_not_claim_completed(self):
        label = make_status('JOB-002', 'Extract', 'Kjører', [N(completed=False)])
        self.assertEqual(label.title, 'KONTROLL PÅGÅR')
        self.assertFalse(label.pending)

    def test_warning_distinct_from_failure_and_approval(self):
        self.assertEqual(classify_status('Avvik / krever vurdering')[1], 'warning')
        self.assertEqual(classify_status('Ferdig')[0], 'TEKNISK FULLFØRT')
        self.assertEqual(classify_status('Stoppet')[1], 'error')

    def test_resume_label_from_existing_policy(self):
        option = N(allowed=True, position=12, total=17)
        self.assertEqual(single_continue_label(option), 'Fortsett jobb (12/17)')
        self.assertEqual(single_continue_label(N(allowed=False, position=12, total=17)), 'Fortsett jobb')

    def test_single_job_hides_duplicate_batch_action(self):
        self.assertFalse(visible_batch_button(1, 1))
        self.assertTrue(visible_batch_button(2, 1))
        self.assertFalse(visible_batch_button(2, 0))
        self.assertFalse(visible_batch_button(2, 1, busy=True))

    def test_styles_have_strong_visual_and_textual_distinction(self):
        self.assertIn('border: 2px', status_styles('error'))
        self.assertNotEqual(status_styles('error'), status_styles('warning'))
        self.assertNotEqual(status_styles('error', dark=True), status_styles('error'))

    def test_headless_fake_not_modified(self):
        class Fake: pass
        self.assertIs(extend_basic_status_v39(Fake), Fake)

    def test_wrapping_does_not_remove_existing_runner_methods(self):
        class Fake:
            def _a2_refresh_overview(self): pass
            def _v025_a3_update_actions(self): pass
            def _continue_job(self): return 'unchanged'
        extended = extend_basic_status_v39(Fake)
        self.assertTrue(issubclass(extended, Fake))
        self.assertIs(extend_basic_status_v39(extended), extended)
        self.assertIs(extended._continue_job, Fake._continue_job)

    def test_a38_installer_keeps_startup_double_unchanged(self):
        import sys
        from unittest.mock import patch
        with patch.dict(sys.modules, {'app.subjob_history_v018_a9': N(format_run_timestamp=lambda s: s)}):
            from gui_qt.run_time_display_v027_a38 import extend_run_time_display
            class Headless: pass
            self.assertIs(extend_run_time_display(Headless), Headless)

if __name__ == '__main__':
    unittest.main()
