# Etterkontroll og avhengig etterbehandling

## a27 – A265/A29 verifikasjonskontrakt

A265 er planlagt etterarbeid, ikke en kontroll. Faktisk registerstatus krever eksakt A210/Siegfried-manifest/statistikk, rå og inventar SHA, jobb/rapport, XML-kildehash, registermodell, dokumentomfang og indeks-SHA samt konsistente lagrede tellinger. Ny A29 registrerer A210-SHA; kompatible eldre A29 uten feltet verifiseres mot samme valgte run/kilder. A265-resultat inkluderer A210-, Siegfried-manifest- og XML-SHA, mens historiske kjøremarkører forblir historiske. Ved manglende/ufullstendig XML-avstemming publiseres ikke et nytt valgt register. Selektiv klargjøring forutsetter eksplisitt valg; ingen lesende åpning bygger register. Frakoblet Source tillates for verifiserbar Work-lesing. Ingen historisk plan/resultat overskrives. Praktisk akseptanse og eldre kvitteringsavstemming gjenstår.


## QA-03/04 – KS- og dokumentregisterkontrakt etter a23 (planlagt)

Kodegrunnlag: a23 c4919ef8eb084d3f925ef41c10e7faddd619617a.
Faktisk klient-Work er ikke verifisert. Se
[backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md).

### To uavhengige evidensbaner

1. KS: load_session i app/validation_workspace_v030_a1.py kaller
   build_review_snapshot_v022_a3. Med canonical-results.json velges
   eldre build_snapshot i qa_decision_v021_a12.py; _external avviser
   over MAX_ISSUES=300 (rapporterte feil-/advarselsforekomster, ikke
   unike filer). Også eldre saved-Work-leser har begrenset listebane.
   Interaktiv KS kan feile før build_paged_index selv om A260s
   strømmede eksport lyktes. Gjenbruk A8/A12 og eksisterende
   strømmet kildeverifisering/eksport når kontrakten holder.
   Ingen tap, dobbelttelling, forkortet komplett-status eller
   uavgrenset minnelast.
2. A29: A265 finnes fra a10. Nye relevante planer har A265 etter
   A260 med A140/A210/A250/A260 som krav. Historisk plan migreres
   ikke ved åpning. a23 bruker Work-basert register_status ved
   PUID-åpning; nivåvis referanseprojeksjon har fortsatt generisk
   feilmelding. I klient-Work er faktisk A265-status og årsak til
   manglende register ukjent. QA-04 gjør konkrete årsaker synlige
   gjennom eksisterende statustjenester.

### Videreføringskrav

- Behold valgt jobb/Work, rapport, A210/A250/A260-revisjon og
  kilde-/manifest-/indeks-SHA. Behold A29s XML/Siegfried-binding
  og verifisering av historisk råevidens. Gjenbruk uten ny kontroll
  når verifiserbart; bygging kan kreve tilgjengelig korrekt Source.
- Eldre Work: lesende status først; tilby avbrytbar klargjøring
  med eksplisitt samtykke. Ingen automatisk endret plan, ny
  A29-bygger eller ny deljobb-ID. Eventuell nødvendig ny test
  begrunnes; ingen stille omskriving av historisk resultat.
- Uavhengig feilbehandling for KS, A29, importert Arkade og DWM.
  Historisk kjøremarkør, artefaktstatus, projeksjonsdekning,
  faglig vedtak og testutfall skal ikke blandes.
- Bevar funnnøkkel/revisjon, vurderingsledger, proveniens og
  rapportbinding. Komplett indeks før publisering; avbrudd,
  korrupte/ikke verifiserbare data gir sperre, ikke falsk OK.
- Syntetisk 299/300/301 og minst 8 160 KS-forekomster; verifisert
  total, filter, paginering, historikk, endret kilde og rapportstatus.
  A29: likt N av beskrivelser, objekter og filer, men N absolutte
  referanser; scope-korrekt kategori, feilrevisjon og verifisert null.
- Ingen reelle casestier, arkivverdier eller skjermbilder i repo.
  Målt tid/ressurser på Windows, eksisterende applogg med
  avgrenset diagnostikk. QA-03/04 er releaseblokkerende.

Dette er plan og kodeanalyse, ikke utført implementering.

## Navigasjon og gjenbruk i v0.3.1-a11

- Trinn 6: `gui_qt/professional_review_v031_a6.py` bruker
  `specialist_actions` fra `app/professional_review_v031_a6.py`.
  Dokumentobjekt → A29-referanser; Dokumentfil → eksisterende
  `Noark5ControlWorkspaceV46` inkludert MIN/MAX fra v0.3.0.
