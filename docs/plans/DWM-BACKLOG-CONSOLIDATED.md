# DWM: konsolidert funksjons- og utviklingsbacklog

Planpunkter oppsummert fra arbeidsdialogene «N5 WF Man 24» (november 2026) og videreføringen «N5 WF Man 25». **Historisk diskutert** er ikke lik **implementert eller ferdig testet**. Behold dette dokumentet som varig oversikt; slett først et punkt etter implementasjon, regresjonstest og oppdatert dokumentasjon.

## Prioritert videreføring fra v0.2.7-a44 (2026-12-04)

Den samlede arbeidsanalysen med konkret kart over nye og klassiske flater,
Noark-nivå 1–9, U1/U2, metadata og faglige gjennomganger, DAKM, Work-registre,
rapporter og bevaring ligger i
[Noark 5 – faglig kontroll og rapportering](../quality/NOARK5-FAGLIG-KONTROLL-OG-RAPPORTERING.md).
Bruk dette som faglig hovedgrunnlag for de neste inkrementene; den øvrige
backlogen beholdes som overordnet og historisk funksjonsoversikt.

- [x] a45: fire felles hovedinnganger, statusavhengig startvisning og første detaljnavigasjon fra jobb, deljobb og historikk. Praktisk test avsluttet 2026-12-04; resterende navne-, detalj- og paritetspunkter følges i GUI-ToDo og NAV-kartet. Ingen påstand om full NAV-paritet eller alle jobbtilstander.
- [x] a46: Individuelle analyser og U1/U2-dekning på nivå 1–9. Praktisk prøve JOB-003 dokumentert; commit `b0de246469c1b10f3764d8bb92d7eaa631ac0b52` og full Windows-test etter fix1 (5439 kjørt, 5396 bestått, 43 hoppet over, ingen feil) verifisert i pushet testlogg. Full uttrykksparitet, store enkeltresultatfiler og øvrig praktisk dekning gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [x] a47: implementert generiske metadata-/verdifordelinger for åtte XML-nivåer, hele uttrekket og entydig arkivdel, inkludert understrukturer, relasjoner og attributter. Nivå 9 beholdes i eksisterende PUID-/dokumentflate. Supplerende SHA-bundet SQLite-leseindeks, ikke ny valideringsmotor. Norske etiketter og valgfri panelorientering i de to analyseflatene. Bruker rapporterte bestått test.bat før fix1 og avsluttet praktisk test etter fix1 på JOB-003 og JOB-002 2026-12-04. Commit `5692fae13caabf0313c8896d91b83ac61a4c0035` og pushet fulltest etter fix1 verifisert: 5464 kjørt, 5420 bestått, 44 hoppet over, ingen feil. Storfiltest, øvrige nivåer og full forekomstnavigasjon gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a48: første felles detaljviser, sidevis originaltekst og struktur, eksplisitt ekstern editor-kopi, forekomstnavigasjon, sammendrag før resultatvalg, kompakte Analyse-innganger og Setup-standardorientering implementert. Praktisk akseptanse og native Qt/fulltest gjenstår. Se [Felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md) for konkrete ruter og begrensninger. Full logg-/NAV-paritet, dokumentåpning og storfiltest gjenstår. Pushet a48 verifisert ved commit `234f8937921b5a93e1973abcb620867e35a71e55`; brukeren ønsker å gå videre, men praktisk fullverifikasjon er ikke dokumentert.
- [ ] a49: M-ID-kolonne og søk i Metadata og verdier, eksakt versjons-/namespace-/objekt-/feltstikobling til XSD, katalogvisning med standardverdier, avleveringsbetingelser og eksisterende kravregister. Første generell metadatareferansemodell. Kildene er verifisert mot de seks XSD-filene i kildecommit `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. 158/158/159 M-merkede typer og 315/315/336 feltstier for 3.1/4.0/5.0. Praktisk test gjenstår. Full normativ katalog- og kravrevisjon, øvrige standarder og bekreftede krav-kontrollkoblinger gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a50: første faglige registreringer på observerte verdigrupper, eiere uten felt og enkeltobjekter i Metadata og verdier. Direkte/relaterte bobler og kildebundet historikk, eksisterende DAKM-oppslag, eksplisitt lagring i `depot_annotations.json`. KS-fremdrift og aktiv arbeidsfase; DAKM for funn med dokumentert M-ID og versjon. Ingen automatisk statusarv. Pushet a49 verifisert ved commit `9c2a131eb747efc864a1fefafd57aec6895f8e57` og fulltest 5496/5450/46 uten feil. A50 praktisk test gjenstår. Felles visning av A4/A31/A37/A50-registreringer, utvalgte delmengder av verdigrupper, komplett nivå 1–9-paritet og filtrering med/uten registrering gjenstår a51/a53.
- [ ] a51: A50s strukturerte `assessment`-grunnlag projiseres i eksisterende A32/A33-rapportkjede via idempotent adapter i Qt. Eksakt lagret metadataindeks, rapport, jobb og manifest kontrolleres; sperret historikk beholdes, medlemstall og unike eiere holdes adskilt. Egne samlings-/objektregistreringer og siste direkte vurdering kontra historikk, separat fra KS-funn og depotvedtak. Mottakervalg og forhåndsvisning tydeliggjort; to lokale delingsoversikter med SHA-256 inngår i eksisterende atomiske rapportpakke. Ingen automatisk utlevering eller AIP-finalisering. Pushet a50 verifisert ved `5a64ee9e21811f2348b31be04b6ed879b9791d14` og fulltest 5513/5467/46 uten feil. A51 isolert test 106/100/6 uten feil; full A32/A33-integrasjon, Windows-/Qt, store rapporter, mottakerinnhold og praktisk akseptanse gjenstår. Headless A32/A33 krever eksplisitt aktivering av adapteren; eldre eksportveier og full tverrvisningsparitet gjenstår.
- [ ] a52: første portabel og skrivebeskyttet innsynspilot over eksisterende komplett A37-objektindeks. Pushet a51 verifisert ved `c5e1e757c5b1c422fbddbcdf86918ff8d451e747`, fulltest 5528/5482/46 uten feil. Ny lesekontekst i `app/portable_insight_v027_a52.py` binder eksplisitt Work, jobb-UID, original depotrapport, rapportmanifest og valgt A37-manifest/SQLite med SHA-256. Flyttede kopier godtas på byteidentitet ved åpning, uten å endre operativ indekskontroll eller historiske absolutte stier. Globalt/feltspesifikt/eksakt søk, arkivdel, direkte barn og underhierarki, helutvalgssortering, sidevisning og tilbakeflyt. Felles «Innsyn…» i navigasjonsraden og inngang fra Arkivstruktur. Eksplisitt Source-XML-kopi, ingen fallback; dokumentåpning krever entydig DOKUMENT/DOKUMENTER-referanse, rapportbundet XML, støttet dokumenttype og indeksert SHA-256/SHA-512. Verifisert lokal midlertidig kopi (maks 1 GiB), PDF/bilde/tekst, ingen originalfilåpning eller kjøring fra arkivkopien. Original depotrapport og direkte A5/A37-merknader leses; A50/samlingshistorikk og komplett relasjonssøk gjenstår. Ingen ny jobb, automatisk validering, indeksbygging i bevart Work, distribusjonsfilter eller komplett pakkemanifest. Kildegrunnlag for dokumentobjektfeltene kontrollert i Noark 5 3.1/4.0/5.0 `arkivstruktur.xsd` ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`; ingen nye normative regler. Praktisk flyttet/offline kopi, native Qt, store uttrekk, A37-integrasjon, sikkerhetsgjennomgang, komplett bevarings-/distribusjonskontrakt gjenstår. Se [Portabelt innsyn](../architecture/PORTABELT-INNSYN-OG-BEVARING.md).
  - a52-fix1: ordinært Innsyn fra gjeldende jobb (aktivt uttrekk foreslås), separat åpning av eksisterende arbeidsjobb fra Work uten innlasting av jobbliste, og uendret portabel leser for bevart kopi. Bruker velger eksplisitt klargjøring ved manglende objektindeks. Registrert Source og Analyse sin gjeldende depotrapport brukes bare i ordinær arbeidsjobb; historiske kopier velges separat. Ingen automatisk ny kontroll. Valgfritt metadataetterarbeid for ett/flere uttrekk i eksisterende «Legg til / kjør deljobb på nytt»-dialog, Kjør-meny og Innsyn-velger; foreløpig egen eksplisitt handling, ikke ny nummerert deljobb, automatisk kjøreprofil eller endring av lagret hovedjobb/etterkontrollstatus.
  - Gjenbruk A37 for objekthierarki. Separat SQLite-projeksjon i `noark5_evidence/insight_metadata_v027_a52/` for skalarverdier og attributter (også gjentatte/nøstede felt) fra `arkivstruktur.xml`, `loependeJournal.xml`, `offentligJournal.xml`, `endringslogg.xml`. Rotelementer kontrollert mot Noark 5 3.1/4.0/5.0 XSD ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. Ingen nye normative regler. Felles feltstitabell begrenser duplisering; sidevis Unicode-tekstsøk med eksakt verdi eller delstreng, felt-/filfilter og XML-linje. Delstrengsøk skanner avgrenset SQLite-utvalg, ikke fulltekst-FTS. Blandede tekstelementer, haletekst, kommentarer og andre XML-filer er ikke fullstendig indeksert. Manifestet binder jobb-UID, rapport, arkivstrukturhash, XML-filhash og database; manglende valgfri XML vises eksplisitt. Journal/endringslogg er observert ved klargjøring, ikke automatisk attestert av tidligere kontroll. Gjenbruk ved samme filbytes, ny revisjon ved endret fil; ingen overskriving av tidligere indeks. Bare fullført rot-XML-indeks publiseres. Allerede fullført A37-indeks kan beholdes dersom separat rot-XML-bygg feiler/avbrytes. Kopier med eksisterende indeks kan søkes uten Source; XML-åpning verifiserer forventet SHA-256, ingen skrivehandling i portabel sesjon.
  - Mål indekserte felt, XML-bytes, SQLite-bytes og tidsbruk per klargjøring (A37 og rot-XML separat). Syntetisk lokal Linux-test: 125 001 metadatafelt, 5 599 660 XML-bytes, 11 452 416 SQLite-bytes, 0,823 s inkludert bygg/verifisering; delstrengssøk 0,039 s (25 000 treff). Bare rot-XML-måling, ikke A37-bygg, faktisk 1525-uttrekk eller nettverksdisk. Retest 1525_004–006 og større uttrekk; ikke bruk syntetisk resultat som kapasitetsgaranti. Dokumentinnhold leses ikke. Egen valgfri dokumentfulltekstjobb krever avtalt formatdekning, ekstraksjon/OCR, sikkerhets-/tilgangsgrenser, avbrudd/gjenopptakelse, kildeidentitet, måling av dokumentvolum/tid/disk og separat rapport om utelatte/feilede filer. Fulltekstsøk i dokumenter, komplett relasjons-/XPath-kontekst og automatisk planlagt etterarbeid er fortsatt åpne.
