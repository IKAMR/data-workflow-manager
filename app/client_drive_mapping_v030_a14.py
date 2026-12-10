"""Client-local compatibility aliases for historical Windows drive paths.

Do not rewrite Work, logs, manifests or Source. Never remove an existing drive.
"""
from __future__ import annotations

import os
import re
import subprocess


class DriveMappingError(RuntimeError):
    pass


def drive_letter(value: str) -> str:
    value = str(value).strip().upper()
    if not re.fullmatch(r"[A-Z]:?", value):
        raise DriveMappingError("Angi én stasjonsbokstav, for eksempel F: eller G:.")
    return value[0] + ":"


def _same_network(a: str, b: str) -> bool:
    return bool(a and b and a.rstrip("\\").casefold() == b.rstrip("\\").casefold())


def connect_previous_drive(previous: str, current: str, *, backend=None) -> str:
    """Create an old-letter alias to the current drive, without replacing anything.

    Return 'existing', 'network' or 'local'. The operator confirms the same
    physical volume/share before calling this function.
    """
    previous, current = drive_letter(previous), drive_letter(current)
    if previous == current:
        raise DriveMappingError("Tidligere og nåværende stasjon må være forskjellige.")
    backend = backend if backend is not None else WindowsDriveBackend()
    if not backend.accessible(current):
        raise DriveMappingError(f"Nåværende stasjon {current} er ikke tilgjengelig.")
    current_share = backend.network_share(current)
    old_share = backend.network_share(previous)
    if backend.occupied(previous) or old_share:
        if backend.accessible(previous) and (
                _same_network(old_share, current_share)
                or backend.same_root(previous, current)):
            return "existing"
        raise DriveMappingError(
            f"{previous} er allerede i bruk eller reservert. Ingen mapping er endret.")
    if current_share:
        backend.connect_network(previous, current_share)
        result = "network"
    else:
        backend.connect_local(previous, current)
        result = "local"
    if not backend.accessible(previous):
        raise DriveMappingError(
            f"{previous} kunne ikke åpnes etter tilkobling. Kontroller Windows-mappingen.")
    if result == "network":
        verified = _same_network(backend.network_share(previous), current_share)
    else:
        verified = backend.same_root(previous, current)
    if not verified:
        raise DriveMappingError("Tilkoblingen kunne ikke verifiseres. Kontroller Windows før bruk.")
    return result


class WindowsDriveBackend:
    """Windows API, current user/session, no credentials or elevated execution."""

    def __init__(self):
        if os.name != "nt":
            raise DriveMappingError("Stasjonsmapping støttes bare på Windows.")
        import ctypes
        from ctypes import wintypes
        self.ctypes = ctypes
        self.wintypes = wintypes
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.mpr = ctypes.WinDLL("mpr", use_last_error=True)
        self.kernel.GetLogicalDrives.restype = wintypes.DWORD
        self.kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
        self.kernel.GetDriveTypeW.restype = wintypes.UINT
        self.mpr.WNetGetConnectionW.argtypes = [
            wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.mpr.WNetGetConnectionW.restype = wintypes.DWORD

    def accessible(self, drive):
        return os.path.isdir(drive + "\\")

    def occupied(self, drive):
        mask = self.kernel.GetLogicalDrives()
        if not mask:
            raise DriveMappingError("Kunne ikke lese Windows-stasjoner.")
        return bool(mask & (1 << (ord(drive[0]) - ord("A"))))

    def same_root(self, a, b):
        try:
            return os.path.samefile(a + "\\", b + "\\")
        except OSError:
            return False

    def network_share(self, drive):
        # ERROR_MORE_DATA: retry with the exact requested capacity.
        size = self.wintypes.DWORD(1024)
        buf = self.ctypes.create_unicode_buffer(size.value)
        code = self.mpr.WNetGetConnectionW(drive, buf, self.ctypes.byref(size))
        if code == 234:
            buf = self.ctypes.create_unicode_buffer(size.value)
            code = self.mpr.WNetGetConnectionW(drive, buf, self.ctypes.byref(size))
        if code in (0, 1201):  # connected / remembered, disconnected
            if buf.value:
                return buf.value
            raise DriveMappingError(f"{drive} har en uavklart nettverksmapping.")
        if code == 2250:  # ERROR_NOT_CONNECTED
            return ""
        raise DriveMappingError(f"Kunne ikke avklare mapping for {drive} (Windows-feil {code}).")

    def connect_network(self, old, share):
        c, w = self.ctypes, self.wintypes

        class NETRESOURCE(c.Structure):
            _fields_ = [
                ("dwScope", w.DWORD), ("dwType", w.DWORD),
                ("dwDisplayType", w.DWORD), ("dwUsage", w.DWORD),
                ("lpLocalName", w.LPWSTR), ("lpRemoteName", w.LPWSTR),
                ("lpComment", w.LPWSTR), ("lpProvider", w.LPWSTR),
            ]

        nr = NETRESOURCE(0, 1, 0, 0, old, share, None, None)
        fn = self.mpr.WNetAddConnection2W
        fn.argtypes = [c.POINTER(NETRESOURCE), w.LPCWSTR, w.LPCWSTR, w.DWORD]
        fn.restype = w.DWORD
        code = fn(c.byref(nr), None, None, 0)  # no persistent profile changes
        if code:
            raise DriveMappingError(f"Windows kunne ikke koble {old} (feil {code}).")

    def connect_local(self, old, current):
        if self.kernel.GetDriveTypeW(current + "\\") not in (2, 3):
            raise DriveMappingError("Bare lokale faste/flyttbare disker støttes her.")
        # Use the actual Windows binary, never a search-path substitute.
        system = os.environ.get("SystemRoot", r"C:\Windows")
        try:
            result = subprocess.run(
                [os.path.join(system, "System32", "subst.exe"), old, current + "\\"],
                capture_output=True, text=True, errors="replace", timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DriveMappingError(f"Kunne ikke opprette lokal alias: {exc}") from exc
        if result.returncode:
            raise DriveMappingError(f"Windows avviste lokal alias: {result.stderr or result.stdout}")
