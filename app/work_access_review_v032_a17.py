"""Presentation of session observations and scoped repair plans (no ACL writes)."""
from dataclasses import dataclass
from pathlib import PurePosixPath


@dataclass(frozen=True)
class AccessRow:
    status: str
    object_type: str
    name: str
    relative: str
    detail: str
    eligible: bool = False
    plan_status: str = ""

    @property
    def columns(self):
        return self.status, self.object_type, self.name, self.relative


def _object(relative, directory):
    if relative == ".":
        return "Work-rot", "Work-rot"
    return ("Mappe" if directory is True else "Fil" if directory is False else "Ukjent",
            PurePosixPath(relative).name)


def audit_rows(result, history=None):
    """Never drop previous findings from the active dialog session.

    A positive read is required; absence from the new problem list is insufficient.
    """
    latest = {p.relative:p for p in result.issues}
    observed = dict(history or {})
    for p in result.issues:
        observed.setdefault(p.relative, p)
    verified = set(getattr(result, "tracked_readable", ()))
    rows = []
    pairs = ((p.relative, p) for p in result.issues) if history is None else observed.items()
    for relative, original in pairs:
        p = original if history is None else latest.get(relative, original)
        kind, name = _object(relative, p.directory)
        if p.kind.startswith("Lenke/reparsepunkt"):
            kind = "Lenke"
        elif p.kind == "Ukjent objekttype":
            kind = "Ukjent"
        eligible = relative in latest and p.directory is False and p.kind == "Ingen tilgang" and "/" in relative
        if relative in latest:
            status = p.kind
        elif relative in verified:
            status = "Lesbar ved ny kontroll"
        else:
            status = "Ikke verifisert på nytt"
        reason = ("Kan undersøkes individuelt før en eventuell reparasjon."
                  if eligible else "Ingen individuell filreparasjon fra dette funnet.")
        rows.append(AccessRow(status, kind, name, relative,
            f"{status}\n{relative}\nTidligere avvik: {original.kind}\n{reason}", eligible))
    return tuple(rows)


def repair_rows(plan):
    proposed = {e.relative for e in plan.candidates}
    rows = []
    for e in plan.entries:
        chosen = e.relative in proposed
        status = "Foreslått endring" if chosen else "Ingen endring"
        reason = "; ".join(e.reasons) or (
            "Barn av foreslått mappe" if chosen else "Ingen indikasjon på avvik")
        kind, name = _object(e.relative, e.directory)
        rows.append(AccessRow(status, kind, name, e.relative,
                              f"{status}\n{e.relative}\n{reason}\n\n"
                              f"DACL: {e.acl.sddl}\nForelders DACL: {e.parent.sddl}"))
    blockers = getattr(plan, "blockers", ())
    for b in blockers:
        kind, name = _object(b.relative, b.directory)
        rows.append(AccessRow("Sperret", kind, name, b.relative,
                              f"{b.relative}\nFeil ved: {b.failed_relative or b.relative}\n{b.reason}"))
    # Older/generic plans may have no structured scope. Never guess an object.
    for error in plan.errors[len(blockers):]:
        rows.append(AccessRow("Sperret", "Ukjent", "Plan", ".", str(error)))
    return tuple(rows)


def explain_observations(rows, plan):
    """Keep ordinary-user observations; plan status is not effective access."""
    from dataclasses import replace
    entries = {e.relative for e in plan.entries}
    proposed = {e.relative for e in plan.candidates}
    blockers = getattr(plan, "blockers", ())
    result = []
    for row in rows:
        blocked = [b for b in blockers if b.relative == "." or row.relative == b.relative
                   or row.relative.startswith(b.relative + "/")]
        if blocked:
            state = "Sperret"
            reason = "Sperret filsett/omfang: " + "; ".join(b.relative for b in blocked)
        elif row.relative in proposed:
            state = "Forslag – plan sperret" if plan.errors else "Foreslått endring"
            reason = "Foreslått ACL-endring" + (" – plan sperret" if plan.errors else "")
        elif row.relative in entries:
            state = "Ingen endring foreslått"
            reason = "Undersøkt – ingen ACL-endring foreslått"
        else:
            state = "Ikke undersøkt"
            reason = "Ikke undersøkt i denne reparasjonsplanen"
        result.append(replace(row, detail=row.detail + "\nReparasjonsgrunnlag: " + reason,
                              eligible=False, plan_status=state))
    return tuple(result)

def inspection_failure(root, uid, sources, relatives, error):
    """A display-only, absolutely non-repairable plan when inspection raises."""
    from pathlib import Path
    from app.work_access_v032_a14 import Plan, Blocker
    relative = relatives[0] if len(relatives) == 1 else "."
    return Plan(Path(root), uid, tuple(sources), (), (str(error),),
                (Blocker(relative, False if relatives else None, str(error)),))


def observation_payload(rows):
    # Local, display-only snapshot (no ACLs, hashes or authorization).
    return tuple(row.columns for row in rows)


def decode_observations(payload):
    if payload is None:
        return None
    if not isinstance(payload, list) or len(payload) > 6500:
        raise ValueError("Ugyldig visningsgrunnlag.")
    rows = []
    for row in payload:
        if not isinstance(row, list) or len(row) != 4 or not all(isinstance(v, str) for v in row):
            raise ValueError("Ugyldig visningsrad.")
        status, kind, name, relative = row
        rows.append(AccessRow(status, kind, name, relative, f"{status}\n{relative}"))
    return tuple(rows)
