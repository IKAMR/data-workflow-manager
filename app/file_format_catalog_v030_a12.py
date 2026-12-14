"""Application-neutral local definitions and read-only DAKM catalogue bridge.

Master owns fil/ IDs. Local tmp/ IDs are scoped by a persistent registry UUID.
The master's existing digest-checked JSON bundle may contain file_formats:
{schema_version: 1, definitions: [...]}. No change to the published bundle.
"""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import uuid

from app.dwm_format_registry_v030_a12 import definition, read_registry, latest_definitions


def local_path():
    return Path.home() / '.dakm' / 'file_formats.sqlite'


def _connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.execute('CREATE TABLE IF NOT EXISTS registry (uid TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS definitions (id TEXT, version INTEGER, data TEXT NOT NULL, PRIMARY KEY(id,version))')
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        if not conn.execute('SELECT uid FROM registry').fetchone():
            conn.execute('INSERT INTO registry VALUES (?)', (str(uuid.uuid4()),))
    return conn


def local_definitions(path=None):
    with closing(_connect(path or local_path())) as conn:
        return read_registry(json.dumps([json.loads(r[0]) for r in conn.execute('SELECT data FROM definitions ORDER BY id,version')]))


def save_local(value, *, existing=False, path=None):
    with closing(_connect(path or local_path())) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        uid = conn.execute('SELECT uid FROM registry').fetchone()[0]
        rows = [json.loads(r[0]) for r in conn.execute('SELECT data FROM definitions')]
        ids = {v['id']: v['version'] for v in latest_definitions(rows)}
        if existing:
            ident = value['id']
            if ident not in ids or not ident.startswith('tmp/'):
                raise ValueError('Kun lokale tmp-definisjoner kan redigeres')
        else:
            ident = 'tmp/' + str(max([int(k.split('/')[1]) for k in ids] or [0]) + 1).zfill(3)
        item = definition({**value, 'id': ident, 'registry_uid': uid, 'version': ids.get(ident, 0)+1})
        conn.execute('INSERT INTO definitions VALUES (?,?,?)', (ident, item['version'], json.dumps(item, ensure_ascii=False)))
        return item


def common_definitions(config):
    """Accept only a checked common DAKM release, never an arbitrary local fil/."""
    from app.knowledge_v027_a27 import CACHE, preferences
    path, _ = preferences(config)
    if not path:
        return []
    # Format definitions are loaded on explicit dialog open. Revalidate the
    # digest even for same-size rewrites with indistinguishable Windows timestamps.
    bundle = CACHE.load(path, force=True)
    section = bundle.bundle.get('file_formats')
    if section is None:
        return []
    if not isinstance(section, dict) or section.get('schema_version') != 1:
        raise ValueError('Ukjent filformatregister i DAKM-pakken')
    values = read_registry(json.dumps(section.get('definitions')))
    for item in values:
        if not item['id'].startswith('fil/'):
            raise ValueError('Felles DAKM-register skal kun inneholde fil/-ID')
        if item['standard_text_ref'] and item['standard_text_ref'] not in bundle.refs:
            raise ValueError('Ukjent standardtekstreferanse i DAKM')
    return values


def proposal(value):
    """Portable proposal for later master review. No file data or user notes."""
    item = definition(value)
    if not item['id'].startswith('tmp/') or not item['registry_uid']:
        raise ValueError('Forslag krever en lokal tmp-definisjon med registeridentitet')
    return {'schema_version': 1, 'kind': 'file_format_proposal',
            'origin': {'registry_uid': item['registry_uid'], 'id': item['id'], 'version': item['version']},
            'definition': item}