- A210-totalen i `validation_workspace_v030_a1.inventory_total_rows`
  brukes for hele uttrekket også uten å åpne A29. Kilde og SHA beholdes;
  det gis ingen arkivdelstotal ut fra hele inventaret.
- Den eksisterende A29-worker klargjør første PUID-gruppevisning og RAF
  i bakgrunn. Kun den ferske, omfangsbundne projeksjonen brukes én gang.
  SHA- og manifestkontroll ved lesing/gjenbruk opprettholdes.
- Ren retur utløser ikke ny KS-lesing; endret register invaliderer
  innholdscache/avstemmingssummer, og endret KS leses på nytt. Ingen ny
  faglig eller teknisk kontroll ved åpning.
- Neste og direkte trinn 6 bruker eksplisitt strukturinngang med
  `entry_cursor` (0. Oversikt fra a18, hele uttrekket, standardfiltre). Egen Fortsett-knapp
  i trinn 5 bruker eksisterende QSettings-posisjon med jobb-/rapport-/
  KS-indeksbinding. Ingen lagret posisjon gir samme start på 0. Oversikt.
  Ny start erstatter navigasjonsposisjonen etter innlasting, ikke KS-data.
  Avgrensede direkte innganger og oppdatering i åpen dialog beholdes.
- Akseptanse: FR-01–06 i backlog. Native Windows og faktisk svartid på
  stort Work med flere hundre tusen filer må verifiseres av prosjekteier.

## Implementert i v0.3.1-a10 (2026-12-15)

- A265 = `prepare_noark5_document_register`, etter A260 og før valgfrie
  A270/A280 i nye DWM-profiler med A130 og A140. Krav: A140, A210, A250,
  A260. Operasjonen er etterbehandling, ikke en Noark-test. Eksisterende
  A29 SQLite/manifest, PUID MIN/MAX og referansevindu gjenbrukes.
- A265 velger eksakt A250 via eksisterende A260-eksportmanifest og A210
  via A46/saved_inventory. A29 bruker valgt run-ID, SHA-256 for A210,
  manifest, statistikk, råresultat, inventar og kildeverifisert XML.
  Kildeverifisering på bygging; ved gjenbruk kontrolleres lagret
  register og lagret rågrunnlag. Lesende referanseoppslag kontrollerer
  register og A210 i Work uten å kreve tilkoblet Source. Dette er
  historisk evidens, ikke ny kontroll av fysisk innhold. Registeret lagrer
  både verifisert kanonisk Source-sti og manifestets opprinnelige stiform
  (Windows 8.3), slik at frakoblet oppslag ikke trenger Source.
- A265 kontrollerer ledig disk før bygging (konservativt anslag, ikke
  garantert sluttstørrelse). Eksisterende staging/publisering og
  avbruddslogikk beholdes. Fase/filantall og faktisk tid, ingen fiktiv ETA.
  Feil/sperre stopper A265 uten å endre tidligere fullførte testresultater.
- Trinn 4 viser historisk fullført deljobb separat fra verifisering;
  trinn 6 bruker eksisterende dialoger. Manglende A210-grunnlag
  sperrer klargjøring med forklaring. Eldre jobblister, cursor og KS
  migreres ikke. Selektiv klargjøring skjer etter eksplisitt valg.
- A265 kjøres ikke automatisk av historisk aftercare, og A270/A280
  beholdes valgfrie. Eldre eksplisitte arbeidsflyter uten A140 får
  ingen A265; historiske spesialistveier uten kanonisk A210 kan fortsatt
  bruke eldre A29-kontrakt. Ingen ny normativ kravdekning.
- Verifikasjon: `tests/test_v031_a10_document_register.py` dekker
  plan, gammel flyt, reuse-only, eksakt eldre run-ID, frakoblet Source
  ved Work-oppslag, tuklet raw, manifest, avbrudd og operasjonsresultat.
  Native Windows og representativ fersk komplett kjøring gjenstår.
  Felles statusmodell for øvrige produkter og EW-08 er fortsatt åpent.

## Historisk kontrakt fra a9 og plan for a10 (2026-12-15)

Dette avsnittet kompletterer den eksisterende etterkontrollfunksjonen
beskrevet nedenfor. [Gjeldende roadmap](../TODO-ROADMAP.md) prioriterer a10
for integrert klargjøring. [EW-backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md)
gir implementasjons- og akseptanseoppgaver; [kodekart](../CODE-MAP.md)
gir eksisterende innganger, produsenter, registre og tester.
Ingen ny automatisk plan er implementert av denne dokumentasjonen.

### Hva er allerede utviklet?

