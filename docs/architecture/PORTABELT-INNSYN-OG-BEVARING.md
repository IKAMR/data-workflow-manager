# DWM – portabelt arkivinnsyn og bevaring av innsynsgrunnlag


## Innsynsstatus og ventetilstand (v0.3.0-a32)

Tidligere registrert status er alltid historisk ved gjenåpning; ny
verifisering kreves før påstand om aktuell tilgjengelighet. Ordinær
direkte Innsyn fra indeksstatus bruker registrert jobb-/Work-binding og
byteverifisering, ikke historisk status som tilgangsbevis. Ingen
automatisk klargjøring. Eksisterende skrivebeskyttet historisk innsyn
kan åpnes uten dokumenttilgang. Ventearbeider viser fase og tid, og
lukking/avbrudd avventer faktisk avslutning. Se også
[DOKUMENTFULLTEKST-OG-INDEKSERING.md](DOKUMENTFULLTEKST-OG-INDEKSERING.md).

**Status:** Styrende krav og historisk a44-kodekartlegging, med implementasjonsstatus etter a53 nedenfor. Full portabilitet og mottakeravgrensning er fortsatt ikke ferdig.  
**Dato:** 2026-12-04.  
**Kodegrunnlag:** DWM v0.2.7-a44, `dev-0.2.7-alpha`, commit `ec9b16567226a36bccea5e452c77584c8dd09350` (dokumentasjonscommit over a44-koden `ae2c2c40043925026a2ee4d80e690974372988bb`).

## Oppdatert status etter a53 (2026-12-05)

Gjeldende baseline er pushet a53 (`a8c85ab59a5475eeeff65983b12bd2be0a083691`).
Punkt 2 og kodekartet i punkt 11 beskriver historisk a44-grunnlag; de øvrige
kontraktene er fortsatt mål og sikkerhetskrav der ikke annet er angitt.

| Arbeidspakke | Implementert | Gjenstår |
| --- | --- | --- |
| INNSYN-01/02 | A37-hierarki og søk, a48 felles detaljviser, a52 objektleser og rot-XML-innsyn | Felles søk og relasjons-/historikkparitet, full navigasjonsaksept |
| INNSYN-03 | a52: avgrenset skrivebeskyttet portabel pilot, eksplisitt rapport/indeks/XML-binding på bytes, lokal dokumentkopi for støttede formater | Praktisk flytting/offline, frakoblet/manglende kilde, komplett manifest og sikkerhetsgjennomgang |
| INNSYN-04 | a51: lokale mottakerdelingsoversikter for rapportpakke | Komplett kuratert innsynssnapshot, bevaringsmanifest og AIP-kontrakt |
| INNSYN-05 | Ingen komplett mottakerfiltrert innsynseksport | Egen autorisasjons-/depotfaglig beslutnings- og testport |
| INNSYN-06 | a53: valgfri lokal fulltekst i ordinær Work, kontrollpunkt, avbrudd og fortsettelse; a52-fix1: metadataetterarbeid for flere valgte jobber | Samlet søk, ressursforhåndskontroll, valgfrie A270/A280, fulltekst i portabel kopi, OCR og senere fleruttrekkssøk |

Innsyn åpnes fra aktiv jobb i jobbliste, eksisterende arbeidsjobb fra Work
uten aktiv jobbliste eller eksplisitt bevart kopi. For ordinær jobb kan
brukeren velge manglende indeksklargjøring separat; bevart kopi har ingen
skrivehandling. Ingen ny Noark-kontroll bare for å søke. A270/A280 er
foreslåtte operasjons-ID-er, ikke registrerte deljobber i a53.
Praktisk lokal metadataindeksering, åpning av ordinært Innsyn og avbrutt/
fortsatt dokumentindeksering er observert; ikke full portabel akseptanse.
Se [Dokumentfulltekst og indeksering](DOKUMENTFULLTEKST-OG-INDEKSERING.md)
for implementert omfang, ressurskrav, syntetiske eksempler og a54-plan.

## Operativ klientportabilitet (v0.3.0-a14)

Ved identisk disk/nettverksrot på en annen Windows-klient kan tidligere
stasjonsbokstav kobles som klientlokal kompatibilitetsalias. Dette lar
historiske absoluttstier fortsatt være adresserbare uten å omskrive
original evidens eller svekke eksisterende kilde-/rapportbindinger.
En eksisterende individuell Work-jobb kan hentes til en ny jobbliste med
samme UID og status via allerede implementert Work-rekonstruksjon.
Se [Jobs and batches](../JOBS-AND-BATCHES.md). Operativt gjenopptak må
ikke forveksles med separat portabel, skrivebeskyttet innsynspakke.
Praktisk Windows-flerklienttest, stisignaturer og generell flytting til
annen relativ mappestruktur gjenstår.

## 1. Mål: bruk samme verktøy til kontroll og senere innsyn

DWM skal kunne brukes til faktisk arkivinnsyn, også etter at kontrollarbeidet er
avsluttet, rapportene er ferdige og uttrekket er lagt til bevaring. Dette er
et eget brukerformål, ikke bare innsyn i kontrollresultater eller søk etter avvik.

Brukerens behov er å:

- bevare DWM-outputen fra kontrollarbeidet sammen med tilhørende arkivmateriale;
- ha en innsynskopi tilgjengelig på depotets lagring, og hente en kopi fra
  bevaring når nødvendig;
- åpne denne direkte i DWM, uten først å importere materialet i en separat
  innsynsapplikasjon eller sentral innsynsdatabase;
- arbeide med lokale, flyttbare og offline kopier, også hos arkivskaper/eier
  når depotet har gitt eksplisitt tillatelse;
- navigere og søke i arkivstrukturen, åpne enkeltdokumenter og se relevant
  historisk kontekst, også i materiale som ikke har tekniske avvik.

**Hovedprinsipp:** Bevar ett felles, kildebundet resultat- og innsynsgrunnlag;
bruk de samme lesetjenestene i DWM. Ikke opprett en parallell Noark-motor.
Innsyn skal ikke kreve kjøring av validering på nytt. Hvis nødvendig
søkeindeks mangler, kan en ny avledet indeks bygges lokalt fra verifisert
kilde etter eksplisitt valg. Lokal utpakking, integritetskontroll og eventuell
indeksering er ikke det samme som import til et annet innsynssystem.

Dagens fire hovedarbeidsflater (Analyse, Resultatvisninger, Kvalitetssikring
og Kjøredetaljer) beholdes. Foreslått ny inngang **Åpne innsyn…** fra
start/Fil åpner en lesemodus. Den er ikke en ny kjørbar jobbtype. Fra Analyse
skal **Arkivstruktur** og Noark-nivåene fortsatt være innganger til samme
lesefunksjoner under kontrollarbeidet. Ingen beslutning om et eget
femte hovedvindu er nødvendig nå.

## 2. Hva har vi allerede i a44?

Gjeldende kode er nyere enn den opprinnelige a5-objektnavigasjonen. Det er
viktig å skille mellom arkivstruktur, dokumentfil, filformatkontroll og
ferdig arkivinnsyn.

