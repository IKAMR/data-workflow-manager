# Dokumentfulltekst og indeksklargjøring

## Avgrensning: A29 og A270/A280

A29 er det eksisterende fil-/PUID-/referanseregisteret, ikke A280
dokumentfulltekst. A270/A280 har egne valg, status, ressursgrenser og
kontrollpunkt. Planlagt nødvendig klargjøring av dokumentregisteret i
a10 skal ikke automatisk aktivere eller bygge disse valgfrie indeksene.
Gjenbruk deres etablerte status-, preflight- og aktivitetsmekanismer der
kontrakten passer. Se [etterarbeidsplan](../workflow/ETTERKONTROLL-OG-EVIDENSAVHENGIGHETER.md).

## A280 – isolerte dokumentlesefeil (v0.3.1-a2)

- Bindingsmodell, indeksnøkkel, inventar, policy, kildevern og
  tidligere vellykkede rader er uendret. Kun kildefilens åpning og
  lesing kan klassifiseres som isolert tilgangsfeil: PermissionError,
  EACCES/EPERM/EBUSY, på Windows WinError 5/32/33. Feil ved
  stat/inventar, manglende fil, enhet, mappe, ugyldig binding,
  midlertidig lokal kopi, Work, SQLite eller diskplass er fortsatt
  stoppfeil. Hvis filsignatur og mappetilgang ikke kan verifiseres,
  stopper også en tilgangsfeil.
- Maksimalt tre forsøk per fil: første forsøk og to nye etter 0,2/0,5 s.
  Avbrudd kontrolleres også i ventetid. Hvert nytt forsøk bruker ny
  avgrenset lokal kopi; ingen delvis hash eller tekst publiseres.
  To påfølgende vedvarende lesefeil kan registreres som utelatelser,
  den tredje stopper før filtransaksjon. Terskelens teller er varig
  (også ved restart) og nullstilles ved neste vellykkede lesing.
  Det er ikke en diagnose av den underliggende lagringsfeilen.
- Isolert endelig lesefeil lagres som eksisterende status error,
  tom SHA-256 og 0 tegn; relative sti og fil-ID fra files, kategorisert
  detalj med feilnummer, WinError, melding, UTC, fase og forsøk.
  read_attempts_a2 journalfører faktisk I/O-feilforsøk (også hvis
  retry lykkes) i samme transaksjon som filresultat, FTS og kontrollpunkt.
  Avbrutt/stoppet fil forblir pending; ikke-committede forsøk har
  ingen varig filstatus, men telles i kjøreloggens innholdsfrie meldinger.
  Ingen kildebytes tilskrives en fil uten fullstendig hash.
- Dokumentstatus: filtrer Fil-/ekstraksjonsfeil, velg rader og
  Klargjør nytt forsøk. Eldre hashbundne utelatelser verifiseres
  byte-for-byte som før. Ny lesefeil uten hash krever samme binding,
  inventar, signatur og mappetilgang; første faktiske hash kan først
  beregnes under ny lesing. Tidligere utfall og forsøk beholdes
  i Work, og de valgte radene blir pending atomisk. Fortsett behandler
  disse og eventuelle øvrige ventende oppføringer, aldri vellykkede rader.
- Gjennomgått inventar er ikke full tekstdekning. Feil/gjenstående
  vises i løpende tellere og verifisert status; kjøreresultat og
  siste preflight skilles. Ved operasjonsstopp vises sist rapporterte
  varige tellere, ikke påstått ny verifisert status. Oppdater status
  for aktuell dekning. Feltdetaljer og historie er lokal Work-data;
  ordinær fremdriftslogg inneholder bare tellere og forsøksnummer.
- Syntetiske Qt-/SQLite-/I/O-regresjoner, native Windows og praktisk
  klientverifisering av eksisterende Work er separate akseptanser.

## A280 – stabil standardpolicy og kontrollpunkt (v0.3.1-a1)

Statusleseren sendte eksplisitt DEFAULT når konfigurert policy var None,
mens ordinær kjøring brukte None. make_plan serialiserte eksplisitt policy
med ekstra felter og a54-v1-markør selv ved samme effektive grenser;
dermed fikk identisk grunnlag to SHA-256-identiteter. Kodefeilen er
reproduserbar med syntetisk grunnlag; konkret klientdatabase må fremdeles
kontrolleres.

- Status, preflight og kjøring bruker kanonisk standardrepresentasjon
  (opprinnelig A53-bindingsformat). Andre reelle policyvalg beholder sin
  identitet. Inventar er fremdeles deterministisk sortert med eksakte
  relative stier og individuelle signaturer; ingen endret Source-regel.
- Ved eksplisitt standardpolicy fra tidligere kode beregnes kun den ene
  eksakte alternative bindingsidentiteten. Finnes akkurat denne og ikke
  kanonisk revisjon, brukes dens opprinnelige bytes og identitet. Full
  binding og dybdevalidering av SQLite, filinventar og FTS-koblinger kreves
  før gjenbruk. To eksisterende likeverdige revisjoner gir sperre, ikke
  automatisk valg, omdøping eller migrasjon.
- Hvis forventet indeks mangler og tidligere indeks/rapportbundet
  kvittering finnes, sperres ordinær preflight og nybygging under
  skrivelås. Eksakt jobb-/rapportkvittering brukes til å sammenligne
  lagret binding, med feltnavn for avvik, ikke dokumenttekst. Ukjent
  eller skadet grunnlag må avklares eksplisitt; den eksisterende,
  lavnivåkontrakten for separate revisjoner beholdes.
- Nåværende verifiserte SQLite-status og kumulativ dekning skilles fra
  hovedjobbens kjøremarkør. Behandlet inkluderer terminale utelatelser;
  med tekst og gjenstående vises separat. Status/forhåndskontroll
  endrer verken Source, indeks eller historikk. Ingen A270- eller
  hovedkontrollomstart. Eksisterende per-fil transaksjon beholdes.
- Syntetisk regressjon: avbrudd, ny åpning, standardpolicy fra begge
  veier, eldre eksplisitt revisjon, korrupt binding, reell policyendring,
  lesende status og fortsatt unike FTS-rader. Test på native Windows
  med eksisterende konsistent Work-kopi er nødvendig før praktisk
  akseptanse. Ingen bekreftet klientportabilitet eller faktisk
  gjenoppretting av den berørte produksjonsindeksen ennå.


## Indekskvitteringskontrakt og lokal feildiagnostikk (v0.3.0-a35)

Syntetisk rotårsak: IndexBatchDialog lagrer MainWindow som attributtet
window. Ved oppstart av et eid undervindu forsøkte wait_dialog å kalle
origin.window(), som derfor ikke var en metode. Kallet lå etter innlegging
i reservasjonsstakken, men før try/finally. Rettet ved å bruke
QWidget.window(origin) og QWidget.window(watched) eksplisitt, med
reservasjon først etter innledende Qt-oppsett. Ingen callable-fallback.
Native regresjon bruker en dialog med nettopp samme attributtkollisjon,
og faktisk kvitteringsknapp både uten og med valgt A280.

Isolert leser og identitetskontroll fra a33 beholdes: maksimalt 1000
oppføringer, ingen ny hashing av Source/rapport/indeks, ingen ny A270.
Historisk A270-teknisk diagnostikk er avgrenset; eldre eller andre
kvitteringer telles med forklaring. Ved overskredet grense vises feil,
ikke ufullstendig historikk som komplett. Aktivitetens målte fremdrift,
fasetider og avslutning logges lokalt; kooperativ A280 og obligatorisk
preflight endres ikke. Bekreft A280 alene, avbrudd/restart/fortsettelse
og praktisk I/O på Windows før akseptanse. Andre tidligere heng har
ikke nødvendigvis samme årsak.

## Kvitteringsoppstart og feildiagnostikk (v0.3.0-a34)

Alle behandlede kvitteringsklikk får en lokal forsøks-ID. Loggen skiller
sperret, startet, faktisk prosessignal, avbrutt, ferdig og feil. Import
og oppstart håndteres før lesing, og gjenstående oppstarts-/IPC-feil
vises med konkret fase og unntakstype, eventuelt modul/errno/WinError
eller exitkode. IPC inneholder ikke rå unntak, stier eller dokumentinnhold.
Ved manglende lesersvar skilles mislykket prosessstart, protokollfeil og
bekreftet avbrudd; prosessreservasjon beholdes til NotRunning.
Isolert, avgrenset Work-lesing, obligatorisk preflight og Source-/Work-
integritetskontrakter er uendret. Ingen ny indeks ved kvitteringsklikk.
Native Qt-regresjon simulerer faktisk klikk og mislykket prosessstart;
praktisk Windows-test og årsaken til den rapporterte a33-feilen gjenstår.

## Indekskvitteringer og kontrollpunkt (v0.3.0-a33)

Kvitteringsvisningen er avgrenset lesing av autoritativ job.json og
noark5_evidence/insight_index_runs (maks. 1000 oppføringer, 1 MB per
JSON-fil), uten rekursiv gjennomgang, Source, rapport-/indeksdatabase
eller indekslås. Lesefaser instrumenteres før potensielt blokkerende
Work-oppslag, jobbidentitet, kataloglisting, kvitteringslesing og
sluttkontroll. Bare valgt UID og eventuell eksplisitt rapportbinding
godtas; lagrede ulike rapportrevisjoner er historikk, ikke nyverifisert
status. Eldre kvitteringer uten a30-diagnostikk, fremmede, ugyldige eller
uleselige kvitteringer telles separat. Ingen automatisk bygging.

a32-sporet hadde avgrenset kvitteringslesing, men gjentatte
Work-oppslag uten fremdriftssignaler og en kooperativ ventetråd.
Eksakt årsak på nettverksdisk er ikke bekreftet. a33 isolerer denne
lesingen i en egen QProcess, som kan stoppes uten å avbryte en
indeksskriver; operasjonskjeden beholdes til prosessen faktisk er
avsluttet. Ingen tvungen QThread-terminering.

A280s eksisterende per-fil SQLite-transaksjon binder filstatus, FTS-rad
og kontrollpunkt atomisk. Avbrudd inne i en fil lar den stå pending;
avbrudd under commit observeres ved neste sikre grense. Ved
transaksjonsfeil rulles filstatus og FTS tilbake. Første publisering
bruker avgrenset Windows-retry med avbrudds-/bindingskontroll og uten
overskriving. Uferdig staging er ikke et kontrollpunkt. Syntetiske
tester kontrollerer samme-klient-fortsettelse, ingen duplikater,
endret Source/policy, feil/avbrudd ved lagring og uendret ordinært
kontrollgrunnlag. Full revalidering før A280 beholdes. Flytting til
annen klient og praktisk ytelse på store uttrekk må verifiseres senere.


## Forhåndskontroll og fremdrift (v0.3.0-a32)

Preflight binder rapport og Work-jobb med eksisterende verifikasjonsregler.
Gjenbruk den allerede fullt verifiserte Source-bindingen fra samme
leseoperasjon; ikke en cache fra forrige åpning. Ved manglende A37
kreves fortsatt verifisert Source. A280 alene bruker inventaret fra
dokumentplanen til anslaget, ikke to like inventeringsløp. Et anslag er
ingen skriveautorisasjon: før faktisk start kontrolleres godkjent
rapport, XML, policy, inventar, diskplass og kontrollpunkt på nytt.
Post-bind SHA-256-verifisering i ordinær Innsyn beholdes.

