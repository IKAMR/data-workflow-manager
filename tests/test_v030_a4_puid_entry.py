"""a4 fix3 regression guards: reuse v0.2.8 workbench, no new preview pane."""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PuidA4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / 'gui_qt/puid_export_v030_a4.py'
        cls.src = cls.path.read_text(encoding='utf-8')
        cls.tree = ast.parse(cls.src)

    def test_entry_and_existing_workbench(self):
        main = (ROOT / 'gui_qt/__main__.py').read_text(encoding='utf-8')
        self.assertIn('install_puid_export(window)', main)
        self.assertIn('self.puid_export_a4.clicked.connect(lambda: self._open_controls())', self.src)
        self.assertIn('Noark5ControlWorkspaceV46 = PuidWorkspaceA4', self.src)

    def test_no_extra_puid_table_or_new_copy_engine(self):
        # a13 adds an explicit alternate projection inside the existing
        # specialist window, not a duplicate statistics table in Analysis.
        analysis = next(n for n in ast.walk(self.tree)
                        if isinstance(n, ast.ClassDef) and n.name == 'AnalysisWithPuidExportA4')
        self.assertNotIn('QTableWidget(', ast.get_source_segment(self.src, analysis))
        self.assertIn('self.view_stack.addWidget(self._a13_panel)', self.src)
        self.assertNotIn('a4_cached_puid_summary', self.src)
        self.assertNotIn('def copy_selected_files(', self.src)
        # a8: open in saved MIN/MAX preference, MIN on first use.
        self.assertNotIn('self._set_compact(False, persist=False)', self.src)
        self.assertNotIn('self.width() >= 1100', self.src)
        native = (ROOT / 'gui_qt/noark5_format_overview_v027_a9.py').read_text(encoding='utf-8')
        self.assertIn('value(_COMPACT_KEY, True)', native)

    def test_output_is_job_specific(self):
        self.assertIn("_OUTPUT_PREFIX + str(snapshot.job_id)", self.src)
        self.assertIn('def _choose_output(self):', self.src)

    def test_hide_only_step_three_open(self):
        self.assertIn("candidate.text().strip() != 'Åpne'", self.src)
        self.assertIn("'kontroller og kjøring'", self.src)


if __name__ == '__main__':
    unittest.main()

