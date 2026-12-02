"""One source-bound professional annotation per selected collection.

No new technical findings, format policy, or depot approval. All/value selectors
are pinned to immutable evidence; explicit selections retain exact member IDs.
Only the report-bound depot annotation ledger is written.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json
import re
import sqlite3

from app.document_scope_v027_a29 import SCOPE_POLICY, linked, scope_name
from app.knowledge_v027_a27 import note_with_provenance

SCHEMA = 'dwm.analysis.collection.v1'
PAGE_SIZE = 100
MAX_SELECTED = 5000
REVIEW_TYPES = (
    ('Merknad', 'note', 'note'),
    ('Avvik', 'deviation', 'deviation'),
    ('Faglig akseptert i valgt samling (ikke vedtak)', 'accepted', 'note'),
    ('Krever avklaring', 'clarify', 'question'),
    ('Akseptabelt avvik (ikke vedtak)', 'accepted_deviation', 'accepted_deviation'),
    ('Oppfølging', 'follow_up', 'follow_up'),
    ('Spørsmål', 'question', 'question'),
)
REVIEW_LABELS = {code: label for label, code, _ in REVIEW_TYPES}
REVIEW_KINDS = {code: kind for _, code, kind in REVIEW_TYPES}
DECISIONS = frozenset(('accepted', 'deviation', 'clarify'))


class CollectionError(ValueError):
    pass


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             allow_nan=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def _file_sha(path):
    digest = sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def scope_text(scope):
    return 'Hele uttrekket' if scope == 'extract' else 'Arkivdel ' + scope[5:]


def _check_scope(snapshot, scope):
    if scope == 'extract':
        return
    if not isinstance(scope, str) or not scope.startswith('part:') or not scope[5:]:
        raise CollectionError('Velg et entydig uttrekk eller en arkivdel.')
    matches = [p for p in snapshot.parts
               if str((p.get('archive_part') or {}).get('system_id') or '') == scope[5:]]
    if len(matches) != 1:
        raise CollectionError('Arkivdelen mangler entydig system-ID. Velg omfang på nytt.')


def _id(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 256 or '\x00' in value:
        raise CollectionError('Funn mangler entydig lagret identifikator.')
    return value


def _selected(values, *, file_ids=False):
    if isinstance(values, (str, bytes)):
        raise CollectionError('Velg forekomster eksplisitt.')
    result = tuple(values)
    if not 1 <= len(result) <= MAX_SELECTED:
        raise CollectionError(f'Velg 1–{MAX_SELECTED} enkeltforekomster, eller bruk hele gruppen.')
    if file_ids:
        if any(type(v) is not int or v <= 0 for v in result):
            raise CollectionError('Ugyldig fil-ID.')
    else:
        for v in result:
            _id(v)
    if len(set(result)) != len(result):
        raise CollectionError('Samlingen inneholder dupliserte forekomster.')
    return tuple(sorted(result))


def _count(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdigit():
        return int(value)
    return None


def _descriptor(domain, key, scope, evidence, selector, count, part_counts=None):
    if type(count) is not int or count <= 0:
        raise CollectionError('Samlingen har ingen dokumenterte forekomster.')
    payload = dict(schema=SCHEMA, domain=domain, key=key, scope=scope,
                   evidence=evidence, selection=selector, member_count=count)
    if part_counts is not None:
        payload['part_counts'] = dict(sorted(part_counts.items()))
    return {**payload, 'collection_id': _digest(payload)}


def _membership(record):
    """Recover membership descriptor, excluding review and text provenance."""
    data = record.get('collection')
    if not isinstance(data, dict) or data.get('schema') != SCHEMA:
        return None
    result = {k: v for k, v in data.items() if k not in ('review', 'dakm_sources', 'source_file_sha256')}
    key = result.get('collection_id')
    scope = result.get('scope')
    selector = result.get('selection')
    if (result.get('domain') not in ('metadata', 'format')
            or not isinstance(result.get('key'), str)
            or not isinstance(scope, str) or not (scope == 'extract' or scope.startswith('part:'))
            or type(result.get('member_count')) is not int or result['member_count'] <= 0
            or not isinstance(result.get('evidence'), dict) or not isinstance(selector, dict)
            or selector.get('mode') not in ('all', 'value', 'selected')):
        return None
    if selector.get('mode') == 'value' and (result['domain'] != 'metadata' or
            not isinstance(selector.get('value'), str)):
        return None
    if selector.get('mode') == 'selected':
        members = selector.get('members')
        if not isinstance(members, list) or len(members) != result['member_count'] or len(members) > MAX_SELECTED:
            return None
        if result['domain'] == 'metadata' and any(not isinstance(m, str) for m in members):
            return None
        if result['domain'] == 'format' and any(not isinstance(m, dict) or
                type(m.get('id')) is not int or not isinstance(m.get('path'), str) or
                not isinstance(m.get('part_id'), str) for m in members):
            return None
    try:
        if key != _digest({k: v for k, v in result.items() if k != 'collection_id'}):
            return None
    except (ValueError, TypeError):
        return None
    return result


def describe_collection(record):
    desc = _membership(record)
    if not desc:
        return ''
    sel = desc.get('selection') or {}
    mode = sel.get('mode')
    if mode == 'value':
        selected = 'Verdigruppe: ' + (sel.get('value') or '(tom verdi)')
    elif mode == 'selected':
        selected = 'Egendefinert utvalg'
    else:
        selected = ('Alle lagrede avviksforekomster' if desc['domain'] == 'metadata'
                    else 'Alle filer i PUID-gruppen i valgt omfang')
    return (f"{REVIEW_LABELS.get(record['collection'].get('review'), 'Ukjent vurdering')} · "
            f"{desc['member_count']} {'forekomster' if desc['domain'] == 'metadata' else 'filer'} · "
            f"{scope_text(desc['scope'])} · {selected}")


class MetadataPopulation:
    """All saved deviation occurrences for one control in one exact scope."""
    def __init__(self, snapshot, metadata_id, scope='extract'):
        self.snapshot, self.key, self.scope = snapshot, metadata_id, scope
        _check_scope(snapshot, scope)
        if not isinstance(metadata_id, str) or not re.fullmatch(r'M\d{3}', metadata_id):
            raise CollectionError('Velg en dokumentert metadatakontroll.')
        if not snapshot.findings_complete:
            raise CollectionError('Forekomstgrunnlaget er ufullstendig. Samlingen kan ikke lagres.')
        validation = snapshot.report.get('delivery_validation') or {}
        rules = [r for r in validation.get('rules', ()) if isinstance(r, dict)
                 and r.get('metadata_id') == metadata_id]
        if len(rules) != 1:
            raise CollectionError('Metadatakontrollen er ikke entydig i rapporten.')
        all_rows = [f for f in snapshot.findings if f.get('metadata_id') == metadata_id]
        expected = _count(rules[0].get('delivery_deviations'))
        if expected is not None and expected != len(all_rows):
            raise CollectionError('Antall lagrede avvik stemmer ikke med kontrollrapporten.')
        # Reject duplicate or missing identities even if the affected rows would
        # be outside the selected archive part: no ambiguous member IDs.
        all_ids = [_id(f.get('finding_uid')) for f in all_rows]
        if len(set(all_ids)) != len(all_ids):
            raise CollectionError('Kontrollen har dupliserte funn-ID-er.')
        self.rows = tuple(sorted((dict(f) for f in all_rows if scope == 'extract' or
                                 str(f.get('archive_part_id') or '') == scope[5:]),
                                key=lambda f: f['finding_uid']))
        self.by_id = {f['finding_uid']: f for f in self.rows}
        self.count = len(self.rows)
        self.version = str(validation.get('version') or '')
        self.evidence = dict(source='delivery-funn.jsonl', population_sha256=_digest(self.rows),
                             noark_version=self.version)
        self.groups = tuple(sorted(Counter(str(f.get('value') or '') for f in self.rows).items(),
                                   key=lambda v: (-v[1], v[0])))
        self.report_sha = None
        self.findings_sha = None

    def page(self, page=0, *, search='', value=None):
        rows = [f for f in self.rows if (value is None or str(f.get('value') or '') == value)
                and (not search or search.casefold() in ' '.join(str(f.get(k) or '') for k in
                     ('finding_uid', 'value', 'object_id', 'archive_part_id', 'file', 'message')).casefold())]
        start = page * PAGE_SIZE
        return [dict(id=f['finding_uid'], value=str(f.get('value') or ''),
                     context=str(f.get('object_id') or ''), part=str(f.get('archive_part_id') or ''),
                     source=str(f.get('file') or '') + ' ' + str(f.get('lines') or ''))
                for f in rows[start:start+PAGE_SIZE]], len(rows)

    def select(self, mode='all', *, value=None, ids=()):
        if mode == 'all':
            rows, sel = self.rows, {'mode': 'all'}
        elif mode == 'value' and isinstance(value, str):
            rows = tuple(f for f in self.rows if str(f.get('value') or '') == value)
            sel = {'mode': 'value', 'value': value}
        elif mode == 'selected':
            keys = _selected(ids)
            if not set(keys).issubset(self.by_id):
                raise CollectionError('Valgt forekomst finnes ikke i kontrollens omfang.')
            rows = tuple(self.by_id[k] for k in keys)
            sel = {'mode': 'selected', 'members': list(keys)}
        else:
            raise CollectionError('Ugyldig samlingsvalg.')
        parts = Counter(str(f.get('archive_part_id') or '') for f in rows)
        return _descriptor('metadata', self.key, self.scope, self.evidence, sel, len(rows), parts)

    def selected_ids(self, descriptor):
        sel = descriptor['selection']
        if sel['mode'] == 'selected':
            return frozenset(sel['members'])
        if sel['mode'] == 'value':
            return frozenset(f['finding_uid'] for f in self.rows if str(f.get('value') or '') == sel['value'])
        return frozenset(self.by_id)


def _metadata_fresh(pop):
    """Check the exact report and its saved findings, not current Source XML."""
    from app.noark5_document_workbench_v027_a6 import _work
    from app.analysis_workspace_v027_a2 import _read_findings
    work, report, _uid, report_sha = _work(pop.snapshot)
    if linked(report) or linked(report.parent) or linked(report.with_name('delivery-funn.jsonl')):
        raise CollectionError('Rapportgrunnlaget kan ikke være en lenke.')
    if json.loads(report.read_text(encoding='utf-8-sig')) != pop.snapshot.report:
        raise CollectionError('Rapporten er endret. Åpne Analyse på nytt.')
    path = report.with_name('delivery-funn.jsonl')
    before = _file_sha(path)
    rows, complete = _read_findings(report.parent, work)
    after = _file_sha(path)
    expected = _count((pop.snapshot.report.get('delivery_validation') or {}).get('finding_count'))
    if not complete or before != after or (expected is not None and expected != len(rows)):
        raise CollectionError('Lagrede forekomster er ufullstendige eller endret.')
    current = MetadataPopulation(replace(pop.snapshot, findings=rows, findings_complete=True),
                                 pop.key, pop.scope)
    if current.evidence != pop.evidence or _file_sha(report) != report_sha:
        raise CollectionError('Forekomstgrunnlaget er endret. Åpne Analyse på nytt.')
    if pop.report_sha is not None and (pop.report_sha != report_sha or pop.findings_sha != before):
        raise CollectionError('Rapport eller forekomster er endret siden samlingen ble åpnet.')
    return report, report_sha, before


def open_metadata_population(snapshot, metadata_id, scope='extract'):
    pop = MetadataPopulation(snapshot, metadata_id, scope)
    _, pop.report_sha, pop.findings_sha = _metadata_fresh(pop)
    return pop


def _validated_metadata_record(snapshot, target, record, populations=None):
    desc = _membership(record)
    if not desc or desc.get('domain') != 'metadata' or record.get('status') == 'closed':
        return None
    if (target.level != 'collection' or target.scope != desc.get('scope')
            or target.control != 'metadata:' + str(desc.get('key') or '')
            or target.item != desc.get('collection_id')):
        return None
    try:
        key = (desc['key'], desc['scope'])
        cache = populations if populations is not None else {}
        if key not in cache:
            cache[key] = MetadataPopulation(snapshot, *key)
        pop = cache[key]
        sel = desc['selection']
        rebuilt = pop.select(sel['mode'], value=sel.get('value'), ids=sel.get('members', ()))
        if rebuilt != desc:
            return None
        return pop, desc
    except (ValueError, TypeError, KeyError):
        return None


def metadata_collection_applies(snapshot, target, record, row_scope, populations=None):
    validated = _validated_metadata_record(snapshot, target, record, populations)
    if not validated:
        return False
    _, desc = validated
    return row_scope == 'extract' or (row_scope.startswith('part:') and
           desc['part_counts'].get(row_scope[5:], 0) > 0)


def metadata_member_marks(snapshot, records, metadata_id, scope):
    """Count shared notes on concrete members; never duplicate note text."""
    from app.analysis_annotations_v027_a4 import annotated_record_ids
    populations = {}
    result = Counter()
    for target, record in annotated_record_ids(records):
        if target.level != 'collection' or target.control != 'metadata:' + metadata_id:
            continue
        if not metadata_collection_applies(snapshot, target, record, scope, populations):
            continue
        validated = _validated_metadata_record(snapshot, target, record, populations)
        if validated:
            pop, desc = validated
            result.update(uid for uid in pop.selected_ids(desc) if scope == 'extract' or
                          str(pop.by_id[uid].get('archive_part_id') or '') == scope[5:])
    return result


class FilePopulation:
    """Read the verified A29 SQLite index; no new scan and no Source writes."""
    def __init__(self, snapshot, meta, puid, scope='extract'):
        from app.noark5_document_workbench_v027_a6 import _checked_db
        _check_scope(snapshot, scope)
        if (meta.get('scope_policy') != SCOPE_POLICY or not scope_name(meta.get('source_scope'))
                or not isinstance(puid, str) or puid not in (meta.get('by_puid') or {})):
            raise CollectionError('Velg en PUID fra et korrekt dokumentavgrenset inventar.')
        if scope != 'extract' and (meta.get('xml_mapping') or {}).get('state') != 'work_sha256_verified':
            raise CollectionError('Arkivdel krever kildeverifisert filkobling.')
        self.snapshot, self.meta, self.key, self.scope = snapshot, meta, puid, scope
        self.db = _checked_db(snapshot, meta)
        self.evidence = {k: meta[k] for k in ('run_id', 'run_raw_sha256', 'run_inventory_sha256',
                          'index_sha256', 'index_relative_path', 'source_scope', 'scope_policy')}
        self.groups = ()
        self.version = ''
        with closing(self._connect()) as conn:
            condition, args = self._where()
            self.count = conn.execute('SELECT count(*) FROM files WHERE '+condition, args).fetchone()[0]
        if scope == 'extract' and self.count != meta['by_puid'][puid]:
            raise CollectionError('Filantallet i indeks og manifest er ulikt.')

    def _connect(self):
        from app.noark5_document_workbench_v027_a6 import _checked_db
        db = _checked_db(self.snapshot, self.meta)
        if db != self.db:
            raise CollectionError('Dokumentindeks er endret.')
        conn = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
        conn.execute('PRAGMA query_only=ON')
        return conn

    def _where(self, search=''):
        condition, args = 'puid=?', [self.key]
        if self.scope != 'extract':
            condition += ' AND part_id=?'
            args.append(self.scope[5:])
        if search:
            condition += ' AND instr(search,?)>0'
            args.append(search.casefold())
        return condition, args

    def page(self, page=0, *, search='', value=None):
        where, args = self._where(search[:240])
        with closing(self._connect()) as conn:
            count = conn.execute('SELECT count(*) FROM files WHERE ' + where, args).fetchone()[0]
            rows = [dict(id=i, value=rel, context=doc, part=part, source=fmt)
                    for i, rel, doc, part, fmt in conn.execute(
                        'SELECT id,rel,doc_id,part_id,fmt FROM files WHERE ' + where +
                        ' ORDER BY id LIMIT ? OFFSET ?', (*args, PAGE_SIZE, page * PAGE_SIZE))]
        return rows, count

    def select(self, mode='all', *, value=None, ids=()):
        if mode == 'all':
            return _descriptor('format', self.key, self.scope, self.evidence, {'mode': 'all'}, self.count)
        if mode != 'selected':
            raise CollectionError('Velg hele PUID-gruppen eller konkrete filer.')
        keys = _selected(ids, file_ids=True)
        where, args = self._where()
        members = []
        with closing(self._connect()) as conn:
            # SQLite installations can have small bound-variable limits.
            for start in range(0, len(keys), 400):
                chunk = keys[start:start+400]
                placeholders = ','.join('?' for _ in chunk)
                members.extend({'id': i, 'path': rel, 'part_id': part} for i, rel, part in conn.execute(
                    'SELECT id,rel,part_id FROM files WHERE '+where+' AND id IN ('+placeholders+') ORDER BY id',
                    (*args, *chunk)))
        if tuple(v['id'] for v in members) != keys:
            raise CollectionError('Valgt fil finnes ikke i denne PUID-gruppen og omfanget.')
        return _descriptor('format', self.key, self.scope, self.evidence,
                           {'mode': 'selected', 'members': members}, len(members))

    def verify(self):
        from app.noark5_document_workbench_v027_a6 import _checked_db, _run, _work
        from app.document_index_v027_a29 import _scope
        db = _checked_db(self.snapshot, self.meta, digest=True)
        if db != self.db or any(self.meta.get(k) != v for k, v in self.evidence.items()):
            raise CollectionError('Dokumentgrunnlaget er endret siden samlingen ble åpnet.')
        run = _run(self.snapshot)
        if (run['manifest']['run_id'] != self.meta['run_id'] or run['raw_sha'] != self.meta['run_raw_sha256']
                or run['inventory_sha'] != self.meta['run_inventory_sha256']
                or _scope(run) != self.meta['source_scope']):
            raise CollectionError('Nyere eller endret Siegfried-grunnlag. Last dokumentregisteret på nytt.')
        if (_file_sha(run['raw']) != self.meta['run_raw_sha256'] or
                _file_sha(run['inventory']) != self.meta['run_inventory_sha256']):
            raise CollectionError('Lagret Siegfried-rådata eller filinventar er endret.')
        _, report, _, report_sha = _work(self.snapshot)
        return report, report_sha


def file_collection_current(record, meta):
    desc = _membership(record)
    if not desc or desc.get('domain') != 'format' or record.get('status') == 'closed':
        return False
    evidence = desc['evidence']
    keys = ['run_raw_sha256', 'run_inventory_sha256', 'source_scope', 'scope_policy']
    if desc['scope'] != 'extract' or desc['selection']['mode'] != 'all':
        keys.extend(('run_id', 'index_sha256'))
    return all(evidence.get(k) == meta.get(k) for k in keys)


def file_collection_applies_to_part(record, meta, part):
    if not file_collection_current(record, meta):
        return False
    desc = record['collection']
    if not part:
        return True
    if desc['scope'] not in ('extract', 'part:'+part):
        return False
    sel = desc['selection']
    return sel['mode'] == 'all' or any(m.get('part_id') == part for m in sel.get('members', ()))


def file_collection_contains(record, meta, row):
    if not file_collection_current(record, meta):
        return False
    desc = record['collection']
    if desc['key'] != row.get('puid') or (desc['scope'] != 'extract' and
            str(row.get('part_id') or '') != desc['scope'][5:]):
        return False
    sel = desc['selection']
    return sel['mode'] == 'all' or any(m['id'] == row.get('id') and m['path'] == row.get('rel')
                                      for m in sel.get('members', ()))


def save_collection(pop, descriptor, *, review, text, user, sources=()):
    """One append after rechecking evidence and the exact displayed selection."""
    from noark5_workflow.analysis.depot_annotations import record_depot_annotation
    if review not in REVIEW_KINDS or not isinstance(text, str) or not text.strip():
        raise CollectionError('Velg vurderingstype og skriv en merknad eller begrunnelse.')
    sel = descriptor['selection']
    ids = sel.get('members', ())
    if isinstance(pop, FilePopulation):
        ids = [m['id'] for m in ids]
        report, report_sha = pop.verify()
    elif isinstance(pop, MetadataPopulation):
        if pop.report_sha is None or pop.findings_sha is None:
            raise CollectionError('Åpne et kildeverifisert forekomstgrunnlag før lagring.')
        report, report_sha, _ = _metadata_fresh(pop)
    else:
        raise CollectionError('Ukjent samlingsgrunnlag.')
    checked = pop.select(sel['mode'], value=sel.get('value'), ids=ids)
    if checked != descriptor:
        raise CollectionError('Samlingen er endret. Gjennomgå valget på nytt.')
    if linked(report) or linked(report.parent) or linked(report.with_name('depot_annotations.json')):
        raise CollectionError('Kommentarlager kan ikke være en lenke.')
    kind = REVIEW_KINDS[review]
    if isinstance(pop, MetadataPopulation):
        from app.analysis_annotations_v027_a4 import make_target
        target = make_target('collection', pop.scope, 'Metadata og verdier', 'metadata:'+pop.key,
                             sel.get('value', ''), checked['collection_id'])
        target_id, target_type = target.id, 'analysis_collection'
    else:
        from app.noark5_document_workbench_v027_a6 import _assessment_target
        target_id = _assessment_target(pop.meta, pop.key)
        # Only an explicit decision covering the WHOLE PUID in the extraction
        # can change the legacy global format status. Subsets stay scoped.
        target_type = ('format_assessment_' + review if review in DECISIONS
                       and pop.scope == 'extract' and sel['mode'] == 'all' else 'format_note')
    sources = tuple(sources)
    data = {**checked, 'review': review,
            'dakm_sources': list(dict.fromkeys(s.provenance for s in sources))}
    if isinstance(pop, MetadataPopulation):
        data['source_file_sha256'] = pop.findings_sha
    label = pop.key + ' / ' + describe_collection({'collection': data})
    return record_depot_annotation(report, annotation_type=kind,
        text=note_with_provenance(text, list(sources)), user=user, view_id='analysis',
        target_type=target_type, target_id=target_id, target_label=label,
        collection=data, expected_report_sha256=report_sha)


def collection_export_rows(records):
    """Structured input for future report integration; one row per annotation."""
    return tuple(record for record in records if isinstance(record, dict)
                 and record.get('status') != 'closed' and _membership(record) is not None)