- [ ] a53: GUI-konsolidering, alle 54 NAV-punkter, GUI-ToDo, ergonomi og sammenheng mellom de fire permanente arbeidsflatene.
- [ ] a54: release-kandidat; helhetlig regresjon, store uttrekk, flerjobb, historikk, flyttbare kopier og rapportering.
- [ ] v0.2.7: endelig QA, versjonsklargjøring og releasenotater.

Versjonsfordelingen er et forslag, ikke ferdig implementasjon. **Beslutning
2026-12-04:** Analyse og klassiske Qt-Resultatvisninger beholdes som varige,
komplementære perspektiver, også etter oppnådd funksjonell paritet. Felles
resultat-, DAKM-, vurderings- og rapportgrunnlag skal konsolideres, ikke
nødvendigvis GUI. Bevar klassiske spesialfunksjoner. Se punkt 2.4 og 2.5 i
det faglige hoveddokumentet for beslutning og navneforslag. Punkt 6.4–6.5
presiserer eksisterende statusfamilier, faglig terminologi og felles
bobleindikator med kildebundet historikk. Ingen automatisk statusarv eller
ny parallell vurderingsdatabase. Sporadiske
a34-testfeil må årsaksavklares, ikke
maskeres av ny testkjøring. Små og store kosmetiske GUI-punkter registreres
fortløpende i [GUI-ToDo](GUI-TODO.md) uten å duplisere den faglige planen.

