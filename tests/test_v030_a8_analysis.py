"""Headless regression contracts for a8 presentation (no Source writes)."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

ROOT = Path(__file__).resolve().parents[1]

def fn(file, name, env=None):
    source = ast.parse((ROOT / file).read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(source) if isinstance(n, ast.FunctionDef) and n.name == name)
    scope = dict(env or {})
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), file, 'exec'), scope)
    return scope[name]

class A8Tests(unittest.TestCase):
    def test_known_html_puid_takes_precedence(self):
        classify = fn('app/noark5_format_overview_v027_a7.py', 'mime_category',
                      {'PSEUDO': {'__unidentified__'}})
        for puid in ('fmt/96','fmt/97','fmt/98','fmt/99','fmt/100','fmt/471'):
            self.assertEqual(classify(puid,'Hypertext Markup Language'), ('Tekst','text/html'))
            self.assertEqual(classify(puid,''), ('Tekst','text/html'))
        self.assertEqual(classify('fmt/101','Extensible Markup Language'), ('XML','application/xml'))
        self.assertEqual(classify('fmt/102','Extensible Hypertext Markup Language'), ('XML','application/xhtml+xml'))
        self.assertEqual(classify('fmt/123456','Unusual format'), ('Annet / ukategorisert','ukategorisert'))
        self.assertEqual(classify('__unidentified__','Hypertext Markup Language'), ('Ukjent','ukjent'))
        self.assertEqual(classify('fmt/354','Acrobat PDF/A'), ('PDF','application/pdf'))

    def test_saved_index_status_not_a_new_verification(self):
        display = fn('gui_qt/index_projection_v027_a55.py','index_display')
        self.assertEqual(display('A270', {'A270','A280'}, None)[0], 'Deljobb fullført')
        self.assertIn('Ikke en ny kontroll', display('A280', {'A280'}, None)[1])
        self.assertEqual(display('A280', {'A270'}, None)[0], 'Ikke undersøkt')
        obs=NS(label='Mangler verifisert indeks',detail='kontroll')
        self.assertIn('Mangler verifisert indeks',display('A280',{'A280'},obs)[0])

    def test_only_completed_index_operations_projected(self):
        completed=fn('gui_qt/index_projection_v027_a55.py','completed_index_operations',
                     {'A265':'register','A270':'metadata','A280':'documents'})
        ops=[NS(operation_id='register',completed=True),
             NS(operation_id='metadata',completed=True),
             NS(operation_id='documents',completed=False),
             NS(operation_id='some_other',completed=True)]
        window=NS(api=NS(job_details=lambda j:NS(operations=ops)))
        self.assertEqual(completed(window,NS(job_id='j',status='Ferdig')), {'metadata','register'})
        self.assertEqual(completed(window,NS(job_id='j',status='Klar')), set())

    def test_document_summary_has_no_duplicate_top_button(self):
        text=(ROOT/'gui_qt/detail_integration_v027_a48.py').read_text(encoding='utf-8')
        self.assertIn("take(getattr(self,'controls_button',None))",text)
        self.assertNotIn("QPushButton('Dokumenter / filformater'",text)
        self.assertNotIn('a8_document_summary',text)
        sidebar=(ROOT/'gui_qt/analysis_workspace_v027_a2.py').read_text(encoding='utf-8')
        self.assertIn('self.areas.addItem(label)',sidebar)
        self.assertIn('self.areas.currentRowChanged.connect(self._refresh)',sidebar)
        widths=(ROOT/'gui_qt/puid_layout_v030_a5.py').read_text(encoding='utf-8')
        self.assertIn("button.setText('PUID / filutkopiering…')",widths)
        self.assertIn("button.setVisible('dokumenter og filformater' in text)",widths)
        self.assertNotIn("menu_group('Dokumenter / filformater'",text)
        specialist=(ROOT/'gui_qt/puid_export_v030_a4.py').read_text(encoding='utf-8')
        self.assertIn('self.puid_export_a4.clicked.connect(lambda: self._open_controls())',specialist)
        self.assertNotIn('self.width() >= 1100',specialist)

    def test_min_default_and_contextual_width_preferences(self):
        source=(ROOT/'gui_qt/noark5_format_overview_v027_a9.py').read_text(encoding='utf-8')
        self.assertIn('value(_COMPACT_KEY, True)',source)
        widths=(ROOT/'gui_qt/puid_layout_v030_a5.py').read_text(encoding='utf-8')
        self.assertIn("widths.apply('analysis/' + row.text())",widths)
        self.assertIn("widths.apply('puid/' + ('min' if self._a9_compact else 'max'))",widths)

    def test_waiting_state_is_separate_and_cleared(self):
        source=(ROOT/'gui_qt/run_planning_v027_a58.py').read_text(encoding='utf-8')
        self.assertLess(source.index('window._a8_waiting_for_plan = True'),source.index('accepted = wait_dialog(dialog)'))
        self.assertLess(source.index('accepted = wait_dialog(dialog)'), source.index('window._a8_waiting_for_plan = False'))
        ui=(ROOT/'gui_qt/detail_integration_v027_a48.py').read_text(encoding='utf-8')
        self.assertIn('Venter på brukerens valg av indeksering', ui)
        self.assertIn('bar.hide()',ui)

if __name__ == '__main__':
    unittest.main()

