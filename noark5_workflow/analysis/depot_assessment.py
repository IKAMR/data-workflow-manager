from __future__ import annotations

import hashlib
import json
import os
import uuid
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from noark5_workflow.core.identity import UserIdentity
from .depot_text_corrections_v032_a33 import locked_decision, validate_projection


ASSESSMENT_STATUSES = (
    "accepted",
    "accepted_with_deviation",
    "requires_clarification",
    "new_extraction_required",
)
ASSESSMENT_FORMAT_VERSION = 1
FORMAL_OUTCOMES = {
    "approved": ("accepted", "Godkjent"),
    "conditional": ("accepted_with_deviation", "Godkjent med forbehold"),
    "returned": ("requires_clarification", "Returnert for avklaring"),
    "rejected": ("new_extraction_required", "Avvist"),
}


def validate_formal_decision(value, status):
    """Optional structured context in the same assessment history, not a ledger."""
    if not isinstance(value, dict) or set(value) != {"outcome", "authority", "journal_reference", "conditions"}:
        raise ValueError("Ugyldig formelt beslutningsgrunnlag.")
    outcome = value["outcome"]
    if outcome not in FORMAL_OUTCOMES or FORMAL_OUTCOMES[outcome][0] != status:
        raise ValueError("Formell beslutning og depotstatus samsvarer ikke.")
    result = {"outcome": outcome}
    for name, limit in (("authority", 500), ("journal_reference", 500), ("conditions", 5000)):
        text = value[name]
        if not isinstance(text, str) or len(text) > limit:
            raise ValueError("Ugyldig beslutningsfelt: " + name)
        result[name] = text.strip()
    if not result["authority"] or not result["journal_reference"]:
        raise ValueError("Formell beslutning krever myndighet og journalreferanse.")
    if outcome == "conditional" and not result["conditions"]:
        raise ValueError("Godkjenning med forbehold krever uttrykkelige vilkår.")
    return result



def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Forventet JSON-objekt i {path}.")
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _timestamp(value: str | None = None) -> str:
    if value:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError("assessed_at må inneholde tidssone.")
        return parsed.isoformat(timespec="seconds")
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _validate_report(model: dict[str, Any], report_path: Path) -> None:
    if model.get("report_type") != "noark5_depot_validation":
        raise ValueError(f"{report_path} er ikke en Noark 5-depotvalideringsrapport.")
    if "assessment" not in model:
        raise ValueError(f"{report_path} mangler assessment-seksjon.")


def assessment_path_for(report_path: str | Path) -> Path:
    report_path = Path(report_path)
    return report_path.with_name("depot_assessment.json")


def assessed_report_path_for(report_path: str | Path) -> Path:
    report_path = Path(report_path)
    return report_path.with_name("depot_validation_report.assessed.json")


def assessed_html_path_for(report_path: str | Path) -> Path:
    report_path = Path(report_path)
    return report_path.with_name("depot_validation_report.assessed.html")


def load_depot_assessment(report_path: str | Path) -> dict[str, Any] | None:
    report_path = Path(report_path)
    assessment_path = assessment_path_for(report_path)
    if assessment_path.is_symlink():
        raise ValueError("Utrygg depotvurderingsfil.")
    if not assessment_path.is_file():
        return None

    stored = _read_json(assessment_path)
    current_hash = _sha256(report_path)
    stored_hash = str(stored.get("report", {}).get("sha256", ""))
    if not stored_hash or stored_hash != current_hash:
        raise ValueError(
            "Lagret depotvurdering tilhører ikke gjeldende rapportinnhold. "
            "Rapporten kan være erstattet eller endret."
        )
    validate_current_assessment(stored, allow_legacy_idless=True)
    return stored


def validate_current_assessment(stored, *, allow_legacy_idless=False):
    """Check the current record and history without rewriting source evidence.

    The ordinary reader also supports unversioned, report-bound legacy
    journals with a matching last history event and no assessment_id key.
    Consumers which need a stable explicit assessment identity (for example
    the A32 report catalogue) keep the default strict contract.
    """
    current = validate_projection(stored)
    history = stored.get("history", [])
    if (not isinstance(current, dict)
            or current.get("status") not in ASSESSMENT_STATUSES
            or not isinstance(current.get("reason"), str) or not current["reason"].strip()
            or not isinstance(history, list)):
        raise ValueError("Lagret depotvurdering har ugyldig gjeldende vurdering eller historikk.")
    if "ingress" in current:
        validate_ingress(current["ingress"])
    legacy_idless = (allow_legacy_idless
                     and "depot_assessment_format_version" not in stored
                     and "assessment_id" not in current
                     and bool(history))
    if not current.get("assessment_id") and not legacy_idless:
        raise ValueError("Lagret depotvurdering mangler vurderings-ID.")
    return current


MAX_INGRESS = 5000


def validate_ingress(value):
    """Optional, literal text for the exact extraction assessment."""
    if not isinstance(value, str) or len(value) > MAX_INGRESS:
        raise ValueError("Ingress må være tekst på maksimalt 5000 tegn.")
    return value.strip()


