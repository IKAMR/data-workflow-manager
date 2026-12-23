"""Append-only professional review events, source-bound to the original DWM report.

A14 removes the historic 2,000-event ceiling. Every immutable JSON event remains
in Work, including earlier revisions of the same finding. Event enumeration is
streaming and revalidates each signed payload; it never trusts a stale cache or
modifies Source, technical test results, or formal decision state.
"""
from __future__ import annotations

from copy import deepcopy
from contextlib import contextmanager
import tempfile
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4

from .qa_decision_v021_a12 import _hash, _json, _rel, ReportInputError

REVIEW_DIR = "noark5_evidence/qa_review_events_v021_a13"
EVENT_MODEL = "ikamr.dwm.noark5.finding-review-event.a13.v1"
MAX_EVENTS = None  # Deprecated compatibility name: no cumulative event-count ceiling.
MAX_EVENT_BYTES = 20000
from .qa_review_labels import MAX_COMMENT, STATUSES


class ReviewError(ValueError):
    pass


def finding_key(finding: dict[str, Any]) -> str:
    """Fingerprint the actual source observation, not its professional status."""
    if not isinstance(finding, dict):
        raise ReviewError("Funn er ikke et objekt")
    fields = ("source", "test_id", "severity", "message", "context", "file", "source_ref", "lines")
    canonical = {key: finding.get(key) for key in fields}
    # Only repeated, source-identified occurrences gain an extra key field;
    # historical singleton fingerprints remain byte-for-byte identical.
    if finding.get("review_occurrence_uid"):
        canonical["review_occurrence_uid"] = finding["review_occurrence_uid"]
    if not canonical["source"] or not canonical["test_id"] or not canonical["message"]:
        raise ReviewError("Funn mangler nødvendig kilde, test-ID eller melding")
    value = json.dumps(canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(value.encode("utf-8")).hexdigest()


def _binding(snapshot: dict) -> tuple[str, str, str]:
    if snapshot.get("model_id") != "ikamr.dwm.noark5.qa-decision.a12.v1":
        raise ReviewError("Ukjent a12-rapportgrunnlag")
    uid = str((snapshot.get("work_identity") or {}).get("job_uid") or "")
    matches = [x for x in snapshot.get("evidence_manifest") or [] if x.get("kind") == "dwm_depot"]
    if not uid or len(matches) != 1:
        raise ReviewError("Manglende jobbidentitet eller entydig depotrapport")
    row = matches[0]
    digest, path = row.get("sha256"), row.get("path")
    if not isinstance(digest, str) or len(digest) != 64 or not isinstance(path, str):
        raise ReviewError("Mangler kildeversjon for original depotrapport")
    return uid, digest, path


def _check_work_and_source(work: Path, snapshot: dict) -> tuple[Path, str, str]:
    work = Path(work).resolve(strict=True)
    uid, source_sha, relative = _binding(snapshot)
    job = _json(_rel(work, "job.json"))
    actual_uid = str(job.get("job_uid") or (job.get("job") or {}).get("job_uid") or "")
    if actual_uid != uid:
        raise ReviewError("Work-jobb stemmer ikke med valgt rapportgrunnlag")
    original = _rel(work, relative)
    if not original.is_file() or _hash(original) != source_sha:
        raise ReviewError("Depotrapporten er endret: last inn resultatgrunnlag på nytt")
    return work, uid, source_sha


def _events_directory(work: Path, *, create: bool = False) -> Path:
    root = Path(work).resolve(strict=True)
    folder = _rel(root, REVIEW_DIR)
    if folder.exists() and (not folder.is_dir() or folder.is_symlink()):
        raise ReviewError("Ugyldig katalog for faglige vurderingshendelser")
    parent = folder.parent
    if create:
        if parent.is_symlink() or not parent.is_dir():
            raise ReviewError("Mangler sikker Work/evidenskatalog")
        folder.mkdir(exist_ok=True)
    return folder


def _event_order(event: dict) -> tuple[int, str]:
    """Same total order as the legacy sorted reader, independent of scandir order."""
    return event["recorded_ns"], str(event.get("event_id") or "")


def _validate_group_review(group):
    if not isinstance(group, dict) or set(group)-{'coordination'} != {'id','planned_count','group_key','part','level','severity'}:
        raise ReviewError('Ugyldig samlet vurderingsidentitet')
    if (not isinstance(group['id'],str) or not re.fullmatch(r'[0-9a-f]{32}',group['id'])
            or not isinstance(group['group_key'],str) or not re.fullmatch(r'[0-9a-f]{64}',group['group_key'])
            or type(group['planned_count']) is not int or not 1<=group['planned_count']<=100
            or not isinstance(group['part'],str) or type(group['level']) is not int
            or not -1<=group['level']<=9 or not isinstance(group['severity'],str)):
        raise ReviewError('Ugyldig samlet vurderingsbinding')
    if 'coordination' in group:
        c=group['coordination']
        if (not isinstance(c,dict) or set(c)!={'count','test_id','basis','title'}
                or type(c['count']) is not int or c['count']<1
                or c['test_id'] not in ('N5.15','N5.22','N5.25')
                or any(not isinstance(c[k],str) or not 0<len(c[k])<=1024 for k in ('basis','title'))):
            raise ReviewError('Ugyldig samordningsgrunnlag')


def _iter_events(work: str | Path) -> Iterator[dict]:
    """Validate every historic event in O(1) enumeration memory.

    Files are deliberately not sorted: consumers choosing the latest event
    compare (_event_order), so an arbitrary filesystem order cannot regress a
    previously saved assessment. Any unknown/symlink/corrupt file fails closed.
    """
    folder = _events_directory(Path(work))
    if not folder.exists():
        return
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                path = Path(entry.path)
                if (path.suffix != ".json" or entry.is_symlink()
                        or not entry.is_file(follow_symlinks=False)):
                    raise ReviewError("Ukjent fil i vurderingshistorikken")
                if entry.stat(follow_symlinks=False).st_size > MAX_EVENT_BYTES:
                    raise ReviewError("Vurderingshendelse er for stor")
                event = _json(path, MAX_EVENT_BYTES)
                if event.get("model_id") != EVENT_MODEL or path.stem != event.get("event_id"):
                    raise ReviewError("Ukjent eller endret vurderingshendelse")
                checksum = event.get("event_sha256")
                unsigned = {k: v for k, v in event.items() if k != "event_sha256"}
                expected = sha256(json.dumps(unsigned, ensure_ascii=False, sort_keys=True,
                                             separators=(",", ":")).encode("utf-8")).hexdigest()
                if checksum != expected or type(event.get("recorded_ns")) is not int:
                    raise ReviewError("Vurderingshendelsens integritet kunne ikke bekreftes")
                if event.get("status") not in STATUSES or not isinstance(event.get("comment"), str):
                    raise ReviewError("Ugyldig faglig vurderingsstatus eller kommentar")
                if len(event["comment"]) > MAX_COMMENT or not event["comment"].strip():
                    raise ReviewError("Ugyldig kommentar i vurderingshistorikken")
                if not all(type(event.get(flag)) is bool for flag in ("include_in_ks", "include_in_depot")):
                    raise ReviewError("Ukjent rapportvalg i vurderingshistorikken")
                if 'group_review' in event:
                    _validate_group_review(event['group_review'])
                yield event
    except OSError as exc:
        raise ReviewError("Kan ikke lese komplett vurderingshistorikk") from exc


def _read_events(work: Path) -> list[dict]:
    """Legacy chronological list API; use _iter_events for large Work jobs."""
    return sorted(_iter_events(work), key=_event_order)


def latest_reviews(work: str | Path, snapshot: dict) -> dict[str, Any]:
    """Only exact job, source revision and finding keys are current.

    Retains one latest event per key, not a list of the full historic ledger.
    """
    uid, sha, _ = _binding(snapshot)
    allowed = {finding_key(x) for x in snapshot.get("findings") or []}
    state: dict[str, dict] = {}
    older = unrelated = 0
    for event in _iter_events(Path(work)):
        if event.get("job_uid") != uid:
            unrelated += 1
            continue
        if event.get("depot_report_sha256") != sha:
            older += 1
            continue
        key = event.get("finding_key")
        if key not in allowed:
            older += 1
            continue
        arkade = snapshot.get("a8_paged_index") or {}
        if event.get("finding_source_sha256") and event["finding_source_sha256"] != arkade.get("source_sha256"):
            older += 1
            continue
        previous = state.get(key)
        if previous is None or _event_order(event) > _event_order(previous):
            state[key] = event
    from .qa_text_corrections_v032_a33 import project_current
    return {"current": project_current(work,state), "older_or_changed": older, "other_job": unrelated}


@contextmanager
def review_writer(work):
    """Serialize current DWM A13 writers, including group actions.

    Same OS-released lock pattern as A53; outside the immutable event
    directory, so a stale lock file is neither an event nor a stuck lock.
    """
    root=Path(work).resolve(strict=True)
    path=_rel(root,"noark5_evidence/.qa_review_writer.lock")
    if not path.parent.is_dir() or (path.exists() and not path.is_file()):
        raise ReviewError("Mangler sikker vurderingskatalog")
    with path.open("a+b") as fp:
        if fp.tell()==0:
            fp.write(b"\0");fp.flush()
        fp.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(fp.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(fp.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise ReviewError("En annen vurderingslagring pågår i dette Work") from exc
        try:
            yield
        finally:
            fp.seek(0)
            if os.name=="nt":
                msvcrt.locking(fp.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(fp.fileno(),fcntl.LOCK_UN)


def record_review(work: str | Path, snapshot: dict, finding: dict, *,
                  status: str, comment: str, user: Any,
                  include_in_ks: bool = True, include_in_depot: bool = True,
                  recorded_at: str | None = None) -> dict:
    with review_writer(work):
        return _record_review_locked(work,snapshot,finding,status=status,comment=comment,user=user,
                    include_in_ks=include_in_ks,include_in_depot=include_in_depot,recorded_at=recorded_at)


def _record_review_locked(work: str | Path, snapshot: dict, finding: dict, *,
                  status: str, comment: str, user: Any,
                  include_in_ks: bool = True, include_in_depot: bool = True,
                  recorded_at: str | None = None, group_review: dict | None = None) -> dict:
    """Persist one immutable JSON event, with no arbitrary event-count ceiling."""
    if status not in STATUSES:
        raise ReviewError("Ukjent faglig vurderingsstatus")
    comment = str(comment or "").strip()
    if not comment or len(comment) > MAX_COMMENT:
        raise ReviewError("Faglig kommentar må være utfylt (maksimalt 5000 tegn)")
    if type(include_in_ks) is not bool or type(include_in_depot) is not bool:
        raise ReviewError("Ugyldig rapportvalg")
    if not hasattr(user, "as_dict") or not callable(user.as_dict) or not getattr(user, "user_id", None):
        raise ReviewError("Registrert brukerprofil er nødvendig for faglig vurdering")
    author = user.as_dict()
    if not isinstance(author, dict):
        raise ReviewError("Brukerprofil kunne ikke dokumenteres")
    key = finding_key(finding)
    if key not in {finding_key(row) for row in snapshot.get("findings") or []}:
        raise ReviewError("Funn tilhører ikke valgt rapportgrunnlag")
    root, uid, source_sha = _check_work_and_source(Path(work), snapshot)
    if recorded_at is not None:
        timestamp = datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ReviewError("Vurderingstidspunktet krever tidssone")
    else:
        timestamp = datetime.now(timezone.utc)
    event_id = str(uuid4())
    event = {
        "model_id": EVENT_MODEL,
        "event_id": event_id,
        "created_utc": timestamp.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "recorded_ns": time.time_ns(),
        "job_uid": uid,
        "depot_report_sha256": source_sha,
        "finding_key": key,
        "finding_source": str(finding.get("source")),
        "test_id": str(finding.get("test_id")),
        "status": status,
        "comment": comment,
        "include_in_ks": include_in_ks,
        "include_in_depot": include_in_depot,
        "author": author,
    }
    arkade = snapshot.get("a8_paged_index") or {}
    if finding.get("source") == "Arkade 5" and finding.get("source_ref") == arkade.get("source_relative_path"):
        if arkade.get("source_sha256"):
            event["finding_source_sha256"] = arkade["source_sha256"]
    if group_review is not None:
        _validate_group_review(group_review)
        event['group_review'] = dict(group_review)
    event["event_sha256"] = sha256(json.dumps(event, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()
    raw = json.dumps(event, ensure_ascii=False, indent=2) + "\n"
    if len(raw.encode("utf-8")) > MAX_EVENT_BYTES:
        raise ReviewError("Vurderingshendelse overstiger størrelsesgrensen")
    directory = _events_directory(root, create=True)
    path = directory / (event_id + ".json")
    # Stage outside the ledger: readers see complete old or complete new
    # events, never a half-written JSON record on disk-full/interrupt.
    from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic
    fd, tempname = tempfile.mkstemp(prefix=".qa-review-",suffix=".tmp",dir=directory.parent)
    temp=Path(tempname)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        publish_atomic(temp,path,replace_existing=False)
    finally:
        if temp.exists():temp.unlink()
    return event


def with_selected_reviews(work: str | Path, snapshot: dict) -> dict:
    """Attach only explicitly report-selected remarks to a copied snapshot."""
    details = latest_reviews(work, snapshot)
    current = details["current"]
    rows = []
    for finding in snapshot.get("findings") or []:
        key = finding_key(finding)
        event = current.get(key)
        if event and (event["include_in_ks"] or event["include_in_depot"]):
            rows.append({
                "finding_key": key,
                "test_id": event["test_id"],
                "finding_source": event["finding_source"],
                "status": event["status"],
                "comment": event["comment"],
                "created_utc": event["created_utc"],
                "author": event["author"],
                "include_in_ks": event["include_in_ks"],
                "include_in_depot": event["include_in_depot"],
                "event_id": event["event_id"],
                **({"group_review": event["group_review"]} if event.get("group_review") else {}),
            })
    result = deepcopy(snapshot)
    result["a13_review_rows"] = rows
    result["a13_review_summary"] = {
        "reviewed_findings": len(current),
        "selected_for_ks": sum(x["include_in_ks"] for x in rows),
        "selected_for_depot": sum(x["include_in_depot"] for x in rows),
        "historical_events_not_applied": details["older_or_changed"],
        "policy": "Faglig merknad er ikke teknisk pass, arkivskaperaksept eller formelt depotvedtak.",
    }
    return result


def group_report_key(event):
    """Group only identical explicitly linked review events, not coincident text."""
    return (json.dumps(event['group_review'], sort_keys=True, ensure_ascii=False),
            event.get('status'), event.get('comment'),
            json.dumps(event.get('author'), sort_keys=True, ensure_ascii=False))


def review_html(snapshot: dict, *, for_depot: bool) -> str:
    """Use existing a12 HTML styling; escape all user-provided text."""
    from html import escape
    chosen = [row for row in snapshot.get("a13_review_rows") or []
              if row["include_in_depot" if for_depot else "include_in_ks"]]
    if "a13_review_summary" not in snapshot:
        return ""
    body = ["<h2>10. Valgte faglige kommentarer (a13)</h2>",
            "<p>Kommentarer er registrert av bruker og er ikke en overstyring av testresultat "
            "eller en automatisk godkjenningsbeslutning.</p>"]
    if not chosen:
        body.append("<p>Ingen faglige kommentarer er valgt for denne rapporten. "
                    "Det betyr ikke at funnene er ferdig behandlet.</p>")
    else:
        body.append("<div class='table-wrap'><table><thead><tr><th>Test / kilde</th>"
                    "<th>Faglig vurdering</th><th>Kommentar</th><th>Registrert</th></tr></thead><tbody>")
        # Consolidate only events explicitly created together; never infer by identical text.
        batches = {}
        for item in chosen:
            if item.get('group_review'):
                batches.setdefault(group_report_key(item), []).append(item)
        seen = set()
        for item in chosen:
            key = group_report_key(item) if item.get('group_review') else None
            if key is not None and key in seen:
                continue
            if key is not None:
                seen.add(key)
            author = item.get("author") or {}
            actor = str(author.get("name") or author.get("display_name") or author.get("username") or author.get("user_id") or "Bruker")
            comment = item["comment"]
            if key is not None:
                batch = batches[key]
                comment += "\nSamlet vurdering: " + str(len(batch)) + " av " + str(item["group_review"]["planned_count"]) + " valgte funn. Funn-ID-er: " + ", ".join(r["finding_key"] for r in batch)
            source_label = " / ".join(sorted({str(r["finding_source"]) + " | " + str(r["test_id"]) for r in batches[key]})) if key is not None else str(item["test_id"]) + " / " + str(item["finding_source"])
            cells = (source_label,
                     STATUSES.get(item["status"], "Ukjent"), comment,
                     actor + " · " + str(item["created_utc"]))
            body.append("<tr>" + "".join("<td>"+escape(str(x),quote=True)+"</td>" for x in cells)+"</tr>")
        body.append("</tbody></table></div>")
    summary = snapshot["a13_review_summary"]
    if summary["historical_events_not_applied"]:
        body.append("<p>Merknad: " + str(summary["historical_events_not_applied"]) +
                    " eldre vurderingshendelser gjelder andre kildeversjoner/funn og er ikke brukt.</p>")
    return "".join(body)