## Praktisk testoppfølging fra a45 (2026-12-04)

Testgrunnlag: eksisterende Work for 1525_004, 1525_005 og 1525_006.
Brukeren har avsluttet praktisk a45-test. Ingen ny hovedkjøring bestilt.
Fire arbeidsflater, dobbeltklikk på jobb og deljobb samt loggåpning er
prøvd; full automatisert teststatus og kildekode etter lokal a45-innlegging
er ikke verifisert her. GUI-funn og avgrensede navigasjonsforbedringer
registreres i [GUI-ToDo](GUI-TODO.md).

- [ ] **Kilde- og omfangsavstemming (a46/a47):** Analyse viser formatgrupper med teksten «Hele uttrekksmappen (ikke avgrenset)». I Resultatvisninger/PRONOM for 1525_006 summerer historisk Arkade/PRONOM til 3722 filer, mens tidligere oppgitt fysisk dokumentinventar er 3696. Undersøk hvilket datasett hver flate faktisk bruker, omfang, tidspunkt og hvilken evidens som er gjeldende; ikke erstatt eller summer historiske kilder ukritisk. Skille importert KDRS Query Standard/U1/U2 fra DWM sine egne XPath-kontroller; manglende ekstern import er ikke manglende intern kontroll.
- [ ] **Depotvurdering og status (a50/a51):** fem arkivdeler i 1525_006 vises med ukjent teknisk status; filteret «Manglende eller usikkert grunnlag» viser 0 av 6, mens tidligere valgte arkivdels detaljer blir stående. Undersøk statusgrunnlag og filtersemantikk separat; ikke konstruer arkivdelstatus fra uttrekkets samlede resultat. Tøm/marker foreldet detalj og sperr handling uten gyldig valg (GUI-019). Avstem også teknisk fullført arbeidsflyt mot faktisk kontrollutfall og faglig status; fullført er ikke bestått eller godkjent.
- [ ] **Evidens og rapporthistorikk (a48/a51):** skill gjeldende og historiske depotrapporter, HTML/JSON, kilde, kjøring, filrolle og integritet. Behold alle rapporter. Fra Arkade-dekning skal dokumentert mapping kunne åpne relevant DWM-test uten å likestille testene. Intern skrivebeskyttet detaljviser som standard; ekstern editor konfigurerbar i Setup, med alternativ åpning eksternt. Historiske resultatfiler må verifiseres mot valgt kjøring; felles overskrevet fil er ikke automatisk historisk evidens.
- [ ] **KS som sammenhengende faglig arbeidsprosess (a50/a51):** gi brukeren synlig arbeidsfase, vurdert/ikke vurdert/krever avklaring, gjenstående arbeid og neste naturlige handling, uten tvungen lineær rekkefølge. Koble Veiledet KS, Funn og vurderinger, Alle tester, Arkivdeler, Kilder og evidens og Rapportutkast gjennom samme jobb-/kilde-/vurderingsgrunnlag. DAKM-standardtekster tilgjengelige ved vurdering med proveniens. Behold manuell eksplisitt lagring og skille mellom funn, vurdering, innstilling og endelig depotgodkjenning.
- [ ] **Forståelig rapportløp (a51):** foreslå tydelige steg: velg mottaker, velg innhold, faglig innstilling, forhåndsvis, generer. Forklar hva som inkluderes i lesbar rapport versus komplett evidenspakke. Vis ikke tom forhåndsvisning uten forklaring. Ingen automatisk innstilling, godkjenning, eksport eller utsendelse.
- [ ] **Testinstruks per increment:** kort separat .md utenfor hoveddeltaet, nøyaktig modus (Enkel/Avansert), aktiv jobb, meny/fane/knapp, handling og forventet resultat. Prioriter få representative brukerhandlinger med forventede resultater, ikke omfattende manuell sammenligning av tekniske JSON-filer. Ved fix leveres kun inkrementell ZIP med nødvendige rettelser; kjør ordinær test.bat og fortsett opprinnelig praktisk testliste, uten egen fix-testinstruks. Skill automatiserte og praktiske tester samt gjenbruk av Work fra nødvendige nye kjøringer.

