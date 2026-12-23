"""Per-report display choices for the exact selected extraction assessment.

The catalogue and Work are immutable; use copies only for publication.
"""
from hashlib import sha256
import json

DEFAULT = {"ingress": True, "main": "top"}
POSITIONS = {"top": "Under ingress øverst", "later": "Eget kapittel lenger ned", "omit": "Ikke ta med hovedtekst"}


def validate(value=None):
    if value is None:
        return dict(DEFAULT)
    if (not isinstance(value, dict) or set(value) != set(DEFAULT)
            or type(value["ingress"]) is not bool
            or not isinstance(value["main"], str) or value["main"] not in POSITIONS):
        raise ValueError("Ugyldig rapportvalg for ingress og hovedtekst.")
    return dict(value)


def project(rows, options):
    from .professional_report_v027_a32 import decision_text_warning
    options = validate(options)
    result = []
    for row in rows:
        if row["family"] != "Depotvurdering" or row["scope_id"] != "extract":
            result.append(row)
            continue
        ev = dict(row["evidence"])
        ev["decision_text_conflict"] = bool(decision_text_warning(row))
        ev["main_text_position"] = options["main"]
        if not options["ingress"]:
            ev.pop("ingress", None)
        result.append(dict(row, evidence=ev, text="" if options["main"] == "omit" else row["text"]))
    return tuple(result)


def digest(value):
    return sha256(json.dumps(validate(value),sort_keys=True,separators=(",",":")).encode()).hexdigest()


def verify_manifest(manifest):
    if "report_assessment_text" in manifest or "report_assessment_text_sha256" in manifest:
        value = manifest.get("report_assessment_text")
        if value is None or digest(value) != manifest.get("report_assessment_text_sha256"):
            raise ValueError("Rapportvalget for hovedvurdering samsvarer ikke med avtrykket.")
