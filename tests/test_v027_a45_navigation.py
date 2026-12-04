"""Regression: a45 navigation, not execution or depot approval."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from app.navigation_v027_a45 import opening_step, selected_job, exact_history, history_key, WORKSPACES
from gui_qt import navigation_v027_a45 as gui


class NavigationTests(unittest.TestCase):
    def test_opening_steps(self):
        for status in ('Ferdig', 'Fullf\u00f8rt', 'completed', 'Advarsel'):
            self.assertEqual(opening_step(status, registered=True), 'overview')
        for status in ('Feil', 'Avbrutt', 'Kj\u00f8rer'):
            self.assertEqual(opening_step(status, registered=True), 'run')
        self.assertEqual(opening_step('Ferdig'), 'source')
        self.assertEqual(opening_step(source='S'), 'work')
        self.assertEqual(opening_step('Klar', source='S', work='W', registered=True), 'run')

    def test_no_stale_basic_job(self):
        self.assertEqual(selected_job('A'), 'A')
        self.assertEqual(selected_job('A', basic=True, displayed='A'), 'A')
        for kw in ({'displayed':'B'}, {'displayed':'A','draft':True}, {'displayed':'A','edited':True}):
            self.assertIsNone(selected_job('A', basic=True, **kw))
        self.assertIsNone(selected_job(None))

    def test_exact_historical_identity(self):
        old = NS(run_id='r1', operation_id='A170')
        new = NS(run_id='r2', operation_id='A170')
        other = NS(run_id='r1', operation_id='A200')
        events = [new, other, old]
        self.assertEqual(history_key(old), 'r1|A170')
        self.assertIs(exact_history(events, 'r1|A170'), old)
        self.assertIsNone(exact_history(events, 'r3|A170'))
        self.assertIsNone(exact_history(events+[old], 'r1|A170'))
        self.assertIsNone(exact_history(events, 'r1'))

    def test_four_existing_routes(self):
        w = NS(api=NS(running=False), _active_id='JOB-001', _worker=None,
               _basic_active=True, _basic_job_id='JOB-001',
               _a12_open_result_center=Mock(), _analysis_classic_result_center=Mock(),
               _a12_open_ks_workshop=Mock(), _open_basic_run_details=Mock())
        for _, key, _ in WORKSPACES:
            gui.open_workspace(w, key)
        for callback in (w._a12_open_result_center, w._analysis_classic_result_center,
                         w._a12_open_ks_workshop, w._open_basic_run_details):
            callback.assert_called_once_with()
        w._basic_job_id='JOB-002'
        with patch.object(gui, 'info') as notice:
            gui.open_workspace(w, 'classic')
            notice.assert_called_once()
        w._analysis_classic_result_center.assert_called_once_with()
        w._basic_job_id='JOB-001'
        w.api.running=True
        with patch.object(gui, 'info') as notice:
            gui.open_workspace(w, 'ks')
            notice.assert_called_once()
        w._a12_open_ks_workshop.assert_called_once_with()

    def test_detail_uses_exact_run_and_operation(self):
        e = NS(run_id='r1', operation_id='A170', operation_name='Arkiv', recorded_at='2026-01-01',
               message='Ferdig', work_results=['report.json'])
        w = NS(_active_id='JOB-001', api=NS(running=False,
               job_details=lambda jid: NS(job=NS(job_uid='u1',effective_work_operations='W')),
               operation_history=lambda jid:[e]), _a11_open_history_log=Mock(),
               _a11_open_history_results=Mock())
        with patch.object(gui, 'choose_detail') as choice:
            gui.run_details(w, 'r1|A170')
            args=choice.call_args.args
            self.assertIn('r1',args[2]); self.assertIn('A170',args[2]); self.assertEqual(args[4],('JOB-001','u1','W'))
            args[3][0][1](); args[3][1][1]()
        w._a11_open_history_log.assert_called_once_with('r1|A170')
        w._a11_open_history_results.assert_called_once_with('r1|A170')
        with patch.object(gui,'info') as notice, patch.object(gui,'choose_detail') as choice:
            gui.run_details(w,'r2|A170')
            notice.assert_called_once(); choice.assert_not_called()

    def test_stale_identity(self):
        w=NS(_active_id='JOB-001',api=NS(running=False,job_details=lambda jid:NS(job=NS(job_uid='u2',effective_work_operations='W'))))
        self.assertFalse(gui.same_job(w,('JOB-001','u1','W')))
        self.assertTrue(gui.same_job(w,('JOB-001','u2','W')))
        w.api.running=True
        self.assertFalse(gui.same_job(w,('JOB-001','u2','W')))

    def test_opening_once_not_on_refresh(self):
        class Base:
            def _a14_open_completed_job_in_run(self):
                raise AssertionError('Legacy startup routing must not run')
        cls=gui.extend_navigation_v45(Base)
        w=cls()
        w._basic_active=True; w._active_id='JOB-001'; w._basic_job_id='JOB-001'; w._a2_step_buttons={}
        w.api=NS(running=False,job_details=lambda jid:NS(job=NS(status='Ferdig')))
        w.basic_source_path=NS(text=lambda:'S'); w.basic_work_path=NS(text=lambda:'W'); w._a2_set_step=Mock()
        w._a14_open_completed_job_in_run(); w._a14_open_completed_job_in_run()
        w._a2_set_step.assert_called_once_with('overview')


if __name__ == '__main__':
    unittest.main()