## Praktisk testoppfølging fra a46 (2026-12-04)

- [ ] **Analyse og lesbarhet (a47/a48):** a46 viser lagrede individuelle analyser, U1/U2-dekningskart og avstemming. Brukerens faglige gjennomgang må starte med forståelige norske målefeltnavn, resultat og kontekst, med teknisk evidens i et eget detaljnivå. Begrensningsstatus må fortsatt fremgå. Se GUI-023 og [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] **Dekning og omfang (a47/a49):** praktisk JOB-003 viser 188 målefelt, 180 tilgjengelige, og 42 tilgjengelige kartlagte U1/U2-punkter for hele uttrekket. Dette er ikke full uttrykksparitet. Undersøk de åtte utilgjengelige målefeltene før eventuell ny kjøring; C19 mangler egen arkivdelmåling og avstemming i A130. A47 viser separat observerte direkte dokumentbeskrivelsesrelasjoner per eier og arkivdel, ikke en rekonstruksjon av lagret C19. Dokumentinventar 3696 filer er synlig i a46, men tidligere brede PRONOM-rapporters omfang skal fortsatt avklares per kilde og visning.
- [ ] **Fleksibel GUI (a48/a53):** separat vindusgeometri for Enkel og Avansert modus, med skjerm-/DPI-tilpasning (GUI-017). Felles valg mellom topp/bunn og venstre/høyre for resultattabell og verdier/detaljer, med lagring og drabar splitter (GUI-022). A47 innfører valg og lagret splitterforhold i Individuelle analyser og Metadata og verdier. Viderefør felles mekanisme i detaljviseren a48 og konsolider øvrige flater a53. Ingen påvirkning av analysegrunnlaget.

