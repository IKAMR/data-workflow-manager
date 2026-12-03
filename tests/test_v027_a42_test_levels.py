"""A42: three levels; targeted runs must never overwrite the full report."""
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class TestLevels(unittest.TestCase):
    def test_scripts_present_and_full_runner_unchanged(self):
        for name in ('test.bat','test-quick.bat','test-gui.bat','tests/run_targeted.py'):
            self.assertTrue((ROOT/name).is_file(), name)
        self.assertIn('tests\\run_tests.py',(ROOT/'test.bat').read_text(encoding='utf-8-sig'))

    def test_targeted_runner_keeps_canonical_results(self):
        runner=(ROOT/'tests/run_targeted.py').read_text(encoding='utf-8')
        self.assertNotIn('write_text(', runner)
        self.assertIn('test_v027_a34_multijob_analysis.py',runner)
        self.assertIn('test_release_prepare.py',runner)
        self.assertIn('test_v027_a42*.py',runner)

if __name__=='__main__': unittest.main()
