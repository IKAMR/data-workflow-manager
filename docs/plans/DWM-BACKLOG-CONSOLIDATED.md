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
- [x] a46: Individuelle analyser og U1/U2-dekning på nivå 1–9. Praktisk prøve på autorisert lokal arbeidsjobb dokumentert; commit `b0de246469c1b10f3764d8bb92d7eaa631ac0b52` og full Windows-test etter fix1 (5439 kjørt, 5396 bestått, 43 hoppet over, ingen feil) verifisert i pushet testlogg. Full uttrykksparitet, store enkeltresultatfiler og øvrig praktisk dekning gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [x] a47: implementert generiske metadata-/verdifordelinger for åtte XML-nivåer, hele uttrekket og entydig arkivdel, inkludert understrukturer, relasjoner og attributter. Nivå 9 beholdes i eksisterende PUID-/dokumentflate. Supplerende SHA-bundet SQLite-leseindeks, ikke ny valideringsmotor. Norske etiketter og valgfri panelorientering i de to analyseflatene. Bruker rapporterte bestått test.bat før fix1 og avsluttet praktisk test etter fix1 på flere arbeidsjobber 2026-12-04. Commit `5692fae13caabf0313c8896d91b83ac61a4c0035` og pushet fulltest etter fix1 verifisert: 5464 kjørt, 5420 bestått, 44 hoppet over, ingen feil. Storfiltest, øvrige nivåer og full forekomstnavigasjon gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a48: første felles detaljviser, sidevis originaltekst og struktur, eksplisitt ekstern editor-kopi, forekomstnavigasjon, sammendrag før resultatvalg, kompakte Analyse-innganger og Setup-standardorientering implementert. Praktisk akseptanse gjenstår. Pushet fulltest er nå verifisert (5484/5438/46 uten feil); dette er ikke bevis på komplett praktisk GUI-paritet. Se [Felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md) for konkrete ruter og begrensninger. Full logg-/NAV-paritet, dokumentåpning og storfiltest gjenstår. Pushet a48 verifisert ved commit `234f8937921b5a93e1973abcb620867e35a71e55`; brukeren ønsker å gå videre, men praktisk fullverifikasjon er ikke dokumentert.
- [ ] a49: M-ID-kolonne og søk i Metadata og verdier, eksakt versjons-/namespace-/objekt-/feltstikobling til XSD, katalogvisning med standardverdier, avleveringsbetingelser og eksisterende kravregister. Første generell metadatareferansemodell. Kildene er verifisert mot de seks XSD-filene i kildecommit `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. 158/158/159 M-merkede typer og 315/315/336 feltstier for 3.1/4.0/5.0. Praktisk test gjenstår; pushet fulltest er verifisert (5496/5450/46 uten feil). Full normativ katalog- og kravrevisjon, øvrige standarder og bekreftede krav-kontrollkoblinger gjenstår. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a50: første faglige registreringer på observerte verdigrupper, eiere uten felt og enkeltobjekter i Metadata og verdier. Direkte/relaterte bobler og kildebundet historikk, eksisterende DAKM-oppslag, eksplisitt lagring i `depot_annotations.json`. KS-fremdrift og aktiv arbeidsfase; DAKM for funn med dokumentert M-ID og versjon. Ingen automatisk statusarv. Pushet a49 verifisert ved commit `9c2a131eb747efc864a1fefafd57aec6895f8e57` og fulltest 5496/5450/46 uten feil. A50 pushet fulltest 5513/5467/46 uten feil er verifisert; praktisk test gjenstår. Felles visning av A4/A31/A37/A50-registreringer, utvalgte delmengder av verdigrupper, komplett nivå 1–9-paritet og filtrering med/uten registrering gjenstår a51/a54.
- [ ] a51: A50s strukturerte `assessment`-grunnlag projiseres i eksisterende A32/A33-rapportkjede via idempotent adapter i Qt. Eksakt lagret metadataindeks, rapport, jobb og manifest kontrolleres; sperret historikk beholdes, medlemstall og unike eiere holdes adskilt. Egne samlings-/objektregistreringer og siste direkte vurdering kontra historikk, separat fra KS-funn og depotvedtak. Mottakervalg og forhåndsvisning tydeliggjort; to lokale delingsoversikter med SHA-256 inngår i eksisterende atomiske rapportpakke. Ingen automatisk utlevering eller AIP-finalisering. Pushet a50 verifisert ved `5a64ee9e21811f2348b31be04b6ed879b9791d14` og fulltest 5513/5467/46 uten feil. A51 isolert test 106/100/6 uten feil. Praktisk Windows-fulltest fant stialiasfeil ved A32-integrasjon (kort 8.3-sti mot langt Work-navn), rettet i a51-fix1 med normalisering og Work-tilhørighetskontroll. Pushet a51-test etter fix1 er verifisert: 5528/5482/46 uten feil. Store rapporter, mottakerinnhold og praktisk akseptanse gjenstår. Headless A32/A33 krever eksplisitt aktivering av adapteren; eldre eksportveier og full tverrvisningsparitet gjenstår.
- [ ] a52: første portabel og skrivebeskyttet innsynspilot over eksisterende komplett A37-objektindeks. Pushet a51 verifisert ved `c5e1e757c5b1c422fbddbcdf86918ff8d451e747`, fulltest 5528/5482/46 uten feil. Ny lesekontekst i `app/portable_insight_v027_a52.py` binder eksplisitt Work, jobb-UID, original depotrapport, rapportmanifest og valgt A37-manifest/SQLite med SHA-256. Flyttede kopier godtas på byteidentitet ved åpning, uten å endre operativ indekskontroll eller historiske absolutte stier. Globalt/feltspesifikt/eksakt søk, arkivdel, direkte barn og underhierarki, helutvalgssortering, sidevisning og tilbakeflyt. Felles «Innsyn…» i navigasjonsraden og inngang fra Arkivstruktur. Eksplisitt Source-XML-kopi, ingen fallback; dokumentåpning krever entydig DOKUMENT/DOKUMENTER-referanse, rapportbundet XML, støttet dokumenttype og indeksert SHA-256/SHA-512. Verifisert lokal midlertidig kopi (maks 1 GiB), PDF/bilde/tekst, ingen originalfilåpning eller kjøring fra arkivkopien. Original depotrapport og direkte A5/A37-merknader leses; A50/samlingshistorikk og komplett relasjonssøk gjenstår. Ingen ny jobb, automatisk validering, indeksbygging i bevart Work, distribusjonsfilter eller komplett pakkemanifest. Kildegrunnlag for dokumentobjektfeltene kontrollert i Noark 5 3.1/4.0/5.0 `arkivstruktur.xsd` ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`; ingen nye normative regler. Praktisk flyttet/offline kopi, native Qt, store uttrekk, A37-integrasjon, sikkerhetsgjennomgang, komplett bevarings-/distribusjonskontrakt gjenstår. Se [Portabelt innsyn](../architecture/PORTABELT-INNSYN-OG-BEVARING.md).
  - a52-fix1: ordinært Innsyn fra gjeldende jobb (aktivt uttrekk foreslås), separat åpning av eksisterende arbeidsjobb fra Work uten innlasting av jobbliste, og uendret portabel leser for bevart kopi. Bruker velger eksplisitt klargjøring ved manglende objektindeks. Registrert Source og Analyse sin gjeldende depotrapport brukes bare i ordinær arbeidsjobb; historiske kopier velges separat. Ingen automatisk ny kontroll. Valgfritt metadataetterarbeid for ett/flere uttrekk i eksisterende «Legg til / kjør deljobb på nytt»-dialog, Kjør-meny og Innsyn-velger; foreløpig egen eksplisitt handling, ikke ny nummerert deljobb, automatisk kjøreprofil eller endring av lagret hovedjobb/etterkontrollstatus.
  - Gjenbruk A37 for objekthierarki. Separat SQLite-projeksjon i `noark5_evidence/insight_metadata_v027_a52/` for skalarverdier og attributter (også gjentatte/nøstede felt) fra `arkivstruktur.xml`, `loependeJournal.xml`, `offentligJournal.xml`, `endringslogg.xml`. Rotelementer kontrollert mot Noark 5 3.1/4.0/5.0 XSD ved `8d28e312e1e38af8cb93bfe05cecef11e09af34f`. Ingen nye normative regler. Felles feltstitabell begrenser duplisering; sidevis Unicode-tekstsøk med eksakt verdi eller delstreng, felt-/filfilter og XML-linje. Delstrengsøk skanner avgrenset SQLite-utvalg, ikke fulltekst-FTS. Blandede tekstelementer, haletekst, kommentarer og andre XML-filer er ikke fullstendig indeksert. Manifestet binder jobb-UID, rapport, arkivstrukturhash, XML-filhash og database; manglende valgfri XML vises eksplisitt. Journal/endringslogg er observert ved klargjøring, ikke automatisk attestert av tidligere kontroll. Gjenbruk ved samme filbytes, ny revisjon ved endret fil; ingen overskriving av tidligere indeks. Bare fullført rot-XML-indeks publiseres. Allerede fullført A37-indeks kan beholdes dersom separat rot-XML-bygg feiler/avbrytes. Kopier med eksisterende indeks kan søkes uten Source; XML-åpning verifiserer forventet SHA-256, ingen skrivehandling i portabel sesjon.
  - Mål indekserte felt, XML-bytes, SQLite-bytes og tidsbruk per klargjøring (A37 og rot-XML separat). Syntetisk lokal Linux-test: 125 001 metadatafelt, 5 599 660 XML-bytes, 11 452 416 SQLite-bytes, 0,823 s inkludert bygg/verifisering; delstrengssøk 0,039 s (25 000 treff). Bare rot-XML-måling, ikke A37-bygg, produksjonsuttrekk eller nettverksdisk. Retest representative små og større uttrekk; ikke bruk syntetisk resultat som kapasitetsgaranti. Dokumentinnhold leses ikke. Egen valgfri dokumentfulltekstjobb krever avtalt formatdekning, ekstraksjon/OCR, sikkerhets-/tilgangsgrenser, avbrudd/gjenopptakelse, kildeidentitet, måling av dokumentvolum/tid/disk og separat rapport om utelatte/feilede filer. Dokumentfulltekstsøk er senere innført som ordinær Work-pilot i a53. Komplett relasjons-/XPath-kontekst, OCR, portabel fulltekst og automatisk planlagt etterarbeid er fortsatt åpne.
