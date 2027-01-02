# Logging, testresultater, vurdering og PREMIS

Dette dokumentet beskriver kontrakten mellom teknisk logging, jobb-/kjøringshistorikk,
rå testresultater, senere faglig vurdering, autoritative resultater og PREMIS-proveniens.

Målet er å bevare komplett sporbarhet uten at tekniske feil, brukerfeil eller feil i selve
testapparatet automatisk blir stående som påstander om arkivmaterialet.

## 1. Grunnprinsipp

Et registrert testresultat er en historisk observasjon fra en bestemt testdefinisjon og
kjøring. Det er **ikke automatisk en endelig faglig konklusjon** om uttrekket.

Systemet skal derfor skille mellom minst disse nivåene:

```text
teknisk hendelse / applikasjonslogg
              |
              v
jobb-/kjøringshistorikk
              |
              v
rått testresultat
              |
              v
vurdering / disposition
              |
              v
autoritativt resultatsett
              |
              +--> kontroll-/godkjenningsrapport
              +--> hovedrapport og vedlegg
              +--> senere database/API
              +--> PREMIS når eksplisitt provenienspolicy tilsier det
```

Dette skillet skal gjelde både native tester i Workflow Manager og senere adaptere mot
andre testverktøy.

## 2. Teknisk logg

Teknisk/applikasjonslogg kan være den rikeste og mest detaljerte historikken. Den kan
inneholde blant annet:

- ugyldig konfigurasjon
- feil mappevalg
- preflight-feil
- parser-/programfeil
- warnings
- retry og avbrutte forsøk
- diagnostisk informasjon

Slike hendelser skal ikke slettes bare fordi en senere kjøring lykkes. De er nyttige for
feilsøking og revisjon av selve arbeidsprosessen.

Teknisk logg er samtidig **ikke** en kilde som ukritisk skal kopieres til PREMIS eller
sluttrapporter.

## 3. Jobb- og kjøringshistorikk

Jobbhistorikken beskriver hva som faktisk ble forsøkt og utført i en bestemt jobb.
Den skal kunne skille mellom:

- konfigurasjon/preflight før en operasjon faktisk starter
- faktisk startet operasjon
- operasjon fullført med resultat
- operasjon feilet
- kontrollert ny kjøring eller retest

En ugyldig `source_extraction` som stoppes før relevant behandling av materialet er for
eksempel en reell teknisk/jobb-hendelse, men ikke nødvendigvis en hendelse på
arkivobjektet.

## 4. Rå testresultater skal bevares

Et rått testresultat skal representere hva en bestemt test faktisk rapporterte på et
gitt tidspunkt. Resultatet skal ikke omskrives i ettertid for å passe en senere
konklusjon.

For sporbarhet bør resultatet etter hvert kunne knyttes til blant annet:

- stabil test-ID
- versjon av testdefinisjonen
- kjørings-/resultat-ID
- tidspunkt
- hvilket uttrekk/objekt og scope som ble testet
- PASS/FAIL/annen teststatus
- strukturerte funn/avvik

Detaljert skjema for dette låses ikke i a17 steg 1.

## 5. Feil i testen må kunne underkjenne et tidligere funn

Et FAIL-resultat kan senere vise seg å være en falsk feil, for eksempel fordi XPath,
regelverkstolkning eller implementasjon i testen var feil. Da skal systemet støtte en
kjede som denne:

```text
Test N5-X v1
  -> FAIL
  -> testfeil identifisert
  -> resultat vurdert som feil i testapparatet
  -> testdefinisjon korrigert til v2
  -> retest
  -> PASS
  -> autoritativ konklusjon: ingen feil på dette punktet
```

Det første FAIL-resultatet skal fortsatt kunne finnes i teknisk/testhistorikk. Det skal
derimot ikke uten videre inngå som et gyldig avvik i endelig godkjenning, rapport eller
PREMIS.

Dette er et sentralt skille mellom **historisk sannhet om hva testen rapporterte** og
**faglig sannhet som senere er vurdert som gjeldende for uttrekket**.

## 6. Vurdering/disposition er et eget lag

