# Data Workflow Manager v0.2.8

## Rettet lukkefeil i felles Qt-detaljviser

Endringer siden **v0.2.7**:

- **Lukking av detaljviser:** `gui_qt/detail_viewer_v027_a48.py` brukte `self.done` som lagringsplass for callback etter fullført bakgrunnsarbeid. Dette overskygget den eksisterende Qt-metoden `QDialog.done()` og kunne føre til `TypeError` når detaljviseren skulle lukkes. Callbacken har nå et eget attributt, `_task_done_callback`, som nullstilles etter fullført arbeid uten å overskygge Qt-metoden. Rettelsen gjelder den felles viseren, inkludert innganger fra Kvalitetssikring og Resultatvisninger.
- **Bevart avbrudds- og lukkemekanisme:** Ved lukking under aktiv innlasting eller søking bes arbeidstråden om å avbryte. Dialogen venter på avsluttet arbeid før den frigjør sin midlertidige lesemodell og lukker. Ordinært avbrudd uten lukking, søk, strukturvisning, kildeverifikasjon og eksisterende skrivebeskyttet innsyn er uendret. Ingen tvungen terminering eller omgåelse av Qt-livsløpet.
- **Utvidet regresjonsvern:** Den eksisterende `tests/test_v027_a48_detail_gui.py` kontrollerer nå at `QDialog.done()` ikke overskygges, at detaljviseren faktisk lukkes, og at modal kjøring returnerer `Rejected`. Native Qt-scenarioer dekker Lukk, vinduets lukkeknapp, Escape, lukking under aktiv innlasting, avbrutt innlasting uten lukking, lukking under søk og gjentatt åpning. Testene verifiserer også opprydding av midlertidige filer og uendrede kildebytes.

## Kompatibilitet og avgrensninger

Dette er en avgrenset feilrettingsrelease. Eksisterende `.n5jobs`, Source/Work, A100–A280, indekser, kjøreprofiler, tekniske resultater, faglige vurderinger og rapporter videreføres. Tidligere behandlede uttrekk skal ikke kjøres om igjen for å ta rettelsen i bruk. Ingen nye Noark-regler, statuskoder, indeksrevisjoner eller lagringsformater er innført. Teknisk fullføring er fortsatt ikke faglig godkjenning.

Ny faglig valideringsflate, nivå 0–9, gjennomgående filtre, opplæring og utvidet sjekklisteintegrasjon inngår ikke i v0.2.8. De hører til det videre utviklingsløpet.

## Releasekontroll før commit, tag og publisering

Utgangspunkt: `main`, v0.2.7, commit `3db7d263a0c26d94420a0e915fedfcd9d0c85ea4`. Den kjente feilen er omtalt i [releasenotatene for v0.2.7](RELEASE-v0.2.7.md) og punkt 32 i [konsolidert backlog](plans/DWM-BACKLOG-CONSOLIDATED.md). Den overskyggede Qt-metoden er identifisert i kildekoden. Denne rettelsen adresserer den konkrete konflikten; praktisk akseptanse av punkt 32 krever fortsatt test på Windows.

1. Kontroller at app- og distribusjonsversjon er `0.2.8`. Kjør `py tools/delta_preflight.py --base HEAD`, `py tools/docs_layout.py --check`, `py tools/release_gate.py` og `py tools/release_prepare.py --check` fra komplett repository.
2. Kjør `py -m unittest tests.test_v027_a48_detail_gui -v` med installert PySide6. Både de native testene og den statiske testen skal bestå; hopp over på grunn av manglende PySide6 er ikke akseptanse av lukkefeilen.
3. Kjør full `test.bat` og kontroller `docs/test-results/v0.2.8.md`. Rapporter faktisk testutfall; ikke overfør teststatus fra v0.2.7 som resultat for v0.2.8.
4. Start DWM med `start.bat`. Åpne en eksisterende jobb, Kvalitetssikring → Alle tester → `kdrs.c13` → Detaljer (`master-results.json`). Verifiser Lukk, X og Escape, også under aktiv innlasting og ved gjenåpning. Prøv også felles detaljviser fra øvrige resultat-/analyseinnganger. Kontroller at overordnet arbeidsflate fortsatt kan brukes, og at Source og faglig historikk er uendret. Ingen nullstilling eller omkjøring er nødvendig.
5. Etter vellykkede tester kan punkt 32 merkes som praktisk verifisert, med referanse til faktisk testgrunnlag. Releaseansvarlig håndterer commit, merge, tag og publisering. Ved feil skal releasen ikke publiseres som verifisert feilretting.

## Videre utvikling

Feilrettingen videreføres til `dev-0.3.0-alpha` før første funksjonelle inkrement av den nye valideringsflaten. Historiske notater for v0.2.7 beholdes som dokumentasjon av den tidligere feilen.
