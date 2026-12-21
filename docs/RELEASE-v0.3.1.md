# Data Workflow Manager v0.3.1

Samlet release fra v0.3.1-a1–a36, med v0.3.0 som forrige ordinære
release. Utgangspunkt: `main` etter innfletting av
`dev-0.3.1-alpha`, merge-commit `b1c1e84d2fb3a1c90eea1d2f041e078a60de2cca`.
Utgivelsesgrunnlag klargjort 2026-12-20.

## Hovedendringer

- **Sammenhengende depotarbeidsflyt:** Enkel modus utvidet med
  uttrekksoversikt, faglig gjennomgang og samlet faglig vurdering
  (trinn 5–7). Struktur- og avviksorienterte arbeidsveier, direkte
  spesialistinnganger og gjenopptak av lagret gjennomgangsposisjon.
- **Interaktiv uttrekksoversikt:** nøkkeltall, arkivstruktur, arkivdeler,
  årsfordeling, filformater, journalposter, saker og dokumenter,
  avskrivning, skjerming, bevaring/kassasjon, Noark-verdilister samt
  kvalitet og avvik. Valgbare paneler og omfang, fire layoutvalg,
  adaptive søylediagrammer, tabell-/diagram-/kombinasjonsvisning,
  justerbare skillelinjer og kompakt arbeidsflate.
- **Faglig gjennomgang:** vurdering av nivå, målerad, objekt og egenskap,
  og kildeidentifiserte KS-funn. Separat teknisk utfall, faglig status
  og fremdrift, begrunnelse, historikk og avgrenset gruppeavklaring
  av gjentatte funn. Samlet vurdering viser åpne og sperrede restpunkter.
- **Merknader, periode- og depotvurderinger:** egen inngang i
  uttrekksoversikten, overordnede merknader på uttrekks-/arkivdelnivå
  og historikk. Separate vurderingsregistre med eksakt rapportbinding.
  Tematiske kommentarer og enkeltfunn behandles fortsatt i etablerte
  Analyse-, struktur- og KS-visninger. KS-tall vises etter eksplisitt
  verifisering; ukjent status presenteres ikke som null.
- **Perioder og journaler:** sammenligning av deklarerte og observerte
  perioder, årlige objekttellinger og separate datofelt, journaler,
  avskrivning og sammenheng. DWM- og Arkade-resultater vises separat.
- **Dokumenter og filformater:** detaljert referanseavstemming mot
  fysisk inventar, herunder manglende og absolutte referanser,
  direkte dokument-/objektinnsyn og PUID MIN/MAX med formatversjoner,
  identifikasjonsstatus og eksisterende faglige vurderinger.
  A265 klargjør eller gjenbruker dokumentregisteret etter ordinær
  kontroll i relevante nye kjøreprofiler, uten ny Siegfried-kjøring.
- **Skalerbar KS og rapportering:** komplett kildebundet import av
  Arkade-funn uten tidligere forhåndsvisningsgrense, sidevis behandling
  og gruppeavklaring. Faglige strukturvurderinger, depotstatus,
  mottakeravgrenset rapportvalg og vedlegg A–D inngår i den frosne
  rapportprosessen med manifest og kilde-/revisjonskontroll.
- **Indekser, Work og stabilitet:** behovsstyrt A270/A280 og
  ressursdialog bare når relevante indekser er valgt; historisk status
  uten kostbar automatisk fullverifikasjon, egne dekningsindikatorer
  og dokumentekstraksjonsfeil, avbrudd/fortsettelse og selektivt
  nytt forsøk. Robustere Windows-stier, fillåser, vindusgeometri
  og avslutningsdiagnostikk.

Se [CHANGELOG](../CHANGELOG.md) for alpha-historikken og
[versjonshistorikken](RELEASES.md) for tidligere releaser.

## Kompatibilitet og videre arbeid

Releaseovergangen endrer versjonsidentitet og dokumentasjon, ikke
kontrollmotor, faglig vurderingsmodell eller Source/Work-kontrakt.
Eksisterende jobblister, Work, lagrede resultater og vurderingshistorikk
beholdes. Ingen ny kontroll, indeks eller migrering kreves bare fordi
alfasuffikset fjernes. Reelt manglende eller endret evidens må fortsatt
verifiseres eller klargjøres eksplisitt.

Teknisk fullføring betyr ikke faglig godkjenning. A270/A280 er valgfrie
og ikke en forutsetning for depotgodkjenning. Uverifiserte resultater er
ikke null; rapporten bygger bare på avgrenset verifisert grunnlag.
Direkte tematiske merknader fra alle diagrammer og tabeller er ikke
implementert i denne versjonen. Utestående praktisk akseptanse og videre
arbeid beholdes i [roadmap](TODO-ROADMAP.md), [backlog](plans/DWM-BACKLOG-CONSOLIDATED.md)
og [GUI-ToDo](plans/GUI-TODO.md).

## Verifikasjon før publisering

Ferdig release må ha `0.3.1` i både `version.py` og `pyproject.toml`.
Kjør `py tools/release_gate.py`, `py tools/release_prepare.py --check`,
`py tools/docs_layout.py --check` og full `test.bat` med sluttversjonen.
Testresultatet skal genereres i `docs/test-results/v0.3.1.md`.
Det foreligger ikke et verifisert innsendt sluttresultat her.

Praktisk kontroll på Windows: eksisterende jobblister og Work, begge
faglige arbeidsveier, eksakt merknads-/vurderingsomfang, rapportfrysing,
PUID, dokumentreferanser, indeksstatus/valg, store uttrekk, DPI,
avbrudd og avslutning. Publisering, tag og release utføres av
releaseansvarlig etter gjennomgått testutfall.
