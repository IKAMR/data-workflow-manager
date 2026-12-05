# Dokumentfulltekst og indeksklargjøring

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
