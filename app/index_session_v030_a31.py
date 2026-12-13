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


def diagnostic_receipts(selection, *, cancelled=None):
    """Read only bounded A270 receipts from this job's authoritative Work."""
    from app import portable_insight_v027_a52 as access
    from app import insight_preparation_v027_a52 as prep
    from app.index_execution_v027_a55 import _identity,A270
    from app.index_diagnostics_v030_a30 import render_receipt
    root,stamp=_identity(selection,cancelled)
    folder=prep._folder(root,'noark5_evidence/insight_index_runs')
    result=[]
    if folder is not None:
        for n,path in enumerate(folder.iterdir()):
            access._check(cancelled)
            if n>=1000: raise ValueError('For mange indekskvitteringer i Work')
            if not path.name.endswith('.json'): continue
            try:
                doc,_=access._read_json(root,path.relative_to(root).as_posix(),1_000_000,cancelled)
                if doc.get('job_uid')!=selection.job_uid or doc.get('operation_id')!=A270:
                    continue
                payload=render_receipt(doc)
                result.append((str(doc.get('recorded_at','')),path.name,payload))
            except (OSError,ValueError,TypeError):
                access._check(cancelled)
    stamp.checked(root)
    return tuple(sorted(result,reverse=True))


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