| Funksjon | Faktisk grunnlag i a44 | Begrensning for fremtidig innsyn |
| --- | --- | --- |
| Jobbåpning fra Work | `WorkJobStore.load()` kan rekonstruere en jobb fra `job.json` og `job-state.json` eller hendelseslogg; `recover_job_from_work()` kan legge den i en jobbliste uten å endre Work i selve gjenopprettingskallet | Dette er gjenoppretting av en arbeidsjobb, ikke en separat skrivebeskyttet innsynsøkt. Gamle stier følger jobbdefinisjonen. |
| Arkivstruktur | A37 bruker den utvidede A5-indeksen med åtte strukturelle XML-objektnivåer, faktiske forekomster og foreldre-/arkivdelkoblinger | Innlesing forutsetter korrekt Work, rapport, jobbidentitet og registrert Source når indeks mangler; det er ingen portabel pakkeleser ennå. |
| Søk | `ObjectBrowserV37`: løpende søk (350 ms forsinkelse), Enter/Søk, valgfritt helt omfang eller direkte barn, typefilter og eventuell arkivdel. `object_page()` søker med `instr(search_blob, ...)` og viser sidevis treff | Søk gjelder indekserte felt, ikke fullstendig XML eller dokumentinnhold. Ved direkte-barn-omfang kan et treff i en fjernere undergren være usynlig. Globalt omfang må velges tydelig. |
| Hierarki | Dobbeltklikk følger underobjekter; visning av tittel, ID, type, status og XML-linje; dokumentobjekt viser filreferanse | Bedre treff-til-hierarki, brødsmuler og tilbakehistorikk gjenstår. Ingen integrert filviser er påvist. |
| Metadata | A37 indekserer direkte skalarfelt, med kilde-/rapportbinding, avgrensede felt og tekstlengder | Ikke alle gjentatte felt, nøstede relasjoner (parter, avskrivning, skjerming mv.) eller fullstendige lange tekster er i søkeprojeksjonen. Fullt arkivinnsyn må håndtere disse. |
| Dokumentfil | `document_file()` i A37 kan finne en entydig relativ XML-filreferanse under verifisert DOKUMENT/DOKUMENTER; viser filsti og aktuell størrelse; GUI kan åpne dokumentets mappe | Krever kildeverifisert XML, samme registrerte Source-sti/signatur og sikker filreferanse. Funnet fil er ikke automatisk verifisert mot ny filhash. Åpning av mappe er ikke det samme som integrert dokumentvisning. |
| Dokument-/PUID-register | A29 bygger videre på A6-indeksen fra komplett Siegfried-råinventar. Dokumentavstemming og filutvalg, PUID-grupper og kopiering finnes | Dagens bygg/gjenbruk gjennom A29 går via A6 `_run()` og `_source_root()`, som krever tilkoblet registrert Source. Portabelt innsyn bør ikke kreve Siegfried, PUID eller en ny kontroll. |
| Faglige vurderinger | A4/A31, objektkommentarer og KS-funn lagres i kilde-/rapportbundne Work-registre; A32/A33 sammenstiller relevante registreringer | Innsyn skal kunne vise autorisert historikk, men ikke registrere eller endre vurderinger i en bevart kopi. Ikke alle interne registreringer er egnet for distribusjon. |
| Eksisterende bevaringsgrunnlag | Dagens DIAS-pakkemodul, kanonisk evidenskandidat og kontroll av DIAS-kobling | Evidenskandidat er uttrykkelig ikke ferdig AIP eller automatisk godkjenning. Det finnes ingen dokumentert komplett portabel innsynspakke eller distribusjonskontrakt i a44. |

### 2.1 Dagens åtte XML-nivåer og dokumentfilnivået

Fra Analyse kan brukeren åpne arkivstrukturen eller Noark 5-nivåene, som i
A37 bruker den samme utvidede objektleseren:

1. Arkiv (inkludert underarkiv når faktisk representert i XML).
2. Arkivdel.
3. Klassifikasjonssystem.
4. Klasse (inkludert underklasser).
5. Mappe / sak.
6. Registrering / journalpost.
7. Dokumentbeskrivelse.
8. Dokumentobjekt.
9. Dokumentfil / filformat (fysisk fil, ikke et niende XML-objekt).

Dette betyr at den tidligere opplevelsen av innsyn ned til journalpost var
riktig for den eldre A5-arbeidsflaten, men ikke hele implementasjonen i a44.
A37 har utvidet hierarkiet. Gå etter faktiske relasjoner i valgt Noark-versjon;
ikke tving alle uttrekk til å ha alle ni nivåer eller alle nivåer som en
obligatorisk rettlinjet foreldre-/barn-kjede.

### 2.2 Hva vet vi om søket?

Koden og regresjonstestene `tests/test_v027_a37_navigation.py` inneholder
globalt søk, arkivdelavgrensning, alle åtte objektnivåer og paginering. A5 har
også test av søk begrenset til valgte direkte barn. Det er ikke bevis for
at søket har fungert korrekt på brukerens konkrete, eldre uttrekk eller i
alle a44-GUI-situasjoner. Den rapporterte søkefeilen skal retestes, ikke
avskrives på grunnlag av kildekode eller enhetsprøver.

I `app/noark_object_browser_v027_a5.py` lagrer den utvidede indeksen første
forekomst av hvert direkte skalarfeltnavn, inntil 128 slike felt per objekt;
vanlig tekst avkortes ved 1000 tegn, filreferanser ved 2048. `search_blob`
bygges av indekserte ID-er, tittel, tagg/type, feltnavn og verdier med
`casefold()`. Nøstede metadata og senere forekomster av samme felt er ikke
fullstendig representert. Sidevis SQL-lesing er ikke en garanti for raskt
fritekstsøk: `instr` med opptelling og `LIMIT/OFFSET` kan kreve betydelig
skanning. A37s Qt-kall til `object_page()` skjer i visningsoppdateringen;
ved store uttrekk må svartid og kansellering måles, og tungt søk flyttes
ut av GUI-tråden ved behov. Avgrensning og manglende felt må være synlige.

## 3. Hvorfor kan vi ikke bare kopiere dagens Output og love fullstendig innsyn?

DWM-output (effektiv **Work – operasjoner**) er normalt tilleggsdata til
et originalt uttrekk, ikke selve uttrekket. Det kan ligge under for eksempel
`repository_operations/dwm/a01`, men plasseringen styres av depotets
lagringsroller. Arkivets XML, dokumentfiler og relevante skjemaer ligger
normalt i Source, ikke i Work. En PUID-/inventaroppføring er ikke en kopi
av dokumentfilen.

Inspeksjon av eldre Work-kopier har vist at resultat- og rapportfiler
samt `job.json` kan finnes uten arkivets XML, dokumentfiler eller SQLite-
indekser. Det er en generell observasjon om arbeidsresultatenes omfang,
ikke en garanti om innhold i nyere Work. Sjekk faktisk manifest og filer
før innsyn. **En outputmappe alene er ikke nødvendigvis et selvstendig
arkivuttrekk.** Reelle pakkeidentiteter og inspeksjonsdata beholdes lokalt.

### 3.1 Eksakte bindinger som må løses

