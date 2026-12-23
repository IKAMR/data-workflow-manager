"""One recipient-filtered professional supplement to the existing complete KS report.

Keep A12/A13 technical findings and review choices intact. Read the exact
selected report's sidecars, never fetch current DAKM texts or run controls.
The complete package is published from a private outer stage; no original
report, annotation ledger, Source file or earlier export is rewritten.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass, field
from hashlib import sha256
from html import escape
from pathlib import Path, PurePosixPath
import csv
import json
import re
import shutil
import sqlite3
import tempfile

from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic
from . import qa_complete_report_v023_a13 as complete

MODEL = 'dwm.noark5.professional-report.v027-a32.v1'
MAX_JSON = 64 * 1024 * 1024
PREVIEW_LIMIT = 30
SCOPES = ('ks', 'depot')
REPORT_SCOPE = complete.REPORT_SCOPE
LANGUAGES = ('nb-NO', 'nn-NO')
TYPE_LABELS = {'note': 'Merknad', 'deviation': 'Avvik', 'question': 'Spørsmål',
               'follow_up': 'Oppfølging', 'accepted_deviation': 'Akseptabelt avvik (ikke vedtak)',
               'accepted': 'Faglig akseptert (ikke vedtak)', 'clarify': 'Krever avklaring'}


class ProfessionalReportError(complete.CompleteReportError):
    pass


def _digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def _cancel(cancelled):
    complete._check_cancel(cancelled)


def _linked(path):
    return path.is_symlink() or bool(getattr(path, 'is_junction', lambda: False)())


def _safe_file(root, relative):
    if (not isinstance(relative, str) or not relative or '\\' in relative or ':' in relative
            or '\x00' in relative or relative.startswith('/')
            or any(p in ('', '.', '..') for p in relative.split('/'))):
        raise ProfessionalReportError('Ugyldig Work-relativ faglig kilde')
    # Compare canonical paths: Windows may expand an 8.3 username or
    # otherwise normalize the Work root differently from the supplied path.
    root = Path(root).resolve(strict=True)
    path = root
    for component in PurePosixPath(relative).parts:
        path /= component
        if _linked(path):
            raise ProfessionalReportError('Faglig kilde kan ikke gå gjennom lenker')
    if not path.resolve(strict=False).is_relative_to(root):
        raise ProfessionalReportError('Faglig kilde ligger utenfor valgt Work')
    return path


class _Sources:
    """Fingerprint each source at most once per catalogue read, including absences."""
    def __init__(self, root, cancelled=None):
        self.root, self.cancelled = Path(root).resolve(strict=True), cancelled
        self.hashes = {}
        self.documents = {}

    def fingerprint(self, rel, *, required=True):
        path = _safe_file(self.root, rel)
        if rel not in self.hashes:
            _cancel(self.cancelled)
            if not path.exists():
                self.hashes[rel] = None
            else:
                if not path.is_file():
                    raise ProfessionalReportError('Faglig kilde er ikke en fil: ' + rel)
                before = path.stat()
                h = sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
                        _cancel(self.cancelled)
                        h.update(chunk)
                after = path.stat()
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise ProfessionalReportError('Faglig kilde ble endret under lesing: ' + rel)
                self.hashes[rel] = h.hexdigest()
        value = self.hashes[rel]
        if required and value is None:
            raise ProfessionalReportError('Faglig kilde mangler: ' + rel)
        return value

    def read(self, rel, *, required=True):
        if rel not in self.documents:
            expected = self.fingerprint(rel, required=required)
            if expected is None:
                self.documents[rel] = None
            else:
                path = _safe_file(self.root, rel)
                if path.stat().st_size > MAX_JSON:
                    raise ProfessionalReportError('Faglig JSON-kilde er for stor: ' + rel)
                raw = path.read_bytes()
                if sha256(raw).hexdigest() != expected:
                    raise ProfessionalReportError('Faglig kilde ble endret under innlasting: ' + rel)
                value = json.loads(raw.decode('utf-8-sig'))
                if not isinstance(value, dict):
                    raise ProfessionalReportError('Ugyldig faglig JSON-kilde: ' + rel)
                self.documents[rel] = value
        return self.documents[rel]


def _actor(user):
    user = user if isinstance(user, dict) else {}
    return str(user.get('display_name') or user.get('name') or user.get('username') or user.get('user_id') or '')


def _text(value):
    return str(value if value is not None else '')


def _scope(scope):
    if scope == 'extract':
        return 'Hele uttrekket'
    if isinstance(scope, str) and scope.startswith('part:'):
        return 'Arkivdel ' + scope[5:]
    return _text(scope or 'Lagret mål')


def _row(row_id, family, target, scope, status, text, user, when, source, source_sha,
         *, evidence=None, count=None, lifecycle='', reference='', fixed=None, blocked='', status_code=''):
    if not isinstance(row_id, str) or not row_id.strip():
        raise ProfessionalReportError('Faglig registrering mangler stabil ID')
    return {'id': row_id, 'family': family, 'target': _text(target), 'scope': _scope(scope),
            'scope_id': _text(scope), 'status_code': _text(status_code),
            'status': _text(status), 'lifecycle': _text(lifecycle), 'text': _text(text),
            'author': _actor(user), 'author_id': _text((user or {}).get('user_id')) if isinstance(user, dict) else '',
            'recorded_at': _text(when), 'source': source, 'source_sha256': source_sha,
            'reference': _text(reference), 'member_count': count,
            'evidence': evidence or {}, 'fixed_recipients': fixed, 'blocked': _text(blocked)}


class _Evidence:
    """Validate saved collection membership without opening the original Source.

    Exact historical Work artifacts are used, not a newest-run guess. The report
    describes saved review evidence, never claims a later inventory was reviewed.
    """
    def __init__(self, root, report, model, index, sources):
        self.root, self.report, self.model, self.index, self.sources = root, report, model, index, sources
        self.analysis = None
        self.populations = {}
        self.indexes = {}

    def _analysis(self):
        if self.analysis is None:
            from app.analysis_workspace_v027_a2 import AnalysisSnapshot, _read_findings
            rel = self.report.with_name('delivery-funn.jsonl').relative_to(self.root).as_posix()
            digest = self.sources.fingerprint(rel)
            rows, ok = _read_findings(self.report.parent, self.root)
            expected = (self.model.get('delivery_validation') or {}).get('finding_count')
            if not ok or (expected is not None and int(expected) != len(rows)):
                raise ProfessionalReportError('Lagrede avviksforekomster er ufullstendige')
            # The reading function is bounded and reports incomplete input. Check
            # that its exact file stayed the same between hash and parse.
            if complete._hash_file(_safe_file(self.root, rel)) != digest:
                raise ProfessionalReportError('Forekomstgrunnlaget endret seg under lesing')
            self.analysis = AnalysisSnapshot(self.root, '', '', self.index['job_uid'],
                self.report, self.model, {}, rows, True, {})
        return self.analysis

    def metadata(self, desc, data, target):
        from app.collection_annotations_v027_a31 import MetadataPopulation
        if (target is None or target.level != 'collection' or target.scope != desc['scope']
                or target.control != 'metadata:' + desc['key'] or target.item != desc['collection_id']):
            raise ProfessionalReportError('Samlingsmål og metadatagrunnlag stemmer ikke')
        analysis = self._analysis()
        rel = self.report.with_name('delivery-funn.jsonl').relative_to(self.root).as_posix()
        if data.get('source_file_sha256') != self.sources.hashes[rel]:
            raise ProfessionalReportError('Samlingsmerknaden gjelder et annet forekomstgrunnlag')
        key = (desc['key'], desc['scope'])
        if key not in self.populations:
            self.populations[key] = MetadataPopulation(analysis, *key)
        sel = desc['selection']
        actual = self.populations[key].select(sel['mode'], value=sel.get('value'), ids=sel.get('members', ()))
        if actual != desc:
            raise ProfessionalReportError('Lagret samling samsvarer ikke med avviksforekomstene')

    def _format_index(self, rel, raw_sha):
        from app.document_scope_v027_a29 import SCOPE_POLICY, scope_name
        if not isinstance(rel, str) or not re.fullmatch(r'noark5_evidence/document_formats_v027_a6/[a-f0-9]{32}\.sqlite', rel):
            raise ProfessionalReportError('Ugyldig dokumentindeksreferanse')
        if rel not in self.indexes:
            meta_rel = rel[:-7] + '.json'
            meta = self.sources.read(meta_rel)
            if (meta.get('model_id') != 'dwm.noark5.document-formats.v027-a6.v1'
                    or meta.get('complete') is not True
                    or meta.get('job_uid') != self.index['job_uid']
                    or meta.get('report_sha256') != self.index['depot_sha256']
                    or meta.get('index_relative_path') != rel
                    or meta.get('scope_policy') != SCOPE_POLICY
                    or not scope_name(meta.get('source_scope'))):
                raise ProfessionalReportError('Indeksen mangler verifisert dokumentomfang eller rapportbinding')
            if self.sources.fingerprint(rel) != meta.get('index_sha256'):
                raise ProfessionalReportError('Dokumentindeksen er endret')
            run_id = meta.get('run_id')
            if not isinstance(run_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', run_id):
                raise ProfessionalReportError('Ugyldig lagret Siegfried-kjøring')
            folder = 'external_evidence/siegfried/' + run_id + '/'
            manifest = self.sources.read(folder + 'manifest.json')
            if (manifest.get('file_type') != 'dwm-siegfried-run' or manifest.get('run_id') != run_id
                    or manifest.get('job_uid') != self.index['job_uid']
                    or manifest.get('source_scope') is None
                    or scope_name(manifest['source_scope']) != scope_name(meta['source_scope'])
                    or manifest.get('raw_file') != 'siegfried_files.jsonl'
                    or manifest.get('files_total') != meta.get('files_total')
                    or manifest.get('raw_sha256') != meta.get('run_raw_sha256')
                    or manifest.get('inventory_sha256') != meta.get('run_inventory_sha256')):
                raise ProfessionalReportError('Siegfried-manifest og dokumentindeks er ikke samme grunnlag')
            if (self.sources.fingerprint(folder + 'siegfried_files.jsonl') != manifest['raw_sha256']
                    or self.sources.fingerprint(folder + 'file_inventory.jsonl') != manifest['inventory_sha256']):
                raise ProfessionalReportError('Lagret Siegfried-rådata eller inventar er endret')
            self.indexes[rel] = meta
        meta = self.indexes[rel]
        if meta.get('run_raw_sha256') != raw_sha:
            raise ProfessionalReportError('Merknaden gjelder en annen Siegfried-kjøring')
        return meta

    def format(self, desc, raw_sha, puid):
        evidence = desc['evidence']
        if desc['key'] != puid or evidence.get('run_raw_sha256') != raw_sha:
            raise ProfessionalReportError('Samlingsmål og PUID-grunnlag stemmer ikke')
        rel = evidence.get('index_relative_path')
        meta = self._format_index(rel, raw_sha)
        if any(meta.get(k) != v for k, v in evidence.items()):
            raise ProfessionalReportError('Samlingsmerknaden gjelder en annen dokumentindeks')
        scope = desc['scope']
        where, args = 'puid=?', [puid]
        if scope != 'extract':
            if (not scope.startswith('part:') or not scope[5:]
                    or (meta.get('xml_mapping') or {}).get('state') != 'work_sha256_verified'
                    or sum(str((p.get('archive_part') or {}).get('system_id') or '') == scope[5:]
                           for p in self.model.get('archive_parts', ()) if isinstance(p, dict)) != 1):
                raise ProfessionalReportError('Arkivdelkoblingen er ikke verifisert')
            where += ' AND part_id=?'
            args.append(scope[5:])
        db = _safe_file(self.root, rel)
        with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON')
            count = conn.execute('SELECT count(*) FROM files WHERE ' + where, args).fetchone()[0]
            if scope == 'extract' and count != (meta.get('by_puid') or {}).get(puid):
                raise ProfessionalReportError('PUID-antall stemmer ikke med indeksmanifestet')
            sel = desc['selection']
            if sel['mode'] == 'all':
                actual = count
            elif sel['mode'] == 'selected':
                members = sel['members']
                ids = [m['id'] for m in members]
                if len(set(ids)) != len(ids):
                    raise ProfessionalReportError('Dupliserte medlemmer i filsamlingsmerknad')
                checked = []
                for start in range(0, len(ids), 400):
                    _cancel(self.sources.cancelled)
                    chunk = ids[start:start+400]
                    params = ','.join('?' for _ in chunk)
                    checked.extend({'id': i, 'path': path, 'part_id': part} for i, path, part in conn.execute(
                        'SELECT id,rel,part_id FROM files WHERE ' + where + ' AND id IN (' + params + ')', (*args, *chunk)))
                if sorted(checked, key=lambda m: m['id']) != sorted(members, key=lambda m: m['id']):
                    raise ProfessionalReportError('Filsamlingen inneholder endrede eller fremmede medlemmer')
                actual = len(checked)
            else:
                raise ProfessionalReportError('Ukjent valg av filer')
        if actual != desc['member_count']:
            raise ProfessionalReportError('Antall filer i samlingsmerknad er endret')


def _legacy_format(target):
    value = target.get('target_id')
    if not isinstance(value, str) or not value.startswith('analysis-a6:'):
        return None
    try:
        raw, puid = json.loads(value[len('analysis-a6:'):])
        if isinstance(raw, str) and re.fullmatch(r'[a-f0-9]{64}', raw) and isinstance(puid, str) and puid:
            return raw, puid
    except (TypeError, ValueError):
        pass
    return None


def _annotation_rows(root, report, model, index, sources):
    from app.analysis_annotations_v027_a4 import parse_target
    from app.collection_annotations_v027_a31 import _membership, REVIEW_LABELS
    from noark5_workflow.analysis.depot_annotations import ANNOTATION_TYPES, ANNOTATION_STATUSES
    rel = report.with_name('depot_annotations.json').relative_to(root).as_posix()
    store = sources.read(rel, required=False)
    if store is None:
        return []
    if (store.get('schema_version') != 1 or store.get('report_file') != report.name
            or store.get('report_sha256') != index['depot_sha256']
            or not isinstance(store.get('annotations'), list)):
        raise ProfessionalReportError('Merknadsregisteret gjelder ikke valgt depotrapport')
    evidence = _Evidence(root, report, model, index, sources)
    rows = []
    for item in store['annotations']:
        _cancel(sources.cancelled)
        if (not isinstance(item, dict) or not isinstance(item.get('annotation_id'), str)
                or not item['annotation_id'].strip()):
            raise ProfessionalReportError('Ugyldig merknad i registeret')
        if item.get('status') == 'closed':
            continue
        target = item.get('target')
        if (not isinstance(target, dict) or item.get('annotation_type') not in ANNOTATION_TYPES
                or item.get('status') not in ANNOTATION_STATUSES or not isinstance(item.get('text'), str)
                or not item['text'].strip()):
            raise ProfessionalReportError('Ugyldig faglig registrering')
        data = item.get('collection')
        parsed = parse_target(target.get('target_id'))
        fmt = _legacy_format(target)
        scope = parsed.scope if parsed else ('part:' + _text(target.get('target_id'))
                  if target.get('target_type') == 'archive_part' else 'extract' if fmt else 'Lagret mål')
        label = _text(target.get('target_label') or target.get('target_id') or target.get('view_id'))
        family = 'Analyse' if parsed else 'Filformat / PUID' if fmt else 'Depotmerknad'
        review = TYPE_LABELS.get(item['annotation_type'], item['annotation_type'])
        detail = {'target': target, 'report_sha256': index['depot_sha256'],
                  'binding': 'report_sha256', 'note': 'Lagret merknad; antall ikke dokumentert'}
        count, blocked = None, ''
        if data is not None:
            desc = _membership(item)
            family = 'Samlingsmerknad'
            if not desc or not isinstance(data, dict) or data.get('review') not in REVIEW_LABELS:
                blocked = 'Ugyldig samlingsidentitet eller vurderingstype'
            else:
                scope, count = desc['scope'], desc['member_count']
                review = REVIEW_LABELS[data['review']]
                detail = {**detail, 'collection': data, 'binding': 'saved_collection',
                          'note': 'Historisk, eksakt lagret samlingsgrunnlag; ikke ny kontroll'}
                try:
                    if desc['domain'] == 'metadata':
                        evidence.metadata(desc, data, parsed)
                    elif fmt is not None:
                        evidence.format(desc, *fmt)
                    else:
                        raise ProfessionalReportError('Samlingsmerknaden mangler PUID-identitet')
                except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
                    # A stale/missing collection must not look like a verified
                    # current decision. Preserve it in the UI, block inclusion.
                    blocked = str(exc)
                    count = None
        elif fmt:
            raw, puid = fmt
            decision = str(target.get('target_type') or '')
            if decision.startswith('format_assessment_'):
                review = TYPE_LABELS.get(decision[len('format_assessment_'):], review)
            detail.update(run_raw_sha256=raw, puid=puid, binding='historical_run_reference',
                          note='Eldre PUID-merknad knyttet til lagret rådatahash. Omfang og antall ikke attestert på nytt.')
        elif parsed:
            detail['level'] = parsed.level
            detail['control'] = parsed.control
            detail['group'] = parsed.group
            detail['item'] = parsed.item
            if parsed.level == 'collection':
                blocked = 'Samlingsgrunnlag mangler'
        elif str(target.get('target_id') or '').startswith(('analysis-a4:', 'analysis-a6:')):
            blocked = 'Ugyldig Analyse/PUID-mål'
        owner = (item.get('assessment') or {}).get('a23_owner') if isinstance(item.get('assessment'),dict) else None
        if target.get('view_id') == 'a23-owner-content-control':
            if not isinstance(owner,dict) or owner.get('kind') not in ('question','answer','confirmation'):
                blocked = 'Ugyldig dokumentert arkiveierregistrering'
            else:
                family, scope = 'Arkiveiers innholdskontroll', 'extract'
                review = {'question':'Spørsmål','answer':'Mottatt svar','confirmation':'Mottatt bekreftelse'}[owner['kind']]
                detail['owner_exchange'] = owner
                detail['note'] = ('Arkiveiers kontakt: '+_text(owner.get('party'))+' · Journal: '+
                                  _text(owner.get('journal_reference'))+' · Dokumentdato: '+_text(owner.get('document_date'))+
                                  ' · Spørsmålsreferanse: '+_text(owner.get('question_id'))+
                                  ' · Registrert av depot; ikke arkiveiers elektroniske signatur eller vedtak.')
        # Preserve originally saved DAKM text and provenance. No new lookup or
        # translation, and never label a human adaptation as an approved text.
        detail['dakm_sources'] = (data.get('dakm_sources', []) if isinstance(data, dict) else
                                  [line for line in item['text'].splitlines() if line.startswith('DAKM: ')])
        rows.append(_row('annotation:' + item['annotation_id'], family, label, scope,
                         review, item['text'], item.get('user'), item.get('created_at'), rel,
                         sources.hashes[rel], evidence=detail, count=count, lifecycle=item['status'],
                         reference=target.get('target_id'), blocked=blocked))
    from .structure_assessment_projection_v031_a20 import project
    return project(rows, store['annotations'], model, index, sources)


def decision_text_warning(row):
    """Advisory only; exact saved text and status are never changed."""
    return (row.get('status_code') in ('requires_clarification', 'new_extraction_required')
            and any(word in (str(row.get('text') or '')+' '+str((row.get('evidence') or {}).get('ingress') or '')).casefold() for word in ('godkjennes','aksepteres')))


def _depot_rows(root, report, index, sources):
    rel = report.with_name('depot_assessment.json').relative_to(root).as_posix()
    data = sources.read(rel, required=False)
    if data is None:
        return []
    from noark5_workflow.analysis.depot_assessment import validate_current_assessment
    current = validate_current_assessment(data)
    if ((data.get('report') or {}).get('sha256') != index['depot_sha256']
            or not isinstance(current, dict) or not current.get('assessment_id')):
        raise ProfessionalReportError('Lagret depotvurdering gjelder en annen rapport eller er ugyldig')
    labels = {'accepted': 'Akseptert', 'accepted_with_deviation': 'Akseptert med avvik',
              'requires_clarification': 'Krever avklaring', 'new_extraction_required': 'Nytt uttrekk kreves'}
    if current.get('status') not in labels:
        raise ProfessionalReportError('Ukjent lagret depotvurdering')
    note = 'Tidligere faglig vurdering. Rapporteksport er ikke et nytt vedtak.'
    status_label = labels[current['status']] + ' (tidligere registrert vurdering)'
    formal = current.get('formal_decision')
    if formal is not None:
        from noark5_workflow.analysis.depot_assessment import validate_formal_decision, FORMAL_OUTCOMES
        formal = validate_formal_decision(formal,current['status'])
        status_label = FORMAL_OUTCOMES[formal['outcome']][1] + ' (lagret formell beslutning)'
        note += ' Myndighet: '+formal['authority']+' · Journalreferanse: '+formal['journal_reference']+' · Vilkår: '+(formal['conditions'] or 'Ikke oppgitt')
    return [_row('assessment:' + str(current['assessment_id']), 'Depotvurdering', 'Gjeldende lagret vurdering',
                 'extract', status_label, current.get('reason'),
                 current.get('user'), current.get('assessed_at'), rel, sources.hashes[rel],
                 evidence={'report_sha256': index['depot_sha256'], 'history_count': len(data.get('history') or []),
                           'note': note, **({'ingress':current['ingress']} if current.get('ingress') else {}), **({'formal_decision':formal} if formal else {})},
                 status_code=current['status'])]



def _part_depot_rows(report, model, index, sources):
    """Reuse the existing report-bound archive-part journal, never inherit decisions."""
    rel = report.with_name('depot_assessment_parts.json').relative_to(sources.root).as_posix()
    data = sources.read(rel, required=False)
    if data is None:
        return []
    binding = data.get('report') or {}
    if (data.get('format_version') != 1 or not isinstance(data.get('parts'), dict)
            or not isinstance(binding, dict)
            or binding.get('filename') != report.name
            or binding.get('sha256') != index['depot_sha256']
            or binding.get('job_uid') not in (None, '', index['job_uid'])
            or (binding.get('run_id') and binding['run_id'] != _text(model.get('run_id')))):
        raise ProfessionalReportError('Arkivdelvurderingene gjelder ikke valgt depotrapport og Work-jobb')
    from collections import Counter
    ids = Counter(_text((p.get('archive_part') or {}).get('system_id'))
                  for p in model.get('archive_parts', ()) if isinstance(p, dict))
    labels = {'accepted': 'Akseptert', 'accepted_with_deviation': 'Akseptert med avvik',
              'requires_clarification': 'Krever avklaring', 'new_extraction_required': 'Nytt uttrekk kreves'}
    rows = []
    for sid, item in sorted(data['parts'].items()):
        _cancel(sources.cancelled)
        if not isinstance(item, dict) or not isinstance(item.get('current'), dict):
            raise ProfessionalReportError('Ugyldig arkivdelhistorikk')
        from noark5_workflow.analysis.depot_text_corrections_v032_a33 import validate_projection
        current, history = validate_projection(item,allow_ingress=False), item.get('history')
        if (not current.get('assessment_id') or current.get('status') not in labels
                or not isinstance(history, list) or not history
                or not isinstance(current.get('reason'), str) or not current['reason'].strip()):
            raise ProfessionalReportError('Ugyldig gjeldende arkivdelvurdering')
        blocked = ''
        if not sid or ids[sid] != 1 or item.get('system_id') != sid:
            blocked = 'Arkivdelen mangler entydig system-ID i valgt rapport'
        rows.append(_row('part-assessment:' + str(current['assessment_id']), 'Arkivdelvurdering',
                         item.get('title') or sid, 'part:' + sid,
                         labels[current['status']] + ' (tidligere registrert vurdering)',
                         current['reason'], current.get('user'), current.get('assessed_at'),
                         rel, sources.hashes[rel], reference=sid, blocked=blocked,
                         status_code=current['status'],
                         evidence={'report_sha256': index['depot_sha256'], 'history_count': len(history),
                                   'native_system_id': sid,
                                   'note': 'Egen lagret arkivdelvurdering. Ikke en ny beslutning for uttrekket.'}))
    return rows


def _period_rows(snapshot, model, sources):
    job_id = _text((snapshot.get('work_identity') or {}).get('job_id'))
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', job_id):
        return []
    from .period_assessment_a16 import work_assessment_path, assessment_binding_error
    canonical = 'noark5_reports/period_assessments/' + job_id + '.json'
    path = work_assessment_path(sources.root, job_id)
    rel = path.relative_to(sources.root).as_posix()
    # Track both present and absent candidate paths, including earlier custom Work layout.
    sources.fingerprint(canonical, required=False)
    if sources.root.name.lower() != 'dwm':
        sources.fingerprint('dwm/' + canonical, required=False)
    data = sources.read(rel, required=False)
    if data is None:
        return []
    if data.get('schema_version') != 1 or data.get('job_id') != job_id:
        raise ProfessionalReportError('Ugyldig periodevurdering for valgt jobb')
    rows = []
    parts = data.get('archive_part_assessments') or {}
    if not isinstance(parts, dict):
        raise ProfessionalReportError('Ugyldig arkivdelregister for perioder')
    for key, item in [('', data), *sorted(parts.items())]:
        if not isinstance(item, dict):
            raise ProfessionalReportError('Ugyldig periodevurdering')
        if item.get('status') == 'ikke_vurdert' and not item.get('comment'):
            continue
        blocked = assessment_binding_error(model, data, item, key)
        labels = {'godkjent': 'Periode faglig godkjent (ikke depotvedtak)',
                  'undersokes': 'Undersøkes', 'ikke_vurdert': 'Merknad uten periodebeslutning'}
        rows.append(_row('period:' + (key or 'extract'), 'Periodevurdering',
                         'Arkivperiode' + (' – ' + _text(item.get('title') or key) if key else ''),
                         'part:' + key if key else 'extract', labels.get(item.get('status'), ''),
                         item.get('comment'), None, item.get('updated_at'), rel, sources.hashes[rel],
                         evidence={'selected_years': item.get('selected_years'), 'source_report': item.get('source_report', data.get('source_report')),
                                   'note': 'Eldre perioderegister: run-ID og kandidatgrunnlag, ikke egen rapport-SHA eller brukeridentitet.'},
                         blocked=blocked, status_code=item.get('status')))
    return rows


def _context_rows(snapshot, sources):
    rows = []
    events = snapshot.get('human_context_events') or []
    if not events:
        return rows
    manifest = [m for m in snapshot.get('evidence_manifest') or [] if m.get('kind') == 'manual_context']
    if len(manifest) != 1 or sources.fingerprint(manifest[0]['path']) != manifest[0].get('sha256'):
        raise ProfessionalReportError('Faglig kontrollkontekst mangler entydig kilde')
    rel = manifest[0]['path']
    stored = sources.read(rel)
    if stored.get('extraction_stable_id') != (snapshot.get('work_identity') or {}).get('job_uid'):
        raise ProfessionalReportError('Faglig kontrollkontekst gjelder en annen Work-jobb')
    keys = ('event_id', 'test_id', 'metadata_id', 'decision', 'note', 'recorded_at',
            'evidence_verification', 'human_verification')
    actual = [{k: row.get(k) for k in keys} for row in stored.get('assessments', ()) if isinstance(row, dict)]
    if actual != events:
        raise ProfessionalReportError('Faglig kontrollkontekst er endret. Last KS-grunnlaget p\u00e5 nytt.')
    for item in actual:
        if not isinstance(item, dict) or not item.get('event_id'):
            raise ProfessionalReportError('Faglig kontrollkontekst mangler hendelses-ID')
        rows.append(_row('context:' + str(item['event_id']), 'Kontrollkontekst',
                         item.get('test_id') or item.get('metadata_id'), 'Lagret kontrollmål',
                         item.get('decision'), item.get('note'), None, item.get('recorded_at'),
                         rel, sources.hashes[rel], evidence={'metadata_id': item.get('metadata_id'),
                            'evidence_verification': item.get('evidence_verification'),
                            'human_verification': item.get('human_verification'),
                            'note': 'Tidligere faglig kontekst, ikke teknisk resultatendring'}))
    return rows


def _checklist_rows(root, snapshot, sources):
    from .qa_checklist_v021_a15 import attach_checklist, STATUSES, EVENT_DIR
    context = attach_checklist(root, snapshot, include_unselected=True).get('a15_checklist') or {}
    rows = []
    from collections import Counter
    part_ids = Counter(_text(p.get('system_id') or p.get('id')) for p in snapshot.get('archive_parts', ())
                       if isinstance(p, dict))
    for item in context.get('selected_rows', ()):
        fixed = [scope for scope in SCOPES if item.get('include_in_' + scope) is True]
        rel = EVENT_DIR + '/' + str(item['event_id']) + '.json'
        event = sources.read(rel)
        if any(event.get(k) != item.get(k) for k in ('event_id', 'scope', 'native_id',
                'point_id', 'status', 'comment', 'author', 'created_utc', 'include_in_ks', 'include_in_depot')):
            raise ProfessionalReportError('Sjekklistevalg ble endret under lesing')
        rows.append(_row('checklist:' + str(item['event_id']), 'Depotets sjekkliste',
                         str(item['point_id']) + ' – ' + str(item['label']),
                         'extract' if item['scope'] == 'uttrekk' else 'part:' + item['native_id'],
                         STATUSES.get(item['status'], item['status']), item['comment'], item['author'],
                         item['created_utc'], rel,
                         sources.hashes[rel], fixed=fixed, reference=item['reference'],
                         blocked='Arkivdel mangler entydig system-ID' if item['scope']=='arkivdel' and part_ids[item['native_id']] != 1 else '',
                         evidence={'catalog_sha256': context.get('catalog_sha256'), 'event_id': item['event_id'],
                                   'kind': item.get('kind'), 'point_id': item['point_id'],
                                   'note': 'Eksisterende sjekklistevalg beholdes; manuelt arbeidsutkast.'}))
    return rows


@dataclass(frozen=True)
class Catalog:
    rows: tuple[dict, ...]
    revision: str
    source_hashes: dict
    qa_revision: str
    qa_counts: dict
    job_uid: str
    depot_sha256: str
    # Already SHA-verified in load_catalog; no newest-report lookup.
    report_model: dict = field(default_factory=dict, compare=False, repr=False)
    qa_review_rows: tuple = field(default=(), compare=False, repr=False)


@dataclass(frozen=True)
class Selection:
    revision: str
    ks: tuple[str, ...] = ()
    depot: tuple[str, ...] = ()
    language: str = 'nb-NO'
    report: tuple[str, ...] | None = None


def load_catalog(work, snapshot, index, *, cancelled=None):
    """Exactly one A12-bound Work report; never discover another job/report."""
    _cancel(cancelled)
    root, _ = complete._check_binding(work, snapshot, index)
    root = root.resolve(strict=True)
    sources = _Sources(root, cancelled)
    rel = index['depot_report_relative']
    model = sources.read(rel)
    if sources.hashes[rel] != index['depot_sha256']:
        raise ProfessionalReportError('Valgt depotrapport er endret')
    report = _safe_file(root, rel)
    rows = (_annotation_rows(root, report, model, index, sources)
            + _depot_rows(root, report, index, sources)
            + _part_depot_rows(report, model, index, sources)
            + _period_rows(snapshot, model, sources)
            + _context_rows(snapshot, sources)
            + _checklist_rows(root, snapshot, sources))
    ids = [row['id'] for row in rows]
    if len(set(ids)) != len(ids):
        raise ProfessionalReportError('Dupliserte faglige registrerings-ID-er')
    reviews = complete.load_review_events(root, index)
    qa_revision = complete._event_revision(reviews)
    qa_counts = {scope: sum(event.get('include_in_' + scope) is True for event in reviews.values())
                 for scope in SCOPES}
    qa_counts[REPORT_SCOPE] = sum(complete.review_selected(event,REPORT_SCOPE) for event in reviews.values())
    rows.sort(key=lambda row: (row['family'], row['target'], row['recorded_at'], row['id']))
    revision = _digest({'rows': rows, 'sources': sources.hashes, 'qa_revision': qa_revision,
                        'job_uid': index['job_uid'], 'depot_sha256': index['depot_sha256']})
    _cancel(cancelled)
    return Catalog(tuple(rows), revision, dict(sources.hashes), qa_revision, qa_counts,
                   index['job_uid'], index['depot_sha256'], model, _qa_review_rows(reviews))


def _qa_review_rows(reviews):
    # Display existing KS recipient choices, without changing the ledger or
    # adding duplicate A32 rows. Group by actual batch/comment/recipient.
    from .qa_review_labels import STATUSES
    groups={}
    for key,event in reviews.items():
        group=event.get('group_review') or {}
        recipients=tuple(scope for scope in SCOPES if event.get('include_in_'+scope) is True)
        identity=(group.get('id') or key,event.get('status'),event.get('comment'),recipients,(event.get('author') or {}).get('user_id') or (event.get('author') or {}).get('display_name'))
        if identity not in groups:
            coordination=group.get('coordination') or {}
            groups[identity]=dict(id='ks-view:'+str(len(groups)),family='Avviksvurdering',
                target=coordination.get('title') or event.get('test_id') or 'Enkeltfunn',
                scope=group.get('part') or 'Hele uttrekket / se kilde',
                status=STATUSES.get(event.get('status'),event.get('status') or ''),
                text=event.get('comment') or '',member_count=0,
                author=(event.get('author') or {}).get('display_name') or '',
                recorded_at=event.get('created_utc') or '',source=event.get('finding_source') or '',
                reference='',evidence={'note':'Kildeposter. Innholdsvalg endres i Funn og vurderinger.'},
                blocked='',fixed_recipients=recipients)
        groups[identity]['member_count']+=1
        sources=set(filter(None,groups[identity]['source'].split(' + ')))
        sources.add(event.get('finding_source') or '')
        groups[identity]['source']=' + '.join(sorted(filter(None,sources)))
    return tuple(groups.values())


def default_depot_choices(catalog):
    """Suggested internal selection only; never select for arkivskaper."""
    return tuple(r['id'] for r in catalog.rows if not r['blocked'] and r['fixed_recipients'] is None)


def select_rows(catalog, selection, scope):
    if (not isinstance(selection, Selection) or selection.revision != catalog.revision
            or scope not in (*SCOPES,REPORT_SCOPE) or selection.language not in LANGUAGES):
        raise ProfessionalReportError('Faglig rapportutvalg er endret eller ugyldig. Velg på nytt.')
    if scope == REPORT_SCOPE:
        ids = selection.report
        if ids is None:
            # Compatibility for an older caller only; never generate two reports.
            ids = tuple(dict.fromkeys((*selection.ks,*selection.depot)))
    else:
        ids = getattr(selection, scope)
    if not isinstance(ids, tuple) or any(not isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        raise ProfessionalReportError('Ugyldige faglige rapportvalg')
    chosen_ids = set(ids)
    known = {r['id']: r for r in catalog.rows}
    for ident in ids:
        row = known.get(ident)
        if row is None or row['blocked'] or row['fixed_recipients'] is not None:
            raise ProfessionalReportError('Rapportvalget inneholder et ukjent, sperret eller fast sjekklistevalg')
    return tuple(r for r in catalog.rows if not r['blocked'] and
                 ((bool(r['fixed_recipients']) if scope == REPORT_SCOPE else scope in r['fixed_recipients']) if r['fixed_recipients'] is not None else r['id'] in chosen_ids))


def _h(value):
    return escape(_text(value), quote=True)


def _labels(language):
    if language == 'nn-NO':
        return {'title': 'Faglege merknader og vurderingar', 'notice': 'Lagrede vurderingar – ikkje nye kontrollresultat eller vedtak. Tekstane er attgjevne på opphavleg målform.',
                'target': 'Mål og omfang', 'status': 'Vurdering', 'text': 'Merknad', 'source': 'Kjelde og registrering',
                'count': 'Omfatta førekomstar/filer', 'empty': 'Ingen faglege tillegg valde til denne rapporten.',
                'selected': 'Faglege registreringar valde', 'link': 'Opne det faglege registeret'}
    return {'title': 'Faglige merknader og vurderinger', 'notice': 'Lagrede vurderinger – ikke nye kontrollresultater eller vedtak. Tekstene gjengis på opprinnelig målform.',
            'target': 'Mål og omfang', 'status': 'Vurdering', 'text': 'Merknad', 'source': 'Kilde og registrering',
            'count': 'Berørte forekomster/filer', 'empty': 'Ingen faglige tillegg valgt til denne rapporten.',
            'selected': 'Faglige registreringer valgt', 'link': 'Åpne det faglige registeret'}


def _section(rows, language, *, preview=False):
    labels = _labels(language)
    out = ['<h2>' + labels['title'] + '</h2><p>' + labels['notice'] + '</p>']
    if not rows:
        return ''.join(out) + '<p>' + labels['empty'] + '</p>'
    out.append('<p>' + labels['selected'] + ': ' + str(len(rows)) + '. ' +
               ('Tal for overlappande samlingar blir ikkje summerte.' if language == 'nn-NO' else
                'Antall for overlappende samlinger summeres ikke.') + '</p>')
    shown = rows[:PREVIEW_LIMIT] if preview else rows
    out.append('<table><thead><tr>' + ''.join('<th>' + labels[k] + '</th>' for k in
                 ('target', 'status', 'count', 'text', 'source')) + '</tr></thead><tbody>')
    for row in shown:
        ev = row['evidence']
        collection = ev.get('collection') or {}
        selection = collection.get('selection') or {}
        modes = {'all': 'Hele samlingen', 'value': 'Verdigruppe', 'selected': 'Egendefinert utvalg'}
        extra = (' · ' + _h(modes.get(selection.get('mode'), selection.get('mode'))) if selection else '')
        if selection.get('mode') == 'value':
            extra += ': ' + _h(selection.get('value'))
        if 'selected_years' in ev and ev['selected_years']:
            extra += ' · ' + _h('–'.join(map(str, ev['selected_years'])))
        structure = ev.get('structure_assessment') or {}
        structure_detail = ''
        if structure:
            if structure.get('observed_value') is not None:
                structure_detail += '<p>Lagret måleverdi: ' + _h(structure['observed_value']) + '</p>'
            if structure.get('observed_status'):
                structure_detail += '<p>Teknisk status: ' + _h(structure['observed_status']) + '</p>'
            structure_detail += ('<p>Kilde: ' + _h(structure.get('source')) +
                '</p><p>SHA-256: ' + _h(structure.get('source_sha256')) + '</p>')
            structure_detail += '<p>Tidligere revisjoner: ' + _h(structure.get('history_count', 0)) + '</p>'
        provenance = ''.join('<p>' + _h(ref) + '</p>' for ref in (ev.get('dakm_sources') or ())
                             if isinstance(ref, str) and ref not in row['text'])
        out.append('<tr><td><b>' + _h(row['family']) + '</b><p>' + _h(row['target']) + '</p>'
                   + _h(row['scope']) + extra + '</td><td>' + _h(row['status']) +
                   ('<p class="notice">Mulig motstrid mellom beslutning og vurderingstekst.</p>' if ev.get('decision_text_conflict') else '') +
                   ('<p>' + _h(row['lifecycle']) + '</p>' if row['lifecycle'] else '') + '</td><td>'
                   + _h(row['member_count'] if row['member_count'] is not None else '–') + '</td><td>'
                    + ('<p><b>Ingress:</b> '+_h(ev['ingress']).replace('\n','<br>')+'</p>' if ev.get('ingress') else '')
                   + _h(row['text']).replace('\n', '<br>') + ('<p>Hovedtekst ikke valgt til rapporten.</p>' if ev.get('main_text_position')=='omit' else '') + '</td><td class="small">'
                   + '<p>' + _h(row['author'] or '–') + ' · ' + _h(row['recorded_at']) + '</p>'
                   + _h(row['source']) + '<p>' + _h(row['id']) + '</p>'
                   + '<p>' + _h(row['reference']) + '</p>' + '<p>' + _h(ev.get('note')) + '</p>'
                   + ('<p>SHA-256: ' + _h(row['source_sha256']) + '</p>' if row['source_sha256'] else '')
                   + ('<p>Samling: ' + _h(collection['collection_id']) + '</p>' if collection.get('collection_id') else '')
                   + structure_detail + provenance + '</td></tr>')
    out.append('</tbody></table>')
    if preview and len(rows) > len(shown):
        out.append('<p>' + str(len(shown)) + ' / ' + str(len(rows)) + ' – se det fullstendige faglige registeret i rapportpakken.</p>')
    return ''.join(out)


def _insert(html, fragment):
    before, marker, after = html.rpartition('</body>')
    if not marker:
        raise ProfessionalReportError('Eksisterende rapport mangler avsluttende HTML-element')
    return before + fragment + marker + after


def preview_professional_summary(work, snapshot, index, selection, *, scope='ks',
                                 sections=complete.SECTION_IDS, recommendation='pending',
                                 recommendation_note='', cancelled=None):
    catalog = load_catalog(work, snapshot, index, cancelled=cancelled)
    rows = select_rows(catalog, selection, scope)
    # Existing A13 overview has a KS-only public preview API. Render the same
    # checked overview for the other recipient, without loading all findings.
    options = frozenset(sections) & complete.SECTION_IDS
    if not options or recommendation not in complete.RECOMMENDATIONS:
        raise ProfessionalReportError('Ugyldig rapportutvalg')
    reviews = complete.load_review_events(work, index)
    if complete._event_revision(reviews) != catalog.qa_revision:
        raise ProfessionalReportError('KS-vurderinger er endret siden rapportvalget')
    html = complete._overview_page(scope, snapshot, index,
        stats={'severity': dict(index.get('severity_counts') or {})},
        reviews_in_scope=catalog.qa_counts[scope], total_reviews=len(reviews), sections=options,
        recommendation=recommendation, note=recommendation_note,
        page_rows=complete.DEFAULT_PAGE_ROWS, preview_only=True,
        group_reviews=complete.selected_group_reviews(reviews, scope))
    fragment = _section(rows, selection.language, preview=True)
    if scope in ('depot',REPORT_SCOPE):
        from .report_context_v031_a25 import summary_html
        fragment += summary_html(catalog, rows, sections=options)
    return _insert(html, fragment)


CSV_FIELDS = ('id', 'family', 'target', 'scope', 'status', 'lifecycle', 'member_count', 'text',
              'author', 'author_id', 'recorded_at', 'source', 'source_sha256', 'reference', 'evidence')


def _write_supplement(folder, scope, rows, language):
    stem = scope + '-faglige-vurderinger'
    labels = _labels(language)
    html = complete._html_start(labels['title'] + ' – ' + scope.upper() + ' – UTKAST')
    html += '<h1>' + labels['title'] + ' – ' + scope.upper() + ' – UTKAST</h1>'
    html += '<p><a href="' + scope + '-rapport-utkast.html">Rapportoversikt</a></p>'
    extra_files = []
    page_size = 100
    if len(rows) > page_size:
        sub = folder / (scope + '-faglige-sider')
        sub.mkdir()
        pages = (len(rows) + page_size - 1) // page_size
        html += '<p>' + labels['selected'] + ': ' + str(len(rows)) + ' · ' + str(pages) + ' sider</p><p>'
        for n in range(1, pages + 1):
            rel = sub.name + '/side-' + f'{n:06d}' + '.html'
            extra_files.append(rel)
            html += '<a href="' + rel + '">' + str(n) + '</a> · '
            nav = '<p><a href="../' + stem + '.html">Oversikt</a>'
            if n > 1:
                nav += ' · <a href="side-' + f'{n-1:06d}' + '.html">Forrige</a>'
            if n < pages:
                nav += ' · <a href="side-' + f'{n+1:06d}' + '.html">Neste</a>'
            nav += '</p>'
            (folder/rel).write_text(complete._html_start(labels['title']) + '<h1>' + labels['title'] +
                ' – side ' + str(n) + ' av ' + str(pages) + '</h1>' + nav +
                _section(rows[(n-1)*page_size:n*page_size],language) + nav + '</body></html>\n', encoding='utf-8')
        html += '</p>'
    else:
        html += _section(rows, language)
    (folder / (stem + '.html')).write_text(html + '</body></html>\n', encoding='utf-8')
    with (folder / (stem + '.jsonl')).open('x', encoding='utf-8', newline='\n') as out:
        for row in rows:
            # Never publish inclusion choices or data from the other recipient.
            out.write(json.dumps({k: row[k] for k in CSV_FIELDS}, ensure_ascii=False, allow_nan=False) + '\n')
    with (folder / (stem + '.csv')).open('x', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, CSV_FIELDS, delimiter=';', lineterminator='\r\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: complete._csv_cell(row[k]) for k in CSV_FIELDS})
    overview = folder / (scope + '-rapport-utkast.html')
    fragment = ('<p class="dwm-register-links"><a href="' + stem + '.html">'
                + labels['link'] + '</a> · <a href="' + stem + '.csv">CSV</a> · <a href="' + stem
                + '.jsonl">JSONL</a></p>')
    # Show the current selected assessments on the actual overview, not just
    # a link. Large registers remain complete in the paged supplement.
    priority = {'Depotvurdering': 0, 'Arkivdelvurdering': 1, 'Periodevurdering': 2}
    ordered = sorted(rows, key=lambda r: priority.get(r['family'], 3))
    fragment += _section(ordered, language, preview=True)
    overview.write_text(_insert(overview.read_text(encoding='utf-8'), fragment), encoding='utf-8')
    return [stem + ext for ext in ('.html', '.jsonl', '.csv')] + [overview.name] + extra_files


def _write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def export_professional_reports(work, snapshot, index, destination, *, selection,
                                sections=complete.SECTION_IDS, recommendation='pending', recommendation_note='',
                                page_rows=complete.DEFAULT_PAGE_ROWS, cancelled=None, progress=None, detail_modules=None, annexes_selected=None, unified=False, assessment_text=None):
    """Publish base A13 + A32 supplements together, or publish nothing."""
    _cancel(cancelled)
    sections = frozenset(sections)
    root, _ = complete._check_binding(work, snapshot, index)
    target = complete._safe_destination(root, destination)
    catalog = load_catalog(root, snapshot, index, cancelled=cancelled)
    scopes = (REPORT_SCOPE,) if unified else SCOPES
    from .report_assessment_text_v032_a31 import validate, project
    text_options = validate(assessment_text)
    chosen = {scope: project(select_rows(catalog, selection, scope), text_options) for scope in scopes}
    stage = Path(tempfile.mkdtemp(prefix='.dwm-a32-', dir=target.parent))
    inner = stage / 'complete'
    try:
        result = complete.export_complete_reports(root, snapshot, index, inner,
            sections=sections, recommendation=recommendation, recommendation_note=recommendation_note,
            page_rows=page_rows, cancelled=cancelled, progress=progress, unified=unified)
        _cancel(cancelled)
        manifest_path = inner / 'evidensmanifest.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if (manifest.get('complete') is not True or manifest.get('automatic_approval') is not False
                or manifest.get('work_job_uid') != catalog.job_uid
                or manifest.get('depot_report_sha256') != catalog.depot_sha256
                or manifest.get('review_revision_sha256') != catalog.qa_revision
                or not isinstance(manifest.get('published_files'), dict)):
            raise ProfessionalReportError('Grunnrapport og faglig rapportvalg samsvarer ikke')
        changes = []
        counts = {}
        for scope in scopes:
            changes += _write_supplement(inner, scope, chosen[scope], selection.language)
            counts[scope] = len(chosen[scope])
            _cancel(cancelled)
        from .report_context_v031_a25 import write_depot_context
        reviews = complete.load_review_events(root,index)
        from .report_statistics_v032_a6 import collect
        statistics = collect(root, snapshot, index, cancelled=cancelled)
        for scope in scopes:
            changes += write_depot_context(inner, catalog, chosen[scope], selection.language,
                                           sections=sections, section_renderer=_section, cancelled=cancelled,
                                           groups=complete.selected_group_reviews(reviews,scope), scope=scope, statistics=statistics, detail_modules=detail_modules, annexes_selected=annexes_selected)
        if not unified:
            # The projection extension may already have created provisional guides.
            # Every full A32 export needs final guides, also without that extension.
            from .observed_assessment_projection_v027_a51 import write_recipient_guide
            from .report_process_v030_a23 import _refresh_guides
            for scope in SCOPES:
                guide=scope+'-delingsoversikt.json'
                if not (inner/guide).is_file() and (inner/(scope+'-detaljer')).is_dir():
                    write_recipient_guide(inner,scope,chosen[scope],selection.language)
                if (inner/guide).is_file() and guide not in changes:changes.append(guide)
            _refresh_guides(inner,required=False)
        projection = {'model_id': MODEL, 'catalog_revision_sha256': catalog.revision,
                      'scope_counts': counts, 'language': selection.language, 'assessment_text': text_options,
                      'counts_are_annotations_not_findings': True,
                      'automatic_approval': False,
                      'limitations': ['Lagrede tekster, ingen automatisk DAKM-oppdatering eller oversettelse',
                                      'Samlingsomfang kan overlappe; medlemstall summeres ikke',
                                      'Historiske PUID-merknader uten samlingsbevis har ikke attestert medlemstall']}
        summary_path = inner / 'rapportgrunnlag.json'
        summary = json.loads(summary_path.read_text(encoding='utf-8'))
        summary['professional_supplement'] = projection
        _write_json(summary_path, summary)
        changes.append(summary_path.name)
        index_path = inner / 'index.html'
        if unified:
            index_path.write_text(_insert(index_path.read_text(encoding='utf-8'),
                '<p><a href="faglig-faglige-vurderinger.html">Faglig register</a> · '
                '<a href="faglig-detaljer/side-000001.html">Komplett funnregister</a></p>'),encoding='utf-8')
        else:
            index_path.write_text(_insert(index_path.read_text(encoding='utf-8'),
                '<h2>Faglig rapportinnhold</h2><p>Valgte merknader og samlinger finnes i hver mottakers eget register. '
                'Denne komplette pakken inneholder også interne depotmerknader. Ikke send hele pakken til arkivskaper.</p>'
                '<p><a href="ks-faglige-vurderinger.html">KS – faglig register</a> · '
                '<a href="depot-faglige-vurderinger.html">Depot – faglig register</a></p>'), encoding='utf-8')
        changes.append(index_path.name)
        manifest['professional_supplement'] = projection
        manifest['report_statistics_sources'] = statistics['source_hashes']
        # All pre-existing finding files and hashes are untouched; update only
        # modified overviews/summary and newly generated recipient registers.
        for rel in changes:
            file = inner / rel
            manifest['published_files'][rel] = {'sha256': complete._hash_file(file), 'bytes': file.stat().st_size}
        _write_json(manifest_path, manifest)
        _cancel(cancelled)
        # Re-read selected report, ledgers, exact collection evidence and KS
        # revisions. No stale catalogue can silently accompany a new report.
        def check_publication():
            _cancel(cancelled)
            complete._safe_destination(root, target)
            after = load_catalog(root, snapshot, index, cancelled=cancelled)
            if after.revision != catalog.revision:
                raise ProfessionalReportError('Faglig rapportgrunnlag ble endret før publisering. Velg på nytt.')
            _cancel(cancelled)
        publish_atomic(inner, target, replace_existing=False,
                       before_attempt=check_publication)
        result = {**result, 'directory': target, 'index': target / 'index.html',
                  **{scope+'_html':target/(scope+'-rapport-utkast.html') for scope in scopes},
                  'manifest': target / 'evidensmanifest.json',
                  **{'professional_in_'+scope:counts[scope] for scope in scopes}}
        return result
    finally:
        shutil.rmtree(stage, ignore_errors=True)