Hashing rapporterer reelle byte mot filstørrelse, inventar oppføringer
mot ukjent total, SQLite gir avgrensede progress-handler-signaler og
kooperativ avbruddssjekk, ressursberegning sjekker hvert element.
Enkelte OS-kall på nettverksdisk kan ikke avbrytes fra Python; ingen
falsk avbruddsbekreftelse eller destruktiv tvangsavslutning. Full
kryptografisk cache over operasjoner er ikke implementert.

## Lesende indeksstatus og etterarbeid – v0.3.0-a31

Indeksstatus åpner uten avkryssede etterarbeidsoppgaver. En egen
avbrytbar Qt-arbeider undersøker hver valgt arbeidsjobbs registrerte
Work og gjeldende depotrapport. Oppdater status alle krever ikke
avkryssing. Radvalg viser detaljer; Forhåndskontroll valgte beregner
ressursbehov separat. Lukk under lesing avbryter og avventer sikker
arbeideravslutning før dialogen kan slettes eller erstattes.

A270 bruker eksisterende A37-objektgrunnlag og rot-XML-leser: sjekk
rapport-/jobbidentitet, objektindeks, manifest og fullføringsmarkør,
SQLite-hash, tabellstruktur og radtall. Kontroller registrerte
rot-XML-fingeravtrykk før og etter åpning. Vis objekttall adskilt fra
indekserte verdier, bytes og fravær for arkivstruktur, løpende journal,
offentlig journal og endringslogg. Arkivuttrekk.xml inngår ikke.
Dette er teknisk projeksjonsdekning, ikke en garanti om full
verdidekning eller faglig godkjenning. Dersom Source er frakoblet,
kan et kompatibelt historisk grunnlag være lesbart, men ikke
verifisert mot dagens Source. Avvik og skadet/ufullstendig artefakt
skal ikke presenteres som tilgjengelig.

A280 vurderes separat med sin eksisterende inventar-/rapport-/policy-
binding og lesende SQLite-kontroll. Dersom ingen dokumentindeks
finnes, kreves ikke dokumentinventering; A270 kan brukes alene.
Ingen nye indekser, Source-endringer, eller endringer av lagrede
kontrollresultater ved statuslesing. Statusobservasjoner kan lagres i
klientlokal cache, aldri som godkjenningsgrunnlag. Avkryssing og
eksplisitt bekreftelse er påkrevd for etterarbeid; gjeldende
forhåndskontroller og skrivesperrer beholdes.

A31 skiller identitet (job-ID, vedvarende UID, Source/Work, plan og
policy) fra visningsdata (radvalg, autosave, etikett, fremdrift).
Kontrollpunkt kontrolleres ved skriving. Faktisk endret binding må
undersøkes på nytt; observasjoner fra gammelt grunnlag forkastes.
Teknisk A270-diagnostikk eksporteres bare etter forhåndsvisning og
eksplisitt valg av ny lokal fil utenfor de registrerte Source/Work-
mappene; bruk a30-tillattfeltskjema. Ingen arkivverdier, ID eller stier
i eksporterte felt.

Praktisk akseptanse: åpne en allerede fullført A270 og kontroller
at status er verifisert uten ny hovedkjøring. Test metadataoppslag
lokalt, med kjent verdi, og at A280 ikke er nødvendig. Kontroller
Analyse, Resultat og Kvalitetssikring. Gjenta åpning/lukking og lukk
under statuslesing; kjør native Qt-testene på Windows.

## A270: kapasitet, publisering og diagnostikk – v0.3.0-a30

Den tidligere grensen på 20 000 000 metadatafeltrader var samlet for
fire rot-XML-typer, ikke per fil. Radkapasitet følger nå SQLite INTEGER
PRIMARY KEY (2^63−1), og reell kapasitet begrenses blant annet av plass,
SQLite-versjon og filsystem. Feltstier (32 768 tegn), enkeltverdier
(2 000 000 tegn), XML-dybde (128), objekttype (250 tegn) og sikker
parserkonfigurasjon beholdes. Objektindeksen har fortsatt sin eksisterende
avgrensede, markerte visningsprojeksjon; rot-XML-indeksen avkorter ikke
verdier for å komme under en grense. Ingen normative Noark-regler endres.

SQLite-cache er avgrenset til ca. 32 MiB, midlertidige SQLite-tabeller
legges på disk, og inntil 10 000 nye rader per fase inngår i en
staging-transaksjon (sluttindeksbygging kommer i tillegg). En
generasjon blir tilgjengelig først med ferdig database og komplett
manifest. Kontroller skjema, radantall, feltstikobling, SQLite quick_check
og SHA-256. Behold gammel komplett generasjon og ordinære kontrollresultater.
Arbeidsflytfortsettelse fra feilet A270 innebærer bare A270 og eventuelt
senere valgte deljobber. Verifisert ferdig objekt-/rot-XML-indeks kan
gjenbrukes; staging-batcher er ikke checkpoint for ny prosess. A31
følger opp robust livssyklus og gjenopptak. Ingen Source-skriving.

Kjent rot-XML-omfang er arkivstruktur.xml, loependejournal.xml,
offentligjournal.xml og endringslogg.xml. Kontrollinventar kan omfatte
flere XML-typer, blant annet arkivuttrekk.xml. Tallene har ulike omfang
og objekter og metadatafelt er ulike telleenheter. Ved ukjent total:
vis målt antall, rate og tid; ikke konstruer prosent eller ETA.

Grensefeil angir kode, fase, numerisk grense, målt teller og kjent
XML-type. Ny A270-kvittering i Work (noark5_evidence/insight_index_runs)
inneholder separat teknisk diagnostikk. Forhåndsvis lokalt:

```bat
py -m app.index_diagnostics_v030_a30 "sti-til-indekskvittering.json"
```

Legg eventuelt til `> teknisk-diagnostikk-a30.json` for å lagre en ny fil
utenfor Source. Tillattfeltskjemaet ekskluderer fritekst, dynamiske stier,
identifikatorer, arkivinnhold og ukjente/nøstede verdier. Bare eksplisitt
valgte tekniske data eksporteres; vurder resultatet før deling.
Ingen automatisk oversending. Vanlig intern Work-kvittering skal ikke
forveksles med denne delbare varianten. GUI-eksport er planlagt i a31.

Test: grenseverdier på/over, flere filer, tidligere generasjoner,
disk-/minnefeil, avbrudd, nytt forsøk med bevart A260-grunnlag og
sensitive syntetiske markører. Stor syntetisk test kan kjøres med
`DWM_A30_LARGE_ROWS=20000001` som miljøvariabel; vanlig regresjon
bruker 200 000 rader. Praktisk Windows/SMB-akseptanse gjenstår.

## Ressursplan og indeksstatus i v0.3.0-a19

A270 og A280 er registrerte, valgfrie deljobber. De historiske a53-avsnittene
nedenfor beskriver utgangspunktet. Nye jobber kan ha ingen, én eller begge
indekser. Planen følger jobben. Ved fortsettelse ligger den fast, og bare
gjenstående trinn fra lagret posisjon inngår i startanslaget. Etter A260
henter full undersøkelse grunnlaget fra det tilhørende utkastet og manifestet.
Ved manglende eller endret binding vises en sperre. A280 trenger A37 selv
når A270 er valgt bort. Ferdige kontroller kan suppleres via separat etterarbeid.

### Undersøkelse før start

- **Rask vurdering** måler rot-XML og ledig plass. Den kan kontrollere inntil
  10 000 kjente dokument- og mappesignaturer per jobb i samme økt. Ved
  manglende eller større grunnlag vises ukjent dokumentanslag. Ingen ny
  gjennomgang av dokumentmappene starter her.
- **Full undersøkelse** går gjennom XML først, deretter valgte dokumentfaser.
  Jobb-UID, Source, Work, profil, status, kontrollpunkt og Work-historikk
  avgrenser gjenbruk. Fil- og mappesignaturene kontrolleres på nytt. Endret
  dokumentpolicy krever nytt dokumentanslag. Rapportbundne restanslag
  kontrolleres på nytt hver gang. Avbrudd beholder fullførte delanslag.
- Størrelser og ledig plass er målt. Tid, sluttstørrelse og ekstra plass er
  beregnede intervaller. Per volum summeres Work-behov, største samtidige
  tempbehov og reserve. Ufullstendig grunnlag gir ukjent total. Ved journal
  som krever gjenoppretting er resttid ukjent og plass beregnes konservativt.
  Direkte start gjør det mulig å gå til motorens ordinære gjenoppretting.
- En undersøkelse gir aldri skrivetillatelse. Identitet, rapport, Source,
  ledig plass og kontrollpunkt kontrolleres ved faktisk indeksstart.

### Valg og kjøring

Ved ordinær start følger alle valgte jobber den bekreftede planen. Sperre i
den samlede planvurderingen krever avklaring. Startmodus for ordinær kjøring
lagres lokalt per jobblistesti. Separat etterarbeid har eget lokalt modusvalg.
Valgte A270/A280 i etterarbeid endrer ikke hovedjobben eller kontrollresultatet.

| Startmåte i etterarbeid | Virkning |
| --- | --- |
| Gjennomgå før start | Forhåndskontroll viser anslag og sperrer. Brukeren godkjenner før utførelse. |
| Automatisk | Etter én bekreftelse kontrolleres hele utvalget. Jobber som består kontrollen, kjøres i rekkefølge. |
| Direkte | Etter én bekreftelse kontrolleres hver jobb rett før den kjøres. |

De to siste startmåtene viser sperre per jobb og fortsetter med uavhengige
jobber. Gjentatt Work-mål sperrer begge forekomstene. Feil i en deljobb
stopper neste indeksoperasjon for samme jobb. Avbryt stopper køen ved sikkert
kontrollpunkt. Nettverks-I/O kan forsinke stopp.

Setup-grensene på klienten brukes ved undersøkelsen og bindes til kjøringen.
Standardgrensene er 128 MiB per fil, 2 000 PDF-sider, 2 millioner tegn,
48 MiB DOCX-XML, 45 sekunder, 768 MiB prosessminne, 500 000 oppføringer,
dybde 64 og 64 MiB diskreserve. En eksplisitt endring av indekspolicy og ny
A280-kjøring gir egen revisjon der tidligere utelatelser kan vurderes på nytt.
Fortsett på samme revisjon behandler kun ventende filer. Selektivt nytt
forsøk på terminale utelatelser med uendret policy gjenstår.

### Status og sporbarhet

Klienten lagrer inntil 5 000 observasjoner i egen
`diagnostics/index_observations.sqlite` under DWM-brukerområdet. Identiteten
omfatter UID, Work-sti, indeksoperasjon, rapporthash, revisjon, policy og type
observasjon der disse er kjent. Siste observasjon leses inn ved åpning og
merkes historisk. Kjøreutfall, lagret deljobbstatus og faktisk tekstdekning
vises separat. Ved endret policy eller frakoblet Work må brukeren kontrollere
status på nytt. Ingen bakgrunnsskanning eller automatisk gjenoppbygging.
Uleselig lokal status hindrer ikke ordinær kontroll. Detaljer kan inneholde
lokale stier og feilmeldinger. Behandle databasen som lokal diagnostikk.

