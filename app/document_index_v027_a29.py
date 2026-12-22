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
import shutil
import tempfile
from uuid import uuid4

from . import noark5_document_workbench_v027_a6 as a6
from .document_scope_v027_a29 import SCOPE_POLICY, document_root, inventory_key, reference_key, scope_name, REFERENCE_MODEL, REFERENCE_LABELS, reference_issue


def _scope(run):
    actual = document_root(run['source'])
    scope = scope_name(run['manifest'].get('source_scope'))
    if not scope or actual.name.upper() != scope:
        raise a6.DocumentWorkbenchError('Historisk eller ukjent Siegfried-omfang. '
            'Kj\u00f8r Siegfried p\u00e5 nytt for DOKUMENT/DOKUMENTER. Tidligere resultater beholdes.')
    return scope


def _source_matches(meta, run):
    # The live builder resolves Windows 8.3 paths to long paths. The
    # offline reader cannot resolve Source (and must not access it).
    # Preserve both the verified canonical path and the recorded spelling.
    def token(value):
        return os.path.normcase(os.path.normpath(str(value or '')))
    from noark5_workflow.core.portable_work_v032_a14 import location_for_work
    location = location_for_work(run['work']) if run.get('work') else None
    def portable_token(value):
        return token(location.live(value) if location else value)
    recorded = run['manifest'].get('source_root')
    saved_recorded = meta.get('source_root_recorded')
    if saved_recorded is not None:
        if not recorded or portable_token(saved_recorded) != portable_token(recorded):
            return False
        if run.get('work_only'):
            return True
    return portable_token(meta.get('source_root')) == portable_token(run['source'])