| Dagens kontrakt | Konsekvens ved flytting | Retning |
| --- | --- | --- |
| `job.json`, `.n5jobs`, Source-/Work-roller | Absolutte stier kan peke til gammel disk, nettverksstasjon eller original maskin | Les et eksplisitt innsynsmanifest og bind logiske røtter relativt til pakken. Behold historiske stier som proveniens, ikke som automatisk aktive stier. |
| A5/A37 `source_path`, `source_signature` (størrelse, mtime, device, inode) | Kopi, flytting eller utpakking kan endre signatur uten å endre filbytes. `find_cached_index()` avviser cache ved tilgjengelig men annerledes Source/signatur | Ny portabel lesekontekst med verifisert byteidentitet, ikke omgå dagens kontroll i operativ modus. Historisk manifest skal ikke omskrives. |
| A5/A6 indeksmanifest, `index_size`, `index_mtime_ns`, SHA-256 | Endret timestamp på identisk kopi kan avvise gjenbruk. SQLite må fortsatt samsvare med kilde, rapport og indeksformat | Verifiser kopiens hash mot et betrodd manifest; etabler egen validering for portabelt innsyn eller bygg ny lokal indeks. Ikke endre gammel indeks eller godta en ukjent indeks på filnavn. |
| Rapportbinding og `job_uid` | «Siste rapport» i en annen Work-kopi kan være feil revisjon; JOB-001 er ikke globalt unik | Lås eksakt rapportsti relativt til Work, rapport-SHA, original jobb-UID og kilderevisjon i innsynsmanifestet. Behold funn-/vurderingsidentitet. |
| Siegfried `_source_root()` og A29 `_cached()` | Absolutt kildebinding i historisk run-manifest kan gjøre dokument-/PUID-visning utilgjengelig på ny maskin | Bruk lagret inventar som historisk evidens; verifiser ny fysisk dokumentrot separat. Ikke merk innsynsoppslag som ny Siegfried-kjøring. |
| `document_file()` | A37 krever samme kildeplassering/-signatur; funnet fil har ikke automatisk en ny hashkontroll | Ny, trygg resolver som binder den autoriserte kopiens XML-referanse til eksakt manifestert fil. Skille historisk sjekksum og faktisk verifisering av kopiens bytes. |

### 3.2 Frakoblet Source – viktig eksisterende styrke

En allerede publisert, komplett A5/A37-indeks kan fortsatt leses når
original Source er frakoblet, dersom Work/job.json, riktig rapport og
indeks/manifest oppfyller dagens integritetskrav. Koden viser da «Original
Source er frakoblet; viser bare lagret Work-indeks». Dette er et godt
utgangspunkt for metadata- og historisk resultatinnsyn, men ikke en garanti
for tilgang til dokumentbinærer. Hvis indeks ikke finnes, kan den ikke
rekonstrueres fra summer og rapporttall alene. Hvis Source fortsatt er
montert på opprinnelig sti, må portabel innsynsmodus likevel ikke slå opp
der uten eksplisitt og autorisert binding; ellers kan en kopimottaker få
tilgang til materiale utenfor det tilsiktede innsynsutvalget.

## 4. Foreslått bevarings- og innsynsmodell

Bevaringsoriginal, avsluttet DWM-output og kopier har ulike roller.

```text
Mottatt/akseptert arkivuttrekk (Source, beholdt etter depotets policy)
                  |
                  +-- DWM-kontroll og faglige vurderinger (Work/Output)
                  |                  |
                  |                  +-- avsluttet, versjonert output-snapshot
                  |                                  |
                  +----------------------------------+--> bevaring (AIP/AIC)
                                                     |
                                            autorisert uttak/kopi
                                                     |
                              +----------------------+-------------------+
                              |                      |                   |
                       Depotets innsynskopi    Lokal arbeidskopi    Eierens godkjente kopi
                              |                      |                   |
                              +----------------------+-------------------+
                                                     |
                                           DWM - Aapne innsyn
```

### 4.1 Tre innholdsklasser

| Klasse | Innhold | Hva DWM kan vise |
| --- | --- | --- |
| Intern bevaringssnapshot | Eksplisitt valgt DWM-output, rapporter, relevante kjøringer, historikk, faglige registreringer og manifestert innsynsgrunnlag; tilhørende akseptert Source/arkivversjon i bevaring | Gjennomgå nøyaktig den aksepterte revisjonen. Originale filer holdes uforanderlige. |
| Komplett autorisert innsynskopi | Sammenhengende arkivstruktur/XML, faktiske dokumentfiler, relevant DWM-output, indeks/manifest og nødvendige referanser. Enten fysisk samlet pakke eller eksplisitt og sikkert bundne lokale røtter | Søk, hierarki, metadata og dokumentinnsyn uten original disk eller `.n5jobs` og uten ny validering. |
| Avgrenset innsynskopi | Bare metadata, eller et eksplisitt autorisert utvalg objekter og filer med tilpassede indekser, rapporter og manifest | Kun det som er med i utvalget. Skill «utelatt etter innsynsvalg», «ikke med i metadata-kopi», «mangler» og «ikke verifisert». Ingen stille fallback til original Source. |

Et metadata-/resultatsett uten dokumentfiler er nyttig, men skal ikke
betegnes som komplett dokumentinnsyn. Et avgrenset utvalg er en avledet
innsynsrepresentasjon, ikke en ny godkjent komplett Noark-avlevering.

### 4.2 Lagring av Output i bevaring

Brukerens ønske om å bevare DWM-outputen må konkretiseres som en eksplisitt,
versjonert avslutningssnapshot. I en enkel situasjon kan hele ferdige
outputmappen velges. Da skal alle inkluderte filer registreres i manifestet,
med identitet, kontrollsum, innholdsklasse og dokumentert relevans. Dette
kommer i tillegg til arkivinnholdet, ikke i stedet for det. Ved behov
beholdes eldre kjøringer og rapporter som viser avvik, rettelser og beslutninger.

[Arbeidsresultater og AIC-finalisering](../storage/WORK-RESULTS-AND-AIC-FINALIZATION.md)
krever eksplisitt utvalg til bevaring. Dette prinsippet beholdes: ikke alle
midlertidige indekser, halvferdige kjøringer, staging-mapper, maskinspesifikke
logger, skjulte filer eller interne merknader skal automatisk publiseres
eller distribueres. For intern bevaringssnapshot kan depotet velge større
omfang enn for innsyn. Hvis valgt omfang er hele ferdige Work, skal det være
et uttrykkelig valg, ikke tilfeldig kopiering mens jobben kjører.

Bruk eksisterende DIAS-pakkemodul, dens validerings-/integritetsarbeid og
planlagte finaliseringsvalg. Ikke etablere en konkurrerende AIP-pakkemotor
for innsyn. En ferdig bevaringspakke må ikke endres når DWM-versjon,
indeksformat, kunnskapspakke eller visning senere oppdateres. Nye derivater
registreres som egne representasjoner/revisjoner med kildeproveniens.
Se også [faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md).

### 4.3 Illustrativ fysisk innsynsstruktur (ikke fast DIAS-layout)

```text
innsynspakke/
  innsyn-manifest.json
  source/                         # valgt arkivrepresentasjon
    arkivstruktur.xml
    DOKUMENT/ ...                  # faktiske autoriserte dokumentfiler
    ...                            # relevante øvrige XML/XSD/kilder
  work/                           # avsluttet DWM-output-snapshot
    job.json
    job-state.json
    job-events.jsonl
    noark5_reports/ ...
    noark5_evidence/ ...           # inkl. valgte SQLite-indekser + manifest
    external_evidence/ ...
    ...                            # eksplisitt valgte logger/resultater
```

