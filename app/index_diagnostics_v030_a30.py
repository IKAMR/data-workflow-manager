"""Typed A270 diagnostics and local, allowlisted export (no archive content)."""
from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
from pathlib import Path

SQLITE_MAX_ROWS = (1 << 63) - 1
XML_TYPES = ('arkivstruktur.xml', 'loependejournal.xml', 'offentligjournal.xml', 'endringslogg.xml')
PHASES = ('preflight', 'objects', 'root_xml', 'verify', 'publish', 'finished')
LIMITS = ('sqlite_rows', 'path_chars', 'value_chars', 'xml_depth', 'object_type_chars')
ERROR_CODES = LIMITS + ('disk_full', 'memory', 'sqlite', 'xml_parse', 'io', 'failed', 'paused')
OPS = ('prepare_noark5_metadata_index', 'prepare_noark5_document_index')
STATES = ('finished', 'failed', 'paused', 'not_started')
_KNOWN_LABELS = {
    'sqlite_rows': 'SQLite-radkapasitet',
    'path_chars': 'lengde på feltsti (tegn)',
    'value_chars': 'lengde på enkeltverdi (tegn)',
    'xml_depth': 'XML-dybde',
    'object_type_chars': 'lengde på objekttype (tegn)',
}


def limit_error(error_type, phase, code, limit, observed, xml_type):
    """No value, dynamic XML path, identifier or actual file path in the error."""
    raw = {'phase': phase, 'code': code, 'limit': limit, 'observed': observed, 'xml_type': xml_type}
    data = clean_failure(raw)
    msg = (f'Indeksgrense {code}: {_KNOWN_LABELS[code]}; fase {phase}; '
           f'grense {limit:,}; målt {observed:,}; XML-type {xml_type}.').replace(',', ' ')
    exc = error_type(msg)
    exc.index_diagnostic = data
    return exc


def discard_staging(path):
    """Best-effort removal of owned staging only, preserving original failure.

    A permanently locked orphan without a complete manifest is not a usable
    index or a checkpoint. Never delete an earlier generation.
    """
    from time import sleep
    delays = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0)
    for attempt in range(len(delays)+1):
        try:
            Path(path).unlink(missing_ok=True)
            return True
        except OSError as exc:
            if getattr(exc,'winerror',None) not in (5,32,33) or attempt == len(delays):
                return False
            sleep(delays[attempt])


def clean_failure(value):
    if not isinstance(value, dict):
        return {}
    result = {}
    for name, allowed in (('phase', PHASES), ('code', ERROR_CODES), ('xml_type', XML_TYPES)):
        v = value.get(name)
        if type(v) is str and v in allowed:
            result[name] = v
    for name in ('limit', 'observed'):
        v = value.get(name)
        if type(v) is int and 0 <= v <= SQLITE_MAX_ROWS + 1:
            result[name] = v
    return result


def failure(exc, phase):
    typed = clean_failure(getattr(exc, 'index_diagnostic', None))
    if typed.get('code') in ERROR_CODES:
        return typed
    if isinstance(exc, MemoryError):
        code = 'memory'
    elif isinstance(exc, sqlite3.Error):
        ec = getattr(exc, 'sqlite_errorcode', 0) or 0
        code = 'disk_full' if ec & 255 == sqlite3.SQLITE_FULL else 'memory' if ec & 255 == sqlite3.SQLITE_NOMEM else 'sqlite'
    elif isinstance(exc, OSError):
        import errno
        code = 'disk_full' if exc.errno == errno.ENOSPC else 'io'
    elif isinstance(exc, SyntaxError):
        code = 'xml_parse'
    else:
        code = 'failed'
    return {'phase': phase if phase in PHASES else 'preflight', 'code': code}


def _number(value):
    return type(value) is int and 0 <= value <= SQLITE_MAX_ROWS or (
        type(value) is float and math.isfinite(value) and 0 <= value <= SQLITE_MAX_ROWS)