| Lag | Eksisterende funksjon | Hva er fortsatt åpent? |
| --- | --- | --- |
| Teknisk test | A140 Siegfried, A150 Arkade 5 Noark 5, A160 Arkade PRONOM, DWM XML/XPath mv. | Manglende faktisk test kan ikke rekonstrueres av etterarbeid. |
| Evidens/rapport | A200 import, A210 kanonisk evidens, A220 ekstern analyse, A230 audit, A240 visninger, A250 depotrapport, A260 KS-utkast. `ensure_a7_processing` konfigurerer nye relevante Noark-workflows. | Sikre at avledet register bindes til eksakt valgt evidens, ikke bare nyeste mappe. |
| Eksisterende aftercare (a15/a26) | Selektiv omkjøring og avhengige tidligere fullførte operasjoner; status og logger separat. | Ikke en generell migrasjon av gamle jobber. Utvid med selektiv klargjøring uten testkjøring, der det passer. |
| A29 dokumentregister | Bygg fra lagret Siegfried-inventar/råresultat og kildeverifisert XML. A6-kompatibelt SQLite-register, manifest, PUID, fil-/objektkobling, avstemming og referansedetaljer. | Etterarbeidsplan for nye jobber, samlet status for eldre Work og eksakt A210-revisjonsbinding. |
| A270/A280 | Separate valgfrie metadata-/fulltekstindekser, status, preflight, eksplisitt etterarbeid, aktivitet og kontrollpunkt. | Gjenbruk relevante mekanismer; ikke slå indeksene på automatisk. |
| Trinn 6, a9 | Eksisterende A29-dialog og PUID MIN/MAX gjenbrukes; lagrede Arkade-kontroller først, deretter separat referanseavstemming. A18 aksepterer DWM-normalisert `external_validation_report`; A21 kan strømlese store rapporter. | Full praktisk akseptanse og felles status/etterarbeid på tvers av arbeidsflater. |

A29 er historisk implementasjonsbetegnelse, ikke en registrert
workflow-operasjon A290. Ny operasjons-ID, plassering i grafen og
profilkontrakt må avklares før kodeendring. Gjenbruk eksisterende
`app/document_index_v027_a29.py` og A6-registerkontrakt:
`noark5_evidence/document_formats_v027_a6/`, modell
`dwm.noark5.document-formats.v027-a6.v1` og
`dwm.a29.reference-diagnostics.v1`. Eksisterende `reuse_only` kan
undersøke cache uten bygging; `reference_database` krever verifisert
avstemming. Aktuell A29-kildevelger og leser må sjekkes opp mot valgt
A210/rapportrevisjon (nyeste lagrede kjøring er ikke automatisk riktig).

### Målbildet for nye og eldre jobber (a9-plan; delvis implementert i a10)

**Ny komplett kjøring:** Godkjent kjøreplan viser tekniske kontroller,
evidensproduksjon og nødvendige avledede produkter for valgt profil før
start. Etter at relevante kilder er produsert, klargjøres A29 der
forutsetningene er dokumentert, slik at neste åpning kan bruke
referanseavstemming og PUID uten å generere på nytt. Hvis nødvendig
grunnlag mangler, er avledet status ikke klar. Valgfrie A270/A280 og øvrige
ressurskrevende oppgaver følger sine eksisterende valg. Ingen skjult
kontroll eller automatisk depotgodkjenning.

**Tidligere Work:** Les status og identifiser valgt uttrekk, rapport og
lagrede produkter først. Vis lagret testresultat der det er tilgjengelig,
og hva som ikke kan vises. Dersom A29 mangler eller er utdatert, tilby
selektiv klargjøring etter forklaring/bekreftelse. Ikke endre opprinnelig
kjøreplan, jobbstatus eller historisk cursor. Ikke gjenta Arkade,
Siegfried, XML/XPath eller A270/A280 for å reparere et manglende
avledet register dersom den nødvendige evidensen er gyldig. Dersom
evidensen mangler eller er ugyldig, vis hvilken forutsetning som må
fremskaffes; eventuell teknisk omkjøring er et eget godkjent valg.

**Ved ny åpning/oppgradering:** lett statusoppslag først, separat
bakgrunnsverifisering ved behov; ikke automatisk fullscan eller bygging.
Vis sist verifiserte/historiske status med tydelig forbehold inntil
relevante kilder er verifisert for aktuell revisjon. En ny klientversjon
er alene ingen grunn til regenerering.

### Klargjøringsstatus (foreslåtte visningsbegreper, ikke nye lagrede koder)