Mappenavnene er illustrative og er ikke en påstand om eksisterende
pakkeformat. Source-layout kan ha DOKUMENTER, nested under andre
pakkeområder, eller annet godkjent profilgrunnlag. Den eksisterende
[kontrakten for lagringsroller](../storage/STORAGE-ROLES.md) beholdes. Et
manifest kan også binde til eksisterende Source og Work uten fysisk å
kopiere alle dokumenter på samme lagringssystem, men for en flyttbar/offline
kopi skal nødvendige filer være fysisk tilgjengelige innenfor den autoriserte
pakkens røtter. Ikke gjør symbolske lenker eller nettverksstier til skjulte
avhengigheter. Dersom originalen er lagret i TAR, bruk sikker utpakking
eller senere dokumentert tilfeldig lesing av pakkeformatet; utpakking til
lokal lesekopi er ikke import til separat innsynssystem. Aldri skrive til
originalt TAR/AIP.

## 5. Portabel innsynskontrakt og verifisering

Før kodearbeid fastsettes et versjonert, formatnøytralt manifest. Første
implementasjon gjelder Noark 5, men kontrakten bør ikke gjøre senere
SIARD/andre profiler umulige. Navn nedenfor er forslag, ikke eksisterende
JSON-skjema eller krav om å erstatte `job.json`.

| Foreslått felt/gruppe | Krav |
| --- | --- |
| `package_id`, `schema_version`, `profile_id`, `created_at` | Entydig innsynspakke, skjemaversjon, uttrekksprofil, tidsstempel og produsentversjon |
| Arkividentitet | Original jobb-UID, avleverings-/arkivpakke-ID, kilde-/arkivversjon, Noark-versjon eller eksplisitt usikkerhet |
| Logiske røtter | Relative Source-/Work-referanser, eventuelt eksplisitt eksternt autorisert område. Ingen automatisk åpning av historiske absolutte stier |
| Kilde- og rapportrevisjon | SHA-256 av nøyaktig arkivstruktur.xml, relevante øvrige kilder, valgt originalrapport og eksakte inventar-/evidensreferanser |
| Indeksbeskrivelse | Indeksmodell/-versjon, byggerevisjon, relevant kildedekning, innholdsbegrensning, hash og relativ sti. Komplette objekter kontra eventuelt ufullstendig metadata-/fulltekstdekning |
| Filinventar | Relativ sti, størrelse og SHA-256 (eventuelt separat strømbart, hashbundet JSONL-manifest for store pakker); roller og inkluderte filer |
| Faglig/administrativt utvalg | Hvilke vurderingsregistre, historiske rapporter og andre evidensfamilier som følger med, inkludert revisjon og mottaker/tilgangsklasse |
| Dekning og distribusjon | Komplett/avgrenset/metadata-only, autorisert omfang, kjente mangler, hva som er utelatt, ansvarlig, eksport-/proveniensreferanse |

Bruk etablert sikker integritetskontroll; en SHA-256 er bare en
integritetssjekk mot et kjent forventet innhold, ikke bevis på ekthet hvis
hele manifestet kommer fra en ukjent eller endret avsender. Depotets
betrodde bevaringsmanifest, kontrollert overføring og eventuelt signatur må
knytte pakken til faktisk akseptert arkivversjon. Ikke hevde digital signatur
eller tilgangssertifisering som ikke er implementert.

### 5.1 Flytting uten omskriving av gamle data

- Bevar historiske `job.json`, rapporter, kilde- og indeksmanifest, DAKM-tekster,
  vurderingshendelser og originale SHA-verdier uendret.
- Ny innsynskontekst resolver pakkens relative referanser til valgte røtter;
  verifiser identitet på bytes, ikke på lik diskbokstav, mtime eller tilfeldig
  filnavn. Historiske stier vises bare når autorisert, som proveniens.
- Tillat en verifisert portabel kopi med identisk XML og indeksbytes selv om
  stasjon, inode og timestamp har endret seg. Dette krever en ny, testet
  portabel valideringskontrakt, ikke å fjerne A5/A6/A29s nåværende sperrer.
- Ved manglende/ikke kompatibel indeks: bygg en ny lokal, kildehashbundet
  projeksjon etter brukerens valg. Dersom tilhørende XML mangler, kan kun
  verifiserte lagrede data vises. Ikke syntetiser objektinnhold fra opptellinger.
- Bruk original jobb-/rapport-/objektidentitet når vurderingshistorikk
  presenteres. Ved avgrenset/redigert kopi må egen identitet og dokumentert
  mapping brukes; aldri automatisk tilskrive gamle vurderinger til en ny
  XML-revisjon eller et annet objekt med samme `systemID`.

### 5.2 Skrivebeskyttet økt og cache

Foreslått egen `AccessContext`/lesekontekst, uavhengig av den operative
kjøringsstatusen. Åpne SQLite read-only/query-only. Verifiser databasefilens
integritet og format før oppslag. En ny søkeindeks, avbrutte bygg, lokale
innstillinger, eventuelt sesjonslogg og dokumentvisningscache skal ligge i et
separat, eksplisitt autorisert lokalt cache-/arbeidsområde, aldri i bevart
pakke. Innstillinger om tilgang eller logging skal ikke endre den historiske
bevaringssnapshoten. Når offline, ikke forsøk nettverksoppslag som fallback.
Arbeidsmodus og innsynsmodus skal ikke dele en muterbar aktiv jobb som kan
starte kontroller, overskrive `job-state.json` eller lagre faglige
registreringer i den lukkede kopien.

Ved åpning vis separate statuser for:

- kopi/pakkemanifest og valgt arkividentitet;
- metadataindeks: verifisert, lagret historisk projeksjon, mangler, utdatert
  eller ugyldig;
- dokumenttilgang og integritet: faktisk tilgjengelig og verifisert,
  tilgjengelig men ikke verifisert ennå, utelatt, mangler eller sperret;
- faglig historikk og rapportrevisjon, uten å gjøre den til ny godkjenning.

For store kopier verifiser først manifest, XML og de komponentene som er
nødvendige for den aktuelle visningen. Dokumentfiler kan verifiseres
strømmende ved bruk, og en eksplisitt «Kontroller integritet» kan verifisere
alle inkluderte filer. Delvis verifisering må aldri merkes «hele pakken
verifisert». Avbrutt, feil eller manglende integritetsgrunnlag vises som
slikt. Ingen ny Noark-validering kreves for denne verifiseringen.

## 6. Innsynsarbeidsflaten

Bruk korte navn og samme detaljnavigasjon som resten av DWM. Det skal være
mulig å undersøke innholdet uten først å åpne en kontrollrapport eller velge
avvik. **Arkivstruktur** skal kunne fungere både som navigasjon fra Analyse
og som direkte inngang fra en skrivebeskyttet innsynsøkt.

### 6.1 Foreslått åpning

