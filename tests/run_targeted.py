"""Fast DWM testing without replacing the canonical full test report.

Run from the repository root using either test-quick.bat or test-gui.bat.
Only unittest tests are executed; test.bat remains the full release gate.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'tests'

# Explicitly bounded: avoids scanning every historical test on quick runs.
QUICK = (
    'test_v027_a44*.py',
    'test_v027_a43*.py',
    'test_v027_a42*.py',
    'test_v027_a41*.py',
    'test_v027_a40*.py',
    'test_v027_a39*.py',
    'test_v027_a34_multijob_analysis.py',
    'test_release_prepare.py',
    'test_release_promotion_guard.py',
)
GUI = QUICK + (
    'test_v027_a15_gui_compact.py',
    'test_v027_a16_splitter_and_wiring.py',
    'test_v027_a18_gui_log.py',
    'test_v027_a23_log_navigation.py',
    'test_v027_a25_run_status_cards.py',
    'test_v027_a29_qt_import_guard.py',
    'test_v027_a37_navigation.py',
    'test_v027_a38_siegfried_and_run_time.py',
    'test_v024_a2_gui_actions.py',
    'test_v022_a1_2_basic_multijob.py',
    'test_v020_a1_startup.py',
    'test_v020_a2_startup_visibility.py',
    'test_v020_a3_navigation_restore.py',
    'test_v0113_a2_basic_steps.py',
    'test_v0113_a3_fix3_navigation.py',
    'test_startup_disconnected_storage_a31.py',
)


def main(argv=None):
    parser = argparse.ArgumentParser(description='DWM targeted unittest runner')
    parser.add_argument('--level', required=True, choices=('quick', 'gui'))
    args = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    patterns = QUICK if args.level == 'quick' else GUI
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    used = set()
    missing = []
    for pattern in patterns:
        matches = sorted(TESTS.glob(pattern))
        if not matches:
            missing.append(pattern)
        for path in matches:
            if path.name in used:
                continue
            used.add(path.name)
            suite.addTests(loader.discover(str(TESTS), pattern=path.name,
                                           top_level_dir=str(TESTS)))
    if missing:
        print('Mangler testfiler:', ', '.join(missing), file=sys.stderr)
        return 2
    print(f'DWM {args.level.upper()} TEST: {len(used)} moduler, '
          f'{suite.countTestCases()} tester', flush=True)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print('Tester: {} | Feil: {} | Unntak: {} | Hoppet over: {}'.format(
        result.testsRun, len(result.failures), len(result.errors), len(result.skipped)),
        flush=True)
    # No docs/test-results output: full test.bat owns canonical reporting.
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
