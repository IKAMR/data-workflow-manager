from pathlib import Path
import importlib.util
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "delta_preflight.py"

spec = importlib.util.spec_from_file_location("delta_preflight", TOOL)
delta_preflight = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(delta_preflight)


class DeltaPreflightTests(unittest.TestCase):
    def test_documented_preflight_exists(self):
        doc = (ROOT / "docs" / "DELTA-PREFLIGHT.md").read_text(encoding="utf-8")
        self.assertIn("ikke leveringsklart", doc)
        self.assertIn("runtime-kjede", doc)
        self.assertIn("eksakte", doc)
        self.assertIn("berørte tester", doc)

    def test_active_runtime_uses_last_unaliased_import(self):
        text = (
            "from gui.persistent_app_a33 import WorkflowApp as _A33WorkflowApp\n"
            "from gui.persistent_app_a34 import run_gui\n"
            "from gui.persistent_app_a35 import run_gui as previous\n"
            '# from gui.persistent_app_a36 import run_gui\n'
            'example = "from gui.persistent_app_a37 import run_gui"\n'
        )
        self.assertEqual(delta_preflight.active_runtime_module(text), "persistent_app_a34")

    def _test_file(self, root, body):
        test = root / "tests" / "test_runtime.py"
        test.parent.mkdir(parents=True, exist_ok=True)
        test.write_text("from pathlib import Path\nROOT = Path(__file__).resolve().parents[1]\n" + body,
                        encoding="utf-8")
        return test

    def test_stale_runtime_expectation_is_blocker(self):
        with tempfile.TemporaryDirectory() as td:
            test = self._test_file(Path(td),
                'main = (ROOT / "main.py").read_text(encoding="utf-8")\n'
                'self.assertIn("from gui.persistent_app_a33 import run_gui", main)\n')
            problems = delta_preflight.stale_runtime_expectations(
                "from gui.persistent_app_a34 import run_gui\n", [test])
            self.assertEqual(len(problems), 1)
            self.assertIn("a33", problems[0])
            self.assertIn("a34", problems[0])

    def test_current_runtime_expectation_is_not_blocker(self):
        with tempfile.TemporaryDirectory() as td:
            test = self._test_file(Path(td),
                'main = (ROOT / "main.py").read_text(encoding="utf-8")\n'
                'self.assertIn("from gui.persistent_app_a34 import run_gui", main)\n')
            problems = delta_preflight.stale_runtime_expectations(
                "from gui.persistent_app_a34 import run_gui\n", [test])
            self.assertEqual(problems, [])

    def test_assertin_literal_extraction(self):
        literals = delta_preflight._assertin_literals(
            'self.assertIn("for tooltip in self._tooltips: tooltip._hide()", text)\n')
        self.assertEqual(literals, ["for tooltip in self._tooltips: tooltip._hide()"])

    def test_historical_imports_still_present_are_valid(self):
        with tempfile.TemporaryDirectory() as td:
            test = self._test_file(Path(td),
                'def test_legacy(self):\n'
                '    main = (ROOT / "main.py").read_text(encoding="utf-8")\n'
                '    self.assertIn("from gui.persistent_app_a33 import run_gui", main)\n'
                '    self.assertIn("from gui.persistent_app_a34 import run_gui", main)\n')
            main = ('from gui.persistent_app_a33 import run_gui\n'
                    'from gui.persistent_app_a34 import run_gui\n'
                    'from gui.persistent_app_a35 import run_gui\n')
            self.assertEqual(delta_preflight.stale_runtime_expectations(main, [test]), [])

    def test_self_test_fixture_and_non_main_target_are_not_runtime_contracts(self):
        with tempfile.TemporaryDirectory() as td:
            test = self._test_file(Path(td),
                'def test_example(self):\n'
                '    example = "from gui.persistent_app_a33 import run_gui"\n'
                '    self.assertIn("from gui.persistent_app_a33 import run_gui", example)\n'
                '    source = (ROOT / "gui" / "example.py").read_text()\n'
                '    self.assertIn("from gui.persistent_app_a33 import run_gui", source)\n')
            self.assertEqual(delta_preflight.stale_runtime_expectations(
                'from gui.persistent_app_a34 import run_gui\n', [test]), [])

    def test_literal_is_checked_only_against_its_own_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            version = root / "version.py"
            version.write_text('VERSION = "0.0.0"\n', encoding="utf-8")
            gui = root / "gui" / "dashboard.py"
            gui.parent.mkdir()
            gui.write_text('def _dashboard_counts(self):\n    pass\n', encoding="utf-8")
            test = self._test_file(root,
                'def test_version(self):\n'
                '    source = (ROOT / "version.py").read_text()\n'
                '    self.assertIn("VERSION", source)\n'
                'def test_gui(self):\n'
                '    source = (ROOT / "gui" / "dashboard.py").read_text()\n'
                '    self.assertIn("def _dashboard_counts", source)\n')
            with patch.object(delta_preflight, "ROOT", root):
                self.assertEqual(delta_preflight.broken_literal_contracts([version, gui], [test]), [])
                gui.write_text('pass\n', encoding="utf-8")
                problems = delta_preflight.broken_literal_contracts([version, gui], [test])
                self.assertEqual(len(problems), 1)
                self.assertIn('gui/dashboard.py', problems[0])
                self.assertNotIn('version.py', problems[0])
                gui.unlink()
                self.assertEqual(len(delta_preflight.broken_literal_contracts([gui], [test])), 1)

    def test_direct_reads_path_aliases_reassignment_and_open_handle(self):
        body = '''from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / 'gui/dashboard.py'
class Contract:
    def test_mixed(self):
        source = GUI.read_text()
        self.assertIn('def first_method(self)', source)
        source = (ROOT / 'version.py').read_text()
        self.assertIn('version marker', source)
        self.assertIn('def other_method(self)', (ROOT / 'gui' / 'other.py').read_text())
        with (ROOT / 'gui/third.py').open('r', encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('def third_method(self)', text)
'''
        self.assertEqual([(p, s) for p, s, _ in delta_preflight._literal_contracts(body)], [
            ('gui/dashboard.py', 'def first_method(self)'), ('version.py', 'version marker'),
            ('gui/other.py', 'def other_method(self)'), ('gui/third.py', 'def third_method(self)')])

    def test_dynamic_or_transformed_text_is_not_guessed(self):
        body = '''from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_mixed(self):
    source = (ROOT / 'gui.py').read_text().replace('a', 'b')
    self.assertIn('def missing_function()', source)
    source = (ROOT / 'gui.py').read_text()
    if flag:
        source = another_value
    self.assertIn('def missing_function()', source)
    for name in filenames:
        source = (ROOT / name).read_text()
        self.assertIn('def missing_function()', source)
    with self.assertRaises(AssertionError):
        self.assertIn('def missing_function()', (ROOT / 'gui.py').read_text())
'''
        self.assertEqual(delta_preflight._literal_contracts(body), [])

    def test_changed_test_is_included_without_production_change(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            test = self._test_file(root, '# no production token\n')
            with patch.object(delta_preflight, "ROOT", root):
                self.assertEqual(delta_preflight.impacted_tests([test], [test]), [test])

    def test_targeted_runner_resolves_sibling_test_helpers(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            test = self._test_file(root,
                'import unittest\nfrom fixture_helper import MARKER\n'
                'class Check(unittest.TestCase):\n'
                '    def test_marker(self):\n        self.assertEqual(MARKER, 42)\n')
            (test.parent / 'fixture_helper.py').write_text('MARKER = 42\n', encoding='utf-8')
            # Keep the deliberately failing child fixture out of the real
            # test report while still exercising the actual subprocess.
            run = subprocess.run
            def quiet_run(*args, **kwargs):
                return run(*args, **kwargs, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            with patch.object(delta_preflight, "ROOT", root), patch.object(
                    delta_preflight.subprocess, "run", side_effect=quiet_run):
                self.assertEqual(delta_preflight.run_test_files([test]), 0)
                (test.parent / 'fixture_helper.py').write_text('MARKER = 9\n', encoding='utf-8')
                self.assertNotEqual(delta_preflight.run_test_files([test]), 0)

    def test_git_paths_keep_non_ascii_and_spaces(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            filename = 'endrede f\u00e6rre.py'
            (root / filename).write_text('old = 1\n', encoding='utf-8')
            subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(root), '-c', 'user.name=QA', '-c',
                            'user.email=qa@example.invalid', '-c', 'commit.gpgsign=false',
                            'commit', '-qm', 'fixture'], check=True)
            (root / filename).write_text('old = 2\n', encoding='utf-8')
            (root / 'ny test.py').write_text('pass\n', encoding='utf-8')
            with patch.object(delta_preflight, 'ROOT', root):
                self.assertEqual(set(delta_preflight.changed_paths('HEAD')),
                                 {root / filename, root / 'ny test.py'})


if __name__ == "__main__":
    unittest.main()
