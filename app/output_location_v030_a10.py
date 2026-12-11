"""Read-only, job-bound proposal for document export outside Source and Work."""
from pathlib import Path

from app.noark_object_browser_v027_a5 import _root
from app.noark5_document_workbench_v027_a6 import _json, _linked


def propose_output(snapshot, settings=None):
    """Return an absolute candidate or None. Never create directories."""
    try:
        work, _, _ = _root(snapshot)
        definition = _json(work / 'job.json')
        job = definition['job']
        sources = []
        for key in ('source_extraction', 'source_unzipped', 'source_root'):
            value = job.get(key)
            if not isinstance(value, str) or not value.strip():
                continue
            raw = Path(value)
            if not raw.is_absolute() or _linked(raw):
                return None
            path = raw.resolve(strict=False)
            sources.append(path)
        if not sources or not any(p.is_dir() for p in sources):
            return None
        repository = next((p for p in work.parents
                           if p.name.casefold() == 'repository_operations'), None)
        if repository is not None:
            root = repository.parent
            if not any(p.is_relative_to(root) for p in sources):
                return None
        else:
            # No known repository layout: use a sibling of the registered Source.
            source = next((p for p in sources if p.is_dir()), None)
            if source is None:
                return None
            root = source.parent
        relative = 'output_dwm'
        protected_sources = sources
        if settings is not None:
            from app.storage_profiles_v0110_a2 import resolve_storage_profile, _profiles
            profile = resolve_storage_profile(settings)
            if profile == 'none':
                return None
            relative = _profiles()[profile].get('document_copy_relative', 'output_dwm')
            if profile == 'ikamr_standard':
                # Only a confirmed package wrapper may have sibling content.
                # Exact Source and unzipped paths remain protected.
                source_value = job.get('source_extraction')
                if not source_value or repository is None:
                    return None
                extraction = Path(source_value).resolve(strict=True)
                content = root / 'content'
                if not extraction.is_dir() or extraction == content or not extraction.is_relative_to(content / 'sip'):
                    return None
                # The package-root role may equal the wrapper, not exact Source.
                # Do not ignore the exact source_extraction/source_unzipped roles.
                protected_sources = [Path(job[k]).resolve(strict=False) for k in ('source_extraction','source_unzipped')
                                     if isinstance(job.get(k), str) and job[k].strip()]
                if job.get('source_root'):
                    recorded_root = Path(job['source_root']).resolve(strict=False)
                    if recorded_root != root:
                        protected_sources.append(recorded_root)
                    else:
                        # Only treat a broad role as wrapper if the actual
                        # completed Siegfried run confirms the narrower Source.
                        from app.noark5_document_workbench_v027_a6 import _run
                        if _run(snapshot)['source'] != extraction:
                            return None
        candidate = root / relative
        if not root.is_dir() or any(_linked(p) for p in (candidate, *candidate.parents)):
            return None
        if candidate.exists() and not candidate.is_dir():
            return None
        resolved = candidate.resolve(strict=False)
        for protected in (work, *protected_sources):
            if resolved.is_relative_to(protected) or protected.is_relative_to(resolved):
                return None
        return candidate
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError):
        return None


def prepare_proposed_output(snapshot, approved, settings=None):
    """Create only an explicitly approved, freshly revalidated proposal."""
    candidate = propose_output(snapshot, settings)
    if candidate is None or candidate != Path(approved):
        raise ValueError('Foreslått outputmappe er ikke lenger gyldig.')
    candidate.mkdir(exist_ok=True)
    if _linked(candidate) or not candidate.is_dir():
        raise ValueError('Foreslått outputmappe er ikke en sikker mappe.')
    return candidate