Et rått resultat skal kunne få en senere vurdering uten at råresultatet endres.
Aktuelle begreper som foreløpig brukes i modellen er:

- `pending` – ikke ferdig vurdert
- `accepted` – resultatet godtas som gyldig grunnlag
- `rejected_test_defect` – resultatet underkjennes fordi testen/testdefinisjonen var feil
- `superseded` – resultatet er erstattet av nyere relevant resultat
- `requires_review` – krever manuell/faglig vurdering
- `confirmed_finding` – funnet er bekreftet som faglig gyldig

Navnene er interne a17-begreper og kan justeres før offentlig format låses. Det viktige
er selve skillet mellom råresultat og senere vurdering.

Vurderinger skal etter hvert være sporbare med begrunnelse, tidspunkt og aktør. En
manuell overstyring skal ikke være stille eller overskrive den opprinnelige historikken.

## 7. Autoritativt resultatsett

Sluttrapporter, godkjenningsgrunnlag og andre endelige fremstillinger skal bygges fra et
**autoritativt resultatsett**, ikke direkte fra alle historiske testkjøringer.

Det autoritative resultatsettet er den gjeldende faglige tolkningen etter at relevante
råresultater og vurderinger er tatt hensyn til.

Dette gjør det mulig å:

- bevare feilaktige tidligere testresultater for sporbarhet
- rette feil i testapparatet uten å forurense sluttrapporten
- markere reelle funn som bekreftet
- la enkelte funn stå til manuell vurdering
- erstatte eldre resultater med retest uten å slette historikken

## 8. PREMIS er en kontrollert projeksjon

PREMIS skal ikke brukes som database for all test- og saksbehandlingshistorikk.
Workflow Manager skal kunne bevare en rikere intern historikk enn den som uttrykkes i
PREMIS.

PREMIS-hendelser skal senere genereres gjennom eksplisitt provenienspolicy basert på
semantisk relevante hendelser og autoritative resultater.

Følgende skal derfor **ikke automatisk** bli PREMIS-hendelser om arkivobjektet:

- feil mappevalg som stoppes før behandling
- ugyldig konfigurasjon
- preflight-feil
- program-/GUI-feil
- et test-FAIL som senere underkjennes som feil i testapparatet

En faktisk utført bevarings-, validerings-, migrerings-, slettings- eller pakkingshendelse
kan være relevant for PREMIS, men avgjørelsen skal ligge i eksplisitte regler og ikke i
at logglinjen hadde status OK eller FEIL.

## 9. Rapporter og U1/U2-retningen

Noark 5-analysegrunnlaget og U1/U2-lignende rapportering skal følge samme prinsipp:

- test-/analysemotor produserer strukturerte råresultater
- vurderingslaget bestemmer hvilke resultater som er gjeldende
- rapportlaget presenterer autoritative resultater for hele uttrekket og per arkivdel
- historiske/underkjente resultater kan vises i revisjons-/teknisk sammenheng ved behov,
  men skal ikke blandes inn som aktive avvik

Dermed kan testapparatet forbedres over tid uten at tidligere testfeil blir stående som
feil ved selve uttrekket.

## 10. a17 steg 1 – avgrensning

Dette første steget gjør bare følgende:

1. dokumenterer kontrakten over
2. introduserer en liten GUI-uavhengig modell for klassifisering av råresultat og vurdering
3. legger til regresjonstester for kontrakten
4. endrer **ikke** eksisterende PREMIS XML-format
5. endrer **ikke** hvilke eksisterende runtime-hendelser som faktisk skrives til PREMIS
6. introduserer **ikke** automatisk faglig beslutningslogikk

Neste steg kan koble klassifiseringen til runtime og innføre eksplisitte regler for hvilke
hendelser som er PREMIS-kandidater og hvordan testresultater går fra rått til vurdert og
autoritativt resultat.

## a17 steg 2 – eksplisitt proveniensport

Før en kjørt operasjon kan sendes til PREMIS-laget innføres en separat
klassifisering av hendelsens rolle. Klassifiseringen er ikke det samme som
resultatvurderingen over:

