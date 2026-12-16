"""Read-only, source-bound status across KS and the existing professional ledgers.

Counts refer to the complete A12 finding register, not to all technical tests.
Direct KS reviews, metadata collection coverage, other professional records,
checklist answers and recorded depot decisions are different measures. No
status is promoted to a decision. The unassigned bucket preserves all rows
without a unique native archive-part identity.
"""
from __future__ import annotations

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from . import professional_report_v027_a32 as report

MODEL = 'dwm.noark5.professional-status.v027-a33.v1'
EXTRACT = 'extract'
UNASSIGNED = 'unassigned'
SEVERITIES = ('ERROR', 'WARNING', 'REVIEW', 'NOTE', 'INFORMATION')
REVIEW_LABELS = {
    'requires_clarification': 'Krever avklaring',
    'context_documented': 'Kontekst dokumentert',
    'acceptable_deviation': 'Akseptabelt avvik (ikke vedtak)',
    'not_relevant': 'Ikke relevant (begrunnet)',
}


class StatusError(report.ProfessionalReportError):
    pass


def _part_id(value):
    return value if isinstance(value, str) and value.strip() else ''


def _parts(model):
    """Use the original report, never titles, ordinals or guessed XML links."""
    parts = model.get('archive_parts') or []
    if not isinstance(parts, list):
        raise StatusError('Ugyldig arkivdelgrunnlag i depotrapporten')
    ids = []
    for part in parts:
        if not isinstance(part, dict) or not isinstance(part.get('archive_part') or {}, dict):
            raise StatusError('Ugyldig arkivdel i depotrapporten')
        ids.append(_part_id((part.get('archive_part') or {}).get('system_id')))
    counts = Counter(ids)
    result = []
    for number, (part, native) in enumerate(zip(parts, ids), 1):
        valid = bool(native and counts[native] == 1)
        meta = part.get('archive_part') or {}
        result.append({'scope_id': 'part:' + native if valid else 'unresolved-part:' + str(number),
                       'native_id': native if valid else '',
                       'title': str(meta.get('title') or native or f'Arkivdel {number}'),
                       'ordinal': number, 'identity_verified': valid,
                       'identity_warning': '' if valid else 'System-ID mangler eller er ikke entydig',
                       'technical_status': str(part.get('status') or 'Ikke dokumentert')})
    return result


def _scope_for_part(value, known):
    return 'part:' + value if _part_id(value) and value in known else UNASSIGNED


def _bucket(scope, title, native_id='', *, verified=True, technical_status='', warning=''):
    return dict(scope_id=scope, title=title, native_id=native_id,
                identity_verified=verified, identity_warning=warning,
                technical_status=technical_status, finding_count=0,
                severity_counts=Counter(), source_counts=Counter(),
                direct_reviewed_count=0, direct_status_counts=Counter(),
                direct_in_ks=0, direct_in_depot=0, collection_linked_count=0,
                direct_and_collection_count=0, professional_record_count=0,
                blocked_record_count=0, professional_family_counts=Counter(),
                linked_collection_record_count=0,
                checklist_control_count=0, checklist_note_count=0,
                checklist_status_counts=Counter(),
                period_assessment=None, depot_assessment=None)


