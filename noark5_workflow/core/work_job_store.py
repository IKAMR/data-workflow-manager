"""Authoritative, standalone DWM job records inside approved Work areas.

No Source scanning, no output deletion, no implicit directory creation.  The
Work directory holds the definition, latest execution state and append-only
history; a job-list file is not needed for reconstruction.

The schema is format-neutral: a future SIARD job can live beside a Noark 5
job, and jobs may share an optional production-system reference without
sharing execution status or storage locations.
"""
from __future__ import annotations

import json
import os
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

WORK_JOB_FILE_TYPE = "dwm-work-job"
WORK_STATE_FILE_TYPE = "dwm-work-job-state"
WORK_FORMAT_VERSION = 1
DEFINITION_FILE = "job.json"
STATE_FILE = "job-state.json"
EVENTS_FILE = "job-events.jsonl"

STATE_FIELDS = ("status", "progress", "message", "next_operation_index", "log_entries")


class WorkJobStoreError(ValueError):
    """Missing, inconsistent or conflicting job ownership in Work."""


class WorkCheckpointUncertainError(OSError):
    """Definition was changed, but publishing its state did not succeed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load_object(path: Path) -> dict:
    try:
        raw = json.loads(_retry_sharing(lambda: path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WorkJobStoreError(f"Kunne ikke lese {path.name}: {exc}") from exc
    if not isinstance(raw, dict):
        raise WorkJobStoreError(f"Ugyldig JSON-objekt i {path.name}")
    return raw


def _uid(value: str) -> str:
    try:
        parsed = UUID(str(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise WorkJobStoreError("Jobbens varige Work-ID er ugyldig") from exc
    return str(parsed)


# Windows sharing/access violations can be temporary (scanner, GUI reader,
# USB filesystem). Retry only known Windows errors, for at most 3.15 s of
# scheduled waiting. Never remove the previous committed target to retry.
_REPLACE_DELAYS = (0.05, 0.10, 0.20, 0.40, 0.80, 1.60)
_RETRY_WINERRORS = frozenset({5, 32, 33})


def _retry_sharing(action):
    for attempt in range(len(_REPLACE_DELAYS) + 1):
        try:
            return action()
        except OSError as exc:
            if (getattr(exc, 'winerror', None) not in _RETRY_WINERRORS
                    or attempt == len(_REPLACE_DELAYS)):
                raise
            time.sleep(_REPLACE_DELAYS[attempt])


def _atomic_json(path: Path, payload: dict) -> None:
    """Publish completed JSON, never truncate an existing good snapshot."""
    tmp = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        with tmp.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        _retry_sharing(lambda: os.replace(tmp, path))
    finally:
        # An inaccessible temporary file must not mask the original error.
        # Only this attempt's own unique temporary file may be removed.
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _read_previous_state(events_file: Path, uid: str) -> dict | None:
    """Recover last state snapshot when the current state file is damaged.

    A finite Work-owned event stream is scanned once, not Source/archives.
    """
    if not events_file.is_file():
        return None
    previous = None
    try:
        with events_file.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except (ValueError, TypeError):
                    continue  # an incomplete final append is ignored
                if not isinstance(event, dict) or event.get("job_uid") != uid:
                    continue
                state = event.get("state")
                if isinstance(state, dict) and "status" in state:
                    previous = state
    except (OSError, UnicodeError) as exc:
        raise WorkJobStoreError(f"Kunne ikke lese hendelseshistorikken: {exc}") from exc
    return previous


class WorkJobStore:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder)
        self.definition_path = self.folder / DEFINITION_FILE
        self.state_path = self.folder / STATE_FILE
        self.events_path = self.folder / EVENTS_FILE

    def exists(self) -> bool:
        return self.definition_path.is_file()

    def _definition(self) -> dict:
        definition = _load_object(self.definition_path)
        if (definition.get("file_type") != WORK_JOB_FILE_TYPE
                or definition.get("format_version") != WORK_FORMAT_VERSION):
            raise WorkJobStoreError("Ikke en støttet DWM-jobbdefinisjon i Work")
        definition["job_uid"] = _uid(definition.get("job_uid"))
        if not isinstance(definition.get("job"), dict):
            raise WorkJobStoreError("Work-jobben mangler fullstendig jobbdefinisjon")
        return definition

    def assert_compatible(self, job) -> None:
        """Refuse collisions, including the same JOB-001 from another list."""
        if not self.folder.is_dir():
            raise WorkJobStoreError(f"Work-området er ikke klargjort: {self.folder}")
        if not self.exists():
            # Do not overwrite unexplained orphan state/history files.
            if self.state_path.exists() or self.events_path.exists():
                raise WorkJobStoreError(
                    "Work har jobbstatus/historikk uten job.json. Gjenopprett området manuelt."
                )
            return
        definition = self._definition()
        candidate = str(getattr(job, "job_uid", "") or "")
        if not candidate or _uid(candidate) != definition["job_uid"]:
            raise WorkJobStoreError(
                "Work-området tilhører en annen jobbidentitet. "
                "Åpne den eksisterende jobben fra Work i stedet for å overskrive."
            )
        if self.state_path.is_file():
            state = _load_object(self.state_path)
            if state.get("job_uid") != candidate:
                raise WorkJobStoreError("Jobbstatus og jobbdefinisjon har forskjellig Work-ID")

    def write(self, job, *, event_kind: str = "", detail: str = "", origin_joblist: str = "") -> Path:
        """Persist definition + current state, and optionally an audit event.

        Requires an existing, explicitly approved Work folder. All writes are
        limited to three known files in this directory.
        """
        if not self.folder.is_dir():
            raise WorkJobStoreError(f"Work-området er ikke klargjort: {self.folder}")
        if not getattr(job, "job_uid", ""):
            job.job_uid = str(uuid4())
        job.job_uid = _uid(job.job_uid)
        self.assert_compatible(job)
        previous = self._definition() if self.exists() else None
        from .job_store import _job_to_dict
        entire = _job_to_dict(job)
        from .portable_work_v032_a14 import WorkLocation
        location = WorkLocation(self.folder, previous) if previous else None
        if location and location.enabled:
            entire = location.preserve_recorded(entire)
        state = {key: entire.pop(key) for key in STATE_FIELDS}
        now = _now()
        definition = {
            "file_type": WORK_JOB_FILE_TYPE,
            "format_version": WORK_FORMAT_VERSION,
            "job_uid": job.job_uid,
            "created_at": previous.get("created_at", now) if previous else now,
            "updated_at": now,
            "origin_joblist": (
                str(origin_joblist) if origin_joblist else
                str(previous.get("origin_joblist", "")) if previous else ""
            ),
            # JOB-001 is list-local. Preserve previous aliases so old a8/a9
            # run_logs/JOB-001 remain visible after recovery as JOB-002.
            "job_list_aliases": list(dict.fromkeys([
                *(previous.get("job_list_aliases", [previous["job"].get("job_id", "")])
                  if previous else []),
                str(job.job_id),
            ])),
            # Reserved grouping fields are format-neutral and NEVER inferred.
            "relationships": (
                previous.get("relationships", {"related_job_uids": []})
                if previous else {"related_job_uids": []}
            ),
            "job": entire,
        }
        if location and location.enabled and (len(location.drives) > 1 or previous.get("portable_drive_history")):
            definition["portable_drive_history"] = sorted(location.drives)
        last_run_id = str(getattr(job, "_active_run_id", "") or "")
        if not last_run_id and self.state_path.is_file():
            try:
                former = _load_object(self.state_path)
                if former.get("job_uid") == job.job_uid:
                    last_run_id = str(former.get("last_run_id", "") or "")
            except WorkJobStoreError:
                pass  # Existing recovery from job-events remains available.
        current_state = {
            "file_type": WORK_STATE_FILE_TYPE,
            "format_version": WORK_FORMAT_VERSION,
            "job_uid": job.job_uid,
            "updated_at": now,
            "last_run_id": last_run_id,
            "state": state,
        }
        # Execution state has its own authoritative timestamp. Do not replace
        # an unchanged definition merely because a checkpoint was reached.
        stable = lambda item: {k: v for k, v in item.items() if k != 'updated_at'}
        definition_changed = previous is None or stable(previous) != stable(definition)
        if definition_changed:
            _atomic_json(self.definition_path, definition)
        try:
            _atomic_json(self.state_path, current_state)
        except OSError as exc:
            if definition_changed:
                # Two files are not one transaction. Do not infer a usable
                # checkpoint when the definition changed without its state.
                raise WorkCheckpointUncertainError(str(exc)) from exc
            raise
        if event_kind:
            event = {
                "event_id": str(uuid4()),
                "at": now,
                "job_uid": job.job_uid,
                "job_id_at_time": job.job_id,
                "run_id": str(getattr(job, "_active_run_id", "") or ""),
                "run_kind": str(getattr(job, "_active_run_kind", "") or ""),
                "kind": str(event_kind),
                "detail": str(detail),
                "state": state,
            }
            with self.events_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        return self.definition_path

    def verified_checkpoint(self, job) -> tuple[int, float, dict]:
        """Strict current Work checkpoint, not a reconstructed history guess.

        A storage failure is not evidence that an operation was committed.
        Do not accept a foreign, malformed or different-plan checkpoint.
        """
        from .job_store import _job_to_dict
        definition = self._definition()
        uid = _uid(getattr(job, 'job_uid', ''))
        expected = _job_to_dict(job)
        for field in (*STATE_FIELDS, 'operation_params'):
            expected.pop(field, None)
        from .portable_work_v032_a14 import WorkLocation
        saved = WorkLocation(self.folder, definition).runtime_job(definition['job'])
        params = saved.pop('operation_params', None)
        if (definition['job_uid'] != uid or saved != expected
                or not isinstance(params, dict)):
            raise WorkJobStoreError('Work-jobbens identitet eller konfigurasjon er endret.')
        doc = _load_object(self.state_path)
        state = doc.get('state')
        if (doc.get('file_type') != WORK_STATE_FILE_TYPE
                or doc.get('format_version') != WORK_FORMAT_VERSION
                or doc.get('job_uid') != uid or not isinstance(state, dict)):
            raise WorkJobStoreError('Siste autoritative kontrollpunkt kan ikke verifiseres.')
        cursor, progress = state.get('next_operation_index'), state.get('progress')
        from .job import JobStatus
        total = len(job.workflow_ids)
        if (type(cursor) is not int or not 0 <= cursor <= total
                or type(progress) not in (int, float) or not math.isfinite(progress)
                or not 0 <= progress <= 1
                or state.get('status') not in {status.value for status in JobStatus}
                or (total and not math.isclose(progress, cursor / total, abs_tol=1e-6))):
            raise WorkJobStoreError('Ugyldig lagret fremdrift i Work.')
        return cursor, float(progress), params

    def load(self):
        """Rebuild the complete Job without any .n5jobs or Source file."""
        definition = self._definition()
        uid = definition["job_uid"]
        state = None
        if self.state_path.is_file():
            try:
                doc = _load_object(self.state_path)
                if doc.get("job_uid") != uid or doc.get("file_type") != WORK_STATE_FILE_TYPE:
                    raise WorkJobStoreError("Jobbstatusen har feil identitet eller filtype")
                state = doc.get("state")
                if not isinstance(state, dict) or "status" not in state:
                    raise WorkJobStoreError("Ugyldig statusinnhold i Work")
            except WorkJobStoreError:
                state = _read_previous_state(self.events_path, uid)
                if state is None:
                    raise
        else:
            state = _read_previous_state(self.events_path, uid)
        if state is None:
            raise WorkJobStoreError("Work mangler jobbstatus og gjenopprettbar hendelseshistorikk")
        from .portable_work_v032_a14 import WorkLocation
        merged = WorkLocation(self.folder, definition).runtime_job(definition["job"])
        merged.update({key: state[key] for key in STATE_FIELDS if key in state})
        merged["job_uid"] = uid
        from .job_store import _job_from_dict
        try:
            job = _job_from_dict(merged, format_version=4)
        except (TypeError, ValueError) as exc:
            raise WorkJobStoreError("Ugyldig jobbdefinisjon/status i Work: " + str(exc)) from exc
        if job.job_uid != uid:
            raise WorkJobStoreError("Ulik jobbidentitet ved gjenoppretting")
        aliases = definition.get("job_list_aliases", [job.job_id])
        job._work_job_aliases = tuple(
            str(value) for value in aliases if isinstance(value, str) and value
        )
        return job