- [ ] a53: valgfri dokumentfulltekst i ordinær Work, egen individuell etterarbeidsoppgave med Start/Fortsett, avbrudd og atomisk kontrollpunkt per fysisk dokument. SQLite FTS5, lokal tekstekstraksjon av PDF-tekstlag, DOCX og tekstfiler; separat dekning/utelatelser, faktisk tidsbruk og diskplass, søk også i delvis indeks. Gjenbruk eksisterende A37/XML-/rapportbinding, ingen ny kontroll eller endring av kilde/hovedjobb. Avgrensede størrelses-, tids- og minnegrenser, ingen OCR; portabel fulltekst og mottakerfiltrering gjenstår. Ordinær kjøreprofil: foreslå A270 metadata og A280 dokumentfulltekst etter A260/før A900, begge opt-in; faktisk register-/runner-integrasjon gjenstår. Se [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md). Pushet a52 verifisert ved `cef2366b3d4c0ea098f0f1a5e9c67278bcfbbd10`, fulltest 5567/5519/48 uten feil. Pushet baseline manglet fix2-filer (Enter i søk); de er inkludert i a53. Praktisk a52: metadataindekser klargjort for flere uttrekk, med gjenbruk av A37 der grunnlaget var gyldig, målt tid/plass og åpning av ordinært Innsyn. Ny metadataetterarbeids-splitter lagrer forhold. Praktisk a53: løpende status, avbrudd, søk i stoppet/delvis indeks, fortsettelse fra lagret fremdrift og fullført behandling observert. Fullført betyr ikke at alle filer inneholder søkbar tekst. Pushet a53 `a8c85ab59a5475eeeff65983b12bd2be0a083691`; fulltest 5585 kjørt, 5535 bestått, 50 hoppet over, 0 feil verifisert i `docs/test-results/v0.2.7-a53.md`. Full applikasjonsomstart før fortsettelse, direkte dokumentåpning, sluttindekssøk, flerjobbstatus og større dokumentmengder gjenstår som praktisk akseptanse.
- [ ] a54: prioritert GUI-konsolidering og ordinær kjøreprofilintegrasjon. Først ett samlet Innsyn-søk med valgbare kilder (metadata, journaler, endringslogg, dokumentinnhold), tydelig dekning og avgrensning, treff med arkivkontekst og direkte dokumentinnsyn; separat indeksklargjøring og status i etterarbeid/Kjøredetaljer. Forhåndsberegning av tid/plass og gjenstående arbeid, opt-in A270/A280 i eksisterende arbeidsflyt uten å endre historiske jobber. Deretter gjennomgå alle 54 NAV-punkter og GUI-ToDo, de fire permanente kontrollarbeidsflatene, visningsvalg, geometri, navigasjon og ergonomi. Ikke lukk punkter uten verifisering. Del opp arbeidet i flere inkrementer dersom integrasjon/regresjon krever det; ikke gjør a54 til en utestet stor ombygging.
- [ ] a55: indeksintegrasjon, separat status og kjørehistorikk. Pushet `dda672ddd225a48b87ec02c5b3c73f279bec7508`; fulltest 5617/5567/50 uten feil. Praktisk indeks-, runner- og GUI-akseptanse gjenstår. Ikke release-kandidat.
- [ ] a56: gjennomgang per NAV-01–54 og GUI-001–034, konkrete rettelser i Depotvurdering og indeksvisning. Se [NAV](../gui/DETALJNAVIGASJON-OG-INNSYN.md) og [GUI-ToDo](GUI-TODO.md). Praktisk retest gjenstår.
- [ ] a57: konsolider aktive GUI-ruter, knapper, splitter og separat modusgeometri. Prioriter åpne høye NAV-/GUI-krav, identitetsbinding og lesbarhet. Ikke fjern eldre funksjonalitet.
- [ ] a58: felles kjøreplanlegging, tidlig Source-inventering, samlet kapasitetsanslag og deljobb-/profilvalg for merkede nye jobber i begge modi. Praktisk akseptanse før RC.
- [ ] Etter a58, før RC: Setup-policy for tidlig ressursundersøkelse med sikker gjenbruk/ugyldiggjøring (GUI-035), og felles informativ startdialog med eksplisitt valg med/uten indeksering (GUI-036), samt responsiv fasevis undersøkelse med delvis avbrudd og ordinær start uten utelatte indekser (GUI-037). Se indeksarkitektur for kontrakt og akseptanse; ingen ny automatisk indeksering.
- [ ] Etter a61: ergonomisk kompaktering av Avansert modus på én skjerm (GUI-038–040); prioriter aktiv jobb, merkingsrad og fleksibel plassdeling med bevaring av eksisterende funksjoner. Ikke utsett ordinær praktisk flerjobbregresjon for kosmetikk.
- [ ] RC: helhetlig regresjon og praktisk akseptanse, større uttrekk, flerjobb, avbrudd/fortsettelse, historikk, flyttbare kopier og rapportering. Flytt milepæl dersom kravene ikke er oppfylt.
- [ ] v0.2.7: endelig QA, versjonsklargjøring og releasenotater.

### Prioritert leveranseplan etter pushet a53

A54 er neste planlagte funksjonelle milepæl. Del opp i flere inkrementer ved
behov; milepælen er ikke en garanti om at alle punktene kan ferdigstilles i
én delta. A55 er gjennomført som indeksintegrasjon; a56/a57 og
release-kandidaten følger før eventuell release. Gjennomføring og teststatus registreres per konkret krav.

| Prioritet | Arbeid | Referanse / akseptanse |
| --- | --- | --- |
| H | Felles Innsyn-søk med kildeavkryssing og synlig indeksstatus | GUI-030/033, NAV-19–24: metadata alene, hver journal/endringslogg, dokumenter alene og kombinasjoner; enheter og avgrensning tydelig |
| H | Treffkontekst og direkte dokumentåpning | Eksakt eier, arkivdel, saksnummer, journalpost, dokumenttittel, filreferanse og utdrag der kjent; tilbakeflyt og sikker dokumentkopi |
| H | Forhåndskontroll og ressursestimat | GUI-031: XML-/dokumentinventar, ledig Work-/tempplass, forventet sluttindeks og toppforbruk, usikkerhet og gjenstående tid |
| H | A270 og A280 som selvstendige valgfrie deljobber | GUI-032, foreslåtte ID-er: verifiser ledige ID-er, API, register, reelle avhengigheter og normal runner-/logg-/PREMIS-kontrakt før implementasjon |
| H | Flerjobb og fortsettelse | GUI-029/032: valgfritt per jobb, individuell status, sikker stopp/fortsett, omstart; ingen ny A100–A260 bare for indeks |
| H | Samlet status i Enkel/Avansert og Kjøredetaljer | Skille teknisk kontrollutfall fra indeksfremdrift og dekning; direkte innsyn i indeksstatus og separat start/fortsett |
| H | NAV-01–54 og GUI-ToDo | Kartlegg aktiv klasse/signal, registrer implementert/delvis/åpent og verifiser begge modi; ikke fjern funksjoner for å redusere antall knapper |
| M | Ressursgrenser i Setup | Konfigurerbare validerte grenser for filstørrelse, sideantall, tekstmengde, tids-/minnebruk og kapasitet; policyendring skal ha dokumentert indeksidentitet, ikke stille gjenbruk |

