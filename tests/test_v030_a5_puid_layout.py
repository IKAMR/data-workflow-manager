"""Static regression checks; GUI tests should be run on Windows with PySide6."""
from pathlib import Path
import unittest
import tomllib

from tests.version_assertions import assert_release_at_least

ROOT = Path(__file__).resolve().parents[1]


class A5PuidLayoutTests(unittest.TestCase):
    def test_version_consistency(self):
        from version import VERSION
        version_text = (ROOT / 'version.py').read_text(encoding='utf-8')
        assert_release_at_least(self, version_text, '0.3.0', 5)
        with (ROOT / 'pyproject.toml').open('rb') as stream:
            self.assertEqual(tomllib.load(stream)['project']['version'],
                             VERSION.replace('-a', 'a'))

    def test_a4_entry_installs_a5(self):
        content = (ROOT / 'gui_qt/puid_export_v030_a4.py').read_text(encoding='utf-8')
        self.assertIn('install_a5_layout(window)', content)

    def test_a5_keeps_copy_engine_unmodified(self):
        script = (ROOT / 'gui_qt/puid_layout_v030_a5.py').read_text(encoding='utf-8')
        self.assertIn('PUID / filutkopiering', script)
        self.assertIn('self.areas.currentRowChanged.connect', script)
        self.assertIn('def _completed(self, value)', script)
        self.assertNotIn('def _copy_selected', script)
        self.assertNotIn('shutil.copy', script)


if __name__ == '__main__':
    unittest.main()