Work beholder kjørelogg og indekskvitteringer. Nye målinger angir nybygg,
fortsettelse eller gjenbruk, tidsanslag, medgått tid for denne kjøringen,
anslått sluttstørrelse og faktisk indeksstørrelse. Tiden inkluderer kontroll
og oppslag. Faktisk indeksstørrelse omfatter ferdig eller delvis database,
uten måling av høyeste midlertidige diskbruk. Kvitteringene inneholder ikke
ekstrahert dokumenttekst. Eksisterende kvitteringer omskrives ikke.

## Formål og plassering

A53 utvider ordinært Innsyn med en separat, frivillig dokumentfulltekstindeks.
Metadataetterarbeidet i A52 beholdes. Dokumentfulltekst startes ikke ved åpning
av et uttrekk, ved vanlig metadataindeksering eller ved ordinær Noark-kontroll.
Bevart, portabel lesemodus har fortsatt ingen skrivehandling. Den nye indeksen
er en avledet, lokal arbeidsindeks, ikke en formell kontroll eller godkjenning,
ny normativ Noark-regel, AIP, mottakerfiltrert innsynspakke eller fulltekstserver.

### Anbefalt fremtidig arbeidsflyt (forslag, ikke registrerte deljobber i a53)

| Fase | Operasjon | Valg |
| --- | --- | --- |
| A100–A190 | Tekniske kontroller | Uendret |
| A200–A260 | Eksisterende evidens, rapporter og KS-utkast | Uendret |
| A270 (foreslått) | Klargjør metadataindekser til innsyn | Valgfri per uttrekk/kjøreprofil; A250-rapport og riktig XML |
| A280 (foreslått) | Klargjør dokumentfulltekst | Separat eksplisitt opt-in per uttrekk; gjenbruk A37, uavhengig av rot-XML-fulltekstindeksen |
| A900 | Eksisterende pakkeoperasjon, når valgt | Ikke automatisk utlevering eller inkludering av indeks |

A270/A280 er foreløpig reserverte forslag i denne dokumentasjonen, ikke nye
oppføringer i `workflow_dependencies_v022_a7`, operasjonsregister eller
kjøreprofiler. Den fremtidige integrasjonen må gå gjennom eksisterende API,
registrert operasjon, normal logg/PREMIS, avbrudd og fortsettelse, med egen
fremdrift og uendret teknisk kontrollutfall. A280 må kunne avbrytes uten å
ødelegge A250/A260, starte disse på nytt eller gjøre ferdig kontroll til
mislykket validering. Ingen gammel jobbliste eller hovedjobbcursor migreres i a53.

I a53 velger brukeren ett uttrekk i Innsyn eller i eksisterende «Legg til /
kjør deljobb på nytt»-dialog og åpner den separate dokumentindekseringsoppgaven.
Statusvinduet viser lagret kontrollpunkt, Start/Fortsett og Avbryt. Dette er en
individuell, eksplisitt etterarbeidshandling, ikke automatisk batchplanlegging.
Fra arbeidsjobbinnsyn uten aktiv jobbliste er samme handling tilgjengelig i
innsynsvinduet. Innlesing av den fysiske dokumentlisten alene ekstraherer ikke
tekst. Brukeren bekrefter før skriving og ekstraksjon.

## Separate indekser og omfang

| Indeks | Grunnlag | Rolle |
| --- | --- | --- |
| A37-objekter | Arkivstruktur.xml, eksisterende rapport-/kildebundet projeksjon | Hierarki, metadata, dokumentobjektreferanse |
| A52-rot-XML | Arkivstruktur, løpende/offentlig journal, endringslogg når de finnes | Skalarverdier og attributter, gjentatte/nøstede felt |
| A53-dokumentfulltekst | Fysiske filer i den entydige DOKUMENT/DOKUMENTER-mappen ved registrert XML | Dokumentinnhold, én treffrad per fysisk fil, med eksakt kobling til dokumentobjekt der den kan påvises |

A53 krever en ordinær Work-jobb, eksakt valgt depotrapport og A37-indeks,
rapportbundet arkivstruktur-SHA og registrert Source. Gjenbruk av tidligere
A37 er mulig. Ved manglende objektindeks kan brukeren uttrykkelig bygge den
før dokumentindeksen. Dokumentfulltekst avhenger ikke av Siegfried/PUID, nye
Noark-tester eller at alle fysiske filer har entydig XML-referanse. Det fysiske
inventaret kan avvike fra antall dokumentobjekter eller tidligere PRONOM-
inventarer. Ingen kobling ved likt filnavn, tittel eller antatt system-ID.

Søk viser lagret ekstrahert tekst, ikke original dokumentlayout eller en
påstand om kontrollert nåværende filinnhold. Ved dokumentåpning kontrolleres
aktuelle dokumentbytes mot indeksens SHA-256, deretter gjenbrukes A52s
strengere XML-/dokumentkopikontroll. Flere eksakte dokumentobjekter kan velges
av brukeren. Uten sikker kobling kan indeksert tekst leses, men originalfilen
åpnes ikke automatisk. A52s dokumentviser har fortsatt bare støtte for et
avgrenset sett PDF-, bilde- og tekstfiltyper; DOCX-innholdet kan leses som
indeksert tekst i a53 uten å starte Office.

## Filtyper og ressursgrenser i første implementasjon

- PDF: pypdf leser tekstlaget, uten OCR eller forsøk på å dekryptere filer.
- DOCX: ordlyd fra dokument, fot-/sluttnoter, topp-/bunntekster, uten å følge
  relasjoner, eksekvere makroer, pakke ut ZIP-medlemmer eller lese innebygde
  filer. Ikke komplett gjengivelse av skjema, tegninger, tabeller eller layout.
- TXT, CSV, TSV, LOG, XML, JSON, MD: leses som tekst (UTF-8/BOM, UTF-16 med
  BOM, kontrollert Windows-1252-reserve). XML/JSON i dokumenttilfanget er tekst,
  ikke ny XML-/Noark-validering.
- DOC, ODT, XLS/XLSX, PPT/PPTX, RTF, skannede bildeformater, arkivfiler og andre
  typer har ikke dokumentfulltekststøtte i a53. Filtypevalg er etter endelse,
  ikke en ny PRONOM-identifikasjon. Ikke støttet er ikke lik teknisk feil.

Grensene er foreløpige, eksplisitte utviklingsvalg: maks 500 000 oppføringer
(inkludert mapper under inventering), mappedybde 64, maks 128 MiB per dokument,
2 000 PDF-sider, 2 millioner ekstraherte tegn, 48 MiB ukomprimerte utvalgte
DOCX-XML-deler, 45 sekunder per tekstprosess og overvåket RSS-grense 768 MiB.
SQLite FTS5 og allerede deklarerte lxml, pypdf og psutil brukes; ingen ny
installasjonsavhengighet. Ved manglende avhengighet vises eksplisitt feil før
indeksen startes. Ingen automatisk OCR eller dokumenttypekonvertering. Store
filer, kryptert innhold, tomt tekstlag, parserfeil, timeout, avgrenset tekst og
blokkerte stier er separate statuser. Grensene er ikke brukerinnstillinger
ennå. Timeout og andre terminale utelatelser prøves ikke automatisk på nytt
ved Fortsett. Avbrutt, uferdig fil derimot blir ventende og behandles på nytt.

## Lagring, kontrollpunkt og integritet

`app/document_index_v027_a53.py` lagrer i
`noark5_evidence/insight_document_text_v027_a53/<sha256-identitet>.sqlite`.
Identiteten inkluderer modell/ekstraksjonspolicy, Work-jobb-UID, eksakt rapport
og XML, A37-databasehash, eksplisitt Source-rot og dokumentinventarets
relative stier og filsignaturer (størrelse, mtime, dev, inode, ctime).
Flyttede eller endrede inventarer får ny indeksidentitet; tidligere database
overskrives ikke. Den aktuelle filens SHA-256 beregnes ved lesing. Dette er
ikke en kryptografisk reattestering av alle dokumentfiler før hvert søk;
inventarsignaturen er operativ endringsdeteksjon, ikke bevis på ekthet.

- Én fysisk fil eller blokkert oppføring per inventarrad; blokkert mappe er
  ikke antall ukjente filer inni den. Ingen traversering gjennom lenker,
  junctions, reserved names eller utrygge stier.
- SQLite FTS5 lagrer tekst; filstatus, hash, teksttegn, varighet og årsak
  lagres sammen med filen. Hver ferdig behandlet fil har én atomisk transaksjon
  med både tekst og status. Inndata og kontrollpunkt verifiseres ved Fortsett.
- Ved brukeravbrudd beholdes fullførte transaksjoner. Under ekstraksjon stoppes
  og ventes tekstprosessen inn; aktuell fil forblir ventende. Under nettverks-
  I/O kan en pågående blokklesing måtte returnere før avbrudd registreres.
- Per-Work OS-lås hindrer to skrivere. Ved prosesskrasj frigis låsen av OS;
  lagret `running` behandles som fortsettbar. SQLite rollback-journal
  gjenopprettes ved eksplisitt Fortsett, ikke ved lesing. Søk bruker read-only
  tilkobling uten endringer av indeks. Ingen søk mot en uavklart journal.
- Fullført betyr alle inventaroppføringer behandlet/klassifisert, ikke at alle
  har søkbar tekst. Søk i en stoppet indeks er mulig og merkes delvis.
- Original Source, rapport, A37-indeks, `.n5jobs`, teknisk kjørestatus,
  vurderingsregistre og historiske resultater skal ikke endres.

Søk er ordsøk (alle angitte ord) eller eksakt ordfrase, ikke vilkårlig
FTS-syntaks fra bruker. Unicode61 med diakritikkbevaring. Treff er dokumenter,
ikke antall ordforekomster. Treffutdrag og tekstvisning er lokal, ren tekst.
Ingen skjulte nettverksoppslag eller dokumentfulltekstekstraksjon ved søk.
Den aktive arbeidsindeksen er ikke et signert/pakket bevaringsmanifest.
Portabel fulltekstlesing, revisjonsvalg av gamle dokumentindekser og
mottakerfiltrert eksport er egne fremtidige akseptanseporter.

## Løpende status og kapasitet

Statusvinduet viser behandlet/total, antall med søkbar tekst, avgrenset tekst,
ventende, ikke støttede, tomme, krypterte, for store, feil, timeout og sperrede
oppføringer; aktuell fil; brukt aktiv tid; fysiske byte, leste byte,
ekstraherte tegn og hoveddatabasens størrelse. Inventering og SQLite-
kontrollpunkt gir egen faseindikasjon når ferdige tall ikke er kjent.
Status beholdes per indeksrevisjon. Diskreserve kontrolleres før lesing og
skriving; midlertidige filer og journal kan kreve ekstra plass utover målt
SQLite-størrelse. Aktiv tid omfatter behandlingsfasen, ikke ventetiden mens
oppgaven er stoppet. Ved brå prosessavslutning kan tidsmålingen siden siste
kontrollpunkt gå tapt. Ingen falsk ETA fra metadataindeksering.

### Målegrunnlag og syntetiske regneeksempler

Praktisk metadataetterarbeid i a52-fix1 har klargjort flere valgte uttrekk
med gjenbruk av objektindeks der mulig. Dokumentfulltekst i a53 har vist
løpende status, avbrudd, søk i delvis indeks, fortsettelse og fullføring.
De faktiske uttrekksmålingene, filidentitetene og søkeordene er lokale
arbeidsdata og skal ikke publiseres i repoet. Full a53-test er verifisert i
[testrapporten](../test-results/v0.2.7-a53.md): 5585 kjørt, 5535 bestått,
50 hoppet over og ingen feil. Praktisk omstart før fortsettelse, dokumentåpning,
søk etter fullføring og større dokumenttilfang gjenstår.

