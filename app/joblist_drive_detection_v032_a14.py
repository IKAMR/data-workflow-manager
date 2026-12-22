"""Read-only discovery of compatible Windows roots for v5 Work references.

No historical path rewrite, job execution or Windows alias.
"""
from __future__ import annotations

import json
import os
from pathlib import Path, PureWindowsPath
from uuid import UUID

from app.client_drive_mapping_v030_a14 import (
    DriveMappingError, WindowsDriveBackend,
)


def _drive(path):
    p = PureWindowsPath(str(path))
    return p.drive.upper() if p.is_absolute() and len(p.drive) == 2 else ""


def _relocate(path, letter):
    p = PureWindowsPath(path)
    return str(PureWindowsPath(letter + "\\", *p.parts[1:]))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _matches(ref, letter, *, read, is_dir):
    path, uid = ref
    try:
        definition = read(_relocate(path, letter))
        if (definition.get("file_type") != "dwm-work-job"
                or definition.get("format_version") != 1
                or UUID(str(definition.get("job_uid"))) != UUID(uid)):
            return False
        job = definition["job"]
        work = job.get("work_operations") or job.get("work_root")
        if not work or not _drive(work):
            return False
        from noark5_workflow.core.portable_work_v032_a14 import same_tail, windows_absolute
        if not same_tail(windows_absolute(work), PureWindowsPath(path).parent):
            return False
        source = job.get("source_extraction") or job.get("source_root")
        if source and _drive(source) == _drive(work) and not is_dir(_relocate(source, letter)):
            return False
        return True
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def discover_joblist_drives(joblist, *, backend, read=_read, is_dir=os.path.isdir):
    """Return old/current pairs; unresolved or ambiguous roots are not guessed.

    A group is mapped only if every Work reference on that old root matches.
    The opened list's verified drive is preferred, then the recorded drive.
    Multiple other possible roots are ambiguous. Windows mappings are never changed.
    """
    try:
        data = read(str(joblist))
    except (OSError, ValueError, TypeError):
        return ()
    if (not isinstance(data, dict)
            or data.get("file_type") != "noark5-workflow-manager-job-list"
            or data.get("format_version") != 5
            or not isinstance(data.get("jobs"), list)):
        return ()
    groups = {}
    unverified = set()
    for item in data["jobs"]:
        if not isinstance(item, dict) or item.get("entry_type") != "work_ref":
            continue
        path = item.get("work_manifest_path")
        old = _drive(path)
        if not old:
            continue
        try:
            uid = str(UUID(str(item.get("job_uid"))))
            p = PureWindowsPath(path)
            if p.name != "job.json" or ".." in p.parts:
                raise ValueError()
        except (ValueError, TypeError, AttributeError):
            unverified.add(old)
            continue
        groups.setdefault(old, []).append((path, uid))
    drives = tuple(f"{c}:" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    preferred = _drive(joblist)
    order = tuple(dict.fromkeys((preferred, *drives))) if preferred else drives
    pairs = []
    for old, refs in groups.items():
        if old in unverified:
            continue
        def matches(letter):
            return all(_matches(ref, letter, read=read, is_dir=is_dir) for ref in refs)
        # The opened list on the moved volume is an explicit preferred
        # location; verify every UID and require confirmation before use.
        if (preferred and preferred != old and backend.accessible(preferred)
                and matches(preferred)):
            pairs.append((old, preferred))
            continue
        if backend.accessible(old) and matches(old):
            continue
        candidates = []
        for letter in order:
            if letter == old or not backend.occupied(letter) or not backend.accessible(letter):
                continue
            if matches(letter) and not any(backend.same_root(letter, prior) for prior in candidates):
                candidates.append(letter)
        if not candidates:
            continue
        if len(candidates) != 1:
            raise DriveMappingError(
                f"Flere stasjoner matcher Work for {old}: {', '.join(candidates)}. "
                "Velg riktig disk manuelt før jobblisten åpnes.")
        pairs.append((old, candidates[0]))
    return tuple(pairs)


def prepare_joblist_open(joblist, *, confirm, backend=None, read=_read,
                         is_dir=os.path.isdir, preferences=None):
    """Return verified runtime relocations; never modify Windows mappings."""
    if backend is None:
        if os.name != "nt":
            return ()
        backend = WindowsDriveBackend()
    from app.joblist_drive_preferences_v032_a19 import joblist_identity, REMEMBER
    def identity():
        try:
            return joblist_identity(read(str(joblist)))
        except (OSError, ValueError, TypeError):
            return None
    initial_identity = identity() if preferences is not None else None
    pairs = discover_joblist_drives(joblist, backend=backend, read=read, is_dir=is_dir)
    if not pairs:
        return ()
    remembered = preferences is not None and preferences.matches(
        joblist, initial_identity, pairs)
    consent = True if remembered else confirm(pairs)
    if not consent:
        raise DriveMappingError("Åpning avbrutt. Ingen jobbdata endret.")
    if (discover_joblist_drives(joblist, backend=backend, read=read, is_dir=is_dir) != pairs
            or (preferences is not None and identity() != initial_identity)):
        raise DriveMappingError("Stasjonsbildet er endret. Åpne jobblisten på nytt.")
    if consent == REMEMBER and preferences is not None:
        try:
            preferences.remember(joblist, initial_identity, pairs)
        except (OSError, ValueError) as exc:
            raise DriveMappingError(
                f"Kunne ikke huske stasjonen: {exc}. Åpne på nytt og velg "
                "bekreft for denne åpningen om ønskelig.") from exc
    return pairs
