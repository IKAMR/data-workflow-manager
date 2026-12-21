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
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation, record_depot_annotations
from noark5_workflow.reporting.qa_review_labels import STATUSES as KS_STATUSES, MAX_COMMENT

VIEW = 'structure-review'
MODEL = 'dwm.structure-assessment.v1'
NO_REMARK = 'reviewed_no_remark'
NO_REMARK_TEXT = 'Ingen merknad.'
STATES = {**KS_STATUSES, 'follow_up': 'Ikke akseptabelt – krever oppfølging',
          NO_REMARK: 'Vurdert – ingen merknad'}
TYPES = {'requires_clarification': 'question', 'context_documented': 'note',
         'acceptable_deviation': 'accepted_deviation', 'not_relevant': 'note',
         'follow_up': 'follow_up', NO_REMARK: 'note'}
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


# Narrow descriptive allowlist. "info" alone is not sufficient: a saved
# test value can still concern missing content, statuses or a technical error.
DESCRIPTIVE_METRICS = (set(validation.COUNT_METRICS.values()) |
    set(validation.PART_COUNT_METRICS.values()) |
    {('kdrs.c02','document_medium_counts'), ('kdrs.c08','folder_type_counts'),
     ('kdrs.c21','document_type_counts')})


def no_remark_basis(row):
    if row is None:
        return 'level'
    if row.category != 'info':
        return ''
    if (row.group == 'Hovedtall' and row.status in
            ('Rapportert antall', 'Lagret Siegfried-inventar (A210)')
            and re.fullmatch(r'[0-9]+(?: [0-9]{3})*', row.value)):
        return 'descriptive_count'
    lines = row.detail.splitlines()
    if (row.status == 'Lagret verdi' and len(lines) >= 3
            and lines[0] == row.test_id and (lines[0],lines[1]) in DESCRIPTIVE_METRICS
            and 'Avgrenset forhåndsvisning' not in row.detail
            and lines[2].casefold() in ('teknisk status: ok','teknisk status: saved_index')
            and (type(row.raw_preview) is int and row.raw_preview >= 0
                 or isinstance(row.raw_preview,dict) and bool(row.raw_preview)
                 and all(type(n) is int and n >= 0 for n in row.raw_preview.values()))):
        return 'descriptive_metric'
    return ''


def no_remark_candidates(level_target, row_targets, rows, histories):
    """Explicit level and unique eligible, never previously reviewed rows."""
    result = []
    if not histories.get(level_target['id']):
        result.append((level_target, None))
    for row in rows:
        target = row_targets.get(signature(row))
        if target and not histories.get(target['id']) and no_remark_basis(row):
            result.append((target,row))
    return result


def _entry(session, target, original, state, comment):
    if state == NO_REMARK:
        basis = no_remark_basis(original)
        if not basis:
            raise ValueError('Ingen merknad kan bare registreres for nivå og egnede beskrivende målinger')
        if comment.strip() not in ('',NO_REMARK_TEXT):
            raise ValueError('Velg en merknadsstatus for fritekst')
        comment = NO_REMARK_TEXT
    else:
        basis = ''
        if not comment.strip() or len(comment) > MAX_COMMENT:
            raise ValueError(f'Begrunnelse kreves (maks {MAX_COMMENT} tegn)')
    context = {'observed_value':str(original.value)[:2000], 'observed_status':original.status} if original else {}
    if basis:
        context['no_remark_basis'] = basis
    return dict(annotation_type=TYPES[state], text=comment, view_id=VIEW,
        target_type='noark5_'+target['kind'], target_id=target['id'], target_label=target['label'],
        assessment={'model': MODEL, 'status': state, 'report_sha256':session.report_sha,
                    **{k:v for k,v in target.items() if k!='id'}, **context})


def _verify_source(session, target):
    source = evidence.work_file(Path(session.snapshot.work).resolve(strict=True), target['source'])
    if evidence._digest(source) != target['source_sha256']:
        raise ValueError('Kilden er endret. Oppdater grunnlaget.')


def save(session, part, level, rows, selected, state, comment, user, expected_event=''):
    """Rebuild permitted target from the pinned rows, verify evidence, append."""
    validation.check_revision(session)
    level_target, by_row = targets(session, part, level, rows)
    target = level_target if selected is None else by_row.get(signature(selected))
    if target is None or state not in STATES:
        raise ValueError('Måleelementet har ikke entydig, kildebundet identitet')
    original = next((r for r in rows if selected is not None and signature(r)==signature(selected)), None)
    entry = _entry(session,target,original,state,comment)
    _verify_source(session,target)
    current = history(session).get(target['id'], [])
    if (current[-1]['annotation_id'] if current else '') != expected_event:
        raise ValueError('Vurderingen er endret. Oppdater grunnlaget.')
    return record_depot_annotation(session.snapshot.report_path, user=user,
        expected_report_sha256=session.report_sha, expected_latest=expected_event, **entry)


def save_no_remarks(session, part, level, rows, selected_ids, user):
    """One explicit selection, independent direct events, all or nothing."""
    validation.check_revision(session)
    level_target, by_row = targets(session, part, level, rows)
    candidates = {t['id']:(t,r) for t,r in
                  no_remark_candidates(level_target,by_row,rows,history(session))}
    keys = list(selected_ids)
    if not keys or len(keys) != len(set(keys)) or any(k not in candidates for k in keys):
        raise ValueError('Utvalget er tomt, endret, ikke egnet eller allerede vurdert. Oppdater grunnlaget.')
    entries = []
    verified = set()
    for key in keys:
        target,row = candidates[key]
        source_key = (target['source'],target['source_sha256'])
        if source_key not in verified:
            _verify_source(session,target)
            verified.add(source_key)
        entries.append(_entry(session,target,row,NO_REMARK,''))
    validation.check_revision(session)
    return record_depot_annotations(session.snapshot.report_path,entries=entries,user=user,
        expected_report_sha256=session.report_sha)
