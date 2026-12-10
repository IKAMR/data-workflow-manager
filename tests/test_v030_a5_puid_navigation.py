"""Regression checks for the A5 navigation delta without a Qt installation."""
import ast
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1] / 'gui_qt'


def method(module, name):
    """Execute the actual isolated method from source, with mock Qt controls."""
    tree = ast.parse((ROOT / module).read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(tree)
                if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace = {'QSignalBlocker': lambda _: nullcontext()}
    exec(compile(ast.Module(body=[node], type_ignores=[]), module, 'exec'),
         namespace)
    return namespace[name]


class PuidNavigationTests(unittest.TestCase):
    def setUp(self):
        self.select = method('noark5_format_overview_v027_a8.py', '_left_selected')
        self.sync = method('noark5_format_overview_v027_a9.py', '_sync_file_navigation')
        self.ui = SimpleNamespace(
            _a8_painting=False, _format_mode='files',
            types=Mock(), _a8_left_rows=[{'puid': 'fmt/18'}, {'puid': '__unidentified__'}],
            _file_puid='fmt/18', _preferred_puid='fmt/18',
            _file_cursors=[0, 100, 200], _file_page=2, meta={'files_total': 850},
            _worker_running=Mock(return_value=False), search=Mock(),
            _show_file_page=Mock(), _show_details=Mock(),
            level=Mock(), to_groups=Mock(), show_files=Mock())
        self.ui.types.currentRow.return_value = 1
        self.ui.level.currentData.return_value = 'dokumentfil'

    def test_switch_puid_restarts_file_query_on_page_one(self):
        self.select(self.ui)
        self.assertEqual(self.ui._file_puid, '__unidentified__')
        self.assertEqual(self.ui._preferred_puid, '__unidentified__')
        self.assertEqual(self.ui._file_cursors, [0])
        self.assertEqual(self.ui._file_page, 0)
        self.ui.search.clear.assert_called_once()
        self.ui._show_file_page.assert_called_once()
        self.ui._show_details.assert_not_called()

    def test_same_puid_does_not_reload(self):
        self.ui.types.currentRow.return_value = 0
        self.select(self.ui)
        self.ui._show_file_page.assert_not_called()
        self.assertEqual(self.ui._file_page, 2)

    def test_group_selection_only_updates_details(self):
        self.ui._format_mode = 'groups'
        self.select(self.ui)
        self.assertEqual(self.ui._preferred_puid, '__unidentified__')
        self.ui._show_details.assert_called_once()
        self.ui._show_file_page.assert_not_called()

    def test_busy_or_invalid_selection_does_not_reload(self):
        self.ui._worker_running.return_value = True
        self.select(self.ui)
        self.ui._worker_running.return_value = False
        self.ui.types.currentRow.return_value = -1
        self.select(self.ui)
        self.ui._show_file_page.assert_not_called()

    def test_back_enabled_only_in_file_mode(self):
        self.sync(self.ui)
        self.ui.to_groups.setEnabled.assert_called_with(True)
        self.ui.show_files.setEnabled.assert_called_with(False)
        self.ui._format_mode = 'groups'
        self.sync(self.ui)
        self.ui.to_groups.setEnabled.assert_called_with(False)
        self.ui.show_files.setEnabled.assert_called_with(True)
        self.ui.level.currentData.return_value = 'arkivdel'
        self.sync(self.ui)
        self.ui.to_groups.setEnabled.assert_called_with(False)
        self.ui.show_files.setEnabled.assert_called_with(False)

    def test_existing_back_button_moved_to_permanent_toolbar(self):
        source = (ROOT / 'noark5_format_overview_v027_a9.py').read_text(encoding='utf-8')
        self.assertIn('bar.addWidget(self.to_groups)', source)
        self.assertIn("self.to_groups.setText('← Til PUID-grupper')", source)
        self.assertNotIn('self.to_groups = QPushButton', source)


if __name__ == '__main__':
    unittest.main()
