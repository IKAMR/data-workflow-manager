# Noark 5: kanonisk resultatmodell i Work

## v0.1.15-a1: implementert første kontrakt

`noark5_workflow.analysis.canonical_results` kan materialisere en **lokal, kildesporbar resultatprojeksjon** fra eksplisitt valgte DWM-masterindekser, råresultatlogg og/eller ekstern resultatbank i **samme jobb-Work**. Ingen kildefiler flyttes, normaliseres i stedet for originalene eller oppdateres. Dette er et første maskinlesbart datagrunnlag, ikke ferdig rapportmotor, samlet kvalitetsstatus eller depotgodkjenning.

**Bevart rollefordeling:** Individuelle ordinære DWM-tester er master for egne verdier. `master-results.json` er fremdeles en indeks. DWM-råresultater har egen, historisk append-only-logg. Arkade 5 og KDRS Query er *ekstern evidens* og får ikke intern masterrolle. Faglige vurderinger ligger fortsatt i separat Work-ledger.

### Støttede input

- Eksisterende autoritativ DWM-jobb i valgt Work: `job.json` (`job_uid`).
- En eller flere eksplisitt angitte `master-results.json` fra ordinær individuell Noark 5-testkjøring, med referanser til de individuelle JSON-resultatene.
- Valgfri `wf/results/raw-results.jsonl`, eksplisitt valgt.
- Valgfri versjon 2 `result-bank.json`, eksplisitt valgt, med Arkade 5/KDRS Query-ressurser.

Det gjøres **ikke** rekursiv scanning, ingen automatisk inkludering av eldre resultater, og ingen import fra eksterne mapper. Alle input må være under valgt Work. Manglende input betyr *ukjent / ikke representert*, ikke null og ikke godkjent.

### Lagret resultat

`<valgt jobb-Work>/noark5_evidence/canonical-results.json`

Resultatfilen har `schema_version: "1.0"` og `model_id: "noark5.canonical-results.v1"`. JSON Schema ligger i `config/noark5/canonical_results_v1.schema.json`. Hver observasjon har UUIDv5, kildekategori, test-ID, tilgjengelighet, status, eksplisitt masterrolle og evidenslokator i Work. Individuelle resultater refereres med relativ sti og SHA-256. Råresultater refereres via sin `result_id`; eksterne via `resource_id`. Normaliserte skalarverdier fra DWM-mastertester kan vises, men *kan ikke summeres statistisk uten kontroll av definisjoner og overlapp*.

`extraction.stable_id` er foreløpig **varig DWM-jobb-UUID**, ikke verifisert hash for arkivuttrekket. Arkiveier, arkivskapere, leverandør/system og Noark-versjon står `null` inntil kildebelagt uthenting implementeres. Historiske kjøringer med samme test-ID beholdes som ulike kilder, uten feilaktig summering. Metadata-ID `M300` og regler er foreløpig ikke automatisk utledet av KDRS-test-ID-er.

For hvert kall bygges et nytt komplett øyeblikksbilde av bare de eksplisitte inputene. Filen erstattes atomisk. Dette er **ikke** append-only kildelogg, og tidligere øyeblikksbilder kan arkiveres separat ved senere behov. Rå evidens og vurderingshistorikk berøres ikke.

### Kjøring (frivillig, uten GUI-endringer)

Fra repo-roten, med en eksisterende Work-jobb og en faktisk masterindeks:

```powershell
py -m noark5_workflow.analysis.canonical_results --work "I:\arkiv-noark5\1525\1525_004_E-1525-2025-0001\repository_operations\dwm2\a03" --master "noark5_tests\xpath\RUN-XXXX\master-results.json" --dry-run
```

Fjern `--dry-run` når indeksplassering og oppsummering er kontrollert. Legg eventuelt til `--raw "wf\results\raw-results.jsonl"` og `--external-bank "<relativ sti til result-bank.json>"` når filene finnes i samme Work. **`RUN-XXXX` er et eksempel som må erstattes med en reell undermappe.** DWM skriver ikke data i Source.

### Ikke ferdig i a1