1. `Åpne innsyn…` – velg autorisert innsynsmanifest/pakke eller eksisterende
   Work-kopi. For eldre Work uten manifest: les jobbidentitet og tilby
   eksplisitt kobling til riktig XML/Source, rapport og eventuell indeks.
   Ikke gjett Source fra gamle stasjoner eller søk i nabojobber.
2. Kontroller valgte røtter, identiteter og integritet; vis hva som faktisk
   kan åpnes. Ved nødvendig lokal indeksering: vis omfang, fremdrift,
   avbryt og lokal cacheplassering.
3. Åpne `Innsyn – <arkiv/uttrekk>`, med synlig kopi-/revisjonsstatus.
4. Vis hierarki og søk. Dobbeltklikk/Enter på treff fører til objektets
   detaljer og underliggende objekter. Brukeren kan velge `Vis i arkivstruktur`.
5. Åpne dokumentfil via eksplisitt handling, med synlig filstatus, variant,
   versjon og autorisert kontekst. Eventuell eksport skjer separat og etter
   eksplisitt tillatelse, ikke ved dobbeltklikk på en saksrad.

### 6.2 Søk og avgrensning

| Funksjon | Forventet brukeropplevelse |
| --- | --- |
| Globalt søk | Standard ved innsynsåpning: hele valgt uttrekk, uten krav om å klikke seg gjennom alle nivåer først. Vis eksakt omfang og antall treff. |
| Hierarki | Avgrens til valgt arkiv, arkivdel, klasse, mappe/sak eller registrering med synlig brødsmule. Søk i direkte barn og i hele valgt understruktur er ulike valg. |
| Felt og filtre | Type, `systemID`, saksnummer/mappeID, registreringsID, journalpostnummer, tittel, status/type, dato/år, andre relevante felt etter valgt Noark-versjon. Skill eksakt ID-søk og tekstsøk. |
| Relasjonsmetadata | Søk/visning av gjentatte og nøstede felt, f.eks. korrespondanseparter, avskrivning, merknader og kryssreferanser, i den grad de finnes og er autorisert. Vis faktisk forekomst og kontekst. Ikke forveksle navn på XML-felt med observerte verdier. |
| Dokumenter | Dokumenttype/status, hoveddokument/vedlegg, variant, versjon, format, filreferanse og faktisk filtilgang; PUID fra lagret inventar når tilgjengelig. |
| Treff og navigasjon | Sidevis resultater, sorterbare relevante kolonner, eksakt treffantall når beregnet, tydelig «søker»/«avbrutt»/«grunnlag mangler», bevar filtre, side og valgt treff ved tilbake. |
| Faglig historikk | Relevant eksisterende vurdering, tekst og kildereferanse ved objektet, hvis autorisert i kopien. Boble som inngang til lesbar historikk; ikke bland vurdering med teknisk validitet eller automatisk tilgangstillatelse. |
| Felles kildevalg (a54-krav) | Ett søkefelt med avkryssing av arkivstruktur/metadata, løpende journal, offentlig journal, endringslogg og dokumentinnhold; flere samtidig. Vis indeksstatus og reell dekning ved hvert valg. Dokumentfulltekst er bare tilgjengelig der en autorisert indeks faktisk kan leses. |
| Treffkontekst (a54-krav) | Vis tittel, arkivdel, saksnummer/mappeID, journalpost/registreringsID, dokumenttittel, filreferanse og utdrag der entydig koblet. Skill objekt, metadataforekomst og dokument, unngå dobbelttelling og vis uavklart/ikke anvendbart filtergrunnlag. Gjenbruk sikker Vis dokument, XML og hierarkinavigasjon. |

Metadata- og filinnsyn må fungere også når PUID-/formatgrunnlag eller
kontrollresultater mangler. Hvis en kilde er tilgjengelig men ikke
kontrollert tidligere, kan innsyn vise den som slik; den må ikke tilskrives
verifisert kontrollhistorikk. Fullstendige detaljer må kunne vise gjentatte
felter og relasjoner, med original XML som lesbar referanse der den er
med i kopien. En indeks med avkortede felt er ikke full XML-evidens.

**Dokumentinnsyn:** Begynn med sikker åpning av verifisert, ordinær fil i
konfigurert visningsprogram og separat «Åpne mappe» der dette er autorisert.
Utvid med egnet intern forhåndsvisning, særlig PDF, bilde og tekst, etter
egen sikkerhetsgjennomgang. Filformatidentifikasjon er ikke en garanti for
trygt innhold; ikke kjør programmer, skript, makroer eller automatisk aktive
lenker. Ekstern dokumentviser kan lage egne midlertidige filer og må
underlegges samme tilgangs-/lagringspolicy. Vis manglende dokument med
metadata og årsak, ikke en oppdiktet fil. Dokumentfulltekstsøk er fra a53
et separat indekseringsvalg i ordinær Work med avgrenset formatstøtte og
ressursgrenser. Portabel fulltekst og mottakeravgrenset tekstindeks er
fortsatt egne akseptanseporter og ikke nødvendig for første portabel
innsynsleveranse.

## 7. Dataarkitektur og skalering

Bygg videre på [Analyse, innsyn og dataarkitektur](ANALYSE-INNSYN-OG-DATAARKITEKTUR-VEIVALG.md),
spesielt den tidligere beslutningsretningen SQLite for søk og JSON/JSONL for
portabel evidens. Ikke innføre en obligatorisk database-/serverimport.

- A5/A37 objektindeks og A6/A29 dokumentindeks er avledede lesemodeller.
  Behold dem og eksisterende evidenskontrakter; etabler en felles logisk
  lesetjeneste før eventuell fysisk sammenslåing av databaser.
- Bevar originale XML-/dokumentfiler, relevante rapporter, inventar og
  vurderingshistorikk i åpne, versjonerte formater. SQLite er et effektivt
  hjelpemiddel for rask gjenåpning, men ikke eneste langtidsbevarte sannhet.
  Bevar indeksmanifest, byggemetode og versjonsinformasjon slik at framtidig
  DWM kan lese eller gjenoppbygge.
- Skill objektlesing, dokumentresolving, innsynsindeks, teknisk kontroll og
  faglige registreringer. Foreslått lesekontrakt: `get_object`,
  `children_page`, `search_objects`, `get_document`, `resolve_document`,
  `get_assessments`; navn og konkrete signaturer avklares ved implementasjon.
- Bruk avgrenset minne, paginering, indeksbasert eksakt ID-oppslag, avbrytbare
  bakgrunnstråder og robust feilhåndtering. Mål `instr`/FTS5/indekserte felt
  på representative store datasett før ny søkemotor. Fulltekst av
  dokumentinnhold er ikke en del av første metadataindeks.
- Bevar historiske kilde-/rapportrevisjoner og eksakt objektforekomst;
  ingen automatisk sammenblanding av dupliserte ID-er, flere arkivdeler
  eller flere uttrekk. Innhold uten sikker kobling vises separat.
- Ved behov kan flere autoriserte innsynspakker registreres i en lokal
  lesekatalog, med jobbliste-lignende oversikt over arkiv og revisjon. Ett
  samlet søk på tvers av uttrekk er et senere valg, ikke et krav for å åpne
  én selvstendig pakke. Ingen sentral database er nødvendig for basisinnsyn.