## Praktisk testoppfølging fra a47 (2026-12-04)

Brukeren rapporterte `test.bat` OK for a47 før fix1. Første åpning av
Metadata og verdier for JOB-003 forsvant etter indeksering. Fix1 endret
Qt-tabellsortering til native sammenligning med typede verdier, og sikret
venting på avsluttet bakgrunnstråd før neste spørring; også egen Qt-regresjon.
Brukeren har deretter praktisk prøvd metadataarbeidsflaten og avsluttet
praktisk testing. Den eksakte opprinnelige krasjårsaken er ikke bekreftet.
Se faglig dokument for observerte tall og testavgrensninger.

- [ ] **Prioriter Analyse-samordning (a48 og videre):** gruppér beslektede innganger etter brukeroppgave, ikke stadig flere fullbreddeknapper nederst. Forslag og krav i GUI-025. Bevar fire hovedinnganger og eksisterende funksjoner/registre. Første samordning prioriteres nå sammen med felles detaljviser; større GUI-ombygging avklares før implementasjon. Full konsolidering a53.
- [ ] **Metadatareferanser (a49):** gjenbruk versjonert katalog for M-ID, navn, eierobjekt/feltsti, kildereferanse og relevans. Ikke koble kun etter lokalt feltnavn; skill entydig, flertydig, ikke kartlagt og ikke relevant. Vis M-ID først i Metadata og verdier. Referansekontrakten skal kunne utvides til Noark 4s dokumenterte metadatareferanser, tabell og felt, SIARD-skjema/tabell/kolonne og andre datasett med egne katalogidentiteter. Ingen påstand om at disse adapterne eller normativ kravdekning er implementert. Se GUI-026.
- [ ] **Lesbarhet og sidevisning (a48/a53):** behold valgt egenskap ved omfangsbytte, ellers automatisk første synlige rad. Vis Forrige/Neste bare ved flere sider; bevar korrekt valgt rad, filter, antall og omfang. Kolonnesortering er foreløpig begrenset til synlig side. Se GUI-024.
- [ ] **Visningsvalg (a53):** felles Setup-standard for detaljer under, til høyre eller siste brukte (default); fortsatt lokalt orienteringsvalg og separat splitterforhold. a47s panelbytte fungerer i praktisk test. Separat hovedvindugeometri for Enkel/Avansert og Qt-advarsel på to skjermer er fortsatt åpent (GUI-017/022).
- [ ] **Regresjon og kildegrunnlag:** retest a47 ved første indeksering, gjenbruk av cache, avbrudd/lukking, sidevisning og konkrete forekomster på flere nivåer og store uttrekk. Gjenbruk eksisterende Work; ikke kjør A130/A140 eller hovedarbeidsflyten på nytt kun for GUI-test. Hold teknisk utførelse, observerte XML-verdier, standardverdikontroll og faglig vurdering adskilt.

