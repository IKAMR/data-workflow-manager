"""Isolated, read-only technical receipt reader.

No index/source/report open, no writer lock, no index construction. The GUI
can stop this *process* even in a blocking filesystem read; it must wait for
actual process exit before releasing the operation reservation.
"""
from __future__ import annotations

from dataclasses import fields
from datetime import datetime
import json
import os
from pathlib import Path
import sys

MAX_ENTRIES = 1000
MAX_REQUEST = 128_000
MAX_WIRE = 8_000_000
ISSUES = ('foreign', 'other_operation', 'other_revision', 'legacy', 'invalid')


class ReceiptLimit(ValueError):
    pass


def read_history(selection, *, cancelled=None, progress=None):
    """Return historical A270 receipt payloads with explicit omission counts.

    The Work job identity is required, and an explicitly pinned report is
    matched exactly. Otherwise show distinct *historical* receipts from the
    selected UID; neither receipt contents nor their report hashes are a
    current integrity attestation.
    """
    from app import portable_insight_v027_a52 as access
    from app import insight_preparation_v027_a52 as prep
    from app.index_execution_v027_a55 import _identity, A270
    from app.index_diagnostics_v030_a30 import render_receipt
    from app.index_activity_v030_a32 import emit

    def phase(name, **counts):
        access._check(cancelled)
        emit(progress, name, **counts)
        access._check(cancelled)

    phase('receipt_work')
    root, stamp = _identity(selection, cancelled, progress=progress)
    phase('receipt_folder')
    folder = prep._folder(root, 'noark5_evidence/insight_index_runs')
    rows = []
    issues = dict.fromkeys(ISSUES, 0)
    seen = 0
    if folder is not None:
        # Nonrecursive; emit before each potentially blocking next()/read.
        phase('receipt_scan', done=0, unit='oppføringer')
        with os.scandir(folder) as stream:
            for entry in stream:
                path = Path(entry.path)
                access._check(cancelled)
                seen += 1
                if seen > MAX_ENTRIES:
                    raise ReceiptLimit('For mange indekskvitteringer i Work (grense 1000 oppføringer)')
                if path.name.endswith('.json'):
                    phase('receipt_read')
                    try:
                        doc, _ = access._read_json(root, path.relative_to(root).as_posix(), 1_000_000, cancelled)
                        if doc.get('format') != 'dwm.insight-index-run.v1':
                            issues['invalid'] += 1
                        elif doc.get('job_uid') != selection.job_uid:
                            issues['foreign'] += 1
                        elif doc.get('operation_id') != A270:
                            issues['other_operation'] += 1
                        elif ((selection.report_sha256 and doc.get('report_sha256') != selection.report_sha256)
                              or (selection.report_relative and doc.get('report_relative') != selection.report_relative)):
                            issues['other_revision'] += 1
                        elif not isinstance(doc.get('technical_diagnostics'), dict) or doc['technical_diagnostics'].get('format') != 'dwm.index-technical-diagnostics.v1':
                            issues['legacy'] += 1
                        else:
                            recorded = doc.get('recorded_at', '')
                            if type(recorded) is not str or len(recorded) > 64:
                                raise ValueError('Ugyldig tidspunkt')
                            if recorded:
                                datetime.fromisoformat(recorded)
                            report = doc.get('report_sha256')
                            if report and not access._hash(report):
                                raise ValueError('Ugyldig rapportidentitet')
                            payload = render_receipt(doc)
                            rows.append((recorded, path.name, payload, report or ''))
                    except (OSError, ValueError, TypeError):
                        access._check(cancelled)
                        issues['invalid'] += 1
                phase('receipt_scan', done=seen, unit='oppføringer')
    phase('receipt_verify')
    stamp.checked(root)
    access._check(cancelled)
    rows.sort(reverse=True)
    return {'receipts': rows, 'issues': issues, 'seen': seen,
            'folder_missing': folder is None}


def request_bytes(selection):
    data = {f.name: str(getattr(selection, f.name)) for f in fields(selection)}
    raw = json.dumps(data, ensure_ascii=True).encode('ascii')
    if len(raw) > MAX_REQUEST:
        raise ValueError('For stor forespørsel om indekskvitteringer')
    return raw


def serve(stdin, send):
    """Exactly one request; all file access occurs after the first signal."""
    from app.index_activity_v030_a32 import emit, MARKER
    from app.index_receipt_feedback_v030_a34 import exception_fields, exception_details, runtime_details
    phase = 'receipt_request'
    try:
        def progress(message):
            nonlocal phase
            match = MARKER.search(message)
            if match:
                phase = match[1]
            send({'type': 'progress', 'message': message})
        emit(progress, 'receipt_request')
        from app.insight_preparation_v027_a52 import JobSelection
        raw = stdin.read(MAX_REQUEST + 1)
        if len(raw) > MAX_REQUEST:
            raise ValueError('For stor forespørsel')
        data = json.loads(raw)
        keys = {f.name for f in fields(JobSelection)}
        if not isinstance(data, dict) or data.keys() != keys or any(type(v) is not str for v in data.values()):
            raise ValueError('Ugyldig forespørsel')
        data['work'] = Path(data['work'])
        history = read_history(JobSelection(**data), progress=progress)
        send({'type': 'result', 'history': history})
        return 0
    except Exception as exc:
        # Fixed categories only. No raw paths or archive content on IPC/error.
        code = ('limit' if isinstance(exc, ReceiptLimit) else
                'io' if isinstance(exc, OSError) else
                'import' if isinstance(exc, ImportError) else
                'invalid' if isinstance(exc, (ValueError,TypeError)) else 'internal')
        send({'type': 'error', 'code': code, 'phase': phase, **exception_fields(exc),
              'diagnostics': exception_details(exc), 'runtime': runtime_details()})
        return 1


def main():
    def send(message):
        sys.stdout.buffer.write(json.dumps(message, ensure_ascii=True, allow_nan=False).encode('ascii') + b'\n')
        sys.stdout.buffer.flush()
    return serve(sys.stdin.buffer, send)


if __name__ == '__main__':
    raise SystemExit(main())
