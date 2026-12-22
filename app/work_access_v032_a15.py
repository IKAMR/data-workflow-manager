"""Read-only Work access inventory and explicit Windows elevation boundary."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import stat
import subprocess
import sys

from app.work_access_v032_a14 import _safe, _binding, _entry, Plan, A260, DELIVERY, A260_FILES, DELIVERY_FILES

MAX_OBJECTS = 250_000
QUICK_LIMIT = 2_000


@dataclass(frozen=True)
class Problem:
    relative: str
    kind: str
    directory: bool | None


@dataclass(frozen=True)
class Audit:
    root: Path
    checked: int
    readable: int
    issues: tuple[Problem, ...]
    complete: bool
    full: bool
    tracked_readable: tuple[str, ...] = ()

    @property
    def summary(self):
        return (f"{self.readable}/{self.checked} lesbare · {len(self.issues)} avvik · "
                + (("full kontroll" if self.complete else "full kontroll – ufullstendig")
                   if self.full else "lett kontroll – avgrenset"))


def classify(exc):
    win = getattr(exc, "winerror", None)
    if win in (32, 33):
        return "Fillås"
    if win == 5 or isinstance(exc, PermissionError):
        return "Ingen tilgang"
    if win in (2, 3) or isinstance(exc, FileNotFoundError):
        return "Mangler"
    return "I/O-feil"


def _probe_file(path):
    if os.name != "nt":
        with path.open("rb") as stream:
            stream.read(1)
        return
    # CRT open may collapse ERROR_SHARING_VIOLATION into EACCES;
    # preserve native WinError by using the original read-only Win32 call.
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    create.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.ReadFile.argtypes = [w.HANDLE,w.LPVOID,w.DWORD,ctypes.POINTER(w.DWORD),w.LPVOID]
    kernel.ReadFile.restype = w.BOOL
    handle = create(str(path), 0x80000000, 7, None, 3, 0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        buf = ctypes.create_string_buffer(1)
        count = w.DWORD()
        if not kernel.ReadFile(handle, buf, 1, ctypes.byref(count), None):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)


def audit(root, *, full=False, cancelled=lambda: False, limit=None, uid=None, track=()):
    """Read one byte per ordinary file, enumerate directories; never follow links.
    Counts are for observed objects, not a promise about inaccessible descendants.
    """
    root = Path(root).absolute()
    issues, checked, readable = [], 0, 0
    tracked = {p.relative: p.directory for p in track}
    verified = []
    complete = True
    cap = limit if limit is not None else (MAX_OBJECTS if full else QUICK_LIMIT)
    try:
        _safe(root, directory=True)
        if uid is not None:
            import json
            with _safe(root / "job.json", directory=False).open(encoding="utf-8") as f:
                definition = json.load(f)
            if not isinstance(definition, dict) or definition.get("file_type") != "dwm-work-job" or definition.get("format_version") != 1 or definition.get("job_uid") != uid:
                raise ValueError("Work-identitet samsvarer ikke")
    except (OSError, ValueError) as exc:
        kind = classify(exc) if isinstance(exc, OSError) else "Lenke/ugyldig rot"
        return Audit(root, 1, 0, (Problem(".", kind, True),), False, full)
    pending = [(root, 0)]
    while pending:
        if cancelled() or checked >= cap:
            complete = False
            break
        p, depth = pending.pop()
        rel = p.relative_to(root).as_posix()
        checked += 1
        directory = None
        try:
            s = p.lstat()
            directory = stat.S_ISDIR(s.st_mode)
            if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
                issues.append(Problem(rel, "Lenke/reparsepunkt – ikke fulgt", directory))
                complete = False
                continue
            if directory:
                # In normal mode check root and direct children. Also descend
                # through the two observed producer families, not other trees.
                deep = rel == "." or any(rel == prefix or rel.startswith(prefix + "/")
                    or prefix.startswith(rel + "/") for prefix in
                    ("noark5_evidence/a260_exports_v023_a6", "noark5_reports/depot_validation"))
                enumerated = False
                with os.scandir(p) as it:
                    if full or deep:
                        names = set()
                        enumerated = True
                        for child in it:
                            if len(pending) + checked >= cap or cancelled():
                                complete = False
                                enumerated = False
                                break
                            names.add(child.name)
                            pending.append((Path(child.path), depth + 1))
                        if enumerated:
                            expected = ()
                            if p.parent.name == "a260_exports_v023_a6" and A260.fullmatch(p.name):
                                expected = A260_FILES
                            elif p.parent.name == "depot_validation" and DELIVERY.fullmatch(p.name) and names & DELIVERY_FILES:
                                expected = DELIVERY_FILES
                            for name in sorted(set(expected) - names):
                                issues.append(Problem((p / name).relative_to(root).as_posix(), "Mangler", False))
                                complete = False
                    else:
                        next(it, None)
                        complete = False
            elif stat.S_ISREG(s.st_mode):
                if s.st_nlink != 1:
                    issues.append(Problem(rel, "Hardlink – ikke åpnet", False))
                    complete = False
                    continue
                _probe_file(p)
            else:
                issues.append(Problem(rel, "Ukjent objekttype", False))
                complete = False
                continue
            readable += 1
            if rel in tracked and (tracked[rel] is None or tracked[rel] == directory):
                if not directory or enumerated:
                    verified.append(rel)
        except OSError as exc:
            issues.append(Problem(rel, classify(exc), directory))
            if directory is not False or isinstance(exc, FileNotFoundError):
                complete = False
    return Audit(root, checked, readable, tuple(issues), complete, full, tuple(verified))


def selected_file_plan(root, uid, sources, backend, relatives):
    """Only explicit ordinary files below Work; never reset an arbitrary folder.
    State files at root and unverified Source are excluded.
    """
    sources = tuple(Path(s).absolute() for s in sources)
    root = _binding(root, uid, sources)
    entries = []
    for rel in sorted(set(relatives)):
        path = Path(rel)
        if path.is_absolute() or path.drive or ":" in rel or ".." in path.parts or len(path.parts) < 2:
            raise ValueError("Velg en konkret fil i en undermappe av Work.")
        entries.append(_entry(root, root / path, False, backend))
    return Plan(root, uid, sources, tuple(entries), ())


def probe_target(folder):
    """Open directory with add-file/add-subdirectory access, without writing."""
    p = _safe(Path(folder), directory=True)
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    # FILE_ADD_FILE | FILE_ADD_SUBDIRECTORY, share read/write/delete,
    # OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS (directory handle).
    handle = create(str(p), 6, 7, None, 3, 0x02000000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    kernel.CloseHandle(handle)


def needs_elevation(error):
    """Only plausible ACL/permission errors, never hash/identity/fillås."""
    if isinstance(error, OSError):
        kind = classify(error)
        if kind == "Fillås" or kind == "Mangler":
            return False
        if kind == "Ingen tilgang":
            return True
    text = str(error).casefold()
    return any(t in text for t in ("get-acl feilet", "icacls feilet", "access is denied",
                "ingen tilgang", "tilgang nektet", "permission denied", "winerror 5]")) or (
                getattr(error, "__cause__", None) is not None and needs_elevation(error.__cause__))


def is_admin():
    if os.name != "nt":
        return False
    import ctypes
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def elevate(root, uid, sources, relatives=(), observations=()):
    """Launch only the fixed, interactive helper. Wait for actual exit.
    No arbitrary command, no automatic ACL write on UAC approval.
    """
    if os.name != "nt":
        raise OSError("Windows UAC kreves.")
    import ctypes
    from ctypes import wintypes as w
    class ExecuteInfo(ctypes.Structure):
        _fields_ = [("cbSize",w.DWORD),("fMask",w.ULONG),("hwnd",w.HWND),
                    ("lpVerb",w.LPCWSTR),("lpFile",w.LPCWSTR),("lpParameters",w.LPCWSTR),
                    ("lpDirectory",w.LPCWSTR),("nShow",ctypes.c_int),("hInstApp",w.HINSTANCE),
                    ("lpIDList",w.LPVOID),("lpClass",w.LPCWSTR),("hkeyClass",w.HKEY),
                    ("dwHotKey",w.DWORD),("hIcon",w.HANDLE),("hProcess",w.HANDLE)]
    import json
    helper = Path(__file__).with_name("work_access_elevated_v032_a15.py").resolve()
    request = {"root":str(root),"uid":uid,"sources":list(map(str,sources)),
               "relatives":list(relatives)}
    # Presentation only; the helper never uses the observations as repair targets.
    # Keep the complete ordinary-user table visible if Windows command line is too short.
    request["observations"] = list(observations)
    payload = json.dumps(request, ensure_ascii=True)
    if len(subprocess.list2cmdline(["-I", str(helper), payload])) > 26000:
        request["observations"] = None
        payload = json.dumps(request, ensure_ascii=True)
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    fn = shell.ShellExecuteExW
    fn.argtypes = [ctypes.POINTER(ExecuteInfo)]
    fn.restype = w.BOOL
    info = ExecuteInfo()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x40 | 0x100  # NOCLOSEPROCESS | NOASYNC
    info.lpVerb = "runas"
    info.lpFile = sys.executable
    info.lpParameters = subprocess.list2cmdline(["-I", str(helper), payload])
    info.lpDirectory = str(helper.parent.parent)
    info.nShow = 1
    if not fn(ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not info.hProcess:
        raise OSError("Windows returnerte ingen prosess for reparasjonen.")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [w.HANDLE,w.DWORD]
    kernel.GetExitCodeProcess.argtypes = [w.HANDLE,ctypes.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    try:
        if kernel.WaitForSingleObject(info.hProcess, 0xffffffff) != 0:
            raise ctypes.WinError(ctypes.get_last_error())
        code = w.DWORD()
        if not kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value
    finally:
        kernel.CloseHandle(info.hProcess)


def check_report_access(root, target, *, full=False, cancelled=lambda: False):
    """Preflight in the existing report worker; actual writer verifies again."""
    if os.name != "nt":
        return
    result = audit(root, full=full, cancelled=cancelled)
    if cancelled():
        raise RuntimeError("Rapportarbeid avbrutt.")
    blocking = [p for p in result.issues if full or p.relative == "." or
                p.relative.startswith(("noark5_evidence", "noark5_reports"))]
    if blocking or (full and not result.complete):
        examples = "; ".join(f"{p.kind}: {p.relative}" for p in blocking[:5])
        raise OSError("Rapportgrunnlaget kunne ikke leses komplett. "
                      + examples + " Kontroller Work-tilgang før nytt forsøk.")
    target = Path(target).absolute()
    while True:
        try:
            target.lstat()
            break
        except FileNotFoundError:
            if target == target.parent:
                raise
            target = target.parent
    probe_target(target)