| Status | Betydning / handling |
| --- | --- |
| Ikke valgt / ikke relevant | Profil eller kildeomfang krever ikke produktet. Ingen automatisk oppgave. |
| Mangler | Relevant produkt finnes ikke; skill fra manglende forutsetning eller test ikke dokumentert. |
| Historisk / ikke verifisert | Lagret status finnes, men gjeldende kilde og revisjon er ikke bekreftet. |
| Klar / verifisert | Produktet er komplett, kompatibelt og knyttet til eksakt valgt grunnlag. Gjenbruk uten bygging. |
| Delvis / stoppet | Ufullstendig arbeid; behold tidligere gyldig grunnlag separat, tilby fortsettelse der etablert kontrollpunkt finnes, ellers ny selektiv bygging. |
| Utdatert / inkompatibelt | Relevant evidens, modell eller policy er endret; bare berørte avhengige produkter trenger oppdatering. |
| Ugyldig | Verifikasjon, SHA eller identitet feiler; ikke presenter som gyldig resultat. |
| Sperret / utilgjengelig | Source/Work, kapasitet, tilgang eller annen teknisk sperre; forklar konkret, ikke vis null funn. |

Klargjøringsstatus er uavhengig av teknisk utført test, rapportert
PASS/ERROR, faglig vurdering og eventuell depotbeslutning. En historisk
fullført jobb skal vises korrekt, også hvis etterarbeid mangler.

### Gjenbruks- og publiseringskontrakt

- Fastslå identitet (job_uid, Work, Source), omfang, valgt A210-/
  rapportrevisjon, manifest, kildehash/råresultat/inventar, produsent,
  modellversjon, policyversjon og komplett/delvis status. Kontroller
  alle relevante avhengigheter. Ikke gjenbruk på grunnlag av filnavn,
  mappe, tidspunkt eller versjonsnummer alene.
- A29 kan kreve lesing og hashkontroll av XML i Source; dette er
  avledet klargjøring, ikke ny filidentifikasjon eller ny Arkade-test.
  Source skal aldri endres. Arkivdel krever entydig kobling; global
  statistikk får ikke fremstå som arkivdelsstatistikk.
- Invalider bare berørte produkter etter endring. Behold opprinnelig
  evidens, revisjonshistorikk, kommentarer, KS og faglig status;
  ingen automatisk overføring av faglige vurderinger til endret identitet.
- Bruk eksisterende preflight, plass-/ressursgrenser, arbeidsaktivitet,
  fasevis fremdrift, medgått tid og mulighet for avbrudd. Ikke lov
  prosent/ETA uten kjent total. Logg årsak, grunnlag, utført arbeid,
  sluttstatus og om gjenbruk fant sted; ikke logg arkivinnhold.
- Bygg i Work med eksisterende sikre stier, låsing og midlertidig
  publisering; kontroller integritet før manifest blir synlig. Stopp/feil
  skal ikke ødelegge tidligere verifisert register. A29 har ikke dermed
  lovnad om gjenopptak fra kontrollpunkt.
- Gjenbruk eksisterende dialoger, registre og tjenester. Kartlegg
  avhengigheter også for A37, A46 og KS, men ikke gjør alle avledede
  produkter obligatoriske uten profil-/kapasitetsvurdering.

### Akseptanse før a10 kan markeres ferdig

| Tilfelle | Forventning |
| --- | --- |
| Ny full jobb med relevant evidens | Godkjent plan har nødvendig klargjøring; trinn 6 kan bruke A29/PUID ved etterfølgende åpning uten ny bygging. |
| Eldre Work med gyldig resultat men uten A29 | Lagret Arkade/Siegfried vises; separat avklart klargjøring leser evidens/XML; neste åpning gjenbruker. Ingen testmotor startes eller gammel jobbteller endres. |
| Alt er allerede klart | Verifisering/gjenbruk; ingen ny Work-publisering, ingen motorstart. |
| Ulik revisjon / endret hash / feil UID / annen arkivdel | Avvis feil grunnlag eller isoler gjenbruk; ingen lekkasje, ingen antatt null avvik. |
| Manglende, ikke valgt eller delvis test | Årsak vises presist; ingen falsk kontrollstatus og ingen automatisk omkjøring. |
| Stopp, feil, utilgjengelig disk/Source | Synlig fase, logg, sluttstatus, intet delvis register som klar, tidligere gyldige data bevart. |
| Flere jobber og stort uttrekk | Jobbisolasjon, avgrenset ressursbruk, sidevis resultater, ingen skjult scanning ved åpning. |
| GUI og Windows | MIN/MAX, splitter, logg, filter, omfang, maksimering, lukk/start; full `test.bat` og praktisk test dokumentert. |

