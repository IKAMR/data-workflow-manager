"""Work suggestions: explicit profile, diagnostics and no writes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from unittest.mock import patch

from app.work_registration_v030_a26 import propose, work_settings
from gui_qt.work_registration_v030_a26 import panel_settings


class WorkSuggestions(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'content' / '_work' / 'synthetic'
        self.source.mkdir(parents=True)
        self.setup = {'storage_layout_profile': 'ikamr_standard'}
        self.local = work_settings(self.setup, 'ikamr_standard')

    def test_unmarked_default_explains_matching_alternative(self):
        name, rows, reason = propose(self.source, self.setup)
        self.assertIn('Standard', name)
        self.assertFalse(rows)
        self.assertIn('source', reason)
        self.assertIn('Pakkeorientert', reason)
        self.assertIn('manuelt', reason)

    def test_local_choice_is_read_only(self):
        _, rows, _ = propose(self.source, self.local)
        self.assertEqual(rows[-1].path, self.root / 'repository_operations' / 'dwm' / 'a01')
        self.assertFalse((self.root / 'repository_operations').exists())
        self.assertEqual(self.setup, {'storage_layout_profile': 'ikamr_standard'})

    def test_disabled_and_missing_source(self):
        off = work_settings(self.setup, 'none')
        self.assertIn('slått av', propose(self.source, off)[2])
        self.assertIn('steg 1', propose('', off)[2])
        self.assertIn('steg 1', propose(self.source / 'missing', self.local)[2])

    def test_access_error_not_misreported_as_mismatch(self):
        with patch('app.work_registration_v030_a26.identity', side_effect=PermissionError('denied')):
            self.assertIn('tilgangen', propose(self.source, self.local)[2])

    def test_bad_subfolder(self):
        _, rows, message = propose(self.source, dict(self.local, app_work_subfolder='../bad'))
        self.assertFalse(rows)
        self.assertIn('Setup', message)

    def test_plan_uses_panel_choice(self):
        window = SimpleNamespace(api=SimpleNamespace(settings=self.setup))
        self.assertEqual(panel_settings(window), self.setup)
        window._a26_work_panel = SimpleNamespace(settings=lambda: self.local)
        self.assertTrue(panel_settings(window)['storage_layout_profile_selected'])

    @skipUnless(find_spec('PySide6'), 'Krever Qt')
    def test_switch_during_search_and_reset(self):
        from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton
        from gui_qt.work_registration_v030_a26 import install
        app = QApplication.instance() or QApplication([])
        group = QWidget()
        QVBoxLayout(group)
        window = SimpleNamespace(api=SimpleNamespace(settings=self.setup),
            basic_source_path=QLineEdit(str(self.source)), _a2_step_groups={'work': group},
            _a2_current_step='work', basic_work_path=QLineEdit('manual'))
        install(window)
        panel = window._a26_work_panel
        self.assertIn('Finn Work-forslag', [b.text() for b in panel.findChildren(QPushButton)])
        panel.refresh()
        panel.profile.setCurrentIndex(panel.profile.findData('ikamr_standard'))
        for _ in range(2):
            event = panel.queue.get(timeout=5)
            panel.queue.put(event)
            panel.poll()
        self.assertEqual(panel.rows[-1].path.name, 'a01')
        self.assertEqual(window.basic_work_path.text(), 'manual')
        window.basic_source_path.clear()
        self.assertEqual(panel.profile.currentIndex(), 0)
        self.assertFalse(panel.choose.isEnabled())
        self.assertTrue(panel.table.isHidden())
        group.close()