def _cached(snapshot, run, scope, *, diagnostics=None, cancelled=None):
    folder = run['work'] / a6.INDEX_DIR
    if a6._linked(folder.parent) or a6._linked(folder) or not folder.is_dir():
        if diagnostics is not None:diagnostics.add('Registermappe mangler eller er ikke tilgjengelig')
        return None
    for path in sorted(folder.glob('*.json'), reverse=True):
        if cancelled and cancelled(): raise InterruptedError('Avbrutt')
        if not re.fullmatch(r'[a-f0-9]{32}\.json', path.name) or a6._linked(path):
            continue
        try:
            meta = a6._json(path)
            if meta.get('run_id') != run['manifest']['run_id']:
                if diagnostics is not None: diagnostics.add('Register gjelder annen Siegfried-kjøring')
                continue
            checks = (
                (meta.get('reference_model') == REFERENCE_MODEL, 'Eldre registermodell uten referansedetaljer'),
                ((meta.get('reconciliation') or {}).get('state') == 'work_sha256_verified', 'XML-avstemming ikke verifisert'),
                (meta.get('scope_policy') == SCOPE_POLICY and meta.get('source_scope') == scope, 'Registerets dokumentomfang samsvarer ikke'),
                (meta.get('run_raw_sha256') == run['raw_sha'] and meta.get('run_inventory_sha256') == run['inventory_sha'], 'Registerets raw-/inventarrevisjon samsvarer ikke'),
                (_source_matches(meta, run), 'Registerets registrerte Source samsvarer ikke'),
                (meta.get('files_total') == run['manifest'].get('files_total'), 'Registerets filantall samsvarer ikke'),
                (not meta.get('canonical_sha256') or not run.get('canonical_sha') or meta['canonical_sha256']==run['canonical_sha'], 'Registerets A210-revisjon samsvarer ikke'),
            )
            failed = [message for ok,message in checks if not ok]
            if failed:
                if diagnostics is not None: diagnostics.update(failed)
                continue
            from app.noark_object_browser_v027_a5 import _expected_source_sha
            expected = _expected_source_sha(snapshot)
            if not expected or (meta.get('reconciliation') or {}).get('xml_sha256') != expected:
                if diagnostics is not None: diagnostics.add('XML-kildefingeravtrykk samsvarer ikke eller mangler')
                continue
            from app.individual_analysis_v027_a46 import _digest
            db = a6._checked_db(snapshot, meta)
            if _digest(db,cancelled) != meta.get('index_sha256'):
                raise a6.DocumentWorkbenchError('Dokumentindeks har endret SHA-256')
            from contextlib import closing
            with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
                conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())),5000)
                actual = conn.execute('SELECT count(*) FROM files').fetchone()[0]
                observations = dict(conn.execute('SELECT category,count(*) FROM reference_diagnostics GROUP BY category'))
            if actual != meta['files_total'] or observations != meta['reconciliation'].get('reference_counts') or set(observations)-set(REFERENCE_LABELS):
                raise a6.DocumentWorkbenchError('Registerets lagrede tellinger/referansemodell samsvarer ikke med databasen')
            return meta
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
            if cancelled and cancelled(): raise InterruptedError('Avbrutt')
            if diagnostics is not None: diagnostics.add('Register kunne ikke verifiseres: '+str(exc))
            continue
    if diagnostics is not None and not diagnostics:diagnostics.add('Ingen gjenbrukbare registermanifester funnet')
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
    conn.execute('CREATE TABLE reference_diagnostics (id INTEGER PRIMARY KEY, part_id TEXT NOT NULL, '
                 'object_id TEXT NOT NULL, description_id TEXT NOT NULL, line INTEGER NOT NULL, '
                 'reference TEXT NOT NULL, reference_count INTEGER NOT NULL, truncated INTEGER NOT NULL, '
                 'rel TEXT NOT NULL, category TEXT NOT NULL)')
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
                    if frames[-2]['n'] == 0:
                        frames[-2]['ref'] = element.text or ''
                    frames[-2]['n'] += 1
                if name == 'dokumentbeskrivelse':
                    descriptions += 1
                if name == 'dokumentobjekt':
                    objects += 1
                    key = reference_key(frame['ref']) if frame['n'] == 1 else ''
                    part = next((x['id'] for x in reversed(frames[:-1]) if x['name'] == 'arkivdel'), '')
                    desc = next((x['id'] for x in reversed(frames[:-1]) if x['name'] == 'dokumentbeskrivelse'), '')
                    raw_ref = frame['ref']
                    issue = reference_issue(raw_ref, frame['n'])
                    conn.execute('INSERT INTO reference_diagnostics(part_id,object_id,description_id,line,'
                                 'reference,reference_count,truncated,rel,category) VALUES(?,?,?,?,?,?,?,?,?)',
                                 (part, frame['id'], desc, frame['line'], raw_ref[:4096], frame['n'],
                                  int(len(raw_ref)>4096), key, issue or ('invalid' if not key else '')))
                    if not key:
                        unresolved += 1
                    else:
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
    conn.execute("UPDATE reference_diagnostics SET category='missing_file' WHERE category='' "
                 "AND rel IN (SELECT rel FROM xml_refs WHERE present=0)")
    conn.execute("UPDATE reference_diagnostics SET category='shared' WHERE category='' "
                 "AND rel IN (SELECT rel FROM xml_refs WHERE occurrences>1)")
    conn.execute("DELETE FROM reference_diagnostics WHERE category=''")
    conn.execute('CREATE INDEX ref_category ON reference_diagnostics(category,id)')
    conn.execute('CREATE INDEX ref_part ON reference_diagnostics(part_id,category,id)')
    detail_counts = dict(conn.execute('SELECT category,count(*) FROM reference_diagnostics GROUP BY category'))
    return dict(mapping, reference_counts=detail_counts, files_total=total, matched_references=found,
                missing_references=unique-found, files_without_usable_reference=total-found,
                files_minus_objects=total-mapping['document_objects'])


def selected_inventory(snapshot, *, cancelled=None):
    """A210 is the authority, never the newest directory when A210 exists."""
    from app import individual_analysis_v027_a46 as a46
    from app.validation_presentation_v030_a2 import saved_inventory
    return saved_inventory(a46.bind_context(snapshot, cancelled=cancelled), cancelled=cancelled)