- `technical_only`: teknisk/applikasjonsmessig hendelse; skal ikke til PREMIS.
- `job_history`: relevant for jobb-/kjøringshistorikken; skal ikke i seg selv til PREMIS.
- `provenance_candidate`: hendelsen kan vurderes av PREMIS-policyen.

`provenance_candidate` betyr uttrykkelig **kandidat**, ikke automatisk PREMIS.
Eksisterende `premis_should_record()` gjelder fortsatt som neste kontroll. Senere
regler kan i tillegg kreve faglig vurdering eller autoritativt resultat før en
validerings-/analysehendelse blir del av endelig proveniens.

Preflight skjer før operasjonen kjøres og skal ikke skape PREMIS-hendelse. En
feil mappe, ugyldig konfigurasjon eller annen preflight-feil kan derfor beholdes
i teknisk logg og relevant jobbhistorikk uten å beskrives som mislykket
bevaringsbehandling av arkivobjektet.

Steg 2 migrerer konservativt: eksisterende operasjoner som ennå ikke har fått
eksplisitt klassifisering beholder dagens PREMIS-adferd. Når en operasjon får en
eksplisitt klassifisering, brukes den nye porten. Ukjente eksplisitte verdier
avvises (fail closed). Dette lar oss klassifisere operasjonene én for én uten å
endre alle eksisterende arbeidsflyter samtidig.

## a17 steg 3 – append-only vurderingslogg

For å støtte feil i eget testapparat uten å omskrive historikken innføres en liten intern vurderingslogg (`ResultReviewLedger`). Den lagrer vurderingshendelser append-only som JSONL.

Prinsippene er:

- Rått testresultat endres ikke når vurderingen endres.
- En ny vurdering legges til som en ny hendelse.
- Siste vurdering per `result_id` brukes når et nåværende autoritativt resultatsett avledes.
- `rejected_test_defect` og `superseded` blir liggende i historikken, men bidrar ikke til det autoritative resultatsettet.
- `accepted` og `confirmed_finding` kan bidra til det autoritative resultatsettet.
- Vurderingsloggen er **ikke PREMIS**, og den skriver ikke til PREMIS automatisk.
- JSONL-formatet er foreløpig en intern a17-kontrakt (`schema_version: 1`) og skal ikke behandles som et offentlig, stabilt utvekslingsformat ennå.

Eksempel på falsk feil beholdes dermed som en sporbar kjede:

`rå FAIL → rejected_test_defect → korrigert test → nytt råresultat → accepted`

Den første FAIL-en slettes ikke, men den inngår heller ikke i gjeldende autoritative konklusjon om uttrekket.

## a17 steg 4 – stabile råresultater og `result_id`

Faktiske test- og analyseoperasjoner kan nå eksplisitt velge append-only lagring av råresultatet. Dette er fortsatt et internt Workflow Manager-lag og **ikke PREMIS**.

Første operasjoner som kobles til ordningen er:

- `validate_xml_schema`
- `analyse_noark5_core`

Hver faktisk kjøring får en ny unik `result_id`. En ny kjøring av samme test overskriver derfor ikke beviset på hva den tidligere kjøringen faktisk observerte. Det eksisterende menneske-/maskinlesbare resultatet i operasjonens normale resultatmappe beholdes som før; i tillegg lagres en append-only råresultatkonvolutt under:

```text
<work_operations>/wf/results/raw-results.jsonl
```

Det er bevisst ingen fallback til Source. Dersom `work_operations` ikke er definert, skal dette laget ikke skrive noe ved siden av kilden.

Råresultatet inneholder blant annet:

- `result_id`
- tidspunkt
- operasjon-ID
- test-/definisjons-ID
- definisjonsversjon
- PASS/FAIL slik operasjonen faktisk returnerte
- melding og strukturert `data`
- kildeidentifikasjon
- eventuell jobb-ID dersom den finnes i kjørekonteksten

Operasjonens vanlige `OperationResult.data` får i tillegg en `_result_ref` som peker på samme `result_id`, test-ID og råresultatlager. Dermed kan senere vurdering, rapportering og godkjenning referere eksplisitt til den konkrete kjøringen i stedet for bare til et filnavn som kan være overskrevet av en senere kjøring.