## 8. Tilgang, skjerming og distribuert innsyn

**Skrivebeskyttet GUI er ikke det samme som tilgangskontroll.** Lokale kopier
kan leses med andre verktøy. Hvem som får kopien, hvilke filer og metadata
som følger med, og fysisk lagrings-/tilgangsbeskyttelse er derfor avgjørende.
Skjerming/gradering i Noark-XML er relevant evidens, men ikke alene en
fullstendig eller autoritativ beslutning om dagens innsynsrett.

### 8.1 Intern depotkopi

Behold full original og godkjent intern bevaringssnapshot under depotets
styrte tilgang. Innsynskopi kan ligge på separat administrert lagring eller
være hentet til en autorisert lokal maskin. Ved opprettelse av cache og
indekser gjelder samme tilgangskrav som til de underliggende kildene. Ikke
lagre sensitivt innhold i åpne tempområder, generelle feillogger, GitHub,
DAKM eller uautoriserte eksportmapper. Kryptert lagring/overføring,
tilgangsstyring, cache-livssyklus og lokal sletting av arbeidskopier må
avklares med depotets policy. Ikke love en bestemt krypteringsløsning som
allerede finnes i DWM.

### 8.2 Arkivskaper/eier og andre mottakere

En ekstern kopi kan brukes med samme DWM-versjon eller en dokumentert
kompatibel nyere versjon, uten tilkobling til depotets opprinnelige disk.
Eksporten skal være eksplisitt godkjent for mottaker og formål; full intern
Work kopieres ikke automatisk. Interne faglige vurderinger, brukeridentitet,
interne stier, logger, rapporter og søkeindekser kan inneholde informasjon
som ikke skal følge med.

For avgrenset utlevering skal faktisk pakkede XML-/dokumentfiler, alle
indekser og metadata, treffutdrag, rapporter, logger og cache samsvare med
utvalget. Å skjule en rad i GUI mens XML/SQLite/dokumentet fortsatt ligger i
pakken er ikke sikker avgrensning. Lag separat avledet representasjon og
bygg/filtrer indeks fra det autoriserte innholdet; dokumenter eventuelt
fravær uten å avsløre skjermet tittel eller treffutdrag. Ikke bare filtrer
full intern indeks ved visning. Dersom en trygg avgrenset eksport ikke er
implementert og testet, skal funksjonen være utilgjengelig, ikke tilby
falsk trygghet. Komplett, intern autorisert kopi kan utvikles og testes først.

Distribuerte lokale kopier kan ikke uten videre trekkes tilbake teknisk når
de er overført. Registrer mottaker, autorisert omfang, pakke-ID/revisjon,
manifest og overføringshendelse; avklar videre oppbevaring, eventuell
sletting og ny versjon uten å anta automatisk synkronisering, fjernsletting
eller rettighetsstyring. Ingen automatisk publisering, ekstern deling eller
nettportal er del av denne planen. Avklar rettslig og depotfaglig policy i
institusjonen før distribusjon.

### 8.3 Fil- og pakkesikkerhet

Gjenbruk eksisterende strenge dokumentreferansekontroller. Avvis absolutte
XML-filreferanser i portabelt oppslag, `..`, utrygge Windows-navn,
path traversal, lenker/junctions og utpakkingsangrep; behold eksplisitte
røtter og verifiser at filen ligger innenfor autorisert område. Behandle
manifester, SQLite og arkivinnhold som ubetrodd ved åpning: valider schema,
størrelsesgrenser, hash, støttede formater og sikre SQLite-leseinnstillinger.
XML-parsing uten eksterne entiteter/DTD/nettverksoppslag. Håndter korrupt
indeks og arkivfil uten å starte fremmede programmer eller endre originalen.

## 9. Implementasjonstrinn – kobling til v0.2.7-planen

Ikke utsett all eksisterende faglig utvikling for å bygge en ny, omfattende
innsynsapplikasjon. Bruk den allerede planlagte a45–a52-linjen til å sikre
de relevante felles funksjonene. Egen leveranseplan for komplett portabelt
innsyn må ha egne akseptanseporter. Milepælene INNSYN-01–06 nedenfor er
arbeidspakker, ikke reserverte alpha-numre eller ferdig implementasjon.

| Trinn | Arbeid | Akseptanse / plassering |
| --- | --- | --- |
| INNSYN-01 – verifiser nåsituasjonen | Test A37 hierarki, søk i direkte barn/hele uttrekk/arkivdel, dokumentreferanser, frakoblet Source og gamle indekser. Kartlegg faktiske a44-Work-filer. | a45–a48: utføres som praktisk innsynstest parallelt med navigasjon og faglig gjennomgang. Rett reelle søke-/navigasjonsfeil, ikke anta feil ut fra eldre observasjon. |
| INNSYN-02 – felles lesetjeneste | Avklar lese-API, stabil objektidentitet, dekning av metadata, treff-til-hierarki, dokumentåpning, bakgrunnssøk og cache. | Gjenbruk i a46–a48; første direkte metadata-/dokumentinnsyn fra eksisterende jobb. Ingen ny Noark-kjøring. |
| INNSYN-03 – portabel lesemodus | Åpne Work/manifest direkte uten original jobbliste. Separat skrivebeskyttet økt, eksplisitt Source-binding, flyttet kopi, verifisert indeks og tydelig delvis innsyn. | Prototype/avgrenset pilot kan være del av a51–a52 hvis faglig hovedløp og regresjon er stabile. Ellers neste alpha eller v0.2.8. Må ikke markedsføres som komplett før testet. |
| INNSYN-04 – bevarings- og eksportkontrakt | Fastsett versjonert manifest og konsistent avslutningssnapshot; verifiser den mot eksisterende DIAS-pakkemodul og finaliseringsvalg. Test komplett autorisert lokal kopi. | Eget utviklingstrinn etter avklart INNSYN-03, samordnet med a50s rapport-/bevaringsgrunnlag. Ingen ny pakkemotor. |
| INNSYN-05 – distribuert kopi | Mottakertilpasset innhold, autorisasjon, personvern, separate indeksderivater, dokumentert overføring og offline gjenåpning hos mottaker. | Egen sikkerhets- og depotfaglig beslutningsport. Ikke et krav for ferdig v0.2.7 uten eksplisitt avtale. |
| INNSYN-06 – utvidet innsyn | Intern dokumentviser, mer omfattende relasjonssøk, eventuell fulltekst og fleruttrekkskatalog med målt behov. | Senere delsteg etter verifisert basisinnsyn; ikke obligatorisk fulltekst eller sentral innsynsserver. |

Minste ønskede resultat før v0.2.7 er at eksisterende innsynsfunksjoner
fungerer på de reelle uttrekkene, at søk/innsyn til dokumentfil er tydelig
og at den portable kontrakten er besluttet. En portabel lesepilot er
ønskelig, men full bevarings-/distribusjonsløsning er ikke en påstått
releasefunksjon. Bruker kan prioritere dette annerledes før kodebestilling.
Følg [konsolidert backlog](../plans/DWM-BACKLOG-CONSOLIDATED.md) og de
[54 NAV-punktene](../gui/DETALJNAVIGASJON-OG-INNSYN.md); innsynsdokumentet
gjelder data/tilgang/portabilitet, NAV-dokumentet gjelder forutsigbar GUI.