## Faglig kontroll, kilder og presentasjon

- [ ] Systematisk krav-/kontrollplan og dekningsmatrise for komplett uttrekk; skille ikke kjørt, ikke relevant, avbrutt, feilet og bestått; sikre riktige hovedtall og separat faglig godkjenning.
- [ ] Koble hver kontroll, advarsel, merknad og frivillig stikkprøve til faktisk XML-evidens: kildefil, XPath, linje, system-ID, parent/child/søsken, og dokumentfil hvis referansen finnes.
- [ ] Forbedre XML-evidens: justerbare vertikale/horisontale paneler, hele seksjonen i XML, trestruktur arkiv→arkivdel→klassifikasjonssystem→klasse→mappe→registrering→dokumentbeskrivelse→dokumentobjekt, «3 av 10» der eksakte søskentall er kjent, sorterbare kolonner, lange stier og tekstbryting. Avgrens lesingen for store XML-filer.
- [ ] Standardverdikontroller: egen smal M-ID-kolonne (M300/M082/M500/M502), synlig aktuell Noark-versjon fra XSD, bakoverrettet sammenligning 5.0→4.0→3.1, ingen falsk tredobbelttelling, relevante spesifikasjons-/XSD-referanser. Norsk språk i stedet for interne statustekster. Vis faktiske observerte og forventede verdier side om side.
- [ ] Identifiser XSD-revisjoner etter `xs:schema`, endringshistorikk, schema-struktur og SHA-256; bevar ukjente varianter som evidens med UUID/hash/proveniens; sammenlign ADDML uten blindt å stole på den. Delbare regeldata uten depotmateriale.
- [ ] Resultatvisninger: kort, evidensbasert oppsummering på Oversikt; lesbare navigasjonslenker til avvik; filtrering etter status, kilde, arkivdel, type, metadata-ID og uavklarte vurderinger; kolonneklikk for numerisk og alfabetisk sortering; mer plass til hovedinnhold enn knapper; bevar valgt splitterstørrelse.
- [ ] Årsfordeling: 0 bare når den relevante tellingen faktisk er gjennomført; ukjent er ikke 0; totalsummer skal markere ufullstendig grunnlag, med diagram/tall/begge og drabar skillelinje.
- [ ] Samle alle testresultater (DWM, Arkade, Siegfried, KDRS Query, manuell vurdering) uten å miste kilde-/kjøringsidentitet, inkludert gjenbrukbar kanonisk modell, rapportadaptere, uttrekkssammenligning og statistikk.

## Rapport, prosess og bevaring

**Avklart a16:** Produksjonslinjen er mottak → validering → kvalitetssikring/arkiveiers innholdskontroll → dokumentert aksept, retur eller avvisning → bevaring med eksisterende DIAS-pakkemodul → forvaltning. Beslutningsrapporten skal inngå i det relevante bevaringsgrunnlaget. Det etableres ingen ny AIP-pakkemotor. Original SIP bevares eller utelates etter depotets eksplisitte valg, ikke modellens egen anbefaling. Journalføring hos arkiveier og depot er to parters dokumentasjon av samme utveksling. OAIS/KDRS/DIAS/Arkade er fortsatt sentrale referanser.


