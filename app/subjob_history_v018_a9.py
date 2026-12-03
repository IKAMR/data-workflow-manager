"""Read-only labels for actual, saved DWM run records.

Do not infer subjob completion from the parent job's saved progress cursor.
One selective run is not equivalent to completing the whole workflow.
"""
from __future__ import annotations

from datetime import datetime


def format_run_timestamp(value, *, zone=None) -> str:
    """Present timezone-aware stored times in the OS-local zone, or an explicit test zone.

    Never change the source timestamp or guess the timezone of legacy values.
    Python 3.10 compatibility: convert the trailing ISO UTC Z to an offset.
    """
    stamp = str(value or '').strip()
    if not stamp:
        return 'Ukjent tid'
    try:
        parsed = datetime.fromisoformat(stamp[:-1] + '+00:00' if stamp.endswith('Z') else stamp)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return stamp.replace('T', ' ') + ' (tidssone ukjent)'
        return parsed.astimezone(zone).strftime('%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError, OverflowError, OSError):
        return stamp + ' (tidssone ukjent)'


def run_history_lines(runs, *, names: dict[str, str] | None = None,
                      limit: int = 12) -> tuple[str, ...]:
    labels = names or {}
    records = tuple(runs)[:max(0, min(int(limit), 100))]
    if not records:
        return ("Ingen separate kjorelogger er registrert for denne jobben.",)
    lines = []
    state_names = {"finished": "OK", "failed": "Feil", "running": "Kjorer",
                   "checkpoint": "Kontrollpunkt", "skipped": "Hoppet over",
                   "stopped": "Stoppet"}
    for info in records:
        mode = str(getattr(info, "run_kind", "workflow") or "workflow")
        operation_id = str(getattr(info, "operation_id", "") or "")
        if mode == "subjob":
            title = (str(getattr(info, "operation_name", "") or "")
                     or labels.get(operation_id, operation_id))
            title = "Deljobb: " + title
        else:
            title = "Hele arbeidsflyten"
        timestamp = format_run_timestamp(getattr(info, "started_at", ""))
        state = state_names.get(str(getattr(info, "status", "")),
                                str(getattr(info, "status", "unknown")))
        lines.append(f"{timestamp}  |  {title}  |  {state}")
    return tuple(lines)
