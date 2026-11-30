"""Regression: explicit live Logg clicks cannot be suppressed by Basic mode."""
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import patch
import sys
import unittest

from gui_qt.active_log_v027_a18 import install_active_run_log


class Viewer:
    def __init__(self, visible=True):
        self.visible = visible
        self.calls = []

    def show(self):
        self.visible = True
        self.calls.append('show')

    def raise_(self):
        self.calls.append('raise')

    def activateWindow(self):
        self.calls.append('activate')

    def isVisible(self):
        return self.visible

    def hide(self):
        self.visible = False
        self.calls.append('hide')


class Combo:
    def __init__(self, ids):
        self.ids = ids
        self.index = 0

    def findData(self, run_id):
        return self.ids.index(run_id) if run_id in self.ids else -1

    def setCurrentIndex(self, index):
        self.index = index

    def currentData(self):
        return self.ids[self.index]


class Window:
    def __init__(self, *, basic=True, running=True, details=True, options=None):
        self._basic_active = basic
        self.api = NS(running=running)
        self._worker = None
        self._detached_log_window = None
        self._detached_run_window = Viewer() if details else None
        self.dock_log = Viewer()
        self.dock_run = Viewer()
        self._job_log_last_options = options if options is not None else (
            ('live', 'running'), ('old', 'failed'))
        self.job_run_combo = Combo([row[0] for row in self._job_log_last_options])
        self.calls = []

    def _a11_refresh_operation_history(self):
        self.calls.append('history')

    def _a11_open_history_log(self, key):
        self.calls.append(('historical', key))

    def _a8_refresh_job_log(self, *, force=False):
        self.calls.append('refresh')

    def _a8_show_job_log(self):
        self.calls.append('suppressed' if self._basic_active else 'integrated')

    def _a8_float_job_log(self):
        self.calls.append('float')
        if self._detached_log_window is None:
            self._detached_log_window = Viewer()
        else:
            self._detached_log_window = None  # toggle off, never desired here

    def _a8_show_selected_run(self):
        self.calls.append(('log', self.job_run_combo.currentData()))

    def _a9_sync_detached_log_choices(self):
        self.calls.append('sync')


class ExplicitLogTests(unittest.TestCase):
    def setUp(self):
        class Detached:
            def __init__(self, key=''):
                self.key = key
                self.emitted = []
                self.historyLogRequested = NS(emit=self.emitted.append)

            def set_history(self, rows, selected=None):
                pass

            def _selected_history_key(self):
                return self.key

        self.detached = Detached
        mod = ModuleType('gui_qt.detached_log_window_v018_a9')
        mod.DetachedRunWindow = Detached
        main = ModuleType('gui_qt.main_window')
        main.DOCK_NAMES = ('log', 'run')
        self.modules = patch.dict(sys.modules, {mod.__name__: mod, main.__name__: main})
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def make(self, **kwargs):
        w = Window(**kwargs)
        install_active_run_log(w)
        return w

    def test_basic_explicit_click_opens_live_log(self):
        w = self.make()
        w.job_run_combo.setCurrentIndex(1)
        w._a11_open_history_log('old|arkade5_noark5_test')
        self.assertIsNotNone(w._detached_log_window)
        self.assertIn(('log', 'live'), w.calls)
        self.assertNotIn('suppressed', w.calls)
        self.assertFalse(w.dock_log.visible)
        self.assertFalse(w.dock_run.visible)

    def test_repeat_click_raises_existing_window(self):
        w = self.make()
        w._a11_open_history_log('old|op')
        viewer = w._detached_log_window
        w._a11_open_history_log('old|op')
        self.assertIs(w._detached_log_window, viewer)
        self.assertEqual(w.calls.count('float'), 1)
        self.assertEqual(viewer.calls, ['show', 'raise', 'activate'])

    def test_empty_history_can_open_live_log(self):
        w = self.make(options=(('live', 'running'),))
        viewer = self.detached()
        viewer._request_log()
        self.assertEqual(viewer.emitted, [''])
        w._a11_open_history_log(viewer.emitted[0])
        self.assertIn(('log', 'live'), w.calls)
        self.assertIsNotNone(w._detached_log_window)

    def test_advanced_detached_details_open_independent_log(self):
        w = self.make(basic=False)
        w._a11_open_history_log('old|op')
        self.assertIsNotNone(w._detached_log_window)
        self.assertIn(('log', 'live'), w.calls)
        self.assertTrue(w.dock_run.visible)

    def test_advanced_integrated_log_stays_integrated(self):
        w = self.make(basic=False, details=False)
        w._a11_open_history_log('old|op')
        self.assertIn('integrated', w.calls)
        self.assertIsNone(w._detached_log_window)

    def test_running_log_does_not_have_to_be_first(self):
        w = self.make(options=(('old', 'failed'), ('live', 'running')))
        w._a11_open_history_log('old|op')
        self.assertEqual(w.job_run_combo.currentData(), 'live')
        self.assertIn(('log', 'live'), w.calls)

    def test_idle_history_uses_original_exact_selection(self):
        w = self.make(running=False)
        w._a11_open_history_log('old|op')
        self.assertEqual(w.calls, [('historical', 'old|op')])

    def test_other_job_without_live_log_uses_history(self):
        w = self.make(options=(('old', 'finished'),))
        w._a11_open_history_log('old|op')
        self.assertIn(('historical', 'old|op'), w.calls)
        self.assertIsNone(w._detached_log_window)

    def test_multiple_running_logs_not_implicitly_selected(self):
        w = self.make(options=(('first', 'running'), ('second', 'running')))
        w._a11_open_history_log('first|op')
        self.assertIn(('historical', 'first|op'), w.calls)
        self.assertNotIn(('log', 'first'), w.calls)

    def test_install_twice_keeps_single_wrapper(self):
        w = self.make()
        before = w._a11_open_history_log
        install_active_run_log(w)
        self.assertIs(w._a11_open_history_log, before)


if __name__ == '__main__':
    unittest.main()
