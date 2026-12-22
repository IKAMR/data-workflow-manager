"""a30: select separately verified Siegfried evidence with unique run identifiers.

Keeps the a7 Arkade selection policy and all source/job/statistic validation.
When two verified Siegfried runs have identical completion timestamps, their
immutable run IDs provide a stable tie-breaker. Never merge their statistics.
"""
from __future__ import annotations

from pathlib import Path

from noark5_workflow.operations import canonical_evidence_v022_a7 as base


def select_external_sources(root: Path, identity: dict) -> dict[str, dict]:
    chosen: dict[str, dict] = {}
    arkade = []
    for path in base._members(root, 'external_evidence/arkade5/*/manifest.json'):
        m = base._read(path)
        by = m.get('imported_by') or {}
        if str(by.get('job_id') or '') != identity['job_id']:
            continue
        normalized = base._within(root, str(m.get('normalized_file') or ''))
        from noark5_workflow.analysis.canonical_external_import_v0115_a10 import MAX_SOURCE_NORMALIZED
        if normalized.stat().st_size > MAX_SOURCE_NORMALIZED:
            from noark5_workflow.analysis.streaming_arkade import has_normalized_arkade_tests
            if not has_normalized_arkade_tests(normalized):
                continue
        else:
            doc = base._read(normalized)
            if (str(doc.get('source_system') or '') != 'Arkade 5' or
                    not isinstance(doc.get('tests'), list)):
                continue
        s = m.get('source') or {}
        original = base._within(root, str(s.get('preserved_file') or ''))
        if str(s.get('sha256') or '') != base._hash(original):
            raise base.EvidenceError('Arkade-kildehash stemmer ikke med originalen i Work.')
        candidates = [('arkade_noark', normalized)]
        rel = ((m.get('pronom_evidence') or {}).get('statistics') or {}).get('normalized_file')
        if rel:
            stat = base._within(root, str(rel))
            if stat.is_file():
                candidates.append(('arkade_pronom', stat))
        arkade.append((str(m.get('imported_at') or ''), path, candidates))
    if len(arkade) > 1:
        arkade.sort(key=lambda x: (x[0], x[1].as_posix()))
        if not arkade[-1][0] or arkade[-1][0] == arkade[-2][0]:
            raise base.EvidenceError('Flere Arkade-importer uten entydig siste tidspunkt; kilden maa velges manuelt.')
    if arkade:
        _, path, candidates = arkade[-1]
        for kind, candidate in candidates:
            chosen[kind] = {
                'file': candidate.relative_to(root).as_posix(),
                'sha256': base._hash(candidate),
                'manifest': path.relative_to(root).as_posix(),
                'manifest_sha256': base._hash(path),
            }

    sf = []
    seen_run_ids: set[str] = set()
    # A10's Windows copy fallback deliberately preserves .partial-<run_id>.
    # These stages are not published runs, even when a complete manifest was
    # written there before publication. Exclude them BEFORE the candidate cap
    # and all identity checks, not just after comparing run IDs.
    for path in base._members(root, 'external_evidence/siegfried/[!.]*/manifest.json'):
        if (path.parent.name.startswith('.') or path.parent.is_symlink()
                or bool(getattr(path.parent, 'is_junction', lambda: False)())):
            continue
        m = base._read(path)
        if str(m.get('job_id') or '') != identity['job_id']:
            continue
        if str(m.get('job_uid') or '') not in ('', identity['job_uid']):
            raise base.EvidenceError('Siegfried-historikk tilhorer en annen varig jobb-ID.')
        definition = base._read(root / 'job.json')
        job = definition.get('job') or {}
        from noark5_workflow.core.portable_work_v032_a14 import WorkLocation
        location = WorkLocation(root, definition)
        if base._source_token(location.live(m.get('source_root'))) != base._source_token(
                location.live(job.get('source_extraction') or job.get('source_root'))):
            raise base.EvidenceError('Siegfried-rapporten gjelder en annen Source.')
        stat = path.parent / 'pronom_statistics.json'
        if not stat.is_file() or stat.is_symlink():
            continue
        statistics = base._read(stat)
        # Explicit broad/invalid scope is historical only. Missing scope in
        # pre-a29 evidence remains readable for backward-compatible history;
        # the a35 A140 aftercare gate requires a proven document-only scope.
        from app.document_scope_v027_a29 import scope_name
        scopes = [v for v in (m.get('source_scope'), statistics.get('source_scope'))
                  if v is not None and v != '']
        if any(not scope_name(v) for v in scopes) or len({scope_name(v) for v in scopes}) > 1:
            continue
        if ((m.get('run_id') and statistics.get('run_id') and
             m['run_id'] != statistics['run_id']) or
            (type(m.get('files_total')) is int and
             type(statistics.get('files_total')) is int and
             m['files_total'] != statistics['files_total'])):
            raise base.EvidenceError('Siegfried-manifest og PRONOM-statistikk gjelder ulike kjøringer: '
                                     + path.relative_to(root).as_posix())
        manifest_id = str(m.get('run_id') or '').strip()
        statistics_id = str(statistics.get('run_id') or '').strip()
        if manifest_id or statistics_id:
            # Older Work evidence can have a run_id in only one document.
            # An identifier that *is* present must agree with the directory;
            # if both exist their equality was already checked above.
            if ((manifest_id and manifest_id != path.parent.name) or
                    (statistics_id and statistics_id != path.parent.name)):
                raise base.EvidenceError(
                    'Siegfried-kjoringen mangler entydig eller konsistent run_id: '
                    + path.relative_to(root).as_posix()
                    + f' (mappe={path.parent.name!r}, manifest={manifest_id!r}, '
                      f'statistikk={statistics_id!r}).')
            run_id = manifest_id or statistics_id
        else:
            # Pre-run-id Work evidence is valid historical input. Preserve the
            # original selection semantics for it, including the collision
            # guard when *two legacy runs* have identical timestamps.
            run_id = ''
        if run_id:
            if run_id in seen_run_ids:
                raise base.EvidenceError('Duplisert Siegfried run_id i Work.')
            seen_run_ids.add(run_id)
        sf.append((str(m.get('created_at') or ''), run_id, path, stat))
    if sf:
        sf.sort(key=lambda item: (item[0], item[1], item[2].as_posix()))
        newest = sf[-1]
        # Equal timestamps are only resolvable through explicit run IDs.
        # Never silently pick between legacy runs without that evidence.
        if (len(sf) > 1 and sf[-2][0] == newest[0]
                and (not sf[-2][1] or not newest[1])):
            raise base.EvidenceError('Flere Siegfried-kjoringer med samme tidspunkt uten entydig run_id.')
        _, _, manifest, stat = newest
        chosen['siegfried_pronom'] = {
            'file': stat.relative_to(root).as_posix(),
            'sha256': base._hash(stat),
            'manifest': manifest.relative_to(root).as_posix(),
            'manifest_sha256': base._hash(manifest),
        }
    return chosen
