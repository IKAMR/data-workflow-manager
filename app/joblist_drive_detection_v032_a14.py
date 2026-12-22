"""Read-only discovery of compatible Windows roots for v5 Work references.

No historical path rewrite, job execution or implicit Windows mapping.
"""
from __future__ import annotations

import json
import os
from pathlib import Path, PureWindowsPath
from uuid import UUID

from app.client_drive_mapping_v030_a14 import (
    DriveMappingError, WindowsDriveBackend, connect_previous_drive,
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
        old = _drive(path)
        work = job.get("work_operations") or job.get("work_root")
        if not work or _drive(work) != old:
            return False
        if PureWindowsPath(work) != PureWindowsPath(path).parent:
            return False
        source = job.get("source_extraction") or job.get("source_root")
        if source and _drive(source) == old and not is_dir(_relocate(source, letter)):
            return False
        return True
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def discover_joblist_drives(joblist, *, backend, read=_read, is_dir=os.path.isdir):
    """Return old/current pairs; unresolved or ambiguous roots are not guessed.

    A group is mapped only if every Work reference on that old root matches.
    Existing valid references win; offline-only lists retain existing behavior.
    An occupied unrelated root is never replaced, even if a candidate exists.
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
        current = candidates[0]
        if backend.occupied(old) or backend.network_share(old):
            raise DriveMappingError(
                f"Jobben finnes på {current}, men tidligere {old} er opptatt eller reservert. "
                "Ingen stasjon endres. Frigjør den opprinnelige bokstaven i Windows "
                "hvis det er forsvarlig, eller åpne på en annen klient. "
                "Ikke endre Source/Work eller kjør kontrollene på nytt.")
        pairs.append((old, current))
    return tuple(pairs)


def prepare_joblist_open(joblist, *, confirm, backend=None, read=_read,
                         is_dir=os.path.isdir):
    """Discover, require explicit consent, use existing alias implementation."""
    if backend is None:
        if os.name != "nt":
            return ()
        backend = WindowsDriveBackend()
    pairs = discover_joblist_drives(joblist, backend=backend, read=read, is_dir=is_dir)
    if not pairs:
        return ()
    if not confirm(pairs):
        raise DriveMappingError("Åpning avbrutt. Ingen stasjonsmapping endret.")
    if discover_joblist_drives(joblist, backend=backend, read=read, is_dir=is_dir) != pairs:
        raise DriveMappingError("Stasjonsbildet er endret. Åpne jobblisten på nytt.")
    for old, current in pairs:
        connect_previous_drive(old, current, backend=backend)
    # Recheck the referenced Work identities through the old paths before
    # invoking the normal loader, also when the current disk vanished meanwhile.
    data = read(str(joblist))
    aliases = dict(pairs)
    refs = [item for item in data["jobs"] if isinstance(item, dict)
            and item.get("entry_type") == "work_ref"
            and _drive(item.get("work_manifest_path")) in aliases]
    if not refs or not all(
            _matches((item["work_manifest_path"], item["job_uid"]),
                     _drive(item["work_manifest_path"]), read=read, is_dir=is_dir)
            for item in refs):
        raise DriveMappingError("Stasjonsmapping kunne ikke verifiseres.")
    return pairs
