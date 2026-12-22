"""Explicit, local repair of known DWM publication ACLs, never archive bytes."""
from __future__ import annotations

from dataclasses import dataclass
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from uuid import uuid4

A260_FILES = frozenset(("funn.csv", "funn.jsonl", "manifest.json"))
DELIVERY_FILES = frozenset(("delivery-funn.csv", "delivery-funn.jsonl", "delivery-validation.json"))
A260 = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{12}")
DELIVERY = re.compile(r"JOB-\d+__\d{8}T\d{6}Z-[0-9a-f]{8}")
MAX_RUNS = 512


def _safe(path, *, directory=None):
    """Reject aliases/reparse points, including ancestors, and file hardlinks."""
    path = Path(path).absolute()
    for part in (*reversed(path.parents), path):
        s = part.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Lenke/reparsepunkt: {part}")
    s = path.lstat()
    if directory is True and not stat.S_ISDIR(s.st_mode):
        raise ValueError(f"Ikke mappe: {path}")
    if directory is False and (not stat.S_ISREG(s.st_mode) or s.st_nlink != 1):
        raise ValueError(f"Ikke ordinær enkeltlenket fil: {path}")
    return path


def _overlap(a, b):
    return a == b or a in b.parents or b in a.parents


def _hash(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class ACL:
    sddl: str
    protected: bool
    # SID, allow/deny, rights mask, inheritance flags, propagation flags, inherited
    rules: tuple

    def reasons(self, parent, directory):
        # A diagnostic heuristic, not a Windows effective-access calculation.
        # Ignore CREATOR OWNER/GROUP substitution and inherit-only ACEs.
        flag = 1 if directory else 2  # ContainerInherit / ObjectInherit
        def masks(rules):
            result = {}
            for r in rules:
                result[r[:2]] = result.get(r[:2], 0) | (r[2] & 0xffffffff)
            return result
        expected = masks(r for r in parent.rules if r[3] & flag
                         and r[0] not in ("S-1-3-0", "S-1-3-1"))
        actual = masks(r for r in self.rules if not r[4] & 2)
        reasons = []
        if self.protected:
            reasons.append("Beskyttet DACL")
        if any(not r[5] for r in self.rules):
            reasons.append("Eksplisitte ACE-er")
        if any(mask & ~actual.get(key, 0) for key, mask in expected.items()):
            reasons.append("Avvik fra forelders arvelige tilgang")
        return tuple(reasons)


_PS = r"""
$ErrorActionPreference='Stop'
[Console]::InputEncoding=[Text.Encoding]::UTF8
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$p = [Console]::In.ReadToEnd() | ConvertFrom-Json
$a = Get-Acl -LiteralPath $p.path
$rules = @($a.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier]) | ForEach-Object {
    ,@($_.IdentityReference.Value,[int]$_.AccessControlType,[int]$_.FileSystemRights,
       [int]$_.InheritanceFlags,[int]$_.PropagationFlags,[bool]$_.IsInherited)
})
@{sddl=$a.GetSecurityDescriptorSddlForm([System.Security.AccessControl.AccessControlSections]::Access);
  protected=$a.AreAccessRulesProtected;rules=$rules} | ConvertTo-Json -Depth 5 -Compress
"""


class WindowsACL:
    def __init__(self):
        if os.name != "nt":
            raise OSError("ACL-kontroll er kun tilgjengelig på Windows.")
        self.system = Path(os.environ["SystemRoot"]) / "System32"

    def inspect(self, path):
        p = subprocess.run(
            [str(self.system / "WindowsPowerShell/v1.0/powershell.exe"),
             "-NoProfile", "-NonInteractive", "-EncodedCommand",
             base64.b64encode(_PS.encode("utf-16-le")).decode("ascii")],
            input=json.dumps({"path": str(path)}, ensure_ascii=True).encode("utf-8"),
            capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode:
            raise OSError(f"Get-Acl feilet ({p.returncode}): {path}")
        d = json.loads(p.stdout.decode("utf-8-sig"))
        rules = tuple(sorted(tuple(r) for r in d["rules"]))
        if not d["sddl"] or not rules:
            raise ValueError(f"Ukjent/tom DACL: {path}")
        return ACL(d["sddl"], bool(d["protected"]), rules)

    def reset(self, path):
        # No /T, /C, /grant, /setowner or elevated process.
        p = subprocess.run([str(self.system / "icacls.exe"), str(path), "/reset", "/L"],
                           capture_output=True, timeout=30,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode:
            raise OSError(f"icacls feilet ({p.returncode}): {path}")


@dataclass(frozen=True)
class Entry:
    relative: str
    directory: bool
    acl: ACL
    parent: ACL
    digest: str | None
    identity: tuple
    reasons: tuple


@dataclass(frozen=True)
class Blocker:
    # Scope is the complete atomic publication group (or individual file).
    relative: str
    directory: bool | None
    reason: str
    failed_relative: str | None = None


@dataclass(frozen=True)
class Plan:
    root: Path
    uid: str
    sources: tuple
    entries: tuple
    errors: tuple
    blockers: tuple[Blocker, ...] = ()

    @property
    def candidates(self):
        # Reset directory first; back up and explicitly verify all its children.
        dirs = {e.relative for e in self.entries if e.directory and e.reasons}
        return tuple(e for e in self.entries if e.reasons
                     or Path(e.relative).parent.as_posix() in dirs)


def _binding(root, uid, sources):
    root = _safe(root, directory=True)
    if not sources or not uid:
        raise ValueError("Mangler verifisert jobb-UID eller Source-sti.")
    for source in sources:
        source = _safe(source, directory=True)
        if (_overlap(root, source)
                or any(root.samefile(x) for x in (source, *source.parents))
                or any(source.samefile(x) for x in root.parents)):
            raise ValueError("Work overlapper Source, også via mulig stasjonsalias.")
    definition = _safe(root / "job.json", directory=False)
    with definition.open(encoding="utf-8") as f:
        d = json.load(f)
    if (d.get("file_type") != "dwm-work-job" or d.get("format_version") != 1
            or d.get("job_uid") != uid or not isinstance(d.get("job"), dict)):
        raise ValueError("Work-identiteten samsvarer ikke med aktiv jobb.")
    return root


def _entry(root, path, directory, backend):
    path = _safe(path, directory=directory)
    parent = backend.inspect(path.parent)
    acl = backend.inspect(path)
    st = path.stat()
    digest = None if directory else _hash(path)
    return Entry(path.relative_to(root).as_posix(), directory, acl, parent,
                 digest, (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns),
                 acl.reasons(parent, directory))


def scan(root, uid, sources, backend):
    """Read only: all recognized published runs, not all Work recursively."""
    sources = tuple(Path(s).absolute() for s in sources)
    root = _binding(root, uid, sources)
    entries, errors, blockers = [], [], []

    def blocked(scope, exc, failed):
        reason = f"{scope}: {exc}"
        errors.append(reason)
        blockers.append(Blocker(scope.relative_to(root).as_posix(), True, str(exc),
                                failed.relative_to(root).as_posix()))
    for parts, pattern, names, directory in (
        (("noark5_evidence", "a260_exports_v023_a6"), A260, A260_FILES, True),
        (("noark5_reports", "depot_validation"), DELIVERY, DELIVERY_FILES, False),
    ):
        base = root.joinpath(*parts)
        try:
            # lstat first: permission errors must not look like missing paths.
            base.lstat()
            _safe(base, directory=True)
            runs = sorted(p for p in base.iterdir() if pattern.fullmatch(p.name))
            if len(runs) > MAX_RUNS:
                raise ValueError("For mange publiserte kjøringer for denne kontrollen.")
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as exc:
            blocked(base, exc, base)
            continue
        for run in runs:
            failed = run
            try:
                _safe(run, directory=True)
                found = {p.name for p in run.iterdir()}
                if directory and found != names:
                    raise ValueError("Uventet eller ufullstendig A260-mappe; ingen ACL-endring.")
                if not directory and not found.intersection(names):
                    continue
                if not names <= found:
                    raise ValueError("Ufullstendig publisert filsett.")
                group = [_entry(root, run, True, backend)] if directory else []
                for n in sorted(names):
                    failed = run / n
                    group.append(_entry(root, failed, False, backend))
                entries.extend(group)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                blocked(run, exc, failed)
    return Plan(root, uid, sources, tuple(entries), tuple(errors), tuple(blockers))


def _write_log(file, entry):
    file.write(json.dumps(entry, ensure_ascii=True) + "\n")
    file.flush()
    os.fsync(file.fileno())


def repair(plan, backend, log_dir, *, rescan=scan):
    """Require a fresh, unchanged plan; save all original DACLs before reset.
    Returns journal path. Stops on first problem; never changes file content.
    """
    if plan.errors or not plan.candidates:
        raise ValueError("Ingen komplett, reparerbar kontrollplan.")
    if rescan(plan.root, plan.uid, plan.sources, backend) != plan:
        raise ValueError("Work eller tilgangsgrunnlaget er endret. Kontroller på nytt.")
    log_dir = Path(log_dir).absolute()
    if _overlap(log_dir, plan.root) or any(_overlap(log_dir, s) for s in plan.sources):
        raise ValueError("ACL-journal må ligge utenfor Work og Source.")
    existing = log_dir
    while not existing.exists():
        existing = existing.parent
    _safe(existing, directory=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    _safe(log_dir, directory=True)
    journal = log_dir / ("work-acl-" + uuid4().hex + ".jsonl")
    candidates = plan.candidates
    with journal.open("x", encoding="utf-8") as out:
        _write_log(out, {"event": "backup", "work": str(plan.root), "uid": plan.uid,
                         "entries": [{"path": e.relative, "sddl": e.acl.sddl,
                                      "parent_sddl": e.parent.sddl, "sha256": e.digest}
                                     for e in candidates]})
        try:
            reset_dirs = {}
            for e in candidates:
                p = _safe(plan.root / e.relative, directory=e.directory)
                # A parent directory reset may propagate to children; compare
                # identity/content, not stale child ACL in that specific case.
                st = p.stat()
                if (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns) != e.identity:
                    raise ValueError(f"Objekt endret: {p}")
                if not e.directory and _hash(p) != e.digest:
                    raise ValueError(f"Filinnhold endret: {p}")
                if e.directory and {x.name for x in p.iterdir()} != A260_FILES:
                    raise ValueError(f"Mappeinnhold endret: {p}")
                current_parent = backend.inspect(p.parent)
                rel_parent = Path(e.relative).parent.as_posix()
                if current_parent != reset_dirs.get(rel_parent, e.parent):
                    raise ValueError(f"Forelders DACL endret etter forhåndsvisning: {p.parent}")
                if rel_parent not in reset_dirs and backend.inspect(p) != e.acl:
                    raise ValueError(f"DACL endret etter forhåndsvisning: {p}")
                if not any(r[3] & (1 if e.directory else 2) and r[1] == 0
                           for r in current_parent.rules):
                    raise ValueError(f"Ingen arvelig tillatelse fra forelder: {p.parent}")
                _write_log(out, {"event": "attempt", "path": e.relative})
                backend.reset(p)
                after = backend.inspect(p)
                if after.protected or after.reasons(current_parent, e.directory):
                    raise ValueError(f"Kunne ikke verifisere forventet arv: {p}")
                if e.directory:
                    reset_dirs[e.relative] = after
                if not e.directory and _hash(p) != e.digest:
                    raise ValueError(f"Filinnhold endret: {p}")
                _write_log(out, {"event": "verified", "path": e.relative,
                                 "sddl": after.sddl, "sha256": e.digest})
            # Verify all scanned files, including descendants changed by inheritance.
            for e in plan.entries:
                if not e.directory and _hash(_safe(plan.root / e.relative, directory=False)) != e.digest:
                    raise ValueError(f"Filinnhold endret: {e.relative}")
            _write_log(out, {"event": "complete"})
        except Exception as exc:
            try:
                _write_log(out, {"event": "stopped", "error": str(exc)})
            except OSError as log_error:
                raise RuntimeError(f"Reparasjon stoppet; mulig delvis endring, "
                                   f"og journalføring feilet. Journal: {journal}\n"
                                   f"{exc}\n{log_error}") from exc
            raise RuntimeError(f"Reparasjon stoppet; mulig delvis endring. Journal: {journal}\n{exc}") from exc
    return journal