def _membership_index(root, model, index, catalog, sources, cancelled):
    """Union of exact metadata occurrence identities. Files are a separate unit.

    A collection is only linked to A12 findings if the A12 manifest references
    exactly its original delivery JSONL SHA. A32 has already checked the
    collection; rebuild the UID membership against the same bounded population
    rather than guessing from labels, severity, value text or member totals.
    """
    from app.collection_annotations_v027_a31 import _membership
    rel = index['depot_report_relative'].rsplit('/', 1)[0] + '/delivery-funn.jsonl'
    # The normal A12 index includes this source with its exact digest.
    tracked = [s for s in index.get('source_files', ()) if s.get('path') == rel]
    tracked_sha = tracked[0].get('sha256') if len(tracked) == 1 else None
    if tracked_sha and tracked_sha != catalog.source_hashes.get(rel):
        # No collection may be present, in which case A32 need not read it.
        tracked_sha = None
    evidence = None
    memberships = set()
    unlinked = []
    for row in catalog.rows:
        report._cancel(cancelled)
        if row.get('blocked') or row.get('family') != 'Samlingsmerknad':
            continue
        data = (row.get('evidence') or {}).get('collection') or {}
        desc = _membership({'collection': data})
        if not desc or desc['domain'] != 'metadata':
            continue
        if not tracked_sha or data.get('source_file_sha256') != tracked_sha:
            unlinked.append(row['id'])
            continue
        if evidence is None:
            evidence = report._Evidence(root, report._safe_file(root, index['depot_report_relative']),
                                        model, index, sources)
        from app.analysis_annotations_v027_a4 import parse_target
        target = parse_target((row['evidence'].get('target') or {}).get('target_id'))
        evidence.metadata(desc, data, target)
        pop = evidence.populations[(desc['key'], desc['scope'])]
        for uid in pop.selected_ids(desc):
            f = pop.by_id[uid]
            memberships.add((desc['key'], uid, str(f.get('archive_part_id') or '')))
    return rel, memberships, tuple(unlinked)


def _checklist_snapshot(root, snapshot, known, sources):
    """All current responses, including internal responses selected for neither report."""
    from .qa_checklist_v021_a15 import _all_current, POINT_BY_ID, EVENT_DIR, STATUSES
    # Use the same verified source/point catalogue as A32. Any ambiguous
    # part ID is explicitly blocked below instead of silently discarded.
    current, stale = _all_current(root, snapshot)
    rows = []
    for (scope, sid, point_id), entry in sorted(current.items()):
        point = POINT_BY_ID[point_id]
        fixed = [r for r in report.SCOPES if entry.get('include_in_' + r) is True]
        rel = EVENT_DIR + '/' + entry['event_id'] + '.json'
        saved = sources.read(rel)
        if saved != entry:
            raise StatusError('Sjekklistehistorikk ble endret under lesing')
        rows.append(report._row('checklist:' + entry['event_id'], 'Depotets sjekkliste',
                    point_id + ' – ' + point['label'], EXTRACT if scope == 'uttrekk' else 'part:' + sid,
                    STATUSES.get(entry['status'], entry['status']), entry['comment'], entry['author'],
                    entry['created_utc'], rel, sources.hashes[rel], fixed=fixed,
                    reference=point['source_ref'], status_code=entry['status'],
                    blocked='Arkivdel mangler entydig system-ID' if scope == 'arkivdel' and sid not in known else '',
                    evidence={'kind': point['kind'], 'point_id': point_id,
                              'event_id': entry['event_id'], 'catalog_sha256': entry['catalog_sha256']}))
    revision = report._digest({'events': [current[k] for k in sorted(current)], 'stale': stale})
    return rows, revision, stale, sum(p.get('kind') == 'control' for p in POINT_BY_ID.values())


def _combine_checklist(catalog, checklist_rows):
    # Both projections use the same current register; verify the selected
    # subset (older callers may still pass only selected rows).
    prior = {r['id']: r for r in catalog.rows if r['family'] == 'Depotets sjekkliste' and r['fixed_recipients']}
    chosen = {r['id']: r for r in checklist_rows if r['fixed_recipients']}
    if set(prior) != set(chosen):
        raise StatusError('Sjekklistegrunnlaget endret seg. Oppdater oversikten.')
    for key, row in chosen.items():
        old = prior[key]
        if any(old.get(k) != row.get(k) for k in ('source_sha256', 'scope_id', 'status', 'text', 'fixed_recipients')):
            raise StatusError('Sjekklistegrunnlaget endret seg. Oppdater oversikten.')
    rows = [r for r in catalog.rows if r['family'] != 'Depotets sjekkliste'] + list(checklist_rows)
    if len({r['id'] for r in rows}) != len(rows):
        raise StatusError('Dupliserte faglige registreringer')
    return rows