**Syntetisk måling (kun lokal rot-XML-test):** 125 001 metadatafelt fra
5 599 660 XML-bytes, SQLite 11 452 416 bytes, 0,823 sekunder for bygg og
verifisering. Delstrengssøk 0,039 sekunder ved 25 000 treff. Dette gjelder
ikke A37-bygg, nettverksdisk eller dokumentfulltekst og er ingen
kapasitetsgaranti.

**Konstruert regneeksempel, ikke en faktisk måling eller et uttrekk:**
Anta en testfixture med 1000 dokumentoppføringer, 2 GiB dokumentfiler,
300 sekunder aktiv tid og 12 MiB ferdig fulltekstindeks. Anta dessuten
at 950 oppføringer har tekst, 40 ikke har tekst og 10 har ustøttet format.
Da er alle 1000 behandlet, men 95 prosent søkbare. Eksempelet sier ikke at
filer uten tekst nødvendigvis er skannet. Det er ikke en prognose for
produksjonsuttrekk. Med samme rent hypotetiske gjennomsnitt blir 5000
oppføringer ca. 1500 sekunder (25 minutter) og 60 MiB sluttindeks.
Ved en stopp etter 400 ferdige oppføringer er 600 ventende; ved uendret
hastighet er resttiden ca. 180 sekunder. Måling av sluttindeks er ikke
måling av toppforbruk, andre revisjoner, metadataindeks, journal eller
lokale kopier. Ingen fast ratio eller dette eksempelets rater skal brukes
som hardkodet standard for appen.

Mål faktisk Windows-/disk-/nettverksytelse før flerprosessoptimalisering,
OCR og bruk på store uttrekk. Én overvåket prosess per fil gir avbrudd og
ressursbegrensning, men også oppstarts-/transaksjonsoverhead. Originalfiler
leses i avgrensede midlertidige kopier; normal avslutning rydder kopien.
Hard prosesskrasj kan etterlate midlertidige filer. Tekstindeks og kopier
kan inneholde skjermede opplysninger og må beskyttes som kilden;
prosessovervåking er ikke en sikkerhetssandbox. Ingen automatisk deling eller
kopiering til bevaring/AIP. Se [portabelt innsyn og bevaring](PORTABELT-INNSYN-OG-BEVARING.md).

### a54 – ressursforhåndskontroll og felles indeksvalg (krav, ikke implementert)

Indeksering er en separat arbeidsoppgave. Før brukeren velger start eller
fortsettelse skal DWM kartlegge hva som faktisk skal leses og skrives, uten
ny Noark-kontroll eller fulltekstekstraksjon bare for å lage et estimat.

1. Per valgt jobb: vis de fire rot-XML-filenes faktiske tilstedeværelse og
   størrelser, total XML-bytes, komplett/manglende/utdatert indeks per familie,
   antall A37-objekter og XML-felt der grunnlaget finnes. Manglende fil eller
   uavklart grunnlag vises som slikt, ikke som 0 bytes/0 treff.
2. Dokumentinventar: gjenbruk riktig verifisert A140-inventar når det finnes;
   ellers eksplisitt, avbrytbar inventering av eksakt DOKUMENT/DOKUMENTER med
   undermapper. Ikke gå gjennom lenker/junctions eller hele uttrekket.
   Vis faktisk filantall og bytes, støttede/ikke støttede typer og størrelses-
   fordeling, over gjeldende ressursgrense, kjente tekst-/OCR-begrensninger.
   Filendelse/PUID sier ikke hvor mye tekst en fil faktisk inneholder.
3. Egen avkryssing per jobb for A270 metadata og A280 dokumentfulltekst.
   Vis gjenbruk, ferdige og ventende oppføringer, nybygging/ny indeksrevisjon,
   forventet tillegg til eksisterende indeksplass. Ikke omskriv eldre
   indekser eller ferdige hovedjobber automatisk. Vis valgte operasjoner,
   avhengigheter og hvilke kilder som mangler før bekreftelse.
4. Estimat per indeks: bruk sammenlignbare observerte målinger av tid,
   filantall, XML-/dokumentbytes, ekstraherte tegn, format/type, ekstraksjons-
   policy/versjon, lokal eller nettverks-I/O og faktisk indeksbytes. Skill
   inventering, kald nybygging, validering av gjenbruk og restarbeid. Ved
   manglende eller svakt grunnlag vis «ukjent» eller et tydelig grovt intervall
   med målegrunnlag, ikke eksakt ETA. Ny prøveekstraksjon krever eget valg.
5. Disk: kontroller ledig plass på Work og lokal midlertidig disk/cache; vis
   estimert sluttstørrelse, ekstra diskreserve for journal, midlertidige
   dokumentkopier og toppforbruk, og begrensninger ved store filer eller
   flere valgte jobber. Ikke bland sluttindeksens størrelse med nødvendig
   ledig plass. Utilstrekkelig reserve skal gi tydelig sperre eller stans
   ved sikkert kontrollpunkt etter eksisterende sikkerhetsregler.
6. Fortsettelse viser dokumenter som gjenstår, verifisert kontrollpunkt,
   forventet resttid/-plass og akkumulert aktiv tid. Oppdater estimatet
   fortløpende fra faktiske behandlingsmålinger; vis ukjent når I/O eller
   uavklart grunnlag gjør estimatet upålitelig. Lagre relevante aggregerte
   målinger per jobb/indeksrevisjon i Work, uten sensitiv dokumenttekst i
   generell kapasitetsstatistikk. Bruk dem ved senere forhåndskontroll.

### a54 – én felles søkearbeidsflate i Innsyn (krav, ikke implementert)

Brukeren har i a53 måttet åpne særskilt Dokumentindeksering for fulltekstsøk.
Dette skal erstattes av en felles søkeinngang (fra aktiv jobbliste eller
ordinær Work), uten å fjerne eksisterende objekt-, XML- og FTS5-lesekjerner.
Behold også særskilt lesemodus for bevart kopi. Indeksstyring hører primært
hjemme i etterarbeid/Kjøredetaljer; Innsyn kan vise status og gi en tydelig
vei til klargjøring, uten å starte en indeks ved vanlig søk eller ved Enter.

- Ett søkefelt og synlige avkryssinger: arkivstruktur/metadata, løpende
  journal, offentlig journal, endringslogg, dokumentinnhold. Samlet valg av
  metadata kan styre de fire XML-kildene. Vis tilgjengelighet og faktisk
  dekning ved hvert valg, også mangler, stoppet/delvis, ikke støttet, tom,
  opptatt eller sperret. Ikke la valgt utilgjengelig kilde fremstå som null
  treff. Tilgjengelig delvis indeks skal kunne søkes uten å fullføre først.
- Skill tekst-/delstreng-/eksakt feltverdisøk i XML og struktur fra dokument-
  ordsøk/eksakt ordfrase. Vis aktuell semantikk og omfang, inkludert nivå- og
  arkivdelfiltre bare der kildekobling er dokumentert. Ikke anta at
  journalfunn, uavklart dokumentfil eller flertydig referanse er i valgt
  arkivdel. Forklar om en kilde ikke kan avgrenses som ønsket.
- Felles treffoversikt med kilde og antall per treff-enhet (objekter,
  metadataforekomster, dokumenter). Skill A37 og rot-XML-projeksjonens
  overlapp; ingen dobbelttelling eller summering som unike dokumenter.
  Vis dokumenttittel, saksnummer/mappeID, journalpost/registreringsID,
  arkivdel, filreferanse og utdrag der eksakt kildekobling finnes.
  Flere referanser og manglende kobling må kunne undersøkes eksplisitt.
- Dobbeltklikk/Enter på treff skal ha forutsigbar detaljhandling; eksplisitt
  Vis dokument/Vis XML-linje/Vis i arkivstruktur, les indeksert tekst,
  vurderingshistorikk og tilbake til samme søk/filter/side/rad. Dokument-
  åpning beholder A52/A53s integritetskontroll og midlertidige kopi; ingen
  automatisk åpning av utrygg fil, kjøring eller endring av Source.
- Kilde og integritet samler tekniske stier, revisjoner og SHA; vis lesbar
  arkividentitet og tilgjengelighet først. Drabar splitter, felles lagret
  panelorientering og skjermtilpasning. Status-/ressursdetaljer kan åpnes
  uten å fortrenge søkeresultater. Bevar søkeord ved oppdatering av indeks,
  men merk/ugyldiggjør gamle treff og gi tydelig nytt søk. A53 viser tom
  treffliste etter Start/Fortsett/fullføring; ikke registrert som bekreftet
  søkefeil. Ved manglende dokumentindeks er deaktivert felt korrekt, men
  årsaken må være synlig. A53 sperrer også søk under kjørende tekstjobb og
  uavklart journal; eventuell samtidig lesing krever egen sikkerhets-/låstest.

Felles søk er ikke en ny valideringsmotor eller automatisk tilgangsfiltrering.
Portabel fulltekst, OCR, mottakerfiltrering, full samlingshistorikk og komplett
bevaringsmanifest er fortsatt egne arbeidspakker. Se GUI-028–034,
[NAV-kravene](../gui/DETALJNAVIGASJON-OG-INNSYN.md) og
[portabelt innsyn](PORTABELT-INNSYN-OG-BEVARING.md); tidligere mål og
sikkerhetskontrakter i disse dokumentene gjelder fortsatt.

## Akseptanse og videre arbeid

1. Åpne en syntetisk eller autorisert lokal jobb fra aktiv jobbliste; kontrollér at dokumentoppgaven står som
   ikke startet før eksplisitt valg. Ingen ny Noark-kjøring.
2. Start, se løpende teller og aktuell fil, avbryt mens det fortsatt er
   ventende oppføringer. Les lagret tekst, søk i delvis indeks.
3. Lukk DWM, start på nytt, åpne samme jobb. Fortsett fra lagret kontrollpunkt;
   tidligere fullførte dokumenter skal ikke ekstraheres på nytt.
4. Kontroller dekning/utelatelser og at 100 prosent behandlet ikke betyr 100
   prosent søkbar tekst. Test faktisk dokumentkobling og åpning av støttet fil.
5. Test ved større dokumentinventar, avbrutt langsom fil og krasj, endret
   inventar, reell diskplass, Windows-path aliases og nettverkslagring.
6. Prioriter samlet søk, forhåndskontroll og integrasjon av eksplisitte
   A270/A280 i normal kjøreprofil og Kjøredetaljer etter kontrollert test av
   runner-/logg-/checkpointkontrakt. Metadataindeksering og dokumentfulltekst
   velges individuelt per jobb; ferdige kontrollresultater, historisk status
   og opprinnelig jobbliste skal beholdes. Stopp/fortsettelse av A280 må ikke
   gjenta A100–A260. Test ny kjøreprofil, eksisterende jobb, flere jobber,
   stopp under behandling, omstart, gjenstående jobb og separat logg/PREMIS.
7. Retest felles søk med metadata alene, dokumenter alene og kombinasjon,
   alle fire XML-familier, delvis/manglende indeks, null treff og uavklart
   avgrensning, Enter/Søk, eksakt ordfrase, flere referanser, korrekt
   treffkontekst, dokumentåpning, tilbakeflyt og uendret kildehash.
