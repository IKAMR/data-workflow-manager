"""Separate stable index binding from volatile UI and workflow observations."""
from __future__ import annotations

import os


def _path(value):
    return os.path.normcase(os.path.normpath(str(value))) if value else ''


def changes(before, after, *, writing=False):
    """Do not use Scope equality: autosave, labels and progress are not evidence.

    The afterwork executor still verifies the report, Source and pinned
    approvals; a matching GUI binding alone never authorizes writing.
    """
    a = {t.job_id: t for t in before.targets}
    b = {t.job_id: t for t in after.targets}
    reasons = []
    if a.keys() != b.keys() or any(a[k].uid != b[k].uid for k in a.keys() & b.keys()):
        reasons.append('jobbidentitet / jobbutvalg')
    pairs = [(a[k], b[k]) for k in a.keys() & b.keys()]
    if any(_path(x.source) != _path(y.source) for x, y in pairs):
        reasons.append('Source')
    if any(_path(x.work) != _path(y.work) for x, y in pairs):
        reasons.append('Work')
    if any((x.operations, x.profile) != (y.operations, y.profile) for x, y in pairs):
        reasons.append('kjøreplan')
    if before.limits != after.limits or before.policy != after.policy:
        reasons.append('policy')
    if writing and any(x.cursor != y.cursor for x, y in pairs):
        reasons.append('kontrollpunkt')
    return tuple(reasons)


def diagnostic_receipts(selection, *, cancelled=None, progress=None):
    """Compatibility projection of bounded historical receipt reading."""
    from app.index_receipts_v030_a33 import read_history
    result=read_history(selection,cancelled=cancelled,progress=progress)
    return tuple(tuple(row[:3]) for row in result['receipts'])


def export_diagnostic(path, payload, targets):
    """Export only a new file explicitly chosen outside registered Source/Work."""
    from pathlib import Path
    path=Path(path).resolve(strict=False)
    for target in targets:
        for directory in (target.source,target.work):
            if directory and path.is_relative_to(Path(directory).resolve(strict=False)):
                raise ValueError('Velg en eksportmappe utenfor Source og Work')
    with path.open('x',encoding='utf-8',newline='\n') as output:
        output.write(payload)
