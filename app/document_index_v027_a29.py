"""Strict document scope and A6-compatible, source-bound reconciliation index.

New manifests supplement rather than replace historical Work artifacts. Keep
A6's index and annotation/copy contract, with an explicit A29 scope marker.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import sqlite3
import tempfile
from uuid import uuid4

from . import noark5_document_workbench_v027_a6 as a6
from .document_scope_v027_a29 import SCOPE_POLICY, document_root, inventory_key, reference_key, scope_name


def _scope(run):
    actual = document_root(run['source'])
    scope = scope_name(run['manifest'].get('source_scope'))
    if not scope or actual.name.upper() != scope:
        raise a6.DocumentWorkbenchError('Historisk eller ukjent Siegfried-omfang. '
            'Kj\u00f8r Siegfried p\u00e5 nytt for DOKUMENT/DOKUMENTER. Tidligere resultater beholdes.')
    return scope


def _cached(snapshot, run, scope):
    folder = run['work'] / a6.INDEX_DIR
    if a6._linked(folder) or not folder.is_dir():
        return None
    for path in sorted(folder.glob('*.json'), reverse=True):
        if not re.fullmatch(r'[a-f0-9]{32}\.json', path.name) or a6._linked(path):
            continue
        try:
            meta = a6._json(path)
            if (meta.get('scope_policy') != SCOPE_POLICY or meta.get('source_scope') != scope
                    or meta.get('run_id') != run['manifest']['run_id']
                    or meta.get('run_raw_sha256') != run['raw_sha']
                    or meta.get('run_inventory_sha256') != run['inventory_sha']
                    or meta.get('source_root') != str(run['source'])):
                continue
            a6._checked_db(snapshot, meta, digest=True)
            return meta
        except (OSError, ValueError):
            continue
    return None


def map_xml(conn, snapshot, source_root, *, cancelled=None):
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    from app.noark_object_browser_v027_a5 import _expected_source_sha
    xml = resolve_source_xml(snapshot.work, 'arkivstruktur.xml')
    if xml is None or a6._linked(xml) or not xml.is_file():
        return {'state': 'not_available', 'reason': 'arkivstruktur.xml er ikke tilgjengelig'}
    expected = _expected_source_sha(snapshot)
    if not expected:
        return {'state': 'not_attested', 'reason': 'Work har ikke kildehash for arkivstruktur.xml'}
    if (not xml.resolve(strict=True).is_relative_to(source_root.resolve(strict=True))
            or a6._sha(xml) != expected):
        return {'state': 'sha_mismatch', 'reason': 'XML samsvarer ikke med valgt Source/Work-evidens'}
    return map_attested_xml(conn, xml, expected, cancelled=cancelled)


def map_attested_xml(conn, xml: Path, expected: str, *, cancelled=None):
    """Stream existing Noark object/reference elements; no schema inference."""
    from lxml import etree
    conn.execute('CREATE TABLE xml_refs (rel TEXT PRIMARY KEY, part_id TEXT NOT NULL, '
                 'object_id TEXT NOT NULL, description_id TEXT NOT NULL, line INTEGER NOT NULL, '
                 'occurrences INTEGER NOT NULL, present INTEGER NOT NULL DEFAULT 0)')
    frames = []
    objects = descriptions = unresolved = events = 0
    if cancelled and cancelled():
        raise a6.DocumentWorkbenchError('Avbrutt under dokumentkobling')
    try:
        with xml.open('rb') as stream:
            for event, element in etree.iterparse(stream, events=('start', 'end'),
                    resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False):
                events += 1
                if events % 8192 == 0 and cancelled and cancelled():
                    raise a6.DocumentWorkbenchError('Avbrutt under dokumentkobling')
                name = element.tag.rsplit('}', 1)[-1] if isinstance(element.tag, str) else ''
                if event == 'start':
                    if len(frames) >= 128:
                        raise a6.DocumentWorkbenchError('For dyp XML-struktur')
                    frames.append(dict(name=name, id='', ref='', n=0, line=int(element.sourceline or 0)))
                    continue
                frame = frames[-1]
                if name == 'systemID' and len(frames) >= 2:
                    frames[-2]['id'] = (element.text or '').strip()[:500]
                if (name == 'referanseDokumentfil' and len(frames) >= 2
                        and frames[-2]['name'] == 'dokumentobjekt'):
                    frames[-2]['ref'] = (element.text or '').strip()
                    frames[-2]['n'] += 1
                if name == 'dokumentbeskrivelse':
                    descriptions += 1
                if name == 'dokumentobjekt':
                    objects += 1
                    key = reference_key(frame['ref']) if frame['n'] == 1 else ''
                    if not key:
                        unresolved += 1
                    else:
                        part = next((x['id'] for x in reversed(frames[:-1]) if x['name'] == 'arkivdel'), '')
                        desc = next((x['id'] for x in reversed(frames[:-1]) if x['name'] == 'dokumentbeskrivelse'), '')
                        conn.execute('INSERT INTO xml_refs(rel,part_id,object_id,description_id,line,occurrences) '
                                     'VALUES(?,?,?,?,?,1) ON CONFLICT(rel) DO UPDATE SET occurrences=occurrences+1',
                                     (key, part, frame['id'], desc, frame['line']))
                frames.pop()
                element.clear()
                if element.getparent() is not None:
                    while element.getprevious() is not None:
                        del element.getparent()[0]
    except etree.XMLSyntaxError as exc:
        raise a6.DocumentWorkbenchError('Kan ikke lese komplett XML for dokumentavstemming') from exc
    if frames or a6._sha(xml) != expected or (cancelled and cancelled()):
        raise a6.DocumentWorkbenchError('Kilden ble endret, avbrutt eller XML var ufullstendig')
    unique, duplicate, mapped = conn.execute(
        "SELECT count(*),coalesce(sum(occurrences-1),0),"
        "coalesce(sum(CASE WHEN part_id<>'' THEN 1 ELSE 0 END),0) FROM xml_refs").fetchone()
    if unique + duplicate + unresolved != objects:
        raise a6.DocumentWorkbenchError('Intern avstemming av dokumentobjekter stemmer ikke')
    return dict(state='work_sha256_verified', mapped_references=mapped,
                ambiguous_references=duplicate, xml_sha256=expected, document_objects=objects,
                document_descriptions=descriptions, unique_references=unique,
                repeated_object_references=duplicate, objects_without_usable_reference=unresolved)


def match_inventory_ref(conn, key):
    row = conn.execute('SELECT part_id,object_id,description_id,line,occurrences '
                       'FROM xml_refs WHERE rel=?', (key,)).fetchone()
    if row:
        conn.execute('UPDATE xml_refs SET present=1 WHERE rel=?', (key,))
    # Presence is established even for ambiguous object/part assignments.
    return row[:4] if row and row[0] and row[4] == 1 else ('', '', '', 0)


def finish_reconciliation(conn, mapping, total):
    if mapping['state'] != 'work_sha256_verified':
        return dict(state=mapping['state'], files_total=total, reason=mapping.get('reason', 'XML ikke verifisert'))
    found = conn.execute('SELECT count(*) FROM xml_refs WHERE present=1').fetchone()[0]
    unique = mapping['unique_references']
    if found > min(unique, total):
        raise a6.DocumentWorkbenchError('Filreferanser og fysisk inventar stemmer ikke')
    return dict(mapping, files_total=total, matched_references=found,
                missing_references=unique-found, files_without_usable_reference=total-found,
                files_minus_objects=total-mapping['document_objects'])


def build_document_index(snapshot, *, cancelled=None, progress=None, reuse=True):
    run = a6._run(snapshot)
    scope = _scope(run)
    if reuse:
        prior = _cached(snapshot, run, scope)
        if prior is not None:
            if (a6._sha(run['raw']) != run['raw_sha'] or
                    a6._sha(run['inventory']) != run['inventory_sha']):
                raise a6.DocumentWorkbenchError('Siegfried-raw/inventar er endret etter kjøring')
            return prior
    folder = a6._registry_folder(run['work'])
    fd, temporary = tempfile.mkstemp(prefix='.a29-', suffix='.sqlite', dir=folder)
    os.close(fd)
    stage = Path(temporary)
    db = published = None
    try:
        db = sqlite3.connect(stage)
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        # Keep the existing A6 file table exactly compatible with A7-A28.
        db.execute('CREATE TABLE files (id INTEGER PRIMARY KEY, rel TEXT NOT NULL, '
                   'puid TEXT NOT NULL, fmt TEXT NOT NULL, version TEXT NOT NULL, '
                   'ident_state TEXT NOT NULL, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, '
                   'part_id TEXT NOT NULL, doc_id TEXT NOT NULL, description_id TEXT NOT NULL, '
                   'xml_line INTEGER NOT NULL, search TEXT NOT NULL)')
        db.execute('CREATE INDEX files_by_format ON files(puid,id)')
        db.execute('CREATE INDEX files_by_part ON files(part_id,puid,id)')
        db.execute('CREATE TABLE inventory_keys (key TEXT PRIMARY KEY)')
        mapping = map_xml(db, snapshot, run['source'], cancelled=cancelled)
        counts = Counter()
        raw_hash, inventory_hash = sha256(), sha256()
        total = 0
        with run['raw'].open('rb') as raw, run['inventory'].open('rb') as inventory:
            while True:
                raw_line = raw.readline(a6.MAX_LINE_BYTES + 1)
                inv_line = inventory.readline(a6.MAX_LINE_BYTES + 1)
                if not raw_line and not inv_line:
                    break
                if (not raw_line or not inv_line or len(raw_line) > a6.MAX_LINE_BYTES
                        or len(inv_line) > a6.MAX_LINE_BYTES):
                    raise a6.DocumentWorkbenchError('Siegfried-inventar og filresultater er ufullstendige')
                raw_hash.update(raw_line)
                inventory_hash.update(inv_line)
                result, reference = json.loads(raw_line), json.loads(inv_line)
                if not isinstance(result, dict) or not isinstance(reference, dict):
                    raise a6.DocumentWorkbenchError('Ugyldig filregistrering')
                rel = reference.get('path')
                if (not isinstance(rel, str) or type(reference.get('size')) is not int
                        or type(reference.get('mtime_ns')) is not int
                        or reference['size'] < 0 or reference['mtime_ns'] < 0):
                    raise a6.DocumentWorkbenchError('Ugyldig filinventar')
                key = inventory_key(rel, scope)
                db.execute('INSERT INTO inventory_keys VALUES(?)', (key,))
                expected = a6._safe_file(run['source'], rel)
                if not a6._same_source_filename(result.get('filename'), expected):
                    raise a6.DocumentWorkbenchError('Siegfried-resultat og filinventar viser ulike filer')
                puid, fmt, version, state = a6._raw_record(result)
                part, doc_id, desc, line = ('', '', '', 0)
                if mapping['state'] == 'work_sha256_verified':
                    part, doc_id, desc, line = match_inventory_ref(db, key)
                search = ' '.join((rel, puid, fmt, version, part, doc_id)).casefold()
                db.execute('INSERT INTO files(rel,puid,fmt,version,ident_state,size,mtime_ns,'
                           'part_id,doc_id,description_id,xml_line,search) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                           (rel,puid,fmt,version,state,reference['size'],reference['mtime_ns'],part,doc_id,desc,line,search))
                counts[puid] += 1
                total += 1
                if total > a6.MAX_DOC_FILES:
                    raise a6.DocumentWorkbenchError('Dokumentindeksen er for stor')
                if total % 1000 == 0:
                    if cancelled and cancelled():
                        raise a6.DocumentWorkbenchError('Dokumentindeksering avbrutt')
                    if progress:
                        progress(total)
        if (total != run['total'] or raw_hash.hexdigest() != run['raw_sha']
                or inventory_hash.hexdigest() != run['inventory_sha']):
            raise a6.DocumentWorkbenchError('Siegfried-raw/inventar stemmer ikke med fullfort manifest')
        if cancelled and cancelled():
            raise a6.DocumentWorkbenchError('Dokumentindeksering avbrutt')
        if a6._sha(run['report']) != run['report_sha']:
            raise a6.DocumentWorkbenchError('Depotrapporten ble endret under dokumentindeksering')
        linked_files = db.execute("SELECT count(*) FROM files WHERE part_id<>''").fetchone()[0]
        reconciliation = finish_reconciliation(db, mapping, total)
        db.execute('DROP TABLE IF EXISTS xml_refs')
        db.execute('DROP TABLE inventory_keys')
        db.commit()
        db.close()
        db = None
        destination = folder / (uuid4().hex + '.sqlite')
        meta = dict(model_id=a6.MODEL, complete=True, scope_policy=SCOPE_POLICY,
                    source_scope=scope, job_uid=run['uid'], report_sha256=run['report_sha'],
                    run_id=run['manifest']['run_id'], run_raw_sha256=run['raw_sha'],
                    run_inventory_sha256=run['inventory_sha'], source_root=str(run['source']),
                    index_relative_path=a6.INDEX_DIR+'/'+destination.name,
                    index_sha256=a6._sha(stage), index_size=stage.stat().st_size,
                    index_mtime_ns=stage.stat().st_mtime_ns, files_total=total,
                    formats_total=len(counts), by_puid=dict(sorted(counts.items())),
                    linked_files=linked_files, unlinked_files=total-linked_files,
                    xml_mapping=mapping, reconciliation=reconciliation, automatic_approval=False)
        os.replace(stage, destination)
        published = destination
        a6._publish_manifest(folder, destination.with_suffix('.json'), meta)
        if progress:
            progress(total)
        return meta
    except (OSError, sqlite3.Error, UnicodeError, json.JSONDecodeError) as exc:
        raise a6.DocumentWorkbenchError('Kunne ikke bygge dokumentindeks: '+str(exc)) from exc
    finally:
        if db is not None:
            db.close()
        stage.unlink(missing_ok=True)
        if published is not None and not published.with_suffix('.json').is_file():
            published.unlink(missing_ok=True)