8. a54: avklar og test validerte ressursgrenser i Setup (GUI-034),
   blant annet filstørrelse, sideantall, tekst-/DOCX-XML-størrelse, tids-/
   minnegrense, inventar og diskreserve. Vis aktiv policy før start og
   fortsettelse; endret policy gir dokumentert ny revisjon eller eksplisitt
   kompatibilitetskontroll, ikke stille gjenbruk. Vurder eksplisitt retry av
   terminale feil, større formatdekning, OCR og separat bevaringsmanifest. Ikke
   utvid distribuert innsyn før egne tilgangs- og sikkerhetsporter er oppfylt.

Kode: `app/document_text_v027_a53.py`, `app/document_index_v027_a53.py`,
`gui_qt/document_index_v027_a53.py` og A52s eksisterende Innsyn-/etterarbeids-
ruter. Tester: `test_v027_a53_document_index.py`,
`test_v027_a53_document_gui.py`. Ny milepæl er a53; tidligere planlagt
GUI-konsolidering flyttes til a54, foreløpig release-kandidat til a55.
Utviklingsplanen utvides med felles søk, ressursforhåndskontroll og
kjøreprofilintegrasjon som beskrevet over; del opp ved behov fremfor å
lukke uprøvde krav.

## A54: implementasjon av felles søk og valgfri arbeidsflyt

`app/insight_search_v027_a54.py` bruker eksisterende A37/A52/A53-grunnlag
uten fysisk sammenslåing av databaser. Treff grupperes per kilde og enhet
(objekt, XML-felt, fysisk fil). Dokumenttreff kobles via eksakt lagret relativ
referanse til verifisert dokumentrot og faktiske forfedre, aldri ved lik tittel.
Flere referanser vises separat; originalfilåpning går via eksisterende
bytekontroll og verifisert midlertidig kopi. Ingen fulltekst i bevart lesemodus.
Rot-XML-treff får ikke konstruert arkivdel-/saks-/journalidentitet.

`app/index_preflight_v027_a54.py` kartlegger XML-filer, dokumentinventar,
filendelser, størrelser, gjeldende kontrollpunkt, Work- og tempplass. Anslag
uten tidligere måling er brede, deklarerte planleggingsantakelser, ikke
kapasitetsgarantier. Ved tilstrekkelig grunnlag i samme indeksrevisjon brukes
faktisk tid og indeksstørrelse med et bredt intervall for gjenstående arbeid.
Ekstra Work-plass inkluderer anslag for transaksjonsbehov; største dokument
og resultatbuffer inngår i tempanslaget. Ledig plass og reserve kontrolleres,
og godkjent inventar kontrolleres igjen før flerjobbstart. Ingen OCR eller
lesing av dokumenttekst i forhåndskontroll. Målinger mellom ulike uttrekk er
ikke automatisk kalibrert. Bevar lokale målinger utenfor repoet.

`app/index_batch_v027_a54.py` klargjør valgte jobber sekvensielt med separate
metadata-/dokumentvalg. Dokumentkontrollpunktet beholdes ved stopp. Ny
klargjøring gjenbruker tidligere ferdig arbeid der grunnlaget samsvarer;
rot-XML-indeksen publiseres bare komplett, ikke som filvis kontrollpunkt.
Historisk kontrollstatus og jobblister endres ikke av dette etterarbeidet.

A270 `prepare_noark5_metadata_index` og A280
`prepare_noark5_document_index` er registrert i Noark 5-profilen og
operasjonskatalogen. Begge er valgfrie etter A250/A260; A280 krever ikke
A270. Egendefinerte profiler har separate valg. Innebygde profiler beholdes
uendret. Operasjonene binder eksakt A250-rapport via A260s utkast og
SHA-bundne eksportmanifest, og avviser fremmed Work-/Source-identitet.
Standard executor-kontrakt for resultat, status og PREMIS benyttes i koden;
full kjøring via den faktiske runneren og begge modi er en åpen akseptanseport.

**Avgrensning av evidensetterbehandling (a54-fix1):** A270/A280 inngår i den
ordinære arbeidsflytens avhengighetsrekkefølge, men ikke i den automatiske
A210–A260-reparasjonskjeden etter en separat teknisk kontroll. Dette gjelder
også når indeksoperasjonene inngikk i en tidligere fullført arbeidsflyt.
Ikke valgte indekser er ikke manglende obligatorisk etterbehandling. Et nytt
rapportgrunnlag må fortsatt samsvare med den kilde- og rapportbundne
indeksrevisjonen; tidligere indekser gjenbrukes ikke som gjeldende uten
samsvar. Ny indeksklargjøring krever eksplisitt start. Ved eksplisitt
fortsettelse av et eldre a54-etterbehandlingskontrollpunkt fjernes valgfrie
indeksoperasjoner fra ventende/utsatt/ikke-konfigurert reparasjonsliste;
fullførte deljobber og tidligere historikk beholdes. Ingen automatisk
migrering ved åpning av jobblisten.

`app/index_policy_v027_a54.py` validerer fil-/side-/tekst-/XML-/tids-/RAM-
grenser, inventar, dybde og diskreserve. Setup kan justere innenfor angitte
sikkerhetsgrenser; parserens maksimale fil-, XML- og tekstgrenser økes ikke.
Uendret default beholder a53-indeksidentitet; annen policy skaper ny indeks
og lar tidligere revisjon ligge. Ingen automatisk gjenforsøk av terminale
utelatelser. Se GUI-029–034 og konsolidert backlog for praktisk akseptanse.


### A55 – separat indeksstatus og ordinær kjøreproveniens

A270 og A280 vises separat i den eksisterende jobblisten og i Enkel-modus.
Visningen er et tidsstemplet øyeblikksbilde fra eksplisitt kontroll, ikke en
kontinuerlig disk- eller nettverksmåling. Åpning, jobbskifte og GUI-timer
starter ikke indeksering. `Oppdater status alle` kontrollerer også jobber som
ikke er krysset av for kjøring. Frakoblet eller manglende grunnlag må ikke
presenteres som null treff. A280 ferdig betyr behandlet inventar, ikke at alle
filer inneholder søkbar tekst. En indeksrevisjon med utelatelser merkes som slik.

Etterarbeid bruker eksplisitt valgt og verifisert Work/rapport, autoritativ
jobb-UUID og registrert Source. Forhåndskontroll, valgt scope og dokumentpolicy
må stemme ved start; en endret indeksbinding krever ny godkjenning. Flerjobb
kjører A270 og A280 som separate operasjoner gjennom eksisterende LocalExecutor
med vanlige subjob-runlogger, råresultater og operasjonshistorikk. En feil stopper
neste indeksoperasjon for samme jobb, ikke øvrige uavhengige jobber; avbrudd
stopper køen. Individuelle ordinære Innsyn-start benytter samme utførelsesvei.
Den ordinære runnerens workflow-operasjoner bruker fortsatt A260s rapportpin.

En liten, append-only kvittering under `noark5_evidence/insight_index_runs/`
knytter run-ID, operasjon, rapporthash, indeksrevisjon, policy og aggregerte
resultater sammen. Kvitteringen er en Work-resultatlenke, ikke dokumenttekst,
ny godkjenning eller selvstendig bevaringsvedtak. Eksisterende PREMIS-sink
bruker DIAS-eventtype Creation ved vellykket ny indeks, ikke ved ren gjenbruk.
Avbrudd og feil forblir synlige i teknisk kjøre-/operasjonshistorikk. Avbrutt
A280 beholder dokumentkontrollpunktet. Hovedjobben og tidligere kontrollresultater
omskrives ikke. Historiske indekser uten ordinær kjøreproveniens får ikke
oppdiktet historikk. Eldre rapport- og indeksrevisjoner beholdes.

Native Qt, ordinær runner med faktisk A250/A260 og full Windows-regresjon må
fortsatt aksepteres; de syntetiske integrasjonstestene er ikke et reelt uttrekk.


## Tidlig kjøreplanlegging og kapasitet (a58)

A270/A280 er separate, eksplisitte deljobbvalg etter A250/A260 og før
pakking. `app/run_planning_v027_a58.py` bruker registrert Source og fysisk
inventar fra A53, XML-rotfilene fra A52 og anslagsfunksjonene fra A54.
Den tidlige kontrollen krever ingen rapport eller Work-indeks og leser ikke
filinnhold. Den er en planleggingsobservasjon, ikke en attestasjon av Source,
fulltekstsøkbarhet, PRONOM-format eller normativ dekning. Manglende/tvetydig
Source, for stort inventar eller utilgjengelig volum skal ikke vises som null.

A270-estimat omfatter bredt XML-/objektindeksgrunnlag; A280 viser tillegg for
fysiske tekstkandidater. A280 alene belastes også det brede XML-anslaget fordi
A37 kan måtte bygges. Uten målt grunnlag brukes dokumenterte intervaller fra
A54, ikke en garanti eller målt produksjonsrate. Ved sekvensiell flerjobbkjøring
summeres ekstra Work-plass, mens midlertidig plass er største samtidige behov
på hvert volum; diskreserve legges til per volum. Øvrige kontrollresultater,
rapporter og pakker kommer i tillegg. Fortsettelse fra eksisterende kontrollpunkt
bruker ordinær rapportbundet ressurskontroll, ikke en tvungen ny fullindeks.
A54/A55 verifiserer faktisk rapport, kilde, inventar, policy og kapasitet på nytt
når A270/A280 skal starte; ingen tidligere godkjenning overstyrer dette.

Planleggeren er felles for begge modi; avkrysset jobbomfang gjelder kun
planendringen, ikke sletting eller automatisk kjøring. Egendefinert profil er
mal for nye planer. Jobber med tidligere kjørestatus eller historikk må bruke
separat etterarbeid. Den nye API-kommandoen validerer hele utvalget før
endring av minnet; eksisterende jobbliste-/Work-lagring beholdes. Ved lagringsfeil
kan endrede minneplaner være dirty og må lagres på nytt; ingen kjøring skal
startes på grunnlag av en rapportert lagringsfeil. Ingen flerfiltransaksjon over
uavhengige Work-mapper påstås. Ressursanslag i GUI er sist undersøkt i økten,
ikke en permanent indeksstatus eller kontinuerlig diskovervåking.


## Oppfølging av ressurspolicy og startdialog (GUI-035/036)

Åpne krav GUI-035 (Setup-policy), GUI-036 (startdialog) og GUI-037
(responsiv, fasevis undersøkelse og avbrudd), registrert 2026-12-06 etter a58. Dette beskriver kontrakten; a59-implementasjonen og begrensninger er dokumentert nedenfor.

### Tidlig ressursundersøkelse: Setup og gyldighet

Setup > Indeksering skal ha én validert, varig innstilling med tre valg:

| Valg | Ved ordinær enkelt-/flerjobbstart |
| --- | --- |
| Automatisk hvis ikke allerede gyldig undersøkt manuelt (standard) | Gjenbruk komplett og gyldig manuell undersøkelse for aktuelt omfang; ellers undersøk på nytt. |
| Ikke kjør automatisk | Ingen automatisk tidlig inventering; manuell undersøkelse er fortsatt tilgjengelig. Vis eksisterende gyldig anslag eller «Ikke undersøkt». |
| Alltid kjør automatisk | Ny tidlig undersøkelse av aktuelle jobber før godkjenning, også etter manuell undersøkelse. |

