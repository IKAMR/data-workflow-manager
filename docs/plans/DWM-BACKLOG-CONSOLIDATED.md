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
- [ ] a46: første individuelle analyse- og U1/U2-dekningsvisning implementert for nivå 1–9, med tverrgående kontroller, entydig arkivdelvalg, lagret avstemming og synlige evidensgap. Praktisk prøve på JOB-003 i Enkel modus er dokumentert etter fix1; fulltest etter fix1 og øvrig praktisk dekning er ikke bekreftet i dialogen. Full uttrykksparitet, store enkeltfiler og komplett verdifordeling er ikke bekreftet. Se [Individuelle analyser og U1/U2](../quality/INDIVIDUELLE-ANALYSER-OG-U1-U2.md).
- [ ] a47: generiske metadata-/verdifordelinger per uttrekk og arkivdel.
- [ ] a48: felles detaljviser (lesbar/XML/JSON/JSONL/råtekst, forekomster og dokumentreferanser), sammendrag før filvalg, kildesikker neddrilling og konfigurerbar ekstern editor.
- [ ] a49: versjonsspesifikk Noark-katalog, verdier, XSD, kravkobling og dokumentert dekningsmatrise.
- [ ] a50: faglige vurderinger, samlingsvurderinger, DAKM, bobleindikator på relevante nivåer og kildebundet vurderingshistorikk; sammenhengende KS-prosess og fremdrift.
- [ ] a51: samlet faglig status, mottakertilpassede rapporter, depotvurdering, godkjenningsgrunnlag og bevaringsdokumentasjon.
- [ ] a52: forbedret søk og dokumentåpning, første portabel og skrivebeskyttet innsynspilot med tilgang til bevart Source og Output. Se [Portabelt innsyn](../architecture/PORTABELT-INNSYN-OG-BEVARING.md).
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
- [ ] **Dekning og omfang (a47/a49):** praktisk JOB-003 viser 188 målefelt, 180 tilgjengelige, og 42 tilgjengelige kartlagte U1/U2-punkter for hele uttrekket. Dette er ikke full uttrykksparitet. Undersøk de åtte utilgjengelige målefeltene før eventuell ny kjøring; C19 mangler egen arkivdelmåling og avstemming. Dokumentinventar 3696 filer er synlig i a46, men tidligere brede PRONOM-rapporters omfang skal fortsatt avklares per kilde og visning.
- [ ] **Fleksibel GUI (a48/a53):** separat vindusgeometri for Enkel og Avansert modus, med skjerm-/DPI-tilpasning (GUI-017). Felles valg mellom topp/bunn og venstre/høyre for resultattabell og verdier/detaljer, med lagring og drabar splitter (GUI-022). Innfør i detaljviseren a48 der relevant og konsolider øvrige flater a53. Ingen påvirkning av analysegrunnlaget.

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
