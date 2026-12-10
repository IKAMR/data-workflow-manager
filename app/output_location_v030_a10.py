"""Read-only, job-bound proposal for document export outside Source and Work."""
from pathlib import Path

from app.noark_object_browser_v027_a5 import _root
from app.noark5_document_workbench_v027_a6 import _json, _linked


def propose_output(snapshot):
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
        candidate = root / 'output_dwm'
        if not root.is_dir() or _linked(candidate):
            return None
        if candidate.exists() and not candidate.is_dir():
            return None
        resolved = candidate.resolve(strict=False)
        for protected in (work, *sources):
            if resolved.is_relative_to(protected) or protected.is_relative_to(resolved):
                return None
        return candidate
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError):
        return None


def prepare_proposed_output(snapshot, approved):
    """Create only an explicitly approved, freshly revalidated proposal."""
    candidate = propose_output(snapshot)
    if candidate is None or candidate != Path(approved):
        raise ValueError('Foreslått outputmappe er ikke lenger gyldig.')
    candidate.mkdir(exist_ok=True)
    if _linked(candidate) or not candidate.is_dir():
        raise ValueError('Foreslått outputmappe er ikke en sikker mappe.')
    return candidate