def _numbers(value, keys):
    return {key: value[key] for key in keys if key in value and _number(value[key])} if isinstance(value, dict) else {}


def export_payload(data):
    """Reconstruct, never redact a raw dictionary. Nested unknown fields are omitted."""
    from version import VERSION
    if not isinstance(data, dict):
        data = {}
    result = {'format': 'dwm.index-technical-diagnostics.v1', 'dwm_version': VERSION}
    version = data.get('dwm_version')
    if type(version) is str and re.fullmatch(r'[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}(?:-[ab][0-9]{1,5})?', version):
        result['dwm_version'] = version
    for name, allowed in (('operation_id', OPS), ('state', STATES), ('phase', PHASES),
                          ('strategy', ('new', 'reused', 'continued'))):
        v = data.get(name)
        if type(v) is str and v in allowed:
            result[name] = v
    result.update(_numbers(data, ('seconds','rows','objects','cpu_count','ram_bytes','work_free','temp_free','reserve','index_bytes')))
    xml = _numbers(data.get('xml_bytes'), XML_TYPES)
    if xml:
        result['xml_bytes'] = xml
    if (diag := clean_failure(data.get('failure'))):
        result['failure'] = diag
    for name in ('object_metrics', 'metadata_metrics'):
        if (m := _numbers(data.get(name), ('rows','bytes','source_bytes','seconds'))):
            result[name] = m
    return result


def for_run(operation, state, started, preflight=None, data=None, error=None):
    # Diagnostics are supplementary, never a prerequisite to completion.
    try:
        return _for_run(operation, state, started, preflight, data, error)
    except Exception:
        return {}


def _for_run(operation, state, started, preflight=None, data=None, error=None):
    from version import VERSION
    from time import monotonic
    import os
    out = {'dwm_version': VERSION, 'operation_id': operation, 'state': state,
           'seconds': max(0., round(monotonic()-started, 3)), 'cpu_count': os.cpu_count() or 0}
    try:
        from app.resource_host_v030_a27 import available_memory
        out['ram_bytes'] = available_memory()
    except (ImportError, OSError, ValueError, RuntimeError):
        pass
    if preflight is not None:
        out.update(work_free=preflight.work_free, temp_free=preflight.temp_free, reserve=preflight.reserve,
                   xml_bytes={key: sig[0] for key, _, sig in preflight.xml if sig})
    if data:
        out.update({k: data.get(k) for k in ('object_metrics','metadata_metrics')})
        out['strategy'] = data.get('build_mode')
        out['index_bytes'] = data.get('actual_index_bytes')
        out['objects'] = (data.get('object_metrics') or {}).get('rows')
        out['rows'] = (data.get('metadata_metrics') or {}).get('rows')
    if error:
        out['failure'] = error
        out['phase'] = error.get('phase')
    elif state == 'finished':
        out['phase'] = 'finished'
    return export_payload(out)


def render_receipt(receipt):
    if not isinstance(receipt, dict) or receipt.get('format') != 'dwm.insight-index-run.v1':
        raise ValueError('Velg en indekskvittering fra noark5_evidence/insight_index_runs.')
    data = receipt.get('technical_diagnostics')
    if not isinstance(data, dict) or data.get('format') != 'dwm.index-technical-diagnostics.v1':
        raise ValueError('Kvitteringen mangler strukturert a30-diagnostikk.')
    return json.dumps(export_payload(data), ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Vis lokal teknisk indeksdiagnostikk som JSON. Ingen automatisk oversending.')
    parser.add_argument('receipt', type=Path, help='En DWM-indekskvittering med a30-diagnostikk')
    args = parser.parse_args(argv)
    try:
        with args.receipt.open('rb') as f:
            raw = f.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError('Kvittering for stor')
        print(render_receipt(json.loads(raw)), end='')
        return 0
    except (OSError, ValueError, UnicodeError):
        parser.exit(1, 'Kunne ikke lese gyldig strukturert indeksdiagnostikk.\n')


if __name__ == '__main__':
    raise SystemExit(main())