Manuell undersøkelse må ha entydig jobbliste-/jobbidentitet, eksakt eller
fullstendig dekkende omfang, Source-/Work-tilknytning, gyldig inventargrunnlag,
kjøreplan, relevante policyvalg, tidsstempel og kjøregenerasjon. Endring i
jobblisten (til/fra jobb, omfang, konfigurasjon), ny jobbkjøring, også avbrutt,
eller relevant endring i kilde, Work eller ressursgrunnlag ugyldiggjør
undersøkelsen. Ikke gjenbruk en ufullstendig, avbrutt eller feilet undersøkelse
som gyldig for hele omfanget. En fullført metadatafase kan fortsatt være
komplett for A270 selv om A280-fasen ble avbrutt; se GUI-037. Dette unntaket
gjelder bare faktisk ferdig, fortsatt gyldig delgrunnlag med entydig omfang. Ved usikker identitet, etter omstart uten verifiserbart grunnlag
eller usikker endring i inventaret skal den betingede standarden undersøke
på nytt. Bruk en konservativ gyldighetsmodell fremfor å stole på filnavn,
GUI-rad eller gammel ledig-plass-verdi. Gjenbruk sparer full tidlig inventering,
men må ikke hoppe over aktuell kontroll av ledig plass og andre sikkerhetssperrer.

Dette gjelder den **tidlige planleggingsundersøkelsen** fra a58. Innstillingen
skal ikke slå av ordinær preflight, Work-/Source-vern, krav til eksakt
rapport-/indeksbinding, oppdatert kapasitet eller øvrige a54/a55-kontroller
ved faktisk A270/A280. Ingen start med indeksering uten nødvendig godkjenning.
Ukjent anslag må ikke presenteres som null eller dokumentert sikker kapasitet.

### Felles startbekreftelse

Bruk eksisterende kjøreplanlegger og preflight-kjede i begge modi. Vis hvilke
jobber og ordinære deljobber som skal kjøres, per-jobb A270/A280, og om den
tidlige undersøkelsen utføres automatisk, gjenbrukes fra manuell kontroll,
eller ikke utføres. Vis status, tidspunkt, inventeringsarbeid, beregnet
intervall for tilleggstid og ekstra Work-/tempplass, aggregert kapasitet per
volum, samt ukjent grunnlag og sperrer. Behold separate plan- og indeksstatus.
Ved nytt eller ikke undersøkt grunnlag, tilby manuell undersøkelse i dialogen.
Inventering skal ha synlig fremdrift og avbrudd uten at jobber startes
automatisk. GUI-037 skiller avbrudd av valgfri undersøkelse fra avbrudd av
hele startforespørselen; etter sikkert stopp kan operatøren uttrykkelig
godkjenne en kjøring uten utelatte indekser.

- «Kjør med indeksering» godkjenner bare de A270/A280 som eksplisitt er valgt
  for de aktuelle jobbene. Vis lagrede valg som utgangspunkt, ikke automatisk
  avkrysning av nye indekser. Krev minst ett valgt indeksarbeid for dette valget.
- «Kjør uten indeksering» starter de ordinære kontrollene uten A270/A280 i den
  godkjente nye kjøreplanen; senere indeksering kan velges separat som etterarbeid.
  Vis og bekreft eventuell nødvendig lagret planendring før kjøring. Valget
  skal ikke endre profilmal, uvalgte jobber eller tidligere historikk. Ikke
  endre allerede påbegynt arbeidsflyt eller nullstille kontrollpunkt for å
  utelate indekser; fortsettelses-/etterarbeidskontrakter beholdes.
- «Avbryt» starter ingenting. Endringer i plan som ikke er bekreftet skal
  ikke bli lagret. Oppstart med gammel godkjenning etter endret scope avvises.

Akseptanse: alle tre Setup-valg, lagring/omstart, gyldig og ugyldig manuell
undersøkelse (inkludert ufullstendig flerjobbomfang og ny jobbkjøring), start
med/uten indekser og avbrudd i begge modi. Kontroller eksplisitt at obligatorisk
preflight ikke omgås. Sammenlign estimerte og faktiske lokale tids- og
plassmålinger uten å publisere produksjonsdata i repoet. Ingen endring av
normativ Noark-validering eller indeksrevisjoner bare fordi denne tidlige
planleggingspolicyen endres.


### GUI-037 – Tidlig dialog, fasevis fremdrift og avbrudd

Kontrakt registrert i a58, implementert i a59 med praktisk akseptanse åpen. Gjelder vanlig start av én/flere
jobber i Enkel og Avansert modus samt manuell ressursundersøkelse.

- Åpne felles start-/planleggingsdialog før inventar-I/O. Utfør eventuell
  langsom Source-inventering i avbrytbar bakgrunnsarbeider, ikke GUI-tråden.
  Samme Setup-policy fra GUI-035 avgjør om automatisk arbeid trengs.
  Ved gjenbruk eller deaktivert automatikk vises korrekt status uten ny
  inventering. Ingen indeksbygging eller dokumenttekstlesing skjer her.
- Undersøk først XML-/metadataomfang for alle aktuelle jobber, deretter
  dokumentmapper for aktuell dokumentundersøkelse. Registrer identitet,
  policy, kompletthet, tidspunkt og gyldighetsgrunnlag separat per jobb
  og fase. Vis fase, aktuell jobb / samlet jobbantall, fortløpende antall
  undersøkte filer, byte og medgått tid. Bruk ubestemt fremdrift når totalen
  er ukjent; ikke krev en ekstra full skanning bare for å få prosent/ETA.
  Anslag for resterende tid vises kun når grunnlaget forsvarer det.
- Under dokumentfasen kan operatøren velge å fortsette, eller avbryte
  dokumentundersøkelsen og kjøre ordinære kontroller med bare A270 for
  uttrykkelig valgte, egnede jobber. Fullførte, fortsatt gyldige
  metadataanslag beholdes i dialogen. Ufullstendig dokumentinventar merkes
  «Avbrutt / ikke ferdig undersøkt»; ikke bruk det som komplett kapasitet,
  gyldig manuelt A280-grunnlag, attestasjon eller ferdig indeksstatus.
- Under begge faser kan operatøren avbryte valgfri ressursundersøkelse og
  velge «Kjør uten indeksering», eller avbryte hele oppstarten. Det første
  utelater begge A270/A280 i den bekreftede nye kjøreplanen. Det siste
  starter ingenting. Også «kun A270» er et uttrykkelig startvalg, ikke et
  automatisk valg bare fordi metadatafasen er ferdig. Vis og bekreft
  konsekvens for utvalg og lagret kjøreplan i tråd med GUI-036. Ikke endre
  profilmal, uvalgte jobber, historikk eller eksisterende kontrollpunkt.
- Avbrudd er kooperativt: signaliser stopp, vis «Avbryter …» og avslutt
  den aktuelle inventararbeideren ved sikkert kontrollpunkt. Ikke vent på
  resten av dokumentinventaret. Under pågående OS-/nettverks-I/O kan
  sikker avslutning ta tid; ikke lov øyeblikkelig avbrudd av blokkert I/O.
  Etter stopp kan den bekreftede ordinære jobben starte så snart vanlig
  preflight er godkjent. Ingen konkurrerende inventar-/kjørearbeider,
  dobbel start, bruk av gamle svar eller stille automatisk ny inventering
  av samme fase etter operatørens uttrykkelige utelatelse i denne
  startforespørselen. Endret identitet/scope krever ny godkjenning.
- Hoppet-over indeksarbeid kan senere velges som ordinært A270/A280-
  etterarbeid. Ved faktisk indeksstart gjelder fortsatt alle rapportbundne
  sikkerhets-, kilde-, policy- og kapasitetskontroller. Valgfri tidlig
  undersøkelse kan ikke overstyre ordinær lagrings-/sikkerhetssperre.
  Gjenbruk av komplette metadataanslag gjelder bare innen gyldig scope
  og kjøregenerasjon som beskrevet i GUI-035; ny jobbkjøring ugyldiggjør
  tidligere planleggingsgrunnlag.

Akseptanse: én og flere jobber, begge modi, alle tre Setup-policyer,
metadata ferdig for hele omfanget før dokumentfase, langsom skanning med
ukjent total, avbrudd midt i dokumentfase med bare A270, avbrudd under
metadata- og dokumentfase med ingen indekser, full avbryt, fortsatt full
undersøkelse, endret scope, sen arbeiderrespons, gjentatt startklikk og
ordinære sikkerhetssperrer. Sjekk at utelatte indekser ikke starter, at
fullførte anslag ikke blandes med avbrutte delresultater, og at ordinær
start uten A280 ikke avhenger av ferdig dokumentinventar. Ingen ny
Noark-regel eller indeksrevisjon innføres av denne planleggingskontrakten.


### Implementasjon og grenser i a59

- `app/resource_survey_v027_a59.py` eier policyen (`noark5_early_inventory_policy`),
  hel jobbliste-/kjøregenerasjon, fasevis inventar og gjenbruk. Verdiene er
  `conditional` (default ved fravær), `never` og `always`. Ukjent verdi
  avvises ved kjøring/lagring; Setup lar operatøren rette den. Innstillingen
  inngår ikke i indeksens policyfingeravtrykk.
- `inspect_metadata` leser bare registrerte rot-XML-størrelser og
  lagringskapasitet, `inspect_documents` leser bare navn/stat fra eksplisitt
  dokumentmappe. Første fase fullføres for alle nye aktuelle jobber før
  dokumentfasen. Eksisterende a53-inventar får valgfrie observasjons- og
  målecallbacks; ordinær indeksering beholder den tidligere kontrakten.
- Manuelt grunnlag oppbevares i den kjørende GUI-økten, ikke som godkjenning
  i `.n5jobs` eller en ny Work-fil. Eksakt liste/scope, relevante Setup-verdier,
  kjøreplan, API-generasjon og observerte Work-historikkstier må samsvare.
  Komplett fase registrerer tidsstempel og signaturer for rot, besøkte
  mapper (også tomme), ordinære filer og XML. Utrygg eller usikker observasjon
  kan ikke gjenbrukes. Ved gjenbruk verifiseres kjente signaturer **og**
  direkte mappenavn/filnavn i omfanget, også i tidligere tomme mapper.
  Windows/nettverksdisk kan beholde mappetidsstemplet ved nye filer;
  medlemskontrollen avdekker dette uten ny beregning av ressursanslag,
  sortering/inventarhash eller dokumenttekstlesing;
  ny ledig diskplass hentes. Dette kan fortsatt ta tid på stort/tregt volum,
  men er avbrytbart. Ingen løfter om deteksjon av innholdsendring som beholder alle
  observerte signaturer og navn; faktisk A270/A280 beholder eksakt rapport-/kildebinding.
  Ingen gjenbruk på tvers av omstart uten nytt grunnlag. Etter avbrutt
  dokumentfase er bare ferdige, verifiserbare metadata-/dokumentfaser
  tilgjengelige; ikke-ferdig fase får ukjent anslag og avbrutt-status.