### Forholdet til falske FAIL

Dette steget gjør det mulig å bevare følgende kjede uten å forveksle observasjon og konklusjon:

```text
result_id A: test v1 -> FAIL
    -> vurdering: rejected_test_defect / superseded
result_id B: korrigert test v2 -> PASS
    -> vurdering: accepted
```

`result_id A` slettes eller omskrives ikke. Den kan fortsatt forklare utviklings- og kvalitetshistorikken, men vurderingslaget kan ekskludere den fra det autoritative resultatsettet. `result_id B` er en ny selvstendig observasjon.

### Konservativ migrering

Råresultatlagring er opt-in per operasjon med `raw_result_record = True`. Vi gjør derfor ikke alle eksisterende operasjonsresultater til testresultater automatisk. Nye test-/analyseoperasjoner bør ta stilling eksplisitt til om de produserer et vurderbart råresultat.

Dette steget endrer ikke PREMIS XML, og et lagret råresultat får ingen PREMIS-hendelse bare fordi det eksisterer.

## a17 steg 5 – praktisk, read-only innsyn i råresultater

Råresultatkjeden gjøres nå synlig i GUI uten å introdusere vurderingshandlinger eller
endre PREMIS. Hovedvinduet får en sekundær `Resultater`-handling for aktiv jobb.
Dialogen viser append-only råresultater fra jobbens eksplisitte område:

```text
<work_operations>/wf/results/raw-results.jsonl
```

Visningen viser tidspunkt, PASS/FAIL slik testen faktisk returnerte, test-/definisjons-ID,
`result_id` og operasjon. Den er med hensikt **read-only** i dette steget.

Viktige kontrakter:

- Resultatdialogen viser observasjoner, ikke endelig faglig vurdering.
- PASS/FAIL i dialogen skal derfor ikke forstås som autoritativ godkjenning eller avvik.
- Resultater filtreres til aktiv `JOB-xxx` når `job_id` finnes i råresultatet.
- Tidlige a17-resultater uten `job_id` kan bare vises via en konservativ fallback når
  `source_root` matcher aktiv jobbs konkrete uttrekksrot.
- Det finnes ingen fallback til Source dersom `work_operations` mangler.
- Dialogen skriver ikke til vurderingsloggen og skriver ikke PREMIS.
- Flere raske åpninger skal fokusere eksisterende dialog i stedet for å opprette flere.

Dette gir praktisk verifikasjon av kjeden `testkjøring -> result_id -> råresultatlager`
før vi senere introduserer eksplisitte brukerhandlinger for vurdering/disposition.


## Applogg og indekskvitteringer v0.3.0-a34 – 2026-12-13

Direkte Applogg i Vis/hovedverktøylinje og indeksdialoger viser lokale
klienthendelser fra eksisterende ContextJournal/run_requests. Ved åpning
leses ikke jobbliste, Source eller Work; eksplisitt eksport beholder
beskyttelse mot skriving i disse røttene. Indeksinngang setter filter
INDEX_RECEIPTS; ett forsøks-ID (run-ID) korrelerer alle hendelser fra
klikk til utfall. Loggen viser fase, sperrer, prosessoppstart, første
lesersignal, feilkategori og validerte tekniske feildetaljer. Manglende
loggskriving vises i brukerresponsen. Ingen automatisk oversending,
ny arkivevidens, rå traceback eller dokumentinnhold. Applogg er lokal
diagnostikk, ikke den allowlistede delbare kvitteringseksporten. Native
Windows-akseptanse gjenstår.

## Lokal teknisk feildiagnostikk (v0.3.0-a35)

