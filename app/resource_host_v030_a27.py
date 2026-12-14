"""Read-only host capacity snapshot. Never changes scheduler/preflight limits."""
from __future__ import annotations
import os
import shutil
from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timezone


def available_memory():
    try:
        if os.name == 'nt':
            import ctypes
            class Memory(ctypes.Structure):
                _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                            *((name, ctypes.c_ulonglong) for name in
                              ('total', 'available', 'total_page', 'available_page',
                               'total_virtual', 'available_virtual', 'extended'))]
            state = Memory()
            state.length = ctypes.sizeof(state)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
                return int(state.available)
        else:
            pages, size = int(os.sysconf('SC_AVPHYS_PAGES')), int(os.sysconf('SC_PAGE_SIZE'))
            return pages * size if pages >= 0 and size > 0 else None
    except (AttributeError, OSError, ValueError):
        pass
    return None


def _free(path):
    if not path:
        return None
    probe = Path(path)
    if not probe.is_absolute():
        return None
    try:
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        if not probe.exists():
            return None
        return shutil.disk_usage(probe).free
    except OSError:
        return None


@dataclass(frozen=True)
class HostObservation:
    timestamp: str
    cpu: int | None
    ram: int | None
    rows: tuple


def observe(targets, cancelled=lambda: False):
    rows = []
    for target in targets:
        if cancelled():
            break
        source = _free(target.source)
        if cancelled():
            break
        rows.append((target.job_id, source, _free(target.work)))
    return HostObservation(datetime.now(timezone.utc).isoformat(timespec='seconds'),
                           os.cpu_count(), available_memory(), tuple(rows))


def format_observation(snapshot, job_id):
    def size(value):
        return 'ukjent' if value is None else f'{value / (1024**3):.1f} GiB'
    row = next((row for row in snapshot.rows if row[0] == job_id), None)
    if row is None:
        return ''
    return (f'Målt klientkapasitet ({snapshot.timestamp}):\n'
            f'Logiske CPU-er: {snapshot.cpu or "ukjent"} · ledig RAM: {size(snapshot.ram)}\n'
            f'Ledig på Source-volum: {size(row[1])} · Work-volum: {size(row[2])}\n'
            'Samme volum kan være oppgitt to ganger. Diskhastighet og medietype er ikke målt. '
            'Ingen automatisk økning i parallellitet eller endring av preflight.')
