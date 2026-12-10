"""Supplementary, versioned local format definitions; never rewrite PRONOM evidence."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import re
import sqlite3
import stat

from app.noark5_document_workbench_v027_a6 import (
    DocumentWorkbenchError, _checked_db, _linked, _run, _safe_file, _sha,
    KNOWN_PUID,
)

UNKNOWN = '__unidentified__'
PREFIX_BYTES = 65536
LEDGER = 'dwm_format_assignments_v030_a12.sqlite'
EXAMPLE = {
    'id': 'tmp/001', 'version': 1, 'name': 'HTML – eksportert e-post',
    'category': 'Tekst', 'mime': 'text/html', 'reference_puid': 'fmt/96',
    'extensions': ['.html', '.htm'],
    'markers': ['<font', 'fra:', 'dato:', 'til:', 'tittel:', '<html'],
}



def definition(value):
    """Strict plain-text AND markers. No executable expressions or regex."""
    if not isinstance(value, dict):
        raise ValueError('Ugyldig formatdefinisjon')
    out = {}
    for key in ('id', 'name', 'category', 'mime', 'reference_puid'):
        item = value.get(key, '')
        if not isinstance(item, str) or len(item) > 240:
            raise ValueError('Ugyldig felt: ' + key)
        out[key] = item.strip()
    if not re.fullmatch(r'(?:fil|tmp)/[0-9]{3,9}', out['id']):
        raise ValueError('Format-ID må være fil/NNN eller tmp/NNN')
    if not out['name'] or not out['category']:
        raise ValueError('Formatnavn og kategori må fylles ut')
    if out['mime'] and not re.fullmatch(r'[\w.+-]+/[\w.+-]+', out['mime']):
        raise ValueError('Ugyldig MIME-type')
    if out['reference_puid'] and not KNOWN_PUID.fullmatch(out['reference_puid']):
        raise ValueError('PRONOM-referanse må være en PUID, f.eks. fmt/96')
    version = value.get('version')
    if type(version) is not int or version < 1:
        raise ValueError('Ugyldig regelversjon')
    out['version'] = version
    for key in ('registry_uid', 'standard_text_ref'):
        item = value.get(key, '')
        if not isinstance(item, str) or len(item) > 240:
            raise ValueError('Ugyldig felt: ' + key)
        out[key] = item.strip()
    if out['registry_uid'] and not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', out['registry_uid']):
        raise ValueError('Ugyldig registeridentitet')
    for key in ('extensions', 'markers'):
        items = value.get(key, [])
        if not isinstance(items, list) or len(items) > 30 or any(
                not isinstance(x, str) or not x.strip() or len(x) > 250 for x in items):
            raise ValueError('Ugyldige regelverdier: ' + key)
        out[key] = list(dict.fromkeys(x.strip().casefold() for x in items))
    if any(not re.fullmatch(r'\.[a-z0-9]{1,16}', x) for x in out['extensions']):
        raise ValueError('Filendelser må begynne med punktum')
    # An empty marker list means manual-only (never infer from suffix alone).
    return out


def read_registry(raw):
    values = [] if raw in (None, '') else json.loads(raw)
    if not isinstance(values, list) or len(values) > 1000:
        raise ValueError('Ugyldig DWM-formatregister')
    result = [definition(v) for v in values]
    keys = [(v['id'], v['version']) for v in result]
    if len(keys) != len(set(keys)):
        raise ValueError('Duplisert formatversjon')
    return result


def latest_definitions(registry):
    result = {}
    for value in map(definition, registry):
        prior = result.get(value['id'])
        if prior is None or value['version'] > prior['version']:
            result[value['id']] = value
    return sorted(result.values(), key=lambda v: v['id'])


def append_definition(registry, value):
    if len(registry) >= 1000:
        raise ValueError('Formatregisteret har nådd grensen på 1000 versjoner')
    prior = {v['id']: v['version'] for v in latest_definitions(registry)}
    new = definition({**value, 'version': prior.get(value['id'], 0) + 1})
    return [*registry, new]


def rule_matches(value, relative, header):
    rule = definition(value)
    if not rule['markers']:
        return False
    if rule['extensions'] and Path(relative).suffix.casefold() not in rule['extensions']:
        return False
    if header.startswith((b'\xff\xfe', b'\xfe\xff')):
        decoded = header.decode('utf-16', errors='replace')
    else:
        decoded = header.decode('utf-8', errors='replace')
    return all(marker in decoded.casefold() for marker in rule['markers'])


def _context(snapshot, meta, *, verify=False):
    db = _checked_db(snapshot, meta, digest=verify)
    run = _run(snapshot)
    if (run['raw_sha'] != meta.get('run_raw_sha256')
            or run['inventory_sha'] != meta.get('run_inventory_sha256')
            or str(run['source']) != meta.get('source_root')):
        raise DocumentWorkbenchError('Siegfried-kjøringen samsvarer ikke med filregisteret')
    if verify and (_sha(run['raw']) != run['raw_sha'] or _sha(run['inventory']) != run['inventory_sha']):
        raise DocumentWorkbenchError('Siegfried-evidens er endret')
    parent = run['work'] / 'noark5_evidence'
    ledger = parent / LEDGER
    if _linked(parent) or _linked(ledger) or (ledger.exists() and not ledger.is_file()):
        raise DocumentWorkbenchError('Utrygt klassifiseringsregister i Work')
    return db, run, ledger


def _read(path):
    conn = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    conn.execute('PRAGMA query_only=ON')
    return conn


def _key(run):
    return run['uid'], run['raw_sha'], run['inventory_sha']


def _create(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY, job_uid TEXT NOT NULL, run_sha TEXT NOT NULL,
        inventory_sha TEXT NOT NULL, rel TEXT NOT NULL, original_puid TEXT NOT NULL,
        source_sha TEXT NOT NULL, format_id TEXT NOT NULL, version INTEGER NOT NULL,
        definition_json TEXT NOT NULL, method TEXT NOT NULL, note TEXT NOT NULL,
        actor TEXT NOT NULL, recorded_utc TEXT NOT NULL)''')
    conn.execute('CREATE INDEX IF NOT EXISTS assignment_lookup ON assignments(job_uid,run_sha,inventory_sha,rel,id)')


def _latest(conn, run):
    return {r[0]: {'format_id': r[1], 'version': r[2], 'method': r[3],
                   'name': json.loads(r[4])['name'], 'reference_puid': json.loads(r[4])['reference_puid'],
                   'registry_uid': json.loads(r[4]).get('registry_uid', ''),
                   'standard_text_ref': json.loads(r[4]).get('standard_text_ref', ''),
                   'category': json.loads(r[4]).get('category', ''),
                   'mime': json.loads(r[4]).get('mime', ''),
                   'catalog_revision': json.loads(r[4]).get('catalog_revision', ''),
                   'master_origin': json.loads(r[4]).get('master_origin'),
                   'source_sha': r[5], 'note': r[6], 'actor': r[7], 'recorded_utc': r[8]}
            for r in conn.execute('''SELECT a.rel,a.format_id,a.version,a.method,a.definition_json,a.source_sha,a.note,a.actor,a.recorded_utc
                FROM assignments a JOIN (
                    SELECT max(id) id FROM assignments WHERE job_uid=? AND run_sha=? AND inventory_sha=? GROUP BY rel
                ) b ON a.id=b.id''', _key(run))}


def _scope(meta, part):
    if part and meta.get('xml_mapping', {}).get('state') != 'work_sha256_verified':
        raise DocumentWorkbenchError('Arkivdelfilter krever verifisert XML-kobling')
    return (' AND part_id=?', (part,)) if part else ('', ())


def group_key(current):
    ident = current.get('format_id', '')
    uid = current.get('registry_uid', '')
    # Same tmp/001 from two independent installations is not the same format.
    return ident + '@' + uid if ident.startswith('tmp/') and uid else ident


def view_unknown(snapshot, meta, *, part='', group='*', offset=0, limit=200):
    db, run, ledger = _context(snapshot, meta)
    assignments = {}
    if ledger.exists():
        with closing(_read(ledger)) as log:
            assignments = _latest(log, run)
    clause, args = _scope(meta, part)
    groups = {}
    rows = []
    total = 0
    with closing(_read(db)) as conn:
        for rel, size in conn.execute('SELECT rel,size FROM files WHERE puid=?' + clause + ' ORDER BY id', (UNKNOWN, *args)):
            current = assignments.get(rel, {})
            key = group_key(current)
            groups[key] = groups.get(key, 0) + 1
            if group == '*' or group == key:
                if offset <= total < offset + limit:
                    rows.append({'rel': rel, 'size': size, **current})
                total += 1
    return {'rows': rows, 'groups': groups, 'total': total}


def _read_identity(run, rel, size, mtime, *, header_only=False):
    path = _safe_file(run['source'], rel)
    before = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode) or (before.st_size, before.st_mtime_ns) != (size, mtime):
        raise DocumentWorkbenchError('Kildedokument er endret: ' + rel)
    with path.open('rb') as inp:
        header = inp.read(PREFIX_BYTES)
        digest = sha256(header)
        if not header_only:
            for block in iter(lambda: inp.read(1024 * 1024), b''):
                digest.update(block)
    after = path.stat(follow_symlinks=False)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise DocumentWorkbenchError('Kildedokument endret seg: ' + rel)
    return header, digest.hexdigest()


def classify(snapshot, meta, *, registry, selected=None, format_id='', note='', actor='',
             part='', progress=None, cancelled=None, config=None):
    """Explicit manual or rule run. One transaction; never assign identified files."""
    defs = latest_definitions(registry)
    manual = selected is not None
    if not manual and config:
        from app.format_projection_v030_a13 import master_approvals
        mappings = master_approvals(config)
        defs = [v for v in defs if (v['registry_uid'], v['id'], v['version']) not in mappings]
    all_unknown = selected == '*'
    chosen = set() if all_unknown else set(selected or ())
    if manual and ((not chosen and not all_unknown) or not note.strip() or not format_id):
        raise ValueError('Velg filer, format og begrunnelse')
    target = next((v for v in defs if v['id'] == format_id), None)
    official = bool(manual and KNOWN_PUID.fullmatch(format_id))
    if official:
        from app.format_projection_v030_a13 import official_catalog
        target = official_catalog(snapshot, meta, config or {}).get(format_id)
    if manual and target is None:
        raise ValueError('Ukjent DWM-format')
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 240:
        raise ValueError('Brukeridentitet mangler eller er ugyldig')
    if not isinstance(note, str) or len(note) > 1000:
        raise ValueError('Begrunnelse kan ha maksimalt 1000 tegn')
    db, run, ledger = _context(snapshot, meta, verify=True)
    clause, args = _scope(meta, part)
    stats = dict(assigned=0, unmatched=0, conflict=0, already=0)
    with closing(_read(db)) as source, closing(sqlite3.connect(ledger, timeout=15)) as log:
        _create(log)
        log.commit()
        log.execute('BEGIN IMMEDIATE')
        try:
            existing = _latest(log, run)
            found = set()
            count = source.execute('SELECT count(*) FROM files WHERE puid=?' + clause, (UNKNOWN, *args)).fetchone()[0]
            total = len(chosen) if manual and not all_unknown else count
            done = 0
            if progress:
                progress(0, total)
            for rel, size, mtime in source.execute('SELECT rel,size,mtime_ns FROM files WHERE puid=?' + clause + ' ORDER BY id', (UNKNOWN, *args)):
                if cancelled and cancelled():
                    raise DocumentWorkbenchError('Klassifisering avbrutt')
                if manual and not all_unknown and rel not in chosen:
                    continue
                if manual:
                    found.add(rel)
                done += 1
                if not manual and rel in existing:
                    stats['already'] += 1
                else:
                    if manual:
                        matches = [target]
                    else:
                        header, _ = _read_identity(run, rel, size, mtime, header_only=True)
                        matches = [v for v in defs if rule_matches(v, rel, header)]
                    if len(matches) != 1:
                        stats['conflict' if matches else 'unmatched'] += 1
                    else:
                        value = matches[0]
                        header, digest = _read_identity(run, rel, size, mtime)
                        if rel in existing and digest != existing[rel]['source_sha']:
                            raise DocumentWorkbenchError('Kildehash avviker fra tidligere klassifisering: ' + rel)
                        if not manual and not rule_matches(value, rel, header):
                            raise DocumentWorkbenchError('Regeltreff endret under lesing: ' + rel)
                        log.execute('INSERT INTO assignments VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                    (*_key(run), rel, UNKNOWN, digest, value['id'], value['version'],
                                     json.dumps(value, ensure_ascii=False, sort_keys=True),
                                     'manual_pronom' if official else 'manual' if manual else 'rule', note if manual else 'Alle innholdsmarkører traff',
                                     actor, datetime.now(timezone.utc).isoformat(timespec='seconds')))
                        stats['assigned'] += 1
                if progress and (done == 1 or done % 10 == 0 or done == total):
                    progress(done, total)
            if manual and not all_unknown and found != chosen:
                raise DocumentWorkbenchError('Valgte filer er ikke uidentifiserte i dette omfanget')
            if cancelled and cancelled():
                raise DocumentWorkbenchError('Klassifisering avbrutt')
            log.commit()
        except Exception:
            log.rollback()
            raise
    return stats


def group_selection(snapshot, meta, format_id, *, part=''):
    """Exact local group selection; immutable original PUID stays unknown."""
    if not (KNOWN_PUID.fullmatch(format_id) or re.fullmatch(r'(?:fil|tmp)/[0-9]{3,9}(?:@[0-9a-f-]{36})?', format_id)):
        raise ValueError('Ugyldig DWM-format-ID')
    db, run, ledger = _context(snapshot, meta, verify=True)
    if not ledger.exists():
        return {}
    with closing(_read(ledger)) as log:
        assigned = _latest(log, run)
    clause, args = _scope(meta, part)
    with closing(_read(db)) as conn:
        return {rel: assigned[rel] for (rel,) in conn.execute(
            'SELECT rel FROM files WHERE puid=?' + clause, (UNKNOWN, *args))
            if rel in assigned and group_key(assigned[rel]) == format_id}