- `gui_qt/run_planning_v027_a58.py` er fortsatt felles inngang for manuell
  planlegger og ordinær start. Dialog før inventar, én QThread, måle- og
  fasesignaler, ukjent total (ubestemt fremdrift) og løpende medgått tid.
  Et uttrykkelig startvalg under skanning ber om kooperativt stopp;
  tråden må være ferdig før lagring/bekreftelse og eksisterende runner.
  Ingen automatisk ny skanning etter stopp. «Kjør kun valgt A270» bevarer
  bare eksplisitt valgte A270; hvis ingen A270 er valgt, stopp undersøkelsen
  og velg de ønskede jobbene før start. «Kjør uten indeksering» fjerner
  begge fra bekreftet ny plan. Endring lagres før ordinær preflight og
  opplyses uttrykkelig; den reverseres ikke automatisk ved avbrutt ordinær
  preflight. Historisk/påbegynt plan kan ikke endres her; bruk fortsettelse
  eller etterarbeid. Kun ordinære nykjøringer får nytt tidlig inventar ved
  fortsettelse; eksisterende kontrollpunkt bruker ordinær kontrollvei.
- Ved `never` kjøres ingen automatisk Source-verifisering. Uten manuell
  undersøkelse i startdialogen er tidlig anslag uttrykkelig ukjent, men
  eksplisitt startvalg er tilgjengelig; obligatoriske lagrings-/sikkerhets-
  kontroller for ordinær kjøring og faktisk indeksstart gjelder uansett.
  Etter en manuell, ufullstendig undersøkelse må bruker enten fullføre
  nødvendige faser eller utelate de berørte indeksene. Ved kjent sperre
  kan bare en plan uten den sperrede valgfrie operasjonen godkjennes her.
- Praktisk akseptanse er ikke lukket: native Qt på Windows, alle Setup-valg
  etter omstart, faktiske store uttrekk, signatur-/cachekostnad, I/O-avbrudd,
  plass per volum og ordinær flerjobbrunner. Samme 37 GUI- og 54 NAV-krav.


### a62 – robust dokumentinventar og tydelig feildiagnostikk

Praktisk flerjobbtest av a61: dokumentfasen ble sperret tidlig med en
melding som ikke skilte endret mappe fra sti-/lenkeavvik. Metadataanslag
var tilgjengelige. Konkret årsak på Windows-volumet er ikke bekreftet.

Inventaret bruker samme kanoniske Source-anker for alle relative navn.
Alternative oppløste stier godtas bare med entydig fysisk mappeidentitet
for rot og tilhørende komponenter; lenker/junction og omfang utenfor
registrert dokumentmappe avvises. En endret fysisk mappeidentitet sperrer.
Ved tidlig inventering kontrolleres en avvikende stat-signatur ved én ny
avbrytbar enumerering av den aktuelle mappen, avgrenset til opprinnelig
antall oppføringer. Med identisk barneliste, uendrede filsignaturer og
kjent, uendret fysisk mappeidentitet kan et ferskt anslag vises med
merknad. Ustabil mappesignatur markeres som ikke gjenbrukbart grunnlag;
manuell dokumentundersøkelse må da gjentas. Endret innhold, manglende
identitet, utrygg sti eller avbrudd gir ikke ferdig dokumentanslag.
Stabile mapper enumereres fortsatt bare én gang. Filfingeravtrykk,
indeksidentitet og rapportbundet sikkerhetskontroll ved faktisk A280
endres ikke. Ingen dokumenttekst eller Source-skriving ved inventering.

Akseptanse: syntetiske mappe-/stialiasavvik, endret fil eller barneliste,
lenker og junctions, avbrudd og oppføringsgrenser; kontroller at ferske
anslag ikke blir gyldig manuelt gjenbruksgrunnlag ved ustabile signaturer.
Retest på aktuelt Windows-volum og begge modi før praktisk lukking.


### Praktisk oppfølging etter a62 – anslag mot faktisk bruk

Automatisk tidlig inventar for en flerjobbstart er praktisk observert
fullført uten sperrer etter a62. Årsaken til den tidligere Windows-feilen
er ikke endelig isolert. Ikke forveksle dette med verifisert indeksbygging
eller tekstdekning. GUI-041–043 gjelder lesbarhet; GUI-031 omfatter fortsatt
ressursmåling og kalibrering.

For praktisk akseptanse, behold sammenligningsgrunnlaget fra den godkjente
startdialogen (omfang, indeksvalg, policy, tidspunkt, intervaller og
volumfordeling). Sammenhold med faktisk A270- og A280-kjøretid og ekstra
Work-plass for samme jobb og indeksrevisjon. Bruk eksisterende logger,
indeksstatus og kvitteringer når de dekker målet; marker ellers ukjent og
registrer manglende målegrunnlag som åpent krav. Skill mellom:

- tidlig inventartid, ordinær kontrolltid og faktisk indeksarbeidstid;
- nybygg, gjenbruk og avbrutt/fortsatt indeksarbeid (aktiv tid og ventetid);
- permanent indeksstørrelse, netto ekstra Work-plass og midlertidig
  plassbehov per volum; toppbehov måles bare dersom grunnlaget finnes;
- inventerte fysiske filer, kandidater, behandlede dokumenter, faktisk
  søkbar tekst og utelatelser; fullført er ikke lik full tekstdekning.

Vis intervaller som estimater, ikke garantier. Vurder avvik fra intervallet
og kalibrering med flere sammenlignbare målinger og dokumenter begrensningene.
Reelle uttrekksmålinger beholdes i autorisert lokal arbeidsdokumentasjon
utside repository. I repoet beholdes krav, metode og syntetiske tester.
Ingen endring i sikkerhetssperrer, ressursgrenser, indeksbinding eller
kjørelogikk følger av denne dokumentasjonsoppfølgingen.


## Videre arkitekturkrav: adaptiv ressurs- og ytelsesstyring (YT-01–08)

Planlagt funksjonalitet, ikke implementert i a62. Tidlige intervaller i
`index_preflight_v027_a54.py` er 0,5–30 MiB/s for A270 og 0,1–2 s/fil
samt 2–50 MiB/s for A280. Restarbeid kan estimeres fra samme indeksrevisjons
faktiske kontrollpunkt. `run_planning_v027_a58.py` kontrollerer kapasitet
per volum. Dokumentekstraksjon bruker systemets tempområde; varige
SQLite-transaksjoner ligger i Work. Medium og målt diskytelse inngår ikke
i det tidlige tidsanslaget.

### 1. Ressursmodell og måling (YT-01/02)

- Registrer Source, Work og temp separat. Identifiser volum, kapasitet,
  medium (HDD, SSD, NVMe der kjent), transport (USB, lokal buss, nettverk),
  CPU og tilgjengelig RAM. USB er ikke ensbetydende med HDD. Håndter
  alias, monteringspunkt, samme volum og ukjent fysisk lagringsgrunnlag.
  Skill detekterte, brukerangitte og faktisk målte verdier.
- Frivillig, tids-/plassavgrenset, avbrytbar måling av lese-/skriveytelse,
  småfilkostnad og transaksjonskostnad. Ingen skriveprøve i Source.
  Syntetisk skrivemåling kun i eksplisitt godkjent scratch; lesetest i
  Source krever eksplisitt valg og skal ikke gjennomlese hele uttrekket.
  Rydd kun egne testfiler. Ingen endring av originaler eller resultater.
- Merk metode, tidspunkt, volum-/maskinidentitet, prøvestørrelse og
  usikkerhet, inkludert varm OS-cache kontra kald lesing. Ugyldiggjør
  målingen ved endret relevant maskin-/volumoppsett eller utgått gyldighet.
  Bruk konservativt reserveanslag ved ukjent, feil eller avbrutt måling.
  Målegrunnlag holdes separat fra a59s inventargyldighet og fri diskplass.

### 2. Adaptive anslag og erfaringsgrunnlag (YT-03/04)

- Estimer separat XML-lesing/parsing, dokumentantall/-bytes, kandidat- og
  formatmiks, ekstraktoroppstart, hashing/kopiering, SQLite/FTS-bygg og
  varig transaksjonsskriving. Flaskehals kan ligge i Source, Work, temp
  eller CPU. Samordne belastning på samme volum. Ikke estimer fra nominell
  diskhastighet alene; PDF med tekstlag og skannet PDF er ulike tilfeller.
- Behold intervaller og forklar grunnlag. Historikk fra sammenlignbare
  maskiner/volumer, deljobber, policy-/ekstraktorversjoner, formatmiks og
  arbeidsmengde kan kalibrere anslag. Små eller utdaterte datasett gir bred
  usikkerhet. Under kjøring oppdateres resttid fra faktisk gjennomstrømning
  og fullførte oppgaver, uten å endre godkjent kjøreplan.
- Bevar godkjent forhåndsanslag per jobb/A-ID/revisjon. Sammenlign faktisk
  aktiv tid og veggklokketid, dokument-/I/O-mengde, varig indeksstørrelse,
  netto ekstra Work og toppbehov i Work/temp der målt. Skill nybygg,
  gjenbruk, avbrudd/fortsettelse, feil og utelatelser. Ukjent er ikke null.
  Lokal målehistorikk inneholder ikke dokumenttekst eller unødige
  person-/arkivdata, sendes ikke ut automatisk. Repo-fixtures er syntetiske.

### 3. Lokal ytelsesprofil i Setup (YT-05, GUI-044/045)

| Profil | Planlagt policy |
| --- | --- |
| Automatisk (standard) | Velg konservativt etter kjente ressurser, målt ytelse og ledig kapasitet; vis effektivt valg. |
| Treg disk / ekstern USB / nettverk | Begrens samtidig I/O og unødig omlesing, vurder lokal scratch. |
| Lokal SSD / NVMe | Tilpass I/O og cache etter måling, ikke bare diskklasse. |
| Høy ytelse – RAM | Eksplisitt opt-in til avgrenset rask mellomlagring når ledig RAM tillater det. |
| Egendefinert | Validerte minne-, cache-, arbeider-, temp-, diskreserve- og målingsvalg. |

Egne valg: bruk valgt lokal SSD til mellomlagring, juster resttid fra
målt hastighet, frivillig ytelsesmåling. Vis effektiv profil, grunnlag,
usikkerhet og begrensninger i kjøreplanlegger/startdialog i begge modi.
Lagre lokalt i Setup; ikke endre .n5jobs, gjenbrukbare kjøreprofiler,
A270/A280-opt-in eller faglige regler ved profilbytte. Kjøreprofil beskriver
*hva* som skal kjøres; ytelsesprofil *hvordan* ressursene disponeres.
Eksisterende GUI-035-policy for tidlig inventar holdes separat.

### 4. SSD/RAM og varig kontrollpunkt (YT-06/07)

- Valgfri lokal SSD/NVMe til scratch/temp utenfor Source og bevart Work.
  Kontroller tilgang, sikkerhet, kapasitet, diskreserve og rydding.
  Beregn kostnad ved kopiering og publisering tilbake til Work; ikke
  flytt originaler eller eksisterende Work automatisk. Ingen dokumenttekst
  til uautorisert mellomlager. Ved manglende plass: sikker reserve eller
  tydelig sperre, aldri omgå lagringskontroll.
- Start med avgrensede XML-buffere, SQLite-cache og eventuell mmap.
  Mål gevinst og samlet prosessminne. RAM-staging/RAM-disk er en egen
  valgfri pilot, ikke varig indeksplassering. Bruk faktisk ledig minne,
  ikke totalminne alene; behold reserve til OS, GUI og andre prosesser.
  Avgrens samlet cache og samtidighet mot budsjett, unngå swapping/OOM.
  Ved minnepress: kontrollert diskbasert reserve og synlig status.