def _consume_findings(db, index, known, buckets, reviews, rel, members, cancelled=None, progress=None):
    seen_members, seen_reviews = set(), set()
    n = 0
    with closing(sqlite3.connect(Path(db).as_uri() + '?mode=ro', uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        # A12 has a UNIQUE finding_key. Validate the indexed row identity as
        # A13 does, and never count the same collection member more than once.
        for key, payload in conn.execute('SELECT finding_key,payload FROM findings ORDER BY ordinal'):
            report._cancel(cancelled)
            original = json.loads(payload)
            if (not isinstance(original, dict) or original.get('finding_key') != key
                    or report.complete.finding_key(original) != key
                    or not original.get('source') or not original.get('severity')):
                raise StatusError('Indeksfunn har ugyldig kildeidentitet')
            scope = _scope_for_part(original.get('archive_part_id'), known)
            event = reviews.get(key)
            if event is not None:
                if key in seen_reviews or event.get('status') not in REVIEW_LABELS:
                    raise StatusError('Ugyldig eller duplisert direkte KS-vurdering')
                seen_reviews.add(key)
            linked = False
            if original.get('source') == 'DWM avleveringskontroll' and original.get('source_ref') == rel:
                member = (original.get('metadata_id'), original.get('finding_uid'),
                          str(original.get('archive_part_id') or ''))
                if member in members:
                    if member in seen_members:
                        raise StatusError('Samme avviksforekomst finnes flere ganger i KS-indeksen')
                    seen_members.add(member)
                    linked = True
            for target in (EXTRACT, scope):
                b = buckets[target]
                b['finding_count'] += 1
                b['severity_counts'][str(original['severity']).upper()] += 1
                b['source_counts'][str(original['source'])] += 1
                if event is not None:
                    b['direct_reviewed_count'] += 1
                    b['direct_status_counts'][event['status']] += 1
                    b['direct_in_ks'] += int(event.get('include_in_ks') is True)
                    b['direct_in_depot'] += int(event.get('include_in_depot') is True)
                if linked:
                    b['collection_linked_count'] += 1
                    b['direct_and_collection_count'] += int(event is not None)
            n += 1
            if progress and n % 1000 == 0:
                progress(n)
    if n != index.get('finding_count'):
        raise StatusError('KS-indeksens funntotal stemmer ikke med manifestet')
    if seen_reviews != set(reviews):
        raise StatusError('Direkte KS-vurderinger tilhører ikke komplett indeks')
    if seen_members != members:
        raise StatusError('Samlingsforekomstene kunne ikke avstemmes mot komplett KS-indeks')
    for key, field in (('severity_counts', 'severity_counts'), ('source_counts', 'source_counts')):
        expected = index.get(field)
        if expected is not None and dict(buckets[EXTRACT][key]) != expected:
            raise StatusError('KS-indeksens kilde- eller nivåtall stemmer ikke med manifestet')
    if progress:
        progress(n)


def _record_scope(row, known):
    scope = row.get('scope_id')
    if scope == EXTRACT:
        return EXTRACT
    if isinstance(scope, str) and scope.startswith('part:') and scope[5:] in known:
        return scope
    return UNASSIGNED


def _linked_parts(row, known):
    """Only A32-verified metadata counts or explicit archive-part scope.

    A whole-extract PUID annotation is never silently inherited by parts.
    Explicitly part-scoped file records remain in their own scope.
    """
    if row.get('blocked'):
        return ()
    data = (row.get('evidence') or {}).get('collection') or {}
    if data.get('domain') == 'metadata':
        return tuple(sorted('part:' + sid for sid, n in (data.get('part_counts') or {}).items()
                            if sid in known and type(n) is int and n > 0))
    return ()


def _record_projection(rows, known, buckets, unlinked, cancelled=None):
    """Count record IDs once at extraction level, direct scope at part level."""
    details = []
    unlinked = set(unlinked)
    for row in rows:
        report._cancel(cancelled)
        scope = _record_scope(row, known)
        linked_parts = _linked_parts(row, known)
        is_checklist = row['family'] == 'Depotets sjekkliste'
        blocked = bool(row['blocked'])
        # Whole extraction is a roll-up of ALL records. Part/unassigned rows
        # count only records explicitly saved for that scope, not inherited.
        for target in dict.fromkeys((EXTRACT, scope)):
            b = buckets[target]
            if blocked:
                b['blocked_record_count'] += 1
            else:
                b['professional_record_count'] += 1
                b['professional_family_counts'][row['family']] += 1
                if is_checklist:
                    if row['evidence'].get('kind') == 'control':
                        b['checklist_control_count'] += 1
                        b['checklist_status_counts'][row['status_code']] += 1
                    else:
                        b['checklist_note_count'] += 1
        if not blocked:
            for part in linked_parts:
                if part != scope:
                    buckets[part]['linked_collection_record_count'] += 1
        # Decisions and period assessment are always exact-scope, never roll up.
        if row['family'] in ('Depotvurdering', 'Arkivdelvurdering', 'Periodevurdering'):
            field = 'period_assessment' if row['family'] == 'Periodevurdering' else 'depot_assessment'
            # Missing/ambiguous native IDs are visible in the detail register,
            # but cannot set a decision for the unassigned-finding bucket.
            if scope != UNASSIGNED:
                b = buckets[scope]
                if b[field] is not None:
                    raise StatusError('Flere gjeldende vurderinger for samme eksakte omfang')
                b[field] = {'status': row['status'], 'status_code': row.get('status_code'),
                            'id': row['id'], 'recorded_at': row['recorded_at'],
                            'author': row['author'], 'blocked': row['blocked']}
        details.append({**row, 'direct_scope': scope, 'linked_parts': linked_parts,
                        'collection_ks_binding_missing': row['id'] in unlinked})
    return details


def _finalize(buckets, parts, controls):
    result = []
    for scope in [EXTRACT, *(p['scope_id'] for p in parts), UNASSIGNED]:
        b = buckets[scope]
        if not b['identity_verified'] and scope != UNASSIGNED:
            for name in ('finding_count', 'direct_reviewed_count', 'direct_in_ks', 'direct_in_depot',
                         'collection_linked_count', 'direct_and_collection_count', 'professional_record_count',
                         'blocked_record_count', 'linked_collection_record_count', 'checklist_control_count', 'checklist_note_count'):
                b[name] = None
            b.update(direct_unreviewed_count=None, clarification_count=None, linked_or_reviewed_count=None,
                     without_known_link_count=None, review_state='Ikke avgrensbart', checklist_total=None,
                     severity_counts={}, source_counts={}, direct_status_counts={}, professional_family_counts={},
                     checklist_status_counts={}, checklist_direct_control_count=None)
        else:
            total, direct = b['finding_count'], b['direct_reviewed_count']
            union = direct + b['collection_linked_count'] - b['direct_and_collection_count']
            if not 0 <= direct <= union <= total:
                raise StatusError('Ugyldig avstemming av faglige funnkoblinger')
            clarification = b['direct_status_counts'].get('requires_clarification', 0)
            if total == 0:
                state = 'Ingen registrerte KS-funn – ikke godkjenning'
            elif clarification:
                state = 'Direkte KS: krever avklaring'
            elif direct == total:
                state = 'Alle funn direkte KS-vurdert – ikke vedtak'
            elif direct or b['collection_linked_count']:
                state = 'Direkte vurdering eller samlingsmerknad registrert'
            else:
                state = 'Ingen direkte KS-vurdering eller påvist samlingskobling'
            # The extraction checklist counts are roll-up totals, not a single
            # denominator. Display the direct extraction controls separately.
            b.update(direct_unreviewed_count=total-direct, clarification_count=clarification,
                     linked_or_reviewed_count=union, without_known_link_count=total-union,
                     review_state=state, checklist_total=controls if scope.startswith('part:') else None)
            for name in ('severity_counts', 'source_counts', 'direct_status_counts',
                         'professional_family_counts', 'checklist_status_counts'):
                b[name] = dict(sorted(b[name].items()))
        result.append(b)
    return result


def build_status(work, snapshot, index, *, cancelled=None, progress=None):
    """Return one verified internal snapshot. Never persist decisions or reports."""
    report._cancel(cancelled)
    root, db = report.complete._check_binding(work, snapshot, index)
    root, db = Path(root).resolve(strict=True), Path(db).resolve(strict=True)
    catalog = report.load_catalog(root, snapshot, index, cancelled=cancelled)
    reviews = report.complete.load_review_events(root, index)
    if report.complete._event_revision(reviews) != catalog.qa_revision:
        raise StatusError('Direkte KS-vurderinger endret seg. Oppdater oversikten.')
    sources = report._Sources(root, cancelled)
    model = sources.read(index['depot_report_relative'])
    if (sources.hashes[index['depot_report_relative']] != index['depot_sha256']
            or model.get('report_type') != 'noark5_depot_validation'):
        raise StatusError('Depotrapporten ble endret eller er ikke original depotvalideringsrapport')
    parts = _parts(model)
    known = {p['native_id'] for p in parts if p['identity_verified']}
    buckets = {EXTRACT: _bucket(EXTRACT, 'Hele uttrekket', technical_status=str(
                   (model.get('technical_validation') or {}).get('status') or 'Ikke dokumentert')),
               UNASSIGNED: _bucket(UNASSIGNED, 'Uten sikker arkivdel / uttrekksfunn', verified=False,
                                   technical_status='Ingen sikker arkivdeltilordning',
                                   warning='Funn og registreringer uten entydig arkivdel. Ingen fordeling etter tittel eller linjenummer.')}
    for p in parts:
        buckets[p['scope_id']] = _bucket(p['scope_id'], p['title'], p['native_id'],
                    verified=p['identity_verified'], technical_status=p['technical_status'], warning=p['identity_warning'])
    rel, members, unlinked = _membership_index(root, model, index, catalog, sources, cancelled)
    checklist, checklist_revision, stale, controls = _checklist_snapshot(root, snapshot, known, sources)
    rows = _combine_checklist(catalog, checklist)
    _consume_findings(db, index, known, buckets, reviews, rel, members, cancelled, progress)
    details = _record_projection(rows, known, buckets, unlinked, cancelled)
    # Direct checklist denominator for the extraction is independent of the
    # rolled-up total across parts. No percentage from a mix of scopes.
    direct_controls = Counter(r['direct_scope'] for r in details if r['family'] == 'Depotets sjekkliste'
                              and not r['blocked'] and r['evidence'].get('kind') == 'control')
    for scope, b in buckets.items():
        b['checklist_direct_control_count'] = direct_controls[scope]
    summary = _finalize(buckets, parts, controls)
    summary[0]['checklist_total'] = controls
    from .structure_assessment_projection_v031_a20 import summarize
    # Counts of current saved targets only, not coverage or total possible rows.
    # Whole extraction is a rollup; part records are exact, no inheritance.
    from collections import defaultdict
    by_scope = defaultdict(list)
    for row in details:
        if (row.get('evidence') or {}).get('structure_assessment'):
            by_scope[EXTRACT].append(row)
            if row['direct_scope'] != EXTRACT:
                by_scope[row['direct_scope']].append(row)
    for b in summary:
        b['structure_assessments'] = (summarize(by_scope[b['scope_id']])
             if b['identity_verified'] or b['scope_id']==UNASSIGNED else None)
    # Recheck all actual inputs before exposing a consistent result. A32
    # fingerprints include absent sidecars, so new annotations invalidate it.
    expected = dict(catalog.source_hashes)
    for path, digest in sources.hashes.items():
        if path in expected and expected[path] != digest:
            raise StatusError('Faglig kilde ble endret under innlasting: ' + path)
        expected[path] = digest
    fresh = report._Sources(root, cancelled)
    for path, digest in expected.items():
        if fresh.fingerprint(path, required=False) != digest:
            raise StatusError('Faglig kilde ble endret under innlasting: ' + path)
    _, new_checklist_revision, _, _ = _checklist_snapshot(root, snapshot, known, fresh)
    if new_checklist_revision != checklist_revision:
        raise StatusError('Sjekklisten ble endret under innlasting')
    if report.complete._event_revision(report.complete.load_review_events(root, index)) != catalog.qa_revision:
        raise StatusError('Direkte KS-vurderinger ble endret under innlasting')
    report._cancel(cancelled)
    identity = snapshot.get('work_identity') or {}
    return {'model_id': MODEL, 'complete': True, 'automatic_approval': False,
            'job_uid': index['job_uid'], 'job_id': str(identity.get('job_id') or ''),
            'job_name': str(identity.get('job_name') or ''), 'depot_report_relative': index['depot_report_relative'],
            'depot_sha256': index['depot_sha256'], 'index_sha256': index.get('index_sha256'),
            'catalog_revision': catalog.revision, 'qa_revision': catalog.qa_revision,
            'checklist_revision': checklist_revision, 'created_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'scopes': summary, 'records': details, 'checklist_historical_count': stale,
            'unlinked_metadata_collections': list(unlinked),
            'limitations': ['KS-funntall er ikke antall kjørte tester eller normativ dekningsgrad.',
                            'Direkte KS-vurdering er ikke automatisk lukking eller godkjenning.',
                            'Samlingskoblet betyr påvist felles merknad/vurdering, ikke vedtak.',
                            'Filmerknader og eldre PUID-merknader summeres ikke som KS-funn eller fildekning.',
                            'Faglige registreringer kan overlappe. Uttrekkets beslutning arves ikke av arkivdeler.',
                            'Intern oversikt; mottakervalg i rapportutkast endres ikke.']}


def records_for_scope(status, scope):
    """Exact records plus explicitly linked collections; never borrow a decision."""
    if scope == EXTRACT:
        return tuple(status['records'])
    return tuple(r for r in status['records'] if r['direct_scope'] == scope or scope in r['linked_parts'])


def status_for_analysis(analysis, *, cancelled=None, progress=None, format_source=None):
    """Use the exact Analyse report, not an implicitly newest report/job."""
    from .qa_workflow_v022_a3 import build_review_snapshot_v022_a3
    from .qa_paged_review_v023_a12 import build_paged_index
    from app.noark_object_browser_v027_a5 import _root
    root, original, uid = _root(analysis)
    relative = original.resolve(strict=True).relative_to(root).as_posix()
    expected = report.complete._hash_file(original)
    if json.loads(original.read_text(encoding='utf-8-sig')) != analysis.report:
        raise StatusError('Analyse-rapporten er endret. Oppdater Analyse først.')
    report._cancel(cancelled)
    try:
        snapshot = build_review_snapshot_v022_a3(work=root, depot_report=relative,
                                               **({"format_source":format_source} if format_source else {}),
                                           **({"cancelled":cancelled} if cancelled else {}))
        index = build_paged_index(root, snapshot, cancelled=cancelled)
        if (index.get('job_uid') != uid or index.get('depot_report_relative') != relative
                or index.get('depot_sha256') != expected):
            raise StatusError('KS-grunnlaget tilhører ikke valgt Analyse-rapport')
        return build_status(root, snapshot, index, cancelled=cancelled, progress=progress)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, sqlite3.Error) as exc:
        report._cancel(cancelled)
        from .assessment_status_v031_a24 import partial_model
        return partial_model(root, relative, expected, analysis.job_id, uid, analysis.job_name, exc,
                             cancelled=cancelled)