- [ ] Kvalitetssikringsrapport for arkivskaper: innhold, proveniens, periodisering, dokumentkoblinger, avklaringer, bevis og formell aksept.
- [ ] Depotfaglig beslutningsflyt, revisjonshistorikk, godkjennings-/ferdigstillingsrapport, journalføring og sporbarhet til akseptert evidens.
- [ ] Videreutvikle eksisterende DIAS AIP-pakkemodul (ikke erstatte), med synlig/valgfri destinasjon, valgfri original SIP, arkivversjoner, manuelle tillegg og kuratert evidens; preflight, manifest, integritetskontroll og relevant PREMIS. Kontroller info.xml-feltverdier mot eksisterende Arkade 5-praksis.
- [ ] Rapport- og statistikkgrunnlag på tvers av uttrekk, system/leverandør, arkivskaper/-eier, år, volum, kvalitet og format; statistikk skal bare bygge på sammenlignbare tall med datadekning.

## Jobb, arbeidsflate og Windows

- [ ] Enkel modus: lesbar og rolig trinnvis flyt Source/info.xml → Work → Kjøring, valgfri jobbliste synlig i Kjøring, «Ny kontroll» uten sletting, direkte drag-and-drop for Source/Work/info.xml/.n5jobs, fullstendige kopierbare stier, fornuftige mappeforslag.
- [ ] DIAS: behold original info.xml som evidens; redigerbar arbeidskopi; synlig LABEL; koble LABEL/DELIVERYSPECIFICATION per valgt policy (standard True), senere global DIAS-profil med per-jobb-overstyring. Fremtidig CRM-metadata må inn i samme datamodell.
- [ ] Work-sikkerhet: identifiser samme/annen/ukjent Source i gamle og nye Work; tilby relevant jobbåpning eller avvisning; aldri slett eksisterende resultater; ingen ekstra Work/dwm-nivå.
- [ ] Sikre testrekkefølge, valgfritt automatisk åpnede resultat-/kjøre-/loggvinduer og selektiv stopp uten falsk «bestått».
- [ ] Vindu/Qt: persister størrelse/posisjon på laptop + ekstern widescreen, popup på samme skjerm som hovedvindu, korrekt grense ved topp/høyre hjørne, varselindikator for reelle konsollfeil og egen GUI-krasjdiagnostikk. Ikke behandle små DPI-geometrijusteringer som alvorlig feil.
- [ ] Bedre Kjøredetaljer, resultatvisninger per deljobb versus rå resultatfil, loggåpning; bevar historiske kjøringer.
- [ ] Parallellisere interne Noark-kontroller *senere*, med deterministiske resultater og bevart ekstern Arkade-kompatibilitet. Egendefinerte versjonerte filformatprofiler og AIP er egne utviklingssteg.

## Erfaring og distribuert forvaltning

- [ ] Lokalt erfaringsregister med maskinlesbare mønstre (først M300), versjonsavhengig faglig tolkning, merknadsforslag, eksplisitt kontrollørbeslutning og historikk.
- [ ] Fire forvaltningsnivåer: sentral felles GitHub-regelbase → depotpolicy → brukerpraksis → klientcache; planlegg depotserver og eventuell KDRS-flerdepottjeneste uten å binde koden til disse nå.
- [ ] Eksport/import mellom klienter med versjon, konfliktstrategi, anonymisering og eksplisitt publiseringsbeslutning. Ingen automatisk publisering av mottatte uttrekksfiler, personopplysninger, interne stier eller jobbvurderinger.

## Gjennomføringsregler

- Behold ett felles jobb-/Work-/resultatgrunnlag i Enkel og Avansert modus.
- Delta-ZIP direkte over sist committede versjon, bare komplette repo-filer og korrekte relative stier; korte versjonsriktige filnavn, ingen midlertidige README/patch-oppgaver.
- Bruk versjonstester som tåler nyere versjoner og unngå hardkoding av gamle releaseversjoner.
- Dokumenter både implementert omfang og kjent uferdig arbeid; full Windows `test.bat` utføres av utvikler før commit.
