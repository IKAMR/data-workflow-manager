"""Per-user, per-joblist consent for verified runtime drive relocations."""
from __future__ import annotations

import hashlib
import json
import ntpath
import os
from pathlib import Path, PureWindowsPath
import tempfile
from uuid import UUID

ONCE = "once"
REMEMBER = "remember"


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":")).encode("ascii")).hexdigest()


def joblist_identity(data):
    """Stable across ordinary job status saves, but not changed Work references."""
    if (not isinstance(data, dict)
            or data.get("file_type") != "noark5-workflow-manager-job-list"
            or data.get("format_version") != 5
            or not isinstance(data.get("jobs"), list)):
        return None
    refs = []
    for item in data["jobs"]:
        if not isinstance(item, dict):
            return None
        if item.get("entry_type") != "work_ref":
            continue
        try:
            path = PureWindowsPath(item["work_manifest_path"])
            if (not path.is_absolute() or len(path.drive) != 2
                    or path.name != "job.json" or ".." in path.parts):
                return None
            refs.append((ntpath.normcase(str(path)), str(UUID(str(item["job_uid"])))))
        except (KeyError, TypeError, ValueError):
            return None
    return _digest(sorted(refs)) if refs else None


class DrivePreferences:
    """Independent atomic records; no storage on Source or Work."""
    def __init__(self, root):
        self.root = Path(root)

    def path(self, joblist):
        name = str(joblist)
        if not PureWindowsPath(name).is_absolute():
            name = os.path.abspath(name)
        return self.root / (_digest(ntpath.normcase(ntpath.normpath(name))) + ".json")

    def matches(self, joblist, identity, pairs):
        if not identity:
            return False
        try:
            record = json.loads(self.path(joblist).read_text(encoding="utf-8"))
            return record == self._record(identity, pairs)
        except (OSError, ValueError, TypeError):
            return False

    @staticmethod
    def _record(identity, pairs):
        return {"format_version": 1, "identity": identity,
                "relocations": [list(pair) for pair in sorted(pairs)]}

    def remember(self, joblist, identity, pairs):
        if not identity or not pairs:
            raise ValueError("Jobblistens Work-identitet kan ikke lagres.")
        self.root.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".drive-", suffix=".tmp", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(self._record(identity, pairs), out, indent=2)
                out.flush()
                os.fsync(out.fileno())
            os.replace(name, self.path(joblist))
        finally:
            Path(name).unlink(missing_ok=True)

    def forget(self, joblist):
        path = self.path(joblist)
        try:
            path.unlink()
        except FileNotFoundError:
            return False
        return True
