"""Read-only, explicit per-extraction Work planning and recovery."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re

from app.noark5_batch_discovery_v027_a11 import work_target_state
from noark5_workflow.core.work_job_store import WorkJobStore


@dataclass(frozen=True)
class WorkChoice:
    path: Path
    action: str
    caption: str
    uid: str = ''


def path_key(path):
    return str(Path(path).resolve(strict=False)).casefold()


def inspect_work(candidate, target, *, allow_recovery=False):
    target = Path(target)
    base = candidate.work_base or candidate.package_root / 'repository_operations'
    if (not target.is_absolute() or '..' in target.parts
            or base not in target.parents
            or not target.resolve(strict=False).is_relative_to(base.resolve(strict=False))
            or candidate.source.resolve(strict=False).is_relative_to(target.resolve(strict=False))
            or target.resolve(strict=False).is_relative_to(candidate.source.resolve(strict=False))):
        return WorkChoice(target, 'blocked', 'Ugyldig Work-sti / overlapp med Source')
    try:
        state = work_target_state(target)
        if state in ('new', 'empty'):
            return WorkChoice(target, state, 'Ny Work' if state == 'new' else 'Ledig, eksisterende mappe')
        if state == 'occupied' and allow_recovery:
            for name in ('job.json', 'job-state.json', 'job-events.jsonl'):
                file = target / name
                if file.is_symlink() or getattr(file, 'is_junction', lambda: False)():
                    raise ValueError('Lenket Work-evidens')
            job = WorkJobStore(target).load()
            if job.profile_id != 'noark5' or not job.source_extraction or not job.work_operations:
                raise ValueError('Mangler Noark 5 Source/Work-identitet')
            if path_key(job.source_extraction) != path_key(candidate.source):
                raise ValueError('Lagret Source er en annen – remap eksplisitt først')
            # Direct Work or a persisted legacy subfolder under its Work base.
            saved = Path(job.work_operations).resolve(strict=False)
            layout = job.get_operation_params('__dwm_work_layout__')
            if (not target.resolve(strict=False).is_relative_to(saved)
                    or (layout and layout.get('mode') == 'selected' and target.resolve(strict=False) != saved)):
                raise ValueError('Lagret Work stemmer ikke med valgt mappe')
            return WorkChoice(target, 'recover', f'Gjenbruk: {job.name} · {job.status.value}', job.job_uid)
        return WorkChoice(target, 'blocked', 'Opptatt eller blokkert – ingen overskriving')
    except (OSError, ValueError, RuntimeError) as exc:
        return WorkChoice(target, 'blocked', str(exc))


def next_work(candidate, requested, *, used=()):
    requested = Path(requested)
    used = set(used)
    result = inspect_work(candidate, requested)
    if result.action in ('new', 'empty') and path_key(requested) not in used:
        return result
    # A redirected parent must not be bypassed by trying hundreds of children.
    if work_target_state(requested) == 'blocked':
        return result
    match = re.fullmatch(r'a(\d+)', requested.name, re.IGNORECASE)
    start = int(match.group(1)) + 1 if match else 1
    for number in range(start, 1000):
        target = requested.parent / f'a{number:02d}'
        result = inspect_work(candidate, target)
        if result.action in ('new', 'empty') and path_key(target) not in used:
            return WorkChoice(target, result.action, f'{result.caption} – neste ledige')
    return WorkChoice(requested, 'blocked', 'Ingen ledig kjøringsmappe funnet')


def register_choice(api, candidate, choice, *, workflow_ids):
    from app.noark5_batch_discovery_v027_a11 import create_direct_work_job
    # Re-read filesystem and identity after confirmation; never silently change
    # a previously shown action from new to recovery (or vice versa).
    current = inspect_work(candidate, choice.path, allow_recovery=choice.action == 'recover')
    if current.action != choice.action or current.uid != choice.uid:
        raise ValueError('Work endret siden forhåndsvisning – oppdater valget')
    for view in api.workspace().jobs:
        if view.source_extraction and path_key(view.source_extraction) == path_key(candidate.source):
            raise ValueError('Source finnes allerede i jobblisten')
        detail = api.job_details(view.job_id).job
        work = getattr(detail, 'effective_work_operations', None) or getattr(detail, 'work_operations', None)
        if work and path_key(work) == path_key(choice.path):
            raise ValueError('Work finnes allerede i jobblisten')
    if current.action == 'recover':
        return api.recover_job_from_work(choice.path, expected_uid=choice.uid).job_id
    if current.action in ('new', 'empty'):
        return create_direct_work_job(api, candidate, choice.path, workflow_ids=workflow_ids)
    raise ValueError(current.caption)
