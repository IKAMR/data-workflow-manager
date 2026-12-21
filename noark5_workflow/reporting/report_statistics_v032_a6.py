"""Read optional report statistics from the exact saved evidence, not Source."""
from types import SimpleNamespace
from .qa_complete_report_v023_a13 import _check_cancel, _hash_file


def collect(work, snapshot, index, *, cancelled=None):
    profile=index.get('format_assessment') or {}
    result={'format_rows': [], 'inventory': None, 'source_hashes': {}, 'profile': profile.get('label',''),
            'identity': snapshot.get('reported_identity') or {},
            'job_name': (snapshot.get('work_identity') or {}).get('job_name','')}
    evidence=profile.get('evidence')
    if evidence and profile.get('available'):
        from .qa_format_profile_v031_a5 import read_statistics
        from app.format_policy_v0110_a4 import FORMAT_PROFILE_DIR, load_format_policy, evaluate_puid
        counts,names=read_statistics(work,evidence,cancelled=cancelled,include_names=True)
        if len(counts)!=profile.get('distinct_puids') or sum(counts.values())!=profile.get('observations'):
            raise ValueError('PRONOM-totaler samsvarer ikke med valgt profil')
        policy=load_format_policy(FORMAT_PROFILE_DIR/'nasjonalarkivet_2026-11-10.json')
        if policy.provenance()!=profile.get('profile'):
            raise ValueError('Formatprofil er endret')
        result['format_source']=evidence
        result['source_hashes'][evidence['path']]=evidence['sha256']
        result['format_rows']=[(puid, ' / '.join(' '.join(filter(None,name)) for name in sorted(names.get(puid,()))),
                                n, evaluate_puid(puid,policy).label) for puid,n in sorted(counts.items())]
    _check_cancel(cancelled)
    # Existing A210 validation also checks A130/A250 and job identity.
    ref=work/index['depot_report_relative']
    wi=snapshot.get('work_identity') or {}
    try:
        from app.document_index_v027_a29 import selected_inventory
        inventory=selected_inventory(SimpleNamespace(work=work,report_path=ref,
                                      job_id=wi.get('job_id',''),job_uid=index['job_uid']),cancelled=cancelled)
        if _hash_file(ref)!=index['depot_sha256']:
            raise ValueError('Rapportgrunnlaget er endret')
        result['inventory']=inventory
        result['source_hashes'].update({inventory['source']:inventory['sha'],
            inventory['manifest']:inventory['manifest_sha'],
            'noark5_evidence/canonical-results.json':inventory['canonical_sha']})
    except (OSError, ValueError, KeyError):
        # Missing/inconsistent optional saved inventory is unknown, never zero.
        _check_cancel(cancelled)
    return result
