"""The historical cursor and current aftercare status are separate."""
from types import SimpleNamespace
import unittest

from app.aftercare_v027_a15 import STATE_KEY, aftercare_summary
from app.additional_subjobs_v027_a14 import EXTRA_KEY, SIEGFRIED
from app.run_protection_v027_a35 import (
    completed_job, current_rows, pending_operation, status_text,
)

A210 = 'build_noark5_canonical_evidence'
A220 = 'analyze_noark5_external_evidence'


class A35RunProtectionTests(unittest.TestCase):
    def job(self, status='Ferdig', cursor=2, state='blocked'):
        return SimpleNamespace(status=status, workflow_ids=[A210, A220],
            next_operation_index=cursor, operation_params={
                EXTRA_KEY: {'operation_ids': [SIEGFRIED]},
                STATE_KEY: {'source_operation': SIEGFRIED, 'source_completed': True,
                    'source_run_id': 'dwm', 'status': state,
                    'pending': [A220] if state == 'blocked' else [], 'done': [A210]}})

    def test_completed_parent_qualifies_for_lock(self):
        self.assertTrue(completed_job(self.job()))
        self.assertFalse(completed_job(self.job(status='Feil', cursor=1)))
        self.assertFalse(completed_job(self.job(cursor=1)))

    def test_pending_aftercare_does_not_change_original_plan(self):
        job = self.job()
        rows = [(1, 'A210', 'Fullført', A210), (2, 'A220', 'Fullført', A220)]
        actual = current_rows(job, rows)
        self.assertIn('etterkontroll gjenstår', actual[1][2])
        self.assertEqual(actual[-1][3], SIEGFRIED)
        self.assertIn('Fullført separat', actual[-1][2])
        self.assertEqual(job.next_operation_index, 2)
        self.assertEqual(rows[1][2], 'Fullført')
        self.assertEqual(pending_operation(job), SIEGFRIED)
        self.assertIn('utdaterte', status_text(job))

    def test_old_current_state_without_binding_is_not_verified(self):
        job = self.job(state='current')
        self.assertIn('ikke verifisert', aftercare_summary(job))
        self.assertNotIn('verifisert etterkontroll', status_text(job))
        job.operation_params[STATE_KEY]['evidence_run_id'] = 'sf'
        self.assertIn('oppdatert', aftercare_summary(job))
        self.assertIn('verifisert etterkontroll', status_text(job))


class FakeControl:
    def __init__(self):
        self.enabled = True
    def isEnabled(self):
        return self.enabled
    def setEnabled(self, value):
        self.enabled = value


class A35GuiPolicyTests(unittest.TestCase):
    def setUp(self):
        from gui_qt.run_protection_v027_a35 import refresh
        self.job = SimpleNamespace(job_id='JOB-001', job_uid='uid1', status='Ferdig',
            workflow_ids=[A210], next_operation_index=1, operation_params={})
        self.window = SimpleNamespace(_a35_ready=True, _a35_key=None,
            _a35_unlocked=None, _a35_disabled={}, _active_id='JOB-001',
            api=SimpleNamespace(running=False, _require_job=lambda _: self.job,
                workspace=lambda: SimpleNamespace(job_list_path='list.n5jobs')),
            basic_reset_button=FakeControl(), overview_run=FakeControl(),
            basic_results_button=FakeControl(), a14_basic_button=FakeControl(),
            basic_option_checks={'siegfried': FakeControl()})
        refresh(self.window)

    def test_controls_locked_but_analysis_and_selective_repair_available(self):
        from gui_qt.run_protection_v027_a35 import is_locked
        self.assertTrue(is_locked(self.window))
        self.assertFalse(self.window.basic_reset_button.enabled)
        self.assertFalse(self.window.overview_run.enabled)
        self.assertFalse(self.window.basic_option_checks['siegfried'].enabled)
        self.assertTrue(self.window.basic_results_button.enabled)
        self.assertTrue(self.window.a14_basic_button.enabled)

    def test_unlock_is_not_transferred_to_another_job(self):
        from gui_qt.run_protection_v027_a35 import is_locked, prepare_refresh, refresh
        self.window._a35_unlocked = self.window._a35_key
        prepare_refresh(self.window)
        refresh(self.window)
        self.assertFalse(is_locked(self.window))
        self.assertTrue(self.window.basic_reset_button.enabled)
        self.window._active_id = 'JOB-002'
        self.job.job_id = 'JOB-002'
        self.job.job_uid = 'uid2'
        prepare_refresh(self.window)
        refresh(self.window)
        self.assertTrue(is_locked(self.window))
        self.assertIsNone(self.window._a35_unlocked)
        self.assertFalse(self.window.basic_reset_button.enabled)

    def test_incomplete_job_can_continue(self):
        from gui_qt.run_protection_v027_a35 import is_locked, prepare_refresh, refresh
        self.job.status = 'Feil'
        self.job.next_operation_index = 0
        prepare_refresh(self.window)
        refresh(self.window)
        self.assertFalse(is_locked(self.window))
        self.assertTrue(self.window.basic_reset_button.enabled)


if __name__ == '__main__':
    unittest.main()