def _check_selected(run, inventory, cancelled=None):
    from app import individual_analysis_v027_a46 as a46
    if not inventory:
        raise a6.DocumentWorkbenchError('Ingen verifisert Siegfried-kilde i valgt A210. Kontroller lagret grunnlag.')
    work = run['work']
    base = run['folder'].relative_to(work).as_posix()
    if (inventory.get('manifest') != base+'/manifest.json'
            or inventory.get('source') != base+'/pronom_statistics.json'
            or inventory.get('files') != run['total']
            or inventory.get('scope') != _scope(run)):
        raise a6.DocumentWorkbenchError('A29 og valgt A210-inventar samsvarer ikke')
    for rel, key in ((inventory['manifest'],'manifest_sha'),(inventory['source'],'sha'),
                     ('noark5_evidence/canonical-results.json','canonical_sha')):
        if a46._digest(a46.work_file(work,rel),cancelled) != inventory.get(key):
            raise a6.DocumentWorkbenchError('Valgt A210-grunnlag er endret. Last grunnlaget på nytt.')
    canonical,_=a46._read(a46.work_file(work,'noark5_evidence/canonical-results.json'),
        expected=inventory['canonical_sha'],cancelled=cancelled)
    ref=(canonical.get('a7_evidence_sources') or {}).get('siegfried_pronom') or {}
    if any(ref.get(a)!=inventory.get(b) for a,b in
           (('file','source'),('sha256','sha'),('manifest','manifest'),('manifest_sha256','manifest_sha'))):
        raise a6.DocumentWorkbenchError('A29 samsvarer ikke med valgt A210-kildereferanse')
    if run['work'].is_relative_to(run['source']) or run['source'].is_relative_to(run['work']):
        raise a6.DocumentWorkbenchError('Source og Work må være separate mapper')


def _selected_run(snapshot, inventory, cancelled=None):
    # Preserve the legacy specialist route for historical Work without A210;
    # new jobs and guided review always require an exact A210 selection.
    work = getattr(snapshot,'work',None)
    if inventory is None and work is not None:
        canonical = Path(work)/'noark5_evidence/canonical-results.json'
        if canonical.exists() or a6._linked(canonical):
            inventory = selected_inventory(snapshot,cancelled=cancelled)
    if inventory is None:
        return a6._run(snapshot), None
    if not inventory or not inventory.get('run_id'):
        raise a6.DocumentWorkbenchError('Ingen verifisert Siegfried-kilde i valgt A210. Kontroller lagret grunnlag.')
    run = a6._run(snapshot,selected_run=inventory['run_id'])
    _check_selected(run,inventory,cancelled)
    run['canonical_sha']=inventory['canonical_sha']
    return run,inventory


def _preflight(run, snapshot):
    """Conservative capacity guard, not a promise of final size or ETA."""
    from app.ks_xml_evidence_v023_a19 import resolve_source_xml
    xml = resolve_source_xml(snapshot.work,'arkivstruktur.xml')
    if xml is None:
        raise a6.DocumentWorkbenchError('Kildeverifisert XML mangler; A29 kan ikke klargjøres')
    minimum = 2*(run['raw'].stat().st_size + run['inventory'].stat().st_size) + 2*Path(xml).stat().st_size + 64*1024**2
    if shutil.disk_usage(run['work']).free < minimum:
        raise a6.DocumentWorkbenchError('For lite ledig Work-plass for konservativt A29-ressursanslag')


def find_verified_register(snapshot, inventory=None, *, cancelled=None):
    """Read-only manifest/DB verification against exact A210; no build."""
    run,inventory = _selected_run(snapshot,inventory,cancelled)
    meta = _cached(snapshot,run,_scope(run),cancelled=cancelled)
    if cancelled and cancelled():
        raise InterruptedError('Avbrutt')
    return meta