Release-port (etter a56/a57): full Windows-regresjon, representativt større syntetisk
materiale og autoriserte lokale uttrekk, eldre Work og jobblister, avbrudd/
omstart/fortsettelse, flerjobb, rapportrevisjoner, portabel/offline åpning,
bevaringsgrunnlag, installasjon, dokumentasjonskontroll og release-gate.
Release først når obligatorisk omfang er testet, og resterende begrensninger
er eksplisitt avgrenset i releasenotatene.

Etter v0.2.7, med egen prioritering: OCR, flere dokumentformater og målt
parallellisering; søk på tvers av uttrekk; mottakertilpassede og verifiserte
innsynspakker; videre DAKM, Noark-kravdekning, Noark 4 og SIARD; Ingest,
depotbehandling og eksisterende DIAS-bevaring. Ingen ny pakkemotor eller
automatisk utlevering. Dette er veikart, ikke ferdige funksjoner.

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

Testgrunnlag: autoriserte lokale arbeidsjobber med eksisterende Work. Reelle uttrekksdetaljer beholdes utenfor repoet; bruk syntetiske fixtures for reproduserbare regresjoner.
Brukeren har avsluttet praktisk a45-test. Ingen ny hovedkjøring bestilt.
Fire arbeidsflater, dobbeltklikk på jobb og deljobb samt loggåpning er
prøvd; full automatisert teststatus og kildekode etter lokal a45-innlegging
er ikke verifisert her. GUI-funn og avgrensede navigasjonsforbedringer
registreres i [GUI-ToDo](GUI-TODO.md).

- [ ] **Kilde- og omfangsavstemming (a46/a47):** Analyse viser formatgrupper med teksten «Hele uttrekksmappen (ikke avgrenset)». Historisk Arkade/PRONOM kan vise et annet filantall enn det avgrensede fysiske dokumentinventaret; en slik forskjell er observert i praktisk bruk. Undersøk hvilket datasett hver flate faktisk bruker, omfang, tidspunkt og hvilken evidens som er gjeldende; ikke erstatt eller summer historiske kilder ukritisk. Skille importert KDRS Query Standard/U1/U2 fra DWM sine egne XPath-kontroller; manglende ekstern import er ikke manglende intern kontroll.
- [ ] **Depotvurdering og status (a50/a51):** arkivdeler kan ha ukjent teknisk status samtidig som filteret «Manglende eller usikkert grunnlag» ikke gir treff, og tidligere valgte arkivdels detaljer blir stående. Undersøk statusgrunnlag og filtersemantikk separat; ikke konstruer arkivdelstatus fra uttrekkets samlede resultat. Tøm/marker foreldet detalj og sperr handling uten gyldig valg (GUI-019). Avstem også teknisk fullført arbeidsflyt mot faktisk kontrollutfall og faglig status; fullført er ikke bestått eller godkjent.
- [ ] **Evidens og rapporthistorikk (a48/a51):** skill gjeldende og historiske depotrapporter, HTML/JSON, kilde, kjøring, filrolle og integritet. Behold alle rapporter. Fra Arkade-dekning skal dokumentert mapping kunne åpne relevant DWM-test uten å likestille testene. Intern skrivebeskyttet detaljviser som standard; ekstern editor konfigurerbar i Setup, med alternativ åpning eksternt. Historiske resultatfiler må verifiseres mot valgt kjøring; felles overskrevet fil er ikke automatisk historisk evidens.
- [ ] **KS som sammenhengende faglig arbeidsprosess (a50/a51):** gi brukeren synlig arbeidsfase, vurdert/ikke vurdert/krever avklaring, gjenstående arbeid og neste naturlige handling, uten tvungen lineær rekkefølge. Koble Veiledet KS, Funn og vurderinger, Alle tester, Arkivdeler, Kilder og evidens og Rapportutkast gjennom samme jobb-/kilde-/vurderingsgrunnlag. DAKM-standardtekster tilgjengelige ved vurdering med proveniens. Behold manuell eksplisitt lagring og skille mellom funn, vurdering, innstilling og endelig depotgodkjenning.
- [ ] **Forståelig rapportløp (a51):** foreslå tydelige steg: velg mottaker, velg innhold, faglig innstilling, forhåndsvis, generer. Forklar hva som inkluderes i lesbar rapport versus komplett evidenspakke. Vis ikke tom forhåndsvisning uten forklaring. Ingen automatisk innstilling, godkjenning, eksport eller utsendelse.
- [ ] **Testinstruks per increment:** kort separat .md utenfor hoveddeltaet, nøyaktig modus (Enkel/Avansert), aktiv jobb, meny/fane/knapp, handling og forventet resultat. Prioriter få representative brukerhandlinger med forventede resultater, ikke omfattende manuell sammenligning av tekniske JSON-filer. Ved fix leveres kun inkrementell ZIP med nødvendige rettelser; kjør ordinær test.bat og fortsett opprinnelig praktisk testliste, uten egen fix-testinstruks. Skill automatiserte og praktiske tester samt gjenbruk av Work fra nødvendige nye kjøringer.

## Praktisk testoppfølging fra a46 (2026-12-04)

- [ ] **Analyse og lesbarhet (a47/a48):** a46 viser lagrede individuelle analyser, U1/U2-dekningskart og avstemming. Brukerens faglige gjennomgang må starte med forståelige norske målefeltnavn, resultat og kontekst, med teknisk evidens i et eget detaljnivå. Begrensningsstatus må fortsatt fremgå. Se GUI-023 og [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] **Dekning og omfang (a47/a49):** praktisk gjennomgang viser både tilgjengelige og utilgjengelige målefelt og kartlagte U1/U2-punkter på uttrekksnivå. Dette er ikke full uttrykksparitet. Undersøk utilgjengelige målefelt før eventuell ny kjøring; C19 mangler egen arkivdelmåling og avstemming i A130. A47 viser separat observerte direkte dokumentbeskrivelsesrelasjoner per eier og arkivdel, ikke en rekonstruksjon av lagret C19. Dokumentinventaret er synlig i a46, men tidligere brede PRONOM-rapporters omfang skal fortsatt avklares per kilde og visning.
- [ ] **Fleksibel GUI (a48/a54):** separat vindusgeometri for Enkel og Avansert modus, med skjerm-/DPI-tilpasning (GUI-017). Felles valg mellom topp/bunn og venstre/høyre for resultattabell og verdier/detaljer, med lagring og drabar splitter (GUI-022). A47 innfører valg og lagret splitterforhold i Individuelle analyser og Metadata og verdier. Viderefør felles mekanisme i detaljviseren a48 og konsolider øvrige flater a54. Ingen påvirkning av analysegrunnlaget.

## Praktisk testoppfølging fra a47 (2026-12-04)

Brukeren rapporterte `test.bat` OK for a47 før fix1. Første åpning av
Metadata og verdier for valgt arbeidsjobb forsvant etter indeksering. Fix1 endret
Qt-tabellsortering til native sammenligning med typede verdier, og sikret
venting på avsluttet bakgrunnstråd før neste spørring; også egen Qt-regresjon.
Brukeren har deretter praktisk prøvd metadataarbeidsflaten og avsluttet
praktisk testing. Den eksakte opprinnelige krasjårsaken er ikke bekreftet.
Se faglig dokument for generelle testavgrensninger og syntetiske eksempler.