## 10. Praktiske akseptansetester

Bruk syntetiske testpakker og autoriserte lokale kopier med eksisterende Work,
uten å starte ny validering bare for innsyn. Reelle uttrekksdetaljer og
måleresultater skal ikke inn i repoet. Syntetiske uttrekk i 3.1/4.0/5.0
skal brukes til regresjonstester av struktur og ulike metadata.

| ID | Test | Forventet resultat |
| --- | --- | --- |
| INNSYN-T01 | Åpne Analyse → Arkivstruktur, naviger alle faktisk forekommende nivåer | Hele eksisterende hierarkiet, riktig metadata og forelder; ingen ny kontrollkjøring. |
| INNSYN-T02 | Søk på kjent sakstittel/ID, journalpost, dokumenttittel, filreferanse; sammenlign direkte barn, hele uttrekket og én arkivdel | Forutsigbare treff, korrekt avgrensning, synlig antall og lesbar feilstatus. Retest tidligere rapportert søkefeil. |
| INNSYN-T03 | Finn objekt via treff, dobbeltklikk, vis foreldre, åpne dokumentbeskrivelse/objekt og gå tilbake | Eksakt objekt og bevart søk, filter, valgt treff og kontekst. |
| INNSYN-T04 | Test enkel/gjentatt, manglende eller tvetydig filreferanse, filformat uten PUID | Åpne bare faktisk entydig, autorisert fil; metadata og feilårsak ved manglende fil. Innsyn uavhengig av PUID når kilde er tilgjengelig. |
| INNSYN-T05 | Åpne komplett Work med indeks, koble fra original Source | Historisk metadata-/resultatinnsyn tilgjengelig hvis verifisert; ikke falsk dokumenttilgang. |
| INNSYN-T06 | Kopier autorisert Source + Work + manifest til annen disk, annet katalognavn og annen maskin; behold/endre mtime uten å endre bytes | Portabel lesemodus velger bare kopien; byteidentitet kontrolleres. Ingen manuell omskriving av `job.json`, råmanifest eller historisk vurdering. |
| INNSYN-T07 | Fjern `.n5jobs`; bruk kun pakket Work/manifest | Lesemodus åpner riktig arkiv og rapportrevisjon uten ny kjørbar jobb. |
| INNSYN-T08 | Manglende, inkompatibel, skadet eller ufullstendig indeks | Eksplisitt lokal gjenoppbygging fra tilgjengelig verifisert kilde eller tydelig begrenset innsyn; aldri endre original pakke. |
| INNSYN-T09 | Endret XML-byte, filhash, rapport, manifest, duplisert ID eller fremmed Work | Avvis feil binding og ikke koble historiske registreringer ukritisk. Vis faktisk mangel, ikke 0 treff. |
| INNSYN-T10 | Metadata-only eller avgrenset autorisert kopi; original Source fortsatt montert | Ingen fallback til original disk, ingen utilsiktet tilgang til utelatt dokument/metadata eller sensitivt treffutdrag. |
| INNSYN-T11 | Forsøk å starte, lagre faglig vurdering, reparere, eksportere uten tillatelse eller endre Work fra innsynsmodus | Ingen mutasjon av pakken, ingen skjulte writes; sammenlign SHA-manifest før/etter. Tillatt lokal cache ligger utenfor pakken. |
| INNSYN-T12 | 100k/1m+ objekter, store dokumentfiler, kald/varm åpning, søk og dyp paginering, avbrutt indeksbygg | Mål svartid, RAM, disk og GUI-respons. Komplett søk etter indeksens definerte dekning, ingen delvis indeks markert ferdig. |
| INNSYN-T13 | Arkiver og gjenopprett autorisert snapshot med eksisterende DIAS-løp | Verifiser identitet/manifest, åpne lokalt i DWM uten separat import, behold beslutningsrapport og historikk. Ikke skriv til bevart AIP. |
| INNSYN-T14 | Test distribuert, avgrenset kopi på maskin uten depottilgang | Ingen absolutte sti-/nettverksavhengigheter; kontroller også råfiler, SQLite, rapporter og logger for utelatt innhold. Krever depotets autorisasjon og beslutningsport. |
| INNSYN-T15 | Ny DWM-versjon åpner tidligere eksportert pakke | Bakoverkompatibel lesing eller tydelig støttet gjenoppbygging i cache; tidligere snapshot forblir uendret. |
| INNSYN-T16 | Path traversal, lenke/junction, skadet SQLite, utpakkingsangrep, utrygg dokumenttype | Sperr utrygge oppslag/åpninger uten tilgang utenfor autorisert pakke. |
| INNSYN-T17 | Faglig historikk fra valgt rapport med både direkte og samlingsvurdering | Les relevant autorisert historikk og DAKM-proveniens, ingen statusarv eller ny godkjenning. |

Gjennomføring: registrer status, faktisk testet versjon, kontrollgrunnlag
og eventuelle feil per INNSYN-ID i dette dokumentet ved videreutvikling;
små GUI-forbedringer i [GUI-ToDo](../plans/GUI-TODO.md). Målrettede tester
utvides uten å svekke eksisterende identitets-/integritetskontrakter.
Full `test.bat` på Windows og praktisk bruk må bestå før ny releasefunksjon
er ferdig. Testnavnene i punkt 11 er eksisterende testkode, ikke rapport
om ny testkjøring i denne dokumentasjonsleveransen.

### 10.1 Supplerende a54-akseptanse (ikke gjennomført)

Behold alle INNSYN-T01–T17. I tillegg må felles søk prøves mot hver av de
fire XML-kildene og dokumentfulltekst alene og kombinert, med delvis,
fullført, manglende, opptatt og sperret indeks. Kontroller at treff-enheter,
metadata-/ordsøksemantikk og omfang er tydelige; at usikre koblinger ikke
skjules eller gis konstruert arkivkontekst; at Enter ikke åpner Source-
filvelger; at Vis dokument bruker riktig verifisert fil; og at tilbakeflyt
bevarer søk/filter/side/rad. Ved endret indeks skal treffenes revisjon
forklares og nytt søk være tilgjengelig. Ordinær indeksklargjøring skal ha
forhåndsvisning av kildeinventar, tids-/plassanslag, avbrudd og fortsettelse,
uten å skrive i bevart kopi eller endre tidligere kontrollutfall.
Se GUI-028–034, NAV-19–24 og den konsoliderte a54-planen.

## 11. Kodekart og kilder