Automatisk GUI-materialisering, skalerbar indeks over mange uttrekk, rapportadaptere, bevaring/godkjenning, sammenligning, aggregerte statistikker, kildebelagt uttrekksidentitet, dokumentlenker og utvidet metadata-ID-/regeltilknytning. Disse bygges videre på den lokale kontrakten etter brukerens test av a1. Ingen sentral synkronisering eller GitHub-publisering av data.


## Versjonert observasjonsprojeksjon og faglig kontrolldekning

Den opprinnelige v1-modellen og historiske Work-filer bevares. Fra v0.3.0-a21
bruker `app.control_coverage_v030_a21.build_projection` en separat,
skrivebeskyttet avledning med kontrakt
`config/noark5/control_observation_projection_v1.schema.json`.
Den leser eksplisitt valgte kilder i eksisterende kanonisk v1, kontrollerer
Work-jobbens UID, masterindeksens hash og hvert individuelt resultat mot
lagret SHA-256. Ingen automatisk migrering, ny kjøring, erstatning eller
publisering av data. Bruk eksisterende kanonisk kildevalg ved ny materialisering.
Manglende, uleselig, endret eller tvetydig evidens sperres og vises ukjent.

- `extraction`: varig Work-jobb-UID, ikke verifisert uttrekkshash.
- `sources`, `runs`: eksplisitte kilde-/kjøringsreferanser i Work.
  En historisk kjøring skal ikke summeres med en ny kjøring.
- `test_definitions`: DWM-katalog og 54-test Arkade 5-referanse med
  SHA-256; individuell lagret DWM-definisjon har forrang før dagens
  katalog. Samme katalog-ID betyr ikke samme historiske revisjon.
- `observations`: stabil radidentitet per kjøring, motor og test; separat
  test-ID, faktisk lagret metadata-ID, utførelsesstatus, kildestatus,
  måle-/resultatverdier, referansekatalog og kildebevis. Manglende måling
  er ukjent, aldri 0; viste verdier kan være avgrenset, med direkte
  åpning av faktisk individuelle resultatfil og verifisert hash.
- `evidence`: faktisk Work-relativ resultatfil og hash; direkte
  XML-/XPath-lokator bare når lagret i resultatet. Resultatets XML-navn
  og beregningsuttrykk er ikke i seg selv verifisert kilde-XML eller
  bevis for en forekomst. Storfilvisning gjenbruker eksisterende innsyn.
- `assessment`: uavhengig Work-ledger, ikke automatisk tolket. A21
  har eksplisitt tom kobling der sikker individuell binding mangler.
- `dimensions`: valgt referanseversjon (ikke detektert uttrekksversjon),
  5.0 → 4.0 → 3.1 eller valgt eldre versjon og tidligere referanser.
  Historisk sammenligning er én måling, ikke tre.

Normal DWM: `ok` med faktisk masterverdier er utført måling, ikke
normativt godkjent. Eksplisitt ikke utført / ikke relevant / avbrutt /
feilet skilles fra ukjent. Nevneren er referansekatalogens relevante
ordinære oppføringer, ikke normativt påkrevde tester. Arkade v2
normalisert rapport vises med individuelt rapportert resultat, feiltall
og kildestatus, ikke en ny verifisering. Katalograder uten rapportert
belegg er ukjente. Siegfried, Arkade PRONOM, KDRS-import og DWM-rålogg
forblir separate kilde-/kjøreobservasjoner uten antatt testutførelse.
Ingen semantisk deduplisering mellom motorer på bakgrunn av lik test-ID.
U1/U2-regresjonsreferansene blir ikke ordinære mastertester.

Avgrensning: A21-nivået teller én kjørings katalograder, ikke unike
XML-forekomster, krav, dokumenter eller faglig godkjenningsgrad.
Full individuell faglig kobling til KS/samlingsregistre, automatisk
kilderevisjon for historiske observasjoner, full relasjons-/årsfordeling
og verifisert sammenligning mellom alle motorer står fortsatt åpne.
Full Windows-akseptanse gjenstår.