def materialize_assessed_report(
    report_path: str | Path,
    assessment_document: dict[str, Any],
    *,
    render_html: bool = True,
) -> tuple[Path, Path | None]:
    report_path = Path(report_path)
    model = _read_json(report_path)
    _validate_report(model, report_path)

    current = assessment_document.get("current") or {}
    if not current:
        raise ValueError("Vurderingsdokumentet mangler current-vurdering.")

    assessed = deepcopy(model)
    existing = dict(assessed.get("assessment") or {})
    existing.update(
        {
            "status": current["status"],
            "automatic_decision": False,
            "reason": current["reason"],
            **({"ingress": current["ingress"]} if "ingress" in current else {}),
            "reviewed_at": current["assessed_at"],
            "reviewed_by": current["user"],
            "assessment_id": current["assessment_id"],
            **({"formal_decision": current["formal_decision"]} if "formal_decision" in current else {}),
        }
    )
    assessed["assessment"] = existing
    assessed["assessment_evidence"] = {
        "format_version": ASSESSMENT_FORMAT_VERSION,
        "report_sha256": assessment_document["report"]["sha256"],
        "assessment_file": str(assessment_path_for(report_path)),
        "history_count": len(assessment_document.get("history", [])),
    }

    json_path = assessed_report_path_for(report_path)
    _atomic_write_json(json_path, assessed)

    html_path: Path | None = None
    if render_html:
        from noark5_workflow.analysis.depot_report_builder import write_depot_report_html

        html_path = assessed_html_path_for(report_path)
        write_depot_report_html(assessed, html_path)

    return json_path, html_path


@locked_decision
def record_depot_assessment(
    report_path: str | Path,
    *,
    status: str,
    reason: str,
    user: UserIdentity,
    assessed_at: str | None = None,
    render_html: bool = True,
    formal_decision: dict | None = None,
    ingress: str | None = None,
    expected_report_sha256: str | None = None,
    expected_current: dict | None = None,
) -> dict[str, Any]:
    report_path = Path(report_path)
    if not report_path.is_file():
        raise FileNotFoundError(report_path)
    if status not in ASSESSMENT_STATUSES:
        raise ValueError(
            f"Ugyldig vurderingsstatus {status!r}. "
            f"Tillatte verdier: {', '.join(ASSESSMENT_STATUSES)}."
        )
    reason = str(reason or "").strip()
    if not reason:
        raise ValueError("Depotets faglige vurdering må ha en begrunnelse.")
    if not isinstance(user, UserIdentity) or not user.user_id:
        raise ValueError("Depotvurdering krever en gyldig UserIdentity.")

    model = _read_json(report_path)
    _validate_report(model, report_path)
    report_hash = _sha256(report_path)
    if expected_report_sha256 is not None and report_hash != expected_report_sha256:
        raise ValueError("Rapportgrunnlaget er endret.")
    formal = validate_formal_decision(formal_decision, status) if formal_decision is not None else None
    sidecar = assessment_path_for(report_path)

    document: dict[str, Any]
    if sidecar.is_file():
        document = load_depot_assessment(report_path)
        existing_hash = str(document.get("report", {}).get("sha256", ""))
        if existing_hash != report_hash:
            raise ValueError(
                "Eksisterende depotvurdering peker på en annen rapportversjon. "
                "Vurderingen blir ikke overskrevet."
            )
    else:
        document = {
            "depot_assessment_format_version": ASSESSMENT_FORMAT_VERSION,
            "report": {
                "filename": report_path.name,
                "sha256": report_hash,
                "report_type": model.get("report_type"),
                "source_presentation_file": model.get("evidence", {}).get(
                    "source_presentation_file"
                ),
            },
            "history": [],
        }

    if expected_current is not None and (document.get("current") or {}) != expected_current:
        raise ValueError("Gjeldende depotvurdering er endret siden redigering startet.")
    if ingress is None and isinstance(document.get("current"), dict):
        ingress = document["current"].get("ingress")
    if ingress is not None:
        ingress = validate_ingress(ingress)
    entry = {
        "assessment_id": uuid.uuid4().hex,
        "status": status,
        "reason": reason,
        "assessed_at": _timestamp(assessed_at),
        "user": user.as_dict(),
    }
    if ingress is not None:
        entry["ingress"] = ingress
    if formal is not None:
        entry["formal_decision"] = formal
    document.setdefault("history", []).append(entry)
    document["current"] = entry
    _atomic_write_json(sidecar, document)

    assessed_json, assessed_html = materialize_assessed_report(
        report_path,
        document,
        render_html=render_html,
    )
    return {
        "assessment_file": str(sidecar),
        "assessed_report_json": str(assessed_json),
        "assessed_report_html": str(assessed_html) if assessed_html else None,
        "assessment": entry,
        "history_count": len(document["history"]),
    }


def _atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()

@locked_decision
def correct_depot_text(report_path, *, expected_current, reason, ingress=None, user,
                       expected_report_sha256=None, render_html=True):
    from .depot_text_corrections_v032_a33 import correct
    report_path=Path(report_path)
    if expected_report_sha256 is not None and _sha256(report_path)!=expected_report_sha256:
        raise ValueError("Rapportgrunnlaget er endret.")
    document=load_depot_assessment(report_path)
    if not document:raise ValueError("Ingen lagret depotvurdering å rette.")
    entry=correct(document,expected_current=expected_current,reason=reason,ingress=ingress,user=user)
    warning=''
    if entry is not None:
        _atomic_write_json(assessment_path_for(report_path),document)
        try:
            materialize_assessed_report(report_path,document,render_html=render_html)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            # The authoritative correction is already committed. Do not
            # misrepresent this as an unsuccessful save or retry the edit.
            warning='Tekstkorreksjon lagret; avledet rapport kunne ikke oppdateres: '+str(exc)
    return dict(assessment=document['current'],history_count=len(document['history']),
                text_correction=entry,materialization_warning=warning)
