"""Physical release identity and history for v0.3.2 and later releases."""
from pathlib import Path
import tomllib
import unittest

from version import VERSION
from tests.version_assertions import assert_release_at_least

ROOT = Path(__file__).resolve().parents[1]


class Release032Tests(unittest.TestCase):
    def test_runtime_distribution_and_release_history(self):
        raw = (ROOT / 'version.py').read_text(encoding='utf-8')
        assert_release_at_least(self, raw, '0.3.2', 35)
        self.assertEqual(raw, f'APP_NAME = "Data Workflow Manager"\nVERSION = "{VERSION}"\n')
        with (ROOT / 'pyproject.toml').open('rb') as stream:
            self.assertEqual(tomllib.load(stream)['project']['version'], VERSION.replace('-a', 'a'))
        if VERSION == '0.3.2':
            self.assertTrue((ROOT / 'docs/RELEASE-v0.3.2.md').is_file())
            for path in ('CHANGELOG.md', 'docs/RELEASES.md'):
                self.assertEqual((ROOT / path).read_text(encoding='utf-8').count('## v0.3.2\n'), 1)


if __name__ == '__main__':
    unittest.main()
