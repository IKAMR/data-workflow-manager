"""A43: historical orange and current Work-backed step-3 status."""
from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace as N
from unittest import TestCase, main
from unittest.mock import patch

from app.overview_status_v027_a43 import run_card_status
from gui_qt.overview_status_v027_a43 import extend_overview_status_a43
from gui_qt.presentation_v027_a42 import history_recovered_color


class PureRulesTests(TestCase):
    def test_full_workflow_is_not_ready_to_start(self):
        text, tone = run_card_status('Ferdig', [N(completed=True)] * 17)
        self.assertEqual((text, tone), ('Teknisk fullført – 17/17 deljobber', 'success'))

    def test_failed_workflow_reports_cursor(self):
        values = [N(completed=True)] * 11 + [N(completed=False, operation_id='A210')] + [N(completed=False)] * 5
        text, tone = run_card_status('Feil', values)
        self.assertEqual(tone, 'error')
        self.assertIn('12/17', text)
        self.assertIn('A210', text)

    def test_active_and_review_statuses_do_not_claim_approval(self):
        self.assertEqual(run_card_status('Kjører', [N(completed=True), N(completed=False)])[1], 'running')
        self.assertEqual(run_card_status('Avvik', [N(completed=True)])[1], 'warning')
        self.assertIsNone(run_card_status('', ())[0])

    def test_orange_distinct_from_red_in_both_themes(self):
        from gui_qt.overview_status_v027_a43 import LIGHT, DARK
        for palette, dark in ((LIGHT, False), (DARK, True)):
            self.assertEqual(history_recovered_color(dark).lower(),
                             ('#f2be72' if dark else '#985900'))
            self.assertNotEqual(history_recovered_color(dark), palette['error'])
            self.assertNotEqual(history_recovered_color(dark), palette['success'])

    def test_startup_double_is_not_wrapped(self):
        class Headless: pass
        self.assertIs(extend_overview_status_a43(Headless), Headless)

    def test_runner_methods_and_wrapper_idempotence(self):
        class Fake:
            _a42_presentation = True
            def _a39_details(self): return None
            def _a39_refresh(self): return 'tick'
            def _a2_refresh_overview(self): return 'updated'
            def _continue_job(self): return 'untouched'
        cls = extend_overview_status_a43(Fake)
        self.assertIs(extend_overview_status_a43(cls), cls)
        self.assertIs(cls._continue_job, Fake._continue_job)
        self.assertEqual(cls()._a39_refresh(), 'tick')

    def test_current_status_replaces_stale_ready_caption_and_refreshes(self):
        class Label:
            def __init__(self): self.t='Klar til kjøring';self.css='font-weight: 600;'
            def text(self): return self.t
            def setText(self,t): self.t=t
            def styleSheet(self): return self.css
            def setStyleSheet(self,css): self.css=css
            def palette(self): return N(color=lambda _role: N(lightness=lambda: 255))
        class Base:
            _a42_presentation = True
            def __init__(self):
                self.label=Label()
                self._a2_overview_statuses={'run':self.label}
                self.details=N(job=N(status='Ferdig'),operations=[N(completed=True)]*17)
            def _a39_details(self): return self.details
            def _a39_refresh(self): return 'tick'
            def _a2_refresh_overview(self):
                self.label.setText('Klar til kjøring')
                return 'updated'
        qtgui=ModuleType('PySide6.QtGui')
        qtgui.QPalette=N(ColorRole=N(Base=1))
        window=extend_overview_status_a43(Base)()
        with patch.dict(sys.modules, {'PySide6.QtGui': qtgui}):
            window._a2_refresh_overview()
            self.assertEqual(window.label.text(), 'Teknisk fullført – 17/17 deljobber')
            self.assertIn('font-weight: 700', window.label.styleSheet())
            window.details=N(job=N(status='Feil'),operations=[N(completed=False, operation_id='A210')])
            window._a39_refresh()
            self.assertIn('Kontroll feilet', window.label.text())
            self.assertIn('color:', window.label.styleSheet())


if __name__ == '__main__':
    main()