Bruk syntetiske fixtures i repo. Praktisk observasjon fra a9 er registrert
uten reelle uttrekksdata i [arbeidsflatedokumentet](../quality/NOARK5-VALIDERINGSARBEIDSFLATE.md).
Ingen full a10-implementasjon eller akseptanse foreligger ennå.

## Bakgrunn

Funksjonaliteten ble innfort i DWM v0.2.7-a15. Dette dokumentet beskriver
den varige arbeidsflyten, og er ikke et per-alpha endringsnotat.

En ferdig hovedkontroll (f.eks. JOB-001, 13/13) kan mangle A140 Siegfried,
eller en tidligere teknisk deljobb ma kores om igjen etter en feilretting.
Det er ikke riktig a nullstille og gjenta alle fullforte kontroller.
Det er heller ikke riktig a beholde utdatert rapportgrunnlag etter at en
ny teknisk evidenskilde er laget.

## Bruk

1. Apne den tidligere lagrede `.n5jobs`-listen og velg **3. Kontroller / kjor**.
2. Velg **Legg til / kjor deljobb pa nytt...**. Avansert modus har samme
   handling i Kjor-menyen og pa valgte deljobber i Arbeidsflyt-panelet.
3. Velg **A140 Siegfried** og ett eller flere uttrekk.
4. La **Oppdater avhengig evidens og rapporter automatisk** vaere avkrysset.
5. Kontroller den viste planen, godkjenn eventuelle forhandsadvarsler, og start.

For en historisk 13-deljobbs Noark 5-arbeidsflyt med A210-A260 allerede
registrert vil DWM kjore A140 og deretter A210, A220, A230, A240, A250 og
A260 i avhengighetsrekkefolge. Arkade 5, XML/XSD og XPath blir ikke kjort
om igjen i dette eksemplet. Original status (13/13, Ferdig) bevares.

## Historikk, feilhandtering og etterkontrollstatus

En egen `dwm_a15_aftercare`-registrering i Work-jobbens `operation_params`
lagrer kilden som ble kjort, identiteten pa den nye kjoringen, hvilke
etterjobber som er fullfort, og hvilke som gjenstar. Kjoringene har egne
subjob-logger i Work. Den eldre workflow-listen og kjorecursoren endres ikke.

Hvis en etterjobb feiler, stoppes bare den avhengige kjeden for dette
uttrekket. De resterende etterjobbene markeres som utdatert/venter.
Dialogen kan deretter fortsette ufullstendig etterbehandling uten a gjenta
A140, forutsatt at kildekjoringen ble dokumentert som fullfort.
Andre valgte uttrekk behandles separat.

A210 kontrolleres mot *den nye* Siegfried-kjoringens manifest og SHA-256.
A230 normaliserer den gamle `not_configured`-klassifiseringen for en
verifisert Siegfried-tilleggskilde, med versjonert arkivering av opprinnelig
revisjonsfil. A250 og A260 bruker deretter det oppdaterte grunnlaget.

Hvis en annen teknisk deljobb kjores selektivt, beregnes samme graf av
etterkommere, men statusen er konservativ (`kontroller kildevalg`) dersom
kildetilknytningen ikke verifiseres like spesifikt som A140.

### Avgrensninger

- Deljobber som ikke var konfigurert i den historiske jobben, opprettes ikke
  usynlig som etterjobber. De vises som manglende; en slik jobb merkes ikke
  automatisk `oppdatert`.
- Deljobber som ennå ikke er fullfort i hovedarbeidsflyten, kjores ikke
  utenom denne. De vil fortsatt kreve ordinart fortsett fra hovedjobben.
- Faglig godkjenning blir aldri gitt automatisk.
- Uendrede resultatfiler beholdes av DWM; aktuelle etterjobber kan publisere
  nye Work-resultater og bruker eksisterende versjonering/historikk.

## GUI i Enkel modus

Kontrollgrupper og automatisk vindusapning vises side om side pa store
vinduer og under hverandre pa smale vinduer. Etterkontrollstatus vises
separat fra statusen for hovedkontrollen. `Kjor alle klare (0)` og
`Fortsett og kjor resterende (0)` tar ikke plass nar de ikke er aktuelle.
Avansert valg for rekkefolge og a7-etterbehandling er samlet i `Flere valg`.

## Test

Kjor `test.bat` pa Windows. Verifiser i GUI at tre gamle, ferdige jobber
fortsatt er 13/13 for og etter en tilleggskjoring av A140, og kontroller
A210-A260 i Work-kjoreloggene. Test stopp/fortsett, og at Source er uendret.