def find_saved_register(snapshot, inventory=None, *, cancelled=None, verify_raw=False, diagnostics=None):
    """Verify saved A29 against selected A210 using Work only (Source may be offline)."""
    from app import individual_analysis_v027_a46 as a46
    if inventory is None:
        inventory = selected_inventory(snapshot,cancelled=cancelled)
    if not inventory:
        return None
    work,report,uid,report_sha = a6._work(snapshot)
    canonical = 'noark5_evidence/canonical-results.json'
    canonical_data,_ = a46._read(a46.work_file(work,canonical),
        expected=inventory['canonical_sha'],cancelled=cancelled)
    ref = (canonical_data.get('a7_evidence_sources') or {}).get('siegfried_pronom') or {}
    if any(ref.get(a)!=inventory.get(b) for a,b in
           (('file','source'),('sha256','sha'),('manifest','manifest'),('manifest_sha256','manifest_sha'))):
        raise a6.DocumentWorkbenchError('Valgt A210-kildereferanse samsvarer ikke')
    m,_ = a46._read(a46.work_file(work,inventory['manifest']),
        expected=inventory['manifest_sha'],cancelled=cancelled)
    a46._read(a46.work_file(work,inventory['source']),expected=inventory['sha'],cancelled=cancelled)
    scope=scope_name(m.get('source_scope'))
    if (m.get('job_uid')!=uid or m.get('run_id')!=inventory['run_id']
            or m.get('files_total')!=inventory['files'] or not scope or scope!=inventory['scope']
            or not m.get('source_root') or not all(a6.HEX_SHA.fullmatch(str(m.get(k) or ''))
                       for k in ('raw_sha256','inventory_sha256'))):
        raise a6.DocumentWorkbenchError('Siegfried-manifest: jobb, run, filantall, scope eller kildehash samsvarer ikke')
    run=dict(work=work,source=m['source_root'],manifest=m,work_only=True,
             raw_sha=m['raw_sha256'],inventory_sha=m['inventory_sha256'],canonical_sha=inventory['canonical_sha'])
    meta=_cached(snapshot,run,scope,diagnostics=diagnostics,cancelled=cancelled)
    if verify_raw:
        base=inventory['manifest'].rsplit('/',1)[0]
        for rel,digest in ((base+'/siegfried_files.jsonl',run['raw_sha']),
                           (base+'/file_inventory.jsonl',run['inventory_sha'])):
            if a46._digest(a46.work_file(work,rel),cancelled)!=digest:
                raise a6.DocumentWorkbenchError('Siegfried-raw/inventar er endret etter kjøring')
    a46.check_cancel(cancelled)
    return meta


def register_status(snapshot, inventory, *, cancelled=None):
    """A read-only inspection. Distinguish absent inputs and failed validation."""
    if not inventory:
        return 'missing_input',None,'Siegfried-grunnlag ikke dokumentert/verifisert i valgt A210'
    try:
        diagnostics=set()
        meta = find_saved_register(snapshot,inventory,cancelled=cancelled,verify_raw=True,diagnostics=diagnostics)
        if meta is not None:
            return 'ready',meta,'Verifisert lagret A29-register for valgt A210'
        return 'missing_or_stale',None,'; '.join(sorted(diagnostics)) or 'A29-register mangler eller samsvarer ikke med valgt grunnlag'
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
        if cancelled and cancelled():raise InterruptedError('Avbrutt')
        return 'blocked',None,str(exc)


def build_document_index(snapshot, *, cancelled=None, progress=None, reuse=True, reuse_only=False, phase=None, inventory=None):
    if phase: phase('Verifiserer lagret Siegfried-manifest og eksisterende register')
    run, inventory = _selected_run(snapshot, inventory, cancelled)
    scope = _scope(run)
    if reuse:
        prior = _cached(snapshot, run, scope,cancelled=cancelled)
        if prior is not None:
            from app.individual_analysis_v027_a46 import _digest
            if (_digest(run['raw'],cancelled) != run['raw_sha'] or
                    _digest(run['inventory'],cancelled) != run['inventory_sha']):
                raise a6.DocumentWorkbenchError('Siegfried-raw/inventar er endret etter kjøring')
            if cancelled and cancelled(): raise InterruptedError('Avbrutt')
            if inventory is not None: _check_selected(run,inventory,cancelled)
            return prior
    if reuse_only:
        return None
    if cancelled and cancelled(): raise InterruptedError('Avbrutt')
    if inventory is not None:
        if phase: phase('Kontrollerer ledig Work-plass for A29')
        _preflight(run,snapshot)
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
        if phase: phase('Verifiserer og leser arkivstruktur.xml')
        mapping = map_xml(db, snapshot, run['source'], cancelled=cancelled)
        if inventory is not None and mapping['state'] != 'work_sha256_verified':
            raise a6.DocumentWorkbenchError('A29-referansegrunnlag ikke verifisert: '+mapping.get('reason',mapping['state']))
        if phase: phase('Leser lagret Siegfried og dokumentinventar')
        counts = Counter()
        raw_hash, inventory_hash = sha256(), sha256()
        total = 0
        from noark5_workflow.core.portable_work_v032_a14 import location_for_work
        location = location_for_work(run['work'])
        with run['raw'].open('rb') as raw, run['inventory'].open('rb') as inventory_stream:
            while True:
                raw_line = raw.readline(a6.MAX_LINE_BYTES + 1)
                inv_line = inventory_stream.readline(a6.MAX_LINE_BYTES + 1)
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
                if not a6._same_source_filename(location.live(result.get('filename')) if location else result.get('filename'), expected):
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
        if phase: phase('Fullfører avstemming og publiserer verifisert register')
        linked_files = db.execute("SELECT count(*) FROM files WHERE part_id<>''").fetchone()[0]
        reconciliation = finish_reconciliation(db, mapping, total)
        db.execute('DROP TABLE IF EXISTS xml_refs')
        db.execute('DROP TABLE inventory_keys')
        db.commit()
        db.close()
        db = None
        destination = folder / (uuid4().hex + '.sqlite')
        meta = dict(model_id=a6.MODEL, complete=True, scope_policy=SCOPE_POLICY, reference_model=REFERENCE_MODEL,
                    source_scope=scope, job_uid=run['uid'], report_sha256=run['report_sha'],
                    run_id=run['manifest']['run_id'], run_raw_sha256=run['raw_sha'],
                    run_inventory_sha256=run['inventory_sha'], source_root=str(run['source']),
                    source_root_recorded=run['manifest']['source_root'],
                    index_relative_path=a6.INDEX_DIR+'/'+destination.name,
                    index_sha256=a6._sha(stage), index_size=stage.stat().st_size,
                    index_mtime_ns=stage.stat().st_mtime_ns, files_total=total,
                    formats_total=len(counts), by_puid=dict(sorted(counts.items())),
                    linked_files=linked_files, unlinked_files=total-linked_files,
                    xml_mapping=mapping, reconciliation=reconciliation, automatic_approval=False)
        if inventory is not None:
            meta['canonical_sha256']=inventory['canonical_sha']
            _check_selected(run,inventory,cancelled)
            if reconciliation.get('state') != 'work_sha256_verified':
                raise a6.DocumentWorkbenchError('A29 ikke publisert: '+str(reconciliation.get('reason') or reconciliation.get('state')))
        if cancelled and cancelled(): raise InterruptedError('Avbrutt før publisering')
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


