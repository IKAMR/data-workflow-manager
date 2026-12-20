"""Project verified format statistics into active KS without rewriting RAF evidence."""
from collections import Counter
from pathlib import Path

from app.format_assessment_v0111_a2 import (
    FORMAT_SOURCE_NASJONALARKIVET, FORMAT_SOURCES, require_format_source,
)
from app.format_policy_v0110_a4 import (
    FORMAT_PROFILE_DIR, load_format_policy, evaluate_puid, STATUS_ACCEPTED,
)
from .qa_decision_v021_a12 import _hash, _json, _rel, MAX_JSON
from .qa_review_v021_a13 import ReviewError, finding_key

HISTORICAL_SOURCE = 'Arkade 5 – historisk RAF-220301 (PRONOM)'


def historic(row):
    return row.get('source') == HISTORICAL_SOURCE and str(row.get('test_id','')).startswith('RAF-220301:')


def project(work, snapshot, source):
    """The complete, verified selected PRONOM statistics, not just invalid RAF rows.

    A missing or ambiguous source is explicitly unavailable. No original ledger
    or evidence changes; the profile hash distinguishes review keys and caches.
    """
    source = require_format_source(source)
    meta = {'source': source, 'label': next(label for key,label,_ in FORMAT_SOURCES if key == source),
            'available': False}
    if source != FORMAT_SOURCE_NASJONALARKIVET:
        return [], meta
    policy = load_format_policy(FORMAT_PROFILE_DIR / 'nasjonalarkivet_2026-11-10.json')
    meta['profile'] = policy.provenance()
    selected = str((snapshot.get('arkade') or {}).get('source') or '').replace('\\','/')
    prefix = '/'.join(selected.split('/')[:-2]) + '/'
    candidates = [e for e in snapshot.get('evidence_manifest') or ()
                  if e.get('kind') == 'external' and selected
                  and str(e.get('path') or '').replace('\\','/').startswith(prefix)
                  and str(e.get('path') or '').endswith('/pronom_statistics.json')]
    if len(candidates) != 1:
        meta['reason'] = 'Mangler entydig PRONOM-statistikk bundet til valgt import.'
        return [], meta
    e = candidates[0]
    counts, _ = read_statistics(work, e)
    meta.update(available=True, evidence={'path':str(e['path']), 'sha256':e['sha256']},
                distinct_puids=len(counts), observations=sum(counts.values()))
    findings=[]; accepted=0
    for puid,count in sorted(counts.items()):
        result=evaluate_puid(puid, policy)
        if result.status == STATUS_ACCEPTED:
            accepted+=count
            continue
        findings.append({'source':'DWM – valgt formatprofil',
                         'test_id': 'FORMAT:' + policy.sha256 + ':' + (puid or 'UNKNOWN'),
                         'severity':'REVIEW',
                         'message': result.label + ' – ' + (puid or 'UNKNOWN') +
                                    '. Filobservasjoner: ' + str(count) + '. ' + result.explanation,
                         'context':policy.label, 'file':'', 'lines':[],
                         'source_ref':str(e['path']), 'requires_review':True,
                         'format_profile':policy.provenance(), 'observation_count':count,
                         'main_area':'Dokumentfil'})
    meta.update(accepted_observations=accepted, review_groups=len(findings))
    return findings,meta


def read_statistics(work, e, *, cancelled=None, include_names=False):
    """Read the same verified PUID evidence as the active KS projection."""
    names = {}
    counts = Counter()
    def add(row):
        if cancelled and cancelled():
            raise ReviewError('Lesing avbrutt')
        _count(row, counts)
        if include_names and int(str(row['Antall']).strip()):
            puid = str(row.get('Format-ID') or '').strip().casefold()
            puid = puid if puid not in ('','unknown','ukjent') else 'unknown'
            name = (str(row.get('Filtype') or '').strip(), str(row.get('Formatversjon') or '').strip())
            if any(name):
                names.setdefault(puid, set()).add(name)
    path = _rel(Path(work), str(e['path']))
    if _hash(path) != e.get('sha256'):
        raise ReviewError('PRONOM-kildefilen har endret seg')
    if path.stat().st_size > MAX_JSON:
        try:
            import ijson
        except ImportError as exc:
            raise ReviewError('Mangler ijson for stor PRONOM-statistikk') from exc
        with path.open('rb') as fh:
            kind = next(ijson.items(fh, 'evidence_type'), None)
        if kind != 'arkade5_pronom_format_statistics':
            raise ReviewError('Ukjent PRONOM-evidenstype')
        with path.open('rb') as fh:
            for row in ijson.items(fh, 'csv.rows.item'):
                add(row)
    else:
        doc = _json(path, MAX_JSON)
        if doc.get('evidence_type') != 'arkade5_pronom_format_statistics':
            raise ReviewError('Ukjent PRONOM-evidenstype')
        rows = (doc.get('csv') or {}).get('rows')
        if not isinstance(rows,list):
            raise ReviewError('Ugyldig PRONOM-statistikk')
        for row in rows:
            add(row)
    if _hash(path) != e['sha256']:
        raise ReviewError('PRONOM-kildefilen endret under lesing')
    return counts, names


def _count(row, counts):
    if not isinstance(row, dict):
        raise ReviewError('Ugyldig PRONOM-statistikkrad')
    count=str(row.get('Antall', '')).strip()
    if not count.isdecimal():
        raise ReviewError('Ugyldig antall i PRONOM-statistikk')
    if int(count):
        puid=str(row.get('Format-ID') or '').strip().casefold()
        counts[puid if puid not in ('','unknown','ukjent') else 'unknown']+=int(count)


def apply_profile(work, snapshot, source):
    if source is None:
        return snapshot
    if source != FORMAT_SOURCE_NASJONALARKIVET:
        # Explicit historical mode retains its exact existing finding identities.
        require_format_source(source)
        return {**snapshot, 'format_assessment': {
            'source':source, 'label':next(label for key,label,_ in FORMAT_SOURCES if key==source),
            'available': any(historic(r) for r in snapshot.get('findings') or ()) or
                         any(str(e.get('path','')).endswith('/pronom_statistics.json') for e in snapshot.get('evidence_manifest') or ())}}
    added,meta=project(work,snapshot,source)
    old=snapshot.get('findings') or []
    rows=[r for r in old if not historic(r)]
    keys={finding_key(r) for r in rows}
    for r in added:
        if finding_key(r) not in keys:
            rows.append(r);keys.add(finding_key(r))
    out={**snapshot,'findings':rows,'format_assessment':meta}
    meta['historical_rows_excluded']=sum(historic(r) for r in old)
    if 'a3_finding_summary' in out:
        out['a3_finding_summary'] = {**out['a3_finding_summary'],
            'historic_raf_review_candidates': 0, 'format_profile_review_candidates':len(added),
            'total_findings':len(rows), 'note':'Historisk RAF beholdes separat; aktiv formatprofil brukes.'}
    if 'full_finding_count' in out:
        out['full_finding_count']+=len(rows)-len(old)
    return out
