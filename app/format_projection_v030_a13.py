"""Source-preserving manual PRONOM and master-approved format projection."""
from contextlib import closing
from datetime import datetime, timezone
import json
import sqlite3

from app.dwm_format_registry_v030_a12 import (
    UNKNOWN, KNOWN_PUID, _context, _read, _latest, _scope, _key,
    _read_identity, _create, group_key, definition,
)
from app.noark5_format_overview_v027_a7 import mime_category, puid_overview
from app.noark5_document_workbench_v027_a6 import DocumentWorkbenchError


def official_catalog(snapshot, meta, config):
    """Candidates from verified run and optional digest-checked DAKM catalogue."""
    db, run, _ = _context(snapshot, meta, verify=True)
    result = {}
    with closing(_read(db)) as conn:
        for ident, name in conn.execute('SELECT puid,min(fmt) FROM files GROUP BY puid'):
            if KNOWN_PUID.fullmatch(ident):
                result[ident] = (name or ident, '', '', run['raw_sha'])
    from app.knowledge_v027_a27 import CACHE, preferences
    path, _ = preferences(config)
    if path:
        bundle = CACHE.load(path, force=True)
        for key, ref in bundle.refs.items():
            ident = key.removeprefix('pronom.format.')
            if KNOWN_PUID.fullmatch(ident) and ref.get('dataset') == 'pronom':
                result[ident] = (ref.get('name') or ident, ref.get('category') or '',
                                 ref.get('mime') or '', bundle.revision)
    values = {}
    for ident, (name, category, mime, revision) in result.items():
        default_category, default_mime = mime_category(ident, name)
        values[ident] = dict(id=ident, name=name, category=category or default_category,
            mime=mime or default_mime, reference_puid=ident, version=1, markers=[],
            extensions=[], registry_uid='', standard_text_ref='', catalog_revision=revision)
    return values


def master_approvals(config):
    """Exact versioned mapping from the published, digest-checked bundle."""
    from app.knowledge_v027_a27 import CACHE, preferences
    from app.file_format_catalog_v030_a12 import common_definitions
    path, _ = preferences(config)
    if not path:
        return {}
    definitions = {(v['id'], v['version']): v for v in common_definitions(config)}
    bundle = CACHE.load(path, force=True)
    # Reject a bundle replacement between reads instead of mixing releases.
    section = bundle.bundle.get('file_formats') or {}
    if {(v['id'], v['version']): definition(v) for v in section.get('definitions', [])} != definitions:
        raise ValueError('DAKM-pakken ble endret under lesing')
    result = {}
    approvals = section.get('approvals', [])
    if not isinstance(approvals, list) or len(approvals) > 10000:
        raise ValueError('Ugyldig mastermappingliste')
    for row in approvals:
        if not isinstance(row, dict) or not isinstance(row.get('origin'), dict) or not isinstance(row.get('target'), dict):
            raise ValueError('Ugyldig mastermapping')
        origin, target = row['origin'], row['target']
        if set(origin) != {'registry_uid','id','version'} or set(target) != {'id','version'}:
            raise ValueError('Ugyldige felt i mastermapping')
        local = definition(dict(origin, name='origin', category='origin'))
        if not local['id'].startswith('tmp/') or not local['registry_uid']:
            raise ValueError('Mastermapping krever lokal registeridentitet')
        key = (local['registry_uid'], local['id'], local['version'])
        if not isinstance(target['id'], str) or type(target['version']) is not int:
            raise ValueError('Ugyldig mål i mastermapping')
        value = definitions.get((target['id'], target['version']))
        if value is None or key in result:
            raise ValueError('Ugyldig eller duplisert mastermapping')
        result[key] = dict(value, master_origin=origin, catalog_revision=bundle.revision)
    return result


def promote(snapshot, meta, *, config, actor, part='', progress=None, cancelled=None, **_):
    if not actor or not actor.strip():
        raise ValueError('Brukeridentitet kreves')
    mappings = master_approvals(config)
    db, run, ledger = _context(snapshot, meta, verify=True)
    stats = dict(assigned=0, unmatched=0, conflict=0, already=0)
    if not mappings or not ledger.exists():
        return stats
    clause, args = _scope(meta, part)
    with closing(_read(db)) as source, closing(sqlite3.connect(ledger, timeout=15)) as log:
        _create(log)
        log.commit()
        log.execute('BEGIN IMMEDIATE')
        try:
            existing = _latest(log, run)
            total = source.execute('SELECT count(*) FROM files WHERE puid=?' + clause, (UNKNOWN, *args)).fetchone()[0]
            if progress:
                progress(0, total)
            done = 0
            for rel, size, mtime in source.execute('SELECT rel,size,mtime_ns FROM files WHERE puid=?' + clause, (UNKNOWN, *args)):
                if cancelled and cancelled():
                    raise DocumentWorkbenchError('Masterovergang avbrutt')
                prior = existing.get(rel)
                done += 1
                if not prior:
                    if progress and (done % 10 == 0 or done == total):
                        progress(done, total)
                    continue
                value = mappings.get((prior['registry_uid'], prior['format_id'], prior['version']))
                if value:
                    _, digest = _read_identity(run, rel, size, mtime)
                    if digest != prior['source_sha']:
                        raise DocumentWorkbenchError('Kildehash avviker fra lokal klassifisering')
                    log.execute('INSERT INTO assignments VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (*_key(run), rel, UNKNOWN, digest, value['id'], value['version'],
                         json.dumps(value, ensure_ascii=False, sort_keys=True),
                         'master_approved', 'Publisert mastermapping', actor,
                         datetime.now(timezone.utc).isoformat(timespec='seconds')))
                    stats['assigned'] += 1
                else:
                    stats['already'] += 1
                if progress:
                    progress(done, total)
            if cancelled and cancelled():
                raise DocumentWorkbenchError('Masterovergang avbrutt')
            log.commit()
        except Exception:
            log.rollback()
            raise
    return stats


def supplemented_overview(snapshot, meta, *, part=''):
    """One effective count per file; retain the original count and reassignment provenance."""
    raw = puid_overview(snapshot, meta, part_id=part)
    rows = {r['puid']: dict(id=r['puid'], name=r['format'], category=r['group'],
            mime=r['mime'], original=r['files'], incoming=0, outgoing=0) for r in raw}
    db, run, ledger = _context(snapshot, meta)
    if ledger.exists():
        with closing(_read(ledger)) as log:
            assigned = _latest(log, run)
        clause, args = _scope(meta, part)
        with closing(_read(db)) as conn:
            for (rel,) in conn.execute('SELECT rel FROM files WHERE puid=?' + clause, (UNKNOWN, *args)):
                current = assigned.get(rel)
                if not current:
                    continue
                key = group_key(current)
                row = rows.setdefault(key, dict(id=key, name=current['name'],
                    category=current['category'], mime=current['mime'], original=0,
                    incoming=0, outgoing=0))
                row['incoming'] += 1
                rows[UNKNOWN]['outgoing'] += 1
    for row in rows.values():
        row['effective'] = row['original'] + row['incoming'] - row['outgoing']
    return sorted(rows.values(), key=lambda r: (-r['effective'], r['id']))
