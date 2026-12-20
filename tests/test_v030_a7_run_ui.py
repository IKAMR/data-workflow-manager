"""Regression contracts for the Basic run UI without a native Qt display."""
import ast
from pathlib import Path
import sys
from types import SimpleNamespace as NS, ModuleType
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def method(file, name, env=None, base=None):
    tree = ast.parse((ROOT / 'gui_qt' / file).read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    scope = {'__name__': 'gui_qt.test_extracted', '__package__': 'gui_qt', **(env or {})}
    if base is not None:
        scope['Base'] = base
        cls = ast.parse('class Subject(Base):\n    pass').body[0]
        cls.body = [node]
        tree = ast.Module(body=[cls], type_ignores=[])
    else:
        tree = ast.Module(body=[node], type_ignores=[])
    exec(compile(ast.fix_missing_locations(tree), file, 'exec'), scope)
    return scope['Subject'] if base is not None else scope[name]


class RunUiTests(unittest.TestCase):
    def test_popup_placement_is_owned_by_qt(self):
        types = NS(Popup=1, ToolTip=2)
        place = method('window_positions_v0114_a1.py', '_place',
                       {'Qt': NS(WindowType=types)})
        for kind in (types.Popup, types.ToolTip):
            # No geometry APIs exist: any attempt to relocate fails.
            place(object(), NS(windowType=lambda: kind))

    def test_resource_dialog_is_disposed_before_approval(self):
        for decision in (0, 1):
            with self.subTest(decision=decision):
                events = []
                target = NS(job_id='JOB-002', profile='noark5', operations=('A270',))
                def scope(api):
                    events.append('scope')
                    return NS(path='list', targets=(target,), limits=(), policy='auto')
                dialog = NS(auto_pending=False,
                            show=lambda: events.append('show'),
                            result=lambda: decision,
                            finished=NS(connect=lambda slot: None),
                            setWindowModality=lambda mode: None, setModal=lambda mode: None,
                            hide=lambda: events.append('hide'),
                            deleteLater=lambda: events.append('delete'))
                window = NS(api=object(), raise_=lambda: events.append('raise'),
                            activateWindow=lambda: events.append('activate'))
                widgets = ModuleType('PySide6.QtWidgets')
                widgets.QDialog = NS(DialogCode=NS(Accepted=1))
                core = ModuleType('PySide6.QtCore')
                core.QTimer = object()
                core.Qt = NS(WindowModality=NS(NonModal=0))
                core.QEventLoop = lambda parent: NS(exec=lambda: events.append("exec"), quit=lambda: None)
                guard = ModuleType('gui_qt.index_windows_v030_a17')
                guard.blocked = lambda w: False
                def wait(dialog):
                    events.extend(('show', 'exec'))
                    return decision
                guard.wait_dialog = wait
                before = method('run_planning_v027_a58.py', 'before_start',
                                {'_busy': lambda w: False, 'survey': NS(scope=scope), 'plan': NS(A270='A270', A280='A280'),
                                 '_dialog': lambda *a, **kw: dialog})
                with patch.dict(sys.modules, {'PySide6': ModuleType('PySide6'),
                                              'PySide6.QtWidgets': widgets,
                                              'PySide6.QtCore': core,
                                              'gui_qt.index_windows_v030_a17': guard}):
                    self.assertEqual(before(window, [('JOB-002', False, False)]), bool(decision))
                expected = ['scope', 'show', 'exec', 'hide', 'delete']
                if decision:
                    expected += ['raise', 'activate', 'scope']
                self.assertEqual(events, expected)
                self.assertEqual(hasattr(window, '_a58_approved'), bool(decision))

    def test_manual_log_reuses_independent_viewer(self):
        events = []
        viewer = NS(raise_=lambda: events.append('raise'),
                    activateWindow=lambda: events.append('activate'))
        class Base:
            def _a8_show_job_log(self):
                events.append('reuse')
        cls = method('basic_main_v0111_a1.py', '_a7_open_basic_log', base=Base)
        frame = cls()
        frame._basic_job_id = 'JOB-002'
        frame._detached_log_window = None
        def open_log():
            events.append('create')
            frame._detached_log_window = viewer
        frame._a8_float_job_log = open_log
        frame._a7_open_basic_log()
        frame._a7_open_basic_log()
        self.assertEqual(frame._active_id, 'JOB-002')
        self.assertEqual(events, ['create', 'raise', 'activate', 'reuse', 'raise', 'activate'])

    def test_auto_log_respects_checkbox_and_is_one_shot(self):
        auto = method('basic_main_v0113_a2.py', '_a3_auto_start_windows')
        for enabled in (True, False):
            events = []
            obj = NS(_a3_autorun_armed=True,
                     _a3_auto_details=NS(isChecked=lambda: False),
                     _a3_auto_log=NS(isChecked=lambda: enabled),
                     _a7_open_basic_log=lambda: events.append('log'))
            auto(obj)
            auto(obj)
            self.assertEqual(events, ['log'] if enabled else [])

    def test_elapsed_timer_tracks_actual_operation_events(self):
        class Base:
            def _a8_process_run_event(self, event):
                pass
        clock = NS(monotonic=lambda: clock.now, now=10)
        cls = method('basic_main_v0111_a1.py', '_a8_process_run_event',
                     {'time': clock, 'sanitized_activity_message': lambda msg, kind: msg}, Base)
        obj = cls()
        obj._basic_job_id = 'JOB-002'
        def event(kind, message='', progress=None):
            obj._a8_process_run_event(NS(job_id='JOB-002', kind=kind, message=message, progress=progress))
        event('run.started')
        self.assertIsNone(obj._basic_step_started_at)
        clock.now = 20
        event('run.log', 'START: Metadataoversikt')
        self.assertEqual(obj._basic_step_started_at, 20)
        clock.now = 30
        event('run.progress', 'Leser XML', .5)
        self.assertEqual(obj._basic_step_started_at, 20)
        event('run.log', 'OK: Metadataoversikt')
        self.assertIsNone(obj._basic_step_started_at)


if __name__ == '__main__':
    unittest.main()
