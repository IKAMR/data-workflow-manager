"""Report-bound level/measurement annotations in the existing depot ledger.

KS observations remain in the existing KS event stream; measurement review is
not a KS observation or a depot decision.
"""
from collections import Counter
from hashlib import sha256
import json
import re
from pathlib import Path

from app import validation_workspace_v030_a1 as validation
from app import individual_analysis_v027_a46 as evidence
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation
from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES as KS_STATUSES, MAX_COMMENT

VIEW = 'structure-review'
MODEL = 'dwm.structure-assessment.v1'
STATES = {**KS_STATUSES, 'follow_up': 'Ikke akseptabelt – krever oppfølging'}
TYPES = {'requires_clarification': 'question', 'context_documented': 'note',
         'acceptable_deviation': 'accepted_deviation', 'not_relevant': 'note',
         'follow_up': 'follow_up'}
OPEN = {'requires_clarification', 'follow_up'}


def signature(row):
    # No value, position, status or UI formatting in the identity.
    return (row.group, row.label, row.test_id, row.source, row.sha, row.target)


def _target(session, part, kind, identity, label, source, digest):
    binding = {'part': part, 'kind': kind, 'identity': identity,
               'version': session.version, 'source': source, 'source_sha256': digest}
    key = sha256(json.dumps(binding, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {'id': key, 'label': label, **binding}


def targets(session, part, level, rows):
    """Unique underlying rows only; summary projections use the same key."""
    if not 0 <= level < len(validation.LEVELS):
        raise ValueError('Ugyldig strukturnivå')
    if part:
        validation.selected_part(session.snapshot.report, part)
    level_target = _target(session, part, 'level', level, validation.LEVELS[level],
                           session.report_rel, session.report_sha)
    counts = Counter(signature(r) for r in rows)
    found = {}
    for row in rows:
        sig = signature(row)
        if (counts[sig] != 1 or not row.source or not re.fullmatch(r'[0-9a-fA-F]{64}', row.sha or '')
                or row.group.startswith('KS-funn')):
            continue
        # Bind to original evidence, including unavailable measurements if
        # their absence is actually documented by a report-bound row.
        found[sig] = _target(session, part, 'measurement', [row.group,row.label,row.test_id,row.target],
                             row.group+' · '+row.label, row.source, row.sha)
    return level_target, found


def history(session):
    validation.check_revision(session)
    report = evidence.work_file(Path(session.snapshot.work).resolve(strict=True), session.report_rel)
    if Path(session.snapshot.report_path).resolve(strict=True) != report.resolve(strict=True):
        raise ValueError('Vurderingsregisteret tilhører ikke valgt Work-rapport')
    ledger = report.with_name('depot_annotations.json')
    if ledger.is_symlink() or getattr(ledger, 'is_junction', lambda: False)():
        raise ValueError('Vurderingsregister kan ikke være en lenke')
    store = load_depot_annotations(report)
    if store['report_sha256'] != session.report_sha:
        raise ValueError('Vurderingsgrunnlag er endret')
    result = {}
    for event in store['annotations']:
        t = event.get('target') or {}; assessment = event.get('assessment') or {}
        if (t.get('view_id') == VIEW and assessment.get('model') == MODEL
                and assessment.get('version') == session.version
                and assessment.get('status') in STATES):
            result.setdefault(t.get('target_id'), []).append(event)
    return result


def status(events):
    return events[-1]['assessment']['status'] if events else ''


def label(events):
    return STATES.get(status(events), 'Ikke vurdert')


def progress(level_target, row_targets, histories):
    ids = {t['id'] for t in row_targets.values()} | {level_target['id']}
    states = [status(histories.get(key, [])) for key in ids]
    return len(ids), sum(bool(s) and s not in OPEN for s in states), sum(s in OPEN for s in states)


def save(session, part, level, rows, selected, state, comment, user, expected_event=''):
    """Rebuild permitted target from the pinned rows, verify evidence, append."""
    validation.check_revision(session)
    level_target, by_row = targets(session, part, level, rows)
    target = level_target if selected is None else by_row.get(signature(selected))
    if target is None or state not in STATES:
        raise ValueError('Måleelementet har ikke entydig, kildebundet identitet')
    if not comment.strip() or len(comment) > MAX_COMMENT:
        raise ValueError(f'Begrunnelse kreves (maks {MAX_COMMENT} tegn)')
    source = evidence.work_file(Path(session.snapshot.work).resolve(strict=True), target['source'])
    if evidence._digest(source) != target['source_sha256']:
        raise ValueError('Kilden er endret. Oppdater grunnlaget.')
    current = history(session).get(target['id'], [])
    if (current[-1]['annotation_id'] if current else '') != expected_event:
        raise ValueError('Vurderingen er endret. Oppdater grunnlaget.')
    original = next((r for r in rows if selected is not None and signature(r)==signature(selected)), None)
    context = {'observed_value':str(original.value)[:2000], 'observed_status':original.status} if original else {}
    return record_depot_annotation(session.snapshot.report_path, annotation_type=TYPES[state],
        text=comment, user=user, view_id=VIEW, target_type='noark5_'+target['kind'],
        target_id=target['id'], target_label=target['label'], expected_report_sha256=session.report_sha,
        assessment={'model': MODEL, 'status': state, 'report_sha256':session.report_sha,
                    **{k:v for k,v in target.items() if k!='id'}, **context})
