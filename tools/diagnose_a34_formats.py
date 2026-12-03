"""Diagnose intermittent A34 format-evidence failures, without changing Work.

Execute from repository root: py tools\diagnose_a34_formats.py
Fixtures are isolated TemporaryDirectory objects defined by the existing test.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
source = ROOT / 'tests' / 'test_v027_a34_multijob_analysis.py'
spec = importlib.util.spec_from_file_location('_a34_fixture_diagnostic', source)
if spec is None or spec.loader is None:
    raise SystemExit('Kunne ikke lese A34-testfixture')
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

errors = 0
for iteration in range(1, 11):
    test = module.MultiJobTests('test_puid_zero_only_for_complete_document_inventory')
    try:
        test.setUp()
        model = test.compare()
        rows = {row[0]: row[2:] for row in module.a34.puid_matrix(model)}
        observed = rows.get('fmt/14')
        expected = (2, 0, None)
        if observed != expected:
            errors += 1
            print(f'[{iteration}/10] FEIL: fmt/14={observed!r}, forventet={expected!r}')
            for job in model['jobs']:
                print(' ', job['job_id'], 'status=', job['state'],
                      'formats=', None if job['formats'] is None else job['formats'].get('run_id'),
                      'issues=', repr(job['issues']))
        else:
            print(f'[{iteration}/10] OK: fmt/14={observed!r}')
    finally:
        test.doCleanups()

print(f'Oppsummering: {errors} av 10 kjøringer avviker.')
raise SystemExit(1 if errors else 0)
