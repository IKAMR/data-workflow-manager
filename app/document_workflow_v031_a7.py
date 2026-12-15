"""Document review projection: saved evidence, existing KS identities, no new rules."""
from contextlib import closing
import json
import sqlite3

from app import validation_workspace_v030_a1 as validation
from app import professional_review_v031_a6 as guided
from app import validation_presentation_v030_a2 as presentation
from app.document_scope_v027_a29 import REFERENCE_MODEL, REFERENCE_LABELS
from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET
from app.format_policy_v0110_a4 import (FORMAT_PROFILE_DIR, load_format_policy,
    evaluate_puid, STATUS_ACCEPTED)
from noark5_workflow.reporting.qa_format_profile_v031_a5 import read_statistics
from noark5_workflow.reporting.qa_paged_review_v023_a12 import (
    _open_index, load_review_events, finding_key)


def chain_summary(session, part):
    counts = validation.count_rows(session.snapshot.report, part, (), session.report_rel, session.report_sha)
    result = [(r.label, r.value) for r in counts if r.target in (7, 8)]
    if part:
        result.append(('Dokumentfiler', 'ikke opptalt her per arkivdel'))
    else:
        result.append(('Dokumentfiler (lagret inventar)', str(session.inventory.get('files', 'Ukjent'))))
    return ' · '.join(f'{title}: {value}' for title, value in result)


def coverage_summary(session, result=None):
    """Zero rows never imply full normative or per-area coverage."""
    available = []
    missing = []
    for code, name in (('dwm_xpath', 'DWM XPath'), ('arkade_noark', 'Arkade Noark')):
        block = session.coverage.get(code) or {}
        (available if block.get('available') and isinstance(block.get('by_state'), dict)
         else missing).append(name)
    if not session.qa_index or session.qa_error:
        missing.append('KS')
    if session.coverage_error:
        missing.append('kontrollavstemming (delvis)')
    parts = []
    if result is not None:
        if result['scope_total'] == 0:
            parts.append('Ingen lagrede KS-funn i valgt område/omfang/kildestatus')
        elif result['total'] == 0:
            parts.append('Lagrede funn finnes, men ingen treff i valgt vurderingsfilter')
    if available:
        parts.append('Lagret kontrollgrunnlag: ' + ', '.join(available))
    if missing:
        parts.append('Mangler / delvis grunnlag: ' + ', '.join(missing))
    parts.append('Full kravdekning og fravær av avvik er ikke dokumentert her.')
    return ' · '.join(parts)


def reference_summary(session, part, *, cancelled=None, progress=None):
    from app.noark5_document_workbench_v027_a6 import find_document_index
    from app.document_index_v027_a29 import reference_database, reference_counts
    if part and part not in dict(session.choices):
        raise ValueError('Arkivdel er ikke entydig i valgt rapport')
    validation.check_revision(session, cancelled)
    meta = session.document_meta or find_document_index(session.snapshot)
    if not meta or meta.get('reference_model') != REFERENCE_MODEL or (
            meta.get('reconciliation') or {}).get('state') != 'work_sha256_verified':
        return None
    if progress:
        progress('Verifiserer A29-register og teller referanseobservasjoner …')
    db = reference_database(session.snapshot, meta)
    counts = reference_counts(db, part)
    validation.check_revision(session, cancelled)
    return meta, db, {code: counts.get(code, 0) for code in REFERENCE_LABELS}



def reference_note(summary):
    counts = summary.get('counts')
    if counts is None:
        return 'A29: manglende eller ikke verifisert referansegrunnlag. Ingen konklusjon om referanseavvik.'
    return (f"A29 (verifisert ved innlasting): {counts['absolute']} absolutte stier · "
            f"{counts['missing_file']} uten inventarmatch · {counts['missing']} tomme/manglende referanser · "
            f"{sum(counts.values())} observasjoner i alt. Se Dokumentreferanser.")

def format_rows(counts, names, policy, findings, reviews):
    """One PUID per row; counts are observations, not distinct files."""
    rows = []
    for puid, count in counts.items():
        decision = evaluate_puid(puid, policy)
        descriptions = sorted(names.get(puid, ()))
        name = ' / '.join(sorted({n for n, v in descriptions if n}))
        version = ' / '.join(sorted({v for n, v in descriptions if v}))
        if decision.matched_rule:
            name = name or decision.matched_rule.name
            version = version or decision.matched_rule.versions
        row = findings.get('FORMAT:' + policy.sha256 + ':' + puid)
        key = ''
        group = ''
        status = 'not_required' if decision.status == STATUS_ACCEPTED else 'unavailable'
        if decision.status != STATUS_ACCEPTED and row:
            if (row.get('observation_count') == count and row.get('finding_key') == finding_key(row)
                    and (row.get('format_profile') or {}).get('sha256') == policy.sha256):
                key = row['finding_key']
                group = guided.group_id(presentation.finding_group(row))
                status = (reviews.get(key) or {}).get('status') or ''
        rows.append(dict(puid=puid, name=name or 'Ikke oppgitt', version=version or '—',
                         count=count, profile_status=decision.status, profile_label=decision.label,
                         explanation=decision.explanation, review_status=status, key=key, group=group,
                         review_comment=(reviews.get(key) or {}).get('comment','') if key else ''))
    return sorted(rows, key=lambda r: (r['profile_status'] == STATUS_ACCEPTED, -r['count'], r['puid']))


def format_table(session, *, cancelled=None, progress=None):
    validation.check_revision(session, cancelled)
    meta = session.qa_index.get('format_assessment') or {}
    if meta.get('source') != FORMAT_SOURCE_NASJONALARKIVET or not meta.get('available'):
        raise ValueError('Ingen verifisert aktiv Nasjonalarkivet-profilstatistikk. Historisk RAF vises separat i spesialistvisning.')
    policy = load_format_policy(FORMAT_PROFILE_DIR / 'nasjonalarkivet_2026-11-10.json')
    if meta.get('profile') != policy.provenance():
        raise ValueError('Valgt formatprofil er endret. Oppdater grunnlaget.')
    if progress:
        progress('Leser SHA-verifisert PRONOM-statistikk og eksisterende KS-vurderinger …')
    root, db = _open_index(session.snapshot.work, session.qa_index)
    counts, names = read_statistics(root, meta['evidence'], cancelled=cancelled, include_names=True)
    if len(counts) != meta['distinct_puids'] or sum(counts.values()) != meta['observations']:
        raise ValueError('Formatstatistikk samsvarer ikke med lagret KS-grunnlag.')
    reviews = load_review_events(root, session.qa_index)
    findings = {}
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)) as conn:
        for key, raw in conn.execute("SELECT finding_key,payload FROM findings WHERE source=?",
                                     ('DWM – valgt formatprofil',)):
            if cancelled and cancelled():
                raise ValueError('Lesing avbrutt')
            row = json.loads(raw)
            if row.get('finding_key') != key:
                raise ValueError('KS-funnets identitet stemmer ikke')
            if row['test_id'] in findings:
                raise ValueError('Flere KS-funn med samme profiltest-ID')
            findings[row['test_id']] = row
    validation.check_revision(session, cancelled)
    return format_rows(counts, names, policy, findings, reviews)


def linked_format_review(rows, puid, *, part='', profile=FORMAT_SOURCE_NASJONALARKIVET):
    """Link only exact PUID categories, never assume file-level equivalence."""
    if part or profile != FORMAT_SOURCE_NASJONALARKIVET:
        return None
    key = 'unknown' if puid == '__unidentified__' else puid
    return next((r for r in rows if r['puid'] == key), None)
