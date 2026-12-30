# Data Workflow Manager v0.3.2

Samlet release fra v0.3.2-a1–a35, med v0.3.1 som forrige ordinære
release. Utgangspunkt: `main` etter fast-forward-innfletting av
`dev-0.3.2-alpha`, grunncommit `65b0148cf935218cd4e519d5f3272641a43378ba`.
Utgivelsesgrunnlag klargjort 2026-12-30.

## Hovedendringer

- **Samordnet faglig avviksvurdering:** grupper gjentatte, kildebundne
  KS-funn på tvers av DWM og Arkade der kobling er dokumentert.
  Vurder enkeltfunn eller eksplisitte grupper med felles merknad,
  separat kildestatus, sporbare kildeposter og historikk. Filtrer
  etter vurdering, område og kilde; vis restpunkter og sperret grunnlag.
  Vurderte strukturmål og faglig depotbeslutning holdes atskilt.
- **Samlet vurdering og redaksjonell retting:** uttrekkets ingress og
  hovedtekst er separat tilgjengelig i trinn 7 og rapporten. Individuell,
  gruppevis og depotfaglig tekstkorreksjon endrer ikke opprinnelig
  beslutning, dato, ansvarlig eller vurderingshistorikk. Motstrid mellom
  status og tekst synliggjøres, ikke skjules. Rapportvalg styrer plassering
  eller utelatelse av hovedtekst og ingress.
- **Faglig rapport og rapportbygger:** én innholdsbasert rapportmotor med
  Enkel/Medium/Full, egne portable depotprofiler, modulvalg og
  kapittelrekkefølge. Standardrapport, kort sammendrag og faglig brevutkast
  gjenbruker samme grunnlag. HTML og valgfrie PDF-, Word- og Writer-formater,
  vedleggsoversikt, tabeller, diagrammer og dokumentnavigasjon.
  Faktisk forhåndsvisning fryses med manifest og revisjonskontroll;
  verifisert pakke eksporteres uten å regenerere endret innhold.
- **Tekstressurser og leveransekontekst:** versjonerte gjenbrukbare
  standardtekster, systembeskrivelse, dynamiske felt og regelstyrte forslag
  som bekreftes per rapport. Registrer produksjons-/HIST-base, migrering,
  relaterte Noark-/SIARD-uttrekk, dokumentversjoner og kildereferanser;
  rapportbrev kan bruke egne avtale-, pakke-, journal- og mottaksfelt.
  Ingen automatisk identitetskobling, sammenslåing av tellinger eller vedtak.
- **Kontekstbasert innsyn:** dobbeltklikk hovedtall og funn for å navigere
  til faktiske arkivobjekter, metadata, standardverdier, XML, dokumenter
  og teknisk evidens. Søk i XML på element, verdi, M-ID og system-ID,
  med sidevis treff og eksakt node også i minifisert XML.
  Kontekstanalyse grupperer eksakt koblede funn etter registrerte roller,
  administrativ enhet, status, avskrivning, arkivdel, klasse og år.
  Valgt delgruppe kan gis felles faglig merknad.
- **Uavhengige arbeidsflater:** trinn 5 og 6 kan brukes på ulike skjermer;
  depotkladd i separat vindu, eierrelative dialoger, fast topp og bunn i
  faglig gjennomgang, innholdstilpassede kolonner og justerbare paneler.
  Eksakt jobb/Work/revisjon beholdes under arbeid.
- **Lokal brukeridentitet og Work:** samlet per-bruker datarot med
  migrering av kjente eldre mapper, obligatorisk lokal profil og
  gjenbrukbar system-/depotprofil. Verifisert stasjonsvalg kan huskes
  per jobbliste; lesende tilgangskontroll og eksplisitt, avgrenset
  Windows-reparasjon med backup og etterkontroll.
- **Stabilitet:** robuste rapportstaging- og oppryddingsrutiner,
  sporbar tilgangsdiagnose, filnavnlinje ved dokumentindeksering,
  forbedret vindusgeometri og bevaring av eldre evidens.

Se [CHANGELOG](../CHANGELOG.md) for utviklingshistorikken og
[versjonshistorikken](RELEASES.md) for tidligere releaser.

## Kompatibilitet og videre arbeid

Overgangen fra a35 til sluttversjon endrer versjonsidentitet og
dokumentasjon, ikke kontrollregler, faglig vurderingsmodell eller
Source/Work-kontrakt. Gyldige jobblister, Work, lagrede kontroller,
indekser og historikk beholdes. Ingen automatisk ny kjøring, migrering
eller endring av originalmateriale bare fordi alpha-suffikset fjernes.

Teknisk fullføring betyr ikke depotgodkjenning. Rapporten kan vise
lagrede motstridende vurderinger med tydelig varsel, ikke et nytt vedtak.
Rolle- og kontekstanalyse er beskrivende, ikke en tilordning av skyld;
usikre koblinger forblir uavklarte. Gruppeanalysen avgrenses til 1000
kildeposter og ny samlet merknad til 100 eksplisitt egnede poster per
handling. M-ID-søk i versjonert XSD er ikke i seg selv dokumentasjon av
normativ kravdekning. Rapportbygging med reelle data og videre
R-moduler, svært store XML-filer og eventuelle flerbrukerbehov følges i
[roadmap](TODO-ROADMAP.md), [backlog](plans/DWM-BACKLOG-CONSOLIDATED.md)
og [GUI-ToDo](plans/GUI-TODO.md).

## Verifikasjon før publisering

Siste pushede alpha-test, 2026-12-23: 6700 kjørt, 6549 bestått,
151 hoppet over, 0 feil. Se [testresultat a35](test-results/v0.3.2-a35.md).
Dette er ikke et sluttversjonstestresultat.

Ferdig release må ha `0.3.2` i både `version.py` og `pyproject.toml`.
Kjør `py tools/release_gate.py`, `py tools/release_prepare.py --check`,
`py tools/docs_layout.py --check` og full `test.bat` med sluttversjonen.
Testresultatet genereres i `docs/test-results/v0.3.2.md`.
Praktisk Windows-akseptanse på eksisterende Work, to skjermer, individuelle
og gruppevise vurderinger, XML-kontekst, faktisk rapport i valgte formater
og produksjons-/HIST-/SIARD-leveranser må fortsatt dokumenteres der den
ikke er verifisert. Publisering og tag utføres av releaseansvarlig.
