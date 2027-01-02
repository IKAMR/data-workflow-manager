"""Read-only offers of existing DWM evidence for one explicitly selected root.

No receipt/Work discovery outside the chosen path; no inferred identity,
new audit events, log replay, or merge into PREMIS. The original records
remain authoritative and are packaged only after explicit selection.
"""
from __future__ import annotations

import json
from pathlib import Path

from .dias_plan import REPO, checked_path, fingerprint

_MAX_LEDGER = 32 * 1024 * 1024
_INGEST = "ingest.events.jsonl"
_TEXT = "depot-log.txt"


def _exists(path):
    return path.exists() or path.is_symlink()


def _json(path):
    path, st = checked_path(path)
    if st.st_size > _MAX_LEDGER:
        raise ValueError("For stor logg for automatisk forslag; velg avgrenset evidens manuelt.")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Ugyldig evidens: " + str(path))
    return value


def _receipt_inventory(ledger):
    path, st = checked_path(ledger)
    if st.st_size > _MAX_LEDGER:
        raise ValueError("For stor mottakslogg for avgrensningskontroll; velg uttrekkets snapshot.")
    ids, receipts, extractions, detail = set(), set(), set(), set()
    av_reported = False
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            data = row.get("data") if isinstance(row, dict) else None
            if not isinstance(data, dict):
                raise ValueError("Ugyldig mottakshendelse.")
            event_id, receipt = row.get("event_id"), data.get("receipt_number")
            if not isinstance(event_id, str) or not event_id or event_id in ids or not isinstance(receipt, str) or not receipt:
                raise ValueError("Mottaksloggen har manglende eller duplisert hendelses-/mottaks-ID.")
            ids.add(event_id)
            receipts.add(receipt)
            if data.get("extraction_id"):
                extractions.add(str(data["extraction_id"]))
            kind = row.get("kind")
            if kind == "ingest.checksum.compared":
                outcome = data.get("checksum_match")
                detail.add("SHA-sammenligning: " + ("samsvar" if outcome is True else "avvik" if outcome is False else "ukjent"))
            if kind == "ingest.external.reported":
                operation = str(data.get("external_operation") or "ukjent")
                av_reported |= operation == "antivirus"
                detail.add("Ekstern opplysning: " + operation + " (" + str(data.get("reported_outcome") or "ukjent") + ")")
    if len(receipts) != 1 or len(extractions) > 1:
        raise ValueError("Mottaksloggen er ikke entydig avgrenset. Velg uttrekkets repository_operations-snapshot, ikke en felles mottakslogg.")
    return ("Mottak: " + next(iter(receipts)) + "; uttrekk: "
            + (next(iter(extractions)) if extractions else "ikke registrert")
            + ". " + (", ".join(sorted(detail)) if detail else "Ingen SHA-/ekstern operasjon registrert.")
            + ("" if av_reported else " Ingen ekstern AV-opplysning funnet i denne loggen."))