- Behold varig SQLite-indeks og rapportbundet kontrollpunkt i riktig Work.
  Fullførte transaksjoner må være varige før ferdigmarkering. Ikke
  senk eksisterende `synchronous=FULL`-garanti bare for hastighet.
  Eventuell stagingpilot må definere identitets-/hashverifisering,
  kontrollpunkt og atomisk publisering på målvolumet; rename mellom
  volumer er ikke en atomisk flytting. Behold tidligere gyldig revisjon.
  Ved avbrudd, diskfull, strømbrudd eller tap av RAM kan bare ubekreftet
  mellomarbeid gå tapt. Rydd egne scratchdata sikkert og fortsett fra
  siste gyldige kontrollpunkt. Varig indeks, rapporter, historikk og
  Source/Work-binding må ikke avhenge av at RAM-data finnes.
- Rene ytelsesvalg skal ikke unødig endre indeksidentitet. Endringer i
  ekstraksjon, dekning, faglig policy eller resultatintegritet følger
  eksisterende versjonert binding. Behold sikkerhets-/ressursgrenser;
  endret minne- eller arbeidergrense krever validert samlet budsjett.

### 5. Felles DWM-modell og akseptanse (YT-08)

Prioriter A270/A280, deretter Siegfried (A140), XML-/XPath-jobber og andre
operasjoner. Mål flaskehals før parallellisering. Avgrens arbeidere og
samtidig I/O mot samlet RAM, CPU og volum. Behold runner, avhengigheter,
stopp/fortsett, resultat/proveniens og historikk. Ingen nye faglige regler.

Akseptanse med samme syntetiske grunnlag på lokal SSD/NVMe, treg ekstern
lagring og nettverk; samme/ulike Source-/Work-/tempvolumer, varm/kald
cache, ulike XML-/dokumentmengder og formatmiks; ukjent/utdatert måling,
omstart, lavt RAM, diskfull, avbrutt benchmark, workerstopp og stagingfeil.
Sammenlign korrekthet, dekning, målt tid/plass og sikker gjenoppretting
med referansekjøring. Test begge modi og at bruker kan kjøre uten
frivillig benchmark. Ingen universell hastighetsgaranti. Godkjenn måling
og adaptive anslag før SSD-/RAM-pilot; alle YT-01–08 er åpne.

### A280 – fremdriftskontrakt og milepæler (a64)

- Inventering/klargjøring er ikke kjent filfremdrift. Etter verifisert
  kontrollpunkt er `done`, `total` og `indexed` antall oppføringer med
  `0 <= indexed <= done <= total`. `done` omfatter også dokumenter uten
  søkbar tekst og utelatelser. Tellere skal komme fra faktiske oppdaterte
  statusdata, aldri simuleres fra tid eller prosent.
- Vis livstegn (alder på mottatt kjøremelding) separat fra målbar fremdrift
  (økning fra første målbare teller eller rapportert prosent). Første
  måling gir utgangspunkt. Identisk teller, GUI-oppfriskning og historisk
  status er ikke ny fremdrift. Gjenstående filbehandling anslås først etter
  minst to økninger og tre sekunder målegrunnlag; etter 60 s uten målbar
  økning vises usikkerhet. Et nytt omfang eller tilbakestilt teller gir
  nytt målegrunnlag. Dette er ikke et anslag for hele jobben.
- Den eksisterende indekseringsmotoren beholder kontrollpunkt per fil.
  Felles rapportering begrenser live-meldinger til om lag fire per sekund
  med unntak for faseendring, første teller, milepæl og sluttstatus.
  Logg første faktiske teller, kryssede intervaller på 100 (<1 000 filer),
  1 000 (<100 000), 5 000 (<1 million) eller 10 000 (fra 1 million) og
  tidsbasert milepæl etter 60 s med ny fremdrift. Bruk siste faktiske
  teller ved avslutning/avbrudd dersom den avviker fra siste milepæl.
  Innhold, filnavn og stier skal ikke inngå i milepælsmeldingen.
  Syntetisk eksempel: 10 000 / 2 500 000 behandlet.
- Når alle oppføringer er behandlet, kan avsluttende inventarkontroll og
  publisering gjenstå. 100 % filbehandling er ikke bevis for lagret
  jobbstatus, komplett tekstdekning eller faglig godkjenning. Behold
  eksisterende status- og integritetsregler.
- Øktbasert anslag i live-visning og etterarbeid er flyktig presentasjon;
  varige målinger, kontrollpunkter og indekskvitteringer er uendret.
  Andre verktøy uten målbart antall bruker rapportert prosent eller
  ukjent fremdrift; ytelsesprofiler og maskinkalibrering følger YT-01–08.

Akseptanse: syntetiske milliontellere, langsom/stillestående deljobb med
livstegn, nye jobber, sluttkontroll, avbrudd, gjenopptatt og gjenbrukt
indeks, og begge modi. Fullt Qt- og Windows-grensesnitt må retestes.


## Praktisk oppfølging fra v0.3.0-a6 til a12

A270 og A280 er valgfri indeksering i kjøreprofilen. Praktisk gjennomgang
av en komplett arbeidsflyt bekreftet at begge operasjonene kunne fullføres;
fulltekstindeksering tok hoveddelen av kjøretiden i det observerte tilfellet.
Det er ikke en universell ytelseskarakteristikk.

- Verifiser også stopp og senere fortsett av A280 i ordinær hovedjobb
  (ikke bare separat etterarbeid), inklusive lukking/gjenåpning av DWM:
  behold ferdige deljobber, gjenbruk gyldig filkontrollpunkt, kontroller
  kilde-/indeksbinding og unngå dobbeltbehandling eller manglende filer.
  Avbrudd ble ikke prøvd i den aktuelle fullførte kjøringen.
- Vis lagret A270/A280-deljobbstatus i Oversikt etter avsluttet jobb og
  gjenåpning (rettet i a8). «Deljobb fullført» er ikke ny integritets- eller
  aktualitetskontroll; behold dette skillet ved separat indeksstatus.
- Praktisk miljø kan kombinere rask laptop med treg ekstern USB-lagring.
  Faktisk A280-parallellitet er ikke fastslått av GUI-observasjonen.
  Et arbeiderantall i XSD-ressursloggen beviser ikke antall aktive
  fulltekstindekseringsarbeidere.
- Registrer i autorisert lokal målelogg: maskin, kilde-/Work-/temp-lagring,
  cachetilstand, filantall og -miks, faktisk tid, behandlet/med tekst,
  gjennomsnittlig og momentan rate, kjøreprofil og effektiv workergrense.
  Sammenlign like grunnlag på ekstern disk og intern SSD og med seriell
  og avgrenset parallell behandling der dette støttes. Ingen reelle
  uttrekkstall eller målelogger legges i repoet.

## A17 – vindus- og operasjonskontrakt

Ressursplan, separat metadata-/dokumentindeksering og ventedialoger bruker
en felles ikke-modal Qt-kjede. Synkron retur til eksisterende kallere
beholdes ved en lokal hendelsesløkke, ikke ved applikasjonsmodal dialog.
Ett hovedvindu har én autoritativ kjede; en underdialog kan låne
reservasjonen fra sin eier. Ny start eller risikabel hovedhandling
avvises og aktiv dialog bringes frem. Hovedvinduets ordinære, uendrede
jobbvalg er ikke et nytt ressursgrunnlag. Eierens scope-/generasjons- og
preflightkontroll er fortsatt obligatorisk. Den opprinnelige dialogen
beskyttes ved underarbeid; avbrudd ber worker stanse ved et sikkert punkt
før ferdigsignal og opprydding. Blokkert disk-I/O kan forsinke dette.
Ingen nye ressurs- eller indeksberegninger, formatregler eller endringer
i originalfiler. Full Windows-akseptanse og GUI-049 ved faktisk
motor-kjøring er åpne i GUI-ToDo.


## A20 – dokumentdekning, eksport og selektivt nytt forsøk

Dekning skiller antall oppføringer med tekst (inkludert avgrenset tekst),
ventende, terminale uten tekst og blokkerte oppføringer. Uten lagret
indeksstatus eller ved recovery er dekning ukjent. Blokkert mappe har ukjent
antall fysiske dokumentfiler. Samlet visning summerer bare jobber med kjent
status og viser antall øvrige jobber. Hver jobb undersøkes separat, under
gjeldende policy, uten å bygge ny indeks eller endre operasjonsvalg.

Dokumentstatus kan åpne valgt fil med A280-hash og inventarsignatur.
Når denne hashen mangler kreves entydig A37-referanse med verifiserbar
original sjekksum. Endret fil sperres. CSV fra valgt statusfilter per jobb eller jobbutvalg
strømmes fra SQLite og inneholder jobb-UID, revisjon, relativ referanse,
status, størrelse, tegnantall, årsak og SHA-256. Ingen fulltekst.
Ukjent jobb får eksplisitt unknown-rad uten filantall.
Eksklusiv opprettelse utenfor Source og Work, formelbeskyttelse og
fjerning av ufullstendig eksport ved feil/avbrudd.

Nytt forsøk klargjøres eksplisitt fra valgte statusrader. Bare empty,
error, timeout og protected med lagret SHA-256, uendret fysisk inventar
og gjeldende policy kan settes tilbake til pending. Innledende
policyutelatelser, blokkerte oppføringer og lagret søkbar tekst beholdes.
Samme SQLite-transaksjon under Work-skriverlåsen lagrer forrige resultat
i retry_history_a20 og ny ventestatus. Tidligere utfall kan leses fra
statusdialogen. Ingen nye tekstprosesser startes før ordinær Fortsett
med preflight. Andre ventende filer behandles også. Ingen endring av
kontrollresultat. Endret policy/inventar bruker eksisterende ny revisjon.

Akseptanse omfatter avbrudd, atomisk avvisning av uegnet flervalg,
ny behandling uten reekstraksjon av ferdige filer og bevart historikk,
samt CSV over flere sider og kildemutasjon. Full Windows, nettverkslås
og praktisk storfil-/multijobbtest gjenstår.

## Tidlig ressursgrunnlag og oppstartsbeslutning (v0.3.0-a29)

Ressursanslag er ikke integritetsattest eller kjøre-/skrivetillatelse.
For avgrenset inventar er et endret rotmappetidsstempel alene ikke
tilstrekkelig til å forkaste målingen: fysisk rotidentitet må stemme,
relevante rotnavn må samsvare, og hver registrert filsignatur og
dokumentundermappes signatur/medlemskap verifiseres. Ved manglende
identitet beholdes konservativ signatursjekk. Ingen ny hashattest
for originalinnhold hevdes. Endrede relevante filer, rotnavn eller
mappeidentitet kasserer anslaget; tilby ny undersøkelse før godkjenning.

I Enkel standardoppstart for én jobb kan rask undersøkelse kjøres
automatisk når Setup tillater det. Gyldig komplett delanslag for valgte
faser er tilstrekkelig for å tilby eksplisitt start. Det gjelder også
A270 uten A280 etter rask XML-/plassvurdering. Ukjent A280-anslag krever
full undersøkelse eller uttrykkelig direkte oppstart med uendret
obligatorisk preflight. Beregningsmodell og rapportbundet indekskontroll
er uendret.

Revisjon a29-r02: innledende og avsluttende kontroll av valgt
dokumentmappe bruker uavhengig fysisk mappeidentitet. Inventarets egne
før-/etter-signaturer forblir separate; nye filer under omkontroll
skal fortsatt forkaste dokumentfasen uten å forkaste gyldig XML-fase.
Regresjonen for utskifting av dokumentmappe bruker avgrenset retry ved
midlertidig Windows-lås, uten å omgå selve utskiftingen.