ContextJournal får et valgfritt, avgrenset technical-felt (maks 256 KiB).
Forsøk har monotone fase-/totaltider, versjoner, prosess/tråd og
arbeiderens siste aktivitet, med samme sesjons-, jobb- og forsøks-ID.
Stack og årsakskjede fanges der exception oppstår, uten locals og
kildelinjetekst; fil, funksjon og linjenummer beholdes. For TypeError
i kontrollert GUI-dialogoppstart beholdes lokal melding (maks 8192 tegn).
Ved Work-/prosessfeil eller generelle ubehandlede unntak beholdes
tekniske typer/koder og stack, ikke vilkårlige meldinger som kan inneholde
arkivverdier. Grense 16 årsaker og 256 stackrammer per årsak; større
data markeres som avkortet. Stack i leser-IPC brukes kun lokalt.

Detaljer kan åpnes og kopieres etter forhåndsvisning. Lokal standardeksport
rekonstruerer faste tekniske felt og konsistente pseudonymer; verken rå
exception, fritekst, absolutte stier, navn, jobbliste eller rå ID kopieres.
Ved eksplisitt råeksport av lokal diagnostikk eksporteres kun valgt,
forhåndsvist hendelse, ikke hele segmentet. Andre Work-kontekstrader
beholder eksisterende eksportkontrakt og kan inneholde interne opplysninger.
Bruker kontrollerer eksport før deling. Per-sesjon segmentretensjon beholdes;
global retensjon og tilgangsstyring på tvers av klienter er fortsatt åpent.
Ingen automatisk sending eller skriving til Source.

## Kontekstlogg v0.3.0-a18 – 2026-12-12

Kontekstlogg i hovedvinduet er en ikke-modal, skrivebeskyttet lesemodell,
ikke et nytt faglig resultatregister. Velg hele jobblisten, eksakt jobb,
eller eksplisitt lokal klientdiagnostikk. Søk i sammendrag, filtrer på kilde,
eksakt kjørings-ID og operasjons-ID. Historikken er begrenset til de nyeste
500 postene; råloggene beholdes separat. Fristilt vindu låses til jobblistens
identiteter og må åpnes på nytt ved bytte. Dato vises lokalt; UTC beholdes i
eksport, og ukjent gammel tidssone merkes.

| Kilde | Identitet/rolle |
| --- | --- |
| Work run_logs | Jobb-UID + run-ID. Eldre metadata uten UID vises som eldre Work-logg, ikke ny identifikasjon. |
| Work operasjonshistorikk | Jobb-UID + run-ID + operation-ID + event-ID. Deljobbstatus er teknisk historikk, ikke nytt kontrollpunkt. |
| PUID ledger og copy_attempts | Samme output registreres én gang. Jobb-UID + register-SHA; kopilogg, manifest og feilliste åpnes bare ved samsvarende sammendrag. |
| Lokal run_requests.jsonl | Eksisterende kjøresporing før Work; nye poster har event-ID og jobb-UID der tilgjengelig. Eldre uten UID vises ikke som en bestemt jobb. |
| Lokal context-*.jsonl | Egen sesjon/event-ID, konkret feil, sentrale API-endringer, pre-Work-hendelse; ikke duplikat av full Work-kjørelogg. |

Rålogg som åpnes fra en deljobb kan gjelde hele kjøringen, og er merket
som det. Lagret «running» er ikke bekreftet aktiv kjøring uten samsvarende aktiv writer og UID. Feiltelleren på
Kontekstlogg er siden klientøkten startet, ikke antall arkivfeil; ordinære Qt/
DPI-meldinger fanges ikke. PREMIS er fortsatt separat proveniens.

Nye klientsegmenter lagres under brukers IKAMR/DataWorkflowManager/diagnostics fra a13
(Windows LOCALAPPDATA; ellers brukerens lokale datarot). Standard: 2 MiB og
8 segmenter per sesjon, justerbart via konfigurasjonsfeltene
context_log_segment_mib (1–16) og context_log_segments_per_session (2–32).
Eksisterende run_requests beholdes. Det slettes ikke logger fra andre
sesjoner/klienter automatisk. Ny visning leser inntil 8 nyeste klientsegmenter
og en begrenset hale av kjøresporingen; åpne lokal loggmappe for eldre filer.
Endelig felles retensjon/tilgangsstyring, Setup-felter og kuratering for AIP
er fortsatt egne arbeidsoppgaver. Meldinger kan inneholde interne stier,
men fullstendige dokumentdata og exception-tracebacks kopieres ikke inn i
klientloggen. Bruker må eksplisitt velge eksport; ny unik mappe utenfor
kjente Source-, Work- og arkivrøtter. Valgfri rålogg er hele valgte detaljfil,
ikke fritekstfiltrerte linjer. Ingen endring av kildeevidens.

