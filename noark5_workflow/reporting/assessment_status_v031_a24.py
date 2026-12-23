"""Independent read-only projection of the existing depot/period registers.

The complete A33 model still requires KS. These exact-scope decisions do not.
No new persistence, technical control, index or implied decision.
"""
from pathlib import Path

from . import professional_report_v027_a32 as report
from . import professional_status_v027_a33 as status


def read_status(work, report_rel, report_sha, job_id, uid, *, cancelled=None):
    root = Path(work).resolve(strict=True)
    sources = report._Sources(root, cancelled)
    model = sources.read(report_rel)
    if (sources.hashes[report_rel] != report_sha
            or model.get('report_type') != 'noark5_depot_validation'):
        raise ValueError('Valgt depotrapport er endret eller ugyldig')
    path = report._safe_file(root, report_rel)
    manifest_rel=path.with_name('artifact_manifest.json').relative_to(root).as_posix()
    manifest=sources.read(manifest_rel, required=False)
    if manifest is not None and (manifest.get('job_uid') not in (None, '', uid) or
                                 manifest.get('job_id') not in (None, '', job_id)):
        raise ValueError('Depotrapportens jobbmanifest avviker fra valgt Work')
    parts = status._parts(model)
    scopes = {'extract': {}, **{p['scope_id']: {} for p in parts if p['identity_verified']}}
    index = {'depot_sha256': report_sha, 'job_uid': uid}
    readers = [
        ('extract', 'depot_assessment', lambda s: report._depot_rows(root, path, index, s)),
        ('parts', 'depot_assessment', lambda s: report._part_depot_rows(path, model, index, s)),
        ('all', 'period_assessment', lambda s: report._period_rows(
            {'work_identity': {'job_id': job_id}}, model, s)),
    ]
    for group, field, reader in readers:
        selected = [key for key in scopes if group == 'all' or
                    (key == 'extract') == (group == 'extract')]
        local = report._Sources(root, cancelled)
        try:
            rows = reader(local)
            fresh = report._Sources(root, cancelled)
            if any(fresh.fingerprint(rel, required=False) != digest
                   for rel, digest in local.hashes.items()):
                raise ValueError('Vurderingsgrunnlaget ble endret under lesing')
            by_scope = {}
            for row in rows:
                key = row['scope_id']
                if key in selected:
                    if key in by_scope:
                        raise ValueError('Flere vurderinger for samme omfang')
                    by_scope[key] = dict(row)
            for key in selected:
                scopes[key][field] = by_scope.get(key)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            report._cancel(cancelled)
            for key in selected:
                scopes[key][field] = {'blocked': str(exc), 'status': 'Ikke verifisert'}
    fresh = report._Sources(root, cancelled)
    if any(fresh.fingerprint(rel,required=False) != digest for rel,digest in sources.hashes.items()):
        raise ValueError('Depotrapport eller jobbmanifest ble endret under lesing')
    return scopes


def label(item):
    if item is None:
        return 'Ikke registrert'
    if item.get('blocked'):
        return 'Ikke verifisert – ' + str(item['blocked'])
    return item.get('status') or 'Ukjent status'


def scope_text(scopes, part_id=''):
    bucket = scopes.get('part:' + part_id if part_id else 'extract')
    if bucket is None:
        return 'Depot- og periodevurdering: ikke verifisert'
    return ('Depotvurdering: ' + label(bucket.get('depot_assessment')) +
            ' · Periodevurdering: ' + label(bucket.get('period_assessment')))


def partial_model(work, report_rel, report_sha, job_id, uid, job_name, error, *, cancelled=None):
    """A33-compatible partial UI model. Unknown totals remain unknown."""
    from datetime import datetime, timezone
    scopes = read_status(work, report_rel, report_sha, job_id, uid, cancelled=cancelled)
    root = Path(work).resolve(strict=True)
    source = report._Sources(root, cancelled)
    model = source.read(report_rel)
    if source.hashes[report_rel] != report_sha:
        raise ValueError('Depotrapporten ble endret under lesing')
    parts = status._parts(model)
    buckets = [status._bucket('extract', 'Hele uttrekket',
                   technical_status=str((model.get('technical_validation') or {}).get('status') or 'Ikke dokumentert'))]
    buckets += [status._bucket(p['scope_id'], p['title'], p['native_id'], verified=p['identity_verified'],
                               warning=p['identity_warning'], technical_status=p['technical_status']) for p in parts]
    buckets.append(status._bucket('unassigned', 'Ingen sikker arkivdeltilordning', verified=False, technical_status='Ingen sikker arkivdeltilordning'))
    records = []
    for b in buckets:
        for key, value in list(b.items()):
            if key.endswith('_count') or key in ('direct_in_ks','direct_in_depot'):
                b[key] = None
            if key.endswith('_counts'):
                b[key] = {}
        b.update(direct_unreviewed_count=None, clarification_count=None, linked_or_reviewed_count=None,
                 without_known_link_count=None, checklist_direct_control_count=None, checklist_total=None,
                 review_state='KS / øvrige faglige registre ikke verifisert', partial=True)
        decisions = scopes.get(b['scope_id'])
        for field in ('depot_assessment', 'period_assessment'):
            item = decisions.get(field) if decisions is not None else {'blocked': 'Omfang ikke verifisert', 'status': 'Ikke verifisert'}
            b[field] = item
            if item and item.get('id'):
                records.append(dict(item, direct_scope=b['scope_id'], linked_parts=(),
                                    collection_ks_binding_missing=False))
    return dict(complete=False, automatic_approval=False, job_id=job_id, job_uid=uid,
                job_name=job_name, depot_report_relative=report_rel, depot_sha256=report_sha,
                created_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                scopes=buckets, records=records, checklist_historical_count=None,
                unlinked_metadata_collections=[], limitations=[
                    'Delvis status: kun depot- og periodevurderinger. Øvrige antall er ukjente.',
                    'Komplett faglig status utilgjengelig: '+str(error),
                    'Rapporteksport krever komplett, verifisert grunnlag. Ingen automatisk godkjenning.'])