- [ ] **Prioriter Analyse-samordning (a48 og videre):** gruppér beslektede innganger etter brukeroppgave, ikke stadig flere fullbreddeknapper nederst. Forslag og krav i GUI-025. Bevar fire hovedinnganger og eksisterende funksjoner/registre. Første samordning prioriteres nå sammen med felles detaljviser; større GUI-ombygging avklares før implementasjon. Full konsolidering a54.
- [ ] **Metadatareferanser (a49):** gjenbruk versjonert katalog for M-ID, navn, eierobjekt/feltsti, kildereferanse og relevans. Ikke koble kun etter lokalt feltnavn; skill entydig, flertydig, ikke kartlagt og ikke relevant. Vis M-ID først i Metadata og verdier. Referansekontrakten skal kunne utvides til Noark 4s dokumenterte metadatareferanser, tabell og felt, SIARD-skjema/tabell/kolonne og andre datasett med egne katalogidentiteter. Ingen påstand om at disse adapterne eller normativ kravdekning er implementert. Se GUI-026.
- [ ] **Lesbarhet og sidevisning (a48/a54):** behold valgt egenskap ved omfangsbytte, ellers automatisk første synlige rad. Vis Forrige/Neste bare ved flere sider; bevar korrekt valgt rad, filter, antall og omfang. Kolonnesortering er foreløpig begrenset til synlig side. Se GUI-024.
- [ ] **Visningsvalg (a54):** felles Setup-standard for detaljer under, til høyre eller siste brukte (default); fortsatt lokalt orienteringsvalg og separat splitterforhold. a47s panelbytte fungerer i praktisk test. Separat hovedvindugeometri for Enkel/Avansert og Qt-advarsel på to skjermer er fortsatt åpent (GUI-017/022).
- [ ] **Regresjon og kildegrunnlag:** retest a47 ved første indeksering, gjenbruk av cache, avbrudd/lukking, sidevisning og konkrete forekomster på flere nivåer og store uttrekk. Gjenbruk eksisterende Work; ikke kjør A130/A140 eller hovedarbeidsflyten på nytt kun for GUI-test. Hold teknisk utførelse, observerte XML-verdier, standardverdikontroll og faglig vurdering adskilt.

## Praktisk testoppfølging fra a52–a53 (2026-12-04–05)