Kildegrunnlaget er [DWM på commit ec9b1656](https://github.com/IKAMR/data-workflow-manager/tree/ec9b16567226a36bccea5e452c77584c8dd09350).
Følgende kilder er kontrollert ved denne gjennomgangen:

| Kilde | Relevans |
| --- | --- |
| `app/noark_object_browser_v027_a5.py` (`_root`, `_source`, `_verify_manifest`, `find_cached_index`, `build_object_index`, `object_page`) | Identitet, historisk cache ved frakoblet Source, søk, feltbegrensning, kildehash |
| `gui_qt/noark_object_browser_v027_a5.py`, `gui_qt/workshop_v027_a37.py` (`ObjectBrowserV37`) | Faktisk Qt-navigasjon, direkte og globalt søk, dokumentets mappe |
| `app/noark_navigation_v027_a37.py` (`document_file`) | Dagens dokumentresolver og begrensning ved flyttet Source |
| `app/noark5_document_workbench_v027_a6.py` (`_source_root`, `_run`, `_checked_db`), `app/document_index_v027_a29.py` (`_cached`, `build_document_index`) | Historisk Siegfried-inventar, dokumentindeks og absolutte bindinger |
| `app/document_scope_v027_a29.py`, `app/ks_xml_evidence_v023_a19.py` | Sikker dokumentrot, filreferanser og kildeoppslag |
| `noark5_workflow/core/work_job_store.py`, `app/work_persistence_v018_a10.py` | Gjenåpning av Work uavhengig av opprinnelig jobbliste, men ikke ferdig lesemodus |
| `noark5_workflow/operations/dias_package.py`, `noark5_workflow/analysis/canonical_preservation_v0115_a15.py`, `noark5_workflow/analysis/dias_preservation_link_v0115_a16.py` | Eksisterende DIAS-pakkemotor og evidenskandidat, ikke erstatning med ny innsynspakkemotor |
| `tests/test_v027_a37_navigation.py`, `tests/test_v027_a5_noark_objects.py`, `tests/test_v027_a6_document_workbench.py`, `tests/test_v018_a10_work_persistence.py` | Eksisterende regresjonsgrunnlag for søk, objekter, kilde-/Work-identitet og filreferanser |

Relaterte dokumenter:
[Noark 5-objektnavigasjon](../quality/NOARK5-OBJEKTNAVIGASJON.md),
[kontrollnivåer og dokumentfiler](../quality/NOARK5-KONTROLLNIVAER-OG-FILFORMATER.md),
[lagringsroller](../storage/STORAGE-ROLES.md),
[Work-output](../storage/WORK-OUTPUT-LAYOUT.md),
[finaliseringsutvalg](../storage/WORK-RESULTS-AND-AIC-FINALIZATION.md),
[Source–Work–Storage](../SOURCE-WORK-STORAGE.md),
[Noark-kildepolicy](../NOARK-SOURCE-LIBRARY.md).

Kildeanalysen er rettet mot innsyn, portabilitet og eksisterende
implementasjon, ikke nye normative Noark-regler. Ved videre arbeid med
metadata-/strukturdekning følges den bindende Noark-kildepolicyen: separate
versjoner 3.1, 4.0 og 5.0, konkrete XSD/metadatakataloger fra
`IKAMR/digital-archive-workflow`, KDRS Standard/U1/U2 som historisk
regresjonsgrunnlag og faglig QA ved avvik. Denne planen endrer ingen av
disse kildene. Dagens a44-status er kildekodeverifisert på sentrale
funksjoner, og historiske ZIP-medlemslister er kontrollert. Det er ikke
utført ny kjøring av GUI, full integritetstest av en bevaringspakke eller
praktisk flyttbar/offline innsynstest. Foreslåtte manifestfelt, lesemodus,
innsynskopier, milepæler og mottakerregler er designkrav som må avtales og
implementeres, ikke eksisterende egenskaper.

Aktive tillegg fra a52/a53 er `app/portable_insight_v027_a52.py`,
`app/insight_preparation_v027_a52.py`, `app/document_index_v027_a53.py`,
`app/document_text_v027_a53.py` og tilsvarende Qt-ruter. Se
[Dokumentfulltekst og indeksering](DOKUMENTFULLTEKST-OG-INDEKSERING.md) for
konkret implementasjonsavgrensning og akseptanse.

## A54: felles innsynssøk og fortsatt portabilitetsavgrensning

Ny søkefane kombinerer logisk objekt-, rot-XML- og dokumentindeks, uten å
summere ulike treff-enheter eller endre historisk rapportgrunnlag. Brukeren
velger kilder eksplisitt. Ved bevart kopi velges bare verifisert lagret
metadatarevisjon; flere aktuelle revisjoner krever eksplisitt valg. Ordinær
Work bruker gjeldende registrert Source for dokumentfulltekst; bevart
lesemodus har ingen skrivbar dokumentindeks. Ved frakoblet Source skal
manglende dekning vises som utilgjengelig, ikke som null treff. XML- og
filåpning beholder eksisterende byte-/referansekontroll. Felles søk erstatter
ikke den eksisterende Arkivstruktur-fanen.

A270/A280 og flerjobbklargjøring gjelder ordinær autorisert Work, ikke
bevaringspakker eller automatisk utlevering. Fulltekstsøk i distribuert kopi,
tilgangsfiltrert eksport, felles fleruttrekkskatalog og komplett manifestert
pakke er fortsatt framtidige krav. INNSYN-T01–T17 beholdes; lokal syntetisk
a54-regresjon er ikke full akseptanse av portabelt innsyn.

## A17 – responsivt innsyn

Indeks-/innsynsvinduer og tilhørende ventearbeid vises ikke-modalt i en
eid kjede. Valgt kontekst er fremdeles bundet til opprinnelig jobb,
rapport, Work og eventuelt verifisert Source; å velge en annen jobb i
hovedvinduet bytter ikke datagrunnlag i et åpnet vindu. Underarbeid
beskytter opprinnelsesdialogen og avbrytes før opprydding. Eksplisitte
filvalg og sikkerhetsbekreftelser beholdes. Ingen endring av
portabelt innsynsformat eller integritetskrav.


## A20 – sikker felles filåpning og søkeomfang

Den eksisterende A48 tekstviseren og A52 dokumentkopiviseren deler
verifisert lokal kopiering og eksplisitt programvalg. Støttede typer er
tekst/evidens (inkl. JSONL), PDF og JPEG/PNG/TIFF. DOCX/XLSX med
avgrenset ZIP-containerkontroll kan åpnes som lokal kopi i betrodd
visningsprogram; ingen intern Office-renderer. HTML-rapport vises
passivt med begrenset størrelse uten aktiv lenkenavigasjon eller
eksterne ressurser. Øvrige filtyper viser egenskaper eller sperre; ingen
ukjent binærfil startes. Filhash fra A280 eller dokumentobjekt kontrolleres
før Source-kopi. For registrerte resultater uten tidligere attest
beregnes hash ved åpning; det er ingen historisk integritetsgaranti.
Originalfil sendes aldri til ekstern app. Lokal visningskopi må lukkes
før innsynsvinduet, og oppryddingsfeil varsles. Kopi-integritet er ikke
formatvalidering eller garanti mot skadelig innhold.

Felles søk beholder enheten per kilde. Arkivdel-/nivåfilter gjelder
objekter med faktisk lagret hierarki, og arkivdel for dokumenttreff
krever eksakt dokumentreferanse. Delte filer kan treffe flere arkivdeler
uten å telles flere ganger i samme treffgruppe. XML-felt uten sikker
objektkobling gir ukjent treffantall under arkivdel-/nivåfilter.
Direkte og eksakt overordnet A5/A37-merknadshistorikk leses fra samme
rapportbundne register, uten arv av beslutning. Full relasjon til
samlings- og A50-vurderinger gjenstår. Bevart Work er fortsatt
skrivebeskyttet og dokumentfulltekst/OCR i portabel kopi er senere plan.
