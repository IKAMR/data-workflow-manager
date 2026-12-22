"""Job-scoped location resolution; no Windows drive aliases or evidence rewrites."""
from __future__ import annotations

import json
from pathlib import Path, PureWindowsPath

PATH_FIELDS = ("source_root", "source_tar", "source_unzipped", "source_extraction",
               "work_root", "work_content", "work_operations", "archive_root", "output_root")
SOURCE_FIELDS = ("source_extraction", "source_unzipped", "source_root")


def windows_absolute(value):
    p = PureWindowsPath(str(value or ""))
    return p if p.is_absolute() and len(p.drive) == 2 and ".." not in p.parts else None


def on_drive(value, drive):
    p = windows_absolute(value)
    return str(PureWindowsPath(drive + "\\", *p.parts[1:])) if p else value


def same_tail(a, b):
    return a is not None and b is not None and tuple(x.casefold() for x in a.parts[1:]) == tuple(x.casefold() for x in b.parts[1:])


class WorkLocation:
    def __init__(self, work, definition):
        self.job = definition.get("job") or {}
        self.current = windows_absolute(work)
        self.recorded = windows_absolute(self.job.get("work_operations") or self.job.get("work_root"))
        self.enabled = same_tail(self.current, self.recorded)
        self.drives = set()
        if self.enabled:
            self.drives = {self.current.drive.upper(), self.recorded.drive.upper()}
            for d in definition.get("portable_drive_history", []):
                if isinstance(d, str) and len(d) == 2 and d[0].upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" and d[1] == ":":
                    self.drives.add(d.upper())

    def live(self, value):
        """Rebase only registered Source/Work trees, never an arbitrary drive path."""
        p = windows_absolute(value)
        if not self.enabled or not p or p.drive.upper() not in self.drives:
            return value
        for key in PATH_FIELDS:
            root = windows_absolute(self.job.get(key))
            if root is None or root.drive.upper() != self.recorded.drive.upper():
                continue
            origin = PureWindowsPath(on_drive(root, p.drive))
            if p == origin or p.is_relative_to(origin):
                return on_drive(p, self.current.drive)
        return value

    def runtime_job(self, fields):
        output = dict(fields)
        for key in PATH_FIELDS:
            if fields.get(key):
                output[key] = self.live(fields[key])
        return output

    def preserve_recorded(self, fields):
        """Retain original Source/Work locations on normal saves of a moved job.

        Explicitly edited paths are not silently reverted.
        """
        output = dict(fields)
        for key in PATH_FIELDS:
            old = self.job.get(key)
            if old and windows_absolute(old) and windows_absolute(fields.get(key)) == windows_absolute(self.live(old)):
                output[key] = old
        return output


def location_for_work(work):
    path = Path(work) / "job.json"
    try:
        if path.is_symlink() or path.stat().st_size > 2 * 1024 * 1024:
            return None
        d = json.loads(path.read_text(encoding="utf-8-sig"))
        if (d.get("file_type") != "dwm-work-job" or not isinstance(d.get("job"), dict)
                or not d.get("job_uid") or d["job"].get("job_uid") not in (None, "", d["job_uid"])):
            return None
        return WorkLocation(work, d)
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def live_path(work, value):
    loc = location_for_work(work)
    return loc.live(value) if loc else value


def same_live_path(work, left, right):
    if not left or not right:
        return left == right
    a, b = live_path(work, left), live_path(work, right)
    aw, bw = windows_absolute(a), windows_absolute(b)
    return aw == bw if aw is not None and bw is not None else Path(a) == Path(b)
