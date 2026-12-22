"""Conservative visual presentation of ordinary-user Work access checks."""
from dataclasses import dataclass

READABLE = "Lesbar ved ny kontroll"
UNVERIFIED = "Ikke verifisert på nytt"


@dataclass(frozen=True)
class AccessPresentation:
    tone: str
    title: str
    numbers: str
    detail: str
    history_heading: str
    clean: bool


def audit_presentation(result, rows, *, baseline=None, repair_completed=False):
    """Never confuse plan success or a missing observation with actual access."""
    recovered = sum(row.status == READABLE for row in rows)
    unknown = sum(row.status == UNVERIFIED for row in rows)
    active = len(result.issues)
    clean = (result.full and result.complete and result.checked > 0
             and result.readable == result.checked and not active and not unknown)
    now = f"Nå: {result.readable}/{result.checked} lesbare · {active} aktive tilgangsavvik"
    if baseline is not None:
        now = (f"Før: {baseline.readable}/{baseline.checked} lesbare · "
               f"{len(baseline.issues)} avvik  →  " + now)
    if clean:
        if recovered and repair_completed:
            title = "REPARASJON FULLFØRT – TILGANG GJENOPPRETTET"
        elif recovered:
            title = "TILGANG GJENOPPRETTET – INGEN AKTIVE AVVIK"
        else:
            title = "WORK-TILGANG OK – INGEN AKTIVE AVVIK"
        tone = "success"
        detail = (f"{recovered} tidligere avvik er nå lesbare. " if recovered else "") + (
            "Full tilgangskontroll som ordinær bruker er komplett. Ingen ny uttrekkskjøring.")
        heading = ("Historiske avvik – nå lesbare (ikke aktive feil)" if rows
                   else "Ingen aktive tilgangsavvik")
    else:
        tone = "danger" if active else "warning"
        if active:
            title = "RESTAVVIK – TILGANG IKKE FULLSTENDIG AVKLART" if baseline is not None else "TILGANGSAVVIK FUNNET"
        else:
            title = "TILGANG IKKE FULLSTENDIG VERIFISERT"
        detail = (f"{recovered} tidligere avvik er nå lesbare · "
                  f"{unknown} ikke verifisert på nytt. "
                  + ("Reparasjonsoperasjonen er fullført, men etterkontrollen er ikke uten avvik. "
                     if repair_completed else "")
                  + ("Kontrollen er ufullstendig eller avgrenset; flere objekter kan være skjult."
                     if not result.full or not result.complete else "Kontroller gjenstående rader."))
        heading = "Tilgangsavvik og historikk – aktive, lesbare og uavklarte rader"
    return AccessPresentation(tone, title, now, detail, heading, clean)


def plan_presentation(plan):
    if plan.errors:
        return "danger", "REPARASJON SPERRET", f"{len(plan.errors)} sperrer – ingen rettigheter endret av planen."
    if plan.candidates:
        return "warning", "REPARASJON FORESLÅTT", f"{len(plan.candidates)} objekter krever uttrykkelig godkjenning."
    if plan.entries:
        return "success", "INGEN ENDRING NØDVENDIG I UNDERSØKT PLAN", (
            f"{len(plan.entries)} kontrollerte objekter · 0 forslag · 0 sperrer. "
            "Dette er en kontroll av tilgangsarv, ikke en full lesekontroll.")
    return "neutral", "INGEN KJENTE PLANOBJEKTER FUNNET", "Ingen komplett reparasjonsplan eller tilgangsbekreftelse."


def row_visual(status):
    """Text + semantic tone; no dependency on colour alone."""
    if status == READABLE:
        return "✓ Lesbar nå", "success"
    if status == UNVERIFIED:
        return "? Ikke verifisert", "warning"
    if status in ("Sperret", "Ingen tilgang"):
        return "! " + status, "danger"
    if status.startswith("Foreslått") or status in ("Fillås", "Mangler", "I/O-feil", "Ukjent objekttype"):
        return "! " + status, "warning"
    if status == "Ingen endring":
        return status, "neutral"
    return status, "warning"