def reference_database(snapshot, meta):
    if (not meta or meta.get('reference_model') != REFERENCE_MODEL
            or (meta.get('reconciliation') or {}).get('state') != 'work_sha256_verified'):
        raise a6.DocumentWorkbenchError('Detaljer ikke tilgjengelige. Klargjør dokumentregisteret (A29).')
    return a6._checked_db(snapshot, meta, digest=True)


def reference_counts(db, part_id='', *, cancelled=None):
    from contextlib import closing
    where, args = (' WHERE part_id=?', (part_id,)) if part_id else ('', ())
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)) as conn:
        conn.set_progress_handler(lambda: int(bool(cancelled and cancelled())),5000)
        return dict(conn.execute('SELECT category,count(*) FROM reference_diagnostics'+where+
                                 ' GROUP BY category', args))


def reference_page(db, part_id='', category='', offset=0, limit=100):
    from contextlib import closing
    if category and category not in REFERENCE_LABELS or not 1 <= limit <= 100 or offset < 0:
        raise ValueError('Ugyldig referansefilter')
    clauses, args = [], []
    if part_id:
        clauses.append('part_id=?'); args.append(part_id)
    if category:
        clauses.append('category=?'); args.append(category)
    where = ' WHERE '+' AND '.join(clauses) if clauses else ''
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        total = conn.execute('SELECT count(*) FROM reference_diagnostics'+where, args).fetchone()[0]
        rows = conn.execute('SELECT * FROM reference_diagnostics'+where+
                            ' ORDER BY id LIMIT ? OFFSET ?', [*args,limit,offset])
        return total, [dict(row) for row in rows]


def observation_fields(row, meta):
    label = REFERENCE_LABELS[row['category']]
    ref = row['reference']
    suffix = ' [forkortet]' if row['truncated'] or len(ref)>1800 else ''
    message = f"{label}. Lagret referanse: {ref[:1800]!r}{suffix}. "
    # Keep the index and row identity even if the source IDs are exceptionally long.
    context = (f"Dokumentobjekt | A29 {meta['index_sha256']} | rad {row['id']} | "
               f"linje {row['line']} | arkivdel {row['part_id'][:400]} | "
               f"dokumentbeskrivelse {row['description_id'][:400]} | dokumentobjekt {row['object_id'][:400]}")
    return message, context