PUID-kopihistorikk: nytt forsøk av gjenværende feil krever samme Work-UID,
Siegfried-run-ID, register-SHA, opprinnelige PUID-er, arkivdel og struktur.
Eksisterende kopimotor kontrollerer rapport, inventar, feilliste-SHA og hver
fil. Ny unik eksportmappe, ikke overskriving av tidligere resultat.
Historisk retry for supplerte formater avventer full historisk
klassifiseringsbinding; umiddelbar retry i resultatdialog beholdes.

Jobbliste: unik midlertidig søskenfil, flush/fsync, kontroll for endring under
forberedelse, atomisk replace på samme filsystem. Et prosesskrasj kan etterlate
en kandidat; Recovery-knapp leser gyldige kandidater og oppretter bare en
separat, unikt navngitt .n5jobs-kopi. Eksisterende jobbliste/Work endres ikke
av recovery. Work-manifestets identitetskontroller gjelder fortsatt. Dette
er ikke en distribuert lås eller garanti mot alle SMB-strømbrudd; parallell
lagring på tvers av klienter og bred publiserings-/recovery-matrise retestes.

### Atomisk publisering ved midlertidig Windows-lås

Kjøreloggmetadata, lokal rapportcache, jobbliste og lagringsrotmanifest bruker
samme avgrensede retry ved WinError 5, 32 eller 33: seks nye forsøk
med økende pauser (maksimalt 2,55 s samlet venting). Kun selve
fil-/mappebyttet gjentas, ikke jobbkjøringen eller rapportkopieringen.
Ingen sletting av eksisterende mål eller ikke-atomisk kopifallback.
Ny rapportcache nekter eksisterende mål; ved vedvarende feil
propageres unntaket, og tidligere publisert metadata forblir intakt.
Dette er ikke en garanti mot varige tilgangsfeil eller en distribuert
lås. Regresjonstester simulerer både midlertidige og varige låser.

Integrasjonstester med ekte filsystem beholder backoff også etter
injiserte feil. De krever minst de to simulerte avslagene,
vellykket publisering innen retry-grensen og korrekt resultat,
ikke eksakt tre forsøk. Syntetiske Work-/Source-flyttinger i
jobbkoblings- og rotomkoblingstester bruker samme avgrensede rename-retry.
Varige feil feiler fortsatt testen; ingen skip eller økt retry-grense.

Jobbliste og storage-roots.json: kontroller målfilens revisjon før hvert
publiseringsforsøk, også etter venting. Endret mål stopper lagringen i
stedet for å overskrive en annen klients endringer. Bare den ferdigskrevne
midlertidige filen brukes på nytt; ingen ny rotomkobling utføres.
Revisjonskontrollen er ikke en distribuert lås: en samtidig endring mellom
siste kontroll og filbyttet kan fortsatt forekomme. Tidligere utførte
Work-oppdateringer rulles ikke automatisk tilbake ved feil i manifestet.

Ved simulering av låst manifest kontrollerer testen filnavn og identiteten
til den eksisterende foreldremappen, ikke rå stitekst. Målfilen trenger ikke
finnes. To skrivemåter for samme mappe brukes i både retry- og konflikttesten
slik at et uteblitt simulert avslag oppdages også uten Windows-kortstier.

Evidensoversiktens CSV-, HTML- og JSON-eksport bruker samme avgrensede
retry ved eksplisitt bekreftet overskriving. Målsti og beskyttede
Source-/Work-/AIP-områder kontrolleres før hvert forsøk. Uten
overskrivingsbekreftelse beholdes eksklusiv filopprettelse. Ved varig
lås forblir eksisterende eksportfil intakt, og feilen rapporteres.