def evidence_suggestions(folder):
    """Return candidate pairs, identity/context notes, and frozen stat stamps."""
    root, _ = checked_path(folder, directory=True)
    pairs, notes, stamps = [], [], {}

    def offer(path, dest):
        path, _ = checked_path(path)
        stamp = fingerprint(path)
        if str(path) not in stamps:
            pairs.append((path, dest))
            stamps[str(path)] = stamp

    # A receipt is flat, a per-extraction snapshot normally under repository_operations.
    logs = []
    for base in (root, root / "repository_operations"):
        ledger = base / _INGEST
        if _exists(ledger):
            checked_path(base, directory=True)
            logs.append(ledger)
    if len(logs) > 1:
        raise ValueError("Flere mottakslogger. Velg den konkrete loggmappen, ikke en felles rot.")
    if logs:
        ledger = logs[0]
        before = fingerprint(ledger)
        notes.append(_receipt_inventory(ledger))
        offer(ledger, REPO + "/dwm/ingest/" + _INGEST)
        if stamps[str(ledger)] != before:
            raise ValueError("Mottaksloggen endret under lesing.")
        readable = ledger.parent / _TEXT
        if _exists(readable):
            offer(readable, REPO + "/dwm/ingest/" + _TEXT)
        else:
            notes.append("Menneskelesbar depot-log.txt mangler i valgt grunnlag.")
    else:
        notes.append("Ingen mottaks-/AV-historikk funnet i valgt mappe (ikke bevis på at operasjoner mangler).")

    # Recognized local/mirrored attempts, or Work's explicit transfer history.
    attempts = []
    if root.name.startswith("attempt-"):
        attempts.append(root)
    else:
        for base in (root, root / "custom_work" / "transfers", root / "transfers"):
            if not _exists(base):
                continue
            checked_path(base, directory=True)
            attempts.extend(p for p in sorted(base.iterdir()) if p.name.startswith("attempt-")
                            and (p.is_dir() or p.is_symlink()))
    for attempt in dict.fromkeys(attempts):
        checked_path(attempt, directory=True)
        summary = attempt / "sammendrag.json"
        log = attempt / "kopilogg.jsonl"
        if not _exists(summary) or not _exists(log):
            notes.append(attempt.name + ": ufullstendig forsøksdokumentasjon; ikke foreslått.")
            continue
        before = fingerprint(summary)
        row = _json(summary)
        if not row.get("attempt_id") or attempt.name != "attempt-" + str(row["attempt_id"]) or not row.get("transfer_id"):
            raise ValueError("Overføringsforsøk mangler entydig identitet: " + str(attempt))
        dest = REPO + "/dwm/transfer/" + attempt.name + "/"
        offer(summary, dest + summary.name)
        if stamps[str(summary)] != before:
            raise ValueError("Overføringsgrunnlaget endret under lesing.")
        offer(log, dest + log.name)
        notes.append(attempt.name + ": registrert status " + str(row.get("status", "ukjent"))
                     + " (ikke ny integritetskontroll).")
        for p in sorted(attempt.iterdir()):
            if p.name.lower().endswith("_premis.xml") or p.name.lower().endswith(".log"):
                offer(p, dest + p.name)
        # The plan manifest may be in the parent of an original/target attempt,
        # not in a Work mirror. Offer only if its declared hash actually matches.
        manifest = attempt.parent / "manifest.jsonl"
        if _exists(manifest) and row.get("manifest_sha256"):
            import hashlib
            checked_path(manifest)
            mstamp = fingerprint(manifest)
            h = hashlib.sha256()
            with manifest.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != row["manifest_sha256"] or fingerprint(manifest) != mstamp:
                raise ValueError("Manifestavvik i valgt overføringsforsøk: " + attempt.name)
            # A manifest may be shared by retries. Keep one immutable source reference.
            offer(manifest, REPO + "/dwm/transfer/" + str(row["transfer_id"]) + "/manifest.jsonl")
            if stamps[str(manifest)] != mstamp:
                raise ValueError("Manifest endret under valg.")
            plan = attempt.parent / "plan.json"
            if _exists(plan):
                planstamp = fingerprint(plan)
                recorded = _json(plan)
                if (recorded.get("id") != row["transfer_id"]
                        or recorded.get("manifest_sha256") != row["manifest_sha256"]):
                    raise ValueError("Overføringsplan samsvarer ikke med forsøket.")
                base_dest = REPO + "/dwm/transfer/" + str(row["transfer_id"]) + "/"
                offer(plan, base_dest + "plan.json")
                if stamps[str(plan)] != planstamp:
                    raise ValueError("Overføringsplan endret under valg.")
                planlog = attempt.parent / "planlogg.jsonl"
                if _exists(planlog):
                    offer(planlog, base_dest + "planlogg.jsonl")
    if not attempts:
        notes.append("Ingen verifisert-overføring-forsøk funnet i valgt mappe.")
    notes.append("Kontroller tilhørighet, personopplysninger, omfang og eventuelle nyere hendelser. "
                 "Eksternt oppgitt antivirus er ikke en DWM-utført kontroll. "
                 "Ingen flerjobblogg foreslås her.")
    return pairs, notes, stamps