Praktisk bruk av autoriserte lokale arbeidsjobber gir funksjonelle
observasjoner, ikke en ny normativ kontroll eller full release-aksept.
Se [Dokumentfulltekst og indeksering](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
for syntetiske eksempler, avgrensninger og krav til ressursestimat. Behold
Source, Work, kontrollhistorikk og allerede ferdige indekser. Faktiske
uttrekkstall og skjermbilder oppbevares utenfor repoet.

- [ ] **Én samlet innsynsarbeidsflate (GUI-030):** Bruker skal ikke måtte lete i
  Dokumentindeksering for å søke i dokumenter. Samme søkefelt, Enter/Søk, tydelige
  avkryssingsvalg for arkivstruktur/metadata, løpende journal, offentlig journal,
  endringslogg og dokumentinnhold; flere kilder samtidig. Vis indeksstatus,
  dekning, manglende kilder og avgrenset/delvis indeks før søk. Skill treff-enheter
  (objekt, metadataforekomst, dokument), ikke summer eller dobbelttell som
  unike dokumenter. Behold eksisterende kildebundne lese-API-er. Vis arkivdel,
  saksnummer/mappeID, journalpost/registreringsID, dokumenttittel og utdrag når
  entydig koblet. Ukjente og flere mulige referanser skal være synlige som slike.
  NAV-19–24: eksplisitt dokumentåpning, objekt-/XML-kontekst og tilbake til samme
  treff, side, filter og omfang; aldri skrive eller kjøre ny kontroll ved åpning.
- [ ] **Forhåndskontroll og ressursbehov (GUI-031):** før start/fortsettelse,
  vis per jobb hvilke XML-filer og dokumentinventar som faktisk inngår, antall,
  størrelser, typefordeling, eksisterende indeksplass og hva som gjenbrukes.
  Bruk verifisert dokumentinventar fra A140 der dette er tilgjengelig og korrekt
  avgrenset; ellers sikker inventering av valgt DOKUMENT/DOKUMENTER med undermapper,
  uten dokumenttekstlesing. Mål ledig plass på Work og lokal midlertidig disk;
  skill sluttindeks fra ekstra topp-/journal-/midlertidig plassbehov. Beregn
  usikre intervaller basert på relevante faktiske kjøringer, per indeks og
  resterende oppføringer, ikke en garanti fra filantall alene. Vis ukjent når
  grunnlag mangler. Logg målingene og beregn estimert gjenstående tid fortløpende.
  Bruk relevante lokale målinger for beregning i appen; aldri publiser reelle
  uttrekksmålinger i repoet. Måling for én maskin eller teksttype er ikke et
  bevis for andre miljøer, OCR eller alle formater.
- [ ] **Valgfri indeksering i arbeidsflyten (GUI-032):** registrer A270 metadata
  etter riktig A250/A260-grunnlag og A280 dokumentfulltekst som separate,
  individuelle opt-in-valg per jobb/kjøreprofil før eventuell A900. Begge skal
  også kunne velges som etterarbeid for en allerede kontrollert jobb, uten ny
  hovedkjøring. A280 krever kilde-/rapportbundet objektgrunnlag, ikke nødvendigvis
  hele A270-rot-XML-indeksen; kontroller avhengigheter og reell kjøreplan i API.
  Avbrudd, egen ventende/stoppet/ferdig-status, kontrollpunkt, gjenopptakelse,
  logging og PREMIS etter etablerte kontrakter. Ingen endring av historisk
  kontrollprosent, ingen omkjøring av A100–A260 for å fortsette en indeks,
  ingen automatisk utlevering eller inkludering av sensitiv tekst i AIP.
- [ ] **Praktisk innsyn og ergonomi (GUI-010/022/028–033):** a52-fix1s resultatfelt
  hadde for lite plass; a53 har implementert splitter i metadataetterarbeidet,
  men praktisk retest og lagret forhold gjenstår. a53 fulltekst-dialog har synlig
  horisontal splitter. Flytt lange tekniske rapport-/indeks-/SHA-stier til Kilde
  og integritet; vis arkivnavn og søkedekning først. Norske Ja/Nei i bekreftelser.
  Forklar deaktivert søk når indeks mangler, er opptatt, tom eller i gjenoppretting;
  ingen feilaktig Source-dialog ved Enter. Fortsett-bekreftelse viser restarbeid,
  estimat og ledig plass, ikke samme generelle oppstartstekst. Etter indeksendring
  må tidligere treff merkes utdaterte/ryddes og nytt søk være tydelig tilgjengelig.
  Praktisk bruk viser bevart søkeord, men tom treffliste etter
  fullføring; det er ikke dokumentert at nytt søk er forsøkt eller feiler.
- [ ] **Resterende praktisk akseptanse:** a53-fulltest er bestått; retest Enter i objekt-/XML-/
  dokumentsøk, omstart av DWM før fortsettelse (ikke bare stopp/fortsett i
  samme økt), Les indeksert tekst og Dokumentstatus, direkte dokumentåpning,
  søk etter fullføring, større dokumentindekser, feil/timeout/retry,
  avbrudd i nettverks-I/O, lagringsgrenser, flyttet/frakoblet kopi og alle
  relevante INNSYN-T01–T17/NAV-punkter. Ingen ny teknisk kontroll bare for retest.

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

## Implementasjonsstatus a54 (2026-12-05)

Grunnlag: pushet a53-dokumentasjonscommit `8bbdb1af684a65260e860b3692bc64a4026687b6`.
Full a53-test er verifisert. A54 viderefører de avtalte elleve punktene; denne
statusen skiller konkret implementasjon fra lokal regresjon og gjenstående
praktisk akseptanse. Eksisterende krav og ToDo beholdes.

| Nr. | Status a54 | Gjenstår |
| ---: | --- | --- |
| 1 | Felles søkefane, kildeavkryssing, separat dekning og treff per kilde | Native Qt, større grunnlag, felt-/nivå-/arkivdelfilter i felles treffliste |
| 2 | Arkivkontekst fra eksakt objekthierarki og dokumentreferanser; utdrag, kilde og fil | Eksakt kobling av rot-XML-treff til arkivobjekt der dokumentert; flertydige/manglende koblinger må forbli synlige |
| 3 | Direkte verifisert dokumentåpning; valg av eksakt objekt ved flere referanser | Native dokumentviser og tilbakeflyt i praktisk test |
| 4 | Inventar, XML-størrelser, estimatintervall, Work-/tempplass og revisjonsbundet restarbeid | Kalibrering på representative datasett; gjenbruk av målinger på tvers av revisjoner, faktisk toppforbruk |
| 5–6 | A270/A280 registrert med avhengigheter og eksplisitte profilvalg; lokal operasjonstest mot syntetisk A260-grunnlag | Full registry-, executor-, runner-, logg-/PREMIS- og begge modusintegrasjoner |
| 7 | Felles sekvensiell flerjobbklargjøring, avbrudd/fortsettelse fra dokumentkontrollpunkt, grov resttid | Windows, omstart, store inventarer og normal kjøreplan; rot-XML-bygg er ikke filvis gjenopptakbart |
| 8 | Felles indeksstatus-/klargjøringsdialog fra begge modi | Permanente statuskolonner i hovedjobbliste, Oversikt og Kjøredetaljer |
| 9 | Dokumentert kravgjennomgang av NAV-01–54, ingen lukket på antakelse | Aktiv klasse/signal og praktisk akseptanse per NAV-punkt |
| 10 | Ny kompakt Innsyn-fane, kilde-/integritetsvalg, drabare lagrede splittere, status og paging | Resterende GUI-ToDo, vindusgeometri og alle eldre detaljflater |
| 11 | Setup-ressursgrenser og validering; separat policyrevisjon | Native Setup, lagring/omstart og full runner-test |

Isolerte regresjoner på tilgjengelig kildeutvalg: 176 kjørt, 166 bestått,
10 hoppet over, ingen feil. Dette inkluderer 10 nye a54-testtilfeller. Ikke
full `test.bat`; full repo-/Qt-/ijson-integrasjon og releaseporter gjenstår.
A270/A280 er utviklingsfunksjoner, ikke dokumentert releaseklare. Før neste
release-kandidat: gjennomfør praktisk integrasjon og prioriter åpne NAV-/GUI-krav.
Dersom mer implementasjon trengs, flyttes release-kandidaten i stedet for å
lukke krav uten evidens. Ingen reelle uttrekksdata eller målinger i repoet.


### a55 – oppfølging av valgfri indeksering

Implementert: separat statusprojeksjon for A270/A280 i Enkel og Avansert,
eksplisitt statuskontroll av alle jobber, indekskvitteringer og eksisterende
executor-/historikkspor ved ordinær etterarbeidskjøring. Status er sist undersøkt,
ikke kontinuerlig verifisert. Full Windows- og native Qt-regresjon, ordinær runner
med faktisk A250/A260, avbrudd/fortsettelse og bred NAV-/GUI-gjennomgang står åpne.
Ingen nye obligatoriske operasjoner eller normative kontroller.


### a56 – gjennomgang og neste prioritering

Alle 54 NAV- og 34 GUI-ToDo-ID-er er gjennomgått på krav- og
kodekartnivå. Matrisene viser per ID konkret relevant komponent/rute,
begrensninger og praktisk akseptanse. Ingen hele krav er lukket bare
fordi en modul eller test finnes. GUI-019: filtre på manglende/usikkert
grunnlag inkluderer uttrykkelig ukjent teknisk status og ukjent antall
vurderingspunkter, uten å inferere tekniske eller faglige beslutninger.
En skjult eller forelder som kun vises som kontekst kan ikke være vurderingsmål;
knapper og detaljer følger eksplisitt, fortsatt gyldig rad. Ingen
automatisk erstatning av et mistet vurderingsmål. Ny lokal visning av
a55-indekstider beholder rå UTC; indeksdetaljer tømmes uten entydig
valg. GUI-009: intern evidensviser har norsk Lukk.

Neste prioritet i a57: GUI-002/013/015/017/018/022/025 og åpne
høyprioriterte NAV-ruter; bevar funksjoner og alle relevante registre.
Særskilt praktisk akseptanse for GUI-019/008, A270/A280, null treff,
kildevalg, historikk og avbrudd/fortsettelse. Større ombygging eller
nye faglige analyser avgrenses fra GUI-konsolidering.

### a57 – konsolidering og overgang til praktisk akseptanse

Implementert: kompakt Analyse-rutenett og fjernet duplikat av resultatknapp
ved gyldig Analyse-rute; Start/Fortsett, Funnvurdering, eksisterende menyvalg
og omfang beholdes. Detaljer for jobb/plan/historikk, kontekstmeny i historikk,
Enter/dobbeltklikk med radvern i resultatdialog og skrivebeskyttet
Depotvurdering. Teknisk kjøringsstatus presenteres før identitetsfeltene.
Lokal geometri per Enkel/Avansert modus gjenbruker a14s lagringstimer;
Depotvurdering bruker felles panelorientering og eget splitterforhold.

Baseline a56: 5627 tester, 5576 bestått, 51 hoppet over, ingen feil.
A57 er et avgrenset konsolideringsincrement, ikke en ferdig release-kandidat.
Særlig åpne krav er full navigasjonsparitet, resterende dialoggeometri,
Windows/DPI/auto-tilpasning, felles orientering i alle relevante flater,
øvrige faglige sammendrag og full A270/A280-akseptanse. Bruk de eksisterende
54 NAV- og 34 GUI-ID-ene og registrer konkret praktisk resultat. Ved nye
blokkerende funn leveres små rettedeltaer; release-porten flyttes om nødvendig.



### a58 – kjøreplan før praktisk nykjøring

Pushet a57-baseline `e092cd8e9bc580b8fc08be5153f9d45365330546` med 5645
tester, 5593 bestått, 52 hoppet over, ingen feil, er verifisert.
Praktisk nyregistrering av flere jobber avdekket at indeksvalg og tidlig
ressursbehov ikke var synlige i Enkel steg 3. a58 kobler eksisterende
profil-/avhengighetsmodell, Source-inventar og ordinær preflight sammen.
Støtter samlet endring for eksplisitt valgte nye jobber uten ny jobbliste,
ny kontroll eller migrering av historiske jobber. Fullt planvalg beholdes ved
Basic-registrering med samme fire hovedkontroller. Neste port er fulltest,
praktisk nykjøring med/uten indeksvalg, og reell tids-/diskmåling.
Flerjobbprofilen omfatter registrerte tekniske kontrollvalg og A270/A280;
A210–A260 behandles fortsatt som avledet kjede. Ingen nye releasekrav lukkes.


### Oppfølging etter a58 – ressursundersøkelse og startvalg

Åpne høyprioriterte krav (2026-12-06), ikke implementert i a58:

- [ ] GUI-035: tre validerte og varig lagrede Setup-valg for tidlig
  ressursundersøkelse. Standard: automatisk bare når gyldig manuell
  undersøkelse mangler; alternativene er aldri og alltid automatisk.
  Gjenbruk krever komplett, uendret jobbliste-/kjøreomfang og relevant
  grunnlag. Ny kjøring eller endring ugyldiggjør tidligere godkjenning.
- [ ] GUI-036: samlet bekreftelse før start av én/flere jobber i begge modi.
  Forklar ressursarbeidet og estimatene, marker ukjent/utelatt undersøkelse,
  vis per-jobb-valg og tilby start med eller uten A270/A280, eventuelt avbrudd.
  Ingen skjult profilendring eller omkjøring av historisk kontroll.
- [ ] GUI-037: åpne startdialog før inventering, metadata først for hele
  utvalget, dokumenter deretter; kontinuerlig synlig fremdrift og fasevis
  avbrudd. Støtt start med bare uttrykkelig valgt A270 etter avbrutt
  dokumentundersøkelse, eller uten begge indekser. Stopp inventararbeider
  sikkert før oppstart, behold gyldige metadataresultater og ordinær
  preflight, og merk ufullstendige anslag. Ikke krev full dokumentinventering
  for ordinær start uten A280. Utelatte indekser forblir tilgjengelige som
  separat etterarbeid.
- [ ] Praktisk akseptanse: alle tre policyvalg, eksplisitt valgfri indeksering,
  komplett/delvis manuelt omfang, endret liste/plan/lagringsvolum, omstart,
  ny jobbkjøring og avbrudd; ordinær preflight og rapportbundet sikkerhetskontroll
  uavhengig av tidlig policy. Mål faktisk tid/plass mot anslag (GUI-031/032),
  og retest lagrede planer i begge modi. Test store/tregt lesbare uttrekk,
  fasevis avbrudd, ferdig metadata før dokumentfasen, ordinær start uten
  dokumentindeksering, full avbryt, responsivt GUI og fravær av konkurrerende
  kjørearbeidere eller foreldede inventarsvar.

Se [Dokumentfulltekst og indeksklargjøring](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
og [GUI-ToDo](GUI-TODO.md). GUI-001–037 og NAV-01–54 inngår i videre
praktisk akseptanse; eldre 34-punkts gjennomgang beholdes som historikk.


### a59 – fasevis ressursundersøkelse og eksplisitt startvalg

GUI-035–037 er implementert, ikke praktisk lukket. Tre validerte Setup-valg
styrer bare tidlig inventering. Manuelt grunnlag kan gjenbrukes innen samme
økt og uendret hel jobbliste; stat-verifisering av kjente filer/mapper kan
fortsatt kreve I/O, særlig på nettverksvolum. Ny jobbkjøring, endret plan eller
usikkert grunnlag avviser gjenbruk. Startdialogen åpner før inventar-I/O,
undersøker metadata for alle nye kjøreplaner før dokumentfasen, viser løpende
mål og støtter sikkert avbrudd med bare ferdige faseanslag beholdt.
Start med valgte A270/A280, bare valgte A270, uten begge, eller avbryt.
Eksplisitt endring lagres bare for valgte, ikke-kjørte jobber; bekreftelsen
opplyser at planendringen består også hvis senere ordinær preflight avbrytes.
Påbegynt jobb og kontrollpunkt beholdes. Ingen bypass av ordinær preflight
eller rapportbundet indeksstart. Ved «ikke automatisk» kan tidlig anslag være
ukjent, og faktisk indeksstart må fortsatt oppfylle alle sikkerhetskrav.

Neste praktiske port: gjennomfør punktene GUI-035–037 i begge modi, verifiser
manuell gjenbruk og avbrudd ved tregt disk-I/O, dokumenter faktisk tids- og
plassmåling. Behold alle tidligere GUI-/NAV-akseptansekrav. Ingen RC før
ordinær fulltest og praktisk regresjon på representative uttrekk.


### a60 – plassutnyttelse og responsiv Enkel-visning

Rent GUI-increment før praktisk flerjobbregresjon. Pushet a59-baseline
`e419392d54d0ea4fce50dec4dcd9f91e795e1733`: 5693 tester, 5638 bestått,
55 hoppet over, 0 feil. Steg 3 omgrupperer eksisterende kontroller og
indeksvalg, ressursinformasjon, vindusvalg, kjørehandlinger og fire faste
resultatinnganger. Sekundære handlinger finnes i Flere valg, uten ny
kjørevei. Ingen endring av a59s startdialog, planvalg eller sikkerhetskontroll.
Praktisk port: små og store skjermer ved angitte skaleringer, synlig
kjøre-/lagringsstatus, alle knapper og låseregler, modusbytte, manuell
geometri og deretter ordinær nykjøring av representative uttrekk. Se
GUI-002/012/017/025; 37 GUI- og 54 NAV-krav beholdes, ingen lukket ved kode alene.


### a61 – Avansert jobbmerking og indeksplanlegging

Pushet a60-baseline `57c172e97e5884fdb94d0f2a2b71a61d6a68d0df`: 5709 tester,
5652 bestått, 57 hoppet over, 0 feil. Bruk eksisterende kjøreplanlegger for
merkede jobber uavhengig av aktiv jobb; behold ordinære kjøringsknapper og
oppfølging. Direkte plan- og ressursvisning i aktiv jobb, lokal
kolonnesynlighet og Lagre som. Metadata- og dokumentanslag forblir estimater,
separat fra faktisk indeksstatus; historiske jobber endres bare via de
etablerte etterarbeidsrutene. Se GUI-003/012/031/032 og NAV-01–08/51.

Praktisk port: merking/filter/planomfang, aktiv jobb, modusbytte,
lagre/gjenåpne/lagre som, kolonnemeny etter omstart, korrekt avgrenset
ressursundersøkelse og indeksvalg. Fortsett deretter ordinær flerjobbregresjon
med representative uttrekk. Ingen RC før fulltest og praktisk akseptanse.


### Etter a61 – ergonomi i Avansert modus på én skjerm

Praktisk observasjon 2026-12-06: ny aktiv jobb-oversikt og jobbmerking er
synlige; mer plass i øvre høyre panel gir mindre plass til Aktivitet og
Systemlogg. Det er en avveining på én skjerm, ikke dokumentert tap av
funksjonalitet. Åpne forbedringer i [GUI-ToDo](GUI-TODO.md):

- GUI-038 (M): kompakter kontroll-/indeksvalg og ressursbehov, side om side
  ved tilstrekkelig bredde, behold status, fulle detaljer, advarsler og
  de fire faste hovedinngangene. Ingen endring av indeks-/kjørelogikk.
- GUI-039 (M): kompakt responsiv merkingsrad med kolonnevalg, antall og
  planleggerinngang; behold eksakt merket omfang, også ved filter.
- GUI-040 (M): retest og forbedre fleksibel paneldeling, egen aktivitetsvisning
  og gjenoppretting på én skjerm, med respekt for manuell plassering. Se også
  GUI-003/004/012/017/022. Ingen garanti om at alle paneler kan vise hele
  innholdet samtidig; scrolling er fortsatt gyldig reserve.

Fortsett praktisk flerjobbregresjon med a61 nå. De tre punktene er ikke i seg
selv blokkere for denne testen og fastsetter ikke neste versjonsnummer.
Ved senere implementasjon gjelder samme funksjons- og sikkerhetskontrakter;
registrer native akseptanse på små/store skjermer og ulike skaleringer.
Gjeldende samlet omfang er GUI-001–040 og NAV-01–54. Tidligere historiske
matriser og delresultater beholdes; ingen nye punkter er lukket.


### Etter a62 – startdialog, lesbarhet og målt ressursbruk

Pushet a62-baseline `45100fc2798718dfff73c9ad5b9a5bc1d28c530d`. Praktisk
automatisk ressursundersøkelse i Enkel modus fullførte begge fasene for
valgte jobber uten sperrer. Dette dokumenterer tidlig inventar, ikke
fullført A270/A280, full tekstdekning eller ordinær flerjobbkjøring.

- GUI-041 (L): norske bekreftelsesknapper ved enkelt-/flerjobbstart;
  behold alle eksisterende bekreftelser og avbruddsregler.
- GUI-042 (M): A-ID og norsk navn fra operasjonsregisteret i planvisning,
  interne navn i tekniske detaljer, uendret rekkefølge og deljobb-ID.
- GUI-043 (M): lesbare ressurskolonner med justerbare bredder og fullstendige
  verdier i detaljvisning; behold ukjent status, sperrer og synlige handlinger.
- GUI-031 (H, eksisterende): sammenlign anslått og målt tid og plass separat
  for A270/A280 og per jobb, med klart skille mellom nybygg, gjenbruk,
  avbrudd/fortsettelse og utelatelser. Vurder forbedring av intervallene
  først etter flere sammenlignbare målinger. Se indeksarkitekturen.

Fortsett praktisk flerjobbregresjon i a62. GUI-038–043 blokkerer ikke
denne kjøringen; sikkerhets- og integritetsfeil vurderes separat. Gjeldende
omfang er GUI-001–043 og NAV-01–54. Ingen nye punkter er lukket.


### Videre utviklingsområde: adaptiv ressurs- og ytelsesstyring

Status a62: kapasitet beregnes per volum; tidlige anslag bruker generelle
intervaller. A270: 0,5–30 MiB/s. A280: 0,1–2 s per kandidat og 2–50 MiB/s.
Resttid for A280 kan bygge på faktisk kontrollpunkt i samme indeksrevisjon.
Ingen dokumentert automatisk klassifisering av disk/transport, benchmark,
maskinkalibrering eller RAM-profil. Systemets tempområde brukes til
midlertidig dokumentkopi; varig SQLite-indeks ligger i Work.

| ID | Prioritet | Arbeid / akseptanse |
| --- | --- | --- |
| YT-01 | H | Ressursinventering: Source, Work og temp separat, volumidentitet, kapasitet, kjent medium/transport, CPU, tilgjengelig RAM og ukjent klassifisering. |
| YT-02 | H | Frivillig, avbrytbar og avgrenset måling av faktisk lese-/skriveytelse, småfil- og transaksjonskostnad. Syntetiske skriveprøver bare i godkjent scratch; aldri skrive til Source. |
| YT-03 | H | Adaptive A270/A280-intervaller per jobb og volum med målt I/O, filantall, XML-/dokumentbytes, format, parserkostnad og CPU; tydelig generelt reserveanslag. |
| YT-04 | H | Lokal målehistorikk, sammenlign forhåndsanslag med faktisk tid og plass; forbedre resttid under kjøring. Skill nybygg, gjenbruk og avbrudd/fortsettelse. |
| YT-05 | M | Setup – Ytelsesprofil (GUI-044/045): Automatisk, Treg disk/USB/nettverk, SSD/NVMe, Høy ytelse/RAM og Egendefinert. Lokale preferanser og synlig begrunnelse for effektiv profil. |
| YT-06 | M | Valgfri lokal SSD til scratch, dokumentkopier, parserresultat og staging; verifiser sikker overføring og varig checkpoint i Work. |
| YT-07 | M | Budsjettert RAM-cache, XML-buffer og SQLite-cache/mmap; vurder minnebasert staging som opt-in. Avgrens samlet ressursbruk og behold varige kontrollpunkter. |
| YT-08 | M | Felles ressursmodell for Siegfried, XML-analyse og andre deljobber; mål flaskehals før parallellisering og respekter eksisterende runner, avhengigheter og resultatintegritet. |

Anbefalt rekkefølge: YT-01–04 (måling og adaptive anslag), deretter
YT-05/06 (Setup og SSD), YT-07 (RAM-pilot) og YT-08 (øvrige deljobber).
Se [indeksarkitekturen](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md)
for teknisk kontrakt og akseptanse. Ingen versjonsnumre er fastsatt for
oppgavene. Alle er åpne. Praktisk a62-regresjon fortsetter; GUI-001–045
og NAV-01–54 beholdes.


### a63 – robust Work-publisering og gjenopptakelse

Praktisk flerjobbkjøring i a62: en analyse fullførte teknisk OK, men atomisk
utskifting av jobbdefinisjonen feilet med Windows tilgangsfeil 5. Årsak til
låsen er ikke fastslått. Ikke nullstill eller hopp over en deljobb bare fordi
kjøringshistorikken viser teknisk OK. a63 beholder atomisk filutskifting,
prøver på nytt ved kjente Windows-tilgangs-/delingsfeil og unngår unødvendige
omskrivinger. Ved vedvarende feil brukes bare kontrollpunkt med verifisert
identitet, konfigurasjon og gyldig kjøremarkør; usikker status krever ny
verifisering. To separate JSON-filer utgjør ikke en samlet transaksjon.
Retest midlertidig og permanent lås, omstart, feil etter teknisk OK, korrekt
låsing/frigjøring av GUI og «Fortsett og kjør resterende». Ferdige jobber
skal ikke startes på nytt. GUI-046/047 er under praktisk akseptanse;
GUI-001–047, NAV-01–54 og YT-01–08 beholdes. Ved videre YT-arbeid: gjenbruk
allerede eksisterende XML/XSD-ressursstyring (RAM, lagring og arbeidere),
med måling før utvidelse til A270/A280.

### a64 – målbar fremdrift og periodisk rapportering

GUI-048: felles per-deljobb-telemetri skiller mottatte livstegn fra økning
av målbart antall/prosent. Vis aktuelle tellere uten avrundingstap, ukjent
total når den mangler, målt økthastighet og forsiktig anslag på gjenstående
filbehandling. Ikke tell gjenopptatte eller allerede utelatte oppføringer
som ny økthastighet. A280 publiserer periodiske milepæler til eksisterende
kjørelogg uten endring av SQLite-kontrollpunkt. A270 kan vise faktiske
objekt-/feltantall med ukjent total; Siegfried kjente filantall.
Avsluttende kontroll, feil og autoritativt lagret fullføring er separate.
Retest alle live-flater og store syntetiske tellere, stillestående teller,
avbrudd, fortsettelse og overgang mellom jobber. YT-01–08 beholdes åpne.

GUI-049 (H): uavhengig skrivebeskyttet jobbvalg under aktiv kjøring.
GUI-050 (M): samsvar mellom fristilt vindustittel og faktisk jobbkontekst.
GUI-051 (H): fullstendig eller eksplisitt delvis ressursanslag før fortsettelse.
Alle tre er åpne; ingen ombygging av jobblåser eller planlegger i a64.
Gjeldende omfang: GUI-001–051, NAV-01–54 og YT-01–08. Ingen krav lukkes
på grunnlag av isolert test alene.


## Kandidat for a65 – felles filvisning, indeksstatus og utelatelser

**Beslutningsstatus:** Planlagt, utsatt og ikke bestilt for implementasjon.
Registrert i a64, 2026-12-06. Gjenopptas når repositoriets eier prioriterer
arbeidet på nytt. a65 er et foreslått utviklingstrinn, ikke en bindende
versjon eller leveransedato. Denne planen endrer ikke kode, kjøreprofiler,
indekser, kontrollpunkter eller eksisterende kravstatus.

### Bakgrunn og avgrensning

Praktisk flerjobbregresjon har bekreftet teknisk fullføring av ordinær
arbeidsflyt med A270 og A280, og etterfølgende eksplisitt kontroll har vist
verifisert metadatagrunnlag og ferdigbehandlet dokumentinventar. Det er
ikke det samme som full søkedekning, faglig godkjenning eller ferdig
funksjonstest av Innsyn. Dokumentoppføringer uten ekstrahert tekst er
registrert med årsak. Søk, dokumentåpning, utelatelser og faktisk ressursbruk
må fortsatt kontrolleres. Større praktiske kjøringer med a64 kan gjennomføres
uavhengig av denne planen; ferdige jobber skal ikke omkjøres for å rette GUI.

Indeksstatus og ressursanslag er forskjellige fakta. Dagens sist undersøkte
indeksstatus kan forsvinne ved omstart fordi den holdes i GUI-minnet.
Dokumentstatus har per-uttrekk-filtrering etter én kategori om gangen, men
mangler en samlet utelatelsesvisning og direkte åpning fra filradene.
Felles filvisning skal bygge videre på eksisterende detaljviser og
Innsyn, ikke innføre parallelle filåpningsmekanismer.

### Planlagt omfang

| Nr. | Prioritet | Arbeidsoppgave |
| --- | --- | --- |
| 1 | H | Felles filåpningsmekanisme for hele DWM, med sikker intern/ekstern visning, eksakt filbinding og manuell «Åpne med …». |
| 2 | H | Setup – foretrukne visningsprogrammer per filtype, lokalt lagret på klienten. |
| 3 | H | Direkte dokumentåpning fra «Dokumentindeks – dekning og utelatelser», og direkte inngang til detaljert dekning fra indeksstatus. |
| 4 | H | Samlet filter «Uten søkbar tekst», med tydelig skille mellom terminale utelatelser, ubehandlede oppføringer og avgrenset tekst. |
| 5 | H | Felles dekning og utelatelser for valgt uttrekk, merkede jobber eller hele jobblisten. |
| 6 | H | Varig indeksstatus og automatisk, avgrenset statusoppdatering etter A270/A280 og ved gjenåpning av jobbliste. |
| 7 | M | Eksport av filtrert utelatelsesliste med årsaker og sporbar jobb-/filidentitet. |

### 1–3. Felles visning og åpning av filer

Omfatter originaldokumenter i Innsyn, internt produsert evidens og rapporter,
eksterne Arkade-/Siegfried-resultater, XML/XSD/JSON/JSONL/CSV, logger og
metadata, samt standarder og referansedokumenter. Kartlegg eksisterende
innganger og gjenbruk intern detaljviser, filbinding og sikker visningskopi.
Gjennomfør første integrasjon på dokumentdekning og eksisterende relevante
filruter; øvrige ruter får en eksplisitt migrerings-/retestliste. Behold
fire hovedinnganger og separat Innsyn, i begge modi.

| Handling | Kontrakt |
| --- | --- |
| Dobbeltklikk / Enter på entydig filrad | Åpne i foretrukket visning. På objekt-, jobb- eller historikkrad beholdes eksisterende detaljnavigasjon; ikke gjett fil. |
| Vis i DWM | Skrivebeskyttet intern visning når formatet faktisk støttes. |
| Åpne eksternt | Bruk konfigurert, tilgjengelig og tillatt visningsprogram eller systemstandard. |
| Åpne med … | Eksplisitt manuelt programvalg for aktuell åpning, uten å endre standard med mindre brukeren velger det. |
| Åpne filplassering | Vis den verifiserte filplasseringen i filbehandler, der tilgang er tillatt. |
| Kopier filsti / Egenskaper | Vis/kopier entydig sti og lesbare egenskaper, filtype, størrelse og tilgjengelig identitet/metadata. |

Synlige relevante knapper og felles kontekstmeny skal bruke samme
handlingskontrakt. Behold nøyaktig jobbkontekst, utvalgt dokumentobjekt og
filrevisjon. Der en fysisk fil har flere arkivobjektkoblinger, vis omfanget
eller krev entydig valg ved objektspesifikk navigasjon. Manglende, flyttet,
endret, sperret eller utilgjengelig fil skal gi tydelig melding; ikke åpne
en annen fil med likt navn. Gjenbruk eksisterende tilgangs-, kilde- og
integritetskontroller. Ikke åpne kjørbare filer eller aktivt innhold som
kode. Ingen eksternt program skal startes bare ved markering eller visning
av en tabell. Bruk eksplisitt, validert program og separate filargumenter,
ikke bygg en skallkommando av sti, metadata eller dokumentinnhold.

Setup skal tilby systemstandard, intern DWM-visning der støttet og
validerte lokale programmer per formatgruppe/filtype. Eksempelgrupper:
PDF, HTML, XML/JSON/JSONL/TXT/LOG/XSD, CSV/XLSX, bilder og DOCX/ODT.
Vis faktiske installerte/valgte programmer og håndter manglende program
med et eksplisitt alternativ. Eksempelvis Acrobat/Edge for PDF, Notepad++
eller VS Code for tekst og Word/LibreOffice/Excel for kontorformater, når
de er tilgjengelige. Preferanser, eventuell programsti og valg om å huske
manuelt program lagres lokalt, aldri i portabel jobbliste eller Source.
Intern PDF-/bilde-/kontorvisning er bare et langsiktig mål der støtte
mangler; ikke lov en universell intern renderer i første increment.

Ved eksterne programmer som kan endre filer, bruk en sikker, midlertidig
visningskopi av Source og autoritativ evidens, ikke åpne originalen for
redigering. Beskytt mot utilsiktet endring av originaler og varige
resultater; ikke påstå at en ekstern app er skrivebeskyttet bare fordi DWM
har en lesemodus. Verifiser filbinding, tilgang, diskplass, kopiopprydding
og behandling av skjermede opplysninger. Ikke svekk eksisterende Source-/
Work-grenser, autorisasjon eller integritetskrav for å muliggjøre visning.

### 4–5 og 7. Dekning, utelatelser og eksport

- Bruk eksisterende lagret A280-inventar og status, med valgt gyldig
  indeksrevisjon og jobbkontekst. Ikke ekstraher tekst eller bygg indeks
  på nytt for å vise en utelatelsesliste.
- «Uten søkbar tekst» samler ferdigbehandlede dokumentoppføringer uten
  lagret søkbar tekst. Vis «Venter» og «Avgrenset tekst» separat. Behold
  detaljkategoriene Ingen tekst, Ikke støttet, Kryptert, For stor,
  Ekstraksjonsfeil, Tidsgrense og Sperret oppføring. Skill blokkerte mapper
  fra kjente fysiske dokumenter; ikke anta antall filer i en sperret mappe.
- Vis eksakt jobb/uttrekk, fil, status, størrelse, teksttegn, årsak og
  tilgjengelig arkivkontekst. Vis indeksens dekning, status og tidspunkt.
  Samlet telling må være entydig per jobb og indeksrevisjon. Jobber uten
  verifisert grunnlag vises som ukjente/manglende, ikke som null utelatelser.
- Tilby enkeltuttrekk, valgte/merkede jobber og hele jobblisten. Filtervalg,
  sortering, totaler per kategori og sidestyring skal fungere også for store
  indekser uten å laste millioner av rader i GUI/minne. Vis valgt omfang.
- Direkte dokumentåpning bruker felles filviser fra punkt 1–3, også når
  dokumentet ikke har tekst. Manglende arkivkobling eller sperret fil skal
  ikke omgå sikkerhet; vis status og årsak. Ingen automatisk OCR eller
  nytt ekstraksjonsforsøk ved åpning av en utelatelse. OCR og eksplisitt
  gjenbehandling forblir egne oppgaver.
- Eksporter aktuell filtrert liste (fortrinnsvis CSV med tydelig omfang og
  eventuelt separat faglig lesbar rapport), ikke dokumentinnhold. Inkluder
  identitet, kategori, årsak, størrelse og relevant kontrolltidspunkt.
  Bevar korrekt tallgrunnlag ved eksport av alle sider; håndter CSV-felter
  og regnearkformler sikkert. Brukeren velger godkjent mål utenfor Source;
  ingen automatisk deling eller eksport til repository.

### 6. Varig og presis indeksstatus

Skille planlagt deljobb, teknisk kjørt, faktisk bygget, sist verifisert,
endret/utdatert, avbrutt/delvis, manglende og utilgjengelig indeks.
Gjenbruk A270/A280-resultater, kvitteringer, Work-historikk og verifisert
indeksrevisjon. En fullført arbeidsflyt er ikke alene bevis for aktuell
søkeindeks. Status fra en eldre kontroll skal merkes som sist verifisert
med lokal tid, og må ikke fremstilles som kontinuerlig live-verifikasjon.

Bevar gyldig statusgrunnlag i Work eller avled det fra eksisterende varige
kvitteringer; velg minst mulig nødvendig ny persistens etter gjennomgang
av gjeldende skjemaer. Status bindes til stabil jobbidentitet, Work,
Source-/rapportgrunnlag, indeksrevisjon og relevant policy. Flytting,
endring, frakobling, ny kjøring og manglende/ugyldig grunnlag håndteres
uten å tilordne en annen jobbs status. Lokal klientcache kan akselerere
visningen, men er ikke autoritativ. Ikke opprett en ny jobblisteversjon
bare for å lagre presentasjonsstatus.

Oppdater status automatisk etter avsluttet A270/A280 og gjenopprett siste
kjente status ved åpning/omstart; avbrutt eller feilet kjøring må også
synliggjøres korrekt. Gjenbruk billig kontroll av eksisterende kvitteringer.
Dyr inventar-/integritetskontroll utføres eksplisitt eller avgrenset og
asynkront med fremdrift og avbrudd, ikke ved hver GUI-tick eller radvalg.
Behold «Oppdater status alle» som eksplisitt verifisering, adskilt fra
forhåndsundersøkelse av ressursbehov og faktisk indeksbygging. Vis felles
status i Enkel, Avansert, kjøreplanlegger, indeksstatus og Innsyn.
Ingen automatisk ny indeksering når en statuskontroll mangler eller feiler.

### Akseptanse og gjenopptakelse

- Verifiser kilde-/Work-integritet og at gamle resultater og kontrollpunkter
  beholdes. Test intern visning, systemstandard, manuelt programvalg,
  manglende program, sperret/endret fil og sikker ekstern kopi.
- Test dokumentstatus med konstruert inventar som inneholder indeksert,
  avgrenset, ubehandlet, tomt, ikke støttet, kryptert, for stort,
  ekstraksjonsfeil, tidsgrense og sperret oppføring. Kontroller samlet
  filter, kategoritelling, paginering, flerjobbscope, filåpning og eksport.
- Retest indeksstatus etter fullført/avbrutt A270/A280, omstart, Work-flytting,
  frakobling, endret indeksgrunnlag og flerjobbkjøring. Bekreft at kontroll
  og åpning ikke starter noen ny analyse eller indeksering.
- Retest norske etiketter, kontekstmeny, Enter/dobbeltklikk og tilbakeflyt i
  begge modi, på små/store vinduer og flere klienter. Verifiser faktisk
  metadata-/fulltekstsøk, treffkontekst og direkte dokumentåpning separat.
- Gjennomfør full repository-preflight, `test.bat` og praktisk Windows/Qt-
  akseptanse før krav lukkes. Bruk syntetiske data i repoet. Reelle uttrekk,
  filstier, uttrekksstatistikk og skjermbilder beholdes i autorisert lokal
  testdokumentasjon.

Se [GUI-ToDo](GUI-TODO.md) (særlig GUI-015/016, 028–034, 049–051),
[detaljnavigasjon og innsyn](../gui/DETALJNAVIGASJON-OG-INNSYN.md),
[felles detaljviser](../gui/XML-JSON-OG-FOREKOMSTINNSYN.md) og
[indeksarkitekturen](../architecture/DOKUMENTFULLTEKST-OG-INDEKSERING.md).
Ved gjenopptakelse: sjekk siste branch, gjennomførte a64-kjøringer og
stående krav; avklar eventuell oppdeling av a65 før større GUI-endring.
Planen er registrert i den konsoliderte backloggen, uten nye GUI-/NAV-ID-er
eller endring av eksisterende matriser. GUI-001–051, NAV-01–54 og
YT-01–08 beholdes. Alle sju oppgavene ovenfor er åpne og utsatt.