Siegfried: eldre katalogpublisering og felles atomisk kontrollfilskriving
bruker samme avgrensede retry uten å gjenta skanning. Endelig omdøping
kontrollerer avbrudd og konkurrerende mål før hvert forsøk; ved varig
lås beholdes verifisert kontrollpunkt. Eksisterende nyere verifisert
Siegfried-publiseringskontrakt er uendret. Depotkommentarer publiseres
atomisk med ny kontroll av rapporthash og kommentarregisterets revisjon
før hvert forsøk. Ved konflikt eller varig feil beholdes eksisterende
register, uten ny kommentar-ID eller overskriving. Revisjonskontrollen
er ikke en distribuert lås.

## Lokal avslutningsdiagnostikk (v0.3.1-a7-r02)

Qt-klienten registrerer Python-unntak (inklusive tråd- og unraisable-hook),
relevante Qt-advarsler/kritiske feil og returkode under lukking, aboutToQuit
og etter event-loopens retur. Avbrutt lukking nullstiller lukketilstanden.
Brukerens eksisterende Applogg er autoritativ lokal visning; operasjonsfilter
`APP_SHUTDOWN`. Loggfilene ligger i den lokale DWM-diagnostikkmappen, ikke
Source, Work, jobblisten eller PREMIS. Rå unntakstekst/Qt-tekst blir ikke lagret
i disse hendelsene; teknisk type, stakk, kjent Qt-kategori og fase beholdes.
Normal avslutning registreres uten varsel.

Neste Qt-oppstart viser ikke-kvitterte advarsler/feil fra tidligere økter i
den avgrensede lokale historikken. Kvittering lagres klientlokalt med
hendelses-ID; den sletter ikke logg eller endrer faglige statuskoder.
Senere lar varselet vises på nytt. Åpne Applogg kvitterer og åpner detaljene.
Lesingen følger Apploggs eksisterende historikkgrense; ikke en ubegrenset
krasjrapport. Prosessdrap, native krasj før hooken eller direkte stderr
utenom hookene er ikke garantert fanget; bruk start-debug.bat ved behov.
Praktisk akseptanse: normal lukking uten oppstartsvarsel, avbrutt lukking,
feil under Qt-opprydding og gjenåpning med kvittering. Windows/native Qt
gjenstår.

### Visning og Qt-livssyklus (a7-r04)

Oppstartsvarselet har et skalerbart detaljfelt med vertikale og horisontale
rullefelt. Applogg bruker vertikal splitter med automatisk plassfordeling
for kort/lang hendelsesliste, lagret manuell plassfordeling og eksplisitt
Tilpass visning. Innstillingene endrer ikke logg eller kvitteringer.
Ved faktisk aboutToQuit kobles presentasjonsfiltrene for font, meny,
vindusplassering og splittergrep fra, eide timere stoppes og Qt-objekters
gyldighet kontrolleres. Dobbeltregistrering av filtre er fjernet.
Unntakshookene beholdes under etterfølgende opprydding. Gammel feil-
historikk slettes ikke. Native regresjonstester dekker lukking, avbrutt
lukking, detaljrulling og splitter; praktisk Windows-akseptanse gjenstår.


## Livsløpslogging fra mottak til bevaring – videre kontrakt (v0.3.3)

DWM sin gode inkludering av rapporter og logger i DIAS er ikke en
påstand om at logginnholdet er komplett. Behold fungerende pakkeprosess.
To logiske nivå: teknisk detaljlogg og varig depot-/operasjonslogg.
TXT og JSON/JSONL skal være representasjoner, ikke uavhengige
autoritative historikker. Native filspesifikke logger, CSV,
overføringsmanifest og rapporter beholdes som refererbar evidens.

Mottak (ingest.events.jsonl/depot-log.txt), verifisert transfer
(planlogg, manifest, kopilogg og sammendrag), Work, rå test,
faglig vurdering, rapport, pakke, EPP-resultat har delvis parallelle
loggløp. Samordning er åpen; skill faktisk utført fra eksternt
rapportert (AV, utpakking, mv.), ikke utført og teknisk loggstatus.
Hendelses-ID, uttrekks-ID/Job-UID, run/operation/attempt, objekt,
kilde/mål, aktør, tidsstempel og faktisk programvareversjon beholdes
ved projeksjon og speiling. Idempotent sentral import senere;
ingen krav om nett for lokal historikk.

