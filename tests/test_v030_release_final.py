"""Exercise the real test.bat runner with the physical application version."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

from version import VERSION
from tests.version_assertions import assert_release_at_least

ROOT = Path(__file__).resolve().parents[1]


class Release030Tests(unittest.TestCase):
    def test_real_version_and_distribution_are_consistent(self):
        assert_release_at_least(self, (ROOT / 'version.py').read_text(encoding='utf-8'),
                                '0.3.0', 35)
        self.assertEqual(
            (ROOT / 'version.py').read_text(encoding='utf-8'),
            f'APP_NAME = "Data Workflow Manager"\nVERSION = "{VERSION}"\n',
        )
        with (ROOT / 'pyproject.toml').open('rb') as stream:
            self.assertEqual(tomllib.load(stream)['project']['version'],
                             VERSION.replace('-a', 'a'))
        if VERSION == '0.3.0':
            self.assertTrue((ROOT / 'docs/RELEASE-v0.3.0.md').is_file())
            history = (ROOT / 'docs/RELEASES.md').read_text(encoding='utf-8')
            self.assertEqual(history.count('## v0.3.0\n'), 1)

    def test_runner_discovers_all_tests_and_reports_actual_version(self):
        # Use the real runner and unchanged version file in an isolated
        # synthetic repository. Verify both exit status and report naming.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests = root / 'tests'
            tests.mkdir()
            shutil.copyfile(ROOT / 'version.py', root / 'version.py')
            shutil.copyfile(ROOT / 'tests/run_tests.py', tests / 'run_tests.py')
            fixture = tests / 'test_synthetic.py'
            for fail in (False, True):
                fixture.write_text(
                    'import unittest\n'
                    'class Sample(unittest.TestCase):\n'
                    '    def test_first(self): self.assertTrue(True)\n'
                    f'    def test_second(self): self.assertTrue({not fail!r})\n',
                    encoding='utf-8',
                )
                result = subprocess.run(
                    [sys.executable, '-B', str(tests / 'run_tests.py')],
                    cwd=root, capture_output=True, text=True,
                    encoding='utf-8', errors='replace', timeout=30,
                    env={**os.environ, 'PYTHONUTF8': '1'},
                )
                self.assertEqual(result.returncode, int(fail), result.stdout + result.stderr)
                report = root / 'docs/test-results' / f'v{VERSION}.md'
                text = report.read_text(encoding='utf-8')
                self.assertIn(f'# Testresultat v{VERSION}', text)
                self.assertIn('Tester kjørt: 2', text)
                summary = (report.parent / '.last-test-summary.txt').read_text(encoding='ascii')
                self.assertIn(f'FAILED={int(fail)}\n', summary)
                self.assertIn('TOTAL=2\n', summary)
                # Prevent a same-second fixture edit from reusing a cached
                # bytecode file, even if the interpreter ignores -B.
                shutil.rmtree(tests / '__pycache__', ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
