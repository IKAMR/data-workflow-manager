"""A40: regression for theme palettes and stable one-/multi-job GUI status."""
from __future__ import annotations
import sys
from types import ModuleType, SimpleNamespace as N
import unittest
from unittest.mock import patch

from app.status_emphasis_v027_a40 import (
    batch_should_show, color_for_tone, stopped_index, tone_for_job, tone_from_text,
)
from gui_qt.status_emphasis_v027_a40 import (
    _fix_a15_visibility_once, _apply_stable_batch, extend_status_v40,
)


class A40StatusSemanticsTests(unittest.TestCase):
    def test_failure_warning_running_technical_success_separated(self):
        self.assertEqual(tone_from_text('Feil'), 'error')
        self.assertEqual(tone_from_text('Avvik / feil'), 'error')
        self.assertEqual(tone_from_text('Krever vurdering'), 'warning')
        self.assertEqual(tone_from_text('Kjører'), 'running')
        self.assertEqual(tone_from_text('Ferdig'), 'success')
        self.assertEqual(tone_from_text('—'), '')
        self.assertEqual(tone_for_job(N(status='Feil')), 'error')

    def test_first_incomplete_is_visual_only(self):
        ops = [N(completed=True) for _ in range(11)] + [N(completed=False) for _ in range(6)]
        self.assertEqual(stopped_index(ops, 'error'), 11)
        self.assertIsNone(stopped_index(ops, 'running'))
        self.assertIsNone(stopped_index([], 'error'))

    def test_four_distinct_tones_in_light_and_dark(self):
        for dark in (False, True):
            swatches = {color_for_tone(k, dark=dark)
                        for k in ('error', 'warning', 'running', 'success')}
            self.assertEqual(len(swatches), 4)
            self.assertTrue(all(x.startswith('#') for x in swatches))
        self.assertNotEqual(color_for_tone('error'), color_for_tone('error', dark=True))

    def test_batch_single_job_not_visible_even_with_one_eligible(self):
        self.assertFalse(batch_should_show(1, 1))
        self.assertTrue(batch_should_show(2, 1))
        self.assertFalse(batch_should_show(2, 0))
        self.assertFalse(batch_should_show(2, 1, busy=True))

    def test_headless_startup_not_modified(self):
        class Fake: pass
        self.assertIs(extend_status_v40(Fake), Fake)

    def test_class_composition_retains_runner(self):
        class Fake:
            _a39_basic_status = True
            def _a39_refresh(self): return 'ok'
            def _continue_job(self): return 'runner'
        cls = extend_status_v40(Fake)
        self.assertIs(extend_status_v40(cls), cls)
        self.assertIs(cls._continue_job, Fake._continue_job)


class Button:
    def __init__(self, text='Fortsett og kjør resterende (1)', visible=True):
        self._text, self._visible, self.writes = text, visible, []
    def text(self): return self._text
    def isVisible(self): return self._visible
    def setVisible(self, value):
        self._visible = value
        self.writes.append(value)


class A40BatchVisibilityTests(unittest.TestCase):
    def test_single_job_hides_both_multijob_commands(self):
        btn, action = Button(), Button()
        w = N(v025_a3_basic_button=btn, v025_a3_action=action, _worker=None,
              api=N(running=False))
        _apply_stable_batch(w, [N(job_id='JOB-001')])
        self.assertFalse(btn.isVisible())
        self.assertFalse(action.isVisible())
        self.assertEqual(btn.writes, [False])
        _apply_stable_batch(w, [N(job_id='JOB-001')])
        self.assertEqual(btn.writes, [False], 'No repeated show/hide when idle')

    def test_multijob_action_remains_available(self):
        btn, action = Button(visible=False), Button(visible=False)
        w = N(v025_a3_basic_button=btn, v025_a3_action=action,
              _worker=None, api=N(running=False))
        _apply_stable_batch(w, [N(), N()])
        self.assertTrue(btn.isVisible())
        self.assertTrue(action.isVisible())

    def test_a15_old_loop_does_not_write_visibility_for_single_job(self):
        btn = Button(visible=False)
        calls = []
        module = ModuleType('gui_qt.basic_run_compact_v027_a15')
        def old(window):
            calls.append('a15 ran')
            if getattr(window, 'v025_a3_basic_button', None) is not None:
                window.v025_a3_basic_button.setVisible(True)  # old buggy loop
        module._refresh_simple_run = old
        w = N(v025_a3_basic_button=btn, api=N(workspace=lambda: N(jobs=(N(),))))
        with patch.dict(sys.modules, {'gui_qt.basic_run_compact_v027_a15': module}):
            _fix_a15_visibility_once()
            module._refresh_simple_run(w)
            module._refresh_simple_run(w)
            self.assertEqual(calls, ['a15 ran', 'a15 ran'])
            self.assertEqual(btn.writes, [], 'Old timer may not show batch button')
            self.assertIs(w.v025_a3_basic_button, btn)

    def test_a15_multijob_retains_old_visibility_and_is_idempotent(self):
        btn = Button(visible=False)
        module = ModuleType('gui_qt.basic_run_compact_v027_a15')
        def old(w): w.v025_a3_basic_button.setVisible(True)
        module._refresh_simple_run = old
        w = N(v025_a3_basic_button=btn, api=N(workspace=lambda: N(jobs=(N(), N()))))
        with patch.dict(sys.modules, {'gui_qt.basic_run_compact_v027_a15': module}):
            _fix_a15_visibility_once()
            _fix_a15_visibility_once()
            module._refresh_simple_run(w)
        self.assertTrue(btn.isVisible())
        self.assertEqual(btn.writes, [True])

if __name__ == '__main__':
    unittest.main()