TextRunLogSink er i hovedsak kjørings-/jobboversikt, ikke alle
operasjonshendelser. Speiling til Work kan inneholde flere jobber,
lokale stier og personopplysninger. Aldri automatisk pakke felles
flerjobblogg uten uttrekksavgrenset bevaringsutvalg. a2 gir eksplisitt
valg, **ikke** automatisk innholdsavgrensning eller godkjenning.
Bevaringsutvalg for én arkivversjon bør få manifest og kilde-ID;
teknisk diagnostikk skal ikke ukritisk gå til sentral base/depot.
Utfør negativ flerjobb-/flerkommunetest med syntetiske markører.

Eldre PREMIS-generator har Noark-spesifikk type, gammelt
programnavn, sekvens-ID og begrenset objektfixity; regenerering
kan koble historisk hendelse til nyere agent. Mål: formatagnostisk
PREMIS, kanonisk event-ID, faktisk aktør/versjon, objektfixity
og relasjoner. Behold original eksternt behandlings-PREMIS,
skill fra pakkens PREMIS og EPP-koder. Egen pakkehendelse med
pakke-ID, arkivversjon, profil, utvalg og verifikasjonsresultat
skal registreres varig utenfor forseglet TAR; EPP-ingest kun
etter faktisk kvittering. Generisk loggsamordning og PREMIS-
oppgradering er backlog, ikke levert i a2.


### a3 – eksplisitt eksisterende livsløpsevidens til DIAS

Importen er et bevaringsutvalg, ikke en ny hendelseskilde. Bruker velger
mottaksrot eller uttrekkets repository_operations-snapshot; kun navngitt
`ingest.events.jsonl` og tilhørende `depot-log.txt` tilbys direkte.
En ledger må ha entydig mottaks-ID, unike event-ID-er og høyst ett
registrert uttrekk. Omfangskontroll er ikke bevis på at alle vedlagte
filer gjelder dette uttrekket, eller at en mottaksoperasjon er utført.
Bekreft kilde og omfang manuelt. Mottaksmappeopprettelse er ikke fysisk
mottak; ekstern antivirusopplysning er ikke DWM-verifisert AV-resultat.
Manglende logg registreres som manglende grunnlag i valgt mappe, ikke
som utført/ikke utført operasjon.

Fra valgt Work/custom_work/transfers, transferrot eller forsøk velges
eksisterende sammendrag og kopilogg med attempt/transfer-ID; eventuelle
native PREMIS/loggfiler, og manifest fra forsøksforelder dersom dets
SHA-256 stemmer med sammendraget. Eksisterende plan.json og planlogg
foreslås når planens ID/manifestavtrykk samsvarer. Identiske
manifestvalg gjenbrukes.
Ingen import av felles Work/wf/logs gjennom dette automatforslaget;
a2s eksplisitte jobbvalg og manuell filimport beholdes med omfangsvarsel.
Ingen fil velges automatisk. Bekreftet kildesnapshot kontrolleres igjen
ved utvalg og pakking, originaler forblir urørt. Loggene inngår i det
vanlige METS/PREMIS-filinventaret, men hendelsene projiseres ikke
automatisk til pakke-PREMIS. Event-ID-er, rå utfall og lagret tekst
beholdes byteidentiske; ingen reattestering eller historikkreparasjon.

Avgrenset automatlesing (32 MiB for mottaksledger/sammendrag); store
logger må velges etter særskilt omfangskontroll. Respons ved store
mappeskann/manifest i native GUI må testes. DWM har fortsatt ikke en
komplett felles to-nivå TXT/JSON(L)-livsløpslogg, forlik mellom
mottaks- og uttrekkssnapshot, sikker uttrekksbinding for alle
historiske filer, sentral databaseadapter eller varig pakke-/EPP-
kvitteringsregister. Disse er separate neste inkrementer.
