# a15.9 – workflow status and progress

## Status icons

The current runtime explicitly connects `WorkflowPanel.status_provider` to the
authoritative per-operation status function.

The active workflow is refreshed at runner state boundaries and again after a
job completes. This makes the existing icon vocabulary visible in normal use:

- green check: completed/current result
- blue running icon: operation currently running
- orange stale icon: result invalidated by newer upstream result
- red error icon: failed operation
- grey dash: not run/no current result
- the remaining existing review/skip/partial states are preserved

## Progress

The bottom status line now adds workflow context to the operation's own
progress message:

`JOB-003 | Operasjon 4/6 | Test 34/57 - F08 / N5.42 - Skjerminger`

The inner operation message remains authoritative. The new operation counter
does not pretend that all operations take equal time.


## Kjørestatus i v0.3.0-a6–a8

Kjørerammen viser antall behandlede deljobber og prosent for arbeidsflyten,
atskilt fra aktiv deljobb og dens målbare prosent. Antall deljobber er ikke
tidsvektet. Depotprofil med alle kontrollgrupper og begge valgfrie indekser
kan ha 19 deljobber; faktisk plan er autoritativ.

- Vis starttid og medgått tid for aktiv deljobb, tid siden siste livstegn
  og siden siste målbare fremdrift separat. For filoperasjoner vis faktiske
  tellere, rate og beregnet resttid når målegrunnlag finnes.
- Kjøredetaljer viser aktuell deljobbliste, historikk og logg. Samme logghandling
  gir tilgang til lagret full logg; Enkel/Avansert og frikoblet/festet vindu
  skal beholde korrekt kontekst. Åpne Kjøredetaljer og Kjørelogg og Analyse
  automatisk etter brukerens valgte innstillinger; Analyse først ved
  avsluttet kjøring. Test plassering av vinduer på ulike skjermer.
- Etter avslutning beholdes lagret teknisk jobbstatus og historikk.
  A270/A280-deljobbstatus vises i Oversikt, uten å hevde ny indekskontroll.
  Teknisk fullført er ikke faglig godkjent uttrekk.
- Videre akseptanse: start/avslutning, stopp/fortsett, historisk jobb,
  ukjent fremdrift, langvarig deljobb, indeksstatus, loggvindu og begge modi.
  Se [indeksarkitektur](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).
